---
id: ai-cnn-insight
title: Что видит свёрточная сеть
summary: Выученные фильтры и карты признаков; аугментация сдвигами делает сеть устойчивой; рецептивное поле; от LeNet до ResNet — как выросли свёрточные сети.
---

## Фильтры и карты признаков

Обучим сеть из прошлого урока и заглянем внутрь: нарисуем все 16 выученных ядер 3 × 3 и карты признаков, которые они дают на одной цифре.

```python
import numpy as np
import matplotlib.pyplot as plt
from numpy.lib.stride_tricks import sliding_window_view
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X = (digits.images / 16)[:, None]
X_train, X_test, y_train, y_test = train_test_split(X, digits.target, test_size=0.25,
                                                    random_state=0, stratify=digits.target)


def conv_relu(P, x):
    windows = sliding_window_view(np.pad(x, ((0, 0), (0, 0), (1, 1), (1, 1))), (3, 3), axis=(2, 3))
    z = np.einsum("nchwij,fcij->nfhw", windows, P["K"]) + P["kb"][None, :, None, None]
    return windows, z, np.maximum(0, z)


rng = np.random.default_rng(0)
P = {"K": rng.normal(0, np.sqrt(2 / 9), (16, 1, 3, 3)), "kb": np.zeros(16),
     "W": rng.normal(0, np.sqrt(2 / 256), (256, 10)), "b": np.zeros(10)}
state, t = {}, 0
for _ in range(10):
    order = rng.permutation(len(X_train))
    for start in range(0, len(order), 32):
        idx = order[start:start + 32]
        windows, z, a = conv_relu(P, X_train[idx])
        blocks = a.reshape(len(idx), 16, 4, 2, 4, 2)
        pooled = blocks.max(axis=(3, 5))
        out = pooled.reshape(len(idx), -1) @ P["W"] + P["b"]
        p = np.exp(out - out.max(axis=1, keepdims=True))
        p /= p.sum(axis=1, keepdims=True)
        dout = (p - np.eye(10)[y_train[idx]]) / len(idx)
        g = {"W": pooled.reshape(len(idx), -1).T @ dout, "b": dout.sum(axis=0)}
        dpooled = (dout @ P["W"].T).reshape(pooled.shape)
        dz = ((blocks == pooled[:, :, :, None, :, None]) * dpooled[:, :, :, None, :, None]).reshape(a.shape) * (z > 0)
        g["K"], g["kb"] = np.einsum("nchwij,nfhw->fcij", windows, dz), dz.sum(axis=(0, 2, 3))
        t += 1
        for k in P:                                            # Adam, as in lesson 8.2
            m = state.setdefault("m" + k, np.zeros_like(P[k]))
            s = state.setdefault("s" + k, np.zeros_like(P[k]))
            m[...] = 0.9 * m + 0.1 * g[k]
            s[...] = 0.999 * s + 0.001 * g[k] ** 2
            P[k] -= 0.01 * (m / (1 - 0.9 ** t)) / (np.sqrt(s / (1 - 0.999 ** t)) + 1e-8)

sample = X_test[:1]
maps = conv_relu(P, sample)[2][0]
print("digit:", y_test[0], " strongest maps:", np.argsort(-maps.sum(axis=(1, 2)))[:4].tolist())

fig, axes = plt.subplots(3, 16, figsize=(13, 2.9))
for f in range(16):
    axes[0, f].imshow(P["K"][f, 0], cmap="RdBu")
    axes[1, f].imshow(maps[f], cmap="gray")
    axes[2, f].axis("off")
    for ax in axes[:2, f]:
        ax.set_xticks([])
        ax.set_yticks([])
axes[0, 0].set_ylabel("kernel")
axes[1, 0].set_ylabel("map")
axes[2, 7].imshow(sample[0, 0], cmap="gray_r")
plt.show()
```

