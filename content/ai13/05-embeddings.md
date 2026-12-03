---
id: ai-text-embeddings
title: Векторы слов
summary: Почему one-hot плох — все слова одинаково далеки; гипотеза «слово узнаётся по соседям»; матрица совместной встречаемости в окне; PPMI; сжатие SVD до плотных векторов; ближайшие слова по косинусу; таблица эмбеддингов как слой сети — выбор строки равен умножению one-hot на матрицу; что делают word2vec и языковые модели.
---

## Все слова одинаково далеки

В уроке AI 13.1 слово стало номером, в уроке AI 13.3 — столбцом мешка слов. По сути это вектор **one-hot** (урок AI 7.3): длиной в словарь, с единицей на месте слова. У таких векторов беда: любые два разных слова перпендикулярны, косинус между ними 0. `cat` так же далёк от `dog`, как от `bread`:

```python
import numpy as np

vocab = ["cat", "dog", "bread"]
one_hot = np.eye(len(vocab))
for i in range(3):
    for j in range(i + 1, 3):
        print(vocab[i], vocab[j], one_hot[i] @ one_hot[j])
```

Хочется **плотных** векторов из десятков чисел, где похожие слова — близки. Такие векторы называют **эмбеддингами** (*embeddings*, «вложения»).

## Слово узнаётся по соседям

Откуда взять сходство, если никто не разметил, что `cat` и `dog` — животные? Из текста: похожие слова встречаются в похожем **окружении**. «The cat eats the meat», «the dog eats the meat» — у `cat` и `dog` одни и те же соседи. Это **дистрибутивная гипотеза** лингвистов 1950-х: значение слова определяется его соседями.

Сделаем учебный корпус из простых фраз про животных, еду и места (`random.Random` с зерном даёт одни и те же фразы везде):

```python
import random

rng = random.Random(7)
animals = ["cat", "dog", "fox", "mouse", "lion"]
foods = ["meat", "cheese", "bread", "grain", "fruit"]
places = ["forest", "field", "river", "house", "town"]
templates = [
    "the {a} eats the {f}", "a hungry {a} wants {f}", "the {a} runs to the {p}",
    "the {a} sleeps in the {p}", "we buy {f} in the {p}", "the {f} is fresh",
]


def sentence():
    t = rng.choice(templates)
    return t.format(a=rng.choice(animals), f=rng.choice(foods), p=rng.choice(places))


corpus = [sentence() for _ in range(2000)]
print(corpus[:4])
print(len(corpus), "sentences,", sum(len(s.split()) for s in corpus), "words")
```

## Матрица соседства

Для каждой пары слов посчитаем, сколько раз они стояли рядом — на расстоянии не больше 2 слов. Получится квадратная **матрица совместной встречаемости** `C[слово, сосед]`, и строка слова — уже его вектор:

```python
import random
import numpy as np

rng = random.Random(7)
animals = ["cat", "dog", "fox", "mouse", "lion"]
foods = ["meat", "cheese", "bread", "grain", "fruit"]
places = ["forest", "field", "river", "house", "town"]
templates = [
    "the {a} eats the {f}", "a hungry {a} wants {f}", "the {a} runs to the {p}",
    "the {a} sleeps in the {p}", "we buy {f} in the {p}", "the {f} is fresh",
]
corpus = []
for _ in range(2000):
    t = rng.choice(templates)
    corpus.append(t.format(a=rng.choice(animals), f=rng.choice(foods), p=rng.choice(places)))

vocab = sorted({w for s in corpus for w in s.split()})
idx = {w: i for i, w in enumerate(vocab)}
C = np.zeros((len(vocab), len(vocab)))
WINDOW = 2
for s in corpus:
    words = s.split()
    for i, w in enumerate(words):
        for j in range(max(0, i - WINDOW), min(len(words), i + WINDOW + 1)):
            if j != i:
                C[idx[w], idx[words[j]]] += 1
print(len(vocab), "words, matrix", C.shape)


def cos(a, b):
    return a @ b / (np.linalg.norm(a) * np.linalg.norm(b))


for a, b in (("cat", "dog"), ("cat", "bread"), ("bread", "cheese"), ("forest", "river"), ("cat", "the")):
    print(f"{a:7} {b:7} {cos(C[idx[a]], C[idx[b]]):.2f}")
```

`cat` и `dog` уже близки (0,99), но и `cat` с `bread` — 0,74, почти как родственники: у всех слов общие соседи `the` и `a`, и сырые счётчики ими переполнены.

## PPMI и сжатие

Поправка — **PMI** (*pointwise mutual information*): насколько чаще пара встречается, чем встречалась бы случайно: `log(P(w, c) / (P(w) · P(c)))`. Отрицательные значения обнуляют — получается **PPMI** (*positive* PMI). Частые слова вроде `the` теряют преимущество.

