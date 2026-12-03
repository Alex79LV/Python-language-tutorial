---
id: ai-text-sentiment
title: Классификация текстов
summary: Отзывы с метками «хорошо/плохо»; конвейер TF-IDF и логистическая регрессия; точность на отложенных отзывах; веса модели как словарь «хороших» и «плохих» слов; разбор ошибок; отрицание и биграммы; наивный Байес; модель на маленьком наборе и её пределы.
---

## Данные

Определение **тональности** (*sentiment analysis*) — классическая задача: по тексту отзыва понять, доволен ли автор. В файле `reviews.csv` — 60 коротких отзывов о кафе, написанных для учебника, с метками `pos` и `neg`. Прочитаем его модулем `csv` (урок 9.5):

```python
import csv
from collections import Counter

with open("reviews.csv", encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
texts = [r["text"] for r in rows]
labels = [r["label"] for r in rows]
print(len(rows), Counter(labels))
for t, y in list(zip(texts, labels))[:4]:
    print(y, "|", t)
```

Классы сбалансированы: по 30 отзывов. Значит, «угадывающая» модель (урок AI 6.1) получит около 50 % — с этим и будем сравнивать.

## Конвейер

Признаки — TF-IDF (урок AI 13.3), классификатор — логистическая регрессия (урок AI 6.4). Оба шага собирает в одну модель `make_pipeline` (урок AI 6.6): векторизатор учится только на обучающих отзывах, и в тестовые не «подглядывает»:

```python
import csv
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

with open("reviews.csv", encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
texts = [r["text"] for r in rows]
labels = [r["label"] for r in rows]

X_train, X_test, y_train, y_test = train_test_split(
    texts, labels, test_size=0.3, random_state=1, stratify=labels)
model = make_pipeline(TfidfVectorizer(), LogisticRegression(C=10))
model.fit(X_train, y_train)
print("train:", len(X_train), " test:", len(X_test))
print(f"test accuracy: {model.score(X_test, y_test):.2f}")

new = ["The coffee was excellent and the staff friendly",
       "Cold soup and a rude waiter",
       "The cake was not fresh"]
for text, p in zip(new, model.predict_proba(new)[:, 1]):
    print(f"{p:.2f}  {text}")
```

`predict_proba(...)[:, 1]` — вероятность второго класса; классы упорядочены по алфавиту (`neg`, `pos`), так что это вероятность «хорошего» отзыва. Третья фраза — ловушка: в ней есть «хорошее» слово `fresh` и нет «плохих», а `not` модель не понимает.

## Что выучила модель

У логистической регрессии каждый признак-слово получает **вес**: положительный тянет к `pos`, отрицательный — к `neg`. Это словарь тональности, который модель составила сама:

```python
import csv
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

with open("reviews.csv", encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
texts = [r["text"] for r in rows]
labels = [r["label"] for r in rows]

model = make_pipeline(TfidfVectorizer(), LogisticRegression(C=10))
model.fit(texts, labels)
words = model[0].get_feature_names_out()
w = model[1].coef_[0]
order = np.argsort(w)
print("negative:", [str(words[i]) for i in order[:8]])
print("positive:", [str(words[i]) for i in order[::-1][:8]])
print("weight of 'the':", round(float(w[list(words).index("the")]), 2))
```

`model[0]` и `model[1]` — шаги конвейера. Среди «плохих» слов оказались и `was`, `we`, и даже `the` получило заметный отрицательный вес: в плохих отзывах чаще рассказывают, что случилось («we waited», «the soup was cold»). Модель честно выучила особенность наших 60 отзывов, а не смысл слов — на маленьких данных так бывает всегда.

## Ошибки и отрицание

Слабое место мешка слов — уже знакомое: порядок слов. «not good» содержит слово `good`. Сравним модель на словах и на словах с биграммами на фразах с отрицанием, которых в обучении не было:

```python
import csv
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

with open("reviews.csv", encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
texts = [r["text"] for r in rows]
labels = [r["label"] for r in rows]
# a few extra training reviews with negation
texts += ["The coffee was not good", "Not friendly and not clean", "The cake was not bad at all, I liked it"]
labels += ["neg", "neg", "pos"]

tests = ["The tea was not good", "Not fresh, not tasty", "The staff was friendly", "not bad"]
for ngrams in ((1, 1), (1, 2)):
    model = make_pipeline(TfidfVectorizer(ngram_range=ngrams), LogisticRegression(C=10))
    model.fit(texts, labels)
    print(ngrams, [f"{p:.2f}" for p in model.predict_proba(tests)[:, 1]])
```

