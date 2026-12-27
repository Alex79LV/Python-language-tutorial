---
id: th-tensor
title: Тензоры
branch: ml
group: PyTorch
track: ai
summary: Создание, типы, форма, соединение, выбор элементов, обмен с NumPy, случайные числа и видеокарта.
---

Тензор — массив, который умеет считать на видеокарте и помнить, как он получен. Почти всё называется как в NumPy, только ось — `dim`, а не `axis`. Дробные числа по умолчанию `float32`, целые — `int64`.

Примеры PyTorch выполняет **только локальный Python** (3.14 с пакетом `torch`): нужен запущенный `python server.py`. В браузере и в exe-версии справочника их можно читать, но не запустить.

## torch.tensor, torch.zeros, torch.ones, torch.full, torch.arange, torch.linspace, torch.eye — создать {#create}

```python norun
torch.tensor(data, dtype=None, device=None, requires_grad=False)
torch.zeros(2, 3)
torch.zeros_like(a)         # same shape, dtype and device as a
```

`torch.tensor` всегда копирует. Из целых чисел получится `int64`, а слою нужен `float32` — пишите `1.0` или `dtype=torch.float32`.

```python local
import torch

print(torch.tensor([1, 2]).dtype, torch.tensor([1.0, 2.0]).dtype)
print(torch.zeros(2, 3).shape, torch.full((2,), 7.0), torch.arange(0, 10, 3))
try:
    torch.nn.Linear(2, 1)(torch.tensor([1, 2]))
except RuntimeError as error:
    print("RuntimeError:", str(error)[:45])
```

## a.to, a.float, a.long, a.dtype — тип и устройство {#dtype}

```python norun
a.float()      # float32
a.long()       # int64: class numbers, indexes
a.to(device)   # "cpu" or "cuda"
```

Возвращают новый тензор, исходный не меняется: `a.float()` без присваивания не делает ничего. Признаки сети — `float32`, номера классов для `cross_entropy` — `int64`.

```python local
import torch

a = torch.tensor([1, 2, 250], dtype=torch.uint8)
print((a + 10).tolist(), "overflow in uint8")
print((a.float() / 255).numpy().round(3))
a.float()
print(a.dtype)
```

## a.shape, a.reshape, a.view, a.flatten, torch.flatten — форма {#reshape}

```python norun
a.reshape(-1, 28)            # -1: compute this size
a.flatten(start_dim=1)       # keep the batch axis
```

`view` никогда не копирует и требует, чтобы числа лежали подряд; после `permute` он даёт ошибку. `reshape` работает всегда, копируя при необходимости.

```python local
import torch

a = torch.arange(24.0).reshape(2, 3, 4)
print(a.shape, a.flatten(1).shape, a.reshape(-1, 4).shape)
turned = a.permute(0, 2, 1)
try:
    turned.view(2, 12)
except RuntimeError as error:
    print("view:", str(error)[:33])
print("reshape:", turned.reshape(2, 12).shape)
```

## a.permute, a.transpose, a.unsqueeze, a.squeeze — порядок и число осей {#permute}

```python norun
a.permute(2, 0, 1)     # height, width, channels -> channels, height, width
a.unsqueeze(0)         # add an axis of size 1
a.squeeze(1)           # remove it
```

Снимок OpenCV — `(высота, ширина, каналы)`, слои PyTorch ждут `(пачка, каналы, высота, ширина)`. Менять порядок осей нужно `permute`: `reshape` даст ту же форму, но перемешает числа. `squeeze()` без номера уберёт и ось пачки, если в ней один объект.

```python local
import torch

photo = torch.zeros(480, 640, 3)
batch = photo.permute(2, 0, 1).unsqueeze(0)
print(batch.shape)
a = torch.tensor([[1, 2, 3], [4, 5, 6]])
print("permute:", a.permute(1, 0).tolist())
print("reshape:", a.reshape(3, 2).tolist())
print(torch.zeros(1, 1, 5).squeeze().shape, torch.zeros(1, 1, 5).squeeze(1).shape)
```

## torch.cat, torch.stack, torch.split, torch.chunk — соединить и разрезать {#cat}

```python norun
torch.cat([a, b], dim=0)       # along an existing axis
torch.stack([a, b], dim=0)     # along a new axis
```

Из списка снимков пачку делает `stack`, две пачки в одну — `cat`. `split` режет на части по столько-то, `chunk` — на столько-то частей.

```python local
import torch

a, b = torch.zeros(3, 8), torch.ones(3, 8)
print(torch.cat([a, b]).shape, torch.cat([a, b], dim=1).shape, torch.stack([a, b]).shape)
print([p.shape[0] for p in torch.split(torch.arange(10), 4)], [len(p) for p in torch.chunk(torch.arange(10), 5)])
```

## torch.where, torch.gather, torch.nonzero — выбрать элементы {#index}

