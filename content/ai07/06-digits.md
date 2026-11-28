---
id: ai-digits
title: Сеть читает цифры
summary: Рукописные цифры load_digits; сеть 64 → 32 → 10 на NumPy с мини-пачками; точность на тесте; ошибки сети и что «видят» скрытые нейроны; то же одной строкой в scikit-learn.
---

## Данные

`load_digits` — 1797 рукописных цифр, каждая — картинка 8 × 8 пикселей с яркостью от 0 до 16. Развернём картинку в 64 признака и поделим на 16, чтобы признаки были от 0 до 1:

```python
import numpy as np
import matplotlib.pyplot as plt
from sklearn.datasets import load_digits

digits = load_digits()
print("images:", digits.images.shape, " as features:", digits.data.shape)
print("digits of each kind:", np.bincount(digits.target).tolist())
print(digits.images[0].astype(np.int64))

fig, axes = plt.subplots(1, 10, figsize=(12, 1.6))
for ax, image, label in zip(axes, digits.images, digits.target):
    ax.imshow(image, cmap="gray_r")
    ax.set_title(str(label))
    ax.axis("off")
plt.show()
```

## Сеть и обучение

Соберём всё из этой части: 64 входа → 32 нейрона ReLU → 10 выходов и softmax; кросс-энтропия, обратное распространение, мини-пачки по 32 примера. Тестовую выборку откладываем и не трогаем до конца (урок 6.6).

```python
import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X_train, X_test, y_train, y_test = train_test_split(digits.data / 16, digits.target,
                                                    test_size=0.25, random_state=0, stratify=digits.target)
rng = np.random.default_rng(0)
H = 32
W1, b1 = rng.normal(0, np.sqrt(2 / 64), (64, H)), np.zeros(H)
W2, b2 = rng.normal(0, np.sqrt(2 / H), (H, 10)), np.zeros(10)


def forward(X):
    h_pre = X @ W1 + b1
    h = np.maximum(0, h_pre)
    z = h @ W2 + b2
    p = np.exp(z - z.max(axis=1, keepdims=True))
    return h_pre, h, p / p.sum(axis=1, keepdims=True)


lr, batch_size = 0.1, 32
for epoch in range(1, 31):
    order = rng.permutation(len(X_train))
    for start in range(0, len(order), batch_size):
        idx = order[start:start + batch_size]
        X, y = X_train[idx], y_train[idx]
        h_pre, h, p = forward(X)
        dz = (p - np.eye(10)[y]) / len(idx)
        dh = dz @ W2.T
        dh[h_pre <= 0] = 0
        W2 -= lr * h.T @ dz; b2 -= lr * dz.sum(axis=0)
        W1 -= lr * X.T @ dh; b1 -= lr * dh.sum(axis=0)
    if epoch % 10 == 0:
        p_train = forward(X_train)[2]
        loss = -np.log(p_train[np.arange(len(y_train)), y_train]).mean()
        print(f"epoch {epoch}: loss {loss:.3f}, train accuracy {(p_train.argmax(axis=1) == y_train).mean():.3f}")

predicted = forward(X_test)[2].argmax(axis=1)
print("test accuracy:", round(float((predicted == y_test).mean()), 3))
print("mistakes:", int((predicted != y_test).sum()), "of", len(y_test))
```

Около 50 строк NumPy — и сеть правильно читает подавляющее большинство незнакомых ей цифр. Ни одного правила «у семёрки есть горизонтальная черта» мы не писали: веса сами подстроились под примеры.

## Где сеть ошибается и что она видит

Посмотрим на ошибки и на веса скрытых нейронов. Каждый столбец `W1` — 64 числа, то есть картинка 8 × 8: какой узор сильнее всего включает этот нейрон.

