---
id: ai-broadcasting
title: Broadcasting
summary: Как NumPy выполняет действия над массивами разной формы, правила broadcasting, центрирование и нормализация данных, таблица «каждый с каждым».
---

## Массив и число

Мы уже складывали массив с числом: `a + 10` прибавляет 10 к каждому элементу. NumPy как будто «растягивает» число до формы массива. Этот механизм называется **broadcasting** (дословно — «трансляция», «размножение»). Он работает не только с числами, но и с массивами разной формы.

## Таблица и строка

Прибавим к каждой строке таблицы одну и ту же строку:

```python
import numpy as np

table = np.array([[1, 2, 3],
                  [4, 5, 6]], dtype=np.int64)
row = np.array([10, 20, 30], dtype=np.int64)
print(table + row)        # row is added to every row
```

Строка формы `(3,)` «размножилась» на обе строки таблицы `(2, 3)`. Чтобы так же прибавить по числу к каждой **строке**, нужен столбец — массив формы `(2, 1)`:

```python
import numpy as np

table = np.array([[1, 2, 3],
                  [4, 5, 6]], dtype=np.int64)
column = np.array([[100],
                   [200]], dtype=np.int64)
print(column.shape)
print(table + column)     # column is added to every column
```

## Правила

NumPy сравнивает формы двух массивов **с конца**, измерение за измерением. Два размера совместимы, если они равны или один из них равен 1; недостающие измерения слева считаются единицами. Размер 1 растягивается до размера другого массива.

| Форма A | Форма B | Результат |
|---|---|---|
| `(2, 3)` | `(3,)` | `(2, 3)` |
| `(2, 3)` | `(2, 1)` | `(2, 3)` |
| `(3, 1)` | `(1, 4)` | `(3, 4)` |
| `(2, 3)` | `(2,)` | ошибка: 3 и 2 не совпадают |

```python error="ValueError"
import numpy as np

table = np.zeros((2, 3))
print(table + np.array([1.0, 2.0]))
```

Сообщение `operands could not be broadcast together with shapes (2,3) (2,)` перечисляет формы — по ним сразу видно, что не сошлось.

Столбец из строки получают через `reshape(-1, 1)` или индекс `np.newaxis`:

```python
import numpy as np

a = np.array([1, 2, 3], dtype=np.int64)
print(a.reshape(-1, 1).shape, a[:, np.newaxis].shape)
```

## «Каждый с каждым»

Столбец `(3, 1)` и строка `(1, 4)` дают таблицу `(3, 4)`: каждый элемент первого массива встречается с каждым элементом второго. Так без циклов строят таблицу умножения или считают расстояния между всеми точками:

```python
import numpy as np

a = np.arange(1, 4, dtype=np.int64)
b = np.arange(1, 5, dtype=np.int64)
print(a[:, np.newaxis] * b)     # (3, 1) * (4,) -> (3, 4)
```

## Нормализация данных

Перед обучением модели данные почти всегда **нормализуют**: приводят каждый признак (столбец) к общему масштабу. Иначе признак «доход в рублях» задавит признак «возраст в годах». С broadcasting это две строки:

```python
import numpy as np

# rows: flats; columns: area (m2), rooms, floor
data = np.array([[54.0, 2, 5],
                 [80.0, 3, 12],
                 [33.0, 1, 2],
                 [120.0, 4, 9]])
mean = data.mean(axis=0)          # shape (3,): one mean per column
std = data.std(axis=0)
standardized = (data - mean) / std
print(standardized.round(3))
print(standardized.mean(axis=0).round(3), standardized.std(axis=0).round(3))
```

Вычитание `data - mean` растянуло строку средних `(3,)` на все 4 строки. После такой **стандартизации** у каждого столбца среднее 0 и разброс 1.

```quiz
? Какая форма получится у `np.zeros((4, 1)) + np.zeros((1, 5))`?
= (4, 5)
> Размер 1 растягивается: 4 строки, 5 столбцов.

? Совместимы ли формы (2, 3) и (3,)?
+ да, результат (2, 3)
- нет
- да, результат (3, 3)
> Сравнение с конца: 3 и 3 совпадают, недостающее измерение второго массива считается единицей.

? Как превратить массив формы (5,) в столбец (5, 1)?
- `a.T`
+ `a.reshape(-1, 1)`
- `a.ravel()`
> У одномерного массива `.T` ничего не меняет: у него одно измерение.

? Зачем данные нормализуют перед обучением?
+ чтобы признаки разного масштаба вносили сравнимый вклад
- чтобы данные занимали меньше памяти
- чтобы убрать отрицательные числа
> После стандартизации у каждого признака среднее 0 и разброс 1.
```

## Практика

````task
id: ai-ex-1-minmax
title: Масштаб от 0 до 1
---
Другой способ нормализации — **min-max**: каждый столбец переводят в диапазон от 0 до 1 по формуле `(x − min) / (max − min)`, где `min` и `max` — по этому столбцу.

В первой строке ввода — число строк `n`, далее `n` строк с числами через пробел. Напечатайте нормализованную таблицу, округлённую до 3 знаков. Без циклов (чтение ввода циклом — можно).
---starter
import numpy as np

n = int(input())
data = np.array([input().split() for _ in range(n)], dtype=np.float64)
---solution
import numpy as np

n = int(input())
data = np.array([input().split() for _ in range(n)], dtype=np.float64)
low = data.min(axis=0)
high = data.max(axis=0)
print(((data - low) / (high - low)).round(3))
---tests
stdin: 3\n1 10\n2 30\n4 20
stdout:
[[0.    0.   ]
 [0.333 1.   ]
 [1.    0.5  ]]
===
stdin: 4\n54 2 5\n80 3 12\n33 1 2\n120 4 9
stdout:
[[0.241 0.333 0.3  ]
 [0.54  0.667 1.   ]
 [0.    0.    0.   ]
 [1.    1.    0.7  ]]
---rules
forbid /\bfor\b(?![^\n]*range\(n\))/ Use broadcasting instead of loops.
---hint
`data.min(axis=0)` — строка минимумов по столбцам; она растянется на все строки при вычитании.
````

````task
id: ai-ex-1-table
title: Таблица «каждый с каждым»
---
В первой строке ввода — числа `a` через пробел, во второй — числа `b`. Напечатайте таблицу сумм: в строке `i`, столбце `j` — `a[i] + b[j]`. Без циклов: используйте broadcasting.
---starter
import numpy as np

a = np.array(input().split(), dtype=np.int64)
b = np.array(input().split(), dtype=np.int64)
---solution
import numpy as np

a = np.array(input().split(), dtype=np.int64)
b = np.array(input().split(), dtype=np.int64)
print(a[:, np.newaxis] + b)
---tests
stdin: 1 2 3\n10 20
stdout:
[[11 21]
 [12 22]
 [13 23]]
===
stdin: 0 100\n1 2 3 4
stdout:
[[  1   2   3   4]
 [101 102 103 104]]
---rules
forbid /\bfor\b|\bwhile\b/ Use broadcasting instead of loops.
---hint
Сделайте из `a` столбец: `a[:, np.newaxis]` или `a.reshape(-1, 1)`.
````
