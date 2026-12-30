"""Talk to Moth through moth.html. Run: python3 chat.py"""
import json, os, random, re, sys, urllib.error, urllib.parse, urllib.request, webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
try:
    import torch
except ImportError:   # plain python3 has no torch: restart inside the project's env, which does
    env = os.path.join(HERE, "env", "bin", "python")
    if sys.executable == env or not os.path.exists(env):
        sys.exit("torch is missing. Install it with: pip install torch")
    os.execv(env, [env, __file__, *sys.argv[1:]])

from mini import Moth, device, talk
from train import load_model, SAVE
from think import think
import sandbox

PORT = 8000
MAX_DRAFTS = 16   # the thinking slider goes up to this many drafts


def tool(t, off=()):
    """Things plain code does better than a tiny model. off: the ones turned off in settings."""
    m = "calc" not in off and re.search(r"(-?\d+(?:\.\d+)?)\s*([-+*/x])\s*(-?\d+(?:\.\d+)?)", t)
    if m:
        x, op, y = float(m[1]), m[2], float(m[3])
        if op == "/" and y == 0:
            return "can't divide by zero."
        r = x + y if op == "+" else x - y if op == "-" else x / y if op == "/" else x * y
        return f"{r:g}"
    if "clock" not in off and re.search(r"\btime\b", t) and "what" in t:
        return datetime.now().strftime("it's %H:%M.")
    if "clock" not in off and re.search(r"\b(date|day)\b", t) and "what" in t:
        return datetime.now().strftime("it's %A, %B %d.")
    if "chance" in off:
        return
    if "coin" in t:
        return random.choice(["heads!", "tails!"])
    if "dice" in t or "roll" in t.split():
        return f"you rolled a {random.randint(1, 6)}."


brain = {}


def moth_one(text):
    """Moth 1.0, the first version: answers from the few chats it was taught, without thinking."""
    if not os.path.exists("chat.pt"):
        yield {"type": "done", "ideas": [], "reply": "plm 1.0's brain (chat.pt) is missing. teach it with: python3 teach.py"}
        return
    if "one" not in brain:
        brain["one"] = Moth().to(device)
        brain["one"].load_state_dict(torch.load("chat.pt", map_location=device))
    yield {"type": "step", "text": "I'm plm 1.0, the first version. I don't think ahead or remember the chat, I just answer from the few things I was taught."}
    prompt = f"U: {text.lower().strip()[:80]}\nM:"
    yield {"type": "context", "text": prompt, "tokens": len(prompt.encode()), "limit": brain["one"].pos.num_embeddings}
    out = talk(brain["one"], prompt, length=70, temp=0.4)[len(prompt):].split("\n")[0].strip()
    yield {"type": "done", "reply": out or "...", "ideas": []}


def wake_three(version):
    """Loads a moth 3 if it isn't already awake, or if it learned something new."""
    from moth3 import ADAPTERS, load3
    which = (version, os.path.getmtime(ADAPTERS[version] + "/adapters.safetensors"))
    if brain.get("which3") != which:
        brain.update(three=load3(ADAPTERS[version]), which3=which)
    return brain["three"]


def moth_three(text, drafts, history, version, extra):
    """The moth 3 versions: LFM2.5-350M with Moth's personality trained on top."""
    try:
        from moth3 import think3
        three = wake_three(version)
    except ImportError:
        yield {"type": "done", "ideas": [], "reply": "plm 3 needs mlx-lm. install it with: env/bin/python -m pip install mlx-lm"}
        return
    except FileNotFoundError:
        yield {"type": "done", "ideas": [], "reply": f"plm {version} isn't trained yet. train it with: python3 train3.py"}
        return
    yield from think3(three, history, text, drafts, **extra)


def title(question, answer):
    """A name for the chat, written by whichever moth 3 is awake. Empty if there isn't one: the page keeps your first words."""
    try:
        from moth3 import title3
        return title3(brain.get("three") or wake_three("3.2"), question, answer)
    except (ImportError, FileNotFoundError):
        return ""


def renamed(event):
    """The versions before 3.2 were trained when plm was called moth, so their name is corrected in what they say."""
    fix = lambda t: re.sub(r"(?i)\b(i'm|i am|name is|just) moth\b|^moth(?=[.,!])", lambda m: f"{m[1]} plm" if m[1] else "plm", t)
    if "reply" in event:
        event = {**event, "reply": fix(event["reply"])}
    if "ideas" in event:
        event = {**event, "ideas": [{**i, "text": fix(i["text"])} if isinstance(i, dict) else fix(i) for i in event["ideas"]]}
    return event


def reply(text, drafts, history, model="2.0", off=(), extra={}):
    """Yields Moth's thinking as it happens, ending with a 'done' event that holds the answer."""
    if len(text) < 40 and not extra.get("after"):   # short questions only, so code like "x = 2*3" still goes to Moth
        quick = tool(text.lower().strip(), off)
        if quick:
            yield {"type": "step", "text": "This is a quick question my built-in tools answer exactly, so there's no need to guess."}
            yield {"type": "done", "reply": quick, "ideas": []}
            return
    if model == "1.0":
        yield from moth_one(text)
        return
    if model in ("3.0", "3.1", "3.2"):
        yield from moth_three(text, drafts, history, model, extra)
        return
    if not os.path.exists(SAVE):
        yield {"type": "done", "ideas": [],
               "reply": "i'm still training. my first save comes a few minutes after training starts (python3 train.py)."}
        return
    if brain.get("mtime") != os.path.getmtime(SAVE):   # pick up newer saves while training runs
        yield {"type": "step", "text": "loading my newest brain from training"}
        brain.update(mtime=os.path.getmtime(SAVE), model=load_model()[0])
    yield from think(brain["model"], history, text, drafts=drafts)