```python
import numpy as np
import matplotlib.pyplot as plt
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X_train, X_test, y_train, y_test = train_test_split(digits.data / 16, digits.target,
                                                    test_size=0.25, random_state=0, stratify=digits.target)
rng = np.random.default_rng(0)
W1, b1 = rng.normal(0, np.sqrt(2 / 64), (64, 32)), np.zeros(32)
W2, b2 = rng.normal(0, np.sqrt(2 / 32), (32, 10)), np.zeros(10)
for epoch in range(30):
    order = rng.permutation(len(X_train))
    for start in range(0, len(order), 32):
        idx = order[start:start + 32]
        h_pre = X_train[idx] @ W1 + b1
        h = np.maximum(0, h_pre)
        z = h @ W2 + b2
        p = np.exp(z - z.max(axis=1, keepdims=True))
        p /= p.sum(axis=1, keepdims=True)
        dz = (p - np.eye(10)[y_train[idx]]) / len(idx)
        dh = dz @ W2.T
        dh[h_pre <= 0] = 0
        W2 -= 0.1 * h.T @ dz; b2 -= 0.1 * dz.sum(axis=0)
        W1 -= 0.1 * X_train[idx].T @ dh; b1 -= 0.1 * dh.sum(axis=0)

predicted = (np.maximum(0, X_test @ W1 + b1) @ W2 + b2).argmax(axis=1)
wrong = np.flatnonzero(predicted != y_test)
pairs = sorted(zip(y_test[wrong].tolist(), predicted[wrong].tolist()))
print("true -> predicted:", pairs)

fig, axes = plt.subplots(2, 8, figsize=(12, 3.4))
for ax, i in zip(axes[0], wrong[:8]):
    ax.imshow(X_test[i].reshape(8, 8), cmap="gray_r")
    ax.set_title(f"{y_test[i]} -> {predicted[i]}", color="tab:red")
    ax.axis("off")
for k, ax in enumerate(axes[1]):
    ax.imshow(W1[:, k].reshape(8, 8), cmap="RdBu")
    ax.set_title(f"neuron {k}")
    ax.axis("off")
plt.show()
```

В верхнем ряду — ошибки: часто это цифры, которые и человек прочтёт с трудом. В нижнем — веса скрытых нейронов: красное — пиксели, которые включают нейрон, синее — гасят. Это «детекторы» штрихов и пятен, которые сеть придумала сама; выходной слой складывает из них ответ. Ровно эту идею свёрточные сети (часть 9) доведут до настоящих фотографий.

## То же одной строкой

Всё, что мы написали, есть в scikit-learn — `MLPClassifier`: те же слои, ReLU, softmax, мини-пачки, а вместо простого шага — оптимизатор Adam (часть 8).

```python
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier

digits = load_digits()
X_train, X_test, y_train, y_test = train_test_split(digits.data / 16, digits.target,
                                                    test_size=0.25, random_state=0, stratify=digits.target)
net = MLPClassifier(hidden_layer_sizes=(32,), batch_size=32, max_iter=300, random_state=0)
net.fit(X_train, y_train)
print("weights:", [w.shape for w in net.coefs_])
print("epochs:", net.n_iter_, " test accuracy:", round(net.score(X_test, y_test), 3))
```

Писать сеть руками нужно один раз — чтобы понимать, что делает библиотека. Дальше работают библиотеки; в части 10 — PyTorch, где обратный проход строится автоматически.

```quiz
? Сколько входов у сети для цифр 8 × 8?
= 64
> Картинка разворачивается в вектор из 64 яркостей.

? Зачем яркости делят на 16?
+ чтобы признаки были от 0 до 1 и обучение шло устойчиво
- чтобы картинка стала чёрно-белой
- чтобы уменьшить число признаков
> Тот же смысл, что у масштабирования признаков в уроке 6.2.

? Что показывает столбец `W1` скрытого нейрона, нарисованный как картинка 8 × 8?
+ какой узор пикселей сильнее всего включает этот нейрон
- цифру, которую нейрон распознаёт
- ошибки сети
> Нейрон считает скалярное произведение входа со своим столбцом весов.

? Сколько весов (без сдвигов) в сети 64 → 32 → 10?
= 2368
> 64·32 + 32·10 = 2048 + 320.
```

## Практика

````task
id: ai-ex-7-predict
title: Ответ обученной сети
---
Сеть урока обучается за несколько секунд — повторите её **точно как в уроке** (те же данные, деление, зерно, порядок действий, 30 эпох) и проверьте на тестовых примерах с номерами из строки ввода. Для каждого номера `i` напечатайте `i true T predicted P confidence C` — настоящую цифру, ответ сети и вероятность ответа с 2 знаками.
---starter
import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X_train, X_test, y_train, y_test = train_test_split(digits.data / 16, digits.target,
                                                    test_size=0.25, random_state=0, stratify=digits.target)
indices = [int(v) for v in input().split()]
---solution
import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X_train, X_test, y_train, y_test = train_test_split(digits.data / 16, digits.target,
                                                    test_size=0.25, random_state=0, stratify=digits.target)
