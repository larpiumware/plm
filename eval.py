"""Scores how good Moth's answers are, from 0% to 100%, then opens a report in your browser.
  python3 eval.py 3.2            the newest Moth. Also works with 3.1, 3.0, 2.0, or lfm (the original LFM2.5)
  python3 eval.py 3.2 fresh      the second test, with questions no Moth was ever picked or trained on
  python3 eval.py 3.2 thinking   also tests with thinking on
  python3 eval.py compare        every tested Moth side by side, without testing again (add fresh for the second test)
Each question is asked 8 times and the scores are averaged, so luck matters less."""
import ast, difflib, json, math, os, re, subprocess, sys, tempfile, time, webbrowser
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
try:
    import torch
except ImportError:   # plain python3 has no torch: restart inside the project's env, which does
    env = os.path.join(HERE, "env", "bin", "python")
    if sys.executable == env or not os.path.exists(env):
        sys.exit("torch is missing. Install it with: pip install torch")
    os.execv(env, [env, __file__, *sys.argv[1:]])

from train import load_model, SAVE
from think import answer, think
import eval_fresh
from sandbox import unsafe

TRIES, TEMP = 8, 0.5
LEVELS = [("off", 1), ("some", 4), ("hard", 8)]   # same names as the chat's thinking slider

# ---------- the questions ----------
# python: (what it should do, function name, tests as (arguments, expected result))
PYTHON = [
    ("returns the reverse of a string", "reverse_string", [(("hello",), "olleh"), (("",), "")]),
    ("adds two numbers", "add", [((2, 3), 5), ((-1, 1), 0)]),
    ("multiplies two numbers", "multiply", [((4, 5), 20), ((0, 9), 0)]),
    ("returns the square of a number", "square", [((3,), 9), ((-4,), 16)]),
    ("returns true if a number is even", "is_even", [((4,), True), ((7,), False)]),
    ("returns the largest number in a list", "max_of_list", [(([3, 9, 2],), 9), (([-5, -1],), -1)]),
    ("returns the smallest number in a list", "min_of_list", [(([3, 9, 2],), 2), (([-5, -1],), -5)]),
    ("returns the sum of a list of numbers", "sum_list", [(([1, 2, 3],), 6), (([],), 0)]),
    ("returns the average of a list of numbers", "average", [(([2, 4, 6],), 4), (([5],), 5)]),
    ("returns the length of a string", "string_length", [(("moth",), 4), (("",), 0)]),
    ("returns the first character of a string", "first_char", [(("moth",), "m"), (("a",), "a")]),
    ("counts the vowels in a string", "count_vowels", [(("hello",), 2), (("sky",), 0)]),
    ("returns the factorial of n", "factorial", [((5,), 120), ((0,), 1)]),
    ("returns the nth fibonacci number", "fibonacci", [((0,), 0), ((10,), 55)]),
    ("checks if a string is a palindrome", "is_palindrome", [(("racecar",), True), (("moth",), False)]),
    ("checks if a number is prime", "is_prime", [((7,), True), ((8,), False), ((2,), True)]),
    ("converts celsius to fahrenheit", "celsius_to_fahrenheit", [((0,), 32), ((100,), 212)]),
    ("capitalizes the first letter of every word", "capitalize_words", [(("hello world",), "Hello World")]),
    ("removes duplicates from a list", "remove_duplicates", [(([1, 2, 2, 3, 1],), [1, 2, 3])]),
    ("returns a string repeated n times", "repeat_string", [(("ab", 3), "ababab"), (("x", 0), "")]),
]

