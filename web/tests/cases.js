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
  { name: 'env-stdlib-traceback', code: 'import warnings\nwarnings.warn("careful")\nimport json\njson.loads("{")\n' },
  { name: 'env-version', code: 'import sys\nprint(sys.version_info >= (3, 14))\n' },

  // Раздел AI: пакеты Pyodide против Python 3.14 с теми же версиями пакетов (python: '3.14').
  { name: 'ai-versions', python: '3.14', code: 'import numpy, scipy, sklearn, cv2, matplotlib, PIL, pandas\nprint(numpy.__version__, scipy.__version__, sklearn.__version__, cv2.__version__.rsplit(".", 1)[0], matplotlib.__version__, PIL.__version__, pandas.__version__)\n' },
  { name: 'ai-numpy', python: '3.14', approx: 1e-9, code: 'import numpy as np\nrng = np.random.default_rng(42)\na = rng.normal(size=(3, 4))\nprint(a.round(4))\nprint(a.shape, a.dtype, round(float(a.sum()), 6))\nb = a @ a.T\nprint(np.linalg.det(b).round(6))\nprint(np.arange(12).reshape(3, 4) * np.array([1, 10, 100, 1000]))\n' },
  { name: 'ai-random-legacy', python: '3.14', code: 'import numpy as np\nnp.random.seed(0)\nprint(np.random.randint(0, 100, 8), np.random.rand(2).round(6))\n' },
  { name: 'ai-cv2', python: '3.14', code: 'import numpy as np\nimport cv2\nimg = np.zeros((40, 60), np.uint8)\ncv2.rectangle(img, (10, 10), (30, 25), 255, -1)\ncv2.circle(img, (45, 20), 8, 128, -1)\nblur = cv2.GaussianBlur(img, (5, 5), 0)\nedges = cv2.Canny(img, 50, 150)\n_, th = cv2.threshold(blur, 100, 255, cv2.THRESH_BINARY)\ncontours, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)\nprint(int(img.sum()), int(blur.sum()), int(edges.sum()), len(contours))\nprint(sorted(cv2.contourArea(c) for c in contours))\ncv2.imwrite("shapes.png", img)\n' },
  // Файлы данных web/data: PNG декодируется одинаково везде (в отличие от JPEG из sklearn).
  { name: 'ai-data-png', python: '3.14', code: 'import numpy as np\nimport matplotlib.pyplot as plt\nimport cv2\nfrom PIL import Image\nfor name in ("china.png", "flower.png"):\n    a = plt.imread(name)\n    b = cv2.imread(name)\n    c = np.asarray(Image.open(name))\n    print(name, a.shape, a.dtype, round(float(a.sum()), 2), b.shape, int(b.sum()), c.shape, int(c.sum()), c[100, 200])\ng = cv2.cvtColor(cv2.imread("china.png"), cv2.COLOR_BGR2GRAY)\nh = cv2.cvtColor(cv2.imread("china.png"), cv2.COLOR_BGR2HSV)\nprint(int(g.sum()), int(h.sum()))\nimport os\nprint(sorted(os.listdir(".")))\n' },
  { name: 'ai-sample-jpeg-loads', python: '3.14', code: 'from sklearn.datasets import load_sample_image\nimg = load_sample_image("china.jpg")\nprint(img.shape, img.dtype)\nfrom numpy.lib.stride_tricks import sliding_window_view\nimport numpy as np\nprint(sliding_window_view(np.arange(6), 3).shape)\n' },
  { name: 'ai-sklearn-digits', python: '3.14', code: 'from sklearn.datasets import load_digits\nfrom sklearn.model_selection import train_test_split\nfrom sklearn.neighbors import KNeighborsClassifier\nX, y = load_digits(return_X_y=True)\nprint(X.shape, y[:10])\nXtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, random_state=0)\nknn = KNeighborsClassifier(n_neighbors=3).fit(Xtr, ytr)\nprint(round(knn.score(Xte, yte), 4))\n' },
  { name: 'ai-sklearn-mlp', python: '3.14', approx: 1e-6, code: 'from sklearn.datasets import load_digits\nfrom sklearn.neural_network import MLPClassifier\nfrom sklearn.model_selection import train_test_split\nX, y = load_digits(return_X_y=True)\nXtr, Xte, ytr, yte = train_test_split(X / 16, y, random_state=1)\nnet = MLPClassifier(hidden_layer_sizes=(32,), max_iter=60, random_state=1).fit(Xtr, ytr)\nprint(round(net.score(Xte, yte), 3), round(net.loss_, 4))\n' },
  { name: 'ai-matplotlib', python: '3.14', code: 'import matplotlib.pyplot as plt\nxs = list(range(10))\nplt.plot(xs, [x * x for x in xs])\nplt.title("squares")\nplt.show()\nplt.figure()\nplt.bar(["a", "b"], [3, 5])\nprint("done")\n' },
  { name: 'ai-pillow', python: '3.14', code: 'from PIL import Image, ImageDraw\nim = Image.new("RGB", (32, 16), "white")\nImageDraw.Draw(im).line((0, 0, 31, 15), fill="red", width=2)\nprint(im.size, im.getpixel((0, 0)), im.getpixel((5, 5)))\nim.save("line.png")\n' },
];
