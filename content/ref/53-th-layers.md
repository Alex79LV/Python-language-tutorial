---
id: th-layers
title: Слои и модель
branch: ml
group: PyTorch
track: ai
summary: Свой класс модели, последовательность слоёв, полносвязные, свёрточные, нормализация, Dropout, рекуррентные и внимание.
---

Первая ось входа — всегда пачка. Размеры слоёв должны сходиться; при ошибке `mat1 and mat2 shapes cannot be multiplied` напечатайте `x.shape` перед слоем, на котором она случилась.

## nn.Module — своя модель {#module}

```python norun
class Net(nn.Module):
    def __init__(self): super().__init__(); ...
    def forward(self, x): ...
```

Слои создают в `__init__` и записывают в `self`, вычисления — в `forward`. Вызывают `model(x)`, а не `model.forward(x)`. Слои в обычном списке Python модель **не видит**, и они не учатся: нужен `nn.ModuleList`. Постоянный тензор без обучения — `self.register_buffer("mean", ...)`.

```python local
import torch
from torch import nn


class Net(nn.Module):
    def __init__(self, inputs, hidden, classes):
        super().__init__()                       # without it the layers cannot be assigned
        self.first = nn.Linear(inputs, hidden)
        self.last = nn.Linear(hidden, classes)
        self.lost = [nn.Linear(5, 5)]            # a plain list: these weights are not registered

    def forward(self, x):
        return self.last(torch.relu(self.first(x)))


model = Net(4, 16, 3)
print(model(torch.zeros(2, 4)).shape)
print([name for name, p in model.named_parameters()])
```

## nn.Sequential, nn.ModuleList — слои подряд {#sequential}

```python norun
nn.Sequential(nn.Linear(4, 16), nn.ReLU(), nn.Linear(16, 3))
nn.ModuleList([nn.Linear(8, 8) for _ in range(3)])
```

`Sequential` сам передаёт выход слоя на вход следующего. `ModuleList` только хранит: порядок вызова пишете в `forward`. Если нужны разветвления или обход слоя (`x + block(x)`), берите `nn.Module`.

```python local
import torch
from torch import nn

model = nn.Sequential(nn.Flatten(), nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 10))
x = torch.zeros(5, 1, 8, 8)
for layer in model:
    x = layer(x)
    print(f"{type(layer).__name__:8} {tuple(x.shape)}")
```

## model.parameters, model.named_parameters, a.numel — сколько весов {#params}

```python norun
sum(p.numel() for p in model.parameters())
```

Один вес `float32` — 4 байта. При обучении памяти нужно в несколько раз больше: градиенты, состояние оптимизатора и промежуточные результаты.

```python local
from torch import nn

model = nn.Sequential(nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 10))
for name, p in model.named_parameters():
    print(f"{name:9} {tuple(p.shape)} {p.numel()}")
total = sum(p.numel() for p in model.parameters())
print(total, "weights,", total * 4, "bytes")
```

## nn.Linear — полносвязный слой {#linear}

```python norun
nn.Linear(in_features, out_features, bias=True)
```

`x @ weight.T + bias`; меняет только последнюю ось. Форма весов — `(выходы, входы)`. Если следом стоит `BatchNorm`, сдвиг лишний: `bias=False`.

```python local
import torch
from torch import nn

layer = nn.Linear(3, 2)
x = torch.randn(5, 3)
print(layer.weight.shape, layer(x).shape, layer(torch.zeros(7, 5, 3)).shape)
print(torch.allclose(layer(x), x @ layer.weight.T + layer.bias))
```

## nn.ReLU, nn.GELU, nn.LeakyReLU, nn.Sigmoid, nn.Tanh — функции активации {#activation}

```python norun
nn.ReLU()              # as a layer
torch.relu(x)          # as a function
```

