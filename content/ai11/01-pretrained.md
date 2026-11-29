---
id: ai-pretrained
title: Готовые модели
summary: torchvision.models и предобученные веса ImageNet; подготовка картинки — размер, вырезка, нормировка; top-5 ответов; модель знает только свои классы и отвечает всегда.
---

> [!NOTE]
> Примеры этой части выполняет **локальный Python** с PyTorch и `torchvision`. Веса моделей скачиваются один раз при первом запуске (MobileNetV3-Small — 10 МБ, SSDLite320 — 14 МБ, LR-ASPP — 13 МБ) в кэш `%USERPROFILE%\.cache\torch`. Установка пакета: `py -3.14 -m pip install torchvision`.

## Чужие сети на своих задачах

Обучать большую сеть с нуля — дни на сотнях видеокарт и миллионы размеченных снимков. Поэтому почти всегда начинают с **готовой** (предобученной) сети. Классический набор для предобучения — **ImageNet**: 1,2 миллиона фотографий 1000 классов, от «щегла» до «дворца». Сеть, научившаяся различать эти классы, умеет видеть края, текстуры, части предметов — и это знание пригодится и для других задач (урок 11.2).

В `torchvision.models` собраны десятки архитектур с весами. Возьмём **MobileNetV3-Small** (2019) — сеть для телефонов: 2,5 миллиона параметров, работает быстро даже на процессоре.

```python local
import torch
from torchvision import models

weights = models.MobileNet_V3_Small_Weights.DEFAULT       # weights trained on ImageNet
model = models.mobilenet_v3_small(weights=weights).eval()
categories = weights.meta["categories"]
print("classes:", len(categories), " examples:", categories[:3], "...", categories[698])
print("parameters:", sum(p.numel() for p in model.parameters()))
print("preprocessing:", weights.transforms())
```

## Подготовка картинки

Сеть ждёт картинку **в том же виде**, в каком видела при обучении. У весов есть свои преобразования `weights.transforms()`:

1. уменьшить так, чтобы короткая сторона стала 256 пикселей;
2. вырезать центр 224 × 224;
3. перевести в тензор `(3, 224, 224)` с яркостями 0…1;
4. **нормировать** каждый канал: вычесть среднее и разделить на разброс, посчитанные по ImageNet (`mean=[0.485, 0.456, 0.406]`, `std=[0.229, 0.224, 0.225]`) — урок 6.2.

Забытая нормировка или другой порядок каналов (BGR из OpenCV вместо RGB!) не дают ошибки — сеть просто начинает отвечать хуже. Это частая тихая ошибка.

```python local
import torch
from PIL import Image
from torchvision import models

weights = models.MobileNet_V3_Small_Weights.DEFAULT
model = models.mobilenet_v3_small(weights=weights).eval()
categories = weights.meta["categories"]
prepare = weights.transforms()

for name in ("china.png", "flower.png", "shapes.png"):
    image = Image.open(name).convert("RGB")
    x = prepare(image).unsqueeze(0)                        # a batch of one: (1, 3, 224, 224)
    with torch.no_grad():
        p = model(x).softmax(dim=1)[0]
    top = p.topk(3)
    answers = ", ".join(f"{categories[i]} {v:.2f}" for v, i in zip(top.values.tolist(), top.indices.tolist()))
    print(f"{name:11} -> {answers}")
```

Что получилось:

- **Дворец** сеть узнала: «монастырь», «дворец», «замок» — три близких класса почти поровну. Ответы ImageNet часто такие: классы бывают очень похожи, поэтому качество меряют **top-5** — попал ли правильный класс в пять лучших.
- **Георгин** — «артишок» и «пчелиные соты». Ошибка? Скорее нет: георгина среди 1000 классов ImageNet просто **нет**, и сеть выбрала то, что больше всего похоже (сложенные «чешуйки»). Модель знает только свои классы.
- **Цветные фигуры** — «ноутбук», «конверт»… Сеть никогда не видела таких картинок и всё равно уверенно отвечает: softmax **всегда** раздаёт вероятности по своим классам, ответа «не знаю» у неё нет.

Эти два свойства — только свои классы и ответ всегда — главные ограничения любой обученной сети. О том, как они ломают работу в реальном мире, — урок 11.6.

