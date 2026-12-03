---
id: ai-text-bow
title: Мешок слов и TF-IDF
summary: Документ как вектор счётчиков слов; порядок слов теряется; CountVectorizer и разреженные матрицы; вес слова TF-IDF — частое в документе и редкое в коллекции; формула scikit-learn и проверка вручную; косинусная близость документов; поиск басни по запросу; биграммы.
---

## Документ — вектор счётчиков

Модели из части 6 ждут таблицу `X` формы `(объекты, признаки)`. Как сделать признаки из текста разной длины? Самый простой способ — **мешок слов** (*bag of words*): у каждого слова словаря свой столбец, а в строке документа — сколько раз слово в нём встретилось. Порядок слов теряется, как если бы слова высыпали в мешок:

```python
import re
from collections import Counter

docs = ["the fox saw the crow", "the crow saw the cheese", "the cheese fell"]
vocab = sorted({w for d in docs for w in d.split()})
print(vocab)
for d in docs:
    c = Counter(d.split())
    print([c[w] for w in vocab], d)
print(Counter("dog bites man".split()) == Counter("man bites dog".split()))
```

Последняя строка — плата за простоту: «собака кусает человека» и «человек кусает собаку» для мешка слов одинаковы.

В scikit-learn мешок слов строит `CountVectorizer`. Он сам приводит к нижнему регистру и режет на слова (по умолчанию — слова из двух и больше букв и цифр, поэтому `a` и `I` пропадают). Результат — **разреженная матрица** (*sparse*): в каждой строке почти все числа нули, и хранятся только ненулевые:

```python
from sklearn.feature_extraction.text import CountVectorizer

with open("tales.txt", encoding="utf-8") as f:
    blocks = f.read().strip().split("\n\n")
titles, fables = blocks[0::2], blocks[1::2]          # a title line, then the text of the fable
print(len(fables), "fables:", titles[:3])

cv = CountVectorizer()
X = cv.fit_transform(fables)
print(type(X).__name__, X.shape, "non-zero:", X.nnz, f"({X.nnz / (X.shape[0] * X.shape[1]):.1%})")
words = cv.get_feature_names_out()
row = X[0].toarray()[0]
top = sorted(range(len(words)), key=lambda i: (-row[i], words[i]))[:6]   # ties: alphabetical
print(titles[0], [(str(words[i]), int(row[i])) for i in top])
```

Самые частые слова первой басни — `the` и `and`. Они встречаются во **всех** документах и почти ничего не говорят о том, про что басня.

## TF-IDF

**TF-IDF** (*term frequency — inverse document frequency*) уменьшает вес слов, которые есть почти везде:

- **TF** — сколько раз слово встретилось в документе;
- **IDF** — насколько слово редкое в коллекции: в scikit-learn `idf = ln((1 + n) / (1 + df)) + 1`, где `n` — число документов, `df` — в скольких из них есть слово;
- вес — `tf · idf`, а потом каждая строка делится на свою длину (норма L2, урок AI 2.1), чтобы длинные документы не получали преимущество.

Проверим формулу вручную на трёх фразах:

```python
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer

docs = ["the fox saw the crow", "the crow saw the cheese", "the cheese fell"]
tv = TfidfVectorizer()
T = tv.fit_transform(docs).toarray()
print(tv.get_feature_names_out().tolist())
print(T.round(3))

counts = CountVectorizer().fit_transform(docs).toarray()
n = len(docs)
df = (counts > 0).sum(axis=0)
idf = np.log((1 + n) / (1 + df)) + 1
print("idf:", idf.round(3))
manual = counts * idf
manual /= np.linalg.norm(manual, axis=1, keepdims=True)
print(np.allclose(manual, T))
```

У `the` наименьший `idf` — 1: оно есть во всех трёх фразах. `fox` в первой строке весит больше, чем `crow` и `saw`, хотя встречается столько же раз: оно есть только в этой фразе. А `the` всё равно весит больше всех — оно встречается дважды. Поэтому служебные слова часто выбрасывают совсем — ниже это делает `stop_words`.

## Похожие документы

Два документа похожи, если похожи их векторы. Мерой служит **косинус угла** между ними (урок AI 2.2): 1 — одинаковое направление, 0 — ни одного общего слова. Строки TF-IDF уже нормированы, поэтому косинус — просто скалярное произведение. Найдём для каждой басни самую похожую:

