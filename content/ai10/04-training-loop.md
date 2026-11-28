---
id: ai-torch-training
title: Цикл обучения в PyTorch
summary: Функция потерь и оптимизатор; пять строк шага обучения; Dataset и DataLoader с мини-пачками; режимы train и eval; сеть для цифр из части 7 на PyTorch.
---

## Пять строк

Всё, что мы писали в части 7, в PyTorch сводится к одному шаблону. Оптимизатор (`torch.optim.SGD`, `Adam` из урока 8.2 и другие) получает параметры модели и делает шаг по их `.grad`:

```python norun
optimizer.zero_grad()            # 1. reset the accumulated gradients (lesson 10.2)
logits = model(x)                # 2. forward pass
loss = loss_fn(logits, y)        # 3. loss
loss.backward()                  # 4. backward pass: fills p.grad for every parameter
optimizer.step()                 # 5. the step: p -= lr * p.grad (or Adam, momentum…)
```

Этот шаблон один и тот же для сети из двух слоёв и для языковой модели с миллиардами параметров.

## Dataset и DataLoader

`Dataset` — «что такое один пример»: `len(ds)` и `ds[i]`, возвращающий пару (вход, ответ). Для данных, которые уже лежат в тензорах, есть готовый `TensorDataset`. `DataLoader` нарезает датасет на мини-пачки, по желанию перемешивает каждую эпоху (`shuffle=True`) — то, что мы делали руками в уроке 7.5:

```python local
import torch
from torch.utils.data import TensorDataset, DataLoader

X = torch.arange(10, dtype=torch.float32).reshape(10, 1)
y = torch.arange(10) % 2
ds = TensorDataset(X, y)
print("examples:", len(ds), " example 3:", ds[3])

torch.manual_seed(0)
loader = DataLoader(ds, batch_size=4, shuffle=True)
for epoch in range(2):
    print(f"epoch {epoch + 1}:", [xb.flatten().int().tolist() for xb, yb in loader])
```

Последняя пачка — 2 примера (10 = 4 + 4 + 2); `drop_last=True` её отбросит (урок 8.6).

## Сеть для цифр

Сеть 64 → 32 → 10 из урока 7.6 — теперь на PyTorch, с оптимизатором Adam:

```python local
import torch
from torch import nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X = torch.tensor(digits.data / 16, dtype=torch.float32)
y = torch.tensor(digits.target)
train_idx, test_idx = train_test_split(range(len(y)), test_size=0.25, random_state=0, stratify=digits.target)

torch.manual_seed(0)
train_loader = DataLoader(TensorDataset(X[train_idx], y[train_idx]), batch_size=32, shuffle=True)
model = nn.Sequential(nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 10))
loss_fn = nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=0.01)

for epoch in range(1, 11):
    model.train()
    total = 0.0
    for xb, yb in train_loader:
        optimizer.zero_grad()
        loss = loss_fn(model(xb), yb)
        loss.backward()
        optimizer.step()
        total += loss.item() * len(yb)
    if epoch in (1, 5, 10):
        model.eval()
        with torch.no_grad():
            accuracy = (model(X[test_idx]).argmax(dim=1) == y[test_idx]).float().mean().item()
        print(f"epoch {epoch:2}: train loss {total / len(train_idx):.3f}, test accuracy {accuracy:.3f}")
```

Сравните с уроком 7.6: там было полсотни строк, включая обратный проход; здесь модель, потеря и оптимизатор — три строки, а шаг — пять. Результат того же порядка.

## train() и eval()

`model.train()` и `model.eval()` переключают **режим** слоёв, которые ведут себя по-разному при обучении и предсказании: dropout (урок 8.5) и нормализация по пачке (урок 8.6). В нашей сети таких слоёв нет, но вызывать их — правило хорошего тона: модель, в которую потом добавят dropout, сразу будет работать правильно. Предсказание делают в `torch.no_grad()` — граф не нужен (урок 10.2).

