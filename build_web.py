"""Makes the browser version of Moth 3.2 in docs/, ready for GitHub Pages. Run after train3.py: env/bin/python build_web.py
Puts Moth's trained weights into Liquid AI's 4-bit browser model, in pieces small enough for GitHub."""
import json, os, shutil
import mlx.core as mx
import numpy as np
import onnx
from huggingface_hub import snapshot_download
from mlx.utils import tree_flatten
from moth3 import load3

ONNX, OUT = "LiquidAI/LFM2.5-350M-ONNX", "docs/model/moth3"
NAMES = {"attn": "self_attn", "o_proj": "out_proj", "mlp": "feed_forward", "gate_proj": "w1", "down_proj": "w2", "up_proj": "w3"}
PIECE = 45_000_000   # GitHub warns above 50 MB and refuses above 100 MB


def quantize(w):
    """4 bits per weight, in blocks of 32, the way onnxruntime does it: (packed weights, scales, zero points)."""
    b = w.reshape(w.shape[0], -1, 32).astype(np.float32)
    lo, hi = np.minimum(b.min(-1), 0), np.maximum(b.max(-1), 0)
    scale = (hi - lo) / 15
    safe = np.where(scale == 0, 1, scale)
    zp = np.clip(np.round(-lo / safe), 0, 15)
    q = np.clip(np.round(b / safe[..., None] + zp[..., None]), 0, 15).astype(np.uint8)
    zp = zp.astype(np.uint8)
    if zp.shape[1] % 2:
        zp = np.pad(zp, ((0, 0), (0, 1)))
    return q[..., ::2] | q[..., 1::2] << 4, scale, zp[:, ::2] | zp[:, 1::2] << 4


def weights(brain):
    """The full weights with Moth's add-on mixed in."""
    for _, layer in brain[0].named_modules():
        for name, m in list(layer.children().items()):
            if hasattr(m, "fuse"):
                layer[name] = m.fuse()
    return {k: np.array(v.astype(mx.float32)) for k, v in tree_flatten(brain[0].parameters())}


def main_layers(model):
    """(name in the browser model, name in our model) for every layer the training changed."""
    for n in model.graph.node:
        if n.op_type == "MatMulNBits" and "layers." in n.name:
            part = n.name.split("/")[2:-1]   # e.g. layers.0, conv, in_proj
            yield n, "model." + ".".join(NAMES.get(p, p) for p in part) + ".weight"


def original():
    """Liquid's folder and browser model. The weights are read here because onnx won't follow the download cache's links."""
    src = snapshot_download(ONNX, allow_patterns=["onnx/model_q4.onnx*", "*.json", "*.jinja", "LICENSE"])
    model = onnx.load(f"{src}/onnx/model_q4.onnx", load_external_data=False)
    data = np.memmap(f"{src}/onnx/model_q4.onnx_data", mode="r")
    for t in model.graph.initializer:
        at = {e.key: e.value for e in t.external_data}
        if at:
            start = int(at.get("offset", 0))
            t.raw_data = data[start:start + int(at["length"])].tobytes()
            t.ClearField("external_data")
            t.ClearField("data_location")
    return src, model


def build(brain, out=OUT):
    src, model = original()
    ours, inits = weights(brain), {t.name: t for t in model.graph.initializer}
    changed = 0
    for node, name in main_layers(model):
        for tensor, new in zip(node.input[1:4], quantize(ours[name])):
            t = inits[tensor]
            old = onnx.numpy_helper.to_array(t)
            assert old.size == new.size and old.dtype == new.dtype, (tensor, old.shape, new.shape, old.dtype, new.dtype)
            t.CopyFrom(onnx.numpy_helper.from_array(new.reshape(old.shape), tensor))
        changed += 1
    assert changed == 92, changed

    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out + "/onnx")
    piece, pos, f = 0, 0, None
    for t in model.graph.initializer:
        data = onnx.numpy_helper.to_array(t).tobytes()
        if len(data) < 1024:
            continue
        for_name = lambda i: "model_q4.onnx_data" + (f"_{i}" if i else "")
        if f is None or pos + len(data) > PIECE and pos:
            if f:
                f.close()
                piece += 1
            f, pos = open(f"{out}/onnx/{for_name(piece)}", "wb"), 0
        f.write(data)
        onnx.external_data_helper.set_external_data(t, for_name(piece), pos, len(data))
        t.ClearField("raw_data")
        pos += len(data)
    f.close()
    with open(f"{out}/onnx/model_q4.onnx", "wb") as g:
        g.write(model.SerializeToString())
    for name in ("tokenizer.json", "tokenizer_config.json", "generation_config.json", "chat_template.jinja", "LICENSE"):
        shutil.copy(f"{src}/{name}", out)
    config = json.load(open(f"{src}/config.json"))
    config["transformers.js_config"] = {"use_external_data_format": piece + 1}
    with open(f"{out}/config.json", "w") as g:
        json.dump(config, g, indent=1)
    big = max(os.path.getsize(f"{out}/onnx/{x}") for x in os.listdir(out + "/onnx"))
    assert big < 100_000_000, "a piece is too big for GitHub"
    print(f"{piece + 1} pieces, biggest {big / 1e6:.0f} MB")


def page():
    """The chat page, marked as the version that thinks in the browser."""
    html = open("moth.html", encoding="utf-8").read()
    mark = '<meta charset="utf-8">'
    assert html.count(mark) == 1
    with open("docs/index.html", "w", encoding="utf-8") as f:
        f.write(html.replace(mark, mark + '<meta name="moth-web">'))
    open("docs/.nojekyll", "w").close()   # tells GitHub to serve the files as they are


if __name__ == "__main__":
    page()
    build(load3())
    with open(f"{OUT}/NOTICE.txt", "w") as f:
        f.write("PLM 3.2, by Rigg Plop Labs, is a modified version of LFM2.5-350M by Liquid AI, Inc.\n"
                "Changed files: the model weights (onnx/) were fine-tuned to give it PLM's personality, then compressed to 4 bits "
                "and split into pieces; config.json was edited to match.\nShared under the LFM Open License v1.0, see LICENSE.\n")
    print("Browser version is in docs/. Try it: python3 -m http.server 8001 -d docs")