```python
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

with open("tales.txt", encoding="utf-8") as f:
    blocks = f.read().strip().split("\n\n")
titles, fables = blocks[0::2], blocks[1::2]

tv = TfidfVectorizer(stop_words="english")
T = tv.fit_transform(fables)
sim = (T @ T.T).toarray()
np.fill_diagonal(sim, 0)                    # a fable is always most similar to itself
for i in (0, 3, 7, 8):
    j = sim[i].argmax()
    print(f"{titles[i]:38} -> {titles[j]:38} {sim[i, j]:.2f}")
```

`stop_words="english"` выбрасывает служебные слова (`the`, `and`, `is`…) из готового списка scikit-learn. Басни сближаются по героям: две про лис, две про мышей.

## Поиск по запросу

Тот же приём — основа поиска: запрос превращают в вектор **тем же** векторизатором (`transform`, не `fit_transform` — словарь и `idf` должны остаться от коллекции) и сортируют документы по близости:

```python
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

with open("tales.txt", encoding="utf-8") as f:
    blocks = f.read().strip().split("\n\n")
titles, fables = blocks[0::2], blocks[1::2]

tv = TfidfVectorizer(stop_words="english")
T = tv.fit_transform(fables)


def search(query, k=3):
    q = tv.transform([query])
    scores = (T @ q.T).toarray().ravel()
    best = scores.argsort()[::-1][:k]
    return [(titles[i], round(float(scores[i]), 2)) for i in best if scores[i] > 0]


print(search("a race between slow and fast animals"))
print(search("cheese"))
print(search("golden eggs"))
print(search("spaceship"))
```

Слова запроса, которых нет в словаре коллекции (`spaceship`), просто не учитываются — и если не совпало ни одно, результат пуст. Поиск по словам не знает, что `quick` и `fast` — об одном и том же; этому научат векторы слов (урок AI 13.5).

## Биграммы

Отчасти вернуть порядок слов помогают **n-граммы**: признаками становятся не только слова, но и пары соседних слов. `ngram_range=(1, 2)` — слова и биграммы:

```python
from sklearn.feature_extraction.text import CountVectorizer

docs = ["not good, very bad", "very good, not bad"]
for rng in ((1, 1), (1, 2)):
    cv = CountVectorizer(ngram_range=rng)
    X = cv.fit_transform(docs).toarray()
    print(rng, cv.get_feature_names_out().tolist())
    print(X.tolist(), "same vectors:", (X[0] == X[1]).all())
```

Словами эти отзывы не различить, биграммы `not good` и `not bad` — различают. Цена — словарь растёт в разы.

```quiz
? Что теряет мешок слов?
+ порядок слов
- частоты слов
- редкие слова

? Почему у слова, которое есть во всех документах, маленький вес TF-IDF?
+ у него наименьший idf: оно не помогает отличить один документ от другого
- оно удаляется как стоп-слово
- tf у таких слов всегда равен 1

? Почему для запроса вызывают transform, а не fit_transform?
+ запрос должен попасть в словарь и веса idf, выученные на коллекции
- fit_transform работает только со списками
- transform быстрее, а результат тот же

? Чем помогают биграммы?
+ сохраняют пары соседних слов, например «not good»
- уменьшают словарь вдвое
- убирают служебные слова
```

## Практика

````task
id: ai-ex-13-tfidf
title: TF-IDF своими руками
---
Напишите `tfidf(docs)` без scikit-learn: слова — `[a-z']+` после `lower()`, словарь — отсортированный список всех слов, `idf = ln((1 + n) / (1 + df)) + 1`, строки нормированы по длине L2. Верните `(словарь, матрица numpy)`. Напечатайте словарь, матрицу с округлением до 3 знаков и самое «весомое» слово каждого документа.
---starter
import re
import numpy as np


def tfidf(docs):
    pass


docs = ["The cat sat on the mat.", "The dog sat on the log.", "Cats and dogs!"]
vocab, M = tfidf(docs)
print(vocab)
print(M.round(3))
for i, d in enumerate(docs):
    print(d, "->", vocab[M[i].argmax()])
---solution
import re
import numpy as np


