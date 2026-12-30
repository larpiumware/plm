"""Moth Mini: a smaller, faster Moth trained from scratch."""
import math, os, urllib.request
import torch
import torch.nn as nn
import torch.nn.functional as F

URL = "https://huggingface.co/datasets/roneneldan/TinyStories/resolve/main/TinyStoriesV2-GPT4-valid.txt"
DATA, SAVE = "stories.txt", "mini.pt"
BLOCK, BATCH, DIM, HEADS, LAYERS = 128, 32, 192, 6, 4
STEPS, LR = 2000, 1e-3
device = "mps" if torch.backends.mps.is_available() else "cpu"


class Block(nn.Module):
    def __init__(self, dim, heads):
        super().__init__()
        self.heads = heads
        self.ln1, self.ln2 = nn.LayerNorm(dim), nn.LayerNorm(dim)
        self.qkv = nn.Linear(dim, 3 * dim)
        self.out = nn.Linear(dim, dim)
        self.mlp = nn.Sequential(nn.Linear(dim, 4 * dim), nn.GELU(), nn.Linear(4 * dim, dim))

    def forward(self, x):
        B, T, C = x.shape
        q, k, v = (t.view(B, T, self.heads, C // self.heads).transpose(1, 2)
                   for t in self.qkv(self.ln1(x)).chunk(3, dim=-1))
        a = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        x = x + self.out(a.transpose(1, 2).reshape(B, T, C))
        return x + self.mlp(self.ln2(x))


class Moth(nn.Module):
    def __init__(self, dim=DIM, heads=HEADS, layers=LAYERS, block=BLOCK):
        super().__init__()
        self.tok = nn.Embedding(256, dim)   # one token per byte
        self.pos = nn.Embedding(block, dim)
        self.blocks = nn.Sequential(*[Block(dim, heads) for _ in range(layers)])
        self.ln = nn.LayerNorm(dim)
        self.head = nn.Linear(dim, 256)
        for m in self.modules():
            if isinstance(m, (nn.Linear, nn.Embedding)):
                nn.init.normal_(m.weight, std=0.02)

    def forward(self, idx):
        x = self.tok(idx) + self.pos(torch.arange(idx.shape[1], device=idx.device))
        return self.head(self.ln(self.blocks(x)))


@torch.no_grad()
def talk(model, prompt="Once upon a time", length=300, temp=0.8, stop=None):
    model.eval()
    block = model.pos.num_embeddings
    idx = torch.tensor([list(prompt.encode())], device=device)
    for _ in range(length):
        logits = model(idx[:, -block:])[:, -1] / temp
        nxt = torch.multinomial(F.softmax(logits, dim=-1), 1)
        idx = torch.cat([idx, nxt], dim=1)
        if stop is not None and nxt.item() == stop:
            break
    model.train()
    return bytes(idx[0].tolist()).decode("utf-8", errors="replace")


def main():
    if not os.path.exists(DATA):
        print("Downloading stories...")
        urllib.request.urlretrieve(URL, DATA + ".part")
        os.replace(DATA + ".part", DATA)
    with open(DATA, "rb") as f:
        data = torch.frombuffer(bytearray(f.read()), dtype=torch.uint8).long()

    model = Moth().to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=LR)
    start = 0
    if os.path.exists(SAVE):
        ck = torch.load(SAVE, map_location=device)
        model.load_state_dict(ck["model"])
        opt.load_state_dict(ck["opt"])
        start = ck["step"]
    print(f"Moth has {sum(p.numel() for p in model.parameters()) / 1e6:.1f}M parameters, on {device}")

    for step in range(start, STEPS):
        i = torch.randint(len(data) - BLOCK - 1, (BATCH,))
        x = torch.stack([data[j:j + BLOCK] for j in i]).to(device)
        y = torch.stack([data[j + 1:j + BLOCK + 1] for j in i]).to(device)
        loss = F.cross_entropy(model(x).reshape(-1, 256), y.reshape(-1))
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()

        if step % 100 == 0:
            print(f"step {step}  loss {loss.item():.2f}")
        if (step + 1) % 500 == 0:
            torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "step": step + 1}, SAVE)
            torch.save(model.state_dict(), f"mini_age_{step + 1}.pt")   # keep each "age"
            print("\n--- Moth says ---\n" + talk(model) + "\n")

    print(talk(model))


if __name__ == "__main__":
    main()
