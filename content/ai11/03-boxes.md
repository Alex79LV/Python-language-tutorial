---
id: ai-boxes
title: Рамки, IoU и подавление лишних рамок
summary: Задача детекции; форматы рамок xyxy и xywh; пересечение на объединение (IoU) вручную и в torchvision; подавление немаксимумов (NMS); как считать найденные и ложные рамки.
---

## Детекция: что и где

Классификатор отвечает «на снимке кошка». **Детектор** отвечает «здесь кошка, здесь собака, здесь ещё одна кошка»: для каждого объекта — **рамка** (*bounding box*), класс и уверенность. Объектов может быть сколько угодно, в том числе ни одного.

Рамку задают четырьмя числами. Два частых формата:

| Формат | Числа | Где |
|---|---|---|
| `xyxy` | левый верхний и правый нижний углы `(x1, y1, x2, y2)` | torchvision |
| `xywh` | левый верхний угол, ширина, высота `(x, y, w, h)` | COCO, `cv2.boundingRect` (урок 4.4) |
| `cxcywh` | центр, ширина, высота | YOLO |

Перепутанный формат — частая ошибка; в `torchvision.ops.box_convert` есть перевод между ними.

## IoU

Насколько найденная рамка совпадает с правильной? Мера — **пересечение на объединение** (*Intersection over Union, IoU*): площадь общей части, делённая на площадь, покрытую хотя бы одной рамкой. 1 — рамки совпали, 0 — не касаются. Обычно рамка считается найденной правильно, если IoU с настоящей ≥ 0,5.

```python local
import torch
from torchvision.ops import box_iou, box_convert


def iou(a, b):
    """IoU двух рамок в формате (x1, y1, x2, y2)."""
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    area = lambda r: (r[2] - r[0]) * (r[3] - r[1])
    return inter / (area(a) + area(b) - inter)


truth = (10, 10, 50, 50)
for found in ((10, 10, 50, 50), (20, 20, 60, 60), (30, 10, 70, 50), (60, 60, 80, 80)):
    print(f"{found}: IoU {iou(truth, found):.3f}")

found = torch.tensor([[10, 10, 50, 50], [20, 20, 60, 60], [30, 10, 70, 50], [60, 60, 80, 80]], dtype=torch.float32)
print("torchvision:", [round(v, 3) for v in box_iou(torch.tensor([truth], dtype=torch.float32), found)[0].tolist()])
print("as xywh:", box_convert(found[:2], "xyxy", "xywh").tolist())
```

Сдвиг на четверть стороны по обеим осям — и IoU уже меньше 0,4: мера строгая. `box_iou` считает IoU сразу для всех пар двух наборов рамок — таблицу `(N, M)`.

## NMS: одна рамка на объект

Детектор обычно находит один объект **много раз**: рамки, сдвинутые на пиксель-другой, все с высокой уверенностью (то же было со скользящим шаблоном в уроке 5.5). **Подавление немаксимумов** (*non-maximum suppression, NMS*) оставляет по одной:

1. отсортировать рамки по уверенности;
2. взять самую уверенную — она остаётся;
3. выбросить все рамки, у которых IoU с ней больше порога (обычно 0,3–0,5);
4. повторить с оставшимися.

```python local
import torch
from torchvision.ops import nms, box_iou


def my_nms(boxes, scores, threshold):
    order = scores.argsort(descending=True)
    keep = []
    while len(order) > 0:
        best = order[0]
        keep.append(int(best))
        if len(order) == 1:
            break
        ious = box_iou(boxes[best].unsqueeze(0), boxes[order[1:]])[0]
        order = order[1:][ious <= threshold]
    return keep


boxes = torch.tensor([[10, 10, 50, 50], [12, 11, 52, 49], [8, 12, 48, 52],     # one object, found 3 times
                      [100, 40, 140, 80], [103, 42, 141, 83],                  # another object, twice
                      [60, 10, 90, 30]], dtype=torch.float32)                  # a lonely weak box
scores = torch.tensor([0.90, 0.95, 0.80, 0.70, 0.85, 0.40])
print("my NMS        :", my_nms(boxes, scores, 0.5))
print("torchvision   :", nms(boxes, scores, 0.5).tolist())
```

Из шести рамок остались три: по одной самой уверенной на каждый объект и одинокая слабая. Её убирает уже не NMS, а **порог уверенности** — его ставят до NMS.

## Как оценить детектор

Найденную рамку сопоставляют с настоящей: **верная находка** — класс совпал и IoU ≥ 0,5; каждую настоящую рамку можно «засчитать» только один раз. Остальные находки — **ложные**, ненайденные настоящие — **пропуски**. Отсюда точность и полнота (урок 6.4). Стандартная сводная мера — **mAP** (*mean average precision*): площадь под кривой «точность — полнота» при разных порогах уверенности, усреднённая по классам; в наборе COCO её ещё усредняют по порогам IoU от 0,5 до 0,95.