Верхний ряд — ядра: красные клетки — веса «за», синие — «против». Многие похожи на детекторы границ и штрихов определённого направления (как Собель из урока 3.6), никто их так не задавал. Средний ряд — их карты на цифре внизу: каждая подсвечивает свою часть штрихов. Полносвязный слой потом решает, какая комбинация штрихов — какая цифра.

## Аугментация данных

Сеть узнаёт только то, что видела. Если все обучающие цифры стоят по центру, сдвинутая цифра — незнакомая. **Аугментация** (*data augmentation*) — показывать сети изменённые копии примеров: сдвинутые, повёрнутые, отражённые, с другой яркостью — всё, что не меняет правильный ответ. Каждая эпоха видит новые варианты, и сеть учится не обращать на них внимания.

Добавим случайный сдвиг каждой пачки на −1 … 1 пиксель по каждой оси и обучим обе сети из прошлого урока 20 эпох:

```python
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X = (digits.images / 16)[:, None]
X_train, X_test, y_train, y_test = train_test_split(X, digits.target, test_size=0.25,
                                                    random_state=0, stratify=digits.target)


def shift(x, dy, dx):
    out = np.zeros_like(x)
    src = x[:, :, max(0, -dy):8 - max(0, dy), max(0, -dx):8 - max(0, dx)]
    out[:, :, max(0, dy):max(0, dy) + src.shape[2], max(0, dx):max(0, dx) + src.shape[3]] = src
    return out


def adam(P, g, state, t, lr=0.01):
    for k in P:
        m = state.setdefault("m" + k, np.zeros_like(P[k]))
        s = state.setdefault("s" + k, np.zeros_like(P[k]))
        m[...] = 0.9 * m + 0.1 * g[k]
        s[...] = 0.999 * s + 0.001 * g[k] ** 2
        P[k] -= lr * (m / (1 - 0.9 ** t)) / (np.sqrt(s / (1 - 0.999 ** t)) + 1e-8)


def softmax_grad(out, y):
    p = np.exp(out - out.max(axis=1, keepdims=True))
    p /= p.sum(axis=1, keepdims=True)
    return (p - np.eye(10)[y]) / len(y)


def cnn(P, x, grad_y=None):
    windows = sliding_window_view(np.pad(x, ((0, 0), (0, 0), (1, 1), (1, 1))), (3, 3), axis=(2, 3))
    z = np.einsum("nchwij,fcij->nfhw", windows, P["K"]) + P["kb"][None, :, None, None]
    a = np.maximum(0, z)
    blocks = a.reshape(len(x), -1, 4, 2, 4, 2)
    pooled = blocks.max(axis=(3, 5))
    out = pooled.reshape(len(x), -1) @ P["W"] + P["b"]
    if grad_y is None:
        return out
    dout = softmax_grad(out, grad_y)
    dpooled = (dout @ P["W"].T).reshape(pooled.shape)
    dz = ((blocks == pooled[:, :, :, None, :, None]) * dpooled[:, :, :, None, :, None]).reshape(a.shape) * (z > 0)
    return {"W": pooled.reshape(len(x), -1).T @ dout, "b": dout.sum(axis=0),
            "K": np.einsum("nchwij,nfhw->fcij", windows, dz), "kb": dz.sum(axis=(0, 2, 3))}


def mlp(P, x, grad_y=None):
    flat = x.reshape(len(x), -1)
    h_pre = flat @ P["W1"] + P["b1"]
    h = np.maximum(0, h_pre)
    out = h @ P["W2"] + P["b2"]
    if grad_y is None:
        return out
    dout = softmax_grad(out, grad_y)
    dh = dout @ P["W2"].T
    dh[h_pre <= 0] = 0
    return {"W2": h.T @ dout, "b2": dout.sum(axis=0), "W1": flat.T @ dh, "b1": dh.sum(axis=0)}


def train(model, P, epochs=20, augment=True):
    rng, state, t = np.random.default_rng(1), {}, 0
    for _ in range(epochs):
        order = rng.permutation(len(X_train))
        for start in range(0, len(order), 32):
            idx = order[start:start + 32]
            x = X_train[idx]
            if augment:
                dy, dx = rng.integers(-1, 2, size=2)
                x = shift(x, int(dy), int(dx))
            t += 1
            adam(P, model(P, x, y_train[idx]), state, t)
    return P


rng = np.random.default_rng(0)
cnn_P = train(cnn, {"K": rng.normal(0, np.sqrt(2 / 9), (16, 1, 3, 3)), "kb": np.zeros(16),
                    "W": rng.normal(0, np.sqrt(2 / 256), (256, 10)), "b": np.zeros(10)})
mlp_P = train(mlp, {"W1": rng.normal(0, np.sqrt(2 / 64), (64, 32)), "b1": np.zeros(32),
                    "W2": rng.normal(0, np.sqrt(2 / 32), (32, 10)), "b2": np.zeros(10)})
for name, data in (("original", X_test), ("shifted by 1 px", shift(X_test, 0, 1))):
    acc_c = (cnn(cnn_P, data).argmax(axis=1) == y_test).mean()
    acc_m = (mlp(mlp_P, data).argmax(axis=1) == y_test).mean()
    print(f"{name:16}: CNN {acc_c:.3f}, dense network {acc_m:.3f}")
```

