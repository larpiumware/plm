"""Trains Moth 2 from scratch-grown weights: chat + Python + web code + more. Run: python train.py
Stop any time with Ctrl+C; running it again picks up where it left off."""
import ast, glob, hashlib, json, math, os, random, re, subprocess, sys, sysconfig, time, urllib.request
import torch
import torch.nn.functional as F
from mini import Moth, device

DIR, SAVE, START_FROM = "data", "moth.pt", "code.pt"
DIM, HEADS, LAYERS, BLOCK, BATCH = 384, 6, 6, 512, 16
STEPS, LR, WARMUP = 19000, 5e-4, 300
END, USER, MOTH = 0, 1, 2   # special bytes: end of file/message, user speaks, moth speaks
# how often each kind of text shows up in training
MIX = {"chat": 0.40, "python": 0.20, "web": 0.20, "other": 0.08, "stories": 0.12}
DOWNLOADS = {
    "dolly.jsonl": "https://huggingface.co/datasets/databricks/databricks-dolly-15k/resolve/main/databricks-dolly-15k.jsonl",
    "code_alpaca.json": "https://huggingface.co/datasets/sahil2801/CodeAlpaca-20k/resolve/main/code_alpaca_20k.json",
}
# only code from installed libraries and toolchains, never the user's own projects
THIRD_PARTY = ("/node_modules/", "/.rustup/", "/opt/homebrew/Cellar/", "/opt/homebrew/lib/", "/.nvm/", "/.cargo/registry/")
WEB, OTHER = ["html", "css", "js", "ts"], ["rs", "c", "h", "sh", "java", "swift", "rb", "go"]


def chat(q, a):
    return bytes([USER]) + q.strip().encode() + bytes([MOTH]) + a.strip().encode() + bytes([END])


def clean(src):
    """True for readable source: no special bytes, not minified."""
    if any(b in src for b in (b"\x00", b"\x01", b"\x02")):
        return False
    lines = src.split(b"\n")
    return max(map(len, lines)) < 400 and len(src) / len(lines) < 100


def gather(paths, cap):
    seen, out = set(), bytearray()
    for f in paths:
        try:
            src = open(f, "rb").read()
        except OSError:
            continue
        h = hashlib.sha1(src).digest()
        if h in seen or not 200 < len(src) < 200_000 or not clean(src):
            continue
        seen.add(h)
        out += src + bytes([END])
        if len(out) > cap:
            break
    return out, len(seen)


def find(exts):
    home = os.path.expanduser("~")
    names = sum([["-name", f"*.{e}", "-o"] for e in exts], [])[:-1]
    found = subprocess.run(["find", home, "/opt/homebrew", "-type", "f", "(", *names, ")", "-not", "-name", "*.min.*"],
                           capture_output=True, text=True).stdout.split("\n")
    files = sorted(f for f in found if any(t in f for t in THIRD_PARTY) and "/Library/" not in f
                   and "/share/doc/rust/" not in f)   # rust docs are machine-made html
    random.Random(0).shuffle(files)
    return files


def docstring_chats(paths):
    """Turns documented Python functions into 'write a function that...' requests."""
    asks = ["write a python function called {name} that {what}", "can you write a python function that {what}? call it {name}",
            "python function {name}: {what}", "write code for this: {what} ({name})"]
    out, n = bytearray(), 0
    for f in paths:
        try:
            src = open(f, encoding="utf-8").read()
            tree = ast.parse(src)
        except (OSError, SyntaxError, UnicodeDecodeError, ValueError, RecursionError):
            continue
        for node in ast.walk(tree):
            args = isinstance(node, ast.FunctionDef) and [a.arg for a in node.args.args]
            # skip methods: they only work inside their class, and taught moth to write "self" everywhere
            doc = args is not False and args[:1] not in (["self"], ["cls"]) and ast.get_docstring(node)
            code = doc and ast.get_source_segment(src, node)
            first = doc and doc.strip().split("\n")[0].strip()
            if first and code and 80 < len(code) < 450 and not node.name.startswith("_") and "\x00" not in code:
                what = first[0].lower() + first[1:].rstrip(".")
                out += chat(random.choice(asks).format(name=node.name, what=what), code)
                n += 1
    return out, n


