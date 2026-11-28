---
id: ai-init
title: Начальные веса
summary: Сигнал в глубокой сети затухает или взрывается от слоя к слою; инициализация Ксавье и Хе подбирает масштаб весов; нулевые веса и симметрия.
---

## Сигнал через десять слоёв

В части 7 веса брали из нормального распределения с разбросом `√(2 / входов)` и обещали объяснить почему. Пропустим случайные данные через 10 слоёв ReLU по 100 нейронов и посмотрим на разброс (стандартное отклонение) значений после каждого слоя — при трёх масштабах весов:

```python
import numpy as np

rng = np.random.default_rng(0)
x = rng.normal(size=(500, 100))                       # 500 examples, 100 features


def spread_through_layers(scale, layers=10):
    h, spreads = x, []
    for _ in range(layers):
        W = rng.normal(0, scale, (100, 100))
        h = np.maximum(0, h @ W)
        spreads.append(float(h.std()))
    return spreads


for name, scale in (("0.01", 0.01), ("0.5", 0.5), ("He: sqrt(2/100)", np.sqrt(2 / 100))):
    s = spread_through_layers(scale)
    print(f"scale {name:16}: layer 1 {s[0]:.3g}, layer 5 {s[4]:.3g}, layer 10 {s[9]:.3g}")
```

- Маленькие веса: каждый слой **уменьшает** сигнал, к десятому слою он практически ноль — сеть отвечает одно и то же на любой вход, градиенты тоже исчезают.
- Большие веса: каждый слой **усиливает** сигнал, к десятому слою — числа в сотни тысяч раз больше входа; ещё несколько слоёв — и переполнение, `nan` в потере.
- Масштаб Хе держит разброс примерно постоянным.

## Откуда √(2 / n)

Нейрон складывает `n` произведений «вход × вес». Если входы и веса независимы со средним 0, дисперсия суммы — `n · Var(w) · Var(x)`. Чтобы слой не менял дисперсию, нужно `n · Var(w) = 1`, то есть разброс весов `√(1 / n)`. Это **инициализация Ксавье** (Глоро и Бенжио, 2010) — для симметричных активаций вроде tanh. ReLU обнуляет половину значений и вдвое уменьшает дисперсию; чтобы это компенсировать, разброс берут `√(2 / n)` — **инициализация Хе** (2015).

| Инициализация | Разброс весов | Для активаций |
|---|---|---|
| Ксавье (Глоро) | `√(1 / n)` (или `√(2 / (n_in + n_out))`) | tanh, сигмоида |
| Хе | `√(2 / n)` | ReLU и её родственники |

Сдвиги `b` обычно начинают с нуля.

## Почему не нули

Самое простое — начать с нулевых весов. Но тогда все нейроны слоя считают одно и то же, получают одинаковые градиенты и навсегда остаются копиями друг друга: из 32 нейронов работает фактически один. Случайность **разбивает симметрию**:

```python
import numpy as np

rng = np.random.default_rng(1)
X = rng.normal(size=(8, 3))
labels = np.array([0, 1, 2, 0, 1, 2, 0, 1])
for name, W1 in (("same weights", np.full((3, 4), 0.5)), ("random", rng.normal(0, 0.8, (3, 4)))):
    W2 = np.full((4, 3), 0.5) if name == "same weights" else rng.normal(0, 0.7, (4, 3))
    h_pre = X @ W1
    h = np.maximum(0, h_pre)
    z = h @ W2
    p = np.exp(z - z.max(axis=1, keepdims=True))
    p /= p.sum(axis=1, keepdims=True)
    dz = (p - np.eye(3)[labels]) / len(X)
    dh = dz @ W2.T
    dh[h_pre <= 0] = 0
    dW1 = X.T @ dh
    print(f"{name:12}: gradients of the 4 hidden neurons are equal: {bool(np.allclose(dW1, dW1[:, :1]))}")
```

С одинаковыми весами столбцы градиента `dW1` одинаковы: после шага нейроны снова одинаковы, и так навсегда.

