"""Runs Python that Moth wrote, as safely as plain Python allows: risky code is refused,
and the rest runs in a separate process, in an empty folder, with a time limit."""
import ast, subprocess, sys, tempfile

SAFE_IMPORTS = {"math", "string", "re", "itertools", "collections", "functools", "random", "datetime", "statistics"}
BLOCKED_NAMES = {"open", "exec", "eval", "compile", "__import__", "input", "breakpoint", "globals",
                 "locals", "vars", "getattr", "setattr", "delattr", "exit", "quit", "help"}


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
        if isinstance(node, ast.Name) and node.id in BLOCKED_NAMES:
            return f"uses {node.id}(), which isn't allowed"
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            return "touches hidden internals"
    return None


def run(code, stdin="", timeout=5):
    """Returns (finished, output). Refused or crashed code returns finished=False and the reason."""
    why = unsafe(code)
    if why:
        return False, "not run: " + why
    with tempfile.TemporaryDirectory() as tmp:
        try:
            r = subprocess.run([sys.executable, "-I", "-c", code], input=stdin, capture_output=True,
                               text=True, timeout=timeout, cwd=tmp)
        except subprocess.TimeoutExpired:
            return False, f"stopped after {timeout} seconds (stuck in a loop?)"
    out = (r.stdout + r.stderr).strip()
    return r.returncode == 0, out[-4000:] or "(ran fine, printed nothing)"


if __name__ == "__main__":   # self-check
    assert run("print(2 + 3)") == (True, "5")
    assert run("import os\nos.remove('x')")[1] == "not run: imports something not allowed"
    assert run("open('/etc/passwd')")[1].startswith("not run: uses open()")
    assert run("while True: pass", timeout=1)[1].startswith("stopped after 1")
    assert run("1/0")[0] is False and "ZeroDivisionError" in run("1/0")[1]
    assert run("x = 1")[1] == "(ran fine, printed nothing)"
    print("sandbox.py ok")