def build_data():
    os.makedirs(DIR, exist_ok=True)
    for name, url in DOWNLOADS.items():
        if not os.path.exists(f"{DIR}/{name}"):
            print("Downloading", name)
            urllib.request.urlretrieve(url, f"{DIR}/{name}.part")
            os.replace(f"{DIR}/{name}.part", f"{DIR}/{name}")

    py = sorted(f for r in {sysconfig.get_paths()["stdlib"], sysconfig.get_paths()["purelib"]}
                for f in glob.glob(f"{r}/**/*.py", recursive=True))
    random.Random(0).shuffle(py)
    parts = {"python": gather(py, 200e6), "web": gather(find(WEB), 80e6), "other": gather(find(OTHER), 40e6)}

    rows = []
    for line in open(f"{DIR}/dolly.jsonl", encoding="utf-8"):
        d = json.loads(line)
        rows.append(chat(d["instruction"] + ("\n\n" + d["context"] if d["context"] else ""), d["response"]))
    for d in json.load(open(f"{DIR}/code_alpaca.json", encoding="utf-8")):
        rows.append(chat(d["instruction"] + ("\n\n" + d["input"] if d["input"] else ""), d["output"]))
    sys.path.insert(0, ".")
    from teach import CHATS   # moth's own personality lines
    for asks, answers in CHATS:
        rows += [chat(q, random.choice(answers)) for q in asks for _ in range(3)]
    doc, ndoc = docstring_chats(py)
    random.Random(0).shuffle(rows)
    parts["chat"] = (b"".join(r for r in rows if b"\x00" not in r[:-1]) + doc, len(rows) + ndoc)
    stories = open("stories.txt", "rb").read().replace(b"<|endoftext|>", bytes([END]))
    parts["stories"] = (stories, stories.count(bytes([END])))

    for name, (blob, n) in parts.items():
        with open(f"{DIR}/{name}.bin", "wb") as f:
            f.write(blob)
        print(f"{name}: {n} pieces, {len(blob) / 1e6:.0f} MB")


def load_model(path=SAVE):
    model = Moth(DIM, HEADS, LAYERS, BLOCK).to(device)
    ck = None
    for p in (path, START_FROM):   # grow from the code model if moth.pt doesn't exist yet
        if os.path.exists(p):
            ck = torch.load(p, map_location=device)
            model.load_state_dict(ck["model"])
            ck = ck if p == path else None
            break
    return model, ck


class Mix:
    def __init__(self, split):
        self.data = {}
        for name in MIX:
            d = torch.frombuffer(bytearray(open(f"{DIR}/{name}.bin", "rb").read()), dtype=torch.uint8).long()
            cut = int(len(d) * 0.99)   # last 1% is never trained on, to check it isn't just memorizing
            self.data[name] = d[:cut] if split == "train" else d[cut:]
        self.names, self.weights = list(MIX), list(MIX.values())

    def row(self):
        name = random.choices(self.names, self.weights)[0]
        d = self.data[name]
        j = random.randint(0, len(d) - BLOCK - 2)
        if name == "chat":   # start chats at the beginning of a question
            hit = (d[j:j + 4000] == USER).nonzero()
            j = min(j + int(hit[0]) if len(hit) else j, len(d) - BLOCK - 2)
        return d[j:j + BLOCK + 1]

    def batch(self):
        x = torch.stack([self.row() for _ in range(BATCH)]).to(device)
        return x[:, :-1], x[:, 1:]


def lossof(model, x, y):
    with torch.autocast(device, dtype=torch.bfloat16, enabled=device == "mps"):
        logits = model(x)
    return F.cross_entropy(logits.float().reshape(-1, 256), y.reshape(-1))


def main():
    if not os.path.exists(f"{DIR}/stories.bin"):
        build_data()
    train, val = Mix("train"), Mix("val")
    model, ck = load_model()
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.1)
    start = 0
    if ck:
        opt.load_state_dict(ck["opt"])
        start = ck["step"]
    print(f"Moth 2 has {sum(p.numel() for p in model.parameters()) / 1e6:.1f}M parameters, on {device}, step {start}/{STEPS}")

    from think import answer
    t = time.time()
    for step in range(start, STEPS):
        lr = LR * min(1, (step + 1) / WARMUP) * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * step / STEPS)))
        for g in opt.param_groups:
            g["lr"] = lr
        loss = lossof(model, *train.batch())
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()

        if step % 100 == 0:
            left = (time.time() - t) / (step - start + 1) * (STEPS - step) / 3600
            print(f"step {step}  loss {loss.item():.2f}  ~{left:.1f}h left", flush=True)
        if (step + 1) % 1000 == 0 or step + 1 == STEPS:
            model.eval()
            with torch.no_grad():
                v = sum(lossof(model, *val.batch()).item() for _ in range(20)) / 20
            model.train()
            torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "step": step + 1}, SAVE + ".part")
            os.replace(SAVE + ".part", SAVE)   # chat.py may be reading it, so swap in whole
            print(f"--- saved. unseen-text loss {v:.2f} ---", flush=True)
            for q in ["hi! who are you?", "write a python function that reverses a string"]:
                print(f"you: {q}\nmoth: {answer(model, [], q, drafts=1)[0]}", flush=True)
            model.train()


if __name__ == "__main__":
    main()
