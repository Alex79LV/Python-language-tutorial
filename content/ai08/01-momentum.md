---
id: ai-momentum
title: Градиентный спуск с импульсом
summary: Почему обычный спуск медлит в «оврагах»; импульс как скользящая сумма градиентов; сравнение числа шагов; путь на рисунке.
---

## Овраг

В части 7 веса менялись простым правилом `w ← w − η·∇L`. Оно работает, но медленно там, где поверхность потерь — **овраг**: по одному направлению крутая, по другому пологая. У реальных сетей таких направлений много.

Возьмём модельный овраг `f(x, y) = ½(x² + 100·y²)`: вдоль `y` он в 100 раз круче, чем вдоль `x`. Минимум — в нуле. Шаг ограничен крутым направлением: если `η > 2 / 100 = 0,02`, спуск по `y` начинает раскачиваться всё сильнее и улетает. А с таким маленьким шагом пологое направление `x` проходится очень долго.

```python
import numpy as np

A = np.array([1.0, 100.0])                  # f(x, y) = 0.5 * (x² + 100·y²)


def grad(p):
    return A * p


def gd_steps(lr, limit=3000):
    p = np.array([-4.0, 1.0])
    for step in range(1, limit + 1):
        p = p - lr * grad(p)
        f = 0.5 * float((A * p ** 2).sum())
        if f < 1e-6:
            return step
        if f > 1e6:
            return "diverged"
    return "not reached"


for lr in (0.005, 0.01, 0.019, 0.021):
    print(f"lr {lr}: steps to the minimum {gd_steps(lr)}")
```

Даже при лучшем шаге — сотни итераций, а чуть больше 0,02 — и спуск разлетается.

## Импульс

Идея **импульса** (*momentum*; Поляк, 1964): катить по поверхности тяжёлый шар, а не делать шаги «пешком». Шар копит скорость `v` — скользящую сумму прошлых градиентов:

```
v ← β·v + ∇L
w ← w − η·v
```

`β` (обычно 0,9) — «трение»: какая доля прошлой скорости сохраняется. Там, где градиенты от шага к шагу **сохраняют** направление (вдоль оврага), они складываются, и шар разгоняется. Там, где **меняют знак** (поперёк оврага), они гасят друг друга, и раскачка затухает.

```python
import numpy as np

A = np.array([1.0, 100.0])


def momentum_steps(lr, beta=0.9, limit=3000):
    p, v = np.array([-4.0, 1.0]), np.zeros(2)
    for step in range(1, limit + 1):
        v = beta * v + A * p
        p = p - lr * v
        if 0.5 * float((A * p ** 2).sum()) < 1e-6:
            return step
    return "not reached"


for lr in (0.005, 0.01, 0.02, 0.03):
    print(f"lr {lr}: momentum needs {momentum_steps(lr)} steps")
print("beta 0 is plain descent:", momentum_steps(0.01, beta=0.0))
```

Импульс доходит до минимума в 2,5–10 раз быстрее и работает даже с шагом 0,03, при котором обычный спуск разлетается. При `β = 0` получается обычный спуск — та же формула.

## Как это выглядит

```python
import numpy as np
import matplotlib.pyplot as plt

A = np.array([1.0, 100.0])


def path(lr, beta, steps=60):
    p, v, points = np.array([-4.0, 1.0]), np.zeros(2), []
    for _ in range(steps):
        points.append(p.copy())
        v = beta * v + A * p
        p = p - lr * v
    return np.array(points)


xx, yy = np.meshgrid(np.linspace(-4.5, 1, 200), np.linspace(-1.3, 1.3, 200))
fig, axes = plt.subplots(1, 2, figsize=(12, 3.4))
for ax, (lr, beta, title) in zip(axes, ((0.019, 0.0, "plain descent, lr 0.019"),
                                         (0.01, 0.9, "momentum 0.9, lr 0.01"))):
    ax.contour(xx, yy, 0.5 * (xx ** 2 + 100 * yy ** 2), levels=[0.1, 1, 4, 10, 30, 60], colors="gray")
    pts = path(lr, beta)
    ax.plot(pts[:, 0], pts[:, 1], "o-", markersize=3, color="tab:red")
    ax.set_title(f"{title}: after 60 steps x = {pts[-1, 0]:.2f}")
plt.show()
```

