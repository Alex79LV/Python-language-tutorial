---
id: ai-robustness
title: Где глубокое зрение ошибается
summary: Состязательные примеры — незаметная правка снимка меняет ответ; атака FGSM на свою сеть; данные не из того мира; уверенность против правильности; что с этим делают.
---

## Незаметная правка

Сеть узнаёт дворец лучше многих людей. Но её можно обмануть так, что человек не заметит подвоха. Градиент из урока 10.2 умеет отвечать на вопрос «как изменить **вход**, чтобы потеря выросла (или упала)». Если чуть-чуть сдвинуть каждый пиксель в нужную сторону, ответ сети меняется — это **состязательный пример** (*adversarial example*; Сегеди и др., 2013).

Попросим MobileNet увидеть на фотографии дворца **ромашку**: 20 раз сдвинем снимок против градиента потери для класса «daisy», но так, чтобы ни один пиксель не изменился больше чем на 2 из 255 уровней яркости:

```python local
import torch
from torch import nn
from PIL import Image
from torchvision import models
import torchvision.transforms.functional as TF
import matplotlib.pyplot as plt

weights = models.MobileNet_V3_Small_Weights.DEFAULT
model = models.mobilenet_v3_small(weights=weights).eval()
categories = weights.meta["categories"]
mean = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
std = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)


def predict(x):
    """x: (1, 3, 224, 224) с яркостями 0..1 -> вероятности классов."""
    return model((x - mean) / std).softmax(dim=1)[0]


image = TF.to_tensor(TF.center_crop(TF.resize(Image.open("china.png").convert("RGB"), 256), 224)).unsqueeze(0)
p = predict(image)
print(f"original: {categories[p.argmax()]} {p.max().item():.2f}, palace {p[categories.index('palace')].item():.2f}")

target = torch.tensor([categories.index("daisy")])
limit = 2 / 255
x = image.clone()
for step in range(20):
    x.requires_grad_(True)
    loss = nn.functional.cross_entropy(model((x - mean) / std), target)
    grad, = torch.autograd.grad(loss, x)
    with torch.no_grad():
        x = x - 0.001 * grad.sign()                                  # towards "daisy"
        x = (image + (x - image).clamp(-limit, limit)).clamp(0, 1)   # at most 2/255 per pixel
p = predict(x)
print(f"attacked: {categories[p.argmax()]} {p.max().item():.2f}")
print(f"largest change of a pixel: {(x - image).abs().max().item() * 255:.1f} of 255")

fig, axes = plt.subplots(1, 3, figsize=(11, 3.4))
diff = (x - image)[0].permute(1, 2, 0)
for ax, picture, title in zip(axes, (image[0].permute(1, 2, 0), x[0].permute(1, 2, 0), diff / (2 * limit) + 0.5),
                              ("original: palace", "attacked: 'daisy'", "difference x 64")):
    ax.imshow(picture.detach().clamp(0, 1))
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

Две картинки неотличимы на глаз, а сеть с полной уверенностью видит ромашку. Разница — едва заметный шум (на рисунке усилен в 64 раза). Сеть складывает тысячи маленьких вкладов пикселей; согласованный сдвиг каждого из них на крошечную величину суммируется в огромное изменение ответа. Это не ошибка MobileNet — так уязвимы почти все сети. Для систем безопасности (распознавание лиц, знаков на дороге) это серьёзная проблема: известны наклейки на знаке «стоп», после которых детектор видит ограничение скорости.

## FGSM на своей сети

Самая простая атака — **FGSM** (*fast gradient sign method*, Гудфеллоу и др., 2014): **один** шаг размера `ε` по знаку градиента потери **правильного** класса — в сторону роста ошибки: `x' = x + ε · sign(∇ₓ L)`. Проверим на свёрточной сети для цифр из урока 10.5, как падает точность с ростом `ε`:

