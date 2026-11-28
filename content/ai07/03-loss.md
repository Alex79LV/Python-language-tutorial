---
id: ai-loss
title: Выход сети и функция потерь
summary: Выходной слой под задачу; one-hot; устойчивый softmax; кросс-энтропия по пачке; почему градиент softmax с кросс-энтропией равен p − y.
---

## Что на выходе

Выходной слой выбирают под задачу:

| Задача | Выход | Функция потерь |
|---|---|---|
| регрессия: одно число | 1 нейрон без активации | MSE |
| «да / нет» | 1 нейрон с сигмоидой | двоичная кросс-энтропия |
| один из `K` классов | `K` нейронов и softmax | кросс-энтропия |

**Функция потерь** (*loss*) — одно число, которое сеть стремится уменьшить: насколько ответы сети хуже правильных. Её среднее по обучающим примерам и минимизирует градиентный спуск.

## One-hot и кросс-энтропия

Для классификации метки `0 … K − 1` превращают в векторы **one-hot**: единица на месте правильного класса, остальное нули. Метка 2 при `K = 4` — `[0, 0, 1, 0]`. Тогда правильный ответ и ответ сети — векторы одной формы, и их можно сравнивать.

Кросс-энтропия (урок 2.6) — `−Σ yₖ · log pₖ`; с one-hot от суммы остаётся одно слагаемое: `−log p_правильного`. Уверенно правильный ответ (`p ≈ 1`) — потеря около 0; уверенно неправильный (`p ≈ 0`) — огромная.

```python
import numpy as np

labels = np.array([2, 0, 1])
K = 3
one_hot = np.eye(K)[labels]                     # rows of the identity matrix
print(one_hot)

p = np.array([[0.1, 0.2, 0.7],                 # network outputs for 3 examples
              [0.8, 0.1, 0.1],
              [0.3, 0.4, 0.3]])
per_example = -np.log(p[np.arange(len(labels)), labels])
print("loss of each example:", per_example.round(3))
print("mean loss:", round(float(per_example.mean()), 3))
print("same with one-hot:", round(float(-(one_hot * np.log(p)).sum(axis=1).mean()), 3))
```

`np.eye(K)[labels]` — короткий способ построить one-hot: строки единичной матрицы. А `p[np.arange(n), labels]` выбирает из каждой строки вероятность правильного класса.

## Устойчивый softmax

Softmax — `eᶻᵏ / Σ eᶻʲ`. Но `e¹⁰⁰⁰` в дробных числах — бесконечность, и softmax от больших чисел ломается. Выручает свойство: если вычесть из всех `z` одно и то же число, softmax не изменится (в дроби сократится общий множитель). Вычитают максимум — тогда самая большая экспонента равна `e⁰ = 1`:

```python
import numpy as np


def softmax_naive(z):
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def softmax(z):
    e = np.exp(z - z.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


z = np.array([[1.0, 2.0, 3.0], [1000.0, 1001.0, 1002.0]])
with np.errstate(over="ignore", invalid="ignore"):
    print("naive :", softmax_naive(z).round(4).tolist())
print("stable:", softmax(z).round(4).tolist())
```

Наивная версия на второй строке дала `nan` («не число»: бесконечность, делённая на бесконечность). Обе строки отличаются лишь сдвигом на 999, и устойчивая версия даёт для них одинаковые вероятности. Библиотеки (и PyTorch в части 10) всегда считают именно так.

## Градиент: p − y

Чтобы обучать, нужна производная потери по выходам последнего слоя `z`. Для softmax с кросс-энтропией после всех сокращений она удивительно проста:

`∂loss / ∂z = p − y`

— вероятности сети минус one-hot. Если сеть дала правильному классу 0,7, градиент там `−0,3` (надо поднять), остальным — их вероятности (надо опустить). Проверим численно, как в уроке 2.4: чуть сдвинем каждое `z` и посмотрим, как меняется потеря:

```python
import numpy as np


def loss(z, label):
    p = np.exp(z - z.max())
    p /= p.sum()
    return -np.log(p[label])


z = np.array([2.0, 1.0, 0.1])
label = 0
p = np.exp(z - z.max())
p /= p.sum()
y = np.eye(3)[label]
print("formula p - y:", (p - y).round(5))

eps = 1e-6
numeric = np.zeros(3)
for k in range(3):
    shift = np.zeros(3)
    shift[k] = eps
    numeric[k] = (loss(z + shift, label) - loss(z - shift, label)) / (2 * eps)
print("numeric      :", numeric.round(5))
```

Совпадает. Такая простота — одна из причин, почему softmax и кросс-энтропию всегда ставят в паре.

