---
id: th-save
title: Сохранить и применить
branch: ml
group: PyTorch
track: ai
summary: Веса в файл, продолжение обучения, готовые сети torchvision, рамки, выгрузка модели и вывод без PyTorch.
---

Сохраняют веса, а не модель целиком: класс модели остаётся в коде. Рядом с весами запишите всё, без чего ответ не получить: размеры слоёв, имена классов, среднее и разброс входа.

## torch.save, torch.load, model.state_dict, model.load_state_dict — сохранить модель: веса в файл {#save}

```python norun
torch.save(model.state_dict(), "model.pt")
model.load_state_dict(torch.load("model.pt", map_location="cpu"))
model.eval()
```

`map_location="cpu"` нужен, если учили на видеокарте, а запускаете без неё. По умолчанию `weights_only=True`: из файла читаются только тензоры и простые типы. Не выключайте это для чужих файлов: обычный pickle может выполнить любой код. Имена слоёв должны совпасть; `strict=False` пропускает несовпавшие и **возвращает** их список — прочитайте его.

```python local
import torch
from torch import nn

torch.manual_seed(0)
model = nn.Sequential(nn.Linear(4, 8), nn.ReLU(), nn.Linear(8, 2)).eval()
torch.save({"weights": model.state_dict(), "classes": ["good", "bad"]}, "model.pt")

saved = torch.load("model.pt", map_location="cpu")
copy = nn.Sequential(nn.Linear(4, 8), nn.ReLU(), nn.Linear(8, 2))
print(copy.load_state_dict(saved["weights"]), saved["classes"])
copy.eval()
x = torch.ones(1, 4)
print(torch.equal(model(x), copy(x)), list(saved["weights"]))
```

## optimizer.state_dict — продолжить обучение {#checkpoint}

```python norun
torch.save({"epoch": epoch, "model": model.state_dict(), "optimizer": optimizer.state_dict()}, "checkpoint.pt")
```

У `Adam` и `SGD` с импульсом есть своя память. Если загрузить только веса, обучение на несколько шагов собьётся. Сохраняют и состояние расписания скорости.

```python local
import torch
from torch import nn

model = nn.Linear(2, 1)
optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
model(torch.ones(1, 2)).sum().backward()
optimizer.step()
torch.save({"epoch": 1, "model": model.state_dict(), "optimizer": optimizer.state_dict()}, "checkpoint.pt")

point = torch.load("checkpoint.pt")
again = torch.optim.Adam(model.parameters(), lr=0.5)
again.load_state_dict(point["optimizer"])
print("epoch", point["epoch"], " lr", again.param_groups[0]["lr"], " steps", int(again.state[model.weight]["step"]))
```

Вместе с памятью возвращается и сохранённая скорость: 0,5 из новой строки не действует.

## torchvision.models, torchvision.models.resnet18, torchvision.models.mobilenet_v3_small — готовые сети {#models}

```python norun
from torchvision.models import ResNet18_Weights, resnet18

weights = ResNet18_Weights.DEFAULT
model = resnet18(weights=weights).eval()       # downloads the weights once
prepare = weights.transforms()                 # the preparation this network was trained with
names = weights.meta["categories"]
```

`weights=None` — случайные веса, сеть ничего не умеет. Для своих классов заменяют последний слой: у `ResNet` это `model.fc`, у `MobileNet` — `model.classifier[-1]`. Подробно — уроки [о готовых сетях](#/l/ai-pretrained) и [о дообучении](#/l/ai-transfer).

```python local
import torch
from torch import nn
from torchvision.models import resnet18

model = resnet18(weights=None)
print(model.fc)
model.fc = nn.Linear(model.fc.in_features, 3)              # three classes of our own
model.eval()
with torch.no_grad():
    print(model(torch.zeros(1, 3, 224, 224)).shape)
print(f"{sum(p.numel() for p in model.parameters()) / 1e6:.1f} million weights")
```

## torchvision.ops.nms, torchvision.ops.box_iou, torchvision.ops.box_convert — рамки {#boxes}

```python norun
box_iou(boxes1, boxes2)                          # table: every box with every box
nms(boxes, scores, iou_threshold=0.5)            # numbers of the boxes to keep
box_convert(boxes, in_fmt="xywh", out_fmt="xyxy")
```

Рамка — `x1, y1, x2, y2` (`xyxy`), числа дробные. `nms` из накрывающих друг друга рамок оставляет самую уверенную и **не смотрит на класс**; если классов несколько, берут `batched_nms`. Обученные детекторы torchvision делают это сами.

```python local
import torch
from torchvision.ops import box_convert, box_iou, nms

boxes = torch.tensor([[0.0, 0.0, 10.0, 10.0], [1.0, 1.0, 11.0, 11.0], [50.0, 50.0, 60.0, 60.0]])
scores = torch.tensor([0.8, 0.9, 0.7])
print([[round(v, 2) for v in row] for row in box_iou(boxes, boxes).tolist()])
print("keep:", nms(boxes, scores, 0.5).tolist())
print(box_convert(torch.tensor([[5.0, 5.0, 20.0, 10.0]]), "xywh", "xyxy").tolist())
```

## torch.export.export, torch.onnx.export — отдать модель другой программе {#export}

```python norun
torch.onnx.export(model, (example,), "model.onnx", input_names=["image"], output_names=["scores"])
```

ONNX читают `cv2.dnn`, onnxruntime и многие промышленные системы. Нужны пакеты `onnx` и `onnxscript`; здесь они не установлены, поэтому строка выше **не проверялась** запуском. `torch.export.export` пакетов не требует: записывает вычисления модели в файл `.pt2`, который читает PyTorch без вашего класса. Модель переводят в `eval()` до выгрузки; после — сравнивают ответы на нескольких настоящих примерах.

```python local
import torch
from torch import nn

torch.manual_seed(0)
model = nn.Sequential(nn.Linear(4, 8), nn.ReLU(), nn.Linear(8, 2)).eval()
x = torch.randn(1, 4)
torch.export.save(torch.export.export(model, (x,)), "model.pt2")
loaded = torch.export.load("model.pt2").module()
print(torch.allclose(model(x), loaded(x)))
```

## torch.set_num_threads, torch.get_num_threads — вывод на процессоре {#cpu}

```python norun
torch.set_num_threads(1)
```

По умолчанию PyTorch занимает много ядер. Для маленькой сети один поток часто не медленнее, а управлению и камере остаётся время. Замеряйте медиану многих вызовов, а первые отбросьте: они всегда медленнее.

```python local
import statistics
import time

import torch
from torch import nn

torch.set_num_threads(1)
model = nn.Sequential(nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 10)).eval()
x = torch.zeros(1, 64)
times = []
with torch.inference_mode():
    for _ in range(300):
        start = time.perf_counter()
        model(x)
        times.append(time.perf_counter() - start)
print("threads:", torch.get_num_threads(), " faster than 5 ms:", statistics.median(times[50:]) < 0.005)
```
