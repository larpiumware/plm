"""Trains Moth 3.2: teaches Liquid AI's LFM2.5-350M to be Moth, and to code better. Run: python3 train3.py
It makes the lessons once (data/moth3), then trains a small add-on (moth32_adapter). The original model is never changed."""
import json, os, random, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
try:
    import mlx_lm
except ImportError:   # plain python3 has no mlx: restart inside the project's env, which does
    env = os.path.join(HERE, "env", "bin", "python")
    if sys.executable == env or not os.path.exists(env):
        sys.exit("mlx-lm is missing. Install it with: pip install mlx-lm")
    os.execv(env, [env, __file__, *sys.argv[1:]])

import mlx.core as mx
from moth3 import ADAPTER, BASE, WEIGHTS, base_path, load3, samples
from facts import all_facts
from practice import code_problems, puzzles, right_code
from voice import TALKS, VOICE

DATA, SKILLS = "data/moth3", "data/moth32_{}.jsonl"   # one file per kind of lesson, so changing one doesn't remake the rest
STEPS, BATCH = 1000, 4
LRS = (4e-5, 8e-5)   # two moths are trained and blended: the first codes better, the second keeps more facts
RANK, SCALE = 16, 2.0
BLEND_SCALE = 1.75   # a little under full strength did best on practice questions
HELD_OUT = 60   # coding problems never trained on, for choosing between versions. Every 4th fact is kept out for the same reason


def words(t):
    return set(re.findall(r"[a-z0-9]+", t.lower()))


def test_questions():
    import eval as e, eval_fresh
    return [q for src in (e, eval_fresh) for _, q, _ in e.questions(src)]


def in_test(q, tests):
    """True if q is a test question or nearly one: training on those would make the score meaningless."""
    w = words(q)
    return any(w == t or len(w & t) / max(len(w | t), 1) >= 0.7 for t in tests)


def chat_questions():
    import eval as e, eval_fresh
    return [words(q) for q in e.CHAT + eval_fresh.CHAT]


def chat(*turns):
    return {"messages": [{"role": ("user", "assistant")[i % 2], "content": t} for i, t in enumerate(turns)]}


def as_typed(q):
    """All lowercase, like people type in a chat, but never the name a function must have."""
    ask, call, name = q.partition("Call the function ")
    return ask.lower() + call.lower() + name


def cached(name, make):
    path = SKILLS.format(name)
    if not os.path.exists(path):
        rows = make()
        with open(path + ".part", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(chat(q, a)) + "\n" for q, a in rows)
        os.replace(path + ".part", path)
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    print(f"  {name}: {len(rows)}", flush=True)
    return rows


def make_code(tests):
    """Several tries at each problem, keeping only the ones that pass every check. The last moth then retries what's unsolved."""
    problems, rows = code_problems(lambda q: in_test(q, tests))[HELD_OUT:], []
    for adapter, n in ((None, 4), ("moth31_adapter", 8)):
        if adapter and not os.path.exists(adapter):
            break
        tries, unsolved = samples(load3(adapter), [p[0] for p in problems], n, 0.7), []
        with ThreadPoolExecutor(6) as pool:
            for p, good, answers in zip(problems, pool.map(right_code, problems, tries), tries):
                keep = 1 if len(good) == len(set(answers)) else 2   # more practice on the ones it sometimes gets wrong
                rows += [(as_typed(p[0]) if i else p[0], a) for i, a in enumerate(good[:keep])]
                if not good:
                    unsolved.append(p)
        problems = unsolved
    return rows


def make_known(tests):
    """Facts and reading questions, kept only when the answer agrees with the short one a person wrote."""
    asks = [json.loads(l) for l in open("data/dolly.jsonl", encoding="utf-8")]
    known = [(d["context"][:1200] + "\n\n" + d["instruction"] if d["context"] else d["instruction"], d["response"].strip().lower().rstrip("."))
             for d in asks if d["category"] in ("open_qa", "closed_qa") and 1 < len(d["response"].strip()) <= 40 and len(d["context"]) <= 1200 and not in_test(d["instruction"], tests)]
    rows = []
    for (q, truth), answers in zip(known, samples(load3(None), [k[0] for k in known], 3, 0.5)):
        rows += [(q, a) for a in answers if re.search(rf"\b{re.escape(truth)}\b", a.lower()) and len(a) < 600][:1]
    return rows


def make_facts(tests):
    """Everyday facts: in the original's own words when it's right, and corrected when it's wrong."""
    facts, rows = [f for i, f in enumerate(all_facts()) if i % 4 and not in_test(f[0], tests)], []
    for (q, key, right), answers in zip(facts, samples(load3(None), [f[0] for f in facts], 4, 0.5)):
        good = [a for a in answers if re.search(rf"\b({key})\b", a.lower()) and len(a) < 300]
        rows += [(q, good[0] if len(good) >= 3 else right), (q[0].upper() + q[1:], right)]
    return rows


def make_web(tests):
    """Web code and everyday ideas, the way the original answers them."""
    r = random.Random(0)
    asks = [json.loads(l) for l in open("data/dolly.jsonl", encoding="utf-8")]
    ideas = r.sample([d["instruction"] for d in asks if d["category"] == "brainstorming" and not d["context"] and not in_test(d["instruction"], tests)], 60)
    web = r.sample([d["instruction"] for d in json.load(open("data/code_alpaca.json", encoding="utf-8"))
                    if not d["input"] and re.search(r"\b(html|css|javascript)\b", d["instruction"], re.I) and not in_test(d["instruction"], tests)], 400)
    return [(q, a) for q, (a,) in zip(ideas + web, samples(load3(None), ideas + web, 1, 0.1))
            if a and len(a) < 1600 and (q in ideas or a.count("```") == 2)]


