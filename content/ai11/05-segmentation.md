---
id: ai-segmentation
title: Сегментация
summary: Класс для каждого пикселя; семантическая и экземплярная сегментация; кодировщик, декодер, обратная свёртка и обходные связи U-Net; маленькая U-Net на синтетических фигурах; IoU по классам; готовая LR-ASPP.
---

## Класс для каждого пикселя

Классификация отвечает «что на снимке», детекция — «что и в какой рамке». **Сегментация** отвечает для **каждого пикселя**: к какому классу он относится. Так врач видит точную границу опухоли на снимке, беспилотник — где дорога, а где тротуар, фоторедактор — где человек, а где фон.

- **Семантическая** сегментация: класс пикселя («человек», «дорога»); два человека рядом — одно пятно.
- **Экземплярная** (*instance*): ещё и номер объекта — «человек 1», «человек 2» (Mask R-CNN в torchvision).

Выход сегментирующей сети — тензор `(N, C, H, W)`: для каждого из `C` классов — карта размером с картинку. Класс пикселя — `argmax` по оси каналов, потеря — та же кросс-энтропия, только по всем пикселям сразу: `F.cross_entropy` принимает логиты `(N, C, H, W)` и метки `(N, H, W)`.

## U-Net

Свёрточная сеть с пулингом **уменьшает** карты (урок 9.3) — так она видит всё больше контекста, но теряет точное положение. Для сегментации карту нужно снова **увеличить** до размера картинки. **U-Net** (Роннебергер и др., 2015, для медицинских снимков):

- **кодировщик** (*encoder*): свёртки и пулинг, карта уменьшается, каналов больше;
- **декодер** (*decoder*): **обратная свёртка** `nn.ConvTranspose2d(…, 2, stride=2)` увеличивает карту вдвое — каждый пиксель «разворачивается» в окно 2 × 2 с обучаемыми весами;
- **обходные связи**: к каждому уровню декодера приклеивается (`torch.cat` по каналам) карта кодировщика того же размера — она приносит точные границы, потерянные при уменьшении.

На рисунке схема похожа на букву U — отсюда название.

```python local
import torch
from torch import nn

up = nn.ConvTranspose2d(16, 8, kernel_size=2, stride=2)
x = torch.zeros(1, 16, 8, 8)
print("transposed convolution:", tuple(x.shape), "->", tuple(up(x).shape))
skip = torch.zeros(1, 8, 16, 16)
print("with the skip connection:", tuple(torch.cat([up(x), skip], dim=1).shape))
```

## Учим U-Net на фигурах

Данные сделаем сами: серые картинки 32 × 32 с шумом, на них 1–3 круга и прямоугольника, светлых или тёмных; маска — 0 фон, 1 круг, 2 прямоугольник. Данных бесконечно много: каждая пачка — новые картинки. Отличить круг от прямоугольника по одному пикселю нельзя — сети нужно видеть фигуру целиком, поэтому в U-Net два уровня уменьшения.