```python norun
a[mask]                              # elements where the mask is True
torch.where(condition, a, b)
torch.gather(a, dim=1, index=i)      # one element per row by its number
```

Индексы и маски — как в NumPy. `gather` берёт из каждой строки элемент с заданным номером: так достают вероятность верного класса или ценность выбранного действия.

```python local
import torch

p = torch.tensor([[0.1, 0.7, 0.2], [0.6, 0.3, 0.1]])
target = torch.tensor([1, 2])
print(p[p > 0.5], torch.where(p > 0.5, 1, 0).tolist())
print(torch.gather(p, 1, target.unsqueeze(1)).squeeze(1))
print(p[torch.arange(2), target], torch.nonzero(p > 0.5).tolist())
```

## a.sum, a.mean, a.max, torch.argmax, torch.topk — итоги {#reduce}

```python norun
a.mean(dim=1, keepdim=False)
values, indices = a.max(dim=1)
torch.topk(a, k=3)
```

`max` с `dim` возвращает **пару**: значения и номера. `mean` целого тензора — ошибка: сначала `.float()`. Число Python — `.item()`, список — `.tolist()`.

```python local
import torch

p = torch.tensor([[0.1, 0.7, 0.2], [0.6, 0.3, 0.1]])
values, classes = p.max(dim=1)
print(values, classes, p.argmax(dim=1).tolist())
print(torch.topk(p, 2).indices.tolist())
target = torch.tensor([1, 1])
print("accuracy:", (p.argmax(dim=1) == target).float().mean().item())
```

## torch.matmul, torch.einsum, torch.allclose — умножение и сравнение {#matmul}

```python norun
a @ b                              # the same as torch.matmul
torch.einsum("bij,bjk->bik", a, b)
torch.allclose(a, b, atol=1e-6)
```

`*` умножает поэлементно, `@` — как матрицы; лишние оси впереди считаются пачкой. Дробные результаты сравнивают через `allclose`, а не `==`.

```python local
import torch

a, b = torch.ones(5, 2, 3), torch.ones(5, 3, 4)
print((a @ b).shape, torch.allclose(a @ b, torch.einsum("bij,bjk->bik", a, b)))
x = torch.tensor([0.1]) + torch.tensor([0.2])
print((x.double() == 0.3).item(), torch.allclose(x, torch.tensor([0.3])))
```

## torch.from_numpy, a.numpy — обмен с NumPy {#numpy}

```python norun
torch.from_numpy(array)          # shares memory
a.detach().cpu().numpy()
```

Память **общая**: изменили массив — изменился тензор. Массив NumPy обычно `float64`, а веса — `float32`: добавляйте `.float()`. Тензор, для которого считается градиент, сначала `detach()`, с видеокарты — `cpu()`. Массив с отрицательным шагом (`a[::-1]`) `from_numpy` не принимает, нужен `.copy()`.

```python local
import numpy as np
import torch

array = np.array([1.0, 2.0])
shared, copied = torch.from_numpy(array), torch.tensor(array)
array[0] = 99
print(shared.tolist(), copied.tolist(), shared.dtype)
w = torch.ones(2, requires_grad=True)
try:
    w.numpy()
except RuntimeError as error:
    print("RuntimeError:", str(error)[:29])
print(w.detach().numpy())
```

## torch.manual_seed, torch.rand, torch.randn, torch.randint, torch.randperm — случайные числа {#random}

```python norun
torch.manual_seed(0)
torch.randn(2, 3)             # normal distribution
torch.randint(0, 10, (4,))    # 0..9: the upper bound is excluded
```

`manual_seed` повторяет и начальные веса, и `Dropout`, и перемешивание. У NumPy и `random` генераторы свои — их задают отдельно. На другой версии PyTorch или на видеокарте числа могут быть другими.

```python local
import torch

torch.manual_seed(0)
first = torch.randn(3)
torch.manual_seed(0)
print(torch.equal(first, torch.randn(3)))
print(sorted(torch.randperm(5).tolist()), torch.randint(0, 2, (1000,)).max().item())
```

## torch.device, torch.cuda.is_available, torch.cuda.synchronize — видеокарта {#device}

```python norun
device = "cuda" if torch.cuda.is_available() else "cpu"
model.to(device)                 # moves the layers in place
x = x.to(device)                 # a tensor must be reassigned
```

Модель и данные должны быть на одном устройстве, иначе `RuntimeError`. Видеокарта работает асинхронно: перед замером времени вызовите `torch.cuda.synchronize()`. Не хватает памяти — уменьшайте пачку.

```python local
import torch

device = "cuda" if torch.cuda.is_available() else "cpu"
layer = torch.nn.Linear(4, 2).to(device)
x = torch.zeros(8, 4, device=device)
print(layer(x).device == layer.weight.device, layer(x).shape)
```
