---
id: ai-torch-project
title: Проект целиком: от данных до готовой модели
summary: Свой Dataset с аугментацией; обучающая, проверочная и тестовая выборки; планировщик скорости обучения; ранняя остановка с сохранением лучшей модели; предсказание для одной картинки.
---

## Свой Dataset

`TensorDataset` просто отдаёт готовые тензоры. Свой `Dataset` нужен, когда пример надо **готовить** при каждом обращении: прочитать файл с диска, изменить размер, сделать аугментацию (урок 9.6). Это класс с двумя методами: `__len__` и `__getitem__(i)`.

```python local
import torch
from torch.utils.data import Dataset
from sklearn.datasets import load_digits


class ShiftedDigits(Dataset):
    """Цифры 8 x 8; при augment=True каждая выдача сдвинута на случайные −1…1 пиксель по осям."""

    def __init__(self, images, labels, augment=False):
        self.images = torch.tensor(images / 16, dtype=torch.float32).unsqueeze(1)
        self.labels = torch.tensor(labels)
        self.augment = augment

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, i):
        image = self.images[i]
        if self.augment:
            padded = torch.nn.functional.pad(image, (1, 1, 1, 1))          # 10 x 10 with a zero border
            dy, dx = torch.randint(0, 3, (2,)).tolist()                     # where to cut 8 x 8 from
            image = padded[:, dy:dy + 8, dx:dx + 8]
        return image, self.labels[i]


digits = load_digits()
plain = ShiftedDigits(digits.images, digits.target)
shifted = ShiftedDigits(digits.images, digits.target, augment=True)
torch.manual_seed(1)
print("examples:", len(plain), " one example:", tuple(plain[0][0].shape), "label", plain[0][1].item())
for _ in range(3):
    image, label = shifted[0]
    print("augmented sum of brightness:", round(image.sum().item(), 3), " original:", round(plain[0][0].sum().item(), 3))
```

Сдвиг сделан так: картинку окружают рамкой нулей до 10 × 10 и вырезают 8 × 8 из случайного места. Каждое обращение к `shifted[0]` даёт новую версию — каждая эпоха видит другие копии.

## Обучение по всем правилам

Соберём всё, что было в ветке:

1. три выборки: **обучающая** (с аугментацией), **проверочная** (выбор эпохи), **тестовая** (один раз в конце; урок 6.6);
2. свёрточная сеть с нормализацией и dropout (урок 10.5);
3. **планировщик** скорости обучения `StepLR`: каждые 8 эпох шаг уменьшается вдвое — большие шаги в начале, точные в конце;
4. **ранняя остановка**: запоминать веса лучшей эпохи по проверочной потере и остановиться, если 5 эпох нет улучшения (урок 8.4).

```python local
import copy
import torch
from torch import nn
from torch.utils.data import Dataset, DataLoader
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split


class ShiftedDigits(Dataset):
    def __init__(self, images, labels, augment=False):
        self.images = torch.tensor(images / 16, dtype=torch.float32).unsqueeze(1)
        self.labels = torch.tensor(labels)
        self.augment = augment

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, i):
        image = self.images[i]
        if self.augment:
            dy, dx = torch.randint(0, 3, (2,)).tolist()
            image = nn.functional.pad(image, (1, 1, 1, 1))[:, dy:dy + 8, dx:dx + 8]
        return image, self.labels[i]


digits = load_digits()
rest_x, test_x, rest_y, test_y = train_test_split(digits.images, digits.target, test_size=0.2,
                                                  random_state=0, stratify=digits.target)
train_x, val_x, train_y, val_y = train_test_split(rest_x, rest_y, test_size=0.2, random_state=0, stratify=rest_y)
torch.manual_seed(0)
train_loader = DataLoader(ShiftedDigits(train_x, train_y, augment=True), batch_size=32, shuffle=True)
val_set, test_set = ShiftedDigits(val_x, val_y), ShiftedDigits(test_x, test_y)
print("train / validation / test:", len(train_x), len(val_x), len(test_x))

model = nn.Sequential(
    nn.Conv2d(1, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(),
    nn.Conv2d(32, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(), nn.MaxPool2d(2),
    nn.Flatten(), nn.Dropout(0.3), nn.Linear(32 * 4 * 4, 10),
)
optimizer = torch.optim.Adam(model.parameters(), lr=0.005)
scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=8, gamma=0.5)


def evaluate(dataset):
    model.eval()
    with torch.no_grad():
        logits = model(dataset.images)
        loss = nn.functional.cross_entropy(logits, dataset.labels).item()
        accuracy = (logits.argmax(dim=1) == dataset.labels).float().mean().item()
    return loss, accuracy


best_loss, best_state, best_epoch, patience = float("inf"), None, 0, 5
for epoch in range(1, 41):
    model.train()
    for xb, yb in train_loader:
        optimizer.zero_grad()
        nn.functional.cross_entropy(model(xb), yb).backward()
        optimizer.step()
    scheduler.step()
    val_loss, val_acc = evaluate(val_set)
    if val_loss < best_loss:
        best_loss, best_epoch = val_loss, epoch
        best_state = copy.deepcopy(model.state_dict())
    elif epoch - best_epoch >= patience:
        print(f"stopped at epoch {epoch}: no improvement for {patience} epochs")
        break
    if epoch % 5 == 0:
        print(f"epoch {epoch:2}: lr {scheduler.get_last_lr()[0]:.5f}, validation loss {val_loss:.3f}, accuracy {val_acc:.3f}")

model.load_state_dict(best_state)
torch.save(best_state, "digits_cnn.pt")
test_loss, test_acc = evaluate(test_set)
print(f"best epoch {best_epoch}; test accuracy {test_acc:.3f} (measured once, at the very end)")
```

