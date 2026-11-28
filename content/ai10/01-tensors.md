---
id: ai-tensors
title: Тензоры PyTorch
summary: Зачем фреймворк; тензор — массив NumPy с градиентами и видеокартой; создание, dtype, формы, операции, связь с NumPy, устройство.
---

> [!NOTE]
> Примеры этой части выполняет **локальный Python** с установленным PyTorch (в браузере PyTorch нет). Если сервер учебника не запущен, кнопка Run сообщит об этом. Установка: `py -3.14 -m pip install torch` (версия для процессора, несколько сотен мегабайт).

## Зачем фреймворк

В частях 7–9 мы писали сети на NumPy и для каждого слоя выводили обратный проход руками: для нормализации по пачке это заняло полстраницы формул. **PyTorch** (Meta, 2016) берёт это на себя:

- **автоматические градиенты** (*autograd*): пишем только прямой проход, обратный строится сам;
- **готовые слои, потери и оптимизаторы**: `nn.Conv2d`, `nn.CrossEntropyLoss`, `torch.optim.Adam`;
- **видеокарта**: те же вычисления в десятки раз быстрее на GPU — одной строкой `.to("cuda")`.

Вместе с TensorFlow/Keras и JAX это основные фреймворки глубокого обучения; PyTorch сейчас самый распространённый в исследованиях.

## Тензор

Основной объект PyTorch — **тензор** (`torch.Tensor`). Это почти то же, что массив NumPy: многомерная таблица чисел одного типа, с формой, срезами и broadcasting. Отличия — тензор умеет помнить, как был вычислен (для градиентов), и жить на видеокарте.

```python local
import numpy as np
import torch

a = torch.tensor([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
print(a)
print("shape:", a.shape, " dtype:", a.dtype, " device:", a.device)
print("zeros:", torch.zeros(2, 3).shape, " ones:", torch.ones(4).tolist())
print("arange:", torch.arange(5).tolist(), torch.arange(5).dtype)

torch.manual_seed(0)                       # the generator of PyTorch has its own seed
print("normal:", [round(v, 3) for v in torch.randn(3).tolist()])
```

Тип по умолчанию для дробных — `float32` (а не `float64`, как в NumPy): для сетей точности хватает, а памяти и времени вдвое меньше. Целые — `int64`. Свой генератор случайных чисел у PyTorch задаётся `torch.manual_seed`.

## Операции как в NumPy

```python local
import torch

a = torch.arange(6, dtype=torch.float32).reshape(2, 3)
b = torch.tensor([10.0, 20.0, 30.0])
print(a + b)                               # broadcasting, as in lesson 1.4
print(a @ a.T)                             # matrix product
print("sum:", a.sum().item(), " mean of rows:", a.mean(dim=1).tolist())
print("max:", a.max().item(), " argmax of columns:", a.argmax(dim=0).tolist())
print("column 1:", a[:, 1].tolist(), " mask:", a[a > 2].tolist())
print(a.unsqueeze(0).shape, a.view(3, 2).shape, a.flatten().shape)
```

Названия почти те же, что в NumPy; ось называется `dim` вместо `axis`. `.item()` превращает тензор из одного числа в число Python, `.tolist()` — в список. `unsqueeze(0)` добавляет ось размера 1 — так из одной картинки делают пачку из одной картинки.

## NumPy ↔ PyTorch

```python local
import numpy as np
import torch

arr = np.array([1.0, 2.0, 3.0])
shared = torch.from_numpy(arr)             # shares memory with arr
copied = torch.tensor(arr)                 # an independent copy
arr[0] = 100.0
print("from_numpy:", shared.tolist(), " tensor():", copied.tolist())
print("dtype from NumPy:", shared.dtype)

back = torch.ones(3).numpy()
print("to NumPy:", back, type(back).__name__)
print("CUDA available:", torch.cuda.is_available())
device = "cuda" if torch.cuda.is_available() else "cpu"
print("computing on:", torch.ones(2, device=device).device)
```

`torch.from_numpy` не копирует данные: тензор и массив смотрят в одну память, поэтому изменение массива видно в тензоре. `torch.tensor(arr)` делает копию. Массив NumPy по умолчанию `float64`, и тензор из него тоже `float64` — для сети его переводят в `float32` (`.float()`).

