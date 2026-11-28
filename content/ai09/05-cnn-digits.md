---
id: ai-cnn-digits
title: Свёрточная сеть для цифр
summary: Сеть «свёртка 3 × 3 → ReLU → пулинг → полносвязный слой» на NumPy с Adam; сравнение с обычной сетью по точности, числу весов и устойчивости к сдвигу.
---

## Архитектура

Соберём маленькую свёрточную сеть (*convolutional neural network, CNN*) для цифр 8 × 8 из урока 7.6:

| Слой | Выход | Параметры |
|---|---|---|
| вход | `(N, 1, 8, 8)` | — |
| свёртка 3 × 3, 16 фильтров, отступ 1 | `(N, 16, 8, 8)` | 16·1·3·3 + 16 = 160 |
| ReLU | `(N, 16, 8, 8)` | — |
| максимальный пулинг 2 × 2 | `(N, 16, 4, 4)` | — |
| развернуть | `(N, 256)` | — |
| полносвязный → 10, softmax | `(N, 10)` | 256·10 + 10 = 2570 |

Всего 2730 весов — примерно столько же, сколько у сети 64 → 32 → 10 из части 7 (2410). Учим оптимизатором Adam (урок 8.2), мини-пачками по 32.

```python
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X = (digits.images / 16)[:, None]                         # (1797, 1, 8, 8)
X_train, X_test, y_train, y_test = train_test_split(X, digits.target, test_size=0.25,
                                                    random_state=0, stratify=digits.target)


def adam(params, grads, state, t, lr=0.01):
    for k in params:
        m = state.setdefault("m" + k, np.zeros_like(params[k]))
        s = state.setdefault("s" + k, np.zeros_like(params[k]))
        m[...] = 0.9 * m + 0.1 * grads[k]
        s[...] = 0.999 * s + 0.001 * grads[k] ** 2
        params[k] -= lr * (m / (1 - 0.9 ** t)) / (np.sqrt(s / (1 - 0.999 ** t)) + 1e-8)


def forward(P, x):
    xp = np.pad(x, ((0, 0), (0, 0), (1, 1), (1, 1)))
    windows = sliding_window_view(xp, (3, 3), axis=(2, 3))             # (N, 1, 8, 8, 3, 3)
    z = np.einsum("nchwij,fcij->nfhw", windows, P["K"]) + P["kb"][None, :, None, None]
    a = np.maximum(0, z)
    n, f, h, w = a.shape
    blocks = a.reshape(n, f, h // 2, 2, w // 2, 2)
    pooled = blocks.max(axis=(3, 5))                                    # (N, F, 4, 4)
    flat = pooled.reshape(n, -1)
    return flat @ P["W"] + P["b"], (windows, z, a, blocks, pooled, flat)


def train(F=16, epochs=10, seed=0):
    rng = np.random.default_rng(seed)
    P = {"K": rng.normal(0, np.sqrt(2 / 9), (F, 1, 3, 3)), "kb": np.zeros(F),
         "W": rng.normal(0, np.sqrt(2 / (F * 16)), (F * 16, 10)), "b": np.zeros(10)}
    state, t = {}, 0
    for epoch in range(1, epochs + 1):
        order = rng.permutation(len(X_train))
        for start in range(0, len(order), 32):
            idx = order[start:start + 32]
            out, (windows, z, a, blocks, pooled, flat) = forward(P, X_train[idx])
            p = np.exp(out - out.max(axis=1, keepdims=True))
            p /= p.sum(axis=1, keepdims=True)
            dout = (p - np.eye(10)[y_train[idx]]) / len(idx)
            g = {"W": flat.T @ dout, "b": dout.sum(axis=0)}
            dpooled = (dout @ P["W"].T).reshape(pooled.shape)           # back through the dense layer
            mask = blocks == pooled[:, :, :, None, :, None]              # back through max pooling
            da = (mask * dpooled[:, :, :, None, :, None]).reshape(a.shape)
            dz = da * (z > 0)                                            # back through ReLU
            g["K"] = np.einsum("nchwij,nfhw->fcij", windows, dz)         # back into the kernels
            g["kb"] = dz.sum(axis=(0, 2, 3))
            t += 1
            adam(P, g, state, t)
        if epoch in (1, 5, 10):
            accuracy = (forward(P, X_test)[0].argmax(axis=1) == y_test).mean()
            print(f"epoch {epoch:2}: test accuracy {accuracy:.3f}")
    return P


P = train()
print("parameters:", sum(v.size for v in P.values()))
```

