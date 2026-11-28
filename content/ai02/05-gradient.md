---
id: ai-gradient
title: Градиент и градиентный спуск
summary: Частные производные, градиент как направление быстрейшего роста; спуск по функции двух переменных; подбор прямой по точкам — первая обученная модель.
---

## Несколько параметров — несколько производных

У нейросети много параметров. Ошибка зависит от всех сразу: `L(w₁, w₂, …)`. **Частная производная** `∂L/∂wᵢ` показывает, как меняется ошибка, если чуть изменить только `wᵢ`, а остальные оставить. Вектор из всех частных производных называется **градиентом** `∇L`.

Градиент смотрит в сторону **быстрейшего роста** функции. Значит, чтобы уменьшать ошибку быстрее всего, надо идти **против** градиента:

`w ← w − lr · ∇L(w)`

Это и есть **градиентный спуск** — алгоритм, которым учат почти все нейросети.

## Численный градиент

Каждую частную производную можно посчитать численно, как в прошлом уроке, сдвигая одну координату:

```python
import numpy as np

def f(p):
    x, y = p
    return x ** 2 + 3 * y ** 2          # a "bowl" with its bottom at (0, 0)

def gradient(func, p, h=1e-5):
    g = np.zeros_like(p)
    for i in range(len(p)):
        step = np.zeros_like(p)
        step[i] = h
        g[i] = (func(p + step) - func(p - step)) / (2 * h)
    return g

p = np.array([1.0, 2.0])
print(gradient(f, p).round(4))           # exact: (2x, 6y) = (2, 12)
```

Численный градиент нужен в каждом шаге один раз на каждый параметр — для миллиона весов это миллион вычислений сети. Поэтому сети считают градиент **аналитически** — методом обратного распространения ошибки (часть 7), а численный используют для проверки.

## Спуск по поверхности

Спустимся по «чаше» `f(x, y) = x² + 3y²` из точки `(2.5, 1.5)` и нарисуем путь на карте уровней (линии одинаковой высоты):

```python
import numpy as np
import matplotlib.pyplot as plt

def f(x, y):
    return x ** 2 + 3 * y ** 2

def grad(p):
    return np.array([2 * p[0], 6 * p[1]])

p, lr = np.array([2.5, 1.5]), 0.1
path = [p.copy()]
for _ in range(25):
    p = p - lr * grad(p)
    path.append(p.copy())
path = np.array(path)
print("end:", path[-1].round(4), "f =", round(float(f(*path[-1])), 6))

xs, ys = np.meshgrid(np.linspace(-3, 3, 100), np.linspace(-2, 2, 100))
plt.contour(xs, ys, f(xs, ys), levels=15)
plt.plot(path[:, 0], path[:, 1], "o-", color="red", markersize=3)
plt.gca().set_aspect("equal"); plt.title("gradient descent")
plt.show()
```

Путь идёт поперёк линий уровня — градиент перпендикулярен им. По оси `y` чаша круче, поэтому сначала быстро уходит `y`, а потом медленно доходит `x`.

## Первая обученная модель: прямая по точкам

Даны точки `(x, y)`, примерно лежащие на прямой. Найдём прямую `y = w·x + b`, ближе всего проходящую к ним. Ошибку измерим **средним квадратом отклонений** (*MSE*):

`L(w, b) = среднее((w·x + b − y)²)`

Её частные производные (по правилам из прошлого урока):

`∂L/∂w = среднее(2·(w·x + b − y)·x)`, `∂L/∂b = среднее(2·(w·x + b − y))`

```python
import numpy as np
import matplotlib.pyplot as plt

rng = np.random.default_rng(0)
x = np.linspace(0, 10, 30)
y = 2.0 * x + 1.0 + rng.normal(0, 1.5, size=x.size)    # a line plus noise

w, b, lr = 0.0, 0.0, 0.01
for epoch in range(2000):
    error = w * x + b - y
    w -= lr * np.mean(2 * error * x)
    b -= lr * np.mean(2 * error)
    if epoch in (0, 10, 100, 1999):
        print(f"epoch {epoch:4}: w = {w:.3f}, b = {b:.3f}, loss = {np.mean(error ** 2):.3f}")

plt.scatter(x, y, s=12, label="data")
plt.plot(x, w * x + b, color="red", label=f"y = {w:.2f}x + {b:.2f}")
plt.legend(); plt.grid(True)
plt.show()
```

