---
id: th-train
title: Обучение
branch: ml
group: PyTorch
track: ai
summary: Цикл обучения целиком, оптимизаторы, расписание скорости, режимы train и eval, ранняя остановка, ускорение.
---

Если сеть не учится, проверьте по порядку: сможет ли она выучить наизусть **одну** пачку; печатается ли падающая ошибка; вызван ли `zero_grad`; те ли формы и типы у ответов; не слишком ли велика скорость (уменьшите в 10 раз).

## optimizer.step — цикл обучения целиком {#loop}

```python norun
for x, y in loader:
    optimizer.zero_grad()
    loss = loss_function(model(x), y)
    loss.backward()
    optimizer.step()
```

Порядок четырёх строк важен. Эпоха — один проход по всем данным. После каждой эпохи — проверка на отложенных данных в `eval()` и без градиентов.

```python local
import torch
import torch.nn.functional as F
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

torch.manual_seed(0)
X, y = load_digits(return_X_y=True)
X = torch.tensor(X / 16, dtype=torch.float32)
y = torch.tensor(y, dtype=torch.int64)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
loader = DataLoader(TensorDataset(X_train, y_train), batch_size=64, shuffle=True)
model = nn.Sequential(nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 10))
optimizer = torch.optim.Adam(model.parameters(), lr=0.003)

for epoch in range(1, 16):
    model.train()
    total = 0.0
    for xb, yb in loader:
        optimizer.zero_grad()
        loss = F.cross_entropy(model(xb), yb)
        loss.backward()
        optimizer.step()
        total += loss.item() * len(xb)
    if epoch % 5 == 0:
        model.eval()
        with torch.no_grad():
            accuracy = (model(X_test).argmax(1) == y_test).float().mean().item()
        print(f"epoch {epoch:2}: loss {total / len(X_train):.2f}, test accuracy {accuracy:.2f}")
```

## torch.optim.SGD — градиентный спуск {#sgd}

```python norun
torch.optim.SGD(model.parameters(), lr=0.001, momentum=0, weight_decay=0, nesterov=False)
```

Обычно ставят `momentum=0.9`. Требует подбора скорости и расписания, зато для свёрточных сетей итог часто не хуже `Adam`. `weight_decay` — ограничение весов (L2).

```python local
import torch

for momentum in (0.0, 0.9):
    w = torch.tensor([5.0], requires_grad=True)
    optimizer = torch.optim.SGD([w], lr=0.01, momentum=momentum)
    for _ in range(50):
        optimizer.zero_grad()
        (w ** 2).sum().backward()
        optimizer.step()
    print(f"momentum {momentum}: w = {w.item():.2f}")         # the minimum is at 0
```

## torch.optim.Adam, torch.optim.AdamW — шаг свой у каждого веса {#adam}

```python norun
torch.optim.AdamW(model.parameters(), lr=0.001, betas=(0.9, 0.999), weight_decay=0.01)
```

Первый выбор: работает почти без подбора, начинайте с `lr=1e-3`, для дообучения готовой сети — `1e-4` и меньше. Если нужен `weight_decay`, берите `AdamW`: в `Adam` ограничение весов смешивается с масштабом шага. Разным слоям — разная скорость: передают список словарей.

```python local
import torch
from torch import nn

model = nn.Sequential(nn.Linear(4, 8), nn.ReLU(), nn.Linear(8, 2))
optimizer = torch.optim.AdamW([
    {"params": model[0].parameters(), "lr": 1e-5},          # an old layer moves slowly
    {"params": model[2].parameters()},                      # a new one uses the common rate
], lr=1e-3)
print([group["lr"] for group in optimizer.param_groups])
before = model[2].weight.detach().clone()
model(torch.ones(1, 4)).sum().backward()
optimizer.step()
print("largest step of the new layer:", round((model[2].weight - before).abs().max().item(), 4))
```

Первый шаг `Adam` почти равен `lr` независимо от величины градиента.

## torch.optim.lr_scheduler.StepLR, torch.optim.lr_scheduler.CosineAnnealingLR, torch.optim.lr_scheduler.ReduceLROnPlateau, torch.optim.lr_scheduler.OneCycleLR — расписание скорости {#scheduler}

