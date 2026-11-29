---
id: ai-transfer
title: Перенос обучения
summary: Предобученная сеть как извлекатель признаков; классификатор на трёх примерах на класс против сырых пикселей; дообучение новой «головы» в PyTorch с замороженными слоями; когда перенос не помогает.
---

## Сеть как извлекатель признаков

Свёрточная часть сети (`model.features`) превращает картинку в карты признаков, а глобальный пулинг (урок 9.3) — в вектор: у MobileNetV3-Small это 576 чисел. Последние слои (`model.classifier`) уже решают задачу ImageNet. Если их отбросить, вектор из 576 чисел — хорошее **описание** любой картинки: в нём «есть ли тут вертикальные штрихи, мелкая текстура, листва, черепица».

**Перенос обучения** (*transfer learning*): взять это описание и обучить на нём **свой** маленький классификатор. Для своей задачи тогда нужны десятки примеров, а не миллионы.

Проверим на задаче, которую сеть никогда не решала: по серому кусочку 48 × 48 снимка узнать, что на нём — **небо**, **деревья**, **дворец** или **лепестки**. Кусочки режем из `china.png` и `flower.png` и случайно меняем им яркость и контраст, чтобы класс нельзя было угадать по одной яркости.

```python local
import numpy as np
import torch
from torch import nn
from PIL import Image
from torchvision import models
from sklearn.linear_model import LogisticRegression

china = np.asarray(Image.open("china.png").convert("L"), dtype=np.float32) / 255
flower = np.asarray(Image.open("flower.png").convert("L"), dtype=np.float32) / 255
REGIONS = {"sky": (china, 340, 0, 640, 140), "trees": (china, 340, 300, 640, 427),       # (image, x0, y0, x1, y1)
           "palace": (china, 80, 60, 330, 380), "petals": (flower, 190, 110, 430, 330)}
rng = np.random.default_rng(0)


def patches(per_class):
    """Случайные кусочки 48 x 48 из областей REGIONS со случайными контрастом и яркостью."""
    X, y = [], []
    for label, (img, x0, y0, x1, y1) in enumerate(REGIONS.values()):
        for _ in range(per_class):
            x, yy = rng.integers(x0, x1 - 48), rng.integers(y0, y1 - 48)
            p = img[yy:yy + 48, x:x + 48]
            p = (p - p.mean()) * rng.uniform(0.6, 1.4) + rng.uniform(0.3, 0.7)
            X.append(np.clip(p, 0, 1))
            y.append(label)
    return np.array(X), np.array(y)


weights = models.MobileNet_V3_Small_Weights.DEFAULT
net = models.mobilenet_v3_small(weights=weights).eval()
mean = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
std = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)


def features(X):
    """576 признаков MobileNet: серый кусочек -> 3 канала, 96 x 96, нормировка ImageNet."""
    t = torch.tensor(X).unsqueeze(1).repeat(1, 3, 1, 1)
    t = nn.functional.interpolate(t, size=96, mode="bilinear")
    with torch.no_grad():
        return net.avgpool(net.features((t - mean) / std)).flatten(1).numpy()


X_test, y_test = patches(100)
F_test = features(X_test)
print("features of one patch:", F_test.shape[1])
for per_class in (3, 10, 30):
    X_train, y_train = patches(per_class)
    raw = LogisticRegression(max_iter=3000).fit(X_train.reshape(len(X_train), -1), y_train)
    transfer = LogisticRegression(max_iter=3000).fit(features(X_train), y_train)
    print(f"{per_class:2} examples per class: raw pixels {raw.score(X_test.reshape(len(X_test), -1), y_test):.3f},"
          f" MobileNet features {transfer.score(F_test, y_test):.3f}")
```

По **трём** примерам на класс классификатор на признаках MobileNet угадывает почти всегда, а на сырых пикселях — на уровне случайности (4 класса — 25 %). Сеть уже «знает», как выглядят листва и черепица, хотя таких классов в ImageNet нет: она знает **признаки**, из которых они складываются. (Честная оговорка: тестовые кусочки вырезаны из тех же двух фотографий — на других снимках неба и деревьев результат был бы ниже.)