def voice_rows(tests):
    r, rows = random.Random(0), []
    # chat questions have no right answer to give away, so only exact copies are left out: moth must learn "who are you?"
    small = chat_questions()
    strict = [t for t in tests if t not in small]
    pairs = [(q, a) for asks, answers in VOICE for q in asks if words(q) not in small and not in_test(q, strict) for a in answers]
    for q, a in pairs:
        rows.append(chat(r.choice([q, q, q.capitalize(), q.rstrip("?.!")]), a))
    r.shuffle(rows)
    rows.sort(key=lambda x: "plm" not in x["messages"][1]["content"])   # always keep the ones about being plm
    rows = rows[:300]   # too many stock lines made moth answer everything with one
    for talk in TALKS:   # one example per answer, because training only looks at the last one
        rows += [chat(*talk[:i]) for i in range(2, len(talk) + 1, 2)]
    return rows


def build_data():
    tests = [words(q) for q in test_questions()]
    mx.random.seed(0)
    skills = (cached("code", lambda: make_code(tests)) + cached("known", lambda: make_known(tests)) + cached("facts", lambda: make_facts(tests))
              + cached("web", lambda: make_web(tests)) + cached("puzzles", lambda: [(q, a) for q, a in puzzles(300) if not in_test(q, tests)]))
    voice = voice_rows(tests)
    for x in skills[::2]:   # half in lowercase: otherwise moth only knows things when you type with capitals
        x["messages"] = [{**m, "content": as_typed(m["content"])} if m["role"] == "user" else m for m in x["messages"]]
    rows = voice + skills
    small = chat_questions()
    strict = [t for t in tests if t not in small]
    assert not any(words(m["content"]) in small or in_test(m["content"], strict) for x in rows for m in x["messages"] if m["role"] == "user"), "a test question got into training"
    random.Random(0).shuffle(rows)
    write_data(DATA, rows)
    print(f"{len(voice)} moth chats + {len(skills)} skill examples")


def write_data(folder, rows):
    os.makedirs(folder, exist_ok=True)
    cut = max(len(rows) // 20, BATCH)   # 5% is only used to check progress
    for name, part in (("valid", rows[:cut]), ("train", rows[cut:])):
        with open(f"{folder}/{name}.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(x) + "\n" for x in part)


def train(data, steps, lr, folder, resume=None):
    """Trains one add-on into folder. resume continues from the current Moth."""
    shutil.rmtree(folder, ignore_errors=True)
    lora = {"rank": RANK, "scale": SCALE, "dropout": 0.05}
    if resume:   # must have the same shape as the moth it continues from
        lora = json.load(open(f"{ADAPTER}/adapter_config.json"))["lora_parameters"]
    config = {"model": base_path(), "train": True, "data": data, "adapter_path": folder, "mask_prompt": True,
              "num_layers": -1, "batch_size": BATCH, "iters": steps, "learning_rate": lr, "max_seq_length": 1024,
              "steps_per_report": 25, "steps_per_eval": 100, "val_batches": 8, "save_every": steps, "lora_parameters": lora}
    if resume:
        config["resume_adapter_file"] = resume
    with open(f"{data}/config.yaml", "w") as f:
        json.dump(config, f)   # json is valid yaml
    subprocess.run([sys.executable, "-m", "mlx_lm", "lora", "-c", f"{data}/config.yaml"], check=True)


def blend(a, b, folder):
    """The average of two add-ons, exactly: side by side, each at half strength."""
    x, y = mx.load(f"{a}/adapters.safetensors"), mx.load(f"{b}/adapters.safetensors")
    both = {k: mx.concatenate([x[k], y[k]], axis=1) * 0.5 if k.endswith("lora_a") else mx.concatenate([x[k], y[k]], axis=0) for k in x}
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    mx.save_safetensors(f"{folder}/adapters.safetensors", both)
    config = json.load(open(f"{b}/adapter_config.json"))
    config["lora_parameters"].update(rank=2 * RANK, scale=BLEND_SCALE)
    with open(f"{folder}/adapter_config.json", "w") as f:
        json.dump(config, f)


def install(new):
    """Swaps in the new Moth only once it's complete, so a crash can't break the old one."""
    with open(f"{new}/adapter_config.json") as f:
        saved = json.load(f)
    saved.update(model=BASE, adapter_path=ADAPTER)   # not the paths on your mac, which would show your username when shared
    saved.pop("config", None)
    with open(f"{new}/adapter_config.json", "w") as f:
        json.dump(saved, f, indent=1)
    old = ADAPTER + ".old"
    shutil.rmtree(old, ignore_errors=True)
    if os.path.exists(ADAPTER):
        os.rename(ADAPTER, old)   # kept as a backup of the last moth
    os.rename(new, ADAPTER)


if __name__ == "__main__":
    build_data()
    if "data" not in sys.argv:
        parts = [f"{ADAPTER}.part{i}" for i in range(len(LRS))]
        for folder, lr in zip(parts, LRS):
            train(DATA, STEPS, lr, folder)
        blend(*parts, ADAPTER + ".new")
        install(ADAPTER + ".new")
        for folder in parts:
            shutil.rmtree(folder)
        from moth3 import answer3
        brain = load3()
        for q in ["hey, who are you?", "write a python function that reverses a string"]:
            print(f"\nyou: {q}\nmoth: {answer3(brain, [], q)[0]}")
        print("\nMoth 3.2 is ready. Run: python3 chat.py")
