---
id: ai-torch-cnn
title: Свёрточная сеть в PyTorch
summary: nn.Conv2d, nn.MaxPool2d, nn.BatchNorm2d, nn.Dropout; формы тензоров по слоям; CNN для цифр из части 9 в двадцать строк; глубже — две свёртки с нормализацией.
---

## Слои для картинок

| Слой | Что делает | Урок |
|---|---|---|
| `nn.Conv2d(C, F, k, padding=p, stride=s)` | свёртка `(N, C, H, W) → (N, F, H', W')` | 9.1–9.2 |
| `nn.MaxPool2d(2)` | максимальный пулинг 2 × 2 | 9.3 |
| `nn.AdaptiveAvgPool2d(1)` | глобальный средний пулинг | 9.3 |
| `nn.BatchNorm2d(F)` | нормализация по пачке для каждого канала | 8.6 |
| `nn.Dropout(p)` | dropout | 8.5 |
| `nn.Flatten()` | `(N, F, H, W) → (N, F·H·W)` | 9.5 |

Пропустим одну пачку через слои и посмотрим, как меняются формы, — это лучший способ проверить архитектуру до обучения:

```python local
import torch
from torch import nn

torch.manual_seed(0)
layers = [nn.Conv2d(1, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2), nn.Flatten(), nn.Linear(256, 10)]
x = torch.randn(32, 1, 8, 8)                       # a batch of 32 digits 8 x 8
print(f"{'input':10} {tuple(x.shape)}")
for layer in layers:
    x = layer(x)
    print(f"{type(layer).__name__:10} {tuple(x.shape)}")
conv = layers[0]
print("conv weight:", tuple(conv.weight.shape), " = (filters, channels, k, k), as in lesson 9.2")
```

## CNN из части 9

Та же сеть, что в уроке 9.5 (свёртка 16 фильтров → ReLU → пулинг → полносвязный слой), — без единой строки обратного прохода:

```python local
import torch
from torch import nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X = torch.tensor(digits.images / 16, dtype=torch.float32).unsqueeze(1)    # (1797, 1, 8, 8)
y = torch.tensor(digits.target)
train_idx, test_idx = train_test_split(range(len(y)), test_size=0.25, random_state=0, stratify=digits.target)


def train_and_test(model, epochs=10):
    loader = DataLoader(TensorDataset(X[train_idx], y[train_idx]), batch_size=32, shuffle=True)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    for _ in range(epochs):
        model.train()
        for xb, yb in loader:
            optimizer.zero_grad()
            nn.functional.cross_entropy(model(xb), yb).backward()
            optimizer.step()
    model.eval()
    with torch.no_grad():
        return (model(X[test_idx]).argmax(dim=1) == y[test_idx]).float().mean().item()


torch.manual_seed(0)
cnn = nn.Sequential(nn.Conv2d(1, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
                    nn.Flatten(), nn.Linear(256, 10))
print(f"small CNN: test accuracy {train_and_test(cnn):.3f}, parameters {sum(p.numel() for p in cnn.parameters())}")

torch.manual_seed(0)
deeper = nn.Sequential(
    nn.Conv2d(1, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(),
    nn.Conv2d(32, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(), nn.MaxPool2d(2),   # 8x8 -> 4x4
    nn.Conv2d(32, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(), nn.MaxPool2d(2),   # 4x4 -> 2x2
    nn.Flatten(), nn.Dropout(0.3), nn.Linear(64 * 2 * 2, 10),
)
print(f"deeper CNN: test accuracy {train_and_test(deeper):.3f}, parameters {sum(p.numel() for p in deeper.parameters())}")
```

Маленькая сеть повторяет результат урока 9.5 (около 98 %). Глубокая — три свёртки, нормализация, dropout — чуть точнее, хотя написана так же легко. Здесь виден главный смысл фреймворка: архитектуру можно менять, переставляя строки, а градиенты всегда правильные. Писать такую сеть на NumPy пришлось бы долго, и вероятность ошибки в обратном проходе была бы велика.

`model.eval()` здесь уже важен: в глубокой сети есть нормализация по пачке и dropout, и без переключения режима предсказания были бы хуже и зависели бы от состава пачки.

```quiz
? Какую форму вернёт `nn.Conv2d(3, 8, 3, padding=1)` для входа (4, 3, 32, 32)?
+ (4, 8, 32, 32)
- (4, 3, 32, 32)
- (4, 8, 30, 30)
> Отступ 1 при ядре 3 сохраняет размер, каналов становится 8.

? Что делает `nn.Flatten()`?
+ разворачивает (N, C, H, W) в (N, C·H·W) перед полносвязным слоем
- уменьшает картинку
- нормирует значения
> Ось пачки сохраняется.

? Зачем перед предсказанием глубокой сети вызывать `model.eval()`?
+ чтобы нормализация по пачке взяла накопленные средние, а dropout выключился
- чтобы отключить градиенты
- чтобы ускорить обучение
> Иначе ответ зависел бы от соседей по пачке и случайности.

? Какой формы веса у `nn.Conv2d(1, 16, 3)`?
+ (16, 1, 3, 3)
- (1, 16, 3, 3)
- (16, 3, 3)
> (фильтры, входные каналы, k, k).
```