Обычный спуск быстро гасит `y`, а потом еле ползёт вдоль оврага к нулю. Шар с импульсом сначала мечется поперёк, но набирает скорость вдоль и быстрее добегает до минимума. В нейросетях SGD с импульсом 0,9 — до сих пор один из двух самых частых оптимизаторов; второй — Adam (следующий урок).

```quiz
? Почему обычный градиентный спуск медленный в овраге?
+ шаг ограничен крутым направлением, а по пологому с таким шагом идти долго
- градиент в овраге равен нулю
- овраг не имеет минимума
> Большой шаг разгоняет раскачку поперёк оврага.

? Что хранит переменная скорости `v` в методе импульса?
+ скользящую сумму прошлых градиентов
- лучшие найденные веса
- скорость обучения
> v ← β·v + ∇L.

? Что получится при β = 0?
+ обычный градиентный спуск
- спуск остановится
- шаг станет бесконечным
> Скорость тогда равна текущему градиенту.

? Почему импульс гасит раскачку поперёк оврага?
+ поперёк градиенты меняют знак и в сумме гасят друг друга
- импульс уменьшает скорость обучения
- импульс игнорирует крутые направления
> А вдоль оврага градиенты одного знака складываются.
```

## Практика

````task
id: ai-ex-8-momentum-trace
title: Шаги с импульсом
---
Функция одной переменной `f(w) = a·w²`, её градиент `2·a·w`. В строке ввода — `a w0 lr beta steps`. Сделайте `steps` шагов метода импульса (`v` начинается с 0: `v ← beta·v + grad`, `w ← w − lr·v`) и после каждого шага печатайте `step k: v V w W` (4 знака, с `+ 0.0`).
---starter
a, w, lr, beta, steps = input().split()
a, w, lr, beta, steps = float(a), float(w), float(lr), float(beta), int(steps)
---solution
a, w, lr, beta, steps = input().split()
a, w, lr, beta, steps = float(a), float(w), float(lr), float(beta), int(steps)
v = 0.0
for k in range(1, steps + 1):
    v = beta * v + 2 * a * w
    w = w - lr * v
    print(f"step {k}: v {round(v, 4) + 0.0} w {round(w, 4) + 0.0}")
---tests
stdin: 1 5 0.1 0.9 4
stdout:
step 1: v 10.0 w 4.0
step 2: v 17.0 w 2.3
step 3: v 19.9 w 0.31
step 4: v 18.53 w -1.543
===
stdin: 2 -1 0.1 0 3
stdout:
step 1: v -4.0 w -0.6
step 2: v -2.4 w -0.36
step 3: v -1.44 w -0.216
---hint
Порядок важен: сначала новая скорость, потом шаг по ней.
````

````task
id: ai-ex-8-best-lr
title: Лучший шаг для оврага
---
Овраг `f(x, y) = ½(x² + k·y²)` с началом в `(−4, 1)`. В строке ввода — `k`, `beta` и затем несколько скоростей обучения. Для каждой скорости запустите метод импульса (`v = 0`; шаг: `v ← beta·v + ∇f`, `p ← p − lr·v`, где `∇f = (x, k·y)`) и посчитайте шаги до `f < 1e-6` (не больше 5000; если `f > 1e6` — разлёт). Печатайте `lr steps` или `lr diverged` / `lr not reached`. Последней строкой — `best lr` (наименьшее число шагов, при равенстве — первая).
---starter
import numpy as np

k, beta, *rates = map(float, input().split())
---solution
import numpy as np

k, beta, *rates = map(float, input().split())
A = np.array([1.0, k])
best = None
for lr in rates:
    p, v, result = np.array([-4.0, 1.0]), np.zeros(2), "not reached"
    for step in range(1, 5001):
        v = beta * v + A * p
        p = p - lr * v
        f = 0.5 * float((A * p ** 2).sum())
        if f < 1e-6:
            result = step
            break
        if f > 1e6:
            result = "diverged"
            break
    print(lr, result)
    if isinstance(result, int) and (best is None or result < best[1]):
        best = (lr, result)
print("best", best[0] if best else "none")
---tests
stdin: 100 0.9 0.005 0.02 0.04
stdout:
0.005 159
0.02 157
0.04 diverged
best 0.02
===
stdin: 100 0 0.005 0.019 0.025
stdout:
0.005 1586
0.019 415
0.025 diverged
best 0.019
---hint
Это обычный код урока с циклом по скоростям; при `beta = 0` — обычный спуск.
````