Биграммы помогают немного: у «not bad» вероятность «хорошего» выросла с 0,23 до 0,41, но всё ещё ниже половины, а «Not fresh, not tasty» модель так и считает спорным. Трёх примеров с отрицанием мало, и признак `not bad` помогает только для пар, что были в обучении. Настоящие модели понимания текста учатся на миллионах отзывов и учитывают **порядок** всех слов — к этому ведут следующие части: рекуррентные сети и трансформеры.

## Наивный Байес

Ещё один классический классификатор текстов — **наивный Байес** (`MultinomialNB`): он считает, насколько часто каждое слово встречается в отзывах каждого класса, и складывает «голоса» слов, как будто слова независимы друг от друга («наивно»). Учится мгновенно и на маленьких наборах часто не хуже логистической регрессии. Сравним их кросс-валидацией (урок AI 6.6) — на 60 отзывах одно случайное разбиение слишком ненадёжно:

```python
import csv
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline

with open("reviews.csv", encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
texts = [r["text"] for r in rows]
labels = [r["label"] for r in rows]

cv5 = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
models = {
    "baseline": make_pipeline(CountVectorizer(), DummyClassifier()),
    "naive Bayes": make_pipeline(CountVectorizer(), MultinomialNB()),
    "logistic": make_pipeline(TfidfVectorizer(), LogisticRegression(C=10)),
}
for name, model in models.items():
    scores = cross_val_score(model, texts, labels, cv=cv5)
    print(f"{name:12} {scores.mean():.2f}  {scores.round(2).tolist()}")
```

`DummyClassifier` (урок AI 6.1) всегда отвечает самым частым классом обучающей части — это базовая линия.

```quiz
? Зачем векторизатор и классификатор собирают в один конвейер?
+ чтобы словарь и idf учились только на обучающих текстах и в кросс-валидации, и при проверке
- конвейер работает быстрее
- без конвейера логистическая регрессия не принимает строки

? Что означает большой положительный вес слова у логистической регрессии для отзывов?
+ слово тянет предсказание к классу pos
- слово часто встречается во всех отзывах
- слово надо удалить как стоп-слово

? Почему модель на словах ошибается на «The tea was not good»?
+ мешок слов не учитывает порядок: в фразе есть слово good, а not само по себе мало что значит
- слова tea не было в обучении
- предложение слишком короткое

? Почему наивный Байес «наивный»?
+ он считает слова независимыми друг от друга
- он учится только на одном отзыве
- он не умеет давать вероятности
```

## Практика

````task
id: ai-ex-13-top-words
title: Слова-маркеры
---
Обучите конвейер `CountVectorizer()` + `LogisticRegression(C=10)` на всех отзывах. Напишите `markers(model, k)` — `(k слов с наибольшим весом, k слов с наименьшим)`, и `explain(model, text)` — список слов текста, которые есть в словаре модели, с весами, округлёнными до 2 знаков, отсортированный по весу по убыванию. Напечатайте маркеры и объяснения для двух отзывов.
---starter
import csv
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

