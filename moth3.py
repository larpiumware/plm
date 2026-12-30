"""The brain of Moth 3.0, 3.1 and 3.2: Liquid AI's LFM2.5-350M with Moth's personality trained on top (see train3.py)."""
import ast, math, os, re, time
import mlx.core as mx
from huggingface_hub import snapshot_download
from mlx_lm import load
from mlx_lm.generate import BatchGenerator
from mlx_lm.sample_utils import make_logits_processors, make_sampler
from think import judge, opening

BASE = "LiquidAI/LFM2.5-350M"
CONTEXT = 32768   # the most tokens it can read at once
ADAPTERS = {"3.0": "moth3_adapter", "3.1": "moth31_adapter", "3.2": "moth32_adapter"}
ADAPTER = ADAPTERS["3.2"]   # the newest: the one train3.py makes and learn.py teaches
WEIGHTS = f"{ADAPTER}/adapters.safetensors"


def base_path():
    try:
        return snapshot_download(BASE, local_files_only=True)   # already here: works offline
    except Exception:
        return snapshot_download(BASE)


def load3(adapter=ADAPTER):
    """(model, tokenizer). adapter=None gives the original LFM2.5, without Moth's training."""
    return load(base_path(), adapter_path=adapter)


ROLES = {"you": "user", "tool": "tool"}


def messages(history, text, after=(), system=""):
    """after: the tools moth used for this answer and what they said. system: the instructions of the plugins that are on."""
    turn = lambda rows: [{"role": ROLES.get(who, "assistant"), "content": t} for who, t in rows]
    m = turn(history)
    while m and m[0]["role"] != "user":
        m.pop(0)
    return ([{"role": "system", "content": system}] if system else []) + m + [{"role": "user", "content": text}] + turn(after)


def score3(text, confidence, finished):
    """Like think.score, but for answers that wrap code in ``` fences."""
    s, why = confidence, [f"{math.exp(confidence):.0%} sure"]
    if not finished:
        s -= 0.5
        why.append("ran out of room")
    lines = [l for l in text.split("\n") if len(l.strip()) > 20]   # short lines like "return False" repeat in good code
    if len(lines) > 2 and len(set(lines)) < len(lines) * 0.7:
        s -= 1
        why.append("repeats itself")
    blocks = re.findall(r"```(?:python|py)\n(.*?)```", text, re.S)
    if blocks:
        try:
            for b in blocks:
                ast.parse(b)   # only parsed, never run
            s += 0.5
            why.append("valid python")
        except Exception:
            s -= 1
            why.append("broken python")
    return s, why


def generate(brain, chats, temps, length=512, every=8, tools=None):
    """Writes one answer per chat at the same time. Yields the token lists now and then, then (tokens, confidence, finished) for each."""
    model, tok = brain
    gen = BatchGenerator(model, stop_tokens=[[t] for t in tok.eos_token_ids],
                         logits_processors=make_logits_processors(repetition_penalty=1.05))
    try:
        prompts = [tok.apply_chat_template(c, tools=tools, add_generation_prompt=True, return_dict=False) for c in chats]
        ids = gen.insert(prompts, [length] * len(chats), samplers=[make_sampler(temp=t, top_k=50) for t in temps])
        out, logp, ended = {i: [] for i in ids}, {i: [] for i in ids}, {i: False for i in ids}
        n = 0
        while rs := gen.next_generated():
            for r in rs:
                logp[r.uid].append(r.logprobs[r.token].item())   # a plain number, so the big table behind it can be freed
                if r.finish_reason == "stop":
                    ended[r.uid] = True
                else:
                    out[r.uid].append(r.token)
            n += 1
            if n % every == 0 or n == 1:
                yield "writing", [out[i] for i in ids]
        yield "done", [(out[i], sum(logp[i]) / len(logp[i]), ended[i]) for i in ids]
    finally:
        gen.close()


