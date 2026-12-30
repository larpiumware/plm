"""Runs Python that Moth wrote: risky code is refused, and the rest runs in a separate process with a time limit,
where macOS itself blocks your files, the network and other programs."""
import ast, os, subprocess, sys, tempfile

SAFE_IMPORTS = {"math", "string", "re", "itertools", "collections", "functools", "random", "datetime", "statistics"}
BLOCKED_NAMES = {"open", "exec", "eval", "compile", "__import__", "input", "breakpoint", "globals",
                 "locals", "vars", "getattr", "setattr", "delattr", "exit", "quit", "help"}
SYSTEM = {"sys", "os", "builtins"}   # allowed modules carry these inside them, like statistics.sys
# the real wall: the checks in unsafe() only catch the obvious. Later rules win, so python can still read its own files
PROFILE = """(version 1)
(allow default)
(deny network*)
(deny file-write*)
(deny mach-lookup)
(deny process-fork)
(deny signal)
(deny file-read* (subpath "/Users") (subpath "/Volumes") (subpath "/private/tmp") (subpath "/private/var/folders"))
(allow file-read* (subpath (param "PYTHON")))
(deny process-exec*)
(allow process-exec* (subpath (param "PYTHON")))
"""


def unsafe(code):
    """Why Moth's code isn't safe to run, or None. Moth learned from real code, so it could write anything."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return f"broken python (line {e.lineno}: {e.msg})"
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            if any(m.split(".")[0] not in SAFE_IMPORTS for m in mods):
                return "imports something not allowed"
            if isinstance(node, ast.ImportFrom) and any(a.name.startswith("_") or a.name in SYSTEM for a in node.names):
                return "imports something not allowed"
        if isinstance(node, ast.Name) and node.id in BLOCKED_NAMES:
            return f"uses {node.id}(), which isn't allowed"
        if isinstance(node, ast.Name) and node.id.startswith("__") and node.id != "__name__":
            return "touches hidden internals"
        if isinstance(node, ast.Attribute) and node.attr in SYSTEM:
            return "touches the system"
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            return "touches hidden internals"
    return None


def isolated(program, stdin="", timeout=5):
    """Runs a Python program behind the wall. Raises TimeoutExpired if it takes too long."""
    if not os.path.exists("/usr/bin/sandbox-exec"):   # never run it without the wall
        raise RuntimeError("running PLM's code needs macOS")
    python = os.path.realpath(sys._base_executable)   # the plain one: env/ is in your files, which are blocked
    with tempfile.TemporaryDirectory() as tmp:
        return subprocess.run(["/usr/bin/sandbox-exec", "-D", "PYTHON=" + os.path.realpath(sys.base_prefix), "-p", PROFILE, python, "-I", "-c", program],
                              input=stdin, capture_output=True, text=True, timeout=timeout, cwd=tmp, env={})   # env={}: no keys or tokens from your shell


def run(code, stdin="", timeout=5):
    """Returns (finished, output). Refused or crashed code returns finished=False and the reason."""
    why = unsafe(code)
    if why:
        return False, "not run: " + why
    try:
        r = isolated(code, stdin, timeout)
    except subprocess.TimeoutExpired:
        return False, f"stopped after {timeout} seconds (stuck in a loop?)"
    except RuntimeError as e:
        return False, f"not run: {e}"
    out = (r.stdout + r.stderr).strip()
    return r.returncode == 0, out[-4000:] or "(ran fine, printed nothing)"


if __name__ == "__main__":   # self-check
    assert run("print(2 + 3)") == (True, "5")
    assert run("import os\nos.remove('x')")[1] == "not run: imports something not allowed"
    assert run("open('/etc/passwd')")[1].startswith("not run: uses open()")
    assert run("while True: pass", timeout=1)[1].startswith("stopped after 1")
    assert run("1/0")[0] is False and "ZeroDivisionError" in run("1/0")[1]
    assert run("x = 1")[1] == "(ran fine, printed nothing)"
    for sneaky in ("from random import _os", "from statistics import sys", "import statistics\nstatistics.sys", "__builtins__.open"):
        assert run(sneaky)[1].startswith("not run: "), sneaky
    assert run("for _ in range(2): pass\nif __name__ == '__main__': print('hi')") == (True, "hi")
    # the wall must hold even for code the checks above would miss
    here = os.path.abspath(__file__)
    for attack in (f"open({here!r}).read()", f"import os; os.listdir({os.path.dirname(here)!r})", "open('x', 'w')", f"open({here!r}, 'a')",
                   "import os; os.fork()", "import os; os.execv('/bin/ls', ['ls'])", "import subprocess; subprocess.run(['/bin/ls'])",
                   "import os; os.kill(os.getppid(), 0)", "import socket; socket.create_connection(('127.0.0.1', 9), 1)"):
        r = isolated(attack)
        assert r.returncode and "PermissionError" in r.stderr, (attack, r.stdout, r.stderr)
    print("sandbox.py ok")