```python local
import torch
from torch import nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X = torch.tensor(digits.images / 16, dtype=torch.float32).unsqueeze(1)
y = torch.tensor(digits.target)
train_idx, test_idx = train_test_split(range(len(y)), test_size=0.25, random_state=0, stratify=digits.target)
torch.manual_seed(0)
model = nn.Sequential(nn.Conv2d(1, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2), nn.Flatten(), nn.Linear(256, 10))
optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
for _ in range(10):
    for xb, yb in DataLoader(TensorDataset(X[train_idx], y[train_idx]), batch_size=32, shuffle=True):
        optimizer.zero_grad()
        nn.functional.cross_entropy(model(xb), yb).backward()
        optimizer.step()
model.eval()

x, labels = X[test_idx].clone().requires_grad_(True), y[test_idx]
loss = nn.functional.cross_entropy(model(x), labels)
grad, = torch.autograd.grad(loss, x)
for eps in (0.0, 0.05, 0.1, 0.2):
    attacked = (x + eps * grad.sign()).clamp(0, 1)
    with torch.no_grad():
        accuracy = (model(attacked).argmax(dim=1) == labels).float().mean().item()
    print(f"eps {eps:4}: accuracy {accuracy:.3f}  (each pixel changed by at most {eps * 16:.1f} of 16 levels)")
```

Сдвиг каждого пикселя на одну десятую шкалы — и сеть ошибается на многих цифрах, которые человек прочтёт без труда. Защищаются **состязательным обучением**: добавляют атакованные примеры в обучающую выборку — сеть становится устойчивее, но обычно чуть менее точной на чистых данных.

## Не тот мир

Атаки — специально подобранный шум. Но сети ошибаются и без злого умысла, когда данные **не похожи на обучающие** (*distribution shift*). Мы видели это всю часть:

| Что дали | Что ответила сеть | Почему |
|---|---|---|
| георгин | «артишок» (урок 11.1) | георгина нет среди классов |
| цветные фигуры | «знак стоп» 0,98 (урок 11.4) | красное и круглое в COCO — знак |
| цифры 8 × 8 | признаки ImageNet хуже пикселей (урок 11.2) | совсем другие картинки |

Хуже всего то, что сеть ошибается **уверенно**: высокая вероятность softmax не означает правильный ответ. В настоящих проектах поэтому:

- проверяют сеть на данных **из реальных условий** — другой камеры, освещения, времени года, — а не только на отложенной части той же выборки;
- добавляют аугментацию под эти условия (урок 9.6);
- следят за **калибровкой**: среди ответов с уверенностью 0,9 правильных должно быть около 90 %;
- оставляют человеку решение в важных случаях и отслеживают ответы с низкой уверенностью.

```quiz
? Что такое состязательный пример?
+ входные данные с почти незаметным изменением, подобранным так, чтобы сеть ошиблась
- пример, на котором ошибаются и люди
- пример из другого набора данных
> Изменение подбирают по градиенту относительно входа.

? Что делает FGSM?
+ сдвигает каждый пиксель на ε в сторону знака градиента потери
- обучает сеть на шуме
- уменьшает картинку
> Один шаг — уже заметно снижает точность.

? Значит ли вероятность 0,98 в ответе сети, что ответ верен?
+ нет, на непохожих данных сеть ошибается уверенно
- да, всегда
- да, если сеть большая
> Поэтому проверяют калибровку и работу в реальных условиях.

? Как делают сеть устойчивее к атакам?
+ добавляют атакованные примеры в обучение (состязательное обучение)
- увеличивают скорость обучения
- убирают нормализацию
> Устойчивость обычно стоит немного точности на чистых данных.
```

## Практика

````task
id: ai-ex-11-fgsm-step
title: Шаг FGSM вручную
local: yes
---
Линейная модель `z = w·x + b` с сигмоидой и потерей двоичной кросс-энтропии. В первой строке ввода — `w` (числа) и последним `b`; во второй — `x` той же длины и последним правильный ответ `y` (0 или 1); в третьей — `ε`. Посчитайте градиент потери по **входу** через autograd (`x` — тензор `float64` с `requires_grad=True`, потеря — `F.binary_cross_entropy_with_logits`), сделайте шаг FGSM `x' = x + ε·sign(grad)` и напечатайте: `p before P1`, `grad:` и градиент (4 знака), `x':` и новый вход (4 знака), `p after P2` (вероятность класса 1, 4 знака). Везде `+ 0.0`.
---starter
import torch
import torch.nn.functional as F

