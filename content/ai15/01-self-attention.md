---
id: ai-self-attention
title: Самовнимание
summary: Каждый токен фразы делает запрос ко всем токенам той же фразы; запросы, ключи и значения — три линейных слоя от одних и тех же векторов; матрица внимания (T, T); все шаги сразу, без цикла по времени; без позиций порядок слов не важен — проверка перестановкой; маска будущего для языковой модели; сколько это стоит — T² оценок.
---

## Фраза смотрит сама на себя

В уроке AI 14.5 запросы шли от перевода, а ключи и значения — от оригинала. **Самовнимание** (*self-attention*) берёт всё из одной и той же фразы: каждый токен спрашивает все токены своей фразы (и себя), «что здесь важно для меня?». Слово `it` во фразе «the animal didn't cross the street because it was tired» должно узнать, что речь о `animal`, — и для этого ему нужно посмотреть на другие слова.

Вход — матрица `X` формы `(T, d)`: векторы `T` токенов (эмбеддинги, урок AI 13.5). Из неё тремя **обучаемыми** матрицами получают три роли:

```text
Q = X · Wq      K = X · Wk      V = X · Wv            (каждая — (T, d_k))
out = softmax(Q · Kᵀ / √d_k) · V                       (T, d_k)
```

Один и тот же вектор слова даёт и вопрос («что я ищу»), и ключ («по чему меня находить»), и значение («что я передам тому, кто меня нашёл») — для этого три разные матрицы.

```python
import numpy as np

rng = np.random.default_rng(0)
T, d, dk = 5, 8, 4
X = rng.normal(size=(T, d))                           # 5 tokens, 8 numbers each
Wq, Wk, Wv = (rng.normal(0, d ** -0.5, (d, dk)) for _ in range(3))


def self_attention(X):
    Q, K, V = X @ Wq, X @ Wk, X @ Wv
    scores = Q @ K.T / np.sqrt(dk)                    # (T, T): every token with every token
    w = np.exp(scores - scores.max(axis=1, keepdims=True))
    w /= w.sum(axis=1, keepdims=True)
    return w @ V, w


out, w = self_attention(X)
print("out:", out.shape, " weights:", w.shape)
print(w.round(2))
print("weights:", Wq.size + Wk.size + Wv.size, "- independent of the phrase length")
```

Никакого цикла по времени: все `T` токенов обрабатываются одним умножением матриц — на видеокарте это намного быстрее RNN, которая обязана идти шаг за шагом. И любое слово видит любое другое **напрямую**, за один шаг: путь градиента между далёкими словами не проходит через десятки множителей (урок AI 14.4).

## Порядок не виден

У самовнимания есть неожиданное свойство: оно **не знает порядка** слов. Переставим токены — выходы переставятся точно так же, но сами не изменятся. Для самовнимания фраза — это мешок векторов:

```python
import numpy as np

rng = np.random.default_rng(0)
T, d, dk = 5, 8, 4
X = rng.normal(size=(T, d))
Wq, Wk, Wv = (rng.normal(0, d ** -0.5, (d, dk)) for _ in range(3))


def self_attention(X):
    Q, K, V = X @ Wq, X @ Wk, X @ Wv
    scores = Q @ K.T / np.sqrt(dk)
    w = np.exp(scores - scores.max(axis=1, keepdims=True))
    w /= w.sum(axis=1, keepdims=True)
    return w @ V


perm = np.array([3, 0, 4, 1, 2], dtype=np.int64)
out = self_attention(X)
out_perm = self_attention(X[perm])
print("same rows, new order:", np.allclose(out_perm, out[perm]))
```

«Собака кусает человека» и «человек кусает собаку» снова неразличимы — как в мешке слов. Поэтому к векторам токенов добавляют **позицию** (урок AI 15.3).

## Маска будущего

Языковая модель предсказывает следующий токен (урок AI 13.6). Если при обучении токен `t` сможет посмотреть на токен `t + 1`, он просто его спишет. Поэтому в модели-«писателе» (GPT) используют **маску будущего** (*causal mask*): токен видит только себя и тех, кто левее. Это нижний треугольник матрицы (урок AI 14.5 — маска):

