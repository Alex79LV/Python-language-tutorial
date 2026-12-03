---
id: ai-multihead
title: Многоголовое внимание
summary: Одна голова — одно распределение внимания на токен; несколько голов смотрят на разное — одна на соседа слева, другая на начало фразы; разбиение d на h голов по d/h, склейка и выходная матрица Wo; та же стоимость, что у одной большой головы; форма (T, h, d/h) и транспонирование; подсчёт весов.
---

## Зачем несколько голов

Одна «голова» внимания даёт каждому токену **одно** распределение весов — один взгляд на фразу. А слову нужно сразу несколько: глаголу — найти подлежащее и дополнение, местоимению — существительное, любому слову — соседа слева. Поэтому в трансформере внимание **многоголовое** (*multi-head*): несколько независимых голов со своими `Wq`, `Wk`, `Wv` считаются параллельно, их выходы склеиваются и проходят через ещё одну матрицу `Wo`.

Чтобы общий размер не рос, размер вектора `d` делят между головами: при `d = 512` и 8 головах у каждой головы `d_k = 64`. Тогда стоимость та же, что у одной головы размера 512, а взглядов — восемь.

## Головы, собранные вручную

Покажем две головы, которые делают разное. Векторы токенов здесь — только позиции one-hot (6 позиций), а матрицы подобраны так, что первая голова смотрит на **предыдущий** токен, а вторая — на **первый** токен фразы:

```python
import numpy as np

T = 6
X = np.eye(T)                              # token t is just its position t
causal = np.tril(np.ones((T, T), dtype=bool))
shift = np.eye(T, k=1)                     # row j has a 1 in column j + 1: "I am the previous of j + 1"


def head(X, Wq, Wk):
    scores = (X @ Wq) @ (X @ Wk).T
    scores = np.where(causal, scores, -np.inf)
    w = np.exp(scores - scores.max(axis=1, keepdims=True))
    return w / w.sum(axis=1, keepdims=True)


prev = head(X, 8 * np.eye(T), 8 * shift)                      # query "position t", key "I precede t + 1"
first = head(X, 8 * np.ones((T, 1)), 8 * np.eye(T)[:, :1])    # every query matches only the key of position 0
print("head 1 (previous token):")
print(prev.round(2))
print("head 2 (first token):")
print(first.round(2))
```

У первой головы каждая строка (кроме первой — у неё нет предыдущего) смотрит на столбец левее диагонали, у второй — все смотрят в нулевой столбец. Обученные трансформеры действительно выращивают такие головы сами: «предыдущий токен» — одна из первых найденных в них закономерностей. Головы, которые копируют то, что шло за похожим токеном раньше в тексте, называют *induction heads*; на них во многом держится умение модели продолжать узор из примеров в запросе.

## Как считают все головы сразу

В коде головы не перебирают циклом. Считают `Q`, `K`, `V` целиком размера `d`, потом **разрезают** последнюю ось на `h` частей и переставляют оси так, чтобы головы стали отдельной осью, — форма `(h, T, d_k)`. Умножение матриц с такими массивами работает по всем головам сразу (`@` для трёхмерных массивов перемножает последние две оси):

```python
import numpy as np

rng = np.random.default_rng(0)
T, d, h = 5, 8, 2
dk = d // h
X = rng.normal(size=(T, d))
Wq, Wk, Wv, Wo = (rng.normal(0, d ** -0.5, (d, d)) for _ in range(4))


def split_heads(M):                        # (T, d) -> (h, T, dk)
    return M.reshape(T, h, dk).transpose(1, 0, 2)


Q, K, V = split_heads(X @ Wq), split_heads(X @ Wk), split_heads(X @ Wv)
scores = Q @ K.transpose(0, 2, 1) / np.sqrt(dk)          # (h, T, T)
w = np.exp(scores - scores.max(axis=-1, keepdims=True))
w /= w.sum(axis=-1, keepdims=True)
heads = w @ V                                            # (h, T, dk)
concat = heads.transpose(1, 0, 2).reshape(T, d)          # back to (T, d)
out = concat @ Wo
print("Q:", Q.shape, " scores:", scores.shape, " out:", out.shape)

# the same with a loop over heads - for the check
loop = []
for i in range(h):
    cols = slice(i * dk, (i + 1) * dk)
    q, k, v = (X @ Wq)[:, cols], (X @ Wk)[:, cols], (X @ Wv)[:, cols]
    s = q @ k.T / np.sqrt(dk)
    a = np.exp(s - s.max(axis=1, keepdims=True))
    loop.append((a / a.sum(axis=1, keepdims=True)) @ v)
print(np.allclose(np.hstack(loop) @ Wo, out))
```

## Сколько весов

У многоголового внимания четыре матрицы `d × d` (`Wq`, `Wk`, `Wv`, `Wo`) и, обычно, смещения к ним. Число весов от числа голов **не зависит**:

```python
def attention_params(d, bias=True):
    return 4 * d * d + (4 * d if bias else 0)


for d in (64, 512, 768, 4096):
    print(f"d = {d:4}: {attention_params(d):>12,} weights for any number of heads")
```

`d = 768` — размер маленькой GPT-2 (12 голов по 64): у одного слоя внимания 2,36 миллиона весов.

```quiz
? Зачем трансформеру несколько голов внимания?
+ каждая голова даёт свой взгляд: разные головы могут искать разные связи между словами
- чтобы обрабатывать несколько фраз одновременно
- чтобы увеличить длину контекста

? Как меняется число весов многоголового внимания с ростом числа голов при том же d?
+ не меняется: d делится между головами
- растёт пропорционально числу голов
- уменьшается

? Что делает матрица Wo?
+ смешивает склеенные выходы голов обратно в вектор размера d
- считает оценки внимания
- хранит позиции токенов

? Какой формы оценки внимания для h голов и T токенов?
+ (h, T, T)
- (T, d)
- (h, d, d)
```