def tfidf(docs):
    tokens = [re.findall(r"[a-z']+", d.lower()) for d in docs]
    vocab = sorted({w for t in tokens for w in t})
    index = {w: i for i, w in enumerate(vocab)}
    counts = np.zeros((len(docs), len(vocab)))
    for row, t in enumerate(tokens):
        for w in t:
            counts[row, index[w]] += 1
    n = len(docs)
    df = (counts > 0).sum(axis=0)
    idf = np.log((1 + n) / (1 + df)) + 1
    M = counts * idf
    M /= np.linalg.norm(M, axis=1, keepdims=True)
    return vocab, M


docs = ["The cat sat on the mat.", "The dog sat on the log.", "Cats and dogs!"]
vocab, M = tfidf(docs)
print(vocab)
print(M.round(3))
for i, d in enumerate(docs):
    print(d, "->", vocab[M[i].argmax()])
---tests
stdout:
['and', 'cat', 'cats', 'dog', 'dogs', 'log', 'mat', 'on', 'sat', 'the']
[[0.    0.428 0.    0.    0.    0.    0.428 0.325 0.325 0.65 ]
 [0.    0.    0.    0.428 0.    0.428 0.    0.325 0.325 0.65 ]
 [0.577 0.    0.577 0.    0.577 0.    0.    0.    0.    0.   ]]
The cat sat on the mat. -> the
The dog sat on the log. -> the
Cats and dogs! -> and
---rules
forbid /sklearn/ Compute TF-IDF yourself with NumPy.
---hint
Сначала матрица счётчиков `(документы, слова)`, потом `df = (counts > 0).sum(axis=0)`. При равных весах `argmax` берёт первое слово по алфавиту.
````

````task
id: ai-ex-13-search
title: Поиск по баснях
---
Напишите `search(query, k)` по басням из `tales.txt`: TF-IDF со стоп-словами (`stop_words="english"`), документы — тексты басен, ответ — список до `k` пар `(название, оценка)` с оценкой больше 0, по убыванию оценки, оценка округлена до 3 знаков. Затем `moral(i)` — последняя строка басни `i` (её мораль). Для каждого запроса напечатайте лучшую басню и её мораль.
---starter
from sklearn.feature_extraction.text import TfidfVectorizer

with open("tales.txt", encoding="utf-8") as f:
    blocks = f.read().strip().split("\n\n")
titles, fables = blocks[0::2], blocks[1::2]


def search(query, k):
    pass


def moral(i):
    pass


for q in ("greedy dog with meat", "friend runs away from a bear", "hungry in winter", "computer"):
    found = search(q, 2)
    print(q, "->", found)
    if found:
        print("  moral:", moral(titles.index(found[0][0])))
---solution
from sklearn.feature_extraction.text import TfidfVectorizer

with open("tales.txt", encoding="utf-8") as f:
    blocks = f.read().strip().split("\n\n")
titles, fables = blocks[0::2], blocks[1::2]

tv = TfidfVectorizer(stop_words="english")
T = tv.fit_transform(fables)


def search(query, k):
    scores = (T @ tv.transform([query]).T).toarray().ravel()
    order = scores.argsort()[::-1][:k]
    return [(titles[i], round(float(scores[i]), 3)) for i in order if scores[i] > 0]


def moral(i):
    return fables[i].splitlines()[-1]


for q in ("greedy dog with meat", "friend runs away from a bear", "hungry in winter", "computer"):
    found = search(q, 2)
    print(q, "->", found)
    if found:
        print("  moral:", moral(titles.index(found[0][0])))
---tests
stdout:
greedy dog with meat -> [('THE DOG AND HIS SHADOW', 0.67)]
  moral: If you want everything, you may lose what you have.
friend runs away from a bear -> [('THE TWO FRIENDS AND THE BEAR', 0.63), ('THE TOWN MOUSE AND THE COUNTRY MOUSE', 0.079)]
  moral: A true friend is known in times of danger.
hungry in winter -> [('THE ANT AND THE GRASSHOPPER', 0.267), ('THE FOX AND THE GRAPES', 0.083)]
  moral: Work today for the days that are coming.
computer -> []
---hint
Векторизатор обучается один раз на баснях (`fit_transform`), запрос — `transform([query])`. Оценки — `T @ q.T`; порядок — `argsort()[::-1]`.
````