`copy.deepcopy(model.state_dict())` нужен, потому что `state_dict()` возвращает ссылки на живые тензоры модели: без копии «лучшие» веса менялись бы вместе с моделью. Лучшая модель сохранена в `digits_cnn.pt`.

## Модель в работе

Готовую модель загружают и применяют к новым данным. Каждый пример учебника выполняется в своей временной папке, поэтому здесь в одной программе модель коротко обучается, сохраняется в файл, а затем **новая** модель той же архитектуры загружает веса и отвечает. Одна картинка — это пачка из одного примера: `unsqueeze(0)`. Ответ сети — логиты; вероятности даёт softmax.

```python local
import torch
from torch import nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.datasets import load_digits


def make_model():
    return nn.Sequential(nn.Conv2d(1, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2), nn.Flatten(), nn.Linear(256, 10))


digits = load_digits()
X = torch.tensor(digits.images / 16, dtype=torch.float32).unsqueeze(1)
y = torch.tensor(digits.target)
torch.manual_seed(0)
trained = make_model()
optimizer = torch.optim.Adam(trained.parameters(), lr=0.01)
for _ in range(5):                                     # a short training on all digits
    for xb, yb in DataLoader(TensorDataset(X[100:], y[100:]), batch_size=32, shuffle=True):
        optimizer.zero_grad()
        nn.functional.cross_entropy(trained(xb), yb).backward()
        optimizer.step()
torch.save(trained.state_dict(), "digits_cnn.pt")

model = make_model()                                   # a fresh model: random weights
model.load_state_dict(torch.load("digits_cnn.pt"))     # ... now the trained ones
model.eval()
for i in (0, 11, 42):                                  # digits 0..99 were not used for training
    image = torch.tensor(digits.images[i] / 16, dtype=torch.float32).unsqueeze(0).unsqueeze(0)   # (1, 1, 8, 8)
    with torch.no_grad():
        p = torch.softmax(model(image), dim=1)[0]
    top = torch.topk(p, 2)
    print(f"image {i}: true {digits.target[i]}, answer {top.indices[0].item()} ({top.values[0].item():.2f}),"
          f" second guess {top.indices[1].item()}")
```

Это и есть весь путь: данные → модель → обучение с проверкой → сохранённые веса → предсказания. Дальше (часть 11) — готовые большие модели: перенос обучения, детекция и сегментация.

```quiz
? Какие два метода нужны своему `Dataset`?
+ `__len__` и `__getitem__`
- `forward` и `backward`
- `fit` и `predict`
> DataLoader спрашивает длину и примеры по номеру.

? Зачем `copy.deepcopy(model.state_dict())` при ранней остановке?
+ state_dict ссылается на живые тензоры модели; без копии «лучшие» веса менялись бы дальше
- чтобы сохранить на диск
- чтобы ускорить обучение
> Копия фиксирует веса лучшей эпохи.

? Что делает `StepLR(optimizer, step_size=8, gamma=0.5)`?
+ каждые 8 эпох уменьшает скорость обучения вдвое
- останавливает обучение через 8 эпох
- увеличивает размер пачки
> scheduler.step() вызывают раз в эпоху.

? Почему тестовую выборку проверяют один раз в конце?
+ если выбирать по ней эпоху или архитектуру, оценка станет завышенной
- она слишком большая
- на ней нельзя считать потерю
> Для выбора есть проверочная выборка.
```