# more checks for each function: (a version that is known to be right, more things to try it on)
MORE = {
    "reverse_string": (lambda s: s[::-1], ["a", "lamp on", "racecar"]), "add": (lambda a, b: a + b, [(0, 0), (1.5, 2), (100, -50)]),
    "multiply": (lambda a, b: a * b, [(-2, 3), (7, 7), (0.5, 4)]), "square": (lambda n: n * n, [0, 12, 1.5]),
    "is_even": (lambda n: n % 2 == 0, [0, -2, 101]), "max_of_list": (max, [[1], [2, 2, 2], [0, 100, 50]]), "min_of_list": (min, [[1], [2, 2, 2], [0, 100, 50]]),
    "sum_list": (sum, [[5], [-1, 1], [10, 20, 30, 40]]), "average": (lambda x: sum(x) / len(x), [[1, 2], [0, 0, 0], [10, 20, 40, 50]]),
    "string_length": (len, ["a", "hello world", "  "]), "first_char": (lambda s: s[0], ["lamp", "9 lives", "Zed"]),
    "count_vowels": (lambda s: sum(c in "aeiouAEIOU" for c in s), ["AEIOU", "", "moth lamp"]), "factorial": (lambda n: math.factorial(n), [1, 3, 10]),
    "fibonacci": (lambda n: FIB[n], [1, 2, 7]), "is_palindrome": (lambda s: s == s[::-1], ["a", "noon", "lamps"]),
    "is_prime": (lambda n: n > 1 and all(n % i for i in range(2, n)), [1, 9, 97]), "celsius_to_fahrenheit": (lambda c: c * 9 / 5 + 32, [-40, 37, 20]),
    "capitalize_words": (lambda s: s.title(), ["moth", "the lamp is on", "a b"]), "remove_duplicates": (lambda x: list(dict.fromkeys(x)), [[], [5, 5, 5], [3, 1, 3, 2]]),
    "repeat_string": (lambda s, n: s * n, [("a", 5), ("lamp ", 2), ("", 3)]),
}
FIB = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55]
PYTHON = [(d, n, tests, MORE[n][0], [a if isinstance(a, tuple) else (a,) for a in MORE[n][1]]) for d, n, tests in PYTHON]

# html, css and javascript: (request, things the answer must contain, as regular expressions)
WEB = [
    ("write an html button that says click me", [r"<button", r"click me"]),
    ("write an html link to google.com", [r"<a\b", r"href", r"google"]),
    ("write an html page with a title", [r"<title>"]),
    ("write an html list with three items", [r"<[uo]l", r"(<li.*){3}"]),
    ("write an html form with a text input", [r"<form", r"<input"]),
    ("write an html image tag", [r"<img", r"src"]),
    ("write css that makes text red", [r"color\s*:", r"red|#f00|#ff0000|rgb\(255,\s*0,\s*0\)"]),
    ("write a javascript function that adds two numbers", [r"function|=>", r"return", r"\+"]),
]

# knowledge: (question, accepted answers)
KNOWLEDGE = [
    ("what is the capital of france?", ["paris"]),
    ("what is the capital of japan?", ["tokyo"]),
    ("what is the largest planet in our solar system?", ["jupiter"]),
    ("which planet is known as the red planet?", ["mars"]),
    ("how many days are in a week?", ["seven", "7"]),
    ("how many continents are there?", ["seven", "7"]),
    ("how many legs does a spider have?", ["eight", "8"]),
    ("what color is the sky on a clear day?", ["blue"]),
    ("who wrote romeo and juliet?", ["shakespeare"]),
    ("who painted the mona lisa?", ["da vinci", "leonardo"]),
    ("what is h2o?", ["water"]),
    ("what is the largest ocean on earth?", ["pacific"]),
    ("what gas do plants take in from the air?", ["carbon dioxide", "co2"]),
    ("what is the tallest animal?", ["giraffe"]),
    ("at what temperature in celsius does water freeze?", ["0", "zero"]),
]

# ---------- the reasoning test ----------
WORDS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()


def number(n):
    """Accept the number as digits or as a word."""
    return [str(n)] + ([WORDS[n]] if n < len(WORDS) else [])


# math word problems: (question, the answer)
MATH = [
    ("tom has 3 apples and buys 2 more. how many apples does he have now?", 5),
    ("a box has 10 pencils. you take out 4. how many pencils are left?", 6),
    ("what is 7 plus 8?", 15),
    ("sara is 8 years old. her brother is 3 years older. how old is her brother?", 11),
    ("there are 4 cats and each cat has 4 legs. how many legs are there in total?", 16),
    ("what is half of 20?", 10),
    ("a pizza has 8 slices. you eat 3. how many slices are left?", 5),
    ("a train goes 60 miles in one hour. how far does it go in 2 hours?", 120),
    ("you have 2 bags with 5 marbles in each. how many marbles do you have?", 10),
    ("what is 9 minus 4?", 5),
]

# logic: (question, accepted answers)
LOGIC = [
    ("all cats are animals. tom is a cat. is tom an animal?", ["yes"]),
    ("if it rains, the ground gets wet. it is raining. is the ground wet?", ["yes"]),
    ("which is bigger, an elephant or a mouse?", ["elephant"]),
    ("which number is larger, 15 or 51?", ["51"]),
    ("what comes next: 2, 4, 6, 8, ...?", ["10", "ten"]),
    ("if today is monday, what day is tomorrow?", ["tuesday"]),
    ("what is the opposite of hot?", ["cold"]),
    ("sam is taller than max. max is taller than leo. who is the tallest?", ["sam"]),
    ("a dog is a mammal. is a dog a fish?", ["no"]),
    ("which one is not a fruit: apple, banana, carrot?", ["carrot"]),
]

