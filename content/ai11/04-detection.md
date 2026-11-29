---
id: ai-detection
title: Детекторы объектов
summary: Свой детектор цифр — классификатор с классом «фон», скользящее окно и NMS; готовый детектор SSDLite и формат его ответа; как устроены SSD, Faster R-CNN и YOLO.
---

## Детектор из классификатора

Самый прямой путь к детектору: научить классификатор отвечать не только «какая цифра», но и «**здесь ничего нет**» (класс «фон»), а потом приложить его к **каждому** месту картинки — скользящим окном, как шаблон в уроке 5.5. Окна с уверенным ответом «цифра» — находки; NMS (урок 11.3) оставляет по одной на объект.

Соберём его для цифр `load_digits`: холст 24 × 48, на нём три цифры в случайных местах. Обучающие примеры класса «фон» — окна холста, далёкие от всех цифр (пустые или с краешком цифры).

```python local
import numpy as np
import torch
from torch import nn
from torchvision.ops import nms, box_iou
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

torch.manual_seed(0)
rng = np.random.default_rng(0)
digits = load_digits()
images = (digits.images / 16).astype(np.float32)
train_idx, test_idx = train_test_split(np.arange(len(digits.target)), test_size=0.25,
                                       random_state=0, stratify=digits.target)


def canvas_with_digits(indices, h=24, w=48):
    """Холст h x w с цифрами в случайных местах без перекрытия; рамки (x1, y1, x2, y2, цифра)."""
    canvas, boxes = np.zeros((h, w), np.float32), []
    for i in indices:
        for _ in range(100):
            y, x = int(rng.integers(0, h - 7)), int(rng.integers(0, w - 7))
            if all(x + 8 <= b[0] or b[2] <= x or y + 8 <= b[1] or b[3] <= y for b in boxes):
                canvas[y:y + 8, x:x + 8] = images[i]
                boxes.append((x, y, x + 8, y + 8, int(digits.target[i])))
                break
    return canvas, boxes


# training windows: the digits themselves (classes 0-9) and background windows (class 10)
X, y = list(images[train_idx]), list(digits.target[train_idx])
for _ in range(3000):
    canvas, boxes = canvas_with_digits(rng.choice(train_idx, 3, replace=False))
    yy, xx = int(rng.integers(0, 17)), int(rng.integers(0, 41))
    if all(max(abs(xx - b[0]), abs(yy - b[1])) >= 3 for b in boxes):
        X.append(canvas[yy:yy + 8, xx:xx + 8])
        y.append(10)
X, y = torch.tensor(np.array(X)).unsqueeze(1), torch.tensor(y)
print("training windows:", len(y), " of them background:", int((y == 10).sum()))

model = nn.Sequential(nn.Conv2d(1, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
                      nn.Conv2d(16, 32, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
                      nn.Flatten(), nn.Linear(32 * 2 * 2, 11))
optimizer = torch.optim.Adam(model.parameters(), lr=0.005)
for epoch in range(15):
    order = torch.randperm(len(y))
    for start in range(0, len(y), 64):
        idx = order[start:start + 64]
        optimizer.zero_grad()
        nn.functional.cross_entropy(model(X[idx]), y[idx]).backward()
        optimizer.step()
model.eval()


def detect(canvas, min_score=0.9, iou_threshold=0.3):
    """Скользящее окно 8 x 8 с шагом 1 -> уверенные «цифры» -> NMS. Рамки, уверенности, цифры."""
    windows = torch.tensor(canvas)[None, None].unfold(2, 8, 1).unfold(3, 8, 1)     # (1, 1, rows, cols, 8, 8)
    rows, cols = windows.shape[2], windows.shape[3]
    with torch.no_grad():
        p = model(windows.reshape(-1, 1, 8, 8)).softmax(dim=1)
    score, label = p[:, :10].max(dim=1)                  # the best digit class of every window
    pos = torch.arange(rows * cols)
    xs, ys = pos % cols, torch.div(pos, cols, rounding_mode="floor")
    boxes = torch.stack([xs, ys, xs + 8, ys + 8], dim=1).float()
    sure = score > min_score
    keep = nms(boxes[sure], score[sure], iou_threshold)
    return boxes[sure][keep], score[sure][keep], label[sure][keep], int(sure.sum())


canvas, truth = canvas_with_digits(rng.choice(test_idx, 3, replace=False))
boxes, scores, labels, sure = detect(canvas)
print("true digits:", [(b[4], b[:4]) for b in truth])
print(f"{sure} confident windows -> after NMS {len(boxes)}:")
for b, s, l in zip(boxes.int().tolist(), scores.tolist(), labels.tolist()):
    print(f"  digit {l} at {b}, score {s:.2f}")

found = total = false = 0
for _ in range(50):
    canvas, truth = canvas_with_digits(rng.choice(test_idx, 3, replace=False))
    boxes, scores, labels, _ = detect(canvas)
    t_boxes = torch.tensor([b[:4] for b in truth], dtype=torch.float32)
    ious = box_iou(boxes, t_boxes) if len(boxes) else torch.zeros(0, len(truth))
    found += sum(bool(((ious[:, j] >= 0.5) & (labels == b[4])).any()) for j, b in enumerate(truth))
    false += int((ious.max(dim=1).values < 0.5).sum()) if len(boxes) else 0
    total += len(truth)
print(f"50 test canvases: found {found} of {total} digits, false boxes {false}")
```

