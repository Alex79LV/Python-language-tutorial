---
id: ai-regularization
title: Переобучение сети, L2 и ранняя остановка
summary: Кривые обучения на маленькой выборке; когда потеря на проверке начинает расти; штраф L2 за большие веса; ранняя остановка по проверочной выборке.
---

## Кривые обучения

Сеть с тысячами весов легко запоминает маленькую выборку (урок 6.6). Обучим сеть 64 → 128 → 10 всего на **150** цифрах и после каждой эпохи будем смотреть потерю на остальных, отложенных цифрах. Графики потерь по эпохам называются **кривыми обучения** — главный инструмент, чтобы понять, что происходит с сетью.

```python
import numpy as np
import matplotlib.pyplot as plt
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X_train, X_val, y_train, y_val = train_test_split(digits.data / 16, digits.target, train_size=150,
                                                  random_state=0, stratify=digits.target)


def softmax(z):
    e = np.exp(z - z.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


def train(l2=0.0, epochs=800, lr=0.5, H=128):
    rng = np.random.default_rng(0)
    W1, b1 = rng.normal(0, np.sqrt(2 / 64), (64, H)), np.zeros(H)
    W2, b2 = rng.normal(0, np.sqrt(2 / H), (H, 10)), np.zeros(10)
    Y = np.eye(10)[y_train]
    train_loss, val_loss = [], []
    for _ in range(epochs):
        h_pre = X_train @ W1 + b1
        h = np.maximum(0, h_pre)
        p = softmax(h @ W2 + b2)
        train_loss.append(-np.log(p[np.arange(len(y_train)), y_train]).mean())
        pv = softmax(np.maximum(0, X_val @ W1 + b1) @ W2 + b2)
        val_loss.append(-np.log(pv[np.arange(len(y_val)), y_val]).mean())
        dz = (p - Y) / len(y_train)
        dh = dz @ W2.T
        dh[h_pre <= 0] = 0
        W2 -= lr * (h.T @ dz + l2 * W2); b2 -= lr * dz.sum(axis=0)
        W1 -= lr * (X_train.T @ dh + l2 * W1); b1 -= lr * dh.sum(axis=0)
    accuracy = ((np.maximum(0, X_val @ W1 + b1) @ W2 + b2).argmax(axis=1) == y_val).mean()
    return train_loss, val_loss, accuracy, float(np.sqrt((W1 ** 2).sum() + (W2 ** 2).sum()))


train_loss, val_loss, accuracy, norm = train()
best = int(np.argmin(val_loss))
print(f"train loss at the end {train_loss[-1]:.4f}")
print(f"validation loss: lowest {val_loss[best]:.3f} at epoch {best + 1}, at the end {val_loss[-1]:.3f}")
print(f"validation accuracy {accuracy:.3f}")

plt.figure(figsize=(8, 3.4))
plt.plot(train_loss, label="training")
plt.plot(val_loss, label="validation")
plt.axvline(best, color="gray", linestyle="--")
plt.ylim(0, 1.5)
plt.xlabel("epoch")
plt.ylabel("loss")
plt.legend()
plt.show()
```

Потеря на обучающих цифрах падает почти до нуля: сеть их запомнила. Потеря на проверочных сначала падает, а потом **растёт** — сеть стала слишком уверенно отвечать на незнакомые цифры, подстраиваясь под мелочи 150 примеров. Это переобучение, видимое на графике.

## Штраф за большие веса: L2

Переобученная сеть обычно держит **большие** веса: чтобы провести границу через каждую точку, нужны резкие изгибы. **L2-регуляризация** (*weight decay*) добавляет к потере штраф `λ/2 · Σ w²` — сумму квадратов всех весов. Градиент штрафа — просто `λ·w`, поэтому в шаге появляется одно слагаемое:

`W ← W − η·(dW + λ·W)`

Каждый шаг немного «стягивает» веса к нулю, и сеть выбирает более плавное решение. Сдвиги обычно не штрафуют.

```python
import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X_train, X_val, y_train, y_val = train_test_split(digits.data / 16, digits.target, train_size=150,
                                                  random_state=0, stratify=digits.target)


def softmax(z):
    e = np.exp(z - z.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


def train(l2=0.0, epochs=800, lr=0.5, H=128):
    rng = np.random.default_rng(0)
    W1, b1 = rng.normal(0, np.sqrt(2 / 64), (64, H)), np.zeros(H)
    W2, b2 = rng.normal(0, np.sqrt(2 / H), (H, 10)), np.zeros(10)
    Y = np.eye(10)[y_train]
    for _ in range(epochs):
        h_pre = X_train @ W1 + b1
        h = np.maximum(0, h_pre)
        p = softmax(h @ W2 + b2)
        dz = (p - Y) / len(y_train)
        dh = dz @ W2.T
        dh[h_pre <= 0] = 0
        W2 -= lr * (h.T @ dz + l2 * W2); b2 -= lr * dz.sum(axis=0)
        W1 -= lr * (X_train.T @ dh + l2 * W1); b1 -= lr * dh.sum(axis=0)
    pv = softmax(np.maximum(0, X_val @ W1 + b1) @ W2 + b2)
    val_loss = -np.log(pv[np.arange(len(y_val)), y_val]).mean()
    accuracy = (pv.argmax(axis=1) == y_val).mean()
    return val_loss, accuracy, float(np.sqrt((W1 ** 2).sum() + (W2 ** 2).sum()))


for l2 in (0.0, 0.003, 0.03, 0.1):
    val_loss, accuracy, norm = train(l2)
    print(f"lambda {l2:5}: validation loss {val_loss:.3f}, accuracy {accuracy:.3f}, size of weights {norm:.1f}")
```

