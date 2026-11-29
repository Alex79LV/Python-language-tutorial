---
id: ai-distillation
title: Дистилляция: большая сеть учит маленькую
summary: Мягкие ответы учителя несут больше, чем метка; температура softmax; потеря дистилляции (KL); крошечная сеть 64-8-10 против той же сети, обученной на метках; размер и точность.
---

> [!NOTE]
> Примеры урока выполняет **локальный Python** с PyTorch (как в частях 10–11).

## Чему учит учитель

Метка говорит только «это 7». А обученная сеть отвечает подробнее: «7 — 0,90, 1 — 0,07, 9 — 0,02»: эта семёрка немного похожа на единицу и совсем не похожа на ноль. Эти **мягкие ответы** (*soft targets*) несут знание о сходстве классов, которого в метках нет. **Дистилляция знаний** (*knowledge distillation*; Хинтон и др., 2015): большая точная сеть — **учитель** — даёт мягкие ответы, а маленькая сеть — **ученик** — учится их повторять.

Чтобы мелкие вероятности стали заметнее, логиты делят на **температуру** `T > 1` перед softmax: распределение становится «мягче».

```python local
import torch

logits = torch.tensor([6.0, 3.0, 1.0, -2.0])
for T in (1, 2, 4, 8):
    print(f"T = {T}:", [round(v, 3) for v in torch.softmax(logits / T, dim=0).tolist()])
```

При `T = 1` почти вся вероятность у первого класса; при `T = 4` видно, что второй класс тоже заметно похож, а четвёртый — нет.

## Учитель, ученик и потеря

Потеря ученика — **расхождение Кульбака — Лейблера** (KL) между мягкими ответами учителя и ученика при одной температуре: мера того, насколько два распределения различаются (ноль, если совпали). Её умножают на `T²`, чтобы величина градиента не зависела от температуры.

Учитель — глубокая CNN из урока 10.5. Ученик — крошечная полносвязная сеть 64 → 8 → 10. Сравним ученика, обученного на обычных метках, и ученика, обученного повторять учителя:

```python local
import torch
from torch import nn
import torch.nn.functional as F
from torch.utils.data import TensorDataset, DataLoader
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X = torch.tensor(digits.images / 16, dtype=torch.float32).unsqueeze(1)
y = torch.tensor(digits.target)
train_idx, test_idx = train_test_split(range(len(y)), test_size=0.25, random_state=0, stratify=digits.target)


def fit(model, targets, loss_fn, epochs, seed=0):
    torch.manual_seed(seed)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    for _ in range(epochs):
        model.train()
        for xb, tb in DataLoader(TensorDataset(X[train_idx], targets), batch_size=32, shuffle=True):
            optimizer.zero_grad()
            loss_fn(model(xb), tb).backward()
            optimizer.step()
    return model.eval()


def accuracy(model):
    with torch.no_grad():
        return (model(X[test_idx]).argmax(dim=1) == y[test_idx]).float().mean().item()


def size(model):
    return sum(p.numel() for p in model.parameters())


torch.manual_seed(0)
teacher = nn.Sequential(nn.Conv2d(1, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(),
                        nn.Conv2d(32, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(), nn.MaxPool2d(2),
                        nn.Flatten(), nn.Linear(512, 10))
fit(teacher, y[train_idx], F.cross_entropy, 10)
print(f"teacher: {size(teacher)} parameters, accuracy {accuracy(teacher):.3f}")


def student():
    torch.manual_seed(1)
    return nn.Sequential(nn.Flatten(), nn.Linear(64, 8), nn.ReLU(), nn.Linear(8, 10))


plain = fit(student(), y[train_idx], F.cross_entropy, 60)
print(f"student on labels       : {size(plain)} parameters, accuracy {accuracy(plain):.3f}")

T = 4
with torch.no_grad():
    soft = F.softmax(teacher(X[train_idx]) / T, dim=1)                  # the teacher's soft answers


def distillation_loss(student_logits, teacher_probs):
    return F.kl_div(F.log_softmax(student_logits / T, dim=1), teacher_probs, reduction="batchmean") * T * T


distilled = fit(student(), soft, distillation_loss, 60)
print(f"student taught by teacher: {size(distilled)} parameters, accuracy {accuracy(distilled):.3f}")
```

Ученик в 24 раза меньше учителя. Обученный на метках, он заметно хуже учителя; обученный повторять учителя — точнее, хотя устроен точно так же и видел те же картинки: мягкие ответы учителя оказались лучшими «учебниками», чем голые метки. Часто потерю дистилляции смешивают с обычной кросс-энтропией по меткам; а ещё учитель может разметить **неразмеченные** данные — их обычно гораздо больше.

