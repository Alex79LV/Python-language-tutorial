---
id: np-linalg
title: Векторы и матрицы
group: NumPy
track: ai
summary: Произведения, длина вектора, системы уравнений, метод наименьших квадратов, SVD и собственные числа.
---

Обычная звёздочка `*` перемножает **поэлементно**. Матричное произведение — `@`. Смысл операций — в уроках [Скалярное произведение и нейрон](#/l/ai-dot) и [Матрицы и слой нейросети](#/l/ai-matrices).

## np.dot, np.matmul, np.outer — произведения {#dot}

```python norun
a @ b
np.outer(a, b)
```

- вектор `@` вектор — число (скалярное произведение);
- матрица `@` вектор — вектор; матрица `@` матрица — матрица. Последняя длина слева должна совпасть с предпоследней справа: `(2, 3) @ (3, 4)` → `(2, 4)`;
- `np.matmul` — то же, что `@`; `np.dot` для матриц даёт то же самое, но для трёх осей ведёт себя иначе, поэтому пишите `@`;
- `np.outer` — таблица всех попарных произведений.

```python
import numpy as np

a, b = np.array([1, 2, 3], dtype=np.int64), np.array([10, 0, 1], dtype=np.int64)
print(a @ b, a * b)
m = np.arange(6, dtype=np.int64).reshape(2, 3)
print(m @ a, (m @ np.ones((3, 4))).shape)
print(np.outer([1, 2], [1, 10, 100]))
```

## np.einsum — произведение по записи с индексами {#einsum}

```python norun
np.einsum("ij,jk->ik", a, b)
```

У каждой оси — буква. Буква, которой нет справа от стрелки, суммируется. Заменяет цепочки `transpose` и `@`: `"ij->ji"` — транспонирование, `"ij,ij->i"` — скалярные произведения строк, `"bij,bjk->bik"` — пачка матриц.

```python
import numpy as np

a = np.array([[1, 2], [3, 4]], dtype=np.int64)
b = np.array([[1, 0], [2, 1]], dtype=np.int64)
print(np.einsum("ij,ij->i", a, b))              # row by row
print(np.array_equal(np.einsum("ij,jk->ik", a, b), a @ b))
```

## np.linalg.norm — длина вектора {#norm}

```python norun
np.linalg.norm(x, ord=None, axis=None, keepdims=False)
```

Без `ord` — обычная длина, корень из суммы квадратов. `ord=1` — сумма модулей. Для таблицы векторов обязательно укажите `axis=1`, иначе получится одно число на всю таблицу. Деление на норму даёт вектор длины 1.

```python
import numpy as np

points = np.array([[3.0, 4.0], [0.0, 2.0]])
length = np.linalg.norm(points, axis=1, keepdims=True)
print(length.ravel(), np.linalg.norm(points).round(3))
print(points / length)
```

## np.linalg.solve, np.linalg.inv, np.linalg.det, np.linalg.matrix_rank — система уравнений {#solve}

```python norun
x = np.linalg.solve(a, b)        # a @ x == b
```

Чтобы решить `a @ x = b`, вызывайте `solve`, а не `inv(a) @ b`: это быстрее и точнее. Если решения нет или их много (матрица **вырожденная**), на компьютере будет `LinAlgError: Singular matrix`. Почти вырожденная матрица ошибки не даёт, а ответ получится ненадёжным: проверьте ранг — `np.linalg.matrix_rank(a)` должен равняться числу неизвестных.

> [!NOTE]
> На этой странице, в браузере, исключения не будет: вырожденная система вернёт `nan`. Поэтому пример проверяет ранг, а не ловит ошибку.

```python
import numpy as np

a = np.array([[2.0, 1.0], [1.0, 3.0]])
b = np.array([5.0, 10.0])
x = np.linalg.solve(a, b)
print(x.round(6), np.allclose(a @ x, b), round(float(np.linalg.det(a)), 6))
bad = np.array([[1.0, 2.0], [2.0, 4.0]])             # the second row is the first one doubled
print("ranks:", int(np.linalg.matrix_rank(a)), int(np.linalg.matrix_rank(bad)))
```

## np.linalg.lstsq — наименьшие квадраты {#lstsq}

```python norun
solution, residuals, rank, s = np.linalg.lstsq(a, b)
```

Уравнений больше, чем неизвестных, и точно все не выполнить: находит `x`, при котором сумма квадратов ошибок наименьшая. Так проводят прямую через точки: столбцы `a` — `x` и единицы.

```python
import numpy as np

x = np.array([0.0, 1.0, 2.0, 3.0])
y = np.array([1.1, 2.9, 5.2, 6.8])
a = np.column_stack([x, np.ones(4)])
slope, shift = np.linalg.lstsq(a, y)[0]
print(f"y = {slope:.2f} * x + {shift:.2f}")
```

## np.linalg.svd — сингулярное разложение {#svd}

```python norun
U, s, Vt = np.linalg.svd(a, full_matrices=True)
```

`a = U @ diag(s) @ Vt`; числа `s` идут по убыванию. Для «высоких» таблиц указывайте `full_matrices=False`, иначе `U` займёт `n × n`. Строки `Vt` — главные направления данных (после вычитания среднего): это PCA из урока [Дефекты без примеров брака](#/l/ai-ind-anomaly).

Знак каждой пары столбцов `U` и строк `Vt` произволен, поэтому сами направления не печатают и не сравнивают напрямую.

```python
import numpy as np

a = np.array([[2.0, 0.0], [0.0, 1.0], [2.0, 1.0]])
U, s, Vt = np.linalg.svd(a, full_matrices=False)
print(U.shape, s.round(3), Vt.shape)
print(np.allclose(U @ np.diag(s) @ Vt, a))
```

## np.linalg.eigh, np.linalg.eig — собственные числа {#eig}

```python norun
values, vectors = np.linalg.eigh(a)
```

Для **симметричных** матриц берите `eigh`: числа вещественные и по возрастанию. `eig` — для любых, порядок не определён, ответы бывают комплексными. Собственные векторы — **столбцы** `vectors[:, i]`.

```python
import numpy as np

a = np.array([[2.0, 1.0], [1.0, 2.0]])
values, vectors = np.linalg.eigh(a)
print(values.round(6))
v = vectors[:, 1]
print(np.allclose(a @ v, values[1] * v))
```