Строка с `device` — обычный приём: код работает и на компьютере с видеокартой NVIDIA, и без неё. Наши сети маленькие, и всё будет считаться на процессоре.

```quiz
? Какой тип по умолчанию у дробного тензора PyTorch?
+ float32
- float64
- float16
> Для сетей float32 хватает, а памяти вдвое меньше.

? Чем `torch.from_numpy(arr)` отличается от `torch.tensor(arr)`?
+ from_numpy делит память с массивом, tensor делает копию
- ничем
- from_numpy переводит данные на видеокарту
> Изменение массива видно в тензоре из from_numpy.

? Как в PyTorch называется аргумент оси в `sum`, `mean`, `argmax`?
= dim
> В NumPy — axis.

? Что делает `.item()`?
+ превращает тензор из одного числа в число Python
- копирует тензор
- возвращает первый элемент любого тензора
> Для тензора из нескольких чисел будет ошибка.
```

## Практика

````task
id: ai-ex-10-tensor-ops
title: Статистика по осям
local: yes
---
В первой строке ввода — `n m`, далее `n` строк по `m` чисел. Сделайте из них тензор `float32` и напечатайте: `shape n m`, `row sums:` (суммы строк), `column max:` (максимумы столбцов), `argmax of each row:` (номера максимумов строк), `normalized:` и строки тензора, где из каждого столбца вычтено его среднее (2 знака, `+ 0.0`).
---starter
import torch

n, m = map(int, input().split())
rows = [[float(v) for v in input().split()] for _ in range(n)]
---solution
import torch

n, m = map(int, input().split())
rows = [[float(v) for v in input().split()] for _ in range(n)]
t = torch.tensor(rows, dtype=torch.float32)
print("shape", *t.shape)
print("row sums:", *[round(v, 2) for v in t.sum(dim=1).tolist()])
print("column max:", *[round(v, 2) for v in t.max(dim=0).values.tolist()])
print("argmax of each row:", *t.argmax(dim=1).tolist())
print("normalized:")
for row in (t - t.mean(dim=0)).tolist():
    print(*[round(v, 2) + 0.0 for v in row])
---tests
stdin: 2 3\n1 2 3\n4 0 6
stdout:
shape 2 3
row sums: 6.0 10.0
column max: 4.0 2.0 6.0
argmax of each row: 2 2
normalized:
-1.5 1.0 -1.5
1.5 -1.0 1.5
===
stdin: 3 2\n1 1\n2 4\n3 7
stdout:
shape 3 2
row sums: 2.0 6.0 10.0
column max: 3.0 7.0
argmax of each row: 0 1 1
normalized:
-1.0 -3.0
0.0 0.0
1.0 3.0
---hint
`t.max(dim=0)` возвращает пару (значения, номера): `.values` — значения.
````

````task
id: ai-ex-10-numpy-bridge
title: Общая память
local: yes
---
В строке ввода — числа через пробел. Создайте массив NumPy `float64`, из него тензор `torch.from_numpy` и тензор `torch.tensor`. Умножьте массив на 2 **на месте** (`arr *= 2`), затем прибавьте 1 к тензору из `from_numpy` на месте (`shared += 1`). Напечатайте `array:`, `shared:`, `copy:` — значения через пробел (как дробные Python) — и `dtype` тензора `shared` после `.float()`.
---starter
import numpy as np
import torch

arr = np.array(input().split(), dtype=np.float64)
---solution
import numpy as np
import torch

arr = np.array(input().split(), dtype=np.float64)
shared = torch.from_numpy(arr)
copy = torch.tensor(arr)
arr *= 2
shared += 1
print("array:", *arr.tolist())
print("shared:", *shared.tolist())
print("copy:", *copy.tolist())
print("dtype", shared.float().dtype)
---tests
stdin: 1 2 3
stdout:
array: 3.0 5.0 7.0
shared: 3.0 5.0 7.0
copy: 1.0 2.0 3.0
dtype torch.float32
===
stdin: 0.5
stdout:
array: 2.0
shared: 2.0
copy: 0.5
dtype torch.float32
---hint
Массив и `shared` — одна память: оба изменения видны и там, и там. Копия не меняется.
````