Дистилляция, квантование и прореживание хорошо сочетаются: маленькая сеть, обученная у большой, потом квантуется в int8 — так получают модели для телефонов и микроконтроллеров (например, сжатые варианты языковых моделей тоже обучены дистилляцией).

```quiz
? Что такое мягкие ответы учителя?
+ вероятности всех классов, которые выдаёт учитель, а не только правильная метка
- округлённые метки
- ответы на лёгкие примеры
> Они говорят, на какие классы пример похож.

? Что делает температура T > 1 в softmax?
+ делает распределение мягче: маленькие вероятности становятся заметнее
- делает самый вероятный класс ещё вероятнее
- меняет число классов
> softmax(z / T).

? Чем измеряют расхождение ответов ученика и учителя?
+ KL-расхождением между их распределениями
- точностью
- числом параметров
> Ноль — если распределения совпали.

? Почему ученик, обученный у учителя, бывает точнее ученика на метках?
+ мягкие ответы несут знание о сходстве классов, которого нет в метках
- у него больше параметров
- он обучается дольше
> Архитектура и картинки у обоих одинаковые.
```

## Практика

````task
id: ai-ex-12-temperature
title: Температура softmax
local: yes
---
В первой строке ввода — логиты через пробел, во второй — температуры. Для каждой температуры `T` напечатайте `T: p1 p2 …` (softmax от `logits / T`, 3 знака) и `entropy H` — энтропию распределения `−Σ p·ln p` (3 знака): чем больше, тем «мягче».
---starter
import torch

logits = torch.tensor([float(v) for v in input().split()])
temps = [float(v) for v in input().split()]
---solution
import torch

logits = torch.tensor([float(v) for v in input().split()])
temps = [float(v) for v in input().split()]
for T in temps:
    p = torch.softmax(logits / T, dim=0)
    entropy = -(p * p.log()).sum().item()
    print(f"{T}:", *[round(v, 3) for v in p.tolist()], "entropy", round(entropy, 3))
---tests
stdin: 6 3 1 -2\n1 4 100
stdout:
1.0: 0.946 0.047 0.006 0.0 entropy 0.231
4.0: 0.528 0.249 0.151 0.071 entropy 1.158
100.0: 0.26 0.252 0.247 0.24 entropy 1.386
===
stdin: 0 0\n1 10
stdout:
1.0: 0.5 0.5 entropy 0.693
10.0: 0.5 0.5 entropy 0.693
---hint
При очень большой температуре распределение стремится к равномерному, энтропия — к `ln K`.
````

````task
id: ai-ex-12-kl
title: KL-расхождение
local: yes
---
В первой строке ввода — вероятности учителя `p`, во второй — логиты ученика `z`, в третьей — температура `T`. Посчитайте KL-расхождение двумя способами: вручную `Σ p · (ln p − ln q)`, где `q = softmax(z / T)`, и через `F.kl_div(F.log_softmax(z / T), p, reduction="sum")`. Напечатайте `q:` (3 знака), `manual M`, `torch K` (по 4 знака) и `loss with T² L` (`K · T²`, 4 знака). Везде `+ 0.0`.
---starter
import torch
import torch.nn.functional as F

p = torch.tensor([float(v) for v in input().split()], dtype=torch.float64)
z = torch.tensor([float(v) for v in input().split()], dtype=torch.float64)
T = float(input())
---solution
import torch
import torch.nn.functional as F

p = torch.tensor([float(v) for v in input().split()], dtype=torch.float64)
z = torch.tensor([float(v) for v in input().split()], dtype=torch.float64)
T = float(input())
q = torch.softmax(z / T, dim=0)
manual = (p * (p.log() - q.log())).sum().item()
torch_kl = F.kl_div(F.log_softmax(z / T, dim=0), p, reduction="sum").item()
print("q:", *[round(v, 3) + 0.0 for v in q.tolist()])
print("manual", round(manual, 4) + 0.0)
print("torch", round(torch_kl, 4) + 0.0)
print("loss with T²", round(torch_kl * T * T, 4) + 0.0)
---tests
stdin: 0.7 0.2 0.1\n2 1 0\n1
stdout:
q: 0.665 0.245 0.09
manual 0.0058
torch 0.0058
loss with T² 0.0058
===
stdin: 0.5 0.5\n0 0\n2
stdout:
q: 0.5 0.5
manual 0.0
torch 0.0
loss with T² 0.0
---hint
`F.kl_div` принимает **логарифмы** вероятностей ученика первым аргументом и вероятности учителя — вторым.
````
