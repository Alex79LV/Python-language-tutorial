---
id: ai-int-inference
title: Сеть в целых числах
summary: Умножение int8 × int8 с накоплением в int32; почему не int16; сдвиги в масштабе накопителя; пересчёт масштаба целым умножением и сдвигом; вся сеть для цифр без единой дробной операции.
---

## Целое умножение с широким накопителем

Квантованный слой считает `y = x · w` для целых `x` и `w`, а настоящее значение получается умножением на масштабы: `y_real = (Σ x_q · w_q) · s_x · s_w`. Сумма произведений — **целая**: её считает обычная целочисленная арифметика процессора, на микроконтроллере — даже специальными командами, делающими несколько умножений int8 за такт (библиотека CMSIS-NN для Cortex-M).

Произведение двух int8 — до 127 · 127 = 16 129, а сумма 64 таких — больше миллиона: в 16 бит она не помещается. Поэтому накапливают в **int32**:

```python
import numpy as np

rng = np.random.default_rng(0)
x = rng.integers(0, 128, 64, dtype=np.int64)              # 64 non-negative int8 inputs
w = rng.integers(60, 128, 64, dtype=np.int64)              # 64 int8 weights, here all positive
exact = int(x @ w)
print("exact sum:", exact)

acc16 = 0
overflowed = False
for xi, wi in zip(x.tolist(), w.tolist()):
    acc16 += xi * wi
    if not -32768 <= acc16 <= 32767:
        overflowed = True
    acc16 = (acc16 + 32768) % 65536 - 32768                 # what a 16-bit register keeps
print("16-bit accumulator:", acc16, " overflowed:", overflowed)
print("worst case for 64 products:", 64 * 127 * 127, "fits int32:", 64 * 127 * 127 < 2 ** 31)
```

Переполнение не вызывает ошибки — в 16-битном регистре просто остаются младшие биты, и ответ молча становится неверным. В языке Си это та же ловушка: переполнение знакового целого — даже неопределённое поведение.

## Слой целиком

Сдвиг `b` слоя прибавляют к **накопителю**, поэтому его квантуют в масштабе накопителя: `b_q = round(b / (s_x · s_w))`, тип int32. После ReLU выход надо снова сжать в 8 бит для следующего слоя — **пересчитать масштаб**: `h_q = round(acc · s_x · s_w / s_h)`. Множитель `M = s_x · s_w / s_h` — дробный, но на устройстве без дробной арифметики его заменяют целым умножением и сдвигом: `M ≈ m / 2^n`, `h_q = (acc · m) >> n`.

```python
M = 0.0123456                         # s_x * s_w / s_h, computed once on the computer
n = 24
m = round(M * 2 ** n)                 # an integer multiplier stored next to the weights
for acc in (1000, 25000, 81234):
    exact = acc * M
    fixed = (acc * m) >> n             # integer multiply and shift: no floating point
    print(f"acc {acc:6}: exact {exact:9.4f}, integer {fixed:5}, rounded exact {round(exact):5}")
print("multiplier:", m, " shift:", n)
```

Сдвиг вправо округляет вниз; на практике перед сдвигом прибавляют половину делителя `1 << (n − 1)`, чтобы округлять к ближайшему.

## Сеть для цифр без дробей

Соберём всё: сеть 64 → 32 → 10, обученную на NumPy, переведём в целые числа и выполним **только** целочисленные операции. Входные яркости `load_digits` — уже целые 0…16, их масштаб `1/16`. Масштаб скрытого слоя `s_h` выберем по обучающим данным: самое большое значение скрытого слоя → 255 (*калибровка*).

```python
import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X_train, X_test, y_train, y_test = train_test_split(digits.data, digits.target, test_size=0.25,
                                                    random_state=0, stratify=digits.target)
rng = np.random.default_rng(0)
W1, b1 = rng.normal(0, np.sqrt(2 / 64), (64, 32)), np.zeros(32)
W2, b2 = rng.normal(0, np.sqrt(2 / 32), (32, 10)), np.zeros(10)
for epoch in range(30):                                     # float training, inputs 0..1
    order = rng.permutation(len(X_train))
    for start in range(0, len(order), 32):
        idx = order[start:start + 32]
        X = X_train[idx] / 16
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
float_pred = (np.maximum(0, X_test / 16 @ W1 + b1) @ W2 + b2).argmax(axis=1)

# --- conversion, done once on the computer ---
s_x = 1 / 16
s_w1, s_w2 = np.abs(W1).max() / 127, np.abs(W2).max() / 127
s_h = np.maximum(0, X_train / 16 @ W1 + b1).max() / 255              # calibration on training data
W1_q = np.round(W1 / s_w1).astype(np.int64)
W2_q = np.round(W2 / s_w2).astype(np.int64)
b1_q = np.round(b1 / (s_x * s_w1)).astype(np.int64)
b2_q = np.round(b2 / (s_h * s_w2)).astype(np.int64)
n = 24
m = round(s_x * s_w1 / s_h * 2 ** n)                                  # requantization: multiply and shift


def int_predict(pixels):
    """Только целые: uint8 пиксели 0..16 -> int32 накопители -> uint8 скрытый слой -> номер класса."""
    acc1 = pixels @ W1_q + b1_q
    h_q = np.clip((np.maximum(0, acc1) * m + (1 << (n - 1))) >> n, 0, 255)
    acc2 = h_q @ W2_q + b2_q
    return acc2.argmax(axis=1)                                         # the largest logit, no softmax needed


pixels = X_test.astype(np.int64)
int_pred = int_predict(pixels)
print("float accuracy  :", round(float((float_pred == y_test).mean()), 3))
print("integer accuracy:", round(float((int_pred == y_test).mean()), 3))
print("answers differ on", int((int_pred != float_pred).sum()), "of", len(y_test), "digits")
print("largest accumulator:", int(np.abs(pixels @ W1_q + b1_q).max()), "(int32 holds 2147483647)")
print("multiplier", m, "shift", n)
```