```quiz
? Что происходит с сигналом в глубокой сети, если начальные веса слишком малы?
+ он затухает от слоя к слою почти до нуля
- он растёт до бесконечности
- ничего не меняется
> Каждый слой умножает разброс на число меньше 1.

? Какой разброс весов предлагает инициализация Хе для слоя с n входами?
+ √(2 / n)
- √(1 / n)
- 1 / n
> Двойка компенсирует ReLU, обнуляющую половину значений.

? Почему нельзя начинать с одинаковых весов?
+ нейроны слоя получают одинаковые градиенты и остаются копиями друг друга
- сеть не сможет посчитать softmax
- потеря будет отрицательной
> Это называется симметрией; случайные веса её разбивают.

? Для каких активаций придумана инициализация Ксавье?
+ симметричных вокруг нуля: tanh, сигмоида
- только ReLU
- для выходного слоя
> Для ReLU — инициализация Хе.
```

## Практика

````task
id: ai-ex-8-init-scale
title: Масштаб весов
---
В строке ввода — способ (`xavier` или `he`) и размеры слоёв сети через пробел, начиная со входа (например, `64 32 10`). Для каждого слоя напечатайте `n_in -> n_out: std S`, где `S` — разброс весов по выбранной инициализации (`√(1 / n_in)` у Ксавье, `√(2 / n_in)` у Хе), 4 знака. Последней строкой — `weights W` — общее число весов (без сдвигов).
---starter
import math

kind, *sizes = input().split()
sizes = [int(v) for v in sizes]
---solution
import math

kind, *sizes = input().split()
sizes = [int(v) for v in sizes]
total = 0
for n_in, n_out in zip(sizes, sizes[1:]):
    std = math.sqrt((1 if kind == "xavier" else 2) / n_in)
    print(f"{n_in} -> {n_out}: std {round(std, 4)}")
    total += n_in * n_out
print("weights", total)
---tests
stdin: he 64 32 10
stdout:
64 -> 32: std 0.1768
32 -> 10: std 0.25
weights 2368
===
stdin: xavier 784 256 128 10
stdout:
784 -> 256: std 0.0357
256 -> 128: std 0.0625
128 -> 10: std 0.0884
weights 234752
---hint
Соседние размеры — пары `zip(sizes, sizes[1:])`.
````

````task
id: ai-ex-8-signal
title: Затухание и взрыв
---
Пропустите сигнал через глубокую сеть ReLU. В строке ввода — `width layers scale seed`. Создайте `rng = np.random.default_rng(seed)`, вход `x = rng.normal(size=(200, width))`, затем для каждого слоя `W = rng.normal(0, scale, (width, width))` и `h = np.maximum(0, h @ W)`. После каждого слоя печатайте `layer k: std S` (разброс значений, 3 значащие цифры: `f"{s:.3g}"`), а последней строкой — `vanishing`, если итоговый разброс меньше `0.01`, `exploding`, если больше `100`, иначе `stable`.
---starter
import numpy as np

width, layers, scale, seed = input().split()
width, layers, scale, seed = int(width), int(layers), float(scale), int(seed)
rng = np.random.default_rng(seed)
---solution
import numpy as np

width, layers, scale, seed = input().split()
width, layers, scale, seed = int(width), int(layers), float(scale), int(seed)
rng = np.random.default_rng(seed)
h = rng.normal(size=(200, width))
for k in range(1, layers + 1):
    W = rng.normal(0, scale, (width, width))
    h = np.maximum(0, h @ W)
    s = float(h.std())
    print(f"layer {k}: std {s:.3g}")
print("vanishing" if s < 0.01 else "exploding" if s > 100 else "stable")
---tests
stdin: 50 6 0.2 0
stdout:
layer 1: std 0.817
layer 2: std 0.83
layer 3: std 0.891
layer 4: std 0.841
layer 5: std 0.827
layer 6: std 0.99
stable
===
stdin: 50 6 0.05 0
stdout:
layer 1: std 0.204
layer 2: std 0.0519
layer 3: std 0.0139
layer 4: std 0.00329
layer 5: std 0.000808
layer 6: std 0.000242
vanishing
===
stdin: 50 8 0.4 0
stdout:
layer 1: std 1.63
layer 2: std 3.32
layer 3: std 7.13
layer 4: std 13.5
layer 5: std 26.5
layer 6: std 63.4
layer 7: std 124
layer 8: std 305
exploding
---hint
Порядок вызовов генератора важен: сначала вход, затем по одной матрице на слой.
````
