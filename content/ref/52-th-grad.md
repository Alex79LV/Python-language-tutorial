---
id: th-grad
title: Градиенты
branch: ml
group: PyTorch
track: ai
summary: Как PyTorch считает производные, когда это выключать, почему градиенты копятся и как их ограничить.
---

Если у тензора `requires_grad=True`, PyTorch запоминает все действия с ним. Вызов `backward()` проходит их назад и кладёт производные в `.grad`. У параметров слоёв `requires_grad` включён сам.

## loss.backward, a.grad, a.requires_grad_ — производная {#backward}

```python norun
x = torch.tensor(3.0, requires_grad=True)
loss.backward()
x.grad
```

`backward()` вызывают у **одного числа**: сначала `mean()` или `sum()`. Второй раз по тому же вычислению нельзя — его память освобождена.

```python local
import torch

x = torch.tensor(3.0, requires_grad=True)
y = x ** 2 + 2 * x
y.backward()
print("dy/dx at 3:", x.grad.item())          # 2x + 2
try:
    (torch.ones(2, requires_grad=True) * 2).backward()
except RuntimeError as error:
    print("RuntimeError:", str(error))
```

## optimizer.zero_grad — градиенты копятся {#zero}

```python norun
optimizer.zero_grad()      # before every backward
```

`backward()` **прибавляет** к `.grad`, а не заменяет. Забытый `zero_grad()` — обучение, которое расходится без сообщений об ошибке. Иногда это нужно нарочно: несколько маленьких пачек вместо одной большой, которая не входит в память, — тогда ошибку делят на их число.

```python local
import torch

w = torch.tensor(1.0, requires_grad=True)
for step in range(3):
    (5 * w).backward()
    print("step", step, "grad", w.grad.item())
w.grad = None
(5 * w).backward()
print("after the reset:", w.grad.item())
```

## torch.no_grad, torch.inference_mode, a.detach — без градиентов {#nograd}

```python norun
with torch.inference_mode():
    answer = model(x)
```

При проверке и работе модели история вычислений не нужна: без неё меньше памяти и быстрее. `inference_mode` чуть быстрее, но его результат нельзя потом использовать в обучении. `detach()` отрывает один тензор. Складывая ошибки для отчёта, берите `loss.item()`: сумма самих `loss` держит в памяти всю историю.

`no_grad` **не** выключает `Dropout` — это делает [`model.eval()`](#/ref/th-train/eval).

```python local
import torch

layer = torch.nn.Linear(2, 1)
x = torch.ones(1, 2)
print(layer(x).requires_grad)
with torch.no_grad():
    print(layer(x).requires_grad)
print(layer(x).detach().requires_grad)
```

## p.requires_grad = False — заморозить слои {#freeze}

```python norun
for p in model.backbone.parameters():
    p.requires_grad = False
```

Так дообучают готовую сеть: старые слои не меняются, учится только новый последний. Замороженный `BatchNorm` всё равно обновляет свои средние, пока включён `train()`, — переведите его в `eval()`.

```python local
import torch
from torch import nn

model = nn.Sequential(nn.Linear(4, 8), nn.ReLU(), nn.Linear(8, 2))
for p in model[0].parameters():
    p.requires_grad = False
model(torch.ones(1, 4)).sum().backward()
print("frozen:", model[0].weight.grad, " new layer has a gradient:", model[2].weight.grad is not None)
print("trainable:", sum(p.numel() for p in model.parameters() if p.requires_grad))
```

## torch.autograd.grad — производная без .grad {#autograd}

```python norun
(g,) = torch.autograd.grad(y, x)
```

Возвращает производную, ничего не накапливая. Удобно для производной по **входу** (что в снимке повлияло на ответ) и для второй производной (`create_graph=True`).

```python local
import torch

x = torch.tensor(2.0, requires_grad=True)
(first,) = torch.autograd.grad(x ** 3, x, create_graph=True)
(second,) = torch.autograd.grad(first, x)
print(first.item(), second.item(), x.grad)      # 3x^2, 6x
```

## nn.utils.clip_grad_norm_, torch.nn.utils.clip_grad_norm_ — ограничить шаг {#clip}

```python norun
loss.backward()
nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
optimizer.step()
```

Если общая длина градиента больше `max_norm`, все градиенты уменьшаются в одинаковое число раз. Спасает рекуррентные сети и трансформеры от взрыва. Место — между `backward` и `step`. Возвращает длину **до** ограничения: полезно печатать.

```python local
import torch
from torch import nn

w = nn.Parameter(torch.tensor([3.0, 4.0]))
(w ** 2).sum().backward()
before = nn.utils.clip_grad_norm_([w], max_norm=1.0)
print("before:", before.item(), " after:", round(w.grad.norm().item(), 3))
```