С умеренным `λ` веса заметно меньше, а потеря и точность на проверке лучше. Слишком большой `λ` не даёт сети выучить даже главное — недообучение. `λ` — ещё один гиперпараметр, его выбирают по проверочной выборке.

## Ранняя остановка

Самая простая защита — **остановиться вовремя**: следить за потерей на проверочной выборке и сохранить веса той эпохи, где она была наименьшей (на графике выше — пунктир). Обычно ждут «терпение» (*patience*) — несколько эпох без улучшения — и только тогда останавливаются. Ранняя остановка ничего не стоит, и её используют почти всегда вместе с другими приёмами.

Важно: проверочная выборка здесь работает как часть обучения (мы по ней выбираем эпоху и `λ`). Честная итоговая оценка — по отдельной **тестовой** выборке, которая в выборе не участвовала (урок 6.6).

```quiz
? Что на кривых обучения выдаёт переобучение?
+ потеря на обучающей выборке падает, а на проверочной начинает расти
- обе потери растут
- обе потери падают одинаково
> Сеть запоминает обучающие примеры в ущерб новым.

? Что добавляет L2-регуляризация к шагу градиентного спуска?
+ слагаемое λ·W, которое стягивает веса к нулю
- случайный шум
- нормировку входов
> Градиент штрафа λ/2·Σw² равен λ·w.

? Что будет при слишком большом λ?
+ недообучение: сеть не выучит даже главное
- переобучение усилится
- обучение ускорится без последствий
> Веса будут слишком малы, чтобы описать закономерность.

? Как работает ранняя остановка?
+ останавливает обучение там, где потеря на проверочной выборке была наименьшей
- останавливает обучение после первой эпохи
- уменьшает скорость обучения
> Сохраняют веса лучшей эпохи.
```

## Практика

````task
id: ai-ex-8-early-stop
title: Ранняя остановка с терпением
---
В первой строке ввода — «терпение» `patience`, во второй — потери на проверочной выборке по эпохам (эпохи с 1). Остановка происходит, когда `patience` эпох подряд потеря не стала меньше лучшей на тот момент. Напечатайте `stopped at epoch E` (на какой эпохе остановились; если не остановились — `not stopped`) и `best epoch B loss L` — эпоху с наименьшей потерей среди просмотренных (при равенстве — первую), `L` как во вводе.
---starter
patience = int(input())
losses = [float(v) for v in input().split()]
---solution
patience = int(input())
losses = [float(v) for v in input().split()]
best_epoch, best_loss, waited, stopped = 0, float("inf"), 0, None
for epoch, loss in enumerate(losses, start=1):
    if loss < best_loss:
        best_epoch, best_loss, waited = epoch, loss, 0
    else:
        waited += 1
        if waited == patience:
            stopped = epoch
            break
print(f"stopped at epoch {stopped}" if stopped else "not stopped")
print("best epoch", best_epoch, "loss", best_loss)
---tests
stdin: 2\n0.9 0.7 0.6 0.65 0.62 0.61 0.7
stdout:
stopped at epoch 5
best epoch 3 loss 0.6
===
stdin: 3\n1.0 0.8 0.81 0.79 0.8 0.78
stdout:
not stopped
best epoch 6 loss 0.78
---hint
Счётчик ожидания сбрасывается в 0 при каждом улучшении.
````

````task
id: ai-ex-8-l2-step
title: Шаг с L2
---
Линейная модель `ŷ = X @ w` (без сдвига) и потеря «среднее квадратов ошибок + `λ/2·Σw²`». В первой строке ввода — `n d lam lr steps`, далее `n` строк по `d` признаков и последним числом ответ `y`. Начиная с `w = 0`, сделайте `steps` шагов градиентного спуска: градиент `2·Xᵀ(X@w − y)/n + λ·w`. Напечатайте итоговые веса через пробел и потерю с штрафом (по 4 знака, `+ 0.0`).
---starter
import numpy as np

n, d, lam, lr, steps = input().split()
n, d, lam, lr, steps = int(n), int(d), float(lam), float(lr), int(steps)
data = np.array([input().split() for _ in range(n)], dtype=np.float64)
X, y = data[:, :d], data[:, d]
---solution
import numpy as np

n, d, lam, lr, steps = input().split()
n, d, lam, lr, steps = int(n), int(d), float(lam), float(lr), int(steps)
data = np.array([input().split() for _ in range(n)], dtype=np.float64)
X, y = data[:, :d], data[:, d]
w = np.zeros(d)
for _ in range(steps):
    grad = 2 * X.T @ (X @ w - y) / n + lam * w
    w -= lr * grad
loss = float(((X @ w - y) ** 2).mean() + lam / 2 * (w ** 2).sum())
print(*[round(float(v), 4) + 0.0 for v in w], round(loss, 4) + 0.0)
---tests
stdin: 3 1 0 0.1 200\n1 2\n2 4\n3 6
stdout:
2.0 0.0
===
stdin: 3 1 2 0.1 200\n1 2\n2 4\n3 6
stdout:
1.6471 3.2941
---hint
Без штрафа вес станет 2 (ответ ровно `2·x`); со штрафом он меньше — модель «стянута» к нулю.
````