Градиент по входу свёртки здесь не нужен: свёртка — первый слой, передавать ошибку дальше некому.

## Сравнение с обычной сетью

Обучим в той же программе и обычную сеть 64 → 32 → 10 тем же Adam, а потом проверим обе на тестовых цифрах — как есть и **сдвинутых на 1 пиксель вправо** (правый столбец пропадает, слева — пустой):

```python
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X = (digits.images / 16)[:, None]
X_train, X_test, y_train, y_test = train_test_split(X, digits.target, test_size=0.25,
                                                    random_state=0, stratify=digits.target)


def adam(params, grads, state, t, lr=0.01):
    for k in params:
        m = state.setdefault("m" + k, np.zeros_like(params[k]))
        s = state.setdefault("s" + k, np.zeros_like(params[k]))
        m[...] = 0.9 * m + 0.1 * grads[k]
        s[...] = 0.999 * s + 0.001 * grads[k] ** 2
        params[k] -= lr * (m / (1 - 0.9 ** t)) / (np.sqrt(s / (1 - 0.999 ** t)) + 1e-8)


def softmax_grad(out, y):
    p = np.exp(out - out.max(axis=1, keepdims=True))
    p /= p.sum(axis=1, keepdims=True)
    return (p - np.eye(10)[y]) / len(y)


def cnn_forward(P, x):
    windows = sliding_window_view(np.pad(x, ((0, 0), (0, 0), (1, 1), (1, 1))), (3, 3), axis=(2, 3))
    z = np.einsum("nchwij,fcij->nfhw", windows, P["K"]) + P["kb"][None, :, None, None]
    a = np.maximum(0, z)
    n, f, h, w = a.shape
    blocks = a.reshape(n, f, h // 2, 2, w // 2, 2)
    pooled = blocks.max(axis=(3, 5))
    return pooled.reshape(n, -1) @ P["W"] + P["b"], (windows, z, a, blocks, pooled)


def mlp_forward(P, x):
    h_pre = x.reshape(len(x), -1) @ P["W1"] + P["b1"]
    return np.maximum(0, h_pre) @ P["W2"] + P["b2"], h_pre


def train_cnn(rng, epochs=10, F=16):
    P = {"K": rng.normal(0, np.sqrt(2 / 9), (F, 1, 3, 3)), "kb": np.zeros(F),
         "W": rng.normal(0, np.sqrt(2 / (F * 16)), (F * 16, 10)), "b": np.zeros(10)}
    state, t = {}, 0
    for _ in range(epochs):
        order = rng.permutation(len(X_train))
        for start in range(0, len(order), 32):
            idx = order[start:start + 32]
            out, (windows, z, a, blocks, pooled) = cnn_forward(P, X_train[idx])
            dout = softmax_grad(out, y_train[idx])
            g = {"W": pooled.reshape(len(idx), -1).T @ dout, "b": dout.sum(axis=0)}
            dpooled = (dout @ P["W"].T).reshape(pooled.shape)
            da = ((blocks == pooled[:, :, :, None, :, None]) * dpooled[:, :, :, None, :, None]).reshape(a.shape)
            dz = da * (z > 0)
            g["K"], g["kb"] = np.einsum("nchwij,nfhw->fcij", windows, dz), dz.sum(axis=(0, 2, 3))
            t += 1
            adam(P, g, state, t)
    return P


def train_mlp(rng, epochs=10):
    P = {"W1": rng.normal(0, np.sqrt(2 / 64), (64, 32)), "b1": np.zeros(32),
         "W2": rng.normal(0, np.sqrt(2 / 32), (32, 10)), "b2": np.zeros(10)}
    state, t = {}, 0
    for _ in range(epochs):
        order = rng.permutation(len(X_train))
        for start in range(0, len(order), 32):
            idx = order[start:start + 32]
            out, h_pre = mlp_forward(P, X_train[idx])
            dout = softmax_grad(out, y_train[idx])
            h = np.maximum(0, h_pre)
            dh = dout @ P["W2"].T
            dh[h_pre <= 0] = 0
            g = {"W2": h.T @ dout, "b2": dout.sum(axis=0),
                 "W1": X_train[idx].reshape(len(idx), -1).T @ dh, "b1": dh.sum(axis=0)}
            t += 1
            adam(P, g, state, t)
    return P


cnn, mlp = train_cnn(np.random.default_rng(0)), train_mlp(np.random.default_rng(0))
shifted = np.zeros_like(X_test)
shifted[:, :, :, 1:] = X_test[:, :, :, :-1]                     # one pixel to the right
for name, data in (("original", X_test), ("shifted by 1 px", shifted)):
    acc_cnn = (cnn_forward(cnn, data)[0].argmax(axis=1) == y_test).mean()
    acc_mlp = (mlp_forward(mlp, data)[0].argmax(axis=1) == y_test).mean()
    print(f"{name:16}: CNN {acc_cnn:.3f}, dense network {acc_mlp:.3f}")
print("parameters: CNN", sum(v.size for v in cnn.values()), " dense", sum(v.size for v in mlp.values()))
```

