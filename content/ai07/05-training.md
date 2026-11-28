---
id: ai-training
title: Обучение сети
summary: Цикл обучения — прямой проход, потеря, обратный проход, шаг; начальные веса; скорость обучения; мини-пачки и эпохи; граница, которую выучила сеть.
---

## Цикл обучения

Всё готово: прямой проход (урок 7.2), потеря (7.3), градиенты (7.4). Обучение — повторение четырёх шагов:

1. **прямой проход**: ответы сети на пачке примеров;
2. **потеря**: насколько ответы плохи;
3. **обратный проход**: градиенты по всем весам;
4. **шаг**: каждый вес `W ← W − η · dW`.

Данные — «две луны» (`make_moons`): точки двух классов, свёрнутые полумесяцами друг в друга. Прямой их не разделить, а сети со скрытым слоем — по силам.

**Начальные веса** берут случайными: если все веса одинаковы, все нейроны слоя считают одно и то же и получают одинаковые градиенты — так и останутся копиями друг друга. Масштаб случайности важен: для ReLU берут нормальное распределение с разбросом `√(2 / входов)` (инициализация Хе, 2015), чтобы сигнал не затухал и не взрывался от слоя к слою (подробнее — в части 8).

```python
import numpy as np
import matplotlib.pyplot as plt
from sklearn.datasets import make_moons

X, labels = make_moons(n_samples=200, noise=0.2, random_state=0)
Y = np.eye(2)[labels]
rng = np.random.default_rng(0)
H = 16
W1, b1 = rng.normal(0, np.sqrt(2 / 2), (2, H)), np.zeros(H)
W2, b2 = rng.normal(0, np.sqrt(2 / H), (H, 2)), np.zeros(2)


def forward(X):
    h_pre = X @ W1 + b1
    h = np.maximum(0, h_pre)
    z = h @ W2 + b2
    p = np.exp(z - z.max(axis=1, keepdims=True))
    return h_pre, h, p / p.sum(axis=1, keepdims=True)


lr, history = 0.5, []
for epoch in range(1, 1501):
    h_pre, h, p = forward(X)                                       # 1. forward
    loss = -np.log(p[np.arange(len(X)), labels]).mean()            # 2. loss
    history.append(loss)
    dz = (p - Y) / len(X)                                          # 3. backward
    dW2, db2 = h.T @ dz, dz.sum(axis=0)
    dh = dz @ W2.T
    dh[h_pre <= 0] = 0
    dW1, db1 = X.T @ dh, dh.sum(axis=0)
    W1 -= lr * dW1; b1 -= lr * db1; W2 -= lr * dW2; b2 -= lr * db2  # 4. step
    if epoch in (1, 10, 100, 500, 1500):
        accuracy = (p.argmax(axis=1) == labels).mean()
        print(f"epoch {epoch:4}: loss {loss:.3f}, accuracy {accuracy:.3f}")

xx, yy = np.meshgrid(np.linspace(-1.6, 2.6, 200), np.linspace(-1.2, 1.7, 200))
grid_p = forward(np.column_stack([xx.ravel(), yy.ravel()]))[2][:, 1].reshape(xx.shape)
fig, axes = plt.subplots(1, 2, figsize=(12, 3.6))
axes[0].plot(history)
axes[0].set_xlabel("epoch")
axes[0].set_ylabel("loss")
axes[0].set_title("training loss")
axes[1].contourf(xx, yy, grid_p, levels=20, cmap="coolwarm", alpha=0.6)
axes[1].scatter(X[:, 0], X[:, 1], c=labels, cmap="coolwarm", s=12, edgecolors="black", linewidths=0.3)
axes[1].set_title("what the network learned: P(class 1)")
plt.show()
```

Потеря падает быстро в начале и медленно потом; граница, которую провела сеть, изогнута по форме лун. Шестнадцать нейронов ReLU — это шестнадцать «изломов», из которых сеть собрала кривую.

## Скорость обучения

