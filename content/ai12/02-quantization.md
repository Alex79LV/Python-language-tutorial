---
id: ai-quantization
title: Квантование
summary: Хранить веса целыми числами int8 вместо float32; масштаб и симметричное квантование; ошибка округления; точность сети для цифр при 8, 4, 3 и 2 битах; масштаб на каждый нейрон; несимметричное квантование с нулевой точкой.
---

## Восемь бит вместо тридцати двух

Веса обученной сети — дробные числа, обычно небольшие (в нашей сети для цифр — по модулю меньше 2). Хранить каждый в 32 битах расточительно. **Квантование** (*quantization*) заменяет их целыми числами в узком диапазоне — обычно `int8`, от −127 до 127 — и одним дробным **масштабом** `s` на весь массив:

```
q = round(w / s),      s = max|w| / 127        (квантовать)
w ≈ q · s                                     (восстановить)
```

Самый большой по модулю вес становится ±127, ноль остаётся нулём. Памяти нужно в 4 раза меньше, а целочисленная арифметика на микроконтроллере быстрее и экономнее дробной. Плата — ошибка округления: не больше половины шага `s / 2`.

```python
import numpy as np

w = np.array([0.42, -1.37, 0.05, 0.9, -0.003, 1.1])
scale = np.abs(w).max() / 127
q = np.clip(np.round(w / scale), -127, 127).astype(np.int8)
restored = q.astype(np.float64) * scale
print("scale:", round(scale, 5))
print("int8 :", q.tolist())
print("back :", restored.round(4).tolist())
print("error:", np.abs(restored - w).round(4).tolist(), " max allowed", round(scale / 2, 4))
print("bytes:", w.astype(np.float32).nbytes, "->", q.nbytes)
```

Маленький вес `−0.003` превратился в 0: он меньше половины шага. Для сети это обычно не страшно — маленькие веса и так почти ничего не решают (урок 12.4).

## Квантуем сеть для цифр

Обучим сеть 64 → 32 → 10 из урока 7.6 и посмотрим, как точность зависит от числа бит. Для `b` бит диапазон — от `−(2^(b−1) − 1)` до `2^(b−1) − 1`: 127 для 8 бит, 7 для 4, 3 для 3, 1 для 2 бит.

```python
import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X_train, X_test, y_train, y_test = train_test_split(digits.data / 16, digits.target, test_size=0.25,
                                                    random_state=0, stratify=digits.target)
rng = np.random.default_rng(0)
W1, b1 = rng.normal(0, np.sqrt(2 / 64), (64, 32)), np.zeros(32)
W2, b2 = rng.normal(0, np.sqrt(2 / 32), (32, 10)), np.zeros(10)
for epoch in range(30):                                   # the network of lesson 7.6
    order = rng.permutation(len(X_train))
    for start in range(0, len(order), 32):
        idx = order[start:start + 32]
        X = X_train[idx]
        h_pre = X @ W1 + b1
        h = np.maximum(0, h_pre)
        z = h @ W2 + b2
        p = np.exp(z - z.max(axis=1, keepdims=True))
        p /= p.sum(axis=1, keepdims=True)
        dz = (p - np.eye(10)[y_train[idx]]) / len(idx)
        dh = dz @ W2.T
        dh[h_pre <= 0] = 0
        W2 -= 0.1 * h.T @ dz; b2 -= 0.1 * dz.sum(axis=0)
        W1 -= 0.1 * X.T @ dh; b1 -= 0.1 * dh.sum(axis=0)


def accuracy(W1, W2):
    return ((np.maximum(0, X_test @ W1 + b1) @ W2 + b2).argmax(axis=1) == y_test).mean()


def quantize(w, bits):
    """Симметричное квантование: целые от -qmax до qmax и масштаб; возвращает восстановленные веса."""
    qmax = 2 ** (bits - 1) - 1
    scale = np.abs(w).max() / qmax
    return np.clip(np.round(w / scale), -qmax, qmax) * scale


print(f"float32   : accuracy {accuracy(W1, W2):.3f}, weights {(W1.size + W2.size) * 4} bytes")
for bits in (8, 4, 3, 2):
    q1, q2 = quantize(W1, bits), quantize(W2, bits)
    print(f"{bits} bits    : accuracy {accuracy(q1, q2):.3f}, weights {(W1.size + W2.size) * bits // 8} bytes,"
          f" largest error {np.abs(q1 - W1).max():.4f}")
```

8 бит — точность не изменилась, а веса в 4 раза меньше. 4 и даже 3 бита — потеря около процента-двух. На 2 битах (значения −1, 0, 1) сеть ломается: чтобы она работала с такими весами, её нужно **обучать** с учётом квантования (*quantization-aware training*). Сдвиги `b` обычно хранят точнее (в `int32`) — их мало, а ошибка в них сдвигает весь нейрон.

## Свой масштаб каждому нейрону

Один масштаб на всю матрицу подстраивается под самый большой вес. Если у одного нейрона веса большие, а у другого маленькие, маленьким достаются всего несколько уровней. Лучше дать **каждому нейрону** (столбцу матрицы `W`) свой масштаб — *per-channel* квантование; масштабов всего 32 и 10, места они почти не занимают:

```python
import numpy as np

rng = np.random.default_rng(1)
W = rng.normal(0, 1, (64, 4)) * np.array([2.0, 0.5, 0.1, 0.02])     # neurons of very different size


def quantize(w, scale):
    return np.clip(np.round(w / scale), -127, 127) * scale


per_tensor = quantize(W, np.abs(W).max() / 127)
per_channel = quantize(W, np.abs(W).max(axis=0) / 127)               # one scale per column
for name, q in (("per tensor ", per_tensor), ("per channel", per_channel)):
    rel = np.abs(q - W).mean(axis=0) / np.abs(W).mean(axis=0)
    print(name, "relative error of each neuron:", rel.round(4).tolist())
```