```python local
import numpy as np
import cv2
import torch
from torch import nn
import matplotlib.pyplot as plt

torch.manual_seed(0)
rng = np.random.default_rng(0)


def sample(size=32):
    """Картинка с 1-3 фигурами и маска классов: 0 фон, 1 круг, 2 прямоугольник."""
    image = rng.uniform(0.3, 0.5) + rng.normal(0, 0.08, (size, size))
    mask = np.zeros((size, size), np.int64)
    for _ in range(rng.integers(1, 4)):
        brightness = rng.uniform(0.6, 1.0) if rng.random() < 0.5 else rng.uniform(0.0, 0.2)
        layer = np.zeros((size, size), np.uint8)
        if rng.random() < 0.5:
            cv2.circle(layer, (int(rng.integers(6, 26)), int(rng.integers(6, 26))), int(rng.integers(3, 7)), 1, -1)
            kind = 1
        else:
            x, y = int(rng.integers(0, 24)), int(rng.integers(0, 24))
            cv2.rectangle(layer, (x, y), (x + int(rng.integers(4, 9)), y + int(rng.integers(4, 9))), 1, -1)
            kind = 2
        image[layer > 0] = brightness + rng.normal(0, 0.08, int(layer.sum()))
        mask[layer > 0] = kind
    return image.astype(np.float32), mask


def batch(n):
    images, masks = zip(*(sample() for _ in range(n)))
    return torch.tensor(np.array(images)).unsqueeze(1), torch.tensor(np.array(masks))


def block(a, b):
    return nn.Sequential(nn.Conv2d(a, b, 3, padding=1), nn.BatchNorm2d(b), nn.ReLU(),
                         nn.Conv2d(b, b, 3, padding=1), nn.BatchNorm2d(b), nn.ReLU())


class TinyUNet(nn.Module):
    """U-Net с двумя уровнями: 32 -> 16 -> 8 -> 16 -> 32, обходные связи на каждом уровне."""

    def __init__(self, c=8, classes=3):
        super().__init__()
        self.enc1, self.enc2, self.bottom = block(1, c), block(c, 2 * c), block(2 * c, 4 * c)
        self.pool = nn.MaxPool2d(2)
        self.up2, self.dec2 = nn.ConvTranspose2d(4 * c, 2 * c, 2, stride=2), block(4 * c, 2 * c)
        self.up1, self.dec1 = nn.ConvTranspose2d(2 * c, c, 2, stride=2), block(2 * c, c)
        self.head = nn.Conv2d(c, classes, 1)

    def forward(self, x):
        e1 = self.enc1(x)                                   # 32 x 32
        e2 = self.enc2(self.pool(e1))                       # 16 x 16
        b = self.bottom(self.pool(e2))                      # 8 x 8
        d2 = self.dec2(torch.cat([self.up2(b), e2], dim=1))
        d1 = self.dec1(torch.cat([self.up1(d2), e1], dim=1))
        return self.head(d1)                                # (N, classes, 32, 32)


model = TinyUNet()
optimizer = torch.optim.Adam(model.parameters(), lr=0.003)
for step in range(1, 401):
    x, m = batch(32)
    optimizer.zero_grad()
    loss = nn.functional.cross_entropy(model(x), m)
    loss.backward()
    optimizer.step()
    if step in (1, 100, 400):
        print(f"step {step}: loss {loss.item():.3f}")

model.eval()
x, m = batch(200)
with torch.no_grad():
    pred = model(x).argmax(dim=1)
print(f"pixel accuracy {(pred == m).float().mean().item():.3f}")
for c, name in ((1, "circle"), (2, "rectangle")):
    inter = ((pred == c) & (m == c)).sum().item()
    union = ((pred == c) | (m == c)).sum().item()
    print(f"{name:9} IoU {inter / union:.3f}")

fig, axes = plt.subplots(3, 6, figsize=(12, 6.2))
for j in range(6):
    for ax, image, title in zip(axes[:, j], (x[j, 0], m[j], pred[j]), ("image", "truth", "network")):
        ax.imshow(image, cmap="gray" if title == "image" else "viridis", vmin=0, vmax=None if title == "image" else 2)
        ax.set_title(title)
        ax.axis("off")
plt.show()
```

Доля верных пикселей почти 99 % — но эта мера обманчива: фон занимает около 89 % пикселей, и ответ «всё — фон» уже дал бы 89 %. Поэтому сегментацию оценивают **IoU по каждому классу** — та же мера, что для рамок (урок 11.3), только для множеств пикселей; среднее по классам называется **mIoU**.

## Готовая сегментация: LR-ASPP

В torchvision есть сегментирующие сети, обученные на 20 классах набора Pascal VOC (люди, животные, транспорт, мебель…). Ответ — словарь, в `"out"` логиты `(N, 21, H, W)` (21-й класс — фон):

```python local
import torch
from PIL import Image
from torchvision.models import segmentation

weights = segmentation.LRASPP_MobileNet_V3_Large_Weights.DEFAULT
model = segmentation.lraspp_mobilenet_v3_large(weights=weights).eval()
categories = weights.meta["categories"]
print("classes:", categories[1:])

for name in ("china.png", "flower.png"):
    x = weights.transforms()(Image.open(name).convert("RGB")).unsqueeze(0)
    with torch.no_grad():
        p = model(x)["out"][0].softmax(dim=0)              # (21, H, W)
    labels = p.argmax(dim=0)
    best = p[1:].amax(dim=(1, 2)).argmax().item() + 1
    print(f"{name}: map {tuple(labels.shape)}, background pixels {(labels == 0).float().mean().item():.3f},"
          f" strongest other class: {categories[best]} (max probability {p[best].max().item():.2f})")
```

Вся картинка — «фон»: на наших снимках нет ни одного из 20 классов VOC. Самые сильные «подозрения» — поезд на дворце и птица на цветке, но и они не дотягивают до 0,5. Для своих классов сегментирующую сеть **дообучают** (урок 11.2) на своих размеченных масках.

```quiz
? Чем семантическая сегментация отличается от экземплярной?
+ семантическая даёт класс пикселя, экземплярная ещё и различает отдельные объекты одного класса
- семантическая работает только с людьми
- экземплярная не использует нейросети
> Два человека рядом: одно пятно или «человек 1» и «человек 2».

? Зачем в U-Net обходные связи?
+ приносят из кодировщика точные границы, потерянные при уменьшении карт
- ускоряют обучение вдвое
- уменьшают число параметров
> Декодер склеивает свою карту с картой кодировщика того же размера.

? Что делает `nn.ConvTranspose2d(C, F, 2, stride=2)`?
+ увеличивает карту вдвое по каждой стороне с обучаемыми весами
- уменьшает карту вдвое
- меняет только число каналов
> Каждый пиксель разворачивается в окно 2 × 2.

? Почему доля верных пикселей — плохая мера для сегментации?
+ фон занимает большую часть картинки, и даже ответ «всё фон» даёт высокую долю
- её нельзя посчитать
- она всегда равна 1
> Поэтому смотрят IoU по классам.
```