Модель нашла `w ≈ 2`, `b ≈ 1` — ту самую прямую, из которой сделаны данные, хотя видела только зашумлённые точки. Это **линейная регрессия**, обученная градиентным спуском. Нейросеть — то же самое, только вместо `w·x + b` стоит цепочка слоёв.

```quiz
? Куда направлен градиент функции?
+ в сторону быстрейшего роста функции
- в сторону минимума
- вдоль линии уровня
> Поэтому спуск идёт против градиента: `w − lr·∇L`.

? Чему равен градиент `f(x, y) = x² + 3y²` в точке (1, 2)?
- (1, 2)
+ (2, 12)
- (2, 6)
> ∂f/∂x = 2x = 2, ∂f/∂y = 6y = 12.

? Почему нейросети не считают градиент численно?
+ это слишком дорого: нужно отдельное вычисление на каждый параметр
- численный градиент всегда неверен
- у нейросети нет производных
> Для миллиона весов — миллион прогонов сети. Обратное распространение считает все производные за один проход назад.

? Что такое MSE?
+ средний квадрат отклонений предсказаний от правильных ответов
- максимальная ошибка
- число неправильных ответов
> Mean squared error — частая функция потерь для регрессии.
```

## Практика

````task
id: ai-ex-2-descent-2d
title: Спуск по чаше
---
Функция `f(x, y) = a·(x − 1)² + (y + 2)²`, её градиент — `(2a·(x − 1), 2·(y + 2))`. В строке ввода — `a`, начальная точка `x y`, скорость обучения `lr` и число шагов. Сделайте градиентный спуск и напечатайте конечную точку и значение функции в ней, всё с 4 знаками: `x y f`. Точку храните в массиве NumPy.
---starter
import numpy as np

a, x0, y0, lr, steps = input().split()
a, lr, steps = float(a), float(lr), int(steps)
p = np.array([float(x0), float(y0)])
---solution
import numpy as np

a, x0, y0, lr, steps = input().split()
a, lr, steps = float(a), float(lr), int(steps)
p = np.array([float(x0), float(y0)])
for _ in range(steps):
    g = np.array([2 * a * (p[0] - 1), 2 * (p[1] + 2)])
    p = p - lr * g
value = a * (p[0] - 1) ** 2 + (p[1] + 2) ** 2
print(round(float(p[0]), 4), round(float(p[1]), 4), round(float(value), 4))
---tests
stdin: 1 0 0 0.1 50
stdout:
1.0 -2.0 0.0
===
stdin: 5 3 3 0.05 20
stdout:
1.0 -1.3921 0.3695
---hint
Градиент пересчитывайте на каждом шаге в текущей точке; шаг — `p = p - lr * g`.
````

````task
id: ai-ex-2-fit-line
title: Прямая по точкам
---
Обучите модель `y = w·x + b` градиентным спуском по MSE. В первой строке ввода — скорость обучения и число эпох, во второй — значения `x`, в третьей — значения `y`. Начните с `w = b = 0`. Напечатайте `w`, `b` и итоговую ошибку MSE, всё с 3 знаками: `w b loss`. Производные — как в уроке; все вычисления над массивами, без цикла по точкам.
---starter
import numpy as np

lr, epochs = input().split()
lr, epochs = float(lr), int(epochs)
x = np.array(input().split(), dtype=np.float64)
y = np.array(input().split(), dtype=np.float64)
w, b = 0.0, 0.0
---solution
import numpy as np

lr, epochs = input().split()
lr, epochs = float(lr), int(epochs)
x = np.array(input().split(), dtype=np.float64)
y = np.array(input().split(), dtype=np.float64)
w, b = 0.0, 0.0
for _ in range(epochs):
    error = w * x + b - y
    w -= lr * np.mean(2 * error * x)
    b -= lr * np.mean(2 * error)
loss = np.mean((w * x + b - y) ** 2)
print(round(float(w), 3), round(float(b), 3), round(float(loss), 3))
---tests
stdin: 0.05 2000\n0 1 2 3 4\n1 3 5 7 9
stdout:
2.0 1.0 0.0
===
stdin: 0.02 3000\n1 2 3 4 5 6\n2.1 3.9 6.2 7.8 10.1 12.0
stdout:
1.991 0.047 0.018
---rules
forbid /for \w+ in (x|zip)/ Use array operations instead of a loop over the points.
---hint
Ошибка `error = w * x + b - y` — массив; производные — `np.mean(2 * error * x)` и `np.mean(2 * error)`.
````