class NoRedirect(urllib.request.HTTPRedirectHandler):   # a redirect could carry your key to another server
    def redirect_request(self, *a):
        return None


def mcp(url, headers, body):
    """Passes one message on to an MCP server, because many of them don't answer web pages."""
    u = urllib.parse.urlsplit(url)
    if not (u.scheme == "https" or u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1", "::1")):
        return {"error": "The address must start with https://, or be on this computer."}
    keep = {k: str(v) for k, v in headers.items() if k in ("Content-Type", "Accept", "Authorization", "Mcp-Session-Id", "MCP-Protocol-Version")}
    want = json.loads(body).get("id")
    try:
        r = urllib.request.build_opener(NoRedirect).open(urllib.request.Request(url, body.encode(), {**keep, "User-Agent": "plm"}), timeout=30)
    except urllib.error.HTTPError as e:
        r = e
    except (OSError, ValueError):
        return {"error": "Couldn't reach it. Check the address, and that it's running."}
    with r:
        kind, text = r.headers.get("Content-Type") or "", b""
        try:
            if "event-stream" in kind:   # may stay open after our answer, so stop there
                for line in r:
                    text += line
                    if len(text) > 2_000_000 or line.startswith(b"data:") and f'"id":{want}' in line.decode("utf-8", "replace").replace(" ", "") and (b'"result"' in line or b'"error"' in line):
                        break
                text += b"\n\n"
            else:
                text = r.read(2_000_000)
        except OSError:
            return {"error": "It stopped answering."}
        return {"status": r.status, "session": r.headers.get("Mcp-Session-Id"), "type": kind, "text": text.decode("utf-8", "replace")}


class Handler(BaseHTTPRequestHandler):
    def send(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind if kind.startswith("font/") else kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        name = self.path.split("?")[0]
        if name == "/":
            path, kind = "moth.html", "text/html"
        elif name in ("/eyes.js", "/mcp.js"):
            path, kind = "docs" + name, "text/javascript"
        elif re.fullmatch(r"/fonts/[\w-]+\.woff2", name):
            path, kind = "docs" + name, "font/woff2"
        else:   # only these files, never anything else in the folder
            return self.send_error(404)
        try:
            with open(path, "rb") as f:
                self.send(f.read(), kind)
        except FileNotFoundError:
            self.send_error(404)

    def do_POST(self):
        # json only, and only from moth's own page: stops other websites from using /run on your Mac
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        host, origin = self.headers.get("Host", ""), self.headers.get("Origin")
        if (self.headers.get("Content-Type") != "application/json" or host not in hosts
                or (origin and origin != "http://" + host)):
            return self.send_error(403)
        try:
            data = json.loads(self.rfile.read(min(int(self.headers["Content-Length"]), 400_000)))
        except Exception:
            return self.send_error(400)
        if self.path == "/run":   # the run button on python code
            ok, out = sandbox.run(str(data.get("code", ""))[:20_000])
            return self.send(json.dumps({"ok": ok, "output": out}).encode(), "application/json")
        if self.path == "/mcp":
            try:
                out = mcp(str(data["url"]), dict(data["headers"]), str(data["body"]))
            except (KeyError, TypeError, ValueError, AttributeError):
                return self.send_error(400)
            return self.send(json.dumps(out).encode(), "application/json")
        if self.path == "/title":   # names a new chat after its first answer
            name = title(str(data.get("question", ""))[:1000], str(data.get("reply", ""))[:1000])
            return self.send(json.dumps({"title": name}).encode(), "application/json")
        if self.path == "/feedback":   # good / bad / corrected answers, for learn.py
            entry = {k: str(data.get(k, ""))[:4000] for k in ("question", "answer", "rating", "correction")}
            if entry["rating"] not in ("good", "bad", "teach") or not entry["question"]:
                return self.send_error(400)
            os.makedirs("data", exist_ok=True)
            with open("data/feedback.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
            return self.send(b'{"saved": true}', "application/json")
        try:
            history = [[str(w), str(t)[:3000]] for w, t in data.get("history", [])[-10:]]
            drafts = min(max(int(data.get("drafts", 1)), 1), MAX_DRAFTS)
            off = {str(t) for t in data.get("off", [])}
            text = str(data["text"])[:8000]   # room for what was in a file or picture
            tools = [t for t in data.get("tools", []) if isinstance(t, dict)][:8]
            extra = {"tools": tools or None, "system": str(data.get("system", ""))[:6000],
                     "after": [[str(w), str(t)[:6000]] for w, t in data.get("after", [])[-20:]]}
            model = data.get("model") if data.get("model") in ("1.0", "3.0", "3.1", "3.2") else "2.0"
        except Exception:
            return self.send_error(400)
        self.send_response(200)   # one JSON line per update, so the page can show thinking live
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.end_headers()
        try:
            for event in reply(text, drafts, history, model, off, extra):
                self.wfile.write(json.dumps(event if model == "3.2" else renamed(event)).encode() + b"\n")
        except (BrokenPipeError, ConnectionResetError):
            pass   # the page was closed mid-answer
        except Exception as e:
            self.wfile.write(json.dumps({"type": "done", "reply": f"something broke: {e}", "ideas": []}).encode() + b"\n")


if __name__ == "__main__":
    app = "--app" in sys.argv   # started by the desktop app, which has its own window and its own port
    port = 8377 if app else PORT
    server = HTTPServer(("127.0.0.1", port), Handler)
    print(f"plm is at http://127.0.0.1:{port}", flush=True)
    if not app:
        webbrowser.open(f"http://127.0.0.1:{port}")
    server.serve_forever()