## Дообучение в PyTorch

Обычный способ — не выносить признаки наружу, а заменить последний слой сети новым под свои классы и **заморозить** остальные: `requires_grad=False` у старых параметров. Тогда оптимизатор меняет только новую «голову»:

```python local
import torch
from torch import nn
from torchvision import models

weights = models.MobileNet_V3_Small_Weights.DEFAULT
model = models.mobilenet_v3_small(weights=weights)
print("old head:", model.classifier[-1])

for p in model.parameters():                  # freeze everything...
    p.requires_grad = False
model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, 4)   # ...and add a new head for 4 classes
trainable = [p for p in model.parameters() if p.requires_grad]
print("new head:", model.classifier[-1])
print(f"trainable parameters: {sum(p.numel() for p in trainable)} of {sum(p.numel() for p in model.parameters())}")
optimizer = torch.optim.Adam(trainable, lr=1e-3)
```

Обучается меньше 5 тысяч параметров из полутора миллионов. Когда своих данных больше (тысячи снимков), после этого **размораживают** верхние слои и дообучают всю сеть с маленьким шагом (`lr` в 10–100 раз меньше обычного) — *fine-tuning*: признаки чуть подстраиваются под новую задачу, но не разрушаются.

## Когда перенос не помогает

Перенос хорош, когда новые картинки похожи на те, на которых сеть училась. Для наших цифр 8 × 8 из `load_digits` всё наоборот: крошечные, без текстур, совсем не похожи на фотографии ImageNet. Проверка на них (её код почти такой же) даёт честный результат: признаки MobileNet дают **хуже**, чем сырые пиксели (93,8 % против 96,9 % на полной выборке). Чем дальше новая задача от исходной, тем меньше пользы от готовых признаков — тогда берут сеть, предобученную на похожих данных, или учат свою.

```quiz
? Что такое перенос обучения?
+ использование сети, обученной на большой задаче, как основы для своей задачи с малыми данными
- копирование данных между задачами
- обучение двух сетей одновременно
> Обычно — признаки готовой сети и новый последний слой.

? Что делает `p.requires_grad = False` у параметров старых слоёв?
+ замораживает их: оптимизатор их не меняет
- удаляет слои
- обнуляет веса
> Градиенты для них не считаются.

? Почему по трём примерам на класс признаки MobileNet работают, а сырые пиксели — нет?
+ сеть уже умеет описывать текстуры и формы, а пиксели при другой яркости и сдвиге совсем разные
- MobileNet видела эти фотографии
- логистическая регрессия плохо работает с пикселями
> Хорошее описание делает задачу простой.

? Когда перенос обучения с ImageNet помогает мало?
+ когда новые картинки совсем не похожи на фотографии (например, крошечные цифры 8 × 8)
- когда классов мало
- когда картинки цветные
> Чем дальше задача, тем меньше пользы от готовых признаков.
```

## Практика

````task
id: ai-ex-11-freeze
title: Сколько параметров учится
local: yes
---
В строке ввода — число своих классов `K` и сколько последних **блоков** `model.features` разморозить (`unfreeze`, 0 — ни одного). Загрузите `mobilenet_v3_small` с весами `DEFAULT`, заморозьте все параметры, замените `model.classifier[-1]` на `nn.Linear(…, K)` и разморозьте параметры последних `unfreeze` элементов `model.features` (`model.features[-unfreeze:]`). Напечатайте `blocks in features N`, `trainable T of P` и `share S%` (доля обучаемых, 2 знака).
---starter
import torch
from torch import nn
from torchvision import models

K, unfreeze = map(int, input().split())
model = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.DEFAULT)
---solution
import torch
from torch import nn
from torchvision import models

K, unfreeze = map(int, input().split())
model = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.DEFAULT)
for p in model.parameters():
    p.requires_grad = False