```quiz
? Как выглядит one-hot для метки 1 при трёх классах?
+ [0, 1, 0]
- [1, 0, 0]
- [1, 1, 0]
> Единица — на месте с номером метки (с нуля).

? Чему равна кросс-энтропия, если сеть дала правильному классу вероятность 1?
= 0
> −log 1 = 0.

? Зачем из `z` вычитают максимум перед softmax?
+ чтобы экспонента не переполнилась; результат softmax от этого не меняется
- чтобы вероятности стали меньше
- чтобы убрать отрицательные числа
> Общий множитель e^(−max) сокращается.

? Чему равен градиент кросс-энтропии по входам softmax?
+ p − y: вероятности минус one-hot
- p · y
- log p
> Поэтому выходной слой обучается особенно просто.
```

## Практика

````task
id: ai-ex-7-batch-loss
title: Потеря по пачке
---
В первой строке ввода — `n K`, далее `n` строк по `K` чисел — **выходы последнего слоя** `z` (до softmax), затем строка с `n` правильными метками. Посчитайте устойчивый softmax, кросс-энтропию каждого примера и среднюю. Напечатайте для каждого примера `predicted P loss L` (предсказанный класс — наибольшая вероятность; потеря с 3 знаками), затем `mean loss M` и `accuracy A` (3 знака).
---starter
import numpy as np

n, K = map(int, input().split())
z = np.array([input().split() for _ in range(n)], dtype=np.float64)
labels = np.array(input().split(), dtype=np.int64)
---solution
import numpy as np

n, K = map(int, input().split())
z = np.array([input().split() for _ in range(n)], dtype=np.float64)
labels = np.array(input().split(), dtype=np.int64)
e = np.exp(z - z.max(axis=1, keepdims=True))
p = e / e.sum(axis=1, keepdims=True)
losses = -np.log(p[np.arange(n), labels])
predicted = p.argmax(axis=1)
for k, l in zip(predicted, losses):
    print("predicted", int(k), "loss", round(float(l), 3))
print("mean loss", round(float(losses.mean()), 3))
print("accuracy", round(float((predicted == labels).mean()), 3))
---tests
stdin: 3 3\n2 1 0\n0 0 5\n1000 999 0\n0 1 0
stdout:
predicted 0 loss 0.408
predicted 2 loss 5.013
predicted 0 loss 0.313
mean loss 1.911
accuracy 0.667
===
stdin: 2 2\n0 0\n3 -3\n1 0
stdout:
predicted 0 loss 0.693
predicted 0 loss 0.002
mean loss 0.348
accuracy 0.5
---hint
Не забудьте вычесть максимум строки: в первом тесте есть число 1000.
````

````task
id: ai-ex-7-grad-check
title: Градиент p − y
---
В первой строке ввода — выходы `z` одного примера, во второй — правильная метка. Напечатайте `formula:` и градиент `p − y` (4 знака), затем `numeric:` и численный градиент — центральная разность с шагом `1e-5` по каждому `z` (4 знака), и `max difference D` — наибольшее расхождение, округлённое до 6 знаков. Значения с `+ 0.0`, чтобы не было `-0.0`.
---starter
import numpy as np

z = np.array(input().split(), dtype=np.float64)
label = int(input())
---solution
import numpy as np

z = np.array(input().split(), dtype=np.float64)
label = int(input())


def loss(v):
    p = np.exp(v - v.max())
    p /= p.sum()
    return -np.log(p[label])


p = np.exp(z - z.max())
p /= p.sum()
formula = p - np.eye(len(z))[label]
numeric = np.zeros(len(z))
for k in range(len(z)):
    d = np.zeros(len(z))
    d[k] = 1e-5
    numeric[k] = (loss(z + d) - loss(z - d)) / 2e-5
print("formula:", *[round(float(v), 4) + 0.0 for v in formula])
print("numeric:", *[round(float(v), 4) + 0.0 for v in numeric])
print("max difference", round(float(np.abs(formula - numeric).max()), 6) + 0.0)
---tests
stdin: 1 2 3\n0
stdout:
formula: -0.91 0.2447 0.6652
numeric: -0.91 0.2447 0.6652
max difference 0.0
===
stdin: 0.5 -1 4 0\n2
stdout:
formula: 0.0286 0.0064 -0.0524 0.0174
numeric: 0.0286 0.0064 -0.0524 0.0174
max difference 0.0
---hint
Центральная разность: `(loss(z + d) − loss(z − d)) / (2·шаг)`, где `d` — нули с шагом на месте `k`.
````
