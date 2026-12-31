import json, math, os, random, shutil, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
try:
    import mlx_lm
except ImportError:
    env = os.path.join(HERE, "env", "bin", "python")
    if sys.executable == env or not os.path.exists(env):
        sys.exit("mlx-lm is missing. Install it with: pip install mlx-lm")
    os.execv(env, [env, __file__, *sys.argv[1:]])

import mlx.core as mx, mlx.nn as nn, mlx.optimizers as opt
from mlx.utils import tree_flatten, tree_map
from mlx_lm.tuner.trainer import grad_checkpoint
from mlx_lm.tuner.utils import linear_to_lora_layers
from moth3 import ADAPTERS, QWEN, load3

ADAPTER, DATA = ADAPTERS["3.3"], "data/plm33"
LORA = {"rank": 16, "scale": 1.0, "dropout": 0.05}
TOGETHER, LONGEST, MOST_GB = 4, 512, 8


def guard():
    mx.set_cache_limit(500_000_000)
    while True:
        if mx.get_active_memory() > MOST_GB * 1e9:
            print("Stopped, because training was using too much memory.", flush=True)
            os._exit(3)
        time.sleep(0.01)


def encode(tok, messages):
    make = lambda c, more: tok.apply_chat_template(c, add_generation_prompt=more, enable_thinking=False, return_dict=False)
    whole, start = make(messages, False), make(messages[:-1], True)
    assert whole[:len(start)] == start, "the lesson doesn't match how plm is asked"
    return whole, len(start)


def loss(model, ids, start):
    return nn.losses.cross_entropy(model(ids[:, :-1]).astype(mx.float32), ids[:, 1:])[:, start - 1:].mean()


def train(rows, folder, lr=5e-5, start=None):
    threading.Thread(target=guard, daemon=True).start()
    model, tok = load3(None, QWEN)
    model.freeze()
    linear_to_lora_layers(model, len(model.layers), LORA if start else {**LORA, "scale": 2.0})
    if start:
        model.load_weights(f"{start}/adapters.safetensors", strict=False)
    grad_checkpoint(model.layers[0])
    model.train()
    rows = [x for x in (encode(tok, r["messages"]) for r in rows) if len(x[0]) <= LONGEST]
    random.shuffle(rows)
    steps = len(rows) // TOGETHER
    if not steps:
        sys.exit("There aren't enough lessons to train on.")
    warm = max(steps // 20, 1)
    adam = opt.AdamW(opt.join_schedules([opt.linear_schedule(lr / 20, lr, warm), opt.cosine_decay(lr, steps, lr / 10)], [warm]), weight_decay=0.01)
    grads, begin = nn.value_and_grad(model, loss), time.time()
    for at in range(steps):
        held = None
        for ids, first in rows[at * TOGETHER:(at + 1) * TOGETHER]:
            value, g = grads(model, mx.array([ids]), first)
            held = g if held is None else tree_map(mx.add, held, g)
            mx.eval(value, held)
            assert math.isfinite(value.item()), "training went wrong"
        held, _ = opt.clip_grad_norm(tree_map(lambda x: x / TOGETHER, held), 1.0)
        adam.update(model, held)
        mx.eval(model.trainable_parameters(), adam.state)
        if (at + 1) * 10 // steps > at * 10 // steps:
            print(f"{(at + 1) * 10 // steps}0%, about {(time.time() - begin) / (at + 1) * (steps - at - 1) / 60:.0f} minutes left", flush=True)
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    mx.save_safetensors(f"{folder}/adapters.safetensors", dict(tree_flatten(model.trainable_parameters())))
    with open(f"{folder}/adapter_config.json", "w") as f:
        json.dump({"model": QWEN, "fine_tune_type": "lora", "num_layers": len(model.layers), "lora_parameters": LORA, "iters": steps}, f, indent=1)


def install(new):
    shutil.rmtree(ADAPTER + ".old", ignore_errors=True)
    if os.path.exists(ADAPTER):
        os.rename(ADAPTER, ADAPTER + ".old")
    os.rename(new, ADAPTER)


def lessons():
    with open(f"{DATA}/train.jsonl", encoding="utf-8") as f:
        return [json.loads(l) for l in f]


if __name__ == "__main__":
    train(lessons(), ADAPTER + ".new")
    install(ADAPTER + ".new")
    print("PLM 3.3 is ready. Run: python3 chat.py")
