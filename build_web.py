import json, os, shutil
import mlx.core as mx
import numpy as np
import onnx
from huggingface_hub import snapshot_download
from mlx.utils import tree_flatten
from moth3 import QWEN, base_path, load3

ONNX, OUT = "onnx-community/Qwen3.5-0.8B-ONNX", "docs/model/plm33"
REVISION = "8fe9dbe3fb39fe902e18df9be84b6a0ac77ae0f6"
NAMES = {"attn": "self_attn", "gdn": "linear_attn"}
PIECE = 45_000_000


def quantize(w):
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
    for _, layer in brain[0].named_modules():
        for name, m in list(layer.children().items()):
            if hasattr(m, "fuse"):
                layer[name] = m.fuse()
    return dict(tree_flatten(brain[0].parameters()))


def main_layers(model):
    for n in model.graph.node:
        if n.op_type == "MatMulNBits" and "layers." in n.name:
            part = n.name.split("/")[2:-1]
            yield n, "language_model.model." + ".".join(NAMES.get(p, p) for p in part) + ".weight"


def original(name):
    src = snapshot_download(ONNX, revision=REVISION, allow_patterns=["onnx/decoder_model_merged_q4.onnx*", "onnx/embed_tokens_q4.onnx*", "*.json", "*.jinja"])
    model = onnx.load(f"{src}/onnx/{name}.onnx", load_external_data=False)
    data = np.memmap(f"{src}/onnx/{name}.onnx_data", mode="r")
    for t in model.graph.initializer:
        at = {e.key: e.value for e in t.external_data}
        if at:
            start = int(at.get("offset", 0))
            t.raw_data = data[start:start + int(at["length"])].tobytes()
            t.ClearField("external_data")
            t.ClearField("data_location")
    return src, model


def halve(model, node, at, split):
    inits, nodes = {t.name: t for t in model.graph.initializer}, []
    parts = [[], []]
    for name in [node.input[i] for i in at]:
        for i, half in enumerate(np.split(onnx.numpy_helper.to_array(inits[name]), 2, axis=split)):
            model.graph.initializer.append(onnx.numpy_helper.from_array(half.copy(), f"{name}_{i}"))
            parts[i].append(f"{name}_{i}")
        model.graph.initializer.remove(inits[name])
    for i in range(2):
        n = onnx.NodeProto()
        n.CopyFrom(node)
        n.name, n.output[0] = f"{node.name}_{i}", f"{node.output[0]}_{i}"
        for j, name in zip(at, parts[i]):
            n.input[j] = name
        for a in n.attribute:
            if a.name == "N":
                a.i //= 2
        nodes.append(n)
    nodes.append(onnx.helper.make_node("Concat", [n.output[0] for n in nodes], [node.output[0]], name=node.name + "_join", axis=-1))
    place = list(model.graph.node).index(node)
    model.graph.node.remove(node)
    for i, n in enumerate(nodes):
        model.graph.node.insert(place + i, n)


def save(model, name, out):
    piece, pos, f = 0, 0, None
    for t in model.graph.initializer:
        data = onnx.numpy_helper.to_array(t).tobytes()
        if len(data) < 1024:
            continue
        for_name = lambda i: f"{name}.onnx_data" + (f"_{i}" if i else "")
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
    with open(f"{out}/onnx/{name}.onnx", "wb") as g:
        g.write(model.SerializeToString())
    return piece + 1


def build(brain, out=OUT):
    src, model = original("decoder_model_merged_q4")
    ours, inits = weights(brain), {t.name: t for t in model.graph.initializer}
    changed = 0
    for node, name in main_layers(model):
        for tensor, new in zip(node.input[1:4], quantize(np.array(ours[name].astype(mx.float32)))):
            t = inits[tensor]
            old = onnx.numpy_helper.to_array(t)
            assert old.size == new.size and old.dtype == new.dtype, (tensor, old.shape, new.shape, old.dtype, new.dtype)
            t.CopyFrom(onnx.numpy_helper.from_array(new.reshape(old.shape), tensor))
        changed += 1
    assert changed == 186, changed
    halve(model, next(n for n in model.graph.node if n.name.startswith("/lm_head")), (1, 2, 3), 0)

    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out + "/onnx")
    pieces = {"decoder_model_merged": save(model, "decoder_model_merged_q4", out)}
    _, model = original("embed_tokens_q4")
    halve(model, model.graph.node[0], (0, 2, 3), 1)
    pieces["embed_tokens"] = save(model, "embed_tokens_q4", out)
    for name in ("tokenizer.json", "tokenizer_config.json", "generation_config.json", "chat_template.jinja"):
        shutil.copy(f"{src}/{name}", out)
    shutil.copy(f"{base_path(QWEN)}/LICENSE", out)
    config = json.load(open(f"{src}/config.json"))
    config["transformers.js_config"] = {"use_external_data_format": pieces}
    with open(f"{out}/config.json", "w") as g:
        json.dump(config, g, indent=1)
    sizes = [os.path.getsize(f"{out}/onnx/{x}") for x in os.listdir(out + "/onnx")]
    assert max(sizes) < 100_000_000, "a piece is too big for GitHub"
    print(f"{sum(pieces.values())} pieces, biggest {max(sizes) / 1e6:.0f} MB, {sum(sizes) / 1e6:.0f} MB in all")


def page():
    html = open("moth.html", encoding="utf-8").read()
    mark = '<meta charset="utf-8">'
    assert html.count(mark) == 1
    html = html.replace(mark, mark + '<meta name="moth-web">').replace("url(fonts/", "url(../fonts/").replace('import("./', 'import("../')
    os.makedirs("docs/chat", exist_ok=True)
    with open("docs/chat/index.html", "w", encoding="utf-8") as f:
        f.write(html)
    open("docs/.nojekyll", "w").close()


if __name__ == "__main__":
    page()
    build(load3())
    with open(f"{OUT}/NOTICE.txt", "w") as f:
        f.write("PLM 3.3, by Rigg Plop Labs, is a modified version of Qwen3.5-0.8B by the Qwen team at Alibaba Cloud.\n"
                "Changed files: the model weights (onnx/) were fine-tuned to give it PLM's personality, then compressed to 4 bits "
                "and split into pieces; config.json was edited to match.\nShared under the Apache License 2.0, see LICENSE.\n")
    print("Browser version is in docs/. Try it: python3 -m http.server 8001 -d docs")
