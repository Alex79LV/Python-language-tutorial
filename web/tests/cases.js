/* Случаи проверки окружения: Pyodide должен вести себя как эталонный CPython.

   Эталонный вывод этих программ страница /tests/ получает у локального сервера (/api/run),
   а не хранит: так случаи проверяют и сам запускатель web/py/runner.py.
   Каждый случай: {name, code, stdin?, args?, files?}. */
'use strict';
window.PY_CASES = [
  { name: 'env-print-input', code: 'print("hi")\nname = input("Name: ")\nprint("Hello,", name)\n', stdin: 'Ada\n' },
  { name: 'env-input-eof', code: 'a = input()\nb = input()\n', stdin: 'only one\n' },
  { name: 'env-argv-exit', code: 'import sys\nprint(sys.argv)\nsys.exit(3)\n', args: ['-n', '5'] },
  { name: 'env-exit-text', code: 'import sys\nsys.exit("bad input")\n' },
  { name: 'env-traceback', code: 'def f(n):\n    return 10 / n\n\nprint(f(2))\nprint(f(0))\n' },
  { name: 'env-syntax', code: 'print("a"\n' },
  { name: 'env-indent', code: 'if True:\nprint(1)\n' },
  { name: 'env-name-hint', code: 'colour = "red"\nprint(color)\n' },
  { name: 'env-main', code: 'print(__name__, __file__)\nfrom dataclasses import dataclass\n@dataclass\nclass P:\n    x: int\nprint(P(1))\n' },
  { name: 'env-unicode', code: 's = "Привет, мир! ünïcödé ✓"\nprint(s, len(s), s.upper())\nprint(ord("я"), chr(9731))\n' },
  { name: 'env-float', code: 'print(0.1 + 0.2, 1 / 3, 2 ** 0.5, 1e300 * 10, -0.0)\nprint(round(2.675, 2), f"{2/3:.3f}", 10 // 3, -7 // 2, -7 % 2)\n' },
  { name: 'env-bigint', code: 'print(2 ** 200)\nimport math\nprint(math.factorial(30), math.isqrt(10**20))\n' },
  { name: 'env-random-seed', code: 'import random\nrandom.seed(42)\nprint([random.randint(1, 100) for _ in range(5)], random.random())\n' },
  { name: 'env-dict-order', code: 'd = {"b": 1, "a": 2}\nd["c"] = 3\nprint(d, sorted(d), list(d.items()))\nprint(sorted({3, 1, 2}))\n' },
  { name: 'env-files', code: 'with open("data.txt", encoding="utf-8") as f:\n    lines = f.read().splitlines()\nprint(lines)\nwith open("out.txt", "w", encoding="utf-8") as f:\n    f.write("total: " + str(len(lines)) + "\\n")\nimport os\nprint(sorted(os.listdir(".")))\n', files: { 'data.txt': 'one\ntwo\nthree\n' } },
  { name: 'env-stderr', code: 'import sys\nprint("out")\nprint("err", file=sys.stderr)\n' },
  { name: 'env-chained', code: 'try:\n    {}["k"]\nexcept KeyError as e:\n    raise ValueError("wrapped") from e\n' },
  { name: 'env-recursion', code: 'import sys\nsys.setrecursionlimit(500)\ndef f(n):\n    return f(n + 1)\ntry:\n    f(0)\nexcept RecursionError as e:\n    print("RecursionError:", e)\n' },
  { name: 'env-match', code: 'for v in (1, "x", [1, 2], {"k": 3}):\n    match v:\n        case int(n):\n            print("int", n)\n        case str(s):\n            print("str", s)\n        case [a, b]:\n            print("pair", a, b)\n        case {"k": k}:\n            print("dict", k)\n' },
  { name: 'env-version', code: 'import sys\nprint(sys.version_info >= (3, 14))\n' },
];