`η` — главный гиперпараметр обучения. Мала — сеть учится медленно; велика — шаги перепрыгивают минимум, и потеря скачет или растёт (урок 2.5):

```python
import numpy as np
from sklearn.datasets import make_moons

X, labels = make_moons(n_samples=200, noise=0.2, random_state=0)
Y = np.eye(2)[labels]


def train(lr, epochs, H=16, seed=0):
    rng = np.random.default_rng(seed)
    W1, b1 = rng.normal(0, 1.0, (2, H)), np.zeros(H)
    W2, b2 = rng.normal(0, np.sqrt(2 / H), (H, 2)), np.zeros(2)
    for _ in range(epochs):
        h_pre = X @ W1 + b1
        h = np.maximum(0, h_pre)
        z = h @ W2 + b2
        p = np.exp(z - z.max(axis=1, keepdims=True))
        p /= p.sum(axis=1, keepdims=True)
        dz = (p - Y) / len(X)
        dh = dz @ W2.T
        dh[h_pre <= 0] = 0
        W2 -= lr * h.T @ dz; b2 -= lr * dz.sum(axis=0)
        W1 -= lr * X.T @ dh; b1 -= lr * dh.sum(axis=0)
    return -np.log(p[np.arange(len(X)), labels]).mean()


for lr in (0.01, 0.1, 0.5, 2.0, 10.0):
    print(f"lr {lr:5}: loss after 300 epochs {train(lr, 300):.3f}")
```

Хорошая скорость — где-то посередине, и её подбирают по кривой потерь. В части 8 появятся оптимизаторы, которые подстраивают шаг сами.

## Мини-пачки

Выше каждый шаг считал градиент по **всем** примерам. Для 200 точек это быстро, для миллиона снимков — нет. **Стохастический градиентный спуск по мини-пачкам** (*mini-batch SGD*): в каждой эпохе перемешать примеры, разрезать на пачки по 32–256 и делать шаг после **каждой** пачки. Градиент по пачке — приблизительный, «шумный», но шагов за эпоху гораздо больше, и в сумме обучение идёт быстрее. Шум даже помогает: не даёт застрять в плохом месте.

```python
import numpy as np

rng = np.random.default_rng(42)
n, batch_size = 10, 4
for epoch in range(2):
    order = rng.permutation(n)
    batches = [order[i:i + batch_size].tolist() for i in range(0, n, batch_size)]
    print(f"epoch {epoch + 1}: {batches}")
```

Каждый пример попадает в эпоху ровно один раз, а состав пачек каждый раз новый. Последняя пачка может быть меньше. Так устроены и обучение цифр в следующем уроке, и `DataLoader` в PyTorch (часть 10).

```quiz
? Какие четыре шага повторяет цикл обучения?
+ прямой проход, потеря, обратный проход, шаг по весам
- перемешивание, сортировка, проверка, сохранение
- прямой проход, шаг, потеря, прямой проход
> Градиенты нужны до шага, а для градиентов нужен прямой проход.

? Почему начальные веса нельзя сделать одинаковыми?
+ нейроны слоя будут считать одно и то же и получать одинаковые градиенты
- сеть не запустится
- потеря станет отрицательной
> Случайность «разводит» нейроны по разным ролям.

? Что будет при слишком большой скорости обучения?
+ шаги перепрыгивают минимум, потеря скачет или растёт
- обучение станет точнее
- сеть переобучится
> Урок 2.5: шаг пропорционален градиенту и η.

? Сколько шагов по весам сделает мини-пачечный спуск за эпоху при 1000 примерах и пачке 100?
= 10
> По шагу на пачку.
```

## Практика

````task
id: ai-ex-7-batches
title: Разрезать на пачки
---
В первой строке ввода — `n batch_size seed epochs`. Для каждой эпохи перемешайте номера `0 … n − 1` одним и тем же генератором `rng = np.random.default_rng(seed)` (создать один раз, `rng.permutation(n)` в каждой эпохе) и разрежьте на пачки по порядку. Напечатайте для каждой эпохи `epoch E: S steps`, где `S` — число пачек, и затем пачки — по строке, номера через пробел.
---starter
import numpy as np