Векторы длиной в словарь всё ещё велики и разрежены. **SVD** — сингулярное разложение `M = U · S · Vᵀ` — находит несколько главных направлений матрицы; первые `k` столбцов `U · S` — плотные векторы из `k` чисел, сохраняющие главное:

```python
import random
import numpy as np

rng = random.Random(7)
animals = ["cat", "dog", "fox", "mouse", "lion"]
foods = ["meat", "cheese", "bread", "grain", "fruit"]
places = ["forest", "field", "river", "house", "town"]
templates = [
    "the {a} eats the {f}", "a hungry {a} wants {f}", "the {a} runs to the {p}",
    "the {a} sleeps in the {p}", "we buy {f} in the {p}", "the {f} is fresh",
]
corpus = []
for _ in range(2000):
    t = rng.choice(templates)
    corpus.append(t.format(a=rng.choice(animals), f=rng.choice(foods), p=rng.choice(places)))

vocab = sorted({w for s in corpus for w in s.split()})
idx = {w: i for i, w in enumerate(vocab)}
C = np.zeros((len(vocab), len(vocab)))
for s in corpus:
    words = s.split()
    for i, w in enumerate(words):
        for j in range(max(0, i - 2), min(len(words), i + 3)):
            if j != i:
                C[idx[w], idx[words[j]]] += 1

total = C.sum()
pw = C.sum(axis=1, keepdims=True) / total
pc = C.sum(axis=0, keepdims=True) / total
with np.errstate(divide="ignore"):
    pmi = np.log((C / total) / (pw * pc))
ppmi = np.maximum(pmi, 0)                    # log(0) = -inf becomes 0 too

U, S, Vt = np.linalg.svd(ppmi)
k = 4
E = U[:, :k] * S[:k]                         # dense 4-number vectors
E /= np.linalg.norm(E, axis=1, keepdims=True)
print("embedding of 'cat' has", E[idx["cat"]].shape[0], "numbers")


def nearest(word, n=5):
    sims = E @ E[idx[word]]
    # equal similarities: alphabetical order, so that every computer prints the same
    order = sorted((i for i in range(len(vocab)) if vocab[i] != word),
                   key=lambda i: (-round(float(sims[i]), 6), vocab[i]))
    return [(vocab[i], round(float(sims[i]), 2)) for i in order[:n]]


for w in ("cat", "bread", "forest", "the"):
    print(w, "->", nearest(w))
```

Четыре числа на слово — и животные собрались к животным, еда к еде, места к местам: четыре соседа из своей группы с косинусом 1,0, а пятый у `bread` и `forest` — уже заметно дальше. У `cat` пятым оказалось `hungry` (0,98): во фразах «a hungry cat» оно стоит там же, где животные, — модель видит только соседей, а не смысл. В нашем учебном корпусе животные взаимозаменяемы, поэтому их векторы совпали; в настоящем тексте сходство не бывает таким полным. Знаки чисел в `U` разные библиотеки выбирают по-разному, поэтому сами векторы не печатаем — только косинусы, они от знака не зависят.

## Эмбеддинг как слой

В нейросети векторы слов не считают заранее, а **учат** вместе со всей сетью. Таблица эмбеддингов — это матрица `W` формы `(словарь, d)`, и векторы слов фразы — просто её строки `W[ids]`. Это то же самое, что умножить one-hot на `W`, только без миллиона умножений на ноль:

```python
import numpy as np

rng = np.random.default_rng(0)
vocab_size, d = 6, 3
W = rng.normal(size=(vocab_size, d)).round(2)
ids = np.array([4, 1, 4], dtype=np.int64)          # a phrase of three tokens

lookup = W[ids]
one_hot = np.eye(vocab_size)[ids]
print(lookup)
print(np.allclose(lookup, one_hot @ W))
print(one_hot.shape, "@", W.shape, "->", (one_hot @ W).shape)
```

Поэтому эмбеддинг — обычный линейный слой (урок AI 2.3), и градиент для него считается так же; меняются только строки слов, которые были во фразе. В PyTorch это `nn.Embedding`.

Знаменитый **word2vec** (2013) учил векторы маленькой сетью, которая по слову предсказывает соседей, — по сути та же статистика соседства. У таких векторов нашли арифметику: `king − man + woman ≈ queen`. Языковые модели (части 14–16) идут дальше: вектор слова зависит ещё и от фразы, в которой оно стоит.

```quiz
? Почему векторы one-hot не передают сходство слов?
+ любые два разных вектора one-hot перпендикулярны, и косинус между ними 0
- они слишком короткие
- в них нет нулей

? На чём основан подход «слово узнаётся по соседям»?
+ похожие слова встречаются в похожем окружении
- похожие слова похоже пишутся
- похожие слова стоят рядом в алфавите

? Зачем PPMI вместо сырых счётчиков?
+ частые служебные слова вроде the перестают заслонять всё остальное
- чтобы матрица стала квадратной
- чтобы убрать редкие слова

? Чему равно W[ids] для таблицы эмбеддингов W?
+ произведению векторов one-hot этих токенов на W
- сумме всех строк W
- транспонированной W
```

