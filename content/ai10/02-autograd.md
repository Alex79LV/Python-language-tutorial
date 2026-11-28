---
id: ai-autograd
title: Автоматические градиенты
summary: requires_grad и граф вычислений; backward и .grad; сверка с ручным обратным проходом из части 7; накопление градиентов и zero_grad; no_grad и detach.
---

## Граф вычислений

Отметим тензор `requires_grad=True` — и PyTorch начнёт записывать, какие операции с ним делаются: строится **граф вычислений**, как в уроке 7.4. Вызов `.backward()` у итогового числа проходит граф назад по цепному правилу и кладёт производные в поле `.grad` каждого отмеченного тензора.

```python local
import torch

x = torch.tensor(2.0, requires_grad=True)
y = x ** 3 + 2 * x                 # y = x³ + 2x
y.backward()                       # dy/dx = 3x² + 2 = 14 at x = 2
print("y =", y.item(), " dy/dx =", x.grad.item())
print("y remembers how it was made:", y.grad_fn.name())
```

Это тот же нейрон из урока 7.4 — с сигмоидой и квадратом ошибки. Там мы перемножали производные вручную; здесь пишем только прямой проход:

```python local
import torch

x = torch.tensor(2.0)
w = torch.tensor(0.5, requires_grad=True)
b = torch.tensor(-0.3, requires_grad=True)
y = 1.0

a = torch.sigmoid(w * x + b)
loss = (a - y) ** 2
loss.backward()
print(f"loss = {loss.item():.4f}")
print(f"dL/dw = {w.grad.item():.4f}, dL/db = {b.grad.item():.4f}")   # lesson 7.4: -0.2943, -0.1471
```

Числа совпали с уроком 7.4. А для двухслойной сети с softmax, где мы выписывали таблицу формул, — тоже одна строка `loss.backward()`:

```python local
import numpy as np
import torch

rng = np.random.default_rng(0)
X = torch.tensor(rng.normal(size=(6, 4)), dtype=torch.float32)
labels = torch.tensor([0, 2, 1, 2, 0, 1])
W1 = torch.tensor(rng.normal(0, 0.5, (4, 5)), dtype=torch.float32, requires_grad=True)
W2 = torch.tensor(rng.normal(0, 0.5, (5, 3)), dtype=torch.float32, requires_grad=True)

logits = torch.relu(X @ W1) @ W2
loss = torch.nn.functional.cross_entropy(logits, labels)      # softmax + cross-entropy, averaged
loss.backward()

# the hand-written formulas of lesson 7.4, for comparison
with torch.no_grad():
    h_pre = X @ W1
    h = torch.relu(h_pre)
    p = torch.softmax(h @ W2, dim=1)
    dz = (p - torch.eye(3)[labels]) / len(labels)
    dW2 = h.T @ dz
    dh = (dz @ W2.T) * (h_pre > 0)
    dW1 = X.T @ dh
print("loss:", round(loss.item(), 4))
print("dW1 matches the formulas:", torch.allclose(W1.grad, dW1, atol=1e-6))
print("dW2 matches the formulas:", torch.allclose(W2.grad, dW2, atol=1e-6))
```

`F.cross_entropy` принимает **логиты** — выходы последнего слоя до softmax — и сам делает устойчивый softmax и кросс-энтропию (урок 7.3). Отдельный softmax перед ней ставить нельзя: он применится дважды.

## Градиенты накапливаются

`.backward()` не заменяет `.grad`, а **прибавляет** к нему. Это удобно, когда градиент собирают из нескольких частей, но в обычном цикле обучения его обязательно обнулять перед каждым шагом:

```python local
import torch

w = torch.tensor(1.0, requires_grad=True)
for step in range(3):
    loss = (3 * w) ** 2            # d/dw = 18w = 18
    loss.backward()
    print(f"after backward {step + 1}: w.grad = {w.grad.item()}")
w.grad.zero_()
print("after zero_():", w.grad.item())
```

Забытое обнуление — одна из самых частых ошибок в PyTorch: сеть учится, но странно, потому что каждый шаг делается по сумме всех прошлых градиентов.

## Когда граф не нужен

- `with torch.no_grad():` — внутри блока операции не записываются. Так делают **шаг** по весам (менять веса — не часть вычисления потери) и **предсказание**: быстрее и меньше памяти.
- `.detach()` — тот же тензор, но «отрезанный» от графа.

```python local
import torch

w = torch.tensor([1.0, -2.0], requires_grad=True)
x = torch.tensor([3.0, 1.0])
for step in range(3):
    loss = ((w * x).sum() - 4) ** 2
    loss.backward()
    with torch.no_grad():
        w -= 0.02 * w.grad          # a hand-made gradient step
    w.grad.zero_()
    print(f"step {step + 1}: loss {loss.item():.4f}, w = {[round(v, 4) for v in w.detach().tolist()]}")
```

