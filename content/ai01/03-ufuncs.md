---
id: ai-ufuncs
title: Функции над массивами и агрегации
summary: Универсальные функции (sqrt, exp, log, abs), агрегации sum, mean, min, max, argmax и параметр axis, округление вывода.
---

## Универсальные функции

**Универсальные функции** (*ufuncs*) NumPy применяются к каждому элементу массива. Они заменяют цикл и функции модуля `math`, которые работают только с одним числом:

```python
import numpy as np

x = np.array([1.0, 4.0, 9.0, 16.0])
print(np.sqrt(x))
print(np.abs(np.array([-3.0, 2.0, -0.5])))
print(np.exp(np.array([0.0, 1.0])))
print(np.log(np.array([1.0, np.e])))
print(np.maximum(np.array([1, 5, 3]), 2))   # element-wise max with 2
```

`np.exp` и `np.maximum` встретятся снова: на них построены функции активации нейронов — сигмоида `1 / (1 + exp(-x))` и ReLU `maximum(x, 0)`.

## Округление вывода

Дробные числа печатаются со всеми значащими цифрами. Для ответов и сравнения их округляют: функцией `np.round(a, n)` или методом `a.round(n)`. Одно число из массива превращают в обычное `float` и форматируют f-строкой:

```python
import numpy as np

a = np.array([1 / 3, 2 / 3, 1.0])
print(a)
print(a.round(3))
value = float(a.sum())
print(f"{value:.2f}")
```

> [!TIP]
> Последние знаки дробных вычислений могут чуть различаться на разных компьютерах (в браузере и на Windows). Поэтому примеры и задачи этого раздела печатают округлённые числа.

## Агрегации: одно число из массива

**Агрегация** сводит массив к одному числу:

| Функция | Что считает |
|---|---|
| `a.sum()` | сумму |
| `a.mean()` | среднее |
| `a.min()`, `a.max()` | наименьшее и наибольшее |
| `a.argmin()`, `a.argmax()` | **индекс** наименьшего и наибольшего |
| `a.std()` | стандартное отклонение — разброс вокруг среднего |

```python
import numpy as np

scores = np.array([72.0, 95.0, 61.0, 88.0])
print(scores.sum(), scores.mean(), scores.max())
print("best index:", scores.argmax())
print("spread:", scores.std().round(2))
```

`argmax` очень важен в машинном обучении: сеть выдаёт вероятности для каждого класса, а ответ — номер наибольшей из них.

## Параметр axis

У двумерного массива агрегацию можно считать по всей таблице, по столбцам или по строкам. Это задаёт параметр `axis` — номер измерения, **которое сворачивается**:

- `axis=0` — сворачиваются строки: результат по каждому **столбцу**;
- `axis=1` — сворачиваются столбцы: результат по каждой **строке**.

```python
import numpy as np

# rows: students, columns: three tests
marks = np.array([[5, 4, 3],
                  [4, 4, 5],
                  [3, 5, 5]], dtype=np.int64)
print("total:", marks.sum())
print("per test (axis=0):", marks.sum(axis=0))
print("per student (axis=1):", marks.sum(axis=1))
print("best student:", marks.sum(axis=1).argmax())
```

Запомнить помогает форма: у массива `(3, 3)` при `axis=0` пропадает первое число формы — остаётся по одному значению на столбец.

```quiz
? Чем `np.sqrt` удобнее `math.sqrt` для массива?
+ `np.sqrt` применяется сразу ко всем элементам массива
- `np.sqrt` точнее
- `math.sqrt` не умеет дробные числа
> `math.sqrt` принимает одно число; для массива пришлось бы писать цикл.

? Что вернёт `np.array([3, 9, 2]).argmax()`?
= 1
> Индекс наибольшего элемента (9) — 1.

? Массив формы (4, 3). Какую форму даст `a.mean(axis=0)`?
- (4,)
+ (3,)
- одно число
> Сворачивается первое измерение (4 строки) — по одному среднему на каждый из 3 столбцов.

? Как получить сумму каждой строки двумерного массива `a`?
- `a.sum()`
- `a.sum(axis=0)`
+ `a.sum(axis=1)`
> `axis=1` сворачивает столбцы — остаётся по числу на строку.
```

## Практика

````task
id: ai-ex-1-stats
title: Статистика оценок
---
В первой строке ввода — число учеников `n`, в следующих `n` строках — оценки ученика за тесты через пробел (у всех одинаковое число тестов). Напечатайте:

```text
average per test: [...]
total per student: [...]
best student: N
```

Средние по тестам округлите до 2 знаков (`.round(2)`), `N` — номер ученика (с нуля) с наибольшей суммой.
---starter
import numpy as np

n = int(input())
rows = [input().split() for _ in range(n)]
marks = np.array(rows, dtype=np.int64)
---solution
import numpy as np

n = int(input())
rows = [input().split() for _ in range(n)]
marks = np.array(rows, dtype=np.int64)
totals = marks.sum(axis=1)
print("average per test:", marks.mean(axis=0).round(2))
print("total per student:", totals)
print("best student:", totals.argmax())
---tests
stdin: 3\n5 4 3\n4 4 5\n3 5 5
stdout:
average per test: [4.   4.33 4.33]
total per student: [12 13 13]
best student: 1
===
stdin: 2\n2 3 4 5\n5 5 4 3
stdout:
average per test: [3.5 4.  4.  4. ]
total per student: [14 17]
best student: 1
---rules
forbid /\bfor\b(?![^\n]*range\(n\))/ Compute the statistics with axis, without loops (reading the input with a loop is fine).
---hint
Средние по тестам — по столбцам: `axis=0`. Суммы учеников — по строкам: `axis=1`.
````

````task
id: ai-ex-1-relu
title: ReLU и сигмоида
---
Функции активации нейронов:

- ReLU: `relu(x) = max(x, 0)`;
- сигмоида: `sigmoid(x) = 1 / (1 + e^(-x))`.

В строке ввода — числа через пробел. Напечатайте массив значений ReLU и массив значений сигмоиды, округлённых до 4 знаков. Без циклов.
---starter
import numpy as np

x = np.array(input().split(), dtype=np.float64)
---solution
import numpy as np

x = np.array(input().split(), dtype=np.float64)
relu = np.maximum(x, 0)
sigmoid = 1 / (1 + np.exp(-x))
print(relu)
print(sigmoid.round(4))
---tests
stdin: -2 -0.5 0 0.5 2
stdout:
[0.  0.  0.  0.5 2. ]
[0.1192 0.3775 0.5    0.6225 0.8808]
===
stdin: 10 -10 1
stdout:
[10.  0.  1.]
[1.     0.     0.7311]
---rules
forbid /\bfor\b|\bwhile\b/ Use NumPy functions instead of loops.
---hint
`np.maximum(x, 0)` и `np.exp(-x)` работают со всем массивом.
````