```quiz
? Почему почти всегда начинают с предобученной сети?
+ обучение с нуля требует огромных данных и вычислений, а готовая сеть уже умеет видеть края, текстуры и части предметов
- предобученные сети всегда точнее
- так требует PyTorch
> Её знание переносят на свою задачу (урок 11.2).

? Что будет, если подать картинку без нормировки ImageNet?
+ ошибки не будет, но ответы станут хуже
- программа упадёт
- ничего не изменится
> Тихая ошибка: числа на входе не такие, к каким привыкла сеть.

? Что такое точность top-5?
+ доля снимков, у которых правильный класс среди пяти самых вероятных ответов
- точность на пяти снимках
- точность пяти моделей
> Удобна, когда классы очень похожи.

? Может ли классификатор ImageNet ответить «не знаю»?
- да, если вероятность мала
+ нет, softmax всегда распределяет вероятность по его 1000 классов
> Даже на картинке, совсем не похожей на обучающие.
```

## Практика

````task
id: ai-ex-11-preprocess
title: Подготовить картинку вручную
local: yes
---
Повторите преобразования `MobileNet_V3_Small_Weights.DEFAULT.transforms()` вручную для `china.png` и сверьте результат. Шаги: `TF.resize(image, 256)` (короткая сторона 256, `torchvision.transforms.functional as TF`), `TF.center_crop(…, 224)`, `TF.to_tensor`, затем нормировка средними и разбросами ImageNet. Напечатайте `size after resize W H` (размер картинки PIL), `tensor shape …`, среднее тензора по каждому каналу (3 знака) и `same as transforms: True/False` — `torch.allclose(…, atol=1e-5)` с результатом `weights.transforms()`.
---starter
import torch
from PIL import Image
from torchvision import models
import torchvision.transforms.functional as TF

weights = models.MobileNet_V3_Small_Weights.DEFAULT
image = Image.open("china.png").convert("RGB")
mean = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
---solution
import torch
from PIL import Image
from torchvision import models
import torchvision.transforms.functional as TF

weights = models.MobileNet_V3_Small_Weights.DEFAULT
image = Image.open("china.png").convert("RGB")
mean = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
resized = TF.resize(image, 256)
print("size after resize", *resized.size)
x = (TF.to_tensor(TF.center_crop(resized, 224)) - mean) / std
print("tensor shape", *x.shape)
print("channel means:", *[round(v, 3) for v in x.mean(dim=(1, 2)).tolist()])
print("same as transforms:", torch.allclose(x, weights.transforms()(image), atol=1e-5))
---tests
stdin:
stdout:
size after resize 383 256
tensor shape 3 224 224
channel means: 0.424 0.503 0.654
same as transforms: True
---hint
`TF.resize(image, 256)` с одним числом меняет **короткую** сторону, сохраняя пропорции: 640 × 427 → 383 × 256 (длинная сторона округляется вниз).
````

````task
id: ai-ex-11-topk
title: Пять лучших ответов
local: yes
---
В первой строке ввода — `k`, во второй — логиты (выходы сети до softmax) через пробел, в третьей — номер правильного класса. Посчитайте softmax (`torch.softmax`), напечатайте `k` лучших классов строками `rank r: class c p P` (P — 3 знака) и `top-1 hit yes/no`, `top-k hit yes/no`.
---starter
import torch

k = int(input())
logits = torch.tensor([float(v) for v in input().split()])
true = int(input())
---solution
import torch

k = int(input())
logits = torch.tensor([float(v) for v in input().split()])
true = int(input())
p = torch.softmax(logits, dim=0)
top = p.topk(k)
for r, (v, c) in enumerate(zip(top.values.tolist(), top.indices.tolist()), start=1):
    print(f"rank {r}: class {c} p {round(v, 3)}")
print("top-1 hit", "yes" if top.indices[0].item() == true else "no")
print(f"top-{k} hit", "yes" if true in top.indices.tolist() else "no")
---tests
stdin: 3\n1 3 2 0.5 2.9\n4
stdout:
rank 1: class 1 p 0.402
rank 2: class 4 p 0.363
rank 3: class 2 p 0.148
top-1 hit no
top-3 hit yes
===
stdin: 2\n0 0 5 1\n0
stdout:
rank 1: class 2 p 0.969
rank 2: class 3 p 0.018
top-1 hit no
top-2 hit no
---hint
`p.topk(k)` возвращает пару: `.values` — вероятности, `.indices` — номера классов, по убыванию.
````