# reading: (short text and a question about it, accepted answers)
READING = [
    ("mia has a red bike. she rides it to school every day. what color is mia's bike?", ["red"]),
    ("the dog barked at the mailman. who did the dog bark at?", ["mailman"]),
    ("sam went to the store to buy milk. why did sam go to the store?", ["milk"]),
    ("lily planted a seed. after a week, a small green plant grew. what did lily plant?", ["seed"]),
    ("ben was sad because he lost his toy. how did ben feel?", ["sad"]),
    ("the cat slept on the warm blanket all afternoon. where did the cat sleep?", ["blanket"]),
    ("anna baked cookies for her grandma's birthday. who were the cookies for?", ["grandma"]),
    ("it was snowing, so jack wore his big coat. why did jack wear his coat?", ["snow", "snowing", "cold"]),
]


def follow(rule, t):
    """How well a reply follows an instruction: (0 to 1, why)."""
    kind, *a = rule.split(":")
    words = re.findall(r"[a-z']+", t.lower())
    if kind == "only":   # full marks for just the word, less the more it adds
        return (1 / len(words) if a[0] in words else 0), f"{len(words)} words, wanted only {a[0]}"
    if kind == "caps":
        return (1 if a[0].upper() in t else 0), f"looked for {a[0].upper()}"
    if kind == "count":
        want = [str(n) for n in range(int(a[0]), int(a[1]) + 1)]
        got = re.findall(r"\d+", t)
        return difflib.SequenceMatcher(None, want, got).ratio(), f"counted {' '.join(got[:12])}"
    if kind == "backwards":
        want = a[0][::-1]
        near = max((difflib.SequenceMatcher(None, want, w).ratio() for w in words if w != a[0]), default=0)
        return (1 if want in words else near / 2), f"wanted {want}"
    if kind == "name":
        found = set(words) & NAMES[a[0]] | {w[:-1] for w in words} & NAMES[a[0]]
        return min(len(found) / int(a[1]), 1), f"named {len(found)}"
    return (1 if words[:1] == [a[0]] else 0), f"should start with {a[0]}"


def ask(rule):
    """The instruction as Moth reads it."""
    kind, *a = rule.split(":")
    return {"only": "reply with only the word {0}", "caps": "say {0} in all capital letters", "count": "count from {0} to {1}",
            "backwards": "write the word {0} backwards", "name": "name {1} {0}s", "starts": "write a sentence that starts with the word {0}"}[kind].format(*a)


NAMES = {"color": set("red blue green yellow orange purple pink black white brown gray grey gold silver teal violet indigo".split()),
         "animal": set("dog cat horse cow pig sheep goat lion tiger bear elephant giraffe zebra monkey wolf fox rabbit mouse rat deer duck chicken bird eagle owl penguin fish shark whale dolphin snake frog turtle lizard crocodile kangaroo koala panda cheetah leopard hippo rhino camel bee ant moth butterfly spider".split())}
INSTRUCTIONS = ["only:yes", "caps:hello", "count:1:5", "backwards:moth", "name:color:3", "starts:today"]

# chat: no single right answer, so this checks the reply reads like real English
CHAT = ["hi! who are you?", "how are you today?", "tell me a joke", "what's your favorite color?",
        "can you help me with my homework?", "thanks for your help!"]

# ---------- checking answers ----------
RUNNER = """
import json, sys
code, name, tests = json.loads(sys.stdin.read())
ns = {}
exec(code, ns)
funcs = [v for k, v in ns.items() if callable(v) and getattr(v, "__module__", None) is None and not k.startswith("_")]
f = ns.get(name) or (funcs[0] if len(funcs) == 1 else None)
right, why = 0, "no function named " + name
if f:
    why = ""
    for args, want in tests:
        try:
            got = f(*args)
            ok = abs(got - want) < 1e-6 if type(got) is float or type(want) is float else got == want
        except Exception as e:
            got, ok = type(e).__name__, False
        right += bool(ok)
        if not ok and not why:
            why = f"{name}{tuple(args)} gave {got!r}"[:150] + f", expected {want!r}"
print()
print(json.dumps([bool(f), right, why]))
"""


def code_part(text):
    m = re.search(r"```(?:python|py)?\n(.*?)```", text, re.S)
    return m.group(1) if m else text