## Практика

````task
id: ai-ex-13-neighbors
title: Соседи слова
---
По корпусу из урока (фразы с тем же зерном) постройте матрицу соседства с окном `window` и напишите `most_similar(word, n)` — `n` слов с наибольшим косинусом **строк сырых счётчиков**, кроме самого слова, с косинусом до 2 знаков. Сравните окно 1 и окно 3 для `cat`, `cheese` и `in`.
---starter
import random
import numpy as np

rng = random.Random(7)
animals = ["cat", "dog", "fox", "mouse", "lion"]
foods = ["meat", "cheese", "bread", "grain", "fruit"]
places = ["forest", "field", "river", "house", "town"]
templates = [
    "the {a} eats the {f}", "a hungry {a} wants {f}", "the {a} runs to the {p}",
    "the {a} sleeps in the {p}", "we buy {f} in the {p}", "the {f} is fresh",
]
corpus = []
for _ in range(2000):
    t = rng.choice(templates)
    corpus.append(t.format(a=rng.choice(animals), f=rng.choice(foods), p=rng.choice(places)))
vocab = sorted({w for s in corpus for w in s.split()})
idx = {w: i for i, w in enumerate(vocab)}


def cooccurrence(window):
    pass


def most_similar(C, word, n):
    pass


for window in (1, 3):
    C = cooccurrence(window)
    for w in ("cat", "cheese", "in"):
        print(window, w, most_similar(C, w, 3))
---solution
import random
import numpy as np

rng = random.Random(7)
animals = ["cat", "dog", "fox", "mouse", "lion"]
foods = ["meat", "cheese", "bread", "grain", "fruit"]
places = ["forest", "field", "river", "house", "town"]
templates = [
    "the {a} eats the {f}", "a hungry {a} wants {f}", "the {a} runs to the {p}",
    "the {a} sleeps in the {p}", "we buy {f} in the {p}", "the {f} is fresh",
]
corpus = []
for _ in range(2000):
    t = rng.choice(templates)
    corpus.append(t.format(a=rng.choice(animals), f=rng.choice(foods), p=rng.choice(places)))
vocab = sorted({w for s in corpus for w in s.split()})
idx = {w: i for i, w in enumerate(vocab)}


def cooccurrence(window):
    C = np.zeros((len(vocab), len(vocab)))
    for s in corpus:
        words = s.split()
        for i, w in enumerate(words):
            for j in range(max(0, i - window), min(len(words), i + window + 1)):
                if j != i:
                    C[idx[w], idx[words[j]]] += 1
    return C


def most_similar(C, word, n):
    norms = np.linalg.norm(C, axis=1)
    v = C[idx[word]]
    sims = C @ v / (norms * np.linalg.norm(v))
    order = sorted((i for i in range(len(vocab)) if vocab[i] != word),
                   key=lambda i: (-round(float(sims[i]), 6), vocab[i]))
    return [(vocab[i], round(float(sims[i]), 2)) for i in order[:n]]


for window in (1, 3):
    C = cooccurrence(window)
    for w in ("cat", "cheese", "in"):
        print(window, w, most_similar(C, w, 3))
---tests
stdout:
1 cat [('lion', 1.0), ('mouse', 1.0), ('fox', 1.0)]
1 cheese [('bread', 1.0), ('fruit', 1.0), ('meat', 1.0)]
1 in [('field', 0.88), ('forest', 0.88), ('house', 0.88)]
3 cat [('lion', 1.0), ('mouse', 1.0), ('fox', 1.0)]
3 cheese [('bread', 1.0), ('meat', 0.99), ('fruit', 0.99)]
3 in [('eats', 0.84), ('dog', 0.79), ('mouse', 0.79)]
---hint
Косинус со всеми словами сразу — `C @ v`, делённое на произведение норм строк и нормы `v`. В этом корпусе много точных ничьих: сортируйте по ключу `(-round(косинус, 6), слово)` — тогда при равенстве слова идут по алфавиту на любом компьютере.
````

````task
id: ai-ex-13-sentence-vec
title: Вектор фразы
---
Векторы слов `E` из урока (PPMI, SVD, `k = 4`, строки нормированы) уже посчитаны в заготовке. Напишите `phrase_vector(text)` — среднее векторов известных слов фразы, кроме служебных из `STOP` (неизвестные и служебные пропускаются; если не осталось ни одного — `None`), и `closest(query, candidates)` — кандидат с наибольшим косинусом к запросу и сам косинус до 2 знаков. Так из векторов слов получают простейший «смысловой поиск».
---starter
import random
import numpy as np