```python norun
scheduler = CosineAnnealingLR(optimizer, T_max=epochs)
...
optimizer.step(); scheduler.step()
```

В начале нужен большой шаг, в конце — маленький. `scheduler.step()` вызывают **после** `optimizer.step()`: обычно раз в эпоху, а `OneCycleLR` — после каждой пачки. `ReduceLROnPlateau` получает значение ошибки: `scheduler.step(val_loss)`.

```python local
import torch
from torch.optim.lr_scheduler import CosineAnnealingLR, ReduceLROnPlateau, StepLR


def rates(make, losses=None):
    optimizer = torch.optim.SGD([torch.zeros(1, requires_grad=True)], lr=1.0)
    scheduler, out = make(optimizer), []
    for epoch in range(6):
        out.append(round(optimizer.param_groups[0]["lr"], 3))
        optimizer.step()
        scheduler.step(losses[epoch]) if losses else scheduler.step()
    return out


print("StepLR ", rates(lambda o: StepLR(o, step_size=2, gamma=0.1)))
print("Cosine ", rates(lambda o: CosineAnnealingLR(o, T_max=6)))
print("Plateau", rates(lambda o: ReduceLROnPlateau(o, factor=0.1, patience=1), [5, 4, 4, 4, 4, 4]))
```

## model.train, model.eval — два режима {#eval}

```python norun
model.eval()      # before checking and in the finished program
model.train()     # back to training
```

Переключают поведение `Dropout` и `BatchNorm` — и только. Градиенты `eval()` не выключает: для этого `torch.no_grad()`. Нужны оба. После проверки не забудьте вернуть `train()`.

```python local
import torch
from torch import nn

torch.manual_seed(0)
model = nn.Sequential(nn.Linear(4, 100), nn.Dropout(0.5), nn.Linear(100, 1))
x = torch.ones(1, 4)
print("train:", torch.equal(model(x), model(x)))
model.eval()
print("eval: ", torch.equal(model(x), model(x)), " gradients are still on:", model(x).requires_grad)
```

## copy.deepcopy(model.state_dict()) — ранняя остановка {#early}

Когда ошибка на проверке перестала падать, сеть начинает заучивать. Запоминают лучшие веса и останавливаются, если улучшения нет `patience` эпох. Копия нужна **глубокая**: `state_dict()` отдаёт ссылки на те же веса, и «лучшие» изменятся вместе с моделью.

```python local
import copy

import torch
from torch import nn

model = nn.Linear(1, 1, bias=False)
val_losses = [0.9, 0.5, 0.4, 0.45, 0.47, 0.60]            # as if measured after every epoch
best, best_state, wait, patience = float("inf"), None, 0, 2
for epoch, val_loss in enumerate(val_losses):
    nn.init.constant_(model.weight, float(epoch))         # stands for the training of this epoch
    if val_loss < best:
        best, best_state, wait = val_loss, copy.deepcopy(model.state_dict()), 0
    else:
        wait += 1
        if wait == patience:
            print("stop after epoch", epoch)
            break
model.load_state_dict(best_state)
print("weights of epoch", int(model.weight.item()), "loss", best)
```

## torch.amp.autocast, torch.amp.GradScaler, torch.compile — быстрее на видеокарте {#speed}

```python norun
scaler = torch.amp.GradScaler("cuda")
for x, y in loader:
    optimizer.zero_grad()
    with torch.amp.autocast("cuda", dtype=torch.float16):
        loss = loss_function(model(x), y)
    scaler.scale(loss).backward()
    scaler.step(optimizer)
    scaler.update()

model = torch.compile(model)       # the first call is slow: it compiles
```

`autocast` считает часть действий в 16 битах: меньше памяти и быстрее на новых картах. `GradScaler` нужен для `float16`, чтобы маленькие градиенты не стали нулями; для `bfloat16` он не требуется. На процессоре и на маленьких сетях выигрыша обычно нет. Фрагмент не проверялся запуском: на этом компьютере PyTorch установлен без видеокарты.

```python local
import torch

a = torch.ones(2, 2)
with torch.amp.autocast("cpu", dtype=torch.bfloat16):
    print((a @ a).dtype)
print((a @ a).dtype, torch.tensor(1e-8, dtype=torch.float16).item())
```