def check_python(text, name, tests):
    """10% for code that runs, 10% for having the function, 80% for the share of checks it passes."""
    code = code_part(text)
    why = unsafe(code)
    if why:
        return 0, why
    with tempfile.TemporaryDirectory() as tmp:   # run it apart from everything, with a time limit
        try:
            r = subprocess.run([sys.executable, "-I", "-c", RUNNER], input=json.dumps([code, name, tests]),
                               capture_output=True, text=True, timeout=5, cwd=tmp)
        except subprocess.TimeoutExpired:
            return 0.1, "took too long (stuck in a loop?)"
    if r.returncode:
        return 0, "crashed: " + (r.stderr.strip().splitlines() or ["?"])[-1][:120]
    has, right, why = json.loads(r.stdout.splitlines()[-1])
    return 0.1 + 0.1 * has + 0.8 * right / len(tests), f"passed {right} of {len(tests)} checks" + (f": {why}" if why else "")


def check_web(text, needs):
    missing = [n for n in needs if not re.search(n, text, re.I | re.S)]
    return 1 - len(missing) / len(needs), "missing " + ", ".join(missing) if missing else "has everything needed"


def check_knowledge(text, accepted):
    t = text.lower()
    ok = any(re.search(r"\b" + re.escape(a) + r"\b", t) for a in accepted)
    return float(ok), f"mentions {accepted[0]}" if ok else f"doesn't mention {' or '.join(accepted)}"


COMMON = set()


def check_chat(text):
    """Real words, times how much of it isn't repeated, times how close it is to chat length."""
    if not COMMON:   # real English words: from the stories and the everyday-question answers
        for f in ["stories.txt", "data/dolly.jsonl"]:
            if os.path.exists(f):
                COMMON.update(re.findall(r"[a-z']+", open(f, encoding="utf-8", errors="ignore").read().lower()))
        COMMON.update(["moth", "lamp", "lamps"])
    words = re.findall(r"[a-z']+", text.lower().replace("\u2019", "'"))
    if not words:
        return 0, "said nothing"
    known = sum(w in COMMON for w in words) / len(words)
    lines = [l.strip() for l in re.split(r"[.!?\n]", text) if l.strip()]
    fresh, short = len(set(lines)) / max(len(lines), 1), min(1, 400 / len(text))
    return known * fresh * short, f"{known:.0%} real words, {fresh:.0%} not repeated, {len(text)} characters"


# ---------- all the moths side by side ----------
MODELS = [("plm 2.0", "2.0"), ("original lfm2.5", "lfm"), ("plm 3.0", "3.0"), ("plm 3.1", "3.1"), ("plm 3.2", "3.2")]


def compare(fresh=""):
    """One report with a column per model, from the saved reports. Thinking is off, so it's the same test for each."""
    models = [(name, json.load(open(p))) for name, v in MODELS if os.path.exists(p := f"eval_report_{v}{fresh}.json")]
    if not models:
        sys.exit("Nothing to compare yet. Run: python3 eval.py 3.1")
    results = [{**q, "levels": {name: rep["results"][i]["levels"]["off"] for name, rep in models}} for i, q in enumerate(models[0][1]["results"])]
    assert all(rep["results"][i]["question"] == q["question"] for _, rep in models for i, q in enumerate(results)), "the reports are from different tests"
    save({"model": "every plm" + (" (fresh questions)" if fresh else ""), "step": 0, "compare": True, "date": time.strftime("%Y-%m-%d %H:%M"), "seconds": 0,
          "levels": [n for n, _ in models], "kinds": models[0][1]["kinds"], "results": results}, "eval_compare" + fresh)
    for n, _ in models:
        print(f"  {n:16} {average(r['levels'][n]['score'] for r in results):.2%}")


def average(scores):
    scores = list(scores)
    return sum(scores) / len(scores)


def save(report, name):
    with open(name + ".json", "w") as f:
        json.dump(report, f, indent=1)
    page = open("eval_page.html", encoding="utf-8").read()
    data = json.dumps(report).replace("</", "<\\/")   # keep answers from closing the script tag
    with open(name + ".html", "w", encoding="utf-8") as f:
        f.write(page.replace("%%MODEL%%", report["model"]).replace("%%DATA%%", data))


# ---------- running everything ----------
KINDS = [["python", "python", "checks passed when run"], ["web", "html, css & js", "right parts"], ["knowledge", "knowledge", "right answers"],
         ["chat", "chat", "reads like english"], ["math", "math", "right answers"], ["logic", "logic", "right answers"],
         ["reading", "reading", "right answers"], ["instructions", "instructions", "followed"]]


