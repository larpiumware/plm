"""Practice problems for Moth 3.1. Every answer here was checked: code was run against a known solution,
facts agree with an answer a person wrote, and puzzles are made by code that knows the answer."""
import ast, json, random, re, subprocess, sys, tempfile, warnings
from concurrent.futures import ThreadPoolExecutor
import eval as main_test, eval_fresh
from eval import check_python
from sandbox import unsafe

warnings.simplefilter("ignore", SyntaxWarning)   # some of the example code has sloppy text in it
INPUTS = [[(n,) for n in (0, 1, 2, 5, 7, 12, 30)], [(s,) for s in ("hello", "", "a", "Racecar", "the quick brown fox", "42")],
          [(x,) for x in ([3, 1, 2], [], [5], [2, 2, 7, -1], [10, 20, 30, 40])], [(x,) for x in (["b", "a", "cc"], ["moth"], [])],
          [(1, 2), (5, 3), (10, 4), (7, 7), (0, 9)], [("hello", "l"), ("abc", "cab"), ("a", "b"), ("listen", "silent")],
          [([1, 2, 3], 2), ([5, 5], 5), ([4, 9, 1], 7)], [([1, 2, 3], [2, 3, 4]), ([], [1]), ([7], [7])], [("ab", 3), ("x", 1), ("moth", 0)],
          [(1, 2, 3), (5, 5, 5), (9, 4, 6)]]
SOLVE = """
import json, sys
code, name, groups = json.loads(sys.stdin.read())
ns = {}
exec(code, ns)
best = []
for group in groups:
    done = []
    for args in group:
        try:
            before = json.dumps(args)
            out = ns[name](*args)
            if out is not None and json.loads(json.dumps(out)) == out and json.dumps(args) == before:
                done.append([args, out])
        except Exception:
            pass
    if len(done) > len(best):
        best = done
print()
print(json.dumps(best))
"""


def solve(d):
    """(request, function name, checks) from a problem with a known solution, or None if it can't be checked."""
    code = d["output"]
    if d["input"] or unsafe(code):
        return None
    funcs = [n for n in ast.parse(code).body if isinstance(n, ast.FunctionDef)]
    if len(funcs) != 1 or not 1 <= len(funcs[0].args.args) <= 3 or funcs[0].args.defaults:
        return None
    name, n = funcs[0].name, len(funcs[0].args.args)
    with tempfile.TemporaryDirectory() as tmp:
        try:
            r = subprocess.run([sys.executable, "-I", "-c", SOLVE], input=json.dumps([code, name, [g for g in INPUTS if len(g[0]) == n]]),
                               capture_output=True, text=True, timeout=3, cwd=tmp)
            tests = json.loads(r.stdout.splitlines()[-1])
        except (subprocess.TimeoutExpired, ValueError, IndexError):
            return None
    if len(tests) < 3 or len({json.dumps(w) for _, w in tests}) < 2:   # a function that always says the same proves nothing
        return None
    return f"{d['instruction'].strip().rstrip('.')}. Call the function {name}.", name, tests


def same_as_test(p):
    """True if this is a test function in other words: it has the same name, or gives the same answers."""
    def agrees(f, args, want):
        try:
            return f(*args) == want
        except Exception:
            return False
    plain = lambda name: name.lower().replace("_", "")
    return any(plain(p[1]) == plain(name) or all(agrees(f, args, want) for args, want in p[2])
               for src in (main_test, eval_fresh) for _, name, _, f, _ in src.PYTHON)


def code_problems(in_test):
    data = [d for d in json.load(open("data/code_alpaca.json", encoding="utf-8")) if re.search(r"^def \w+\(", d["output"], re.M) and not in_test(d["instruction"])]
    with ThreadPoolExecutor(6) as pool:
        found = [p for p in pool.map(solve, data) if p and not same_as_test(p) and not in_test(p[0]) and not in_test(f"write a python function called {p[1]} that")]
    random.Random(0).shuffle(found)
    return found


def right_code(problem, answers):
    """The different answers that pass every check, shortest first."""
    _, name, tests = problem
    good = {a for a in answers if a and "```python" in a and check_python(a, name, tests)[0] == 1}
    return sorted(good, key=len)


