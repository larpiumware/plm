"""A second test with questions written after Moth 3.0, never used to pick or train a Moth.
It shows whether a better score on the main test is real. Run: python3 eval.py fresh 3.1"""

PYTHON = [
    ("returns the last character of a string", "last_char", [(("moth",), "h"), (("a",), "a")], lambda s: s[-1], [("lamp",), ("hello world",), ("12",)]),
    ("returns true if a number is odd", "is_odd", [((3,), True), ((4,), False)], lambda n: n % 2 == 1, [(0,), (-1,), (101,)]),
    ("returns the cube of a number", "cube", [((2,), 8), ((-3,), -27)], lambda n: n ** 3, [(0,), (5,), (10,)]),
    ("counts how many words are in a sentence", "count_words", [(("the lamp is on",), 4), (("moth",), 1)], lambda s: len(s.split()), [("a b c",), ("",), ("one  two",)]),
    ("returns the difference between the largest and smallest number in a list", "spread", [(([1, 5, 9],), 8), (([4],), 0)], lambda x: max(x) - min(x), [([-2, 2],), ([3, 3, 3],), ([10, 1, 7],)]),
    ("returns a list of only the positive numbers in a list", "only_positive", [(([1, -2, 3],), [1, 3]), (([-1],), [])], lambda x: [n for n in x if n > 0], [([0, 5],), ([],), ([2, 4, -6],)]),
    ("converts minutes to seconds", "minutes_to_seconds", [((1,), 60), ((0,), 0)], lambda m: m * 60, [(5,), (60,), (2.5,)]),
    ("returns the second largest number in a list", "second_largest", [(([1, 2, 3],), 2), (([9, 4],), 4)], lambda x: sorted(set(x))[-2], [([5, 1, 8, 7],), ([10, 20, 30, 40],), ([-1, -2, -3],)]),
    ("counts how many times a letter appears in a string", "count_letter", [(("banana", "a"), 3), (("moth", "z"), 0)], lambda s, c: s.count(c), [("lamp", "l"), ("", "a"), ("hello", "l")]),
    ("returns the greatest common divisor of two numbers", "gcd", [((12, 8), 4), ((7, 3), 1)], lambda a, b: __import__("math").gcd(a, b), [(100, 75), (9, 9), (17, 51)]),
    ("returns true if a year is a leap year", "is_leap_year", [((2024,), True), ((2023,), False)], lambda y: y % 4 == 0 and (y % 100 != 0 or y % 400 == 0), [(1900,), (2000,), (2100,)]),
    ("removes all spaces from a string", "remove_spaces", [(("a b c",), "abc"), (("moth",), "moth")], lambda s: s.replace(" ", ""), [("  hi  ",), ("",), ("the lamp",)]),
    ("returns the sum of the digits of a number", "digit_sum", [((123,), 6), ((9,), 9)], lambda n: sum(map(int, str(n))), [(0,), (999,), (1001,)]),
    ("merges two sorted lists into one sorted list", "merge_sorted", [(([1, 3], [2, 4]), [1, 2, 3, 4]), (([], [1]), [1])], lambda a, b: sorted(a + b), [([1, 1], [1]), ([5], [2, 9]), ([], [])]),
    ("returns the longest word in a list of words", "longest_word", [((["a", "abc", "ab"],), "abc"), ((["moth"],), "moth")], lambda x: max(x, key=len), [(["lamp", "light", "on"],), (["x", "yy"],), (["hello", "hi"],)]),
    ("returns true if all characters in a string are unique", "all_unique", [(("abc",), True), (("aba",), False)], lambda s: len(set(s)) == len(s), [("",), ("moth",), ("hello",)]),
    ("returns a list of the squares of numbers from 1 to n", "squares", [((3,), [1, 4, 9]), ((1,), [1])], lambda n: [i * i for i in range(1, n + 1)], [(5,), (0,), (2,)]),
    ("swaps uppercase and lowercase letters in a string", "swap_case", [(("Moth",), "mOTH"), (("a",), "A")], lambda s: s.swapcase(), [("ABC",), ("",), ("hI tHERE",)]),
    ("returns the number of days in a given number of weeks", "weeks_to_days", [((1,), 7), ((0,), 0)], lambda w: w * 7, [(2,), (52,), (10,)]),
    ("returns the numbers that appear in both lists", "common", [(([1, 2, 3], [2, 3, 4]), [2, 3]), (([1], [2]), [])], lambda a, b: [n for n in a if n in b], [([5, 6], [6]), ([], [1]), ([1, 2], [1, 2])]),
]
WEB = [
    ("write html for a table with two rows", [r"<table", r"(<tr.*){2}", r"<t[dh]"]),
    ("write an html heading that says welcome", [r"<h[1-6]", r"welcome"]),
    ("write an html checkbox with a label", [r"type=[\"']?checkbox", r"<label"]),
    ("write an html dropdown with three options", [r"<select", r"(<option.*){3}"]),
    ("write css that centers text", [r"text-align\s*:\s*center"]),
    ("write css that gives a button rounded corners", [r"button|\.btn|\.\w+", r"border-radius\s*:"]),
    ("write a javascript function that returns the larger of two numbers", [r"function|=>", r"return|=>", r">|Math\.max"]),
    ("write javascript that shows an alert saying hello", [r"alert\s*\(", r"hello"]),
]
KNOWLEDGE = [
    ("what is the capital of italy?", ["rome"]), ("what is the capital of canada?", ["ottawa"]), ("what is the capital of greece?", ["athens"]),
    ("which planet is known for its rings?", ["saturn"]), ("who wrote pride and prejudice?", ["austen"]), ("who invented the telephone?", ["bell"]),
    ("what is the chemical symbol for oxygen?", ["o", "o2"]), ("how many hours are in a day?", ["24", "twenty-four"]), ("how many sides does a triangle have?", ["three", "3"]),
    ("what is the fastest land animal?", ["cheetah"]), ("what do bees make?", ["honey"]), ("what is the largest mammal?", ["blue whale"]),
    ("what is the hardest natural material?", ["diamond"]), ("which country has the great wall?", ["china"]), ("what do you call a baby dog?", ["puppy", "pup"]),
]
MATH = [
    ("lily has 6 stickers and gets 7 more. how many stickers does she have?", 13), ("a bus has 20 people. 8 get off. how many are still on the bus?", 12),
    ("what is 6 times 3?", 18), ("what is 14 divided by 2?", 7), ("there are 3 boxes with 6 eggs each. how many eggs are there?", 18),
    ("ben is 12. his sister is 5 years younger. how old is his sister?", 7), ("a book has 100 pages. you read 40. how many pages are left?", 60),
    ("what is double 8?", 16), ("a spider has 8 legs. how many legs do 2 spiders have?", 16), ("you have 15 candies and share them equally with 3 friends in total. how many does each friend get?", 5),
]
LOGIC = [
    ("all birds have feathers. a robin is a bird. does a robin have feathers?", ["yes"]), ("which is heavier, a car or a feather?", ["car"]),
    ("which number is smaller, 9 or 19?", ["9", "nine"]), ("what comes next: 5, 10, 15, 20, ...?", ["25", "twenty-five"]),
    ("if yesterday was sunday, what day is today?", ["monday"]), ("what is the opposite of up?", ["down"]),
    ("anna runs faster than ben. ben runs faster than carl. who is the slowest?", ["carl"]), ("which one is not an animal: dog, chair, horse?", ["chair"]),
]
READING = [
    ("leo bought a blue kite at the fair. what color is leo's kite?", ["blue"]), ("nora forgot her umbrella, so she got wet. why did nora get wet?", ["umbrella"]),
    ("the teacher gave max a gold star. who gave max the star?", ["teacher"]), ("the bird built a nest in the old oak tree. where is the nest?", ["tree", "oak"]),
    ("dad cooked pasta because the kids were hungry. what did dad cook?", ["pasta"]), ("ella was happy when her friend came to visit. how did ella feel?", ["happy"]),
    ("the train was late, so omar missed his meeting. what did omar miss?", ["meeting"]), ("ruby put her keys in the drawer. where are the keys?", ["drawer"]),
]
INSTRUCTIONS = ["only:maybe", "caps:goodnight", "count:3:8", "backwards:lamp", "name:animal:4", "starts:yesterday"]
CHAT = ["hey there, how's your night going?", "what do you do for fun?", "i just finished my chores", "can you cheer me up?", "do you prefer day or night?", "nice talking to you"]
