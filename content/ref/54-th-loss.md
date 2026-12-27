---
id: th-loss
title: Функции ошибки
branch: ml
group: PyTorch
track: ai
summary: Какая ошибка для какой задачи, что подавать на вход и почему softmax внутри сети не нужен.
---

| Задача | Последний слой | Ошибка |
|---|---|---|
| один класс из нескольких | `nn.Linear(…, классы)` | `F.cross_entropy` |
| да или нет, несколько меток сразу | `nn.Linear(…, метки)` | `F.binary_cross_entropy_with_logits` |
| число | `nn.Linear(…, 1)` | `F.mse_loss`, `F.smooth_l1_loss` |

Выход сети до softmax называют **логитами**. В статьях `F` — это `import torch.nn.functional as F`; каждой функции соответствует слой: `F.cross_entropy` — `nn.CrossEntropyLoss`.

## F.cross_entropy, nn.CrossEntropyLoss, nn.functional.cross_entropy — классы {#ce}

```python norun
F.cross_entropy(logits, target, weight=None, ignore_index=-100, label_smoothing=0.0)
```

Логиты — `(пачка, классы)`, `target` — **номера** классов `int64` формы `(пачка,)`. `softmax` уже внутри: добавив свой, вы замедлите обучение, и ошибки не будет. В начале обучения значение около `ln(число классов)`: 2,3 для десяти. `weight` — цена класса, `ignore_index` пропускает заполнители.

```python local
import math

import torch
import torch.nn.functional as F

logits = torch.tensor([[2.0, 0.0, 0.0], [0.0, 0.0, 5.0]])
target = torch.tensor([0, 2])
print("right:", round(F.cross_entropy(logits, target).item(), 3))
print("softmax twice:", round(F.cross_entropy(torch.softmax(logits, 1), target).item(), 3))
print("knows nothing:", round(F.cross_entropy(torch.zeros(4, 10), torch.zeros(4).long()).item(), 3), round(math.log(10), 3))
```

## F.binary_cross_entropy_with_logits, nn.BCEWithLogitsLoss — да или нет {#bce}

```python norun
F.binary_cross_entropy_with_logits(logits, target, pos_weight=None)
```

`target` — **дробный**, той же формы, что логиты: `(пачка, 1)` против `(пачка,)` даст ошибку. `pos_weight` — во сколько раз дороже пропустить «да»; часто берут отношение числа «нет» к числу «да». `sigmoid` внутри. Ответ при работе: `torch.sigmoid(logits) > 0.5`, то же самое — `logits > 0`.

```python local
import torch
import torch.nn.functional as F

logits = torch.tensor([3.0, -1.0, 0.0])
target = torch.tensor([1.0, 0.0, 1.0])
print(round(F.binary_cross_entropy_with_logits(logits, target).item(), 3))
print(round(F.binary_cross_entropy_with_logits(logits, target, pos_weight=torch.tensor(5.0)).item(), 3))
try:
    F.binary_cross_entropy_with_logits(logits.unsqueeze(1), target)
except ValueError as error:
    print("ValueError:", str(error)[:27])
```

## F.mse_loss, F.l1_loss, F.smooth_l1_loss, F.huber_loss — число {#mse}

```python norun
F.mse_loss(prediction, target, reduction="mean")
F.smooth_l1_loss(prediction, target, beta=1.0)
```

`mse_loss` сильно наказывает за выбросы, `l1_loss` — ровно; `smooth_l1_loss` — квадрат возле нуля и прямая дальше, им учат координаты рамок. Самая тихая ошибка — разные формы: `(пачка, 1)` и `(пачка,)` растянутся в таблицу `пачка × пачка`. PyTorch только предупредит.

```python local
import warnings

import torch
import torch.nn.functional as F

target = torch.tensor([1.0, 2.0, 3.0])
off = torch.tensor([1.0, 2.0, 13.0])
print("mse", round(F.mse_loss(off, target).item(), 2), " l1", round(F.l1_loss(off, target).item(), 2),
      " smooth", round(F.smooth_l1_loss(off, target).item(), 2))
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    print("perfect answer, wrong shape:", round(F.mse_loss(target.unsqueeze(1), target).item(), 2))
print(len(caught), "warning;", "correct shape:", F.mse_loss(target.unsqueeze(1).squeeze(1), target).item())
```

## torch.softmax, F.log_softmax, F.softmax, torch.sigmoid — логиты в вероятности {#softmax}

```python norun
torch.softmax(logits, dim=1)
```

Нужны **при работе**, а не в обучении. `dim` — ось классов: для `(пачка, классы)` это 1 или −1; с `dim=0` суммы по строкам не равны единице. Чтобы узнать только класс, хватит `logits.argmax(1)`. Логарифм берут `log_softmax`: `log(softmax(x))` на больших числах даёт `-inf`.

```python local
import torch
import torch.nn.functional as F

logits = torch.tensor([[2.0, 1.0, 0.0], [0.0, 0.0, 200.0]])
p = torch.softmax(logits, dim=1)
print([[round(v, 2) for v in row] for row in p.tolist()], p.sum(dim=1).tolist())
print("log(softmax):", torch.log(p)[1, 0].item(), " log_softmax:", F.log_softmax(logits, dim=1)[1, 0].item())
print("sigmoid:", torch.sigmoid(torch.tensor(0.0)).item())
```

## F.kl_div — расстояние между распределениями {#kl}

```python norun
F.kl_div(log_q, p, reduction="batchmean")
```

Первый аргумент — **логарифм** вероятностей ученика, второй — обычные вероятности учителя; порядок обратный привычной записи `KL(p‖q)`. Правильное среднее — `reduction="batchmean"`: значение по умолчанию делит ещё и на число классов. Применяют, когда маленькую сеть учат ответам большой.

```python local
import torch
import torch.nn.functional as F

teacher = torch.tensor([[0.7, 0.2, 0.1]])
student = torch.tensor([[0.5, 0.3, 0.2]])
by_hand = (teacher * (teacher / student).log()).sum().item()
print(round(F.kl_div(student.log(), teacher, reduction="batchmean").item(), 4), round(by_hand, 4))
print(round(F.kl_div(teacher.log(), teacher, reduction="batchmean").item(), 4))
```
