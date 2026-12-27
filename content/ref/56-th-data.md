---
id: th-data
title: Данные пачками
branch: ml
group: PyTorch
track: ai
summary: Набор данных, загрузчик, свой Dataset, разделение, редкие классы и дополнение снимков.
---

`Dataset` отдаёт **один** объект по номеру, `DataLoader` собирает из них пачки и перемешивает.

## torch.utils.data.TensorDataset, TensorDataset — готовые тензоры {#tensords}

```python norun
TensorDataset(X, y)
```

Когда все данные помещаются в память. У тензоров должна совпадать первая ось.

```python local
import torch
from torch.utils.data import TensorDataset

data = TensorDataset(torch.arange(6.0).reshape(3, 2), torch.tensor([0, 1, 0]))
print(len(data), data[1])
```

## torch.utils.data.DataLoader, DataLoader — пачки {#loader}

```python norun
DataLoader(dataset, batch_size=1, shuffle=False, num_workers=0, drop_last=False, pin_memory=False)
```

- `shuffle=True` — для обучения, без него — для проверки.
- `drop_last=True` — выбросить неполную последнюю пачку: одинокий объект ломает `BatchNorm`.
- `num_workers=4` — читать файлы в отдельных процессах. В Windows тогда программа обязана начинаться с `if __name__ == "__main__":`.

Среднюю ошибку за эпоху считайте с учётом размера пачки: последняя обычно меньше.

```python local
import torch
from torch.utils.data import DataLoader, TensorDataset

data = TensorDataset(torch.arange(10))
print([xb.tolist() for (xb,) in DataLoader(data, batch_size=4)])
print(len(DataLoader(data, batch_size=4)), len(DataLoader(data, batch_size=4, drop_last=True)))
torch.manual_seed(0)
loader = DataLoader(data, batch_size=10, shuffle=True)
first, second = [next(iter(loader))[0].tolist() for _ in range(2)]
print("a new order every epoch:", first != second, sorted(first) == sorted(second))
```

## torch.utils.data.Dataset — свой набор {#dataset}

```python norun
class Parts(Dataset):
    def __len__(self): ...
    def __getitem__(self, i): ...      # one object and its answer
```

Нужен, когда данные не помещаются в память: файл открывают в `__getitem__`, а не в `__init__`. Здесь же делают случайные изменения снимков. Все объекты пачки должны иметь одинаковую форму; иначе — своя функция `collate_fn`.

```python local
import torch
from torch.utils.data import DataLoader, Dataset


class Waves(Dataset):
    """Windows of a long signal: 5 values and the next one as the answer."""

    def __init__(self, signal, width):
        self.signal, self.width = signal, width

    def __len__(self):
        return len(self.signal) - self.width

    def __getitem__(self, i):
        return self.signal[i:i + self.width], self.signal[i + self.width]


data = Waves(torch.arange(100.0), 5)
x, y = next(iter(DataLoader(data, batch_size=2)))
print(len(data), x.tolist(), y.tolist())
```

## torch.utils.data.random_split, torch.utils.data.Subset — разделить {#randomsplit}

```python norun
train, val = random_split(data, [0.8, 0.2], generator=torch.Generator().manual_seed(0))
```

Принимает доли или количества. Со своим `generator` деление одно и то же при каждом запуске. Доли классов не сохраняет: для этого разделите номера через [`train_test_split`](#/ref/sk-data/split) со `stratify` и возьмите `Subset(data, indexes)`.

```python local
import torch
from torch.utils.data import Subset, TensorDataset, random_split

data = TensorDataset(torch.arange(50))
train, val = random_split(data, [0.8, 0.2], generator=torch.Generator().manual_seed(0))
print(len(train), len(val), set(train.indices) & set(val.indices))
print([int(Subset(data, [3, 7])[i][0]) for i in range(2)])
```

## torch.utils.data.WeightedRandomSampler, WeightedRandomSampler — редкий класс чаще {#sampler}

```python norun
sampler = WeightedRandomSampler(weights, num_samples=len(weights), replacement=True)
DataLoader(data, batch_size=32, sampler=sampler)      # without shuffle
```

`weights` — вес **каждого объекта**, а не класса: обычно `1 / число объектов его класса`. Редкие объекты будут повторяться. Вместе с `shuffle=True` — ошибка. Делают это только с обучающей частью; вероятности после такого обучения завышены для редкого класса.

```python local
import torch
from torch.utils.data import DataLoader, TensorDataset, WeightedRandomSampler

torch.manual_seed(0)
y = torch.tensor([0] * 950 + [1] * 50)
weights = 1.0 / torch.bincount(y)[y]
loader = DataLoader(TensorDataset(y), batch_size=1000, sampler=WeightedRandomSampler(weights, 1000))
(batch,) = next(iter(loader))
print("rare class before:", round(y.float().mean().item(), 2), " after is near half:", 0.45 < batch.float().mean().item() < 0.55)
```

## torchvision.transforms.v2, v2.Compose, v2.Normalize — подготовка снимков {#transforms}

```python norun
v2.Compose([v2.RandomHorizontalFlip(), v2.ColorJitter(brightness=0.2),
            v2.ToDtype(torch.float32, scale=True), v2.Normalize(mean, std)])
```

Случайные изменения — только для обучения; для проверки — одно и то же приведение размера и `Normalize`. Среднее и разброс готовой сети берут те, с которыми её учили. `scale=True` переводит `0…255` в `0…1`. Берите лишь то, что бывает на самом деле: букву «б» отражать нельзя.

```python local
import torch
from torchvision.transforms import v2

torch.manual_seed(0)
photo = torch.full((3, 40, 60), 255, dtype=torch.uint8)
check = v2.Compose([v2.Resize((32, 32)), v2.ToDtype(torch.float32, scale=True), v2.Normalize([0.5] * 3, [0.5] * 3)])
out = check(photo)
print(out.shape, out.dtype, out.min().item(), out.max().item())
print(v2.RandomCrop(24)(photo).shape, v2.RandomHorizontalFlip(p=1.0)(torch.tensor([[[1, 2, 3]]])).tolist())
```