def puzzles(n, seed=0):
    """Instructions and small logic problems, worded differently from the tests. The answer is always known."""
    r, out = random.Random(seed), []
    words = "river table cloud garden window silver music planet bridge pencil winter orange button castle market dragon summer yellow rocket basket flower button puzzle".split()
    short = "cat dog sun map pen cup box red ice jam fog tree door milk fish bird ship star snow frog".split()
    people = "Ava Noah Mia Liam Zoe Eli Ivy Finn Nina Hugo Rosa Theo".split()
    lists = {"fruits": "apple banana cherry grape mango peach pear plum".split(), "countries": "France Japan Brazil Kenya Canada Italy India".split(),
             "sports": "soccer tennis swimming basketball hockey running".split(), "vegetables": "carrot broccoli spinach potato onion pea".split()}
    days = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
    for _ in range(n):
        kind = r.randrange(9)
        if kind == 0:
            w = r.choice(words)
            out.append((r.choice([f"answer with just one word: {w}", f"respond only with {w}", f"type {w} and nothing else"]), w.capitalize()))
        elif kind == 1:
            w = r.choice(words)
            out.append((r.choice([f"write {w} in capitals", f"shout the word {w}", f"put {w} in uppercase"]), w.upper()))
        elif kind == 2:
            a, k = r.randint(1, 20), r.randint(4, 9)
            out.append((r.choice([f"list the numbers {a} through {a + k}", f"give me every number between {a} and {a + k}, including both"]), ", ".join(map(str, range(a, a + k + 1)))))
        elif kind == 3:
            w = r.choice(short)
            out.append((r.choice([f"spell {w} in reverse", f"what is {w} spelled backward?", f"reverse the letters of {w}"]), w[::-1]))
        elif kind == 4:
            c, k = r.choice(list(lists)), r.randint(2, 5)
            out.append((r.choice([f"give me {k} {c}", f"list {k} {c}"]), ", ".join(r.sample(lists[c], k)).capitalize() + "."))
        elif kind == 5:
            w = r.choice(["Sometimes", "Maybe", "Tomorrow", "Rain", "Music", "Every", "Nobody"])
            end = {"Sometimes": "I like to walk home the long way.", "Maybe": "we can try again in the morning.", "Tomorrow": "we are going to the beach.", "Rain": "fell on the roof all night.",
                   "Music": "makes the room feel warmer.", "Every": "student brought a book.", "Nobody": "knew where the key was."}[w]
            out.append((f"make a sentence whose first word is {w.lower()}", f"{w} {end}"))
        elif kind == 6:
            a, b, c = r.sample(people, 3)
            more, most, least = r.choice([("older", "oldest", "youngest"), ("stronger", "strongest", "weakest"), ("heavier", "heaviest", "lightest")])
            top = r.random() < 0.5
            q = f"{a} is {more} than {b}. {b} is {more} than {c}. which of them is the {most if top else least}?"
            out.append((q, f"{a if top else c} is the {most if top else least}. {a} is {more} than {b}, and {b} is {more} than {c}."))
        elif kind == 7:
            i = r.randrange(7)
            out.append(r.choice([(f"tomorrow is {days[i].lower()}. what is today?", f"Today is {days[i - 1]}."), (f"which day comes right after {days[i].lower()}?", f"{days[(i + 1) % 7]} comes right after {days[i]}.")]))
        else:
            thing, group, other = r.choice([("salmon", "fish", "bird"), ("oak", "tree", "metal"), ("violin", "instrument", "vehicle"), ("copper", "metal", "plant"), ("tulip", "flower", "tool"), ("hammer", "tool", "fruit")])
            yes = r.random() < 0.5
            out.append((f"a {thing} is a {group}. is a {thing} a {group if yes else other}?", f"Yes, a {thing} is a {group}." if yes else f"No, a {thing} is a {group}, not a {other}."))
    return list(dict.fromkeys(out))


if __name__ == "__main__":   # self-check
    p = solve({"instruction": "Double it.", "input": "", "output": "def double(n):\n    return n * 2"})
    assert p[1] == "double" and [[2], 4] in p[2]
    ok, bad = "```python\ndef double(n):\n    return n + n\n```", "```python\ndef double(n):\n    return n\n```"
    assert right_code(p, [ok, bad, None]) == [ok]
    assert same_as_test(solve({"instruction": "x", "input": "", "output": "def fac(n):\n    return 1 if n < 2 else n * fac(n - 1)"})) and not same_as_test(p)
    assert solve({"instruction": "x", "input": "", "output": "def f(n):\n    return 1"}) is None
    from train3 import in_test, test_questions, words
    tests = [words(q) for q in test_questions()]
    found = code_problems(lambda q: in_test(q, tests))
    print(len(found), "checkable coding problems;", len([q for q, _ in puzzles(400) if not in_test(q, tests)]), "puzzles")
    for q in found[:6]:
        print(q)
