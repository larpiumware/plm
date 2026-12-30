"""How Moth answers: it writes several ideas at once and keeps the best one.
More ideas = more thinking (the slider in the chat page picks how many)."""
import ast, math, re
import torch
import torch.nn.functional as F

END, USER, MOTH = 0, 1, 2


def prompt(history, text, room=320, each=100):
    """The conversation so far, newest last, trimmed to what fits in Moth's memory.
    Earlier messages are cut to their most useful part, so one long reply can't push out the rest."""
    p = bytes([USER]) + text.encode()[-room:] + bytes([MOTH])
    for who, t in reversed(history):
        t = t.encode()
        piece = bytes([USER]) + t[-each:] + bytes([MOTH]) if who == "you" else t[:each] + bytes([END])
        if len(p) + len(piece) > room:
            break
        p = piece + p
    return p[p.index(USER):]   # never start halfway through a turn


def score(text, confidence, finished):
    """Higher is better: confident, finished, not repeating itself, and Python that parses.
    Returns the score and the reasons, so the chat can show how Moth judged each draft."""
    s, why = confidence, [f"{math.exp(confidence):.0%} sure"]
    if not finished:
        s -= 0.5
        why.append("ran out of room")
    lines = [l for l in text.split("\n") if l.strip()]
    if len(lines) > 2 and len(set(lines)) < len(lines):
        s -= 1 - len(set(lines)) / len(lines)
        why.append("repeats itself")
    if re.match(r"\s*(def |class |import |from \S+ import |for |while |if |print\()", text):
        try:
            ast.parse(text)   # only parsed, never run
            s += 0.5
            why.append("valid python")
        except Exception:
            s -= 1
            why.append("broken python")
    return s, why


CODEY = re.compile(r"\b(python|code|function|script|html|css|javascript|js|def|class|loop|program|bug|error)\b", re.I)
LANGS = [("html", r"\bhtml\b|<\w+"), ("css", r"\bcss\b"), ("javascript", r"\b(javascript|js)\b"), ("python", r".")]


def opening(text):
    """Moth's first thought: what kind of message this is and how to answer it."""
    t = text.strip()
    quote = t if len(t) <= 70 else t[:67] + "..."
    low = t.lower()
    if re.match(r"(hi|hey|hello|yo|sup|hiya|good (morning|afternoon|evening))\b", low):
        return f'They said "{quote}". That\'s a greeting, so a short, friendly reply fits best.'
    if re.search(r"\b(thanks|thank you|thx|ty)\b", low):
        return "They're thanking me. I'll keep my reply short and warm."
    if CODEY.search(t):
        lang = next(name for name, pat in LANGS if re.search(pat, low))
        check = ("I can check whether Python is valid, so any answer with broken code loses points."
                 if lang == "python" else f"I can't check {lang} for mistakes, so I'll lean on how sure I feel about each answer.")
        return f'This is a coding request, and it looks like {lang}: "{quote}". {check}'
    if t.endswith("?") or re.match(r"(what|who|why|how|when|where|which|is|are|can|could|do|does|will|should)\b", low):
        return f'They\'re asking: "{quote}". I\'ll try to answer that directly.'
    return f'They said "{quote}". I\'ll reply in a way that follows on from it.'


def verdict(i, it, picked=None):
    """One sentence judging an answer, in Moth's own words."""
    sure = it["why"][0]
    good = [w for w in it["why"] if w == "valid python"]
    bad = [{"ran out of room": "it ran out of room before finishing", "repeats itself": "it repeats itself",
            "broken python": "its Python is broken"}[w] for w in it["why"] if w in ("ran out of room", "repeats itself", "broken python")]
    if not it["text"]:
        return f"Answer {i} came out empty."
    s = f"Answer {i} is {sure}" + (" and its Python is valid" if good else "")
    if bad:
        s += ", but " + (", ".join(bad[:-1]) + " and " if len(bad) > 1 else "") + bad[-1] + ("" if picked else ", so I'll set it aside")
    return s + "."


def clip(row, start):
    """One idea's text so far: everything Moth wrote up to its end marker."""
    return bytes(row[start:]).split(bytes([END]))[0].decode("utf-8", errors="replace").strip()


def judge(ideas):
    """Picks the best idea and yields the reasons, then the final answer."""
    drafts = len(ideas)
    best = max(range(drafts), key=lambda i: (bool(ideas[i]["text"]), ideas[i]["score"]))
    ideas[best]["picked"] = True

    if drafts == 1:
        it = ideas[0]
        notes = verdict(1, it, picked=True).replace("Answer 1 is", "I'm", 1).replace(" sure", " sure of this answer", 1).replace("its Python", "the Python").replace("it ", "the answer ", 1)
        yield {"type": "step", "text": notes if it["text"] else "I came up empty this time."}
    else:
        for i, it in enumerate(ideas, 1):
            yield {"type": "step", "text": verdict(i, it, it["picked"])}
        clean = not [w for w in ideas[best]["why"] if w in ("ran out of room", "repeats itself", "broken python")]
        yield {"type": "step", "text": f"Answer {best + 1} is the strongest of the {drafts}, so I'll go with it."
               if clean else f"None of my answers are great, but answer {best + 1} is the least bad, so I'll go with it."}
    yield {"type": "done", "reply": ideas[best]["text"] or "hmm, i'm not sure.", "ideas": ideas}


