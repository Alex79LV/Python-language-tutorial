---
id: ai-vectors
title: Векторы
summary: Объект как набор чисел-признаков; сложение векторов и умножение на число; длина вектора и расстояние между объектами; нормализация.
---

## Объект — это набор чисел

Машинное обучение работает с числами. Любой объект — квартиру, цветок, картинку — описывают набором **признаков**: площадь и этаж, длина и ширина лепестка, яркости пикселей. Упорядоченный набор чисел называется **вектором**. В NumPy вектор — это одномерный массив.

```python
import numpy as np

flat = np.array([54.0, 2.0, 5.0])          # area, rooms, floor
pixel = np.array([200.0, 120.0, 40.0])     # red, green, blue
print(flat, flat.shape)
print(pixel, pixel.shape)
```

Число элементов — **размерность** вектора. Вектор из двух чисел удобно представить стрелкой на плоскости из начала координат в точку `(x, y)`; из трёх — в пространстве. Векторы признаков бывают длиной в тысячи чисел (картинка 28×28 — это вектор из 784 яркостей). Нарисовать такое нельзя, но всё, что мы делаем с короткими векторами, работает так же.

## Сложение и умножение на число

Векторы одной длины складывают поэлементно, а на число умножают каждый элемент — это та самая поэлементная арифметика NumPy:

```python
import numpy as np
import matplotlib.pyplot as plt

a = np.array([2.0, 1.0])
b = np.array([1.0, 3.0])
print("a + b =", a + b)
print("2 * a =", 2 * a)
print("b - a =", b - a)

# draw the vectors as arrows from the origin
for v, name, color in ((a, "a", "tab:blue"), (b, "b", "tab:orange"), (a + b, "a + b", "tab:green")):
    plt.arrow(0, 0, v[0], v[1], head_width=0.12, length_includes_head=True, color=color)
    plt.text(v[0] + 0.1, v[1], name)
plt.plot([a[0], a[0] + b[0]], [a[1], a[1] + b[1]], ":", color="gray")   # b moved to the end of a
plt.xlim(-0.5, 4); plt.ylim(-0.5, 4.5); plt.gca().set_aspect("equal"); plt.grid(True)
plt.show()
```

Сумма векторов — это «пройти по `a`, затем по `b`». Разность `b − a` — стрелка из конца `a` в конец `b`.

## Длина вектора

**Длина** (норма) вектора считается по теореме Пифагора: корень из суммы квадратов элементов. Для вектора `(3, 4)` это `√(9 + 16) = 5`.

```python
import numpy as np

v = np.array([3.0, 4.0])
print(np.sqrt(np.sum(v ** 2)))      # by the formula
print(np.linalg.norm(v))            # the same, a ready-made function
print(np.linalg.norm(np.array([1.0, 2.0, 2.0])))
```

## Расстояние между объектами

Расстояние между двумя точками — длина их разности: `‖a − b‖`. Так машинное обучение решает, какие объекты **похожи**: чем меньше расстояние между векторами признаков, тем больше сходство. На этом построен метод ближайших соседей (часть 6): новый объект относят к тому классу, что и самый похожий из известных.

```python
import numpy as np

# small flowers: petal length and width, cm
known = np.array([[1.4, 0.2],    # setosa
                  [4.5, 1.5],    # versicolor
                  [6.0, 2.5]])   # virginica
names = ["setosa", "versicolor", "virginica"]
new = np.array([4.8, 1.6])

distances = np.linalg.norm(known - new, axis=1)    # broadcasting: new is subtracted from every row
print(distances.round(3))
print("most similar:", names[distances.argmin()])
```

`known - new` вычитает новый вектор из каждой строки таблицы (broadcasting из части 1), а `axis=1` считает длину каждой строки.

## Нормализация

Иногда важно только **направление** вектора, а не длина. Разделив вектор на его длину, получают **единичный** вектор той же направленности — длины 1:

```python
import numpy as np

v = np.array([3.0, 4.0])
unit = v / np.linalg.norm(v)
print(unit, np.linalg.norm(unit))
```

> [!NOTE]
> «Нормализацией» называют и другое: приведение **признаков** (столбцов таблицы) к общему масштабу — как стандартизация в уроке [Broadcasting](#/l/ai-broadcasting). Там важен масштаб каждого признака, здесь — длина каждого вектора.

```quiz
? Как называется упорядоченный набор чисел, описывающий объект?
+ вектор
- матрица
- скаляр
> Вектор признаков; в NumPy — одномерный массив.

? Какая длина у вектора `(6, 8)`?
= 10
= 10.0
> √(36 + 64) = √100 = 10.

? Что означает маленькое расстояние между векторами признаков двух объектов?
+ объекты похожи
- объекты одинаковые по размеру
- векторы перпендикулярны
> Близкие точки — похожие объекты; на этом построен метод ближайших соседей.

? Что даёт `v / np.linalg.norm(v)`?
- вектор длины 0
+ вектор длины 1 того же направления
- вектор противоположного направления
> Единичный вектор: важно только направление.
```

## Практика

````task
id: ai-ex-2-nearest
title: Ближайшая точка
---
В первой строке ввода — число известных точек `n`, далее `n` строк: имя и координаты точки (размерность любая, у всех одинаковая). Последняя строка — координаты новой точки. Напечатайте имя ближайшей к ней точки и расстояние до неё, округлённое до 3 знаков: `name distance`. Если ближайших несколько — первую по порядку.

Расстояния считайте без цикла по точкам: одним выражением над массивом.
---starter
import numpy as np

n = int(input())
names = []
rows = []
for _ in range(n):
    name, *coords = input().split()
    names.append(name)
    rows.append(coords)
points = np.array(rows, dtype=np.float64)
new = np.array(input().split(), dtype=np.float64)
---solution
import numpy as np

n = int(input())
names = []
rows = []
for _ in range(n):
    name, *coords = input().split()
    names.append(name)
    rows.append(coords)
points = np.array(rows, dtype=np.float64)
new = np.array(input().split(), dtype=np.float64)
distances = np.linalg.norm(points - new, axis=1)
best = distances.argmin()
print(names[best], round(float(distances[best]), 3))
---tests
stdin: 3\nsetosa 1.4 0.2\nversicolor 4.5 1.5\nvirginica 6.0 2.5\n4.8 1.6
stdout:
versicolor 0.316
===
stdin: 2\nhome 0 0 0\nwork 3 4 12\n1 2 2
stdout:
home 3.0
---rules
forbid /\bfor\b(?![^\n]*range\(n\))/ Compute all distances at once, without a loop over the points.
---hint
`points - new` вычитает новую точку из каждой строки; `np.linalg.norm(…, axis=1)` — длина каждой строки; `argmin()` — номер наименьшей.
````

````task
id: ai-ex-2-unit
title: Единичный вектор
---
В строке ввода — координаты ненулевого вектора. Напечатайте две строки:

1. `length L` — длину вектора, округлённую до 4 знаков;
2. единичный вектор того же направления, округлённый до 4 знаков (`.round(4)`).
---starter
import numpy as np

v = np.array(input().split(), dtype=np.float64)
---solution
import numpy as np

v = np.array(input().split(), dtype=np.float64)
length = np.linalg.norm(v)
print("length", round(float(length), 4))
print((v / length).round(4))
---tests
stdin: 3 4
stdout:
length 5.0
[0.6 0.8]
===
stdin: 1 2 2
stdout:
length 3.0
[0.3333 0.6667 0.6667]
===
stdin: -5 0 0 0
stdout:
length 5.0
[-1.  0.  0.  0.]
---hint
`np.linalg.norm(v)` — длина; разделите вектор на неё.
````