def samples(brain, prompts, tries, temp):
    """Several answers to each question, all written together."""
    chats = [messages([], q) for q in prompts for _ in range(tries)]
    for _, rows in generate(brain, chats, [temp] * len(chats), every=10**9):
        pass
    texts = [brain[1].decode(tokens).strip() for tokens, _, _ in rows]
    return [texts[i:i + tries] for i in range(0, len(texts), tries)]


def think3(brain, history, text, drafts=1, tools=None, after=(), system=""):
    """Same events as think.think, so the chat page and the tests can use either Moth."""
    yield {"type": "step", "text": opening(text)}
    yield {"type": "step", "text": f"I'll write {drafts} different answers at the same time, then compare them and keep the best one."
           if drafts > 1 else "I'll write one answer, then check it."}
    chat = messages(history, text, after, system)
    ids = brain[1].apply_chat_template(chat, tools=tools, add_generation_prompt=True, return_dict=False)
    yield {"type": "context", "text": brain[1].decode(ids), "tokens": len(ids), "limit": CONTEXT}
    # the first answer is careful, later ones get bolder
    started, tps = 0, 0
    temps = [0.1 + 0.6 * i / max(drafts - 1, 1) for i in range(drafts)]
    for kind, rows in generate(brain, [chat] * drafts, temps, tools=tools):
        if kind == "writing":
            n = sum(map(len, rows))
            if started:   # tokens per second, all drafts together, not counting the time to read the question
                tps = (n - before) / (time.time() - started)
            else:
                started, before = time.time(), n
            yield {"type": "ideas", "ideas": [brain[1].decode(r).strip() for r in rows], "tps": tps}
    tps = (sum(len(r[0]) for r in rows) - before) / (time.time() - started)   # short answers finish between updates
    ideas = []
    for tokens, confidence, finished in rows:
        t = brain[1].decode(tokens).strip()
        s, why = score3(t, confidence, finished)
        ideas.append({"text": t, "score": round(s, 2), "why": why, "picked": False})
    for event in judge(ideas):
        yield {**event, "tps": tps} if event["type"] == "done" else event


TITLE = "Write a title for this conversation, three to five words long.\n\nUser: {}\nAssistant: {}\n\nTitle:"


def tidy_title(text):
    """A short clean name, or "" if the model didn't give one."""
    t = (text.strip().splitlines() or [""])[0]
    t = re.sub(r"^(title|name|chat name)\s*:\s*", "", t.strip(" *#\"'`.:"), flags=re.I).strip(" *#\"'`.:")
    return t if 0 < len(t) <= 60 and len(t.split()) <= 9 else ""


def title3(brain, question, reply):
    chat = [{"role": "user", "content": TITLE.format(question[:300], reply[:300])}]
    for _, rows in generate(brain, [chat], [0.1], length=24):
        pass
    return tidy_title(brain[1].decode(rows[0][0]))


def answer3(brain, history, text, drafts=1):
    for event in think3(brain, history, text, drafts):
        pass
    return event["reply"], event["ideas"]


if __name__ == "__main__":   # self-check for the parts that don't need the model
    assert messages([["moth", "x"], ["you", "a"], ["moth", "b"]], "c") == [
        {"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}, {"role": "user", "content": "c"}]
    assert [m["role"] for m in messages([], "c", [["moth", "x"], ["tool", "y"]], "s")] == ["system", "user", "assistant", "tool"]
    good, bad = "```python\ndef f():\n    return 1\n```", "```python\ndef f(:\n```"
    assert score3(good, 0, True)[1] == ["100% sure", "valid python"] and score3(bad, 0, True)[1] == ["100% sure", "broken python"]
    assert "repeats itself" in score3("this is the very same line\n" * 4, 0, True)[1]
    assert "repeats itself" not in score3("a\nb\n    return False\n    return False", 0, True)[1]
    assert tidy_title('**Title: "Haunted House Game"**\nmore') == "Haunted House Game" and tidy_title("word " * 10) == "" == tidy_title("")
    print("moth3.py ok")