Целочисленная сеть отвечает так же, как дробная: здесь ни одного расхождения на 450 цифрах. Бывают и единичные расхождения — на цифрах, где два класса идут почти вровень и округление решает, какой выше. Softmax для ответа не нужен: самый большой логит и есть ответ. Именно так работают TensorFlow Lite для микроконтроллеров и CMSIS-NN: все масштабы и множители считаются один раз на компьютере, а на устройстве — только целые умножения, сложения и сдвиги.

```quiz
? Почему сумму произведений int8 накапливают в int32, а не в int16?
+ сумма многих произведений до 16 129 выходит за пределы int16, и регистр молча переполнится
- int32 быстрее int16
- так требует Python
> 64 произведения — уже больше миллиона.

? В каком масштабе квантуют сдвиг b?
+ в масштабе накопителя s_x · s_w, в int32
- в int8 с масштабом весов
- его не квантуют
> Его прибавляют прямо к целой сумме.

? Как без дробей умножить целое на 0,0123?
+ умножить на целое m ≈ 0,0123 · 2^n и сдвинуть вправо на n бит
- разделить на 81
- никак
> Фиксированная точка.

? Нужен ли softmax, чтобы узнать ответ сети?
+ нет, ответ — номер наибольшего логита
- да, без него нельзя
- да, но только в int8
> Softmax нужен для вероятностей и обучения.
```

## Практика

````task
id: ai-ex-12-int-dot
title: Накопитель нужной ширины
---
В первой строке ввода — ширина накопителя в битах `B` (8, 16 или 32), во второй — входы int8, в третьей — веса int8 (той же длины). Посчитайте сумму произведений, храня её в знаковом регистре `B` бит (после каждого сложения — оборот: `(acc + 2^(B−1)) mod 2^B − 2^(B−1)`). Напечатайте `register R`, `exact E`, `overflow yes/no` (было ли хоть одно переполнение) и `max safe length L` — сколько произведений вида `127 · 127` гарантированно помещается в такой регистр.
---starter
B = int(input())
x = [int(v) for v in input().split()]
w = [int(v) for v in input().split()]
---solution
B = int(input())
x = [int(v) for v in input().split()]
w = [int(v) for v in input().split()]
half = 2 ** (B - 1)
acc, overflow = 0, False
for a, b in zip(x, w):
    acc += a * b
    if not -half <= acc < half:
        overflow = True
    acc = (acc + half) % (2 ** B) - half
print("register", acc)
print("exact", sum(a * b for a, b in zip(x, w)))
print("overflow", "yes" if overflow else "no")
print("max safe length", (half - 1) // (127 * 127))
---tests
stdin: 16\n100 120 127 90\n127 127 120 100
stdout:
register -13356
exact 52180
overflow yes
max safe length 2
===
stdin: 32\n100 120 127 90\n127 127 120 100
stdout:
register 52180
exact 52180
overflow no
max safe length 133144
===
stdin: 8\n1 2 3\n4 5 6
stdout:
register 32
exact 32
overflow no
max safe length 0
---hint
Оборот `(acc + half) % 2^B − half` — то, что остаётся в регистре `B` бит. Переполнение проверяйте до оборота.
````

````task
id: ai-ex-12-requant
title: Множитель и сдвиг
---
В первой строке ввода — дробный множитель `M` (от 0 до 1) и сдвиг `n`, во второй — значения накопителя (целые). Найдите целый множитель `m = round(M · 2^n)`, затем для каждого значения `a` посчитайте целочисленно `(a · m + 2^(n−1)) >> n` и точное `round(a · M)`. Напечатайте `m`, затем строки `a: integer I exact E`, и последней — `all equal: True/False`.
---starter
M, n = input().split()
M, n = float(M), int(n)
values = [int(v) for v in input().split()]
---solution
M, n = input().split()
M, n = float(M), int(n)
values = [int(v) for v in input().split()]
m = round(M * 2 ** n)
print("m", m)
same = True
for a in values:
    integer = (a * m + (1 << (n - 1))) >> n
    exact = round(a * M)
    same = same and integer == exact
    print(f"{a}: integer {integer} exact {exact}")
print("all equal:", same)
---tests
stdin: 0.0123456 24\n1000 25000 81234
stdout:
m 207125
1000: integer 12 exact 12
25000: integer 309 exact 309
81234: integer 1003 exact 1003
all equal: True
===
stdin: 0.3 4\n10 33 100
stdout:
m 5
10: integer 3 exact 3
33: integer 10 exact 10
100: integer 31 exact 30
all equal: False
---hint
Малый сдвиг `n` делает множитель грубым — сравните ответы при `n = 4` и `n = 24`.
````