with open("reviews.csv", encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
texts = [r["text"] for r in rows]
labels = [r["label"] for r in rows]


def markers(model, k):
    pass


def explain(model, text):
    pass


model = make_pipeline(CountVectorizer(), LogisticRegression(C=10))
model.fit(texts, labels)
good, bad = markers(model, 5)
print(good)
print(bad)
for t in ("Fresh cake but rude staff", "Quiet room, cold tea"):
    print(t, "->", model.predict([t])[0], explain(model, t))
---solution
import csv
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

with open("reviews.csv", encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
texts = [r["text"] for r in rows]
labels = [r["label"] for r in rows]


def markers(model, k):
    words = model[0].get_feature_names_out()
    w = model[1].coef_[0]
    order = np.argsort(w)
    return [str(words[i]) for i in order[::-1][:k]], [str(words[i]) for i in order[:k]]


def explain(model, text):
    vocab = model[0].vocabulary_
    w = model[1].coef_[0]
    analyzer = model[0].build_analyzer()
    found = {word: round(float(w[vocab[word]]), 2) for word in analyzer(text) if word in vocab}
    return sorted(found.items(), key=lambda item: -item[1])


model = make_pipeline(CountVectorizer(), LogisticRegression(C=10))
model.fit(texts, labels)
good, bad = markers(model, 5)
print(good)
print(bad)
for t in ("Fresh cake but rude staff", "Quiet room, cold tea"):
    print(t, "->", model.predict([t])[0], explain(model, t))
---tests
stdout:
['fresh', 'excellent', 'good', 'great', 'delicious']
['cold', 'rude', 'burnt', 'stale', 'slow']
Fresh cake but rude staff -> pos [('fresh', 2.26), ('cake', 1.13), ('staff', 0.32), ('rude', -1.51)]
Quiet room, cold tea -> neg [('quiet', 0.75), ('room', 0.14), ('tea', -0.14), ('cold', -1.65)]
---hint
Словарь модели — `model[0].vocabulary_` (слово → номер столбца), веса — `model[1].coef_[0]`. Разбить текст на слова так же, как векторизатор, помогает `model[0].build_analyzer()`.
````

````task
id: ai-ex-13-nb
title: Наивный Байес вручную
---
Реализуйте наивный Байес для двух классов сами: `fit(texts, labels)` считает для каждого класса частоты слов (`[a-z]+` после `lower()`); `log_prob(word, cls)` — `ln((count + 1) / (total + V))`, где `total` — всего слов класса, `V` — размер общего словаря (сглаживание Лапласа); `predict(text)` — класс с наибольшей суммой `ln P(класс) + Σ log_prob` по словам текста, которые есть в словаре. Напечатайте точность на всех отзывах и предсказания для трёх фраз.
---starter
import csv
import math
import re
from collections import Counter

with open("reviews.csv", encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
texts = [r["text"] for r in rows]
labels = [r["label"] for r in rows]

counts = {}
prior = {}
vocab = set()


def fit(texts, labels):
    pass


def log_prob(word, cls):
    pass


def predict(text):
    pass


fit(texts, labels)
print(len(vocab), sorted(prior.items()))
accuracy = sum(predict(t) == y for t, y in zip(texts, labels)) / len(texts)
print(f"train accuracy: {accuracy:.2f}")
for t in ("Lovely fresh cake", "Dirty cups and a long wait", "Spaceship"):
    print(t, "->", predict(t))
---solution
import csv
import math
import re
from collections import Counter

with open("reviews.csv", encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
texts = [r["text"] for r in rows]
labels = [r["label"] for r in rows]

counts = {}
prior = {}
vocab = set()


def words_of(text):
    return re.findall(r"[a-z]+", text.lower())


def fit(texts, labels):
    for cls in sorted(set(labels)):
        counts[cls] = Counter()
        prior[cls] = labels.count(cls) / len(labels)
    for text, cls in zip(texts, labels):
        words = words_of(text)
        counts[cls].update(words)
        vocab.update(words)


def log_prob(word, cls):
    total = sum(counts[cls].values())
    return math.log((counts[cls][word] + 1) / (total + len(vocab)))


def predict(text):
    best, best_score = None, -math.inf
    for cls in sorted(counts):
        score = math.log(prior[cls]) + sum(log_prob(w, cls) for w in words_of(text) if w in vocab)
        if score > best_score:
            best, best_score = cls, score
    return best


fit(texts, labels)
print(len(vocab), sorted(prior.items()))
accuracy = sum(predict(t) == y for t, y in zip(texts, labels)) / len(texts)
print(f"train accuracy: {accuracy:.2f}")
for t in ("Lovely fresh cake", "Dirty cups and a long wait", "Spaceship"):
    print(t, "->", predict(t))
---tests
stdout:
171 [('neg', 0.5), ('pos', 0.5)]
train accuracy: 1.00
Lovely fresh cake -> pos
Dirty cups and a long wait -> neg
Spaceship -> neg
---rules
forbid /sklearn/ Write naive Bayes yourself.
---hint
Логарифмы складывают вместо перемножения вероятностей: произведение многих маленьких чисел ушло бы в ноль. Если в тексте нет знакомых слов, решает только `ln P(класс)`; при равенстве побеждает первый класс по алфавиту — `neg`.
````