Классификатор с классом «фон», скользящее окно и NMS — и детектор находит почти все цифры. Так работали первые детекторы (детектор Хаара в уроке 5.6 — тоже скользящее окно). Слабые места видны сразу: окно одного размера (большую цифру не найдёт), а классификатор вызывается для каждого из сотен окон — на фото в миллионы пикселей это очень медленно.

## Готовый детектор: SSDLite

Современные детекторы делают всё **за один проход** сети. **SSD** (*Single Shot Detector*, 2016): свёрточная сеть выдаёт карту признаков, и в **каждой** её клетке маленькие свёрточные «головы» предсказывают для нескольких заготовленных рамок разной формы (*anchor boxes*) поправки к их положению и вероятности классов. Скользящее окно никуда не делось — его делает сама свёртка, и сразу для всех мест и размеров. В torchvision есть SSDLite с MobileNetV3, обученный на **COCO** — 80 классов: люди, животные, транспорт, мебель, еда…

```python local
import torch
from PIL import Image
from torchvision.models import detection

weights = detection.SSDLite320_MobileNet_V3_Large_Weights.DEFAULT
model = detection.ssdlite320_mobilenet_v3_large(weights=weights).eval()
categories = weights.meta["categories"]
names = [c for c in categories if c not in ("__background__", "N/A")]      # the list keeps placeholders for unused ids
print("COCO classes:", len(names), " examples:", names[:5])

image = Image.open("shapes.png").convert("RGB")
with torch.no_grad():
    out = model([weights.transforms()(image)])[0]       # a list of images in, a list of dicts out
print("keys:", list(out.keys()), " boxes:", tuple(out["boxes"].shape))
for box, label, score in zip(out["boxes"], out["labels"], out["scores"]):
    if score > 0.3:
        print(f"  {categories[label]:10} {score:.2f} at {box.round().int().tolist()}")
```

Детектор принимает **список** картинок любого размера, а возвращает для каждой словарь: `boxes` (в пикселях исходной картинки, формат `xyxy`), `labels`, `scores` — уже после NMS. Порог уверенности выбираем сами.

На наших фигурах он «нашёл» знаки «стоп», зонтики и воздушного змея: красный круг для него — почти наверняка знак «стоп» (уверенность 0,98). Всё логично: в COCO нет класса «красный круг», а красные круглые предметы на снимках COCO — это как раз знаки. Детектор, как и классификатор (урок 11.1), видит мир только через свои классы. На фотографиях дворца и цветка он не находит ничего уверенного: ни людей, ни машин, ни животных там нет.

## Семейства детекторов

| Семейство | Идея | Особенность |
|---|---|---|
| R-CNN, Fast/Faster R-CNN (2014–2015) | сначала предложить области «тут что-то есть», потом классифицировать каждую | точные, медленнее; Faster R-CNN — в torchvision |
| SSD (2016), RetinaNet (2017) | один проход: заготовленные рамки на картах признаков разного масштаба | быстрые; SSDLite — для телефонов |
| YOLO (2016–…) | один проход, сетка клеток, каждая предсказывает рамки | очень быстрые, популярны во встраиваемых системах; ставятся отдельным пакетом (`ultralytics`) |
| DETR (2020) | трансформер предсказывает набор рамок сразу, без NMS | современная линия |

