---
id: ai-attention
title: Механизм внимания
summary: Узкое место кодировщика-декодировщика — вся фраза в одном векторе; внимание — взвешенное среднее всех состояний с весами по сходству; мягкий поиск по словарю — запрос, ключи, значения; скалярное произведение и softmax; деление на √d и почему; матрица внимания для перевода; маска; внимание без рекуррентности — шаг к трансформеру.
---

## Узкое место

Для перевода сначала делали так: одна RNN (**кодировщик**) читает фразу и сжимает её в последнее состояние, вторая (**декодировщик**) из этого вектора пишет перевод. Вся фраза — в одном векторе фиксированной длины, хоть в ней три слова, хоть пятьдесят. На длинных фразах качество падало: в конце декодировщик «забывал» начало.

В 2014 году Бахданау, Чо и Бенжио предложили **внимание** (*attention*): пусть декодировщик на каждом шаге смотрит не на один итоговый вектор, а на **все** состояния кодировщика и сам выбирает, на какие обратить внимание. Чтобы перевести слово, нужно смотреть прежде всего на соответствующее слово оригинала.

## Мягкий поиск по словарю

Внимание удобно понимать как **мягкий словарь**. В обычном словаре `dict` запрос либо совпадает с ключом, либо нет, и возвращается одно значение. Во внимании:

1. у каждого элемента есть **ключ** `k` (вектор) и **значение** `v` (вектор);
2. **запрос** `q` сравнивается со всеми ключами скалярным произведением — оценка сходства;
3. оценки превращаются в веса softmax'ом (урок AI 2.6) — положительные, в сумме 1;
4. ответ — **взвешенное среднее** значений.

```python
import numpy as np


def softmax(z):
    e = np.exp(z - z.max())
    return e / e.sum()


# keys: what each item "is about"; values: what it returns
keys = np.array([[1.0, 0.0], [0.0, 1.0], [0.7, 0.7]])     # fruit, animal, fruit-and-animal
values = np.array([[10.0], [20.0], [30.0]])

for q in ([1.0, 0.0], [0.0, 1.0], [4.0, 0.0], [0.5, 0.5]):
    q = np.array(q)
    scores = keys @ q
    weights = softmax(scores)
    print(q, "weights", weights.round(3), "-> answer", (weights @ values).round(2))
```

Чем длиннее запрос по направлению ключа, тем **резче** веса: у запроса `[4, 0]` первому элементу достаётся уже 0,76, а при ещё более длинном запросе внимание стало бы обычным поиском одного ключа. Слабый запрос `[0.5, 0.5]` распределяет веса почти поровну. И всё это дифференцируемо: сеть может учиться, **куда смотреть**, градиентным спуском.

## Масштаб √d

В трансформерах (часть 15) оценку делят на `√d`, где `d` — длина векторов. Причина — статистика: скалярное произведение двух случайных векторов длины `d` с единичным разбросом координат имеет разброс `√d`. При `d = 512` оценки порядка десятков, softmax выдаёт почти one-hot, и градиенты через него почти нулевые:

```python
import numpy as np

rng = np.random.default_rng(0)
for d in (4, 64, 512):
    q = rng.normal(size=d)
    K = rng.normal(size=(8, d))
    scores = K @ q
    for name, s in (("raw", scores), ("scaled", scores / np.sqrt(d))):
        w = np.exp(s - s.max())
        w /= w.sum()
        print(f"d={d:3} {name:6} std of scores {s.std():6.2f}  max weight {w.max():.3f}")
```

После деления на `√d` разброс оценок около 1 при любой длине, и веса остаются «мягкими».

## Матрица внимания

Для целой фразы внимание считают сразу для всех запросов: `Q` — матрица запросов `(n, d)`, `K` — ключей `(m, d)`, `V` — значений `(m, dv)`. Оценки — `Q · Kᵀ` формы `(n, m)`, softmax — по строкам, ответ — `weights · V`:

```text
Attention(Q, K, V) = softmax(Q · Kᵀ / √d) · V
```