С аугментацией свёрточная сеть почти не замечает сдвига. Обычной сети приходится выучивать каждое положение каждого штриха отдельно, и при тех же 20 эпохах это даётся ей тяжелее: свёртка с её одним ядром на все места «встроила» в сеть знание, что признак может оказаться где угодно. Такое знание, заложенное в устройство модели, называют **индуктивным смещением** (*inductive bias*).

## Рецептивное поле

Нейрон первого свёрточного слоя видит окно 3 × 3 входа. Нейрон второго слоя видит окно 3 × 3 первого слоя — а это уже 5 × 5 пикселей входа; после пулинга 2 × 2 поле удваивается. Область входа, от которой зависит нейрон, называется **рецептивным полем**. Чем глубже слой, тем больше его поле: первые слои находят штрихи, средние — части (глаз, колесо), последние — целые объекты. Поэтому глубина так важна.

## Как росли свёрточные сети

| Сеть | Год | Что нового |
|---|---|---|
| LeNet-5 (Лекун) | 1998 | свёртки и пулинг для чтения цифр на чеках; около 60 тыс. весов |
| AlexNet | 2012 | глубже, ReLU, dropout, обучение на видеокартах; выиграла ImageNet с огромным отрывом — начало бума глубокого обучения |
| VGG | 2014 | только свёртки 3 × 3, много слоёв подряд |
| ResNet | 2015 | «обходные» связи `y = x + f(x)`: градиент проходит сквозь сотню слоёв |

Обходные связи ResNet решили проблему затухания градиента в очень глубоких сетях (урок 8.3); вместе с нормализацией по пачке (урок 8.6) они есть почти во всех современных сетях зрения. Писать такие сети на NumPy уже неразумно: в части 10 мы перейдём на PyTorch, где свёртка — одна строка `nn.Conv2d`, а обратный проход строится автоматически.

```quiz
? Что такое аугментация данных?
+ обучение на изменённых копиях примеров, у которых правильный ответ не меняется
- увеличение числа слоёв
- удаление лишних примеров
> Сдвиги, повороты, отражения, изменение яркости.

? Какое рецептивное поле у нейрона второго слоя из двух свёрток 3 × 3 (шаг 1, без пулинга)?
+ 5 × 5
- 3 × 3
- 9 × 9
> Каждая свёртка 3 × 3 добавляет по 2 пикселя.

? Что придумали в ResNet?
+ обходные связи y = x + f(x), чтобы градиент проходил через очень глубокие сети
- свёртку 3 × 3
- функцию ReLU
> Так стали обучаться сети из сотни и более слоёв.

? Почему свёрточная сеть легче учится узнавать сдвинутые объекты, чем полносвязная?
+ одно ядро применяется во всех местах, и признак узнаётся где угодно
- у неё больше весов
- она обучается дольше
> Это индуктивное смещение свёртки.
```