@torch.no_grad()
def think(model, history, text, drafts=1, length=450, temp=None, every=8, top_p=0.95):
    """Yields what Moth is doing as it goes: steps, the ideas so far, then the final answer."""
    model.eval()
    dev = next(model.parameters()).device
    block = model.pos.num_embeddings
    p = prompt(history, text)
    earlier = p.count(USER) - 1
    yield {"type": "step", "text": opening(text)}
    if history:
        yield {"type": "step", "text": f"I can still see the last {earlier} message{'s' * (earlier != 1)} of our chat, so I'll keep that in mind."
               if earlier else "Our earlier messages don't fit in my memory, so I'm going on this one alone."}
    yield {"type": "step", "text": f"I'll write {drafts} different answers at the same time, then compare them and keep the best one."
           if drafts > 1 else "I'll write one answer, then check it."}

    shown = p.decode("utf-8", errors="replace").replace("\x01", "\n[you] ").replace("\x02", "\n[plm] ").replace("\x00", "").strip()
    yield {"type": "context", "text": shown, "tokens": len(p), "limit": block}
    idx = torch.tensor([list(p)] * drafts, device=dev)
    # the first answer is careful, later ones get bolder, so more thinking explores more different ideas
    temps = torch.full((drafts, 1), temp, device=dev) if temp else torch.linspace(0.3, 0.9, drafts, device=dev)[:, None] if drafts > 1 else torch.full((1, 1), 0.35, device=dev)
    logp = torch.zeros(drafts, device=dev)
    count = torch.zeros(drafts, device=dev)
    done = torch.zeros(drafts, dtype=torch.bool, device=dev)
    for n in range(length):
        logits = model(idx[:, -block:])[:, -1].float()
        probs = F.softmax(logits / temps, dim=-1)
        if top_p:   # only pick from the likeliest characters that together make up top_p of the chance
            sp, si = probs.sort(dim=-1, descending=True)
            sp[(sp.cumsum(-1) - sp) > top_p] = 0
            probs = torch.zeros_like(probs).scatter_(-1, si, sp)
        nxt = torch.multinomial(probs, 1)
        live = ~done
        logp += F.log_softmax(logits, dim=-1).gather(1, nxt).squeeze(1) * live
        count += live
        idx = torch.cat([idx, torch.where(done[:, None], torch.full_like(nxt, END), nxt)], dim=1)
        done |= nxt.squeeze(1) == END
        if done.all():
            break
        if n % every == every - 1:
            yield {"type": "ideas", "ideas": [clip(r, len(p)) for r in idx.tolist()]}

    rows = idx.tolist()
    ideas = []
    for i in range(drafts):
        t = clip(rows[i], len(p))
        s, why = score(t, (logp[i] / count[i].clamp(min=1)).item(), done[i].item())
        ideas.append({"text": t, "score": round(s, 2), "why": why, "picked": False})
    yield from judge(ideas)


def answer(model, history, text, drafts=1, **kw):
    """The final answer and all the ideas, without the live updates."""
    for event in think(model, history, text, drafts, **kw):
        pass
    return event["reply"], event["ideas"]


if __name__ == "__main__":   # self-check for the parts that don't need a trained model
    assert prompt([["you", "hi"], ["moth", "hey"]], "yo") == b"\x01hi\x02hey\x00\x01yo\x02"
    assert prompt([["moth", "x" * 400]], "yo") == b"\x01yo\x02"   # a reply with no question before it is dropped
    assert prompt([["you", "q" * 400], ["moth", "a" * 400]], "yo") == b"\x01" + b"q" * 100 + b"\x02" + b"a" * 100 + b"\x00\x01yo\x02"
    assert "greeting" in opening("hi moth") and "python" in opening("write a python function") and "html" in opening("make an html button")
    assert "asking" in opening("what is the capital of france?")
    bad = {"text": "x", "why": ["50% sure", "ran out of room", "repeats itself", "broken python"]}
    assert verdict(3, bad) == "Answer 3 is 50% sure, but it ran out of room before finishing, it repeats itself and its Python is broken, so I'll set it aside."
    assert score("def f():\n    return 1", 0, True)[0] > score("def f(:\n  return", 0, True)[0]
    assert score("a\na\na\na", 0, True)[0] < score("a\nb\nc\nd", 0, True)[0]
    assert score("def f(:", 0, False)[1] == ["100% sure", "ran out of room", "broken python"]
    assert clip([1, 2, 104, 105, 0, 99], 2) == "hi" and clip([104, 105], 0) == "hi"
    print("think.py ok")