Это и есть градиентный спуск из урока 2.5 — только производные посчитал PyTorch. В следующих уроках и шаг заберёт на себя оптимизатор.

```quiz
? Что делает `loss.backward()`?
+ вычисляет производные loss по всем тензорам с requires_grad=True и прибавляет их к .grad
- обучает сеть
- обнуляет градиенты
> Шаг по весам делает оптимизатор или код в no_grad.

? Что будет, если не обнулять градиенты между шагами?
+ градиенты сложатся с прошлыми, и шаги будут неверными
- PyTorch выдаст ошибку
- ничего
> backward прибавляет к .grad, а не заменяет.

? Что принимает `F.cross_entropy` первым аргументом?
+ логиты — выходы последнего слоя до softmax
- вероятности после softmax
- one-hot метки
> Softmax она делает сама, устойчивым способом.

? Зачем шаг по весам делают внутри `torch.no_grad()`?
+ изменение весов — не часть вычисления потери, его не нужно записывать в граф
- без этого веса не изменятся
- так шаг будет больше
> Иначе PyTorch попытался бы считать производную и от шага.
```

## Практика

````task
id: ai-ex-10-derivative
title: Производная автоматически
local: yes
---
В первой строке ввода — коэффициенты многочлена `c0 c1 … cn` (`f(x) = c0 + c1·x + … + cn·xⁿ`), во второй — точки `x` через пробел. Для каждой точки посчитайте `f(x)` и `f'(x)` с помощью autograd (тензор `float64` с `requires_grad=True`) и напечатайте `x f df` (4 знака, `+ 0.0`).
---starter
import torch

coeffs = [float(v) for v in input().split()]
points = [float(v) for v in input().split()]
---solution
import torch

coeffs = [float(v) for v in input().split()]
points = [float(v) for v in input().split()]
for value in points:
    x = torch.tensor(value, dtype=torch.float64, requires_grad=True)
    f = sum(c * x ** k for k, c in enumerate(coeffs))
    f.backward()
    print(value, round(f.item(), 4) + 0.0, round(x.grad.item(), 4) + 0.0)
---tests
stdin: 0 2 0 1\n0 1 -2
stdout:
0.0 0.0 2.0
1.0 3.0 5.0
-2.0 -12.0 14.0
===
stdin: 1 -1\n5
stdout:
5.0 -4.0 -1.0
---hint
Для каждой точки нужен новый тензор `x`: иначе градиенты сложатся.
````

````task
id: ai-ex-10-fit-line
title: Прямая по точкам на autograd
local: yes
---
Подберите прямую `y = w·x + b` по точкам градиентным спуском, как в уроке 2.5, но производные пусть считает PyTorch. В первой строке ввода — `steps lr`, во второй — значения `x`, в третьей — `y`. Начните с `w = b = 0` (`float64`), потеря — средний квадрат ошибки. После обучения напечатайте `w W b B loss L` (4 знака, `+ 0.0`).
---starter
import torch

steps, lr = input().split()
steps, lr = int(steps), float(lr)
x = torch.tensor([float(v) for v in input().split()], dtype=torch.float64)
y = torch.tensor([float(v) for v in input().split()], dtype=torch.float64)
---solution
import torch

steps, lr = input().split()
steps, lr = int(steps), float(lr)
x = torch.tensor([float(v) for v in input().split()], dtype=torch.float64)
y = torch.tensor([float(v) for v in input().split()], dtype=torch.float64)
w = torch.zeros((), dtype=torch.float64, requires_grad=True)
b = torch.zeros((), dtype=torch.float64, requires_grad=True)
for _ in range(steps):
    loss = ((w * x + b - y) ** 2).mean()
    loss.backward()
    with torch.no_grad():
        w -= lr * w.grad
        b -= lr * b.grad
    w.grad.zero_()
    b.grad.zero_()
loss = ((w * x + b - y) ** 2).mean()
print("w", round(w.item(), 4) + 0.0, "b", round(b.item(), 4) + 0.0, "loss", round(loss.item(), 4) + 0.0)
---tests
stdin: 2000 0.05\n0 1 2 3 4\n1 3 5 7 9
stdout:
w 2.0 b 1.0 loss 0.0
===
stdin: 500 0.1\n-1 0 1\n2 0 1
stdout:
w -0.5 b 1.0 loss 0.5
---hint
Цикл: потеря → `backward()` → шаг в `torch.no_grad()` → обнулить `.grad` у обоих.
````