## Практика

````task
id: ai-ex-9-receptive
title: Рецептивное поле
---
Посчитайте рецептивное поле нейрона последнего слоя. В первой строке ввода — число слоёв `m`, далее `m` строк: `conv k s` или `pool k s` (размер окна и шаг; для расчёта поля они одинаковы). Начиная с поля `r = 1` и «прыжка» `j = 1` (расстояние во входных пикселях между соседними нейронами слоя), для каждого слоя: `r ← r + (k − 1)·j`, затем `j ← j·s`. Печатайте после каждого слоя `layer i (type k s): field r, jump j`.
---starter
m = int(input())
r, j = 1, 1
---solution
m = int(input())
r, j = 1, 1
for i in range(1, m + 1):
    kind, k, s = input().split()
    k, s = int(k), int(s)
    r += (k - 1) * j
    j *= s
    print(f"layer {i} ({kind} {k} {s}): field {r}, jump {j}")
---tests
stdin: 2\nconv 3 1\nconv 3 1
stdout:
layer 1 (conv 3 1): field 3, jump 1
layer 2 (conv 3 1): field 5, jump 1
===
stdin: 5\nconv 3 1\nconv 3 1\npool 2 2\nconv 3 1\npool 2 2
stdout:
layer 1 (conv 3 1): field 3, jump 1
layer 2 (conv 3 1): field 5, jump 1
layer 3 (pool 2 2): field 6, jump 2
layer 4 (conv 3 1): field 10, jump 2
layer 5 (pool 2 2): field 12, jump 4
---hint
После пулинга с шагом 2 соседние нейроны смотрят на места через 2 пикселя — поэтому следующие слои расширяют поле вдвое быстрее.
````

````task
id: ai-ex-9-augment
title: Случайные сдвиги
---
В строке ввода — `n seed`. Возьмите первые `n` цифр `load_digits()` и для каждой выберите случайный сдвиг: `dy, dx = rng.integers(-1, 2, size=2)` (`rng = np.random.default_rng(seed)`, по паре на цифру по порядку). Сдвиньте картинку (вышедшее за край пропадает, освободившееся — нули) и напечатайте `i: digit D shift (dy, dx) kept K%` — какая доля суммы яркостей осталась после сдвига, целым процентом (`round`).
---starter
import numpy as np
from sklearn.datasets import load_digits

digits = load_digits()
n, seed = map(int, input().split())
rng = np.random.default_rng(seed)
---solution
import numpy as np
from sklearn.datasets import load_digits

digits = load_digits()
n, seed = map(int, input().split())
rng = np.random.default_rng(seed)
for i in range(n):
    image = digits.images[i]
    dy, dx = (int(v) for v in rng.integers(-1, 2, size=2))
    out = np.zeros_like(image)
    src = image[max(0, -dy):8 - max(0, dy), max(0, -dx):8 - max(0, dx)]
    out[max(0, dy):max(0, dy) + src.shape[0], max(0, dx):max(0, dx) + src.shape[1]] = src
    print(f"{i}: digit {digits.target[i]} shift ({dy}, {dx}) kept {round(100 * out.sum() / image.sum())}%")
---tests
stdin: 4 0
stdout:
0: digit 0 shift (1, 0) kept 90%
1: digit 1 shift (0, -1) kept 100%
2: digit 2 shift (-1, -1) kept 91%
3: digit 3 shift (-1, -1) kept 87%
===
stdin: 3 7
stdout:
0: digit 0 shift (1, 0) kept 90%
1: digit 1 shift (1, 1) kept 88%
2: digit 2 shift (0, 1) kept 100%
---hint
Сдвиг — как в задаче урока 9.5: вырезать остающуюся часть и вставить её со смещением в нулевую картинку.
````
