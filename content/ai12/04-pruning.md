---
id: ai-pruning
title: Прореживание
summary: Обнулить самые маленькие веса; точность при разной доле нулей; дообучение с маской возвращает точность; когда нули экономят память — разреженный формат CSR; структурное прореживание целых нейронов.
---

## Маленькие веса почти не важны

В обученной сети много весов, близких к нулю: их вклад в сумму нейрона мал. **Прореживание** (*pruning*) обнуляет самые маленькие по модулю веса. Простейший способ — по порогу: оставить долю `1 − p` самых больших весов слоя, остальные `p` сделать нулём (`p` — **разреженность**, *sparsity*).

```python
import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X_train, X_test, y_train, y_test = train_test_split(digits.data / 16, digits.target, test_size=0.25,
                                                    random_state=0, stratify=digits.target)


def train(W1, b1, W2, b2, epochs, rng, masks=None):
    """Сеть урока 7.6; masks — где веса обязаны оставаться нулём (для дообучения после прореживания)."""
    for epoch in range(epochs):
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
            if masks is not None:
                W1 *= masks[0]
                W2 *= masks[1]


def accuracy(W1, b1, W2, b2):
    return ((np.maximum(0, X_test @ W1 + b1) @ W2 + b2).argmax(axis=1) == y_test).mean()


def prune(W, sparsity):
    """Маска: True у весов, которые остаются (по модулю не меньше квантиля sparsity)."""
    return np.abs(W) >= np.quantile(np.abs(W), sparsity)


rng = np.random.default_rng(0)
W1, b1 = rng.normal(0, np.sqrt(2 / 64), (64, 32)), np.zeros(32)
W2, b2 = rng.normal(0, np.sqrt(2 / 32), (32, 10)), np.zeros(10)
train(W1, b1, W2, b2, 30, rng)
print(f"dense network: accuracy {accuracy(W1, b1, W2, b2):.3f}")

for sparsity in (0.5, 0.8, 0.9):
    masks = (prune(W1, sparsity), prune(W2, sparsity))
    before = accuracy(W1 * masks[0], b1, W2 * masks[1], b2)
    P1, B1, P2, B2 = W1 * masks[0], b1.copy(), W2 * masks[1], b2.copy()
    train(P1, B1, P2, B2, 10, np.random.default_rng(1), masks)          # fine-tune, zeros stay zeros
    print(f"sparsity {sparsity:.0%}: just pruned {before:.3f}, after 10 epochs of fine-tuning {accuracy(P1, B1, P2, B2):.3f}")
```

Половину весов можно выбросить без потерь. При 80–90 % нулей сразу после прореживания точность падает сильно — но если дать сети **дообучиться** с маской (нули остаются нулями, остальные веса подстраиваются), при 80 % она возвращает всё, а при 90 % — большую часть. Так и делают на практике: прореживают постепенно, понемногу, с дообучением после каждого шага.

## Когда нули экономят память

Обнулённый вес в обычном массиве занимает столько же места, сколько ненулевой. Чтобы экономить, хранят только ненулевые — например, в формате **CSR** (*compressed sparse row*): значения, номера их столбцов и для каждой строки — где она начинается. На каждый ненулевой вес приходится значение и номер столбца, поэтому выигрыш появляется только при **высокой** разреженности:

```python
import numpy as np


def csr(matrix):
    """Разреженная матрица: значения, номера столбцов, начало каждой строки в этих массивах."""
    values, columns, row_start = [], [], [0]
    for row in matrix:
        nz = np.flatnonzero(row)
        values.extend(row[nz].tolist())
        columns.extend(nz.tolist())
        row_start.append(len(values))
    return values, columns, row_start


m = np.array([[0, 3, 0, 0], [0, 0, 0, 0], [5, 0, 0, 7]], dtype=np.int8)
values, columns, row_start = csr(m)
print("values:", values, " columns:", columns, " row starts:", row_start)

rows, cols = 64, 32
for sparsity in (0.5, 0.8, 0.9, 0.95):
    nonzero = round(rows * cols * (1 - sparsity))
    dense_bytes = rows * cols                                  # int8 weights
    csr_bytes = nonzero * 1 + nonzero * 1 + (rows + 1) * 2      # int8 values, uint8 columns, uint16 row starts
    print(f"sparsity {sparsity:.0%}: dense {dense_bytes} B, CSR {csr_bytes} B")
```

Для int8-весов с однобайтовыми номерами столбцов CSR выгоднее обычного массива, только когда нулей заметно больше половины: при 50 % он даже чуть больше; и вычисления по разреженному формату на простом процессоре идут медленнее, чем по плотному. Поэтому для устройств чаще применяют **структурное** прореживание: выбрасывают **целые нейроны** (столбцы `W1` и соответствующие строки `W2`) или фильтры свёртки. Матрицы просто становятся меньше — и памяти, и вычислений меньше без всяких особых форматов.