При почти одинаковом числе весов свёрточная сеть точнее. На сдвинутых цифрах падают **обе** — и это честный результат: сдвиг на пиксель в картинке шириной 8 — это 12 % её ширины, а полносвязный слой в конце нашей CNN по-прежнему привязан к положению признаков. Но CNN падает заметно меньше: её признаки находятся в любом месте, и пулинг сглаживает часть сдвига. Как сделать сеть по-настоящему устойчивой — в следующем уроке.

```quiz
? Какую форму имеет выход пулинга 2 × 2 после свёртки с 16 фильтрами и отступом 1 для картинок 8 × 8?
+ (N, 16, 4, 4)
- (N, 16, 8, 8)
- (N, 1, 4, 4)
> Свёртка с отступом 1 сохраняет 8 × 8, пулинг делит пополам.

? Почему градиент по входу первой свёртки не нужен?
+ перед первым слоем нет весов, которым нужна эта ошибка
- он всегда равен нулю
- его нельзя посчитать
> Его считают для всех слоёв, кроме первого.

? Почему наша CNN тоже теряет точность на сдвинутых цифрах?
+ полносвязный слой в конце привязан к положению признаков, а сдвиг на 1 пиксель для картинки 8 × 8 велик
- свёртка не умеет работать со сдвигом
- пулинг увеличивает сдвиг
> Свёртка эквивариантна, но последний слой — нет.

? Сколько параметров у свёртки 3 × 3 с одним входным каналом и 16 фильтрами (со сдвигами)?
= 160
> 16·1·3·3 + 16.
```

## Практика

````task
id: ai-ex-9-shift-image
title: Сдвинуть картинки
---
Аугментация данных начинается со сдвига. В первой строке ввода — `dy dx` (каждое из −2 … 2), во второй — номер цифры `i` из `load_digits()`. Сдвиньте картинку `digits.images[i]` на `dy` строк вниз и `dx` столбцов вправо (отрицательные — вверх и влево); пиксели, вышедшие за край, пропадают, освободившиеся — нули. Напечатайте `digit D`, затем картинку — 8 строк целых через пробел, затем `lost L` — сумму яркостей, ушедших за край.
---starter
import numpy as np
from sklearn.datasets import load_digits

digits = load_digits()
dy, dx = map(int, input().split())
i = int(input())
image = digits.images[i].astype(np.int64)
---solution
import numpy as np
from sklearn.datasets import load_digits