С одним масштабом у самого «тихого» нейрона ошибка — десятки процентов его весов, с масштабом на нейрон — около процента у всех.

## Активации: нулевая точка

Веса симметричны вокруг нуля, а выходы ReLU — от 0 и выше; яркости пикселей — от 0 до 255. Для таких чисел берут **несимметричное** квантование `uint8` 0…255 с **нулевой точкой** `zp`: `q = round(x / s) + zp`. Так весь диапазон байта идёт на реальные значения, а не половина — на отрицательные, которых не бывает. Именно так квантуют входы и активации в TensorFlow Lite и PyTorch.

```quiz
? Во сколько раз меньше памяти занимают веса int8 по сравнению с float32?
= 4
> 1 байт вместо 4.

? Как выбирают масштаб при симметричном квантовании в int8?
+ s = max|w| / 127: самый большой по модулю вес становится ±127
- s = 1 / 127
- s = среднее значение весов
> Ноль остаётся нулём.

? Зачем свой масштаб каждому нейрону?
+ веса разных нейронов бывают разного размера, и с общим масштабом маленьким достаётся мало уровней
- чтобы ускорить обучение
- чтобы веса стали положительными
> Масштабов немного, а ошибка заметно меньше.

? Почему активации после ReLU квантуют несимметрично (с нулевой точкой)?
+ они не бывают отрицательными, и весь диапазон байта лучше отдать положительным значениям
- так быстрее считать
- иначе нельзя хранить ноль
> uint8 0…255 вместо int8 −127…127.
```

## Практика

````task
id: ai-ex-12-quantize
title: Квантовать и восстановить
---
В первой строке ввода — число бит `b`, во второй — веса через пробел. Квантуйте симметрично (`qmax = 2^(b−1) − 1`, `s = max|w| / qmax`, `q = round(w / s)` с обрезкой до `±qmax`). Напечатайте `scale S` (6 знаков), `q:` и целые числа, `restored:` (4 знака, `+ 0.0`), `max error E` (6 знаков) и `levels used L` — сколько разных целых значений встретилось.
---starter
import numpy as np

bits = int(input())
w = np.array(input().split(), dtype=np.float64)
---solution
import numpy as np

bits = int(input())
w = np.array(input().split(), dtype=np.float64)
qmax = 2 ** (bits - 1) - 1
scale = np.abs(w).max() / qmax
q = np.clip(np.round(w / scale), -qmax, qmax).astype(np.int64)
restored = q * scale
print("scale", round(float(scale), 6))
print("q:", *q.tolist())
print("restored:", *[round(float(v), 4) + 0.0 for v in restored])
print("max error", round(float(np.abs(restored - w).max()), 6))
print("levels used", len(set(q.tolist())))
---tests
stdin: 8\n0.42 -1.37 0.05 0.9 -0.003 1.1
stdout:
scale 0.010787
q: 39 -127 5 83 0 102
restored: 0.4207 -1.37 0.0539 0.8954 0.0 1.1003
max error 0.004646
levels used 6
===
stdin: 3\n0.42 -1.37 0.05 0.9 -0.003 1.1
stdout:
scale 0.456667
q: 1 -3 0 2 0 2
restored: 0.4567 -1.37 0.0 0.9133 0.0 0.9133
max error 0.186667
levels used 4
---hint
`np.round` округляет половины к чётному (как `round` в Python); для квантования это допустимо.
````

````task
id: ai-ex-12-zero-point
title: Нулевая точка
---
Несимметричное квантование в `uint8`: для значений `x` от `lo` до `hi` масштаб `s = (hi − lo) / 255`, нулевая точка `zp = round(−lo / s)` (обрезать до 0…255), `q = clip(round(x / s) + zp, 0, 255)`, восстановление `(q − zp) · s`. В первой строке ввода — `lo hi`, во второй — значения. Напечатайте `scale S zero point Z` (S — 6 знаков), `q:` и целые, `restored:` (4 знака, `+ 0.0`) и `zero is exact: True/False` — восстанавливается ли 0 точно.
---starter
import numpy as np

lo, hi = map(float, input().split())
x = np.array(input().split(), dtype=np.float64)
---solution
import numpy as np

lo, hi = map(float, input().split())
x = np.array(input().split(), dtype=np.float64)
scale = (hi - lo) / 255
zp = int(np.clip(round(-lo / scale), 0, 255))
q = np.clip(np.round(x / scale) + zp, 0, 255).astype(np.int64)
restored = (q - zp) * scale
print("scale", round(scale, 6), "zero point", zp)
print("q:", *q.tolist())
print("restored:", *[round(float(v), 4) + 0.0 for v in restored])
zero_q = int(np.clip(round(0 / scale) + zp, 0, 255))
print("zero is exact:", (zero_q - zp) * scale == 0.0)
---tests
stdin: 0 6\n0 1.5 3 6 7
stdout:
scale 0.023529 zero point 0
q: 0 64 128 255 255
restored: 0.0 1.5059 3.0118 6.0 6.0
zero is exact: True
===
stdin: -1 3\n-1 0 0.5 2.99
stdout:
scale 0.015686 zero point 64
q: 0 64 96 255
restored: -1.0039 0.0 0.502 2.9961
zero is exact: True
---hint
Нулевая точка — целое число, в которое переходит 0; благодаря ей ноль (например, выход ReLU) восстанавливается без ошибки.
````