```python
import numpy as np

T = 5
causal = np.tril(np.ones((T, T), dtype=bool))
print(causal.astype(int))

rng = np.random.default_rng(1)
scores = rng.normal(size=(T, T))
masked = np.where(causal, scores, -np.inf)
w = np.exp(masked - masked.max(axis=1, keepdims=True))
w /= w.sum(axis=1, keepdims=True)
print(w.round(2))
```

Первый токен может смотреть только на себя (вес 1), последний — на всех. Благодаря маске одна фраза из `T` токенов при обучении даёт сразу `T` примеров «контекст → следующий токен», и все они считаются параллельно.

## Цена

Матрица внимания — `T × T`: каждый токен с каждым. Удвоили длину контекста — оценок вчетверо больше:

```python
for T in (128, 1024, 8192, 131072):
    scores = T * T
    print(f"context {T:7,}: {scores:>17,} scores per head, {scores * 4 / 2**20:>10,.0f} MB in float32")
```

Поэтому длина контекста языковых моделей долго была ограничена, и ради длинного контекста придумано много хитростей: вычислять внимание кусками, не храня всю матрицу, смотреть только на ближних соседей и другие.

```quiz
? Откуда берутся запросы, ключи и значения в самовнимании?
+ из векторов той же фразы, умноженных на три разные обучаемые матрицы
- запросы — из перевода, ключи — из оригинала
- это одна и та же матрица X

? Что будет с выходом самовнимания, если переставить токены входа?
+ выходы переставятся так же, но не изменятся — порядок слов самовнимание не видит
- выход не изменится совсем
- выход станет случайным

? Зачем языковой модели маска будущего?
+ чтобы токен не видел следующих токенов, которые модель должна предсказать
- чтобы ускорить вычисления вдвое
- чтобы забывать старые токены

? Во сколько раз растёт число оценок внимания при удвоении контекста?
+ в 4 раза
- в 2 раза
- не меняется
```

## Практика

````task
id: ai-ex-15-causal
title: Причинное самовнимание
---
Напишите `causal_self_attention(X, Wq, Wk, Wv)` — самовнимание с маской будущего; вернуть `(выход, веса)`. Проверьте главное свойство: если изменить последний токен, выходы всех **предыдущих** токенов не изменятся, а выход последнего — изменится.
---starter
import numpy as np


def causal_self_attention(X, Wq, Wk, Wv):
    pass


rng = np.random.default_rng(4)
T, d, dk = 6, 8, 4
X = rng.normal(size=(T, d))
Wq, Wk, Wv = (rng.normal(0, 0.35, (d, dk)) for _ in range(3))
out, w = causal_self_attention(X, Wq, Wk, Wv)
print(w[:3].round(3))
print(np.allclose(np.triu(w, 1), 0), np.allclose(w.sum(axis=1), 1))
X2 = X.copy()
X2[-1] = rng.normal(size=d)
out2, _ = causal_self_attention(X2, Wq, Wk, Wv)
print(np.allclose(out[:-1], out2[:-1]), np.allclose(out[-1], out2[-1]))
---solution
import numpy as np


def causal_self_attention(X, Wq, Wk, Wv):
    Q, K, V = X @ Wq, X @ Wk, X @ Wv
    T, dk = Q.shape
    scores = Q @ K.T / np.sqrt(dk)
    scores = np.where(np.tril(np.ones((T, T), dtype=bool)), scores, -np.inf)
    w = np.exp(scores - scores.max(axis=1, keepdims=True))
    w /= w.sum(axis=1, keepdims=True)
    return w @ V, w


rng = np.random.default_rng(4)
T, d, dk = 6, 8, 4
X = rng.normal(size=(T, d))
Wq, Wk, Wv = (rng.normal(0, 0.35, (d, dk)) for _ in range(3))
out, w = causal_self_attention(X, Wq, Wk, Wv)
print(w[:3].round(3))
print(np.allclose(np.triu(w, 1), 0), np.allclose(w.sum(axis=1), 1))
X2 = X.copy()
X2[-1] = rng.normal(size=d)
out2, _ = causal_self_attention(X2, Wq, Wk, Wv)
print(np.allclose(out[:-1], out2[:-1]), np.allclose(out[-1], out2[-1]))
---tests
stdout:
[[1.    0.    0.    0.    0.    0.   ]
 [0.652 0.348 0.    0.    0.    0.   ]
 [0.35  0.463 0.187 0.    0.    0.   ]]