```quiz
? Какие веса обнуляет простое прореживание?
+ самые маленькие по модулю
- самые большие
- случайные
> Их вклад в сумму нейрона наименьший.

? Что помогает вернуть точность после сильного прореживания?
+ дообучение с маской: нули остаются нулями, остальные веса подстраиваются
- обучение без маски
- увеличение скорости обучения
> Прореживают постепенно, дообучая после каждого шага.

? Почему обнулённые веса в обычном массиве не экономят память?
+ ноль занимает столько же места, сколько любое другое число
- нули хранятся дважды
- массивы NumPy не умеют хранить нули
> Нужен разреженный формат вроде CSR.

? Что такое структурное прореживание?
+ удаление целых нейронов или фильтров, после которого матрицы просто становятся меньше
- прореживание с маской
- хранение весов в CSR
> Удобно для устройств: не нужны особые форматы.
```

## Практика

````task
id: ai-ex-12-prune
title: Обнулить долю весов
---
В первой строке ввода — разреженность `p` (доля весов, которые нужно обнулить), во второй — веса через пробел. Порог — квантиль модулей `np.quantile(np.abs(w), p)`; остаются веса с модулем не меньше порога. Напечатайте `threshold T` (4 знака), `kept K of N`, оставшиеся веса через пробел (0 на месте обнулённых, как во вводе) и `sum of abs before A after B` (4 знака).
---starter
import numpy as np

p = float(input())
w = np.array(input().split(), dtype=np.float64)
---solution
import numpy as np

p = float(input())
w = np.array(input().split(), dtype=np.float64)
threshold = np.quantile(np.abs(w), p)
keep = np.abs(w) >= threshold
pruned = np.where(keep, w, 0.0)
print("threshold", round(float(threshold), 4))
print("kept", int(keep.sum()), "of", len(w))
print(*[v if k else 0 for v, k in zip(w.tolist(), keep.tolist())])
print("sum of abs before", round(float(np.abs(w).sum()), 4), "after", round(float(np.abs(pruned).sum()), 4))
---tests
stdin: 0.5\n0.3 -0.01 0.8 -0.4 0.05 0.02
stdout:
threshold 0.175
kept 3 of 6
0.3 0 0.8 -0.4 0 0
sum of abs before 1.58 after 1.5
===
stdin: 0.75\n1 -2 3 -4 5 -6 7 -8
stdout:
threshold 6.25
kept 2 of 8
0 0 0 0 0 0 7.0 -8.0
sum of abs before 36.0 after 15.0
---hint
Квантиль `p` — значение, меньше которого доля `p` чисел; при чётном числе весов он лежит между двумя соседними.
````

````task
id: ai-ex-12-csr
title: Разреженная матрица
---
В первой строке ввода — `r c`, далее `r` строк матрицы (целые). Постройте CSR: `values` — ненулевые значения по строкам слева направо, `columns` — их номера столбцов, `row_start` — для каждой строки номер её первого значения в `values` и последним элементом общее число ненулевых. Напечатайте три строки `values: …`, `columns: …`, `row_start: …` и затем `restored equal: True/False`, восстановив по CSR обычную матрицу.
---starter
import numpy as np

r, c = map(int, input().split())
m = np.array([input().split() for _ in range(r)], dtype=np.int64)
---solution
import numpy as np

r, c = map(int, input().split())
m = np.array([input().split() for _ in range(r)], dtype=np.int64)
values, columns, row_start = [], [], [0]
for row in m:
    nz = np.flatnonzero(row)
    values.extend(row[nz].tolist())
    columns.extend(nz.tolist())
    row_start.append(len(values))
print("values:", *values)
print("columns:", *columns)
print("row_start:", *row_start)
back = np.zeros((r, c), dtype=np.int64)
for i in range(r):
    for k in range(row_start[i], row_start[i + 1]):
        back[i, columns[k]] = values[k]
print("restored equal:", bool((back == m).all()))
---tests
stdin: 3 4\n0 3 0 0\n0 0 0 0\n5 0 0 7
stdout:
values: 3 5 7
columns: 1 0 3
row_start: 0 1 1 3
restored equal: True
===
stdin: 2 3\n1 2 3\n0 0 4
stdout:
values: 1 2 3 4
columns: 0 1 2 2
row_start: 0 3 4
restored equal: True
---hint
Значения строки `i` — `values[row_start[i]:row_start[i + 1]]`; пустая строка — когда эти два числа равны.
````