```quiz
? Зачем детектору класс «фон»?
+ чтобы окно без объекта получало ответ «здесь ничего нет», а не случайную цифру
- чтобы ускорить обучение
- чтобы найти больше объектов
> Иначе классификатор назовёт цифрой любое окно.

? Почему детектор скользящим окном медленный?
+ классификатор вызывается для каждого из множества окон, и для каждого размера отдельно
- из-за NMS
- из-за класса «фон»
> SSD и YOLO делают всё за один проход сети.

? Что такое anchor boxes в SSD?
+ заготовленные рамки разной формы в каждой клетке карты признаков; сеть предсказывает к ним поправки
- рамки, нарисованные человеком
- рамки после NMS
> Так один проход сети покрывает все места и размеры.

? Почему SSDLite назвал красный круг знаком «стоп»?
+ в его 80 классах COCO нет «красного круга», а красное и круглое на снимках COCO — обычно знак «стоп»
- он ошибся из-за плохих весов
- на картинке действительно есть знак
> Модель видит мир только через свои классы.
```

## Практика

````task
id: ai-ex-11-windows
title: Сколько окон проверить
local: yes
---
Детектор скользящим окном проверяет окна квадратного размера `k` с шагом `s` по картинке `H × W` и, как в пирамиде (урок 5.2), повторяет это на уменьшенных копиях. В первой строке ввода — `H W k s`, во второй — масштабы через пробел (доля исходного размера, например `1 0.5 0.25`). Для каждого масштаба размер картинки — `int(H·m) × int(W·m)`; окон по каждой оси — `(n − k) // s + 1` (0, если картинка меньше окна). Напечатайте `scale m: H' x W', windows N` и последней строкой `total T`. Проверьте одну из строк, посчитав окна через `torch.zeros(H', W').unfold(0, k, s).unfold(1, k, s)`: печатать `unfold agrees: True/False` для первого масштаба.
---starter
import torch

H, W, k, s = map(int, input().split())
scales = [float(v) for v in input().split()]
---solution
import torch

H, W, k, s = map(int, input().split())
scales = [float(v) for v in input().split()]
total = 0
first = None
for m in scales:
    h, w = int(H * m), int(W * m)
    rows = (h - k) // s + 1 if h >= k else 0
    cols = (w - k) // s + 1 if w >= k else 0
    print(f"scale {m}: {h} x {w}, windows {rows * cols}")
    total += rows * cols
    if first is None:
        first = (h, w, rows * cols)
print("total", total)
h, w, count = first
windows = torch.zeros(h, w).unfold(0, k, s).unfold(1, k, s)
print("unfold agrees:", windows.shape[0] * windows.shape[1] == count)
---tests
stdin: 480 640 64 8\n1 0.5 0.25
stdout:
scale 1.0: 480 x 640, windows 3869
scale 0.5: 240 x 320, windows 759
scale 0.25: 120 x 160, windows 104
total 4732
unfold agrees: True
===
stdin: 24 48 8 1\n1
stdout:
scale 1.0: 24 x 48, windows 697
total 697
unfold agrees: True
---hint
`unfold(0, k, s)` нарезает строки окнами `k` с шагом `s`, второй `unfold(1, k, s)` — столбцы: форма `(rows, cols, k, k)`.
````

````task
id: ai-ex-11-ssd-threshold
title: Порог уверенности детектора
local: yes
---
Запустите SSDLite из урока на `shapes.png`. В строке ввода — пороги уверенности через пробел. Для каждого порога напечатайте `threshold t: N boxes` и через запятую классы найденных рамок в порядке убывания уверенности (`none`, если рамок нет).
---starter
import torch
from PIL import Image
from torchvision.models import detection

weights = detection.SSDLite320_MobileNet_V3_Large_Weights.DEFAULT
model = detection.ssdlite320_mobilenet_v3_large(weights=weights).eval()
categories = weights.meta["categories"]
thresholds = [float(v) for v in input().split()]
---solution
import torch
from PIL import Image
from torchvision.models import detection

weights = detection.SSDLite320_MobileNet_V3_Large_Weights.DEFAULT
model = detection.ssdlite320_mobilenet_v3_large(weights=weights).eval()
categories = weights.meta["categories"]
thresholds = [float(v) for v in input().split()]
image = Image.open("shapes.png").convert("RGB")
with torch.no_grad():
    out = model([weights.transforms()(image)])[0]
for t in thresholds:
    keep = out["scores"] > t
    names = [categories[l] for l in out["labels"][keep].tolist()]
    print(f"threshold {t}: {len(names)} boxes", ", ".join(names) if names else "none")
---tests
stdin: 0.9 0.5 0.3
stdout:
threshold 0.9: 1 boxes stop sign
threshold 0.5: 2 boxes stop sign, stop sign
threshold 0.3: 5 boxes stop sign, stop sign, umbrella, kite, umbrella
---hint
Рамки в ответе уже отсортированы по убыванию уверенности; порог — маска `out["scores"] > t`.
````
