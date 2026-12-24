---
id: np-create
title: Создание массивов
group: NumPy
track: ai
summary: Массив из списка, из нулей и единиц, числа по порядку и сетки координат.
---

Массив NumPy (`ndarray`) — таблица чисел **одного типа** с заранее известной формой. В примерах везде подразумевается `import numpy as np`. С нуля массивы разобраны в уроке [Массивы NumPy](#/l/ai-arrays).

## np.array, np.asarray — массив из списка {#array}

```python norun
np.array(object, dtype=None, copy=True)
np.asarray(a, dtype=None)
```

Вложенные списки становятся осями: список списков — матрица. Без `dtype` тип выбирается по данным: есть хоть одно дробное — `float64`, одни целые — целый тип системы.

- `np.array` **копирует** данные; `np.asarray` копирует, только если это необходимо: готовый массив подходящего типа вернёт как есть.
- Строки списка должны быть одной длины, иначе `ValueError`.

```python
import numpy as np

table = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.float64)
print(table.shape, table.dtype)

same = np.asarray(table)            # no copy: the same object
same[0, 0] = 100
print(table[0], same is table)
```

> [!NOTE]
> Целые без `dtype` на Windows и в браузере бывают разной ширины. Если размер важен, пишите его явно: `dtype=np.int64`.

## np.zeros, np.ones, np.full, np.empty — массив заданной формы {#zeros}

```python norun
np.zeros(shape, dtype=float)
np.full(shape, fill_value, dtype=None)
```

Форма — число или кортеж: `np.zeros(3)`, `np.zeros((2, 3))`. Частая ошибка — забыть вторую пару скобок: `np.zeros(2, 3)` примет `3` за тип.

`np.empty` не заполняет массив: в нём лежит то, что было в памяти. Берут его, только если сразу запишут все элементы.

```python
import numpy as np

print(np.zeros((2, 3)))
print(np.full(4, 7, dtype=np.int64))
print(np.ones((2, 2), dtype=np.uint8).nbytes, "bytes")
```

## np.zeros_like, np.ones_like, np.full_like — по образцу {#like}

```python norun
np.zeros_like(a, dtype=None)
```

Новый массив той же формы **и того же типа**, что образец. Второе легко забыть: `np.zeros_like` снимка `uint8` — тоже `uint8`, и дробные числа в нём обрежутся.

```python
import numpy as np

photo = np.array([[10, 200], [30, 40]], dtype=np.uint8)
total = np.zeros_like(photo)
total[0, 0] = 3.9                               # the fraction is lost
print(total, total.dtype)
print(np.zeros_like(photo, dtype=np.float64).dtype)
```

## np.arange — числа с заданным шагом {#arange}

```python norun
np.arange(stop)
np.arange(start, stop, step, dtype=None)
```

Как `range`, но сразу массив; конец не входит. Шаг может быть дробным, но тогда из-за округления последний элемент иногда лишний. Для дробных отрезков берите `np.linspace`.

```python
import numpy as np

print(np.arange(2, 10, 3))
print(np.arange(0, 1, 0.25))
print(len(np.arange(1, 1.3, 0.1)), "numbers instead of 3")
```

## np.linspace — отрезок, разбитый поровну {#linspace}

```python norun
np.linspace(start, stop, num=50, endpoint=True)
```

`num` чисел через равные промежутки, **оба конца входят**. Промежутков поэтому на один меньше: для шага 0,1 на отрезке от 0 до 1 нужно 11 чисел. `endpoint=False` исключает конец — удобно для углов по кругу.

```python
import numpy as np

print(np.linspace(0, 1, 5))
print(np.linspace(0, 360, 4, endpoint=False))
```

## np.eye, np.diag, np.tril, np.triu — диагональ и треугольники {#eye}

```python norun
np.eye(n)
np.diag(v)
np.tril(m, k=0)
```

- `np.eye(n)` — единичная матрица; `np.eye(n)[labels]` — короткий способ получить one-hot строки.
- `np.diag` работает в обе стороны: из вектора делает матрицу, у матрицы берёт диагональ.
- `np.tril` и `np.triu` обнуляют всё выше или ниже диагонали; `k` сдвигает границу.

```python
import numpy as np

labels = np.array([2, 0], dtype=np.int64)
print(np.eye(3)[labels])
m = np.arange(1, 10, dtype=np.int64).reshape(3, 3)
print(np.diag(m), np.diag([5, 6]).tolist())
print(np.tril(m, k=-1))
```

## np.mgrid, np.meshgrid — координаты точек сетки {#meshgrid}

```python norun
y, x = np.mgrid[0:rows, 0:cols]
x, y = np.meshgrid(xs, ys)
```

Нужны, чтобы посчитать функцию от координат сразу для всех точек, без циклов. Порядок разный: `np.mgrid` возвращает сначала номера **строк** (`y`), `np.meshgrid` — сначала `x`.

```python
import numpy as np

y, x = np.mgrid[0:5, 0:7]
circle = (x - 3) ** 2 + (y - 2) ** 2 <= 4
for row in circle:
    print("".join("#" if v else "." for v in row))
```
