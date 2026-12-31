import json, os, random, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
try:
    import torch
except ImportError:
    env = os.path.join(HERE, "env", "bin", "python")
    if sys.executable == env or not os.path.exists(env):
        sys.exit("torch is missing. Install it with: pip install torch")
    os.execv(env, [env, __file__, *sys.argv[1:]])

from train import BLOCK, BATCH, SAVE, Mix, chat, load_model, lossof, device
from think import answer

FEEDBACK, BACKUP = "data/feedback.jsonl", "moth_before_learn.pt"
STEPS, LR = 300, 1e-4


def lessons():
    best = {}
    for line in open(FEEDBACK, encoding="utf-8"):
        f = json.loads(line)
        if f["rating"] == "teach" and f["correction"].strip():
            best[f["question"]] = f["correction"]
        elif f["rating"] == "good" and f["question"] not in best:
            best[f["question"]] = f["answer"]
        elif f["rating"] == "bad" and best.get(f["question"]) == f["answer"]:
            del best[f["question"]]
    return list(best.items())


def learn3(pairs):
    import train3
    from moth3 import answer3, load3
    old = [json.loads(l) for l in open(f"{train3.DATA}/train.jsonl", encoding="utf-8")]
    new = [train3.chat(q, a) for q, a in pairs]
    rows = random.sample(old, min(200, len(old))) + [random.choice(new) for _ in range(200)]
    random.shuffle(rows)
    train3.write_data("data/moth3_lessons", rows)
    train3.train("data/moth3_lessons", 100, 5e-5, train3.ADAPTER + ".new", resume=train3.WEIGHTS)
    train3.install(train3.ADAPTER + ".new")
    print(f"Saved. The chat picks it up on your next message. (Backup: {train3.ADAPTER}.old)")
    brain = load3()
    for q, _ in pairs[:3]:
        print(f"\nyou: {q}\nmoth now: {answer3(brain, [], q)[0][:200]}")


def main():
    three = "2.0" not in sys.argv and os.path.exists("moth32_adapter/adapters.safetensors")
    if not three and not os.path.exists(SAVE):
        sys.exit("No trained Moth yet. Run: python3 train.py")
    if not os.path.exists(FEEDBACK):
        sys.exit("Nothing to learn yet. In the chat, mark answers as good, or use 'teach' to show Moth a better answer.")
    pairs = lessons()
    if not pairs:
        sys.exit("No good answers or corrections saved yet.")
    print(f"Learning {len(pairs)} lesson{'s' * (len(pairs) != 1)} from your feedback")
    if three:
        return learn3(pairs)

    shutil.copy(SAVE, BACKUP)
    model, ck = load_model()
    opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.1)
    normal = Mix("train")
    examples = [chat(q, a) for q, a in pairs]

    def lesson_row():
        row = b""
        while len(row) < BLOCK + 1:
            row += random.choice(examples)
        return torch.tensor(list(row[:BLOCK + 1]))

    model.train()
    for step in range(STEPS):
        rows = [lesson_row() for _ in range(BATCH // 2)] + [normal.row() for _ in range(BATCH - BATCH // 2)]
        x = torch.stack(rows).to(device)
        loss = lossof(model, x[:, :-1], x[:, 1:])
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if step % 50 == 0:
            print(f"  step {step}/{STEPS}  loss {loss.item():.2f}", flush=True)

    torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "step": ck["step"]}, SAVE + ".part")
    os.replace(SAVE + ".part", SAVE)
    print(f"Saved. The chat picks it up on your next message. (Backup: {BACKUP})")
    for q, a in pairs[:3]:
        print(f"\nyou: {q}\nmoth now: {answer(model, [], q)[0][:200]}")


if __name__ == "__main__":
    main()