indices = [int(v) for v in input().split()]
rng = np.random.default_rng(0)
H = 32
W1, b1 = rng.normal(0, np.sqrt(2 / 64), (64, H)), np.zeros(H)
W2, b2 = rng.normal(0, np.sqrt(2 / H), (H, 10)), np.zeros(10)


def forward(X):
    h_pre = X @ W1 + b1
    h = np.maximum(0, h_pre)
    z = h @ W2 + b2
    p = np.exp(z - z.max(axis=1, keepdims=True))
    return h_pre, h, p / p.sum(axis=1, keepdims=True)


for epoch in range(30):
    order = rng.permutation(len(X_train))
    for start in range(0, len(order), 32):
        idx = order[start:start + 32]
        X, y = X_train[idx], y_train[idx]
        h_pre, h, p = forward(X)
        dz = (p - np.eye(10)[y]) / len(idx)
        dh = dz @ W2.T
        dh[h_pre <= 0] = 0
        W2 -= 0.1 * h.T @ dz
        b2 -= 0.1 * dz.sum(axis=0)
        W1 -= 0.1 * X.T @ dh
        b1 -= 0.1 * dh.sum(axis=0)
p = forward(X_test[indices])[2]
for i, row in zip(indices, p):
    print(i, "true", int(y_test[i]), "predicted", int(row.argmax()), "confidence", round(float(row.max()), 2))
---tests
stdin: 0 1 2 3
stdout:
0 true 2 predicted 2 confidence 0.88
1 true 0 predicted 0 confidence 1.0
2 true 4 predicted 4 confidence 1.0
3 true 9 predicted 9 confidence 1.0
===
stdin: 100 200
stdout:
100 true 4 predicted 4 confidence 0.97
200 true 8 predicted 8 confidence 0.99
---hint
Скопируйте сеть и цикл обучения из урока; ответ на нужные примеры — `forward(X_test[indices])`.
````

````task
id: ai-ex-7-confusion-digits
title: Какие цифры путаются
---
Обучите `MLPClassifier(hidden_layer_sizes=(H,), batch_size=32, max_iter=300, random_state=0)` на цифрах (деление как в уроке), где `H` — в строке ввода (от 24 нейронов и больше: с меньшим слоем 300 эпох не хватает, и scikit-learn предупреждает `ConvergenceWarning`). Посчитайте матрицу ошибок на тесте (`sklearn.metrics.confusion_matrix`). Напечатайте `accuracy A` (3 знака) и затем все ошибки — пары «настоящая → предсказанная», которые встретились хотя бы раз, от самых частых (при равенстве — по возрастанию пары): `T -> P: count`.
---starter
import numpy as np
from sklearn.datasets import load_digits
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier

digits = load_digits()
X_train, X_test, y_train, y_test = train_test_split(digits.data / 16, digits.target,
                                                    test_size=0.25, random_state=0, stratify=digits.target)
H = int(input())
---solution
import numpy as np
from sklearn.datasets import load_digits
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier

digits = load_digits()
X_train, X_test, y_train, y_test = train_test_split(digits.data / 16, digits.target,
                                                    test_size=0.25, random_state=0, stratify=digits.target)
H = int(input())
net = MLPClassifier(hidden_layer_sizes=(H,), batch_size=32, max_iter=300, random_state=0).fit(X_train, y_train)
cm = confusion_matrix(y_test, net.predict(X_test))
print("accuracy", round(float(np.trace(cm) / cm.sum()), 3))
errors = [(-int(cm[t, p]), t, p) for t in range(10) for p in range(10) if t != p and cm[t, p] > 0]
for minus_count, t, p in sorted(errors):
    print(f"{t} -> {p}: {-minus_count}")
---tests
stdin: 32
stdout:
accuracy 0.964
8 -> 1: 2
9 -> 3: 2
1 -> 8: 1
2 -> 1: 1
3 -> 2: 1
4 -> 1: 1
4 -> 8: 1
5 -> 3: 1
5 -> 7: 1
6 -> 1: 1
7 -> 3: 1
7 -> 9: 1
8 -> 9: 1
9 -> 5: 1
===
stdin: 128
stdout:
accuracy 0.98
8 -> 1: 2
1 -> 8: 1
2 -> 1: 1
4 -> 8: 1
5 -> 3: 1
6 -> 1: 1
7 -> 9: 1
9 -> 5: 1
---hint
Ошибки — клетки матрицы вне диагонали; сортировка по ключу `(−count, t, p)` даёт нужный порядок.
````