Игрушечный «перевод»: у слов английской фразы и их немецких соответствий заданы векторы-смыслы (в обученной сети их выучили бы слои). Матрица весов показывает, на какое слово оригинала смотрит каждое слово перевода:

```python
import numpy as np

meaning = {                      # hand-made 4-number "meanings"
    "the": [1, 0, 0, 0], "der": [1, 0, 0, 0.2],
    "cat": [0, 1, 0, 0], "katze": [0, 1, 0.1, 0],
    "sleeps": [0, 0, 1, 0], "schläft": [0.1, 0, 1, 0],
    "here": [0, 0, 0, 1], "hier": [0, 0.1, 0, 1],
}
src = ["the", "cat", "sleeps", "here"]
dst = ["der", "katze", "schläft", "hier"]
K = np.array([meaning[w] for w in src], dtype=np.float64)
Q = np.array([meaning[w] for w in dst], dtype=np.float64)
d = K.shape[1]

scores = Q @ K.T / np.sqrt(d) * 6          # * 6: sharper, like a trained network
W = np.exp(scores - scores.max(axis=1, keepdims=True))
W /= W.sum(axis=1, keepdims=True)
print("         " + "".join(f"{w:>8}" for w in src))
for word, row in zip(dst, W):
    print(f"{word:>9}" + "".join(f"{x:8.2f}" for x in row))
print("rows sum to", W.sum(axis=1).round(6).tolist())
```

Каждая строка — распределение внимания одного слова перевода; самые большие веса на диагонали. В настоящих переводах порядок слов разный («the black cat» → «le chat noir»), и тогда большие веса уходят с диагонали — внимание само находит соответствие.

## Маска

Иногда часть ключей смотреть нельзя: дополнение `<pad>` в коротких фразах пачки (урок AI 13.1) или, в языковой модели, **будущие** слова — модель не должна подглядывать в то, что ей предстоит предсказать. Такие оценки заменяют на `−∞` до softmax, и их веса становятся ровно 0:

```python
import numpy as np

scores = np.array([[2.0, 1.0, 0.5, 3.0],
                   [0.5, 2.5, 1.0, 0.0]])
mask = np.array([True, True, True, False])          # the last key is <pad>
masked = np.where(mask, scores, -np.inf)
w = np.exp(masked - masked.max(axis=1, keepdims=True))
w /= w.sum(axis=1, keepdims=True)
print(w.round(3))
```

## Внимание без рекуррентности

В модели с вниманием RNN всё ещё читала фразу по шагу — медленно и с тем же затуханием. В 2017 году статья «Attention Is All You Need» (Васвани и др.) показала, что рекуррентность можно убрать совсем: пусть каждое слово фразы само делает запрос ко **всем** словам той же фразы — **самовнимание** (*self-attention*). Все шаги считаются одновременно матричным умножением, а любое слово «видит» любое другое за один шаг, без затухания. Так устроен **трансформер** — часть 15.

```quiz
? Какое узкое место у кодировщика-декодировщика без внимания?
+ вся входная фраза сжимается в один вектор фиксированной длины
- декодировщик не может генерировать длинные фразы
- кодировщик не умеет читать слова

? Что возвращает внимание?
+ взвешенное среднее значений с весами softmax от сходства запроса с ключами
- значение ключа, ближайшего к запросу
- сумму всех ключей

? Зачем оценки делят на √d?
+ иначе при больших d оценки огромны, softmax почти one-hot, градиенты почти нулевые
- чтобы веса в сумме давали 1
- чтобы ускорить умножение матриц

? Как маска запрещает смотреть на ключ?
+ его оценку заменяют на −∞ до softmax, и вес становится 0
- ключ удаляют из матрицы после softmax
- вес умножают на −1
```

## Практика

````task
id: ai-ex-14-attention
title: Внимание одной функцией
---
Напишите `attention(Q, K, V, mask=None)`: `softmax(Q · Kᵀ / √d) · V` по строкам, где `d` — число столбцов `Q`; `mask` формы `(n, m)` из `True`/`False` — где `False`, вес должен быть 0. Верните `(ответ, веса)`. Устойчивый softmax — с вычитанием максимума строки.
---starter
import numpy as np


