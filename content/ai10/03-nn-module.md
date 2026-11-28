---
id: ai-nn-module
title: Слои и модели: nn.Module
summary: Готовые слои nn.Linear и функции активации; nn.Sequential; своя модель как класс с forward; параметры и их число; state_dict, сохранение и загрузка.
---

## Слой — объект с весами

В `torch.nn` собраны готовые слои. `nn.Linear(64, 32)` — полносвязный слой: внутри у него веса `weight` формы `(32, 64)` и сдвиги `bias` (32), уже с `requires_grad=True` и уже инициализированные случайно (масштаб подобран под ReLU, как в уроке 8.3). Слой вызывают как функцию:

```python local
import torch
from torch import nn

torch.manual_seed(0)
layer = nn.Linear(64, 32)
print(layer)
print("weight:", layer.weight.shape, " bias:", layer.bias.shape, " requires grad:", layer.weight.requires_grad)
x = torch.randn(5, 64)                  # a batch of 5 examples
print("output:", layer(x).shape)
print("the same by hand:", torch.allclose(layer(x), x @ layer.weight.T + layer.bias))
```

Обратите внимание: PyTorch хранит веса как `(выходы, входы)` и считает `x @ W.T + b` — транспонированно к нашей записи из части 7. На результат это не влияет.

## nn.Sequential

Сеть из части 7 — 64 → 32 → 10 с ReLU — собирается из слоёв как из кубиков:

```python local
import torch
from torch import nn

torch.manual_seed(0)
model = nn.Sequential(
    nn.Linear(64, 32),
    nn.ReLU(),
    nn.Linear(32, 10),
)
print(model)
x = torch.randn(3, 64)
logits = model(x)
print("logits:", logits.shape)
print("probabilities of the first example:", [round(v, 3) for v in torch.softmax(logits[0], dim=0).tolist()])

total = sum(p.numel() for p in model.parameters())
print("parameters:", total)                       # 2410, as in lesson 7.6
for name, p in model.named_parameters():
    print(f"  {name:10} {tuple(p.shape)}")
```

`model.parameters()` перечисляет все обучаемые тензоры модели — именно их получит оптимизатор. Число параметров совпало с нашей сетью из урока 7.6.

## Своя модель — класс

Когда сеть сложнее цепочки (несколько входов, обходные связи как в ResNet), модель пишут классом — наследником `nn.Module` (классы — часть 10 основного курса). В `__init__` создают слои, в `forward` описывают прямой проход; обратный PyTorch построит сам.

```python local
import torch
from torch import nn


class DigitNet(nn.Module):
    """Сеть 64 -> hidden -> 10 с обходной связью в скрытом слое (как в ResNet)."""

    def __init__(self, hidden=32):
        super().__init__()
        self.inp = nn.Linear(64, hidden)
        self.mid = nn.Linear(hidden, hidden)
        self.out = nn.Linear(hidden, 10)

    def forward(self, x):
        h = torch.relu(self.inp(x))
        h = h + torch.relu(self.mid(h))           # skip connection: y = x + f(x)
        return self.out(h)


torch.manual_seed(0)
net = DigitNet()
print(net)
print("output:", net(torch.randn(4, 64)).shape, " parameters:", sum(p.numel() for p in net.parameters()))
```

Слои, сохранённые как атрибуты `self.…`, модель находит сама: их параметры попадают в `net.parameters()`.

## Сохранить и загрузить

Обученную модель сохраняют как **state_dict** — словарь «имя параметра → тензор»:

```python local
import torch
from torch import nn

torch.manual_seed(0)
model = nn.Sequential(nn.Linear(4, 3), nn.ReLU(), nn.Linear(3, 2))
print("keys:", list(model.state_dict().keys()))
torch.save(model.state_dict(), "model.pt")

copy = nn.Sequential(nn.Linear(4, 3), nn.ReLU(), nn.Linear(3, 2))     # the same architecture, other weights
x = torch.randn(1, 4)
print("before loading the outputs are equal:", torch.allclose(model(x), copy(x)))
copy.load_state_dict(torch.load("model.pt"))
print("after loading:", torch.allclose(model(x), copy(x)))
```

Каждый пример учебника выполняется в своей временной папке, поэтому `model.pt` живёт только во время этого запуска; в своих программах путь к файлу выбираете вы. Сохраняются только числа, а не код модели: чтобы загрузить, нужно сначала создать модель той же архитектуры. Файлы `.pt` из интернета загружайте только из надёжных источников: старый формат PyTorch умел выполнять код при загрузке, поэтому `torch.load` по умолчанию принимает только тензоры и простые данные (`weights_only=True`).