digits = load_digits()
dy, dx = map(int, input().split())
i = int(input())
image = digits.images[i].astype(np.int64)
out = np.zeros_like(image)
src = image[max(0, -dy):8 - max(0, dy), max(0, -dx):8 - max(0, dx)]
out[max(0, dy):max(0, dy) + src.shape[0], max(0, dx):max(0, dx) + src.shape[1]] = src
print("digit", int(digits.target[i]))
for row in out:
    print(*row.tolist())
print("lost", int(image.sum() - out.sum()))
---tests
stdin: 0 1\n0
stdout:
digit 0
0 0 0 5 13 9 1 0
0 0 0 13 15 10 15 5
0 0 3 15 2 0 11 8
0 0 4 12 0 0 8 8
0 0 5 8 0 0 9 8
0 0 4 11 0 1 12 7
0 0 2 14 5 10 12 0
0 0 0 6 13 10 0 0
lost 0
===
stdin: -2 0\n5
stdout:
digit 5
0 0 13 16 15 10 1 0
0 0 11 16 16 7 0 0
0 0 0 4 7 16 7 0
0 0 0 0 4 16 9 0
0 0 5 4 12 16 4 0
0 0 9 16 16 10 0 0
0 0 0 0 0 0 0 0
0 0 0 0 0 0 0 0
lost 82
---hint
Удобно вырезать из исходной картинку часть, которая останется (`src`), и вставить её в нулевую картинку со смещением.
````

````task
id: ai-ex-9-cnn-forward
title: Прямой проход маленькой CNN
---
Картинка 4 × 4 (одноканальная), одна свёртка 3 × 3 с отступом 1, ReLU, максимальный пулинг 2 × 2. В первой строке ввода — `F`, далее 4 строки картинки, затем `F` блоков по 3 строки ядра и строка из `F` сдвигов. Для каждого фильтра напечатайте `filter f:` и результат после пулинга — 2 строки по 2 числа (с 1 знаком, `+ 0.0`). Последней строкой — развёрнутый вектор признаков `features:` и все `4F` чисел подряд (порядок фильтр, строка, столбец).
---starter
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

F = int(input())
image = np.array([input().split() for _ in range(4)], dtype=np.float64)
K = np.array([input().split() for _ in range(3 * F)], dtype=np.float64).reshape(F, 3, 3)
b = np.array(input().split(), dtype=np.float64)
---solution
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

F = int(input())
image = np.array([input().split() for _ in range(4)], dtype=np.float64)
K = np.array([input().split() for _ in range(3 * F)], dtype=np.float64).reshape(F, 3, 3)
b = np.array(input().split(), dtype=np.float64)
windows = sliding_window_view(np.pad(image, 1), (3, 3))
z = np.einsum("hwij,fij->fhw", windows, K) + b[:, None, None]
a = np.maximum(0, z)
pooled = a.reshape(F, 2, 2, 2, 2).max(axis=(2, 4))
for f in range(F):
    print(f"filter {f}:")
    for row in pooled[f]:
        print(*[round(float(v), 1) + 0.0 for v in row])
print("features:", *[round(float(v), 1) + 0.0 for v in pooled.ravel()])
---tests
stdin: 1\n0 0 0 0\n0 1 1 0\n0 1 1 0\n0 0 0 0\n0 0 0\n0 1 0\n0 0 0\n0
stdout:
filter 0:
1.0 1.0
1.0 1.0
features: 1.0 1.0 1.0 1.0
===
stdin: 2\n1 2 3 4\n5 6 7 8\n9 10 11 12\n13 14 15 16\n-1 0 1\n-1 0 1\n-1 0 1\n1 1 1\n0 0 0\n-1 -1 -1\n0 -20
stdout:
filter 0:
18.0 6.0
30.0 6.0
filter 1:
0.0 0.0
10.0 13.0
features: 18.0 6.0 30.0 6.0 0.0 0.0 10.0 13.0
---hint
Карта `(F, 4, 4)` → `reshape(F, 2, 2, 2, 2)`: оси — фильтр, строка блока, строка в блоке, столбец блока, столбец в блоке; максимум по осям 2 и 4.
````