## Практика

````task
id: ai-ex-15-mha
title: Многоголовое внимание с маской
---
Напишите `multi_head(X, Wq, Wk, Wv, Wo, h, causal=False)`: разбиение на `h` голов через `reshape` и `transpose`, масштаб `√d_k`, маска будущего при `causal=True`, склейка и `Wo`. Вернуть `(выход, веса формы (h, T, T))`. Сравните с одной головой (`h = 1`) и проверьте, что при `causal=True` строка 0 весов каждой головы — `[1, 0, 0, …]`.
---starter
import numpy as np


def multi_head(X, Wq, Wk, Wv, Wo, h, causal=False):
    pass


rng = np.random.default_rng(5)
T, d = 4, 6
X = rng.normal(size=(T, d))
Wq, Wk, Wv, Wo = (rng.normal(0, 0.4, (d, d)) for _ in range(4))
for h in (1, 2, 3):
    out, w = multi_head(X, Wq, Wk, Wv, Wo, h)
    print(h, out.shape, w.shape, out[0].round(3))
out, w = multi_head(X, Wq, Wk, Wv, Wo, 3, causal=True)
print(w[:, 0].round(3).tolist())
print(w[1].round(3))
---solution
import numpy as np


def multi_head(X, Wq, Wk, Wv, Wo, h, causal=False):
    T, d = X.shape
    dk = d // h

    def split(M):
        return M.reshape(T, h, dk).transpose(1, 0, 2)

    Q, K, V = split(X @ Wq), split(X @ Wk), split(X @ Wv)
    scores = Q @ K.transpose(0, 2, 1) / np.sqrt(dk)
    if causal:
        scores = np.where(np.tril(np.ones((T, T), dtype=bool)), scores, -np.inf)
    w = np.exp(scores - scores.max(axis=-1, keepdims=True))
    w /= w.sum(axis=-1, keepdims=True)
    concat = (w @ V).transpose(1, 0, 2).reshape(T, d)
    return concat @ Wo, w


rng = np.random.default_rng(5)
T, d = 4, 6
X = rng.normal(size=(T, d))
Wq, Wk, Wv, Wo = (rng.normal(0, 0.4, (d, d)) for _ in range(4))
for h in (1, 2, 3):
    out, w = multi_head(X, Wq, Wk, Wv, Wo, h)
    print(h, out.shape, w.shape, out[0].round(3))
out, w = multi_head(X, Wq, Wk, Wv, Wo, 3, causal=True)
print(w[:, 0].round(3).tolist())
print(w[1].round(3))
---tests
stdout:
1 (4, 6) (1, 4, 4) [ 0.017 -0.087  0.297  0.232 -0.12  -0.273]
2 (4, 6) (2, 4, 4) [ 0.196 -0.144  0.252  0.5   -0.215 -0.2  ]
3 (4, 6) (3, 4, 4) [ 0.103 -0.294  0.208  0.296 -0.138 -0.415]
[[1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0]]
[[1.    0.    0.    0.   ]
 [0.564 0.436 0.    0.   ]
 [0.2   0.306 0.494 0.   ]
 [0.273 0.223 0.226 0.278]]
---hint
`(T, d) → (T, h, d_k) → (h, T, d_k)`: `reshape(T, h, dk).transpose(1, 0, 2)`. Обратно — `transpose(1, 0, 2).reshape(T, d)`. Ключи для оценок — `K.transpose(0, 2, 1)`.
````

````task
id: ai-ex-15-count-params
title: Веса слоя внимания
---
Напишите `mha_params(d, h, bias=True)` — число весов многоголового внимания; если `d` не делится на `h`, вызовите `ValueError` с сообщением `d must be divisible by h`. И `kv_cache_bytes(layers, d, T, bytes_per_number=2)` — сколько байт занимают сохранённые ключи и значения всех слоёв для контекста из `T` токенов (так модель не пересчитывает их при генерации). Напечатайте ответы для размеров GPT-2 small (12 слоёв, `d = 768`, 12 голов) и для контекста 1024.
---starter
def mha_params(d, h, bias=True):
    pass


def kv_cache_bytes(layers, d, T, bytes_per_number=2):
    pass


print(mha_params(768, 12), mha_params(768, 12, bias=False), mha_params(64, 1))
try:
    mha_params(100, 3)
except ValueError as e:
    print("ValueError:", e)
print(12 * mha_params(768, 12))
size = kv_cache_bytes(12, 768, 1024)
print(size, f"{size / 2**20:.1f} MB")
---solution
def mha_params(d, h, bias=True):
    if d % h:
        raise ValueError("d must be divisible by h")
    return 4 * d * d + (4 * d if bias else 0)


def kv_cache_bytes(layers, d, T, bytes_per_number=2):
    return layers * 2 * T * d * bytes_per_number      # keys and values: two (T, d) matrices per layer


print(mha_params(768, 12), mha_params(768, 12, bias=False), mha_params(64, 1))
try:
    mha_params(100, 3)
except ValueError as e:
    print("ValueError:", e)
print(12 * mha_params(768, 12))
size = kv_cache_bytes(12, 768, 1024)
print(size, f"{size / 2**20:.1f} MB")
---tests
stdout:
2362368 2359296 16640
ValueError: d must be divisible by h
28348416
37748736 36.0 MB
---hint
Четыре матрицы `d × d` и четыре смещения длины `d`; от `h` число не зависит, но `h` должно делить `d`. Кэш: на каждый слой — ключи и значения, две матрицы `(T, d)`.
````