```quiz
? Какой формы `weight` у `nn.Linear(64, 32)`?
+ (32, 64)
- (64, 32)
- (32,)
> PyTorch хранит (выходы, входы) и считает x @ W.T + b.

? Что нужно написать в своём классе-модели?
+ `__init__` со слоями и `forward` с прямым проходом
- `forward` и `backward`
- только `backward`
> Обратный проход PyTorch строит автоматически.

? Что возвращает `model.parameters()`?
+ все обучаемые тензоры модели
- число параметров
- выход модели
> Их передают оптимизатору.

? Что сохраняет `torch.save(model.state_dict(), …)`?
+ только веса — словарь имя → тензор
- код модели вместе с весами
- данные для обучения
> Для загрузки нужна модель той же архитектуры.
```

## Практика

````task
id: ai-ex-10-count-params
title: Собрать модель и сосчитать параметры
local: yes
---
В строке ввода — размеры слоёв через пробел, начиная со входа (например, `64 32 10`). Соберите `nn.Sequential` из `nn.Linear` между соседними размерами и `nn.ReLU()` между ними (после последнего линейного слоя ReLU нет). Напечатайте `layers L` (число модулей в Sequential), затем для каждого параметра `name shape` (форма через `x`, например `32x64`) и последней строкой `total T`.
---starter
import torch
from torch import nn

sizes = [int(v) for v in input().split()]
---solution
import torch
from torch import nn

sizes = [int(v) for v in input().split()]
layers = []
for i, (a, b) in enumerate(zip(sizes, sizes[1:])):
    layers.append(nn.Linear(a, b))
    if i < len(sizes) - 2:
        layers.append(nn.ReLU())
model = nn.Sequential(*layers)
print("layers", len(model))
for name, p in model.named_parameters():
    print(name, "x".join(str(s) for s in p.shape))
print("total", sum(p.numel() for p in model.parameters()))
---tests
stdin: 64 32 10
stdout:
layers 3
0.weight 32x64
0.bias 32
2.weight 10x32
2.bias 10
total 2410
===
stdin: 4 8 8 3
stdout:
layers 5
0.weight 8x4
0.bias 8
2.weight 8x8
2.bias 8
4.weight 3x8
4.bias 3
total 139
---hint
`nn.Sequential(*layers)` принимает модули списком через `*`. У `nn.ReLU` параметров нет, но в счёт модулей он входит.
````

````task
id: ai-ex-10-manual-linear
title: Проверить слой вручную
local: yes
---
Задайте веса слоя `nn.Linear(n_in, n_out)` из ввода и сверьте его выход с формулой. В первой строке — `n_in n_out`, далее `n_out` строк по `n_in` чисел (веса), строка сдвигов (`n_out` чисел), строка входа (`n_in` чисел). Запишите веса в слой внутри `torch.no_grad()` (`layer.weight.copy_(…)`, `layer.bias.copy_(…)`), напечатайте `layer:` и выход слоя, `formula:` и `W @ x + b` (по 3 знака, `+ 0.0`), и `equal True` / `equal False`.
---starter
import torch
from torch import nn

n_in, n_out = map(int, input().split())
W = torch.tensor([[float(v) for v in input().split()] for _ in range(n_out)])
b = torch.tensor([float(v) for v in input().split()])
x = torch.tensor([float(v) for v in input().split()])
layer = nn.Linear(n_in, n_out)
---solution
import torch
from torch import nn

n_in, n_out = map(int, input().split())
W = torch.tensor([[float(v) for v in input().split()] for _ in range(n_out)])
b = torch.tensor([float(v) for v in input().split()])
x = torch.tensor([float(v) for v in input().split()])
layer = nn.Linear(n_in, n_out)
with torch.no_grad():
    layer.weight.copy_(W)
    layer.bias.copy_(b)
out = layer(x).detach()
manual = W @ x + b
print("layer:", *[round(v, 3) + 0.0 for v in out.tolist()])
print("formula:", *[round(v, 3) + 0.0 for v in manual.tolist()])
print("equal", torch.allclose(out, manual))
---tests
stdin: 3 2\n1 0 -1\n0.5 0.5 0.5\n0 1\n2 3 4
stdout:
layer: -2.0 5.5
formula: -2.0 5.5
equal True
===
stdin: 2 1\n-1 2\n0.5\n1 1
stdout:
layer: 1.5
formula: 1.5
equal True
---hint
Веса — `(n_out, n_in)`, поэтому для одного входа выход — `W @ x + b`.
````