```quiz
? В каком порядке идут шаги обучения в PyTorch?
+ zero_grad, прямой проход, потеря, backward, step
- step, backward, zero_grad
- backward, прямой проход, step
> Сначала обнулить градиенты, потом всё как в части 7.

? Что делает `DataLoader(…, shuffle=True)`?
+ нарезает данные на мини-пачки и перемешивает их каждую эпоху
- перемешивает данные один раз
- увеличивает данные
> Урок 7.5: каждая эпоха — новый порядок.

? Что переключает `model.eval()`?
+ слои dropout и нормализации по пачке в режим предсказания
- отключает вычисление градиентов
- сохраняет модель
> Градиенты отключает torch.no_grad().

? Что передают оптимизатору при создании?
+ model.parameters() и скорость обучения
- данные
- функцию потерь
> Оптимизатор меняет только параметры.
```

## Практика

````task
id: ai-ex-10-loader
title: Пачки DataLoader
local: yes
---
В строке ввода — `n batch drop seed` (`drop` — `0` или `1`). Сделайте `TensorDataset` из чисел `0 … n − 1` (тензор `int64` формы `(n,)`) и `DataLoader(ds, batch_size=batch, shuffle=True, drop_last=bool(drop))`, установив перед этим `torch.manual_seed(seed)`. Напечатайте `batches K` и сами пачки — по строке, числа через пробел — для одной эпохи.
---starter
import torch
from torch.utils.data import TensorDataset, DataLoader

n, batch, drop, seed = map(int, input().split())
---solution
import torch
from torch.utils.data import TensorDataset, DataLoader

n, batch, drop, seed = map(int, input().split())
torch.manual_seed(seed)
loader = DataLoader(TensorDataset(torch.arange(n)), batch_size=batch, shuffle=True, drop_last=bool(drop))
print("batches", len(loader))
for (xb,) in loader:
    print(*xb.tolist())
---tests
stdin: 7 3 0 0
stdout:
batches 3
0 4 1
5 2 6
3
===
stdin: 7 3 1 0
stdout:
batches 2
0 4 1
5 2 6
---hint
`TensorDataset` с одним тензором возвращает кортежи из одного элемента: распаковка `for (xb,) in loader`.
````

````task
id: ai-ex-10-sgd-vs-adam
title: Сравнить оптимизаторы
local: yes
approx: 0.02
---
Обучите сеть из урока (цифры, то же деление, `nn.Sequential(nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 10))`, пачки по 32 с `shuffle=True`, `torch.manual_seed(0)` перед созданием загрузчика и модели) 5 эпох с оптимизатором из строки ввода: `sgd LR` или `adam LR`. Напечатайте `test accuracy A` (3 знака).
---starter
import torch
from torch import nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X = torch.tensor(digits.data / 16, dtype=torch.float32)
y = torch.tensor(digits.target)
train_idx, test_idx = train_test_split(range(len(y)), test_size=0.25, random_state=0, stratify=digits.target)
name, lr = input().split()
lr = float(lr)
---solution
import torch
from torch import nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X = torch.tensor(digits.data / 16, dtype=torch.float32)
y = torch.tensor(digits.target)
train_idx, test_idx = train_test_split(range(len(y)), test_size=0.25, random_state=0, stratify=digits.target)
name, lr = input().split()
lr = float(lr)
torch.manual_seed(0)
loader = DataLoader(TensorDataset(X[train_idx], y[train_idx]), batch_size=32, shuffle=True)
model = nn.Sequential(nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 10))
optimizer = (torch.optim.SGD if name == "sgd" else torch.optim.Adam)(model.parameters(), lr=lr)
loss_fn = nn.CrossEntropyLoss()
for _ in range(5):
    model.train()
    for xb, yb in loader:
        optimizer.zero_grad()
        loss_fn(model(xb), yb).backward()
        optimizer.step()
model.eval()
with torch.no_grad():
    accuracy = (model(X[test_idx]).argmax(dim=1) == y[test_idx]).float().mean().item()
print("test accuracy", round(accuracy, 3))
---tests
stdin: sgd 0.1
stdout:
test accuracy 0.893
===
stdin: adam 0.01
stdout:
test accuracy 0.951
---hint
Это код урока с выбором класса оптимизатора: `torch.optim.SGD` или `torch.optim.Adam`.
````