def attention(Q, K, V, mask=None):
    pass


rng = np.random.default_rng(3)
Q, K, V = rng.normal(size=(2, 4)), rng.normal(size=(3, 4)), rng.normal(size=(3, 2))
out, w = attention(Q, K, V)
print(out.round(3))
print(w.round(3), w.sum(axis=1).round(6))
mask = np.array([[True, False, False], [True, True, False]])
out, w = attention(Q, K, V, mask)
print(w.round(3))
print(np.allclose(out[0], V[0]))
---solution
import numpy as np


def attention(Q, K, V, mask=None):
    d = Q.shape[1]
    scores = Q @ K.T / np.sqrt(d)
    if mask is not None:
        scores = np.where(mask, scores, -np.inf)
    w = np.exp(scores - scores.max(axis=1, keepdims=True))
    w /= w.sum(axis=1, keepdims=True)
    return w @ V, w


rng = np.random.default_rng(3)
Q, K, V = rng.normal(size=(2, 4)), rng.normal(size=(3, 4)), rng.normal(size=(3, 2))
out, w = attention(Q, K, V)
print(out.round(3))
print(w.round(3), w.sum(axis=1).round(6))
mask = np.array([[True, False, False], [True, True, False]])
out, w = attention(Q, K, V, mask)
print(w.round(3))
print(np.allclose(out[0], V[0]))
---tests
stdout:
[[ 0.076  0.171]
 [ 0.407 -0.104]]
[[0.002 0.355 0.644]
 [0.155 0.766 0.079]] [1. 1.]
[[1.    0.    0.   ]
 [0.169 0.831 0.   ]]
True
---hint
Оценки — `Q @ K.T / np.sqrt(d)`, маска — `np.where(mask, scores, -np.inf)`. Максимум строки и сумма — с `axis=1, keepdims=True`. Если в строке разрешён один ключ, ответ — ровно его значение.
````

````task
id: ai-ex-14-soft-lookup
title: Мягкий словарь цен
---
Есть «словарь» товаров: ключ — вектор `[сладость, сытность]`, значение — цена. Напишите `soft_price(query, sharpness)` — внимание с запросом `sharpness · query` (без деления на √d): взвешенное среднее цен. Напечатайте цены для запроса «что-то сладкое» `[1, 0]` при резкости 0, 1, 5 и 50 (2 знака) и для запроса «сытное» при резкости 50. Объясните себе: что будет при резкости 0?
---starter
import numpy as np

keys = np.array([[0.9, 0.1], [0.8, 0.3], [0.1, 0.9], [0.2, 0.8]])    # cake, cookie, soup, sandwich
prices = np.array([4.0, 2.0, 6.0, 5.0])


def soft_price(query, sharpness):
    pass


for s in (0, 1, 5, 50):
    print(s, round(soft_price(np.array([1.0, 0.0]), s), 2))
print("filling", round(soft_price(np.array([0.0, 1.0]), 50), 2))
---solution
import numpy as np

keys = np.array([[0.9, 0.1], [0.8, 0.3], [0.1, 0.9], [0.2, 0.8]])    # cake, cookie, soup, sandwich
prices = np.array([4.0, 2.0, 6.0, 5.0])


def soft_price(query, sharpness):
    scores = keys @ (sharpness * query)
    w = np.exp(scores - scores.max())
    w /= w.sum()
    return float(w @ prices)


for s in (0, 1, 5, 50):
    print(s, round(soft_price(np.array([1.0, 0.0]), s), 2))
print("filling", round(soft_price(np.array([0.0, 1.0]), 50), 2))
---tests
stdout:
0 4.25
1 3.85
5 3.31
50 3.99
filling 5.99
---hint
При резкости 0 все оценки равны, веса одинаковые — ответ просто средняя цена. При большой резкости почти весь вес достаётся ближайшему ключу: внимание превращается в обычный поиск.
````