```quiz
? Чему равен IoU двух непересекающихся рамок?
= 0
> Пересечение пустое.

? Зачем нужен NMS?
+ оставить по одной рамке на объект, убрав почти совпадающие менее уверенные
- найти больше объектов
- увеличить уверенность рамок
> Детектор находит один объект много раз.

? Что значит формат `xyxy`?
+ координаты левого верхнего и правого нижнего углов
- центр и размеры
- угол и размеры
> Так рамки хранит torchvision.

? Какую рамку NMS оставляет из группы перекрывающихся?
+ самую уверенную
- самую большую
- первую по порядку
> Остальные с IoU выше порога выбрасываются.
```

## Практика

````task
id: ai-ex-11-iou
title: IoU вручную
local: yes
---
В первой строке ввода — формат рамок (`xyxy` или `xywh`), во второй — число пар `n`, далее `n` строк по 8 чисел: две рамки. Посчитайте IoU каждой пары **сами** (для `xywh` сначала переведите в `xyxy`) и напечатайте его с 3 знаками, а последней строкой — `torchvision agrees: True/False` (сверка с `box_iou` после `box_convert`, `atol=1e-6`).
---starter
import torch
from torchvision.ops import box_iou, box_convert

fmt = input().strip()
n = int(input())
pairs = [[float(v) for v in input().split()] for _ in range(n)]
---solution
import torch
from torchvision.ops import box_iou, box_convert

fmt = input().strip()
n = int(input())
pairs = [[float(v) for v in input().split()] for _ in range(n)]


def to_xyxy(b):
    return b if fmt == "xyxy" else [b[0], b[1], b[0] + b[2], b[1] + b[3]]


mine = []
for row in pairs:
    a, b = to_xyxy(row[:4]), to_xyxy(row[4:])
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    mine.append(inter / union)
    print(round(inter / union, 3))
t = torch.tensor(pairs, dtype=torch.float64)
first, second = box_convert(t[:, :4], fmt, "xyxy"), box_convert(t[:, 4:], fmt, "xyxy")
theirs = box_iou(first, second).diagonal()
print("torchvision agrees:", torch.allclose(theirs, torch.tensor(mine, dtype=torch.float64), atol=1e-6))
---tests
stdin: xyxy\n3\n0 0 10 10 5 5 15 15\n0 0 10 10 0 0 10 10\n0 0 10 10 20 20 30 30
stdout:
0.143
1.0
0.0
torchvision agrees: True
===
stdin: xywh\n2\n0 0 4 4 2 0 4 4\n10 10 10 5 10 10 5 10
stdout:
0.333
0.333
torchvision agrees: True
---hint
Ширина пересечения — `min(правых краёв) − max(левых)`, но не меньше нуля; так же по высоте.
````

````task
id: ai-ex-11-nms
title: Подавление немаксимумов
local: yes
---
В первой строке ввода — порог уверенности `s` и порог IoU `t`, во второй — `n`, далее `n` строк `x1 y1 x2 y2 score`. Отбросьте рамки с уверенностью ниже `s`, к остальным примените NMS **своей** функцией (как в уроке) и напечатайте номера оставшихся рамок (по исходному вводу, с нуля) в порядке убывания уверенности, затем `same as torchvision: True/False`.
---starter
import torch
from torchvision.ops import nms, box_iou

s, t = map(float, input().split())
n = int(input())
data = torch.tensor([[float(v) for v in input().split()] for _ in range(n)])
boxes, scores = data[:, :4], data[:, 4]
---solution
import torch
from torchvision.ops import nms, box_iou

s, t = map(float, input().split())
n = int(input())
data = torch.tensor([[float(v) for v in input().split()] for _ in range(n)])
boxes, scores = data[:, :4], data[:, 4]
candidates = torch.nonzero(scores >= s).flatten()
order = candidates[scores[candidates].argsort(descending=True)]
keep = []
while len(order) > 0:
    best = order[0]
    keep.append(int(best))
    rest = order[1:]
    if len(rest) == 0:
        break
    order = rest[box_iou(boxes[best].unsqueeze(0), boxes[rest])[0] <= t]
print(*keep)
theirs = candidates[nms(boxes[candidates], scores[candidates], t)].tolist()
print("same as torchvision:", keep == theirs)
---tests
stdin: 0.5 0.5\n5\n0 0 10 10 0.9\n1 1 11 11 0.8\n20 20 30 30 0.7\n21 20 31 30 0.95\n50 50 60 60 0.3
stdout:
3 0
same as torchvision: True
===
stdin: 0.1 0.1\n3\n0 0 10 10 0.5\n5 0 15 10 0.6\n10 0 20 10 0.4
stdout:
1
same as torchvision: True
---hint
`torch.nonzero(маска).flatten()` даёт номера рамок, прошедших порог; дальше всё — как `my_nms` урока, но с исходными номерами.
````