rng = random.Random(7)
animals = ["cat", "dog", "fox", "mouse", "lion"]
foods = ["meat", "cheese", "bread", "grain", "fruit"]
places = ["forest", "field", "river", "house", "town"]
templates = [
    "the {a} eats the {f}", "a hungry {a} wants {f}", "the {a} runs to the {p}",
    "the {a} sleeps in the {p}", "we buy {f} in the {p}", "the {f} is fresh",
]
corpus = []
for _ in range(2000):
    t = rng.choice(templates)
    corpus.append(t.format(a=rng.choice(animals), f=rng.choice(foods), p=rng.choice(places)))
vocab = sorted({w for s in corpus for w in s.split()})
idx = {w: i for i, w in enumerate(vocab)}
C = np.zeros((len(vocab), len(vocab)))
for s in corpus:
    words = s.split()
    for i, w in enumerate(words):
        for j in range(max(0, i - 2), min(len(words), i + 3)):
            if j != i:
                C[idx[w], idx[words[j]]] += 1
total = C.sum()
with np.errstate(divide="ignore"):
    pmi = np.log((C / total) / (C.sum(axis=1, keepdims=True) / total * (C.sum(axis=0, keepdims=True) / total)))
U, S, Vt = np.linalg.svd(np.maximum(pmi, 0))
E = U[:, :4] * S[:4]
E /= np.linalg.norm(E, axis=1, keepdims=True)


STOP = {"the", "a", "in", "to", "is", "we"}


def phrase_vector(text):
    pass


def closest(query, candidates):
    pass


print(closest("dog", ["fresh bread", "a lion in the town", "the river"]))
print(closest("cheese and meat", ["the fox sleeps", "fruit is fresh", "a big field"]))
print(closest("forest", ["the cat", "a house by the river", "hungry mouse"]))
print(phrase_vector("spaceship rocket"))
---solution
import random
import numpy as np

rng = random.Random(7)
animals = ["cat", "dog", "fox", "mouse", "lion"]
foods = ["meat", "cheese", "bread", "grain", "fruit"]
places = ["forest", "field", "river", "house", "town"]
templates = [
    "the {a} eats the {f}", "a hungry {a} wants {f}", "the {a} runs to the {p}",
    "the {a} sleeps in the {p}", "we buy {f} in the {p}", "the {f} is fresh",
]
corpus = []
for _ in range(2000):
    t = rng.choice(templates)
    corpus.append(t.format(a=rng.choice(animals), f=rng.choice(foods), p=rng.choice(places)))
vocab = sorted({w for s in corpus for w in s.split()})
idx = {w: i for i, w in enumerate(vocab)}
C = np.zeros((len(vocab), len(vocab)))
for s in corpus:
    words = s.split()
    for i, w in enumerate(words):
        for j in range(max(0, i - 2), min(len(words), i + 3)):
            if j != i:
                C[idx[w], idx[words[j]]] += 1
total = C.sum()
with np.errstate(divide="ignore"):
    pmi = np.log((C / total) / (C.sum(axis=1, keepdims=True) / total * (C.sum(axis=0, keepdims=True) / total)))
U, S, Vt = np.linalg.svd(np.maximum(pmi, 0))
E = U[:, :4] * S[:4]
E /= np.linalg.norm(E, axis=1, keepdims=True)


STOP = {"the", "a", "in", "to", "is", "we"}


def phrase_vector(text):
    known = [E[idx[w]] for w in text.lower().split() if w in idx and w not in STOP]
    if not known:
        return None
    return np.mean(known, axis=0)


def closest(query, candidates):
    q = phrase_vector(query)
    best, best_sim = None, -2.0
    for c in candidates:
        v = phrase_vector(c)
        if v is None:
            continue
        sim = q @ v / (np.linalg.norm(q) * np.linalg.norm(v))
        if sim > best_sim:
            best, best_sim = c, sim
    return best, round(float(best_sim), 2)


print(closest("dog", ["fresh bread", "a lion in the town", "the river"]))
print(closest("cheese and meat", ["the fox sleeps", "fruit is fresh", "a big field"]))
print(closest("forest", ["the cat", "a house by the river", "hungry mouse"]))
print(phrase_vector("spaceship rocket"))
---tests
stdout:
('a lion in the town', 0.85)
('fruit is fresh', 0.82)
('a house by the river', 1.0)
None
---hint
`np.mean(список векторов, axis=0)` — среднее по словам. Слова, которых нет в `idx` (`and`, `big`, `by`), и слова из `STOP` пропускаются: иначе служебные `the` и `a`, общие для всех фраз, перетянули бы среднее на себя. Косинус — скалярное произведение, делённое на произведение норм.
````