True True
True False
---hint
Маска — `np.tril(np.ones((T, T), dtype=bool))`; где `False`, оценка `−∞`. Над диагональю веса должны быть ровно 0 — это проверяет `np.triu(w, 1)`.
````

````task
id: ai-ex-15-pronoun
title: На кого смотрит «it»
---
Векторы слов и матрицы `Wq`, `Wk` подобраны вручную так, что запрос местоимения похож на ключи существительных. Напишите `attention_of(word)` — веса внимания этого слова ко всем словам фразы (самовнимание без маски, `d_k = 2`), и напечатайте три слова, на которые `it` смотрит сильнее всего, с весами до 2 знаков. Затем «уберите» `animal` (замените его вектор на вектор `the`) — куда теперь смотрит `it`?
---starter
import numpy as np

words = ["the", "animal", "crossed", "the", "street", "because", "it", "was", "tired"]
vec = {"the": [0, 0, 0], "animal": [1, 0, 1], "street": [1, 0, 0], "crossed": [0, 1, 0],
       "because": [0, 0, 0], "it": [0, 0, 1], "was": [0, 1, 0], "tired": [0, 1, 1]}
Wq = np.array([[0.0, 0.0], [0.0, 0.0], [3.0, 2.0]])     # "it" asks: a noun (1st) that can be tired (2nd)
Wk = np.array([[2.0, 0.0], [0.0, 0.0], [0.0, 3.0]])     # a noun says so in the 1st number, "can be tired" in the 2nd


def attention_of(word, X):
    pass


X = np.array([vec[w] for w in words], dtype=np.float64)
w = attention_of("it", X)
top = sorted(range(len(words)), key=lambda i: (-round(float(w[i]), 6), i))[:3]
print([(words[i], round(float(w[i]), 2)) for i in top])
X[1] = vec["the"]
w = attention_of("it", X)
top = sorted(range(len(words)), key=lambda i: (-round(float(w[i]), 6), i))[:3]
print([(words[i], round(float(w[i]), 2)) for i in top])
---solution
import numpy as np

words = ["the", "animal", "crossed", "the", "street", "because", "it", "was", "tired"]
vec = {"the": [0, 0, 0], "animal": [1, 0, 1], "street": [1, 0, 0], "crossed": [0, 1, 0],
       "because": [0, 0, 0], "it": [0, 0, 1], "was": [0, 1, 0], "tired": [0, 1, 1]}
Wq = np.array([[0.0, 0.0], [0.0, 0.0], [3.0, 2.0]])
Wk = np.array([[2.0, 0.0], [0.0, 0.0], [0.0, 3.0]])


def attention_of(word, X):
    i = words.index(word)
    Q, K = X @ Wq, X @ Wk
    scores = K @ Q[i] / np.sqrt(2)
    w = np.exp(scores - scores.max())
    return w / w.sum()


X = np.array([vec[w] for w in words], dtype=np.float64)
w = attention_of("it", X)
top = sorted(range(len(words)), key=lambda i: (-round(float(w[i]), 6), i))[:3]
print([(words[i], round(float(w[i]), 2)) for i in top])
X[1] = vec["the"]
w = attention_of("it", X)
top = sorted(range(len(words)), key=lambda i: (-round(float(w[i]), 6), i))[:3]
print([(words[i], round(float(w[i]), 2)) for i in top])
---tests
stdout:
[('animal', 0.96), ('street', 0.01), ('it', 0.01)]
[('street', 0.32), ('it', 0.32), ('tired', 0.32)]
---hint
Запрос слова — его строка `X @ Wq`, ключи — все строки `X @ Wk`. Оценки — `K @ q / √2`, затем softmax. Слово `it` ищет существительное, которое может устать: у `animal` есть оба признака.
````