model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, K)
if unfreeze > 0:
    for p in model.features[-unfreeze:].parameters():
        p.requires_grad = True
trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
total = sum(p.numel() for p in model.parameters())
print("blocks in features", len(model.features))
print("trainable", trainable, "of", total)
print(f"share {round(100 * trainable / total, 2)}%")
---tests
stdin: 4 0
stdout:
blocks in features 13
trainable 4100 of 1521956
share 0.27%
===
stdin: 10 2
stdout:
blocks in features 13
trainable 360794 of 1528106
share 23.61%
---hint
Новый `nn.Linear` создаётся с `requires_grad=True` — его отдельно размораживать не нужно.
````

````task
id: ai-ex-11-few-shot
title: Сколько примеров нужно
local: yes
---
Повторите опыт урока (тот же `REGIONS`, генератор `np.random.default_rng(0)`, сначала тестовые кусочки по 100 на класс, затем обучающие) для одного числа примеров на класс `n` из строки ввода. Напечатайте `n per class: raw R transfer T` — точность логистической регрессии на пикселях и на признаках MobileNet (3 знака).
---starter
import numpy as np
import torch
from torch import nn
from PIL import Image
from torchvision import models
from sklearn.linear_model import LogisticRegression

china = np.asarray(Image.open("china.png").convert("L"), dtype=np.float32) / 255
flower = np.asarray(Image.open("flower.png").convert("L"), dtype=np.float32) / 255
REGIONS = {"sky": (china, 340, 0, 640, 140), "trees": (china, 340, 300, 640, 427),
           "palace": (china, 80, 60, 330, 380), "petals": (flower, 190, 110, 430, 330)}
rng = np.random.default_rng(0)
n = int(input())
---solution
import numpy as np
import torch
from torch import nn
from PIL import Image
from torchvision import models
from sklearn.linear_model import LogisticRegression

china = np.asarray(Image.open("china.png").convert("L"), dtype=np.float32) / 255
flower = np.asarray(Image.open("flower.png").convert("L"), dtype=np.float32) / 255
REGIONS = {"sky": (china, 340, 0, 640, 140), "trees": (china, 340, 300, 640, 427),
           "palace": (china, 80, 60, 330, 380), "petals": (flower, 190, 110, 430, 330)}
rng = np.random.default_rng(0)
n = int(input())


def patches(per_class):
    X, y = [], []
    for label, (img, x0, y0, x1, y1) in enumerate(REGIONS.values()):
        for _ in range(per_class):
            x, yy = rng.integers(x0, x1 - 48), rng.integers(y0, y1 - 48)
            p = img[yy:yy + 48, x:x + 48]
            p = (p - p.mean()) * rng.uniform(0.6, 1.4) + rng.uniform(0.3, 0.7)
            X.append(np.clip(p, 0, 1))
            y.append(label)
    return np.array(X), np.array(y)


net = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.DEFAULT).eval()
mean = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
std = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)


def features(X):
    t = nn.functional.interpolate(torch.tensor(X).unsqueeze(1).repeat(1, 3, 1, 1), size=96, mode="bilinear")
    with torch.no_grad():
        return net.avgpool(net.features((t - mean) / std)).flatten(1).numpy()


X_test, y_test = patches(100)
X_train, y_train = patches(n)
raw = LogisticRegression(max_iter=3000).fit(X_train.reshape(len(X_train), -1), y_train)
transfer = LogisticRegression(max_iter=3000).fit(features(X_train), y_train)
print(f"{n} per class: raw {raw.score(X_test.reshape(len(X_test), -1), y_test):.3f}"
      f" transfer {transfer.score(features(X_test), y_test):.3f}")
---tests
stdin: 1
stdout:
1 per class: raw 0.245 transfer 0.935
===
stdin: 5
stdout:
5 per class: raw 0.328 transfer 0.975
---hint
Порядок вызовов генератора важен: сначала тест (по 100), потом обучение — как в уроке.
````