## Практика

````task
id: ai-ex-10-shapes
title: Формы по слоям
local: yes
---
В первой строке ввода — форма входа `C H W` (одна картинка), во второй — число слоёв `m`, далее `m` строк: `conv F k p s` (`nn.Conv2d(C_прошлое, F, k, padding=p, stride=s)`), `pool k` (`nn.MaxPool2d(k)`), `relu` или `flatten`. Создайте слои, пропустите через них тензор нулей формы `(1, C, H, W)` и печатайте после каждого слоя `name: shape` (форма через `x`). Последней строкой — `parameters P`.
---starter
import torch
from torch import nn

c, h, w = map(int, input().split())
m = int(input())
---solution
import torch
from torch import nn

c, h, w = map(int, input().split())
m = int(input())
x = torch.zeros(1, c, h, w)
channels, total = c, 0
for _ in range(m):
    parts = input().split()
    if parts[0] == "conv":
        f, k, p, s = map(int, parts[1:])
        layer = nn.Conv2d(channels, f, k, padding=p, stride=s)
        channels = f
    elif parts[0] == "pool":
        layer = nn.MaxPool2d(int(parts[1]))
    elif parts[0] == "relu":
        layer = nn.ReLU()
    else:
        layer = nn.Flatten()
    x = layer(x)
    total += sum(p.numel() for p in layer.parameters())
    print(f"{parts[0]}: {'x'.join(str(v) for v in x.shape)}")
print("parameters", total)
---tests
stdin: 1 8 8\n4\nconv 16 3 1 1\nrelu\npool 2\nflatten
stdout:
conv: 1x16x8x8
relu: 1x16x8x8
pool: 1x16x4x4
flatten: 1x256
parameters 160
===
stdin: 3 32 32\n3\nconv 8 5 0 1\npool 2\nconv 16 3 1 2
stdout:
conv: 1x8x28x28
pool: 1x8x14x14
conv: 1x16x7x7
parameters 1776
---hint
Число входных каналов следующей свёртки — число фильтров предыдущей; запоминайте его в переменной.
````

````task
id: ai-ex-10-cnn-filters
title: Сколько фильтров нужно
local: yes
approx: 0.02
---
Обучите маленькую CNN из урока (`Conv2d(1, F, 3, padding=1)` → ReLU → `MaxPool2d(2)` → Flatten → `Linear(F·16, 10)`) на цифрах (то же деление, Adam 0.01, пачки 32, 10 эпох, `torch.manual_seed(0)` перед созданием модели), где `F` — из строки ввода. Напечатайте `filters F parameters P test accuracy A` (3 знака).
---starter
import torch
from torch import nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X = torch.tensor(digits.images / 16, dtype=torch.float32).unsqueeze(1)
y = torch.tensor(digits.target)
train_idx, test_idx = train_test_split(range(len(y)), test_size=0.25, random_state=0, stratify=digits.target)
F = int(input())
---solution
import torch
from torch import nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X = torch.tensor(digits.images / 16, dtype=torch.float32).unsqueeze(1)
y = torch.tensor(digits.target)
train_idx, test_idx = train_test_split(range(len(y)), test_size=0.25, random_state=0, stratify=digits.target)
F = int(input())
torch.manual_seed(0)
model = nn.Sequential(nn.Conv2d(1, F, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2), nn.Flatten(), nn.Linear(F * 16, 10))
loader = DataLoader(TensorDataset(X[train_idx], y[train_idx]), batch_size=32, shuffle=True)
optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
for _ in range(10):
    model.train()
    for xb, yb in loader:
        optimizer.zero_grad()
        nn.functional.cross_entropy(model(xb), yb).backward()
        optimizer.step()
model.eval()
with torch.no_grad():
    accuracy = (model(X[test_idx]).argmax(dim=1) == y[test_idx]).float().mean().item()
print("filters", F, "parameters", sum(p.numel() for p in model.parameters()), "test accuracy", round(accuracy, 3))
---tests
stdin: 2
stdout:
filters 2 parameters 350 test accuracy 0.949
===
stdin: 32
stdout:
filters 32 parameters 5450 test accuracy 0.982
---hint
Это код урока с параметром `F`; после пулинга карта 4 × 4, поэтому у полносвязного слоя `F·16` входов.
````