## Практика

````task
id: ai-ex-11-mask-iou
title: IoU по классам
local: yes
---
В первой строке ввода — `H W C` (размер масок и число классов), далее `H` строк настоящей маски и `H` строк предсказанной (номера классов через пробел). Для каждого класса `c` от 0 до `C − 1` напечатайте `class c: IoU X` (3 знака) или `class c: absent`, если класса нет ни в одной маске. Затем `mIoU M` — среднее по присутствующим классам и `pixel accuracy A` (3 знака).
---starter
import torch

H, W, C = map(int, input().split())
truth = torch.tensor([[int(v) for v in input().split()] for _ in range(H)])
pred = torch.tensor([[int(v) for v in input().split()] for _ in range(H)])
---solution
import torch

H, W, C = map(int, input().split())
truth = torch.tensor([[int(v) for v in input().split()] for _ in range(H)])
pred = torch.tensor([[int(v) for v in input().split()] for _ in range(H)])
ious = []
for c in range(C):
    inter = ((pred == c) & (truth == c)).sum().item()
    union = ((pred == c) | (truth == c)).sum().item()
    if union == 0:
        print(f"class {c}: absent")
        continue
    ious.append(inter / union)
    print(f"class {c}: IoU {round(inter / union, 3)}")
print("mIoU", round(sum(ious) / len(ious), 3))
print("pixel accuracy", round((pred == truth).float().mean().item(), 3))
---tests
stdin: 3 4 3\n0 0 1 1\n0 0 1 1\n2 2 0 0\n0 1 1 1\n0 0 1 1\n2 0 0 0
stdout:
class 0: IoU 0.714
class 1: IoU 0.8
class 2: IoU 0.5
mIoU 0.671
pixel accuracy 0.833
===
stdin: 2 2 3\n0 0\n0 1\n0 0\n0 0
stdout:
class 0: IoU 0.75
class 1: IoU 0.0
class 2: absent
mIoU 0.375
pixel accuracy 0.75
---hint
IoU класса — `|пересечение| / |объединение|` масок `pred == c` и `truth == c`.
````

````task
id: ai-ex-11-upsample
title: Размеры в U-Net
local: yes
---
В строке ввода — размер входа `S` (квадрат), число уровней `L` и базовое число каналов `c`. Кодировщик: на уровне `i` (с 0) — `c·2^i` каналов, после каждого уровня кроме последнего — пулинг вдвое. Декодер поднимается обратно `nn.ConvTranspose2d(…, 2, stride=2)`, и к результату приклеивается карта кодировщика. Постройте настоящие слои `ConvTranspose2d` и пропустите через них тензоры нулей; печатайте `encoder i: channels x size` для кодировщика (без свёрток — просто размеры) и `decoder i: up -> A, after cat -> B channels` для каждого подъёма, где размеры получены от настоящего слоя.
---starter
import torch
from torch import nn

S, L, c = map(int, input().split())
---solution
import torch
from torch import nn

S, L, c = map(int, input().split())
sizes, channels = [], []
size = S
for i in range(L):
    sizes.append(size)
    channels.append(c * 2 ** i)
    print(f"encoder {i}: {channels[i]} x {size}")
    if i < L - 1:
        size //= 2
x = torch.zeros(1, channels[-1], sizes[-1], sizes[-1])
for i in range(L - 2, -1, -1):
    up = nn.ConvTranspose2d(x.shape[1], channels[i], 2, stride=2)
    y = up(x)
    skip = torch.zeros(1, channels[i], sizes[i], sizes[i])
    x = torch.cat([y, skip], dim=1)
    print(f"decoder {i}: up -> {tuple(y.shape[1:])}, after cat -> {x.shape[1]} channels")
---tests
stdin: 32 3 8
stdout:
encoder 0: 8 x 32
encoder 1: 16 x 16
encoder 2: 32 x 8
decoder 1: up -> (16, 16, 16), after cat -> 32 channels
decoder 0: up -> (8, 32, 32), after cat -> 16 channels
===
stdin: 64 4 4
stdout:
encoder 0: 4 x 64
encoder 1: 8 x 32
encoder 2: 16 x 16
encoder 3: 32 x 8
decoder 2: up -> (16, 16, 16), after cat -> 32 channels
decoder 1: up -> (8, 32, 32), after cat -> 16 channels
decoder 0: up -> (4, 64, 64), after cat -> 8 channels
---hint
Обратная свёртка с ядром 2 и шагом 2 даёт размер `2·n`; каналов после склейки — сумма каналов подъёма и обходной связи.
````