## Практика

````task
id: ai-ex-10-dataset
title: Свой Dataset
local: yes
---
Напишите `Dataset` квадратов: в первой строке ввода — `n`, пример `i` — пара `(tensor([i], float32), tensor([i²], float32))`, и метод `__len__`. Затем `torch.manual_seed(0)` и `DataLoader(ds, batch_size=b, shuffle=True)` с `b` из второй строки. Напечатайте `len N`, `item 3: x y` (числа из примера 3) и для каждой пачки одной эпохи — `x: …  y: …` (значения целыми через пробел; между частями — два пробела).
---starter
import torch
from torch.utils.data import Dataset, DataLoader

n = int(input())
b = int(input())
---solution
import torch
from torch.utils.data import Dataset, DataLoader

n = int(input())
b = int(input())


class Squares(Dataset):
    def __len__(self):
        return n

    def __getitem__(self, i):
        return torch.tensor([float(i)]), torch.tensor([float(i * i)])


ds = Squares()
torch.manual_seed(0)
loader = DataLoader(ds, batch_size=b, shuffle=True)
x3, y3 = ds[3]
print("len", len(ds))
print("item 3:", int(x3.item()), int(y3.item()))
for xb, yb in loader:
    print("x:", *[int(v) for v in xb.flatten().tolist()], " y:", *[int(v) for v in yb.flatten().tolist()])
---tests
stdin: 5\n2
stdout:
len 5
item 3: 3 9
x: 1 4  y: 1 16
x: 2 3  y: 4 9
x: 0  y: 0
===
stdin: 4\n4
stdout:
len 4
item 3: 3 9
x: 2 1 3 0  y: 4 1 9 0
---hint
DataLoader сам складывает примеры пачки в тензоры: `(b, 1)` для `x` и для `y`.
````

````task
id: ai-ex-10-scheduler
title: Скорость обучения по эпохам
local: yes
---
В первой строке ввода — `lr step gamma epochs`. Создайте модель `nn.Linear(1, 1)`, оптимизатор `torch.optim.SGD(model.parameters(), lr=lr)` и `StepLR(optimizer, step_size=step, gamma=gamma)`. В цикле по эпохам печатайте `epoch e: lr L` — скорость, с которой идёт эпоха (`scheduler.get_last_lr()[0]`, 6 знаков), и после этого делайте `optimizer.step()` и `scheduler.step()` (градиенты не нужны: шаг по нулевым `.grad` ничего не меняет).
---starter
import torch
from torch import nn

lr, step, gamma, epochs = input().split()
lr, step, gamma, epochs = float(lr), int(step), float(gamma), int(epochs)
---solution
import torch
from torch import nn

lr, step, gamma, epochs = input().split()
lr, step, gamma, epochs = float(lr), int(step), float(gamma), int(epochs)
model = nn.Linear(1, 1)
optimizer = torch.optim.SGD(model.parameters(), lr=lr)
scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=step, gamma=gamma)
for e in range(1, epochs + 1):
    print(f"epoch {e}: lr {round(scheduler.get_last_lr()[0], 6)}")
    optimizer.step()
    scheduler.step()
---tests
stdin: 0.1 2 0.5 6
stdout:
epoch 1: lr 0.1
epoch 2: lr 0.1
epoch 3: lr 0.05
epoch 4: lr 0.05
epoch 5: lr 0.025
epoch 6: lr 0.025
===
stdin: 0.01 3 0.1 7
stdout:
epoch 1: lr 0.01
epoch 2: lr 0.01
epoch 3: lr 0.01
epoch 4: lr 0.001
epoch 5: lr 0.001
epoch 6: lr 0.001
epoch 7: lr 0.0001
---hint
Порядок: сначала `optimizer.step()`, потом `scheduler.step()` — иначе PyTorch предупредит, что первый шаг расписания пропущен.
````