*w, b = map(float, input().split())
*x, y = map(float, input().split())
eps = float(input())
w = torch.tensor(w, dtype=torch.float64)
---solution
import torch
import torch.nn.functional as F

*w, b = map(float, input().split())
*x, y = map(float, input().split())
eps = float(input())
w = torch.tensor(w, dtype=torch.float64)
x = torch.tensor(x, dtype=torch.float64, requires_grad=True)
z = w @ x + b
loss = F.binary_cross_entropy_with_logits(z, torch.tensor(y, dtype=torch.float64))
grad, = torch.autograd.grad(loss, x)
adv = (x + eps * grad.sign()).detach()
print("p before", round(torch.sigmoid(z).item(), 4) + 0.0)
print("grad:", *[round(v, 4) + 0.0 for v in grad.tolist()])
print("x':", *[round(v, 4) + 0.0 for v in adv.tolist()])
print("p after", round(torch.sigmoid(w @ adv + b).item(), 4) + 0.0)
---tests
stdin: 2 -1 0.5 0\n1 1 0 1\n0.3
stdout:
p before 0.7311
grad: -0.5379 0.2689 -0.1345
x': 0.7 1.3 -0.3
p after 0.4875
===
stdin: 1 1 1 -1\n0.2 0.4 0.1 0\n0.1
stdout:
p before 0.4256
grad: 0.4256 0.4256 0.4256
x': 0.3 0.5 0.2
p after 0.5
---hint
Для правильного ответа 1 градиент по входу направлен против `w` (рост `x` по `w` уменьшает потерю), поэтому шаг FGSM уменьшает уверенность.
````

````task
id: ai-ex-11-calibration
title: Калибровка уверенности
local: yes
---
Проверьте, совпадает ли уверенность модели с её точностью. В первой строке ввода — число корзин `B`, во второй — уверенности ответов (числа от 0 до 1), в третьей — правильность ответов (1 — верно, 0 — нет). Разбейте отрезок [0, 1] на `B` равных корзин (уверенность `1.0` — в последнюю). Для каждой непустой корзины напечатайте `bin [lo, hi): n N confidence C accuracy A` (C и A — средние, 3 знака; границы — 2 знака). Последней строкой — `ECE E`: сумма по корзинам `n/всего · |C − A|` (3 знака).
---starter
import torch

B = int(input())
conf = torch.tensor([float(v) for v in input().split()])
correct = torch.tensor([float(v) for v in input().split()])
---solution
import torch

B = int(input())
conf = torch.tensor([float(v) for v in input().split()])
correct = torch.tensor([float(v) for v in input().split()])
bins = torch.clamp((conf * B).long(), max=B - 1)
ece = 0.0
for k in range(B):
    mask = bins == k
    n = int(mask.sum())
    if n == 0:
        continue
    c, a = conf[mask].mean().item(), correct[mask].mean().item()
    ece += n / len(conf) * abs(c - a)
    print(f"bin [{k / B:.2f}, {(k + 1) / B:.2f}): n {n} confidence {round(c, 3)} accuracy {round(a, 3)}")
print("ECE", round(ece, 3))
---tests
stdin: 2\n0.9 0.95 0.6 0.4 0.99 0.55\n1 0 1 0 1 1
stdout:
bin [0.00, 0.50): n 1 confidence 0.4 accuracy 0.0
bin [0.50, 1.00): n 5 confidence 0.798 accuracy 0.8
ECE 0.068
===
stdin: 4\n1.0 0.8 0.3\n1 1 0
stdout:
bin [0.25, 0.50): n 1 confidence 0.3 accuracy 0.0
bin [0.75, 1.00): n 2 confidence 0.9 accuracy 1.0
ECE 0.167
---hint
Номер корзины — `int(уверенность · B)`, но не больше `B − 1`. ECE (*expected calibration error*) — средний разрыв между уверенностью и точностью.
````