Без них несколько слоёв равны одному. Внутри сети — `ReLU`, в трансформерах — `GELU`. `Sigmoid` и `Softmax` после последнего слоя обычно **не ставят**: они уже внутри функции ошибки (см. [`F.cross_entropy`](#/ref/th-loss/ce)).

```python local
import torch
from torch import nn

x = torch.tensor([-2.0, 0.0, 2.0])
for f in (nn.ReLU(), nn.LeakyReLU(0.1), nn.GELU(), nn.Sigmoid(), nn.Tanh()):
    print(f"{type(f).__name__:9}", [round(v, 3) for v in f(x).tolist()])
```

## nn.Conv2d — свёртка {#conv}

```python norun
nn.Conv2d(in_channels, out_channels, kernel_size, stride=1, padding=0, groups=1, bias=True)
```

Вход — `(пачка, каналы, высота, ширина)`. Размер выхода: `(n + 2·padding − kernel) // stride + 1`. Чтобы размер не менялся, при ядре 3 берут `padding=1` (или `padding="same"` при шаге 1). `groups=in_channels` — отдельный фильтр на канал: намного меньше весов.

```python local
import torch
from torch import nn

x = torch.zeros(1, 16, 32, 32)
for layer in (nn.Conv2d(16, 32, 3), nn.Conv2d(16, 32, 3, padding=1), nn.Conv2d(16, 32, 3, stride=2, padding=1),
              nn.Conv2d(16, 16, 3, padding=1, groups=16)):
    print(tuple(layer(x).shape), sum(p.numel() for p in layer.parameters()), "weights")
```

## nn.MaxPool2d, nn.AvgPool2d, nn.AdaptiveAvgPool2d — уменьшить снимок {#pool}

```python norun
nn.MaxPool2d(2)              # stride equals the kernel by default
nn.AdaptiveAvgPool2d(1)      # any size -> 1 x 1
```

Весов нет. `AdaptiveAvgPool2d(1)` перед последним слоем позволяет подавать снимки любого размера.

```python local
import torch
from torch import nn

print(nn.MaxPool2d(2)(torch.tensor([[[[1.0, 5.0], [3.0, 2.0]]]])).item())
head = nn.Sequential(nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Linear(8, 3))
for size in (16, 50):
    print(size, head(torch.zeros(1, 8, size, size)).shape)
```

## nn.BatchNorm1d, nn.BatchNorm2d, nn.LayerNorm — нормализация {#norm}

```python norun
nn.BatchNorm2d(channels)
nn.LayerNorm(features)
```

`BatchNorm` выравнивает каждый канал по пачке; при `train()` берёт среднее пачки, при `eval()` — накопленное. Поэтому в `train()` пачка из одного объекта даёт ошибку или плохой ответ. `LayerNorm` считает внутри одного объекта, от пачки не зависит — его берут в трансформерах.

```python local
import torch
from torch import nn

torch.manual_seed(0)
x = torch.randn(64, 4) * 10 + 50
norm = nn.BatchNorm1d(4)
print("train:", norm(x).mean().abs().item() < 1e-4, " mean of one batch in memory:", norm.running_mean.mean().round().item())
norm.eval()
print("eval after one batch:", norm(x).mean().item() > 1)      # the running mean has not caught up yet
print("LayerNorm rows:", nn.LayerNorm(4)(x).mean(dim=1).abs().max().item() < 1e-4)
```

## nn.Dropout — случайно выключать нейроны {#dropout}

```python norun
nn.Dropout(p=0.5)
```

При обучении обнуляет долю `p` чисел, остальные делит на `1 − p`, чтобы сумма в среднем не изменилась. При `model.eval()` не делает ничего. Забытый `eval()` — ответы, которые меняются от вызова к вызову.

```python local
import torch
from torch import nn

torch.manual_seed(0)
drop = nn.Dropout(0.5)
x = torch.ones(1000)
out = drop(x)
print("values:", sorted(set(out.tolist())), " mean near 1:", abs(out.mean().item() - 1) < 0.1)
drop.eval()
print("eval:", torch.equal(drop(x), x))
```

## nn.ConvTranspose2d, F.interpolate, nn.Upsample — увеличить снимок {#upsample}

```python norun
nn.ConvTranspose2d(in_channels, out_channels, kernel_size=2, stride=2)
F.interpolate(x, scale_factor=2, mode="bilinear", align_corners=False)
```

`ConvTranspose2d` учится увеличивать, `interpolate` — просто растягивает. Обучаемый слой с ядром, которое не делится на шаг, оставляет узор «шахматная доска». Маски с номерами классов растягивают только `mode="nearest"`.

```python local
import torch
import torch.nn.functional as F
from torch import nn

x = torch.tensor([[[[1.0, 3.0]]]])
print(F.interpolate(x, scale_factor=2, mode="nearest")[0, 0, 0].tolist())
print(F.interpolate(x, scale_factor=2, mode="bilinear", align_corners=False)[0, 0, 0].tolist())
print(nn.ConvTranspose2d(8, 4, 2, stride=2)(torch.zeros(1, 8, 16, 16)).shape)
```

## nn.Embedding — номер в вектор {#embedding}

```python norun
nn.Embedding(num_embeddings, embedding_dim, padding_idx=None)
```

Таблица, из которой по номеру слова берётся строка; строки учатся. На входе — `int64`, номера от 0 до `num_embeddings − 1`, иначе `IndexError`. Строка `padding_idx` остаётся нулевой: ею дополняют короткие тексты.

```python local
import torch
from torch import nn

table = nn.Embedding(100, 8, padding_idx=0)
tokens = torch.tensor([[5, 17, 0], [5, 0, 0]])
vectors = table(tokens)
print(vectors.shape, torch.equal(vectors[0, 0], vectors[1, 0]), vectors[1, 2].abs().sum().item())
```

## nn.LSTM, nn.GRU, nn.RNN — последовательности {#lstm}

```python norun
nn.LSTM(input_size, hidden_size, num_layers=1, batch_first=False, bidirectional=False, dropout=0)
output, (h, c) = lstm(x)
```

По умолчанию первая ось — **время**, а не пачка: почти всегда пишут `batch_first=True`. `output` — состояния на всех шагах, `h` — последнее для каждого слоя, форма `(слои, пачка, hidden)` при любом `batch_first`. У `GRU` и `RNN` вторая часть ответа — одно `h`.

```python local
import torch
from torch import nn

lstm = nn.LSTM(3, 16, batch_first=True)
x = torch.randn(4, 20, 3)                         # 4 records, 20 steps, 3 sensors
output, (h, c) = lstm(x)
print(output.shape, h.shape)
print(torch.allclose(output[:, -1], h[-1]))
```

## nn.MultiheadAttention, F.scaled_dot_product_attention, nn.TransformerEncoderLayer — внимание {#attention}

```python norun
nn.MultiheadAttention(embed_dim, num_heads, batch_first=False)
F.scaled_dot_product_attention(q, k, v, attn_mask=None, is_causal=False)
nn.TransformerEncoderLayer(d_model, nhead, dim_feedforward=2048, batch_first=False, norm_first=False)
```

`embed_dim` должен делиться на `num_heads`. `is_causal=True` запрещает смотреть на следующие слова. Осторожно с логической маской: у `scaled_dot_product_attention` `True` — «**можно** смотреть», а у `MultiheadAttention` — «**нельзя**».

```python local
import torch
import torch.nn.functional as F
from torch import nn

x = torch.randn(2, 5, 32)                         # batch, words, features
attention = nn.MultiheadAttention(32, 4, batch_first=True)
out, weights = attention(x, x, x)
print(out.shape, weights.shape, torch.allclose(weights.sum(-1), torch.ones(2, 5)))

changed = x.clone()
changed[:, -1] += 1.0                             # change only the last word
a = F.scaled_dot_product_attention(x, x, x, is_causal=True)
b = F.scaled_dot_product_attention(changed, changed, changed, is_causal=True)
print("earlier words did not notice:", torch.allclose(a[:, :-1], b[:, :-1]))
print(nn.TransformerEncoderLayer(32, 4, 64, batch_first=True)(x).shape)
```

## nn.init.kaiming_normal_, nn.init.xavier_uniform_, nn.init.zeros_ — начальные веса {#init}

```python norun
nn.init.kaiming_normal_(layer.weight, nonlinearity="relu")
model.apply(init_function)
```

Обычно хватает умолчаний. Имя с подчёркиванием на конце — меняет тензор **на месте**. `model.apply(f)` вызывает `f` для каждого вложенного слоя. Одинаковые веса (все нули) ставить нельзя: нейроны останутся копиями друг друга; нулями заполняют только сдвиги.

```python local
import torch
from torch import nn


def init(layer):
    if isinstance(layer, nn.Linear):
        nn.init.kaiming_normal_(layer.weight, nonlinearity="relu")
        nn.init.zeros_(layer.bias)


torch.manual_seed(0)
model = nn.Sequential(nn.Linear(512, 512), nn.ReLU(), nn.Linear(512, 10))
model.apply(init)
print(model[0].bias.abs().sum().item(), abs(model[0].weight.std().item() - (2 / 512) ** 0.5) < 0.001)
```