def questions(src):
    """(kind, question, check) for every question in the main test or the fresh one."""
    fact = lambda accepted: lambda t: check_knowledge(t, accepted)
    return ([("python", f"write a python function called {n} that {d}", lambda t, n=n, ts=ts + [(a, f(*a)) for a in more]: check_python(t, n, ts))
             for d, n, ts, f, more in src.PYTHON]
            + [("web", q, lambda t, ns=ns: check_web(t, ns)) for q, ns in src.WEB]
            + [("knowledge", q, fact(a)) for q, a in src.KNOWLEDGE] + [("chat", q, check_chat) for q in src.CHAT]
            + [("math", q, fact(number(n))) for q, n in src.MATH] + [("logic", q, fact(a)) for q, a in src.LOGIC]
            + [("reading", q, fact(a)) for q, a in src.READING] + [("instructions", ask(i), lambda t, i=i: follow(i, t)) for i in src.INSTRUCTIONS])


def main():
    fresh = "_fresh" if "fresh" in sys.argv else ""
    if "compare" in sys.argv:
        compare(fresh)
        return webbrowser.open("file://" + os.path.abspath(f"eval_compare{fresh}.html"))
    version = next((v for v in ("3.1", "3.0", "2.0", "lfm") if v in sys.argv), "3.2")
    label = next(n for n, v in MODELS if v == version)
    if version == "2.0":
        if not os.path.exists(SAVE):
            sys.exit("No trained plm 2.0 yet. Run: python3 train.py")
        model, reply_to, seed = load_model()[0], answer, torch.manual_seed
        step = torch.load(SAVE, map_location="cpu")["step"]
    else:
        import mlx.core as mx
        from moth3 import ADAPTERS, answer3, load3, samples
        folder = ADAPTERS.get(version)   # none for the original
        if folder and not os.path.exists(folder + "/adapters.safetensors"):
            sys.exit(f"No trained plm {version} yet. Run: python3 train3.py")
        model, reply_to, seed = load3(folder), answer3, mx.random.seed
        step = json.load(open(folder + "/adapter_config.json"))["iters"] if folder else 0
    tasks = questions(eval_fresh if fresh else sys.modules[__name__])
    start = time.time()
    print(f"Testing {label} on {len(tasks)} questions, {TRIES} tries each")
    seed(0)
    if version == "2.0":
        tries = []
        for i, (_, q, _) in enumerate(tasks):
            for event in think(model, [], q, drafts=TRIES, temp=TEMP):
                pass
            tries.append([x["text"] for x in event["ideas"]])
            print(f"\r  {i + 1}/{len(tasks)}  ", end="", flush=True)
        print()
    else:
        tries = samples(model, [q for _, q, _ in tasks], TRIES, TEMP)
    results = []
    with ThreadPoolExecutor(4) as pool:   # python answers run as separate programs, so a few can be checked at once
        for (kind, q, check), texts in zip(tasks, tries):
            graded = [(*g, t) for g, t in zip(pool.map(check, texts), texts)]
            mean = average(g[0] for g in graded)
            typical = min(graded, key=lambda g: abs(g[0] - mean))   # the report shows the answer closest to the average
            results.append({"kind": kind, "question": q, "levels": {"off": {
                "score": mean, "tries": [round(g[0], 4) for g in graded], "why": typical[1], "answer": typical[2]}}})
    levels = LEVELS if "thinking" in sys.argv else LEVELS[:1]
    for name, drafts in levels[1:]:
        for (_, q, check), row in zip(tasks, results):
            text = reply_to(model, [], q, drafts=drafts)[0]
            score, why = check(text)
            row["levels"][name] = {"score": score, "why": why, "answer": text}

    report = {"model": label, "step": step, "date": time.strftime("%Y-%m-%d %H:%M"), "seconds": round(time.time() - start),
              "levels": [n for n, _ in levels], "kinds": KINDS, "results": results}
    save(report, f"eval_report_{version}{fresh}")
    for name, _ in levels:
        for kind, _, _ in KINDS:
            print(f"  {kind:13} {average(r['levels'][name]['score'] for r in results if r['kind'] == kind):.2%}")
        print(f"  {'TOTAL':13} {average(r['levels'][name]['score'] for r in results):.2%}  (thinking {name})")
    webbrowser.open("file://" + os.path.abspath(f"eval_report_{version}{fresh}.html"))


if __name__ == "__main__":
    main()