n, batch_size, seed, epochs = map(int, input().split())
rng = np.random.default_rng(seed)
---solution
import numpy as np

n, batch_size, seed, epochs = map(int, input().split())
rng = np.random.default_rng(seed)
for epoch in range(1, epochs + 1):
    order = rng.permutation(n)
    batches = [order[i:i + batch_size] for i in range(0, n, batch_size)]
    print(f"epoch {epoch}: {len(batches)} steps")
    for b in batches:
        print(*b.tolist())
---tests
stdin: 7 3 1 2
stdout:
epoch 1: 3 steps
5 0 1
4 2 6
3
epoch 2: 3 steps
1 6 2
3 4 5
0
===
stdin: 4 4 5 1
stdout:
epoch 1: 1 steps
3 1 2 0
---hint
Пачки — срезы `order[i:i + batch_size]` для `i` от 0 с шагом `batch_size`.
````

````task
id: ai-ex-7-xor-train
title: Сеть учит XOR
---
Обучите сеть `2 → H → 2` (ReLU, softmax, кросс-энтропия) на четырёх примерах XOR (входы `(0,0) (0,1) (1,0) (1,1)`, метки `0 1 1 0`) полным градиентным спуском, как в уроке. В строке ввода — `H lr epochs seed`. Начальные веса: `rng = np.random.default_rng(seed)`, `W1 = rng.normal(0, 1, (2, H))`, затем `W2 = rng.normal(0, 1, (H, 2))`, сдвиги нулевые. Напечатайте потерю после обучения (`loss L`, 3 знака) и `learned yes`, если предсказанные классы (наибольшая вероятность) всех четырёх примеров верны, иначе `learned no`.
---starter
import numpy as np

H, lr, epochs, seed = input().split()
H, lr, epochs, seed = int(H), float(lr), int(epochs), int(seed)
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=np.float64)
labels = np.array([0, 1, 1, 0])
Y = np.eye(2)[labels]
rng = np.random.default_rng(seed)
---solution
import numpy as np

H, lr, epochs, seed = input().split()
H, lr, epochs, seed = int(H), float(lr), int(epochs), int(seed)
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=np.float64)
labels = np.array([0, 1, 1, 0])
Y = np.eye(2)[labels]
rng = np.random.default_rng(seed)
W1, b1 = rng.normal(0, 1, (2, H)), np.zeros(H)
W2, b2 = rng.normal(0, 1, (H, 2)), np.zeros(2)


def forward():
    h_pre = X @ W1 + b1
    h = np.maximum(0, h_pre)
    z = h @ W2 + b2
    p = np.exp(z - z.max(axis=1, keepdims=True))
    return h_pre, h, p / p.sum(axis=1, keepdims=True)


for _ in range(epochs):
    h_pre, h, p = forward()
    dz = (p - Y) / 4
    dh = dz @ W2.T
    dh[h_pre <= 0] = 0
    W2 -= lr * h.T @ dz
    b2 -= lr * dz.sum(axis=0)
    W1 -= lr * X.T @ dh
    b1 -= lr * dh.sum(axis=0)
_, _, p = forward()
print("loss", round(float(-np.log(p[np.arange(4), labels]).mean()), 3))
print("learned", "yes" if (p.argmax(axis=1) == labels).all() else "no")
---tests
stdin: 8 0.5 500 0
stdout:
loss 0.002
learned yes
===
stdin: 2 0.5 500 3
stdout:
loss 0.693
learned no
---hint
Это код урока на четырёх примерах. Со слишком маленьким скрытым слоем сеть может не выучить XOR: ReLU-нейрон, который «выключился» на всех примерах, больше не получает градиента. Потеря 0,693 = −log 0,5 означает, что сеть отвечает «50 на 50» на всё.
````
