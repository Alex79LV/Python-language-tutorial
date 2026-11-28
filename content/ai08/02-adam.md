---
id: ai-adam
title: RMSProp и Adam
summary: Свой шаг для каждого веса — деление на скользящий средний квадрат градиента; Adam как импульс плюс RMSProp с поправкой на начало; сравнение оптимизаторов на сети для цифр.
---

## Свой шаг каждому весу

Импульс ускоряет спуск, но шаг `η` у всех весов общий. А градиенты у разных весов бывают разного масштаба: в овраге из прошлого урока вдоль `y` градиент в 100 раз больше. **RMSProp** (Хинтон, 2012) делит шаг каждого веса на «типичный размер» его градиента — корень из скользящего среднего квадрата:

```
s ← ρ·s + (1 − ρ)·g²
w ← w − η · g / (√s + ε)
```

Крутое направление получает маленький шаг, пологое — большой, и овраг становится похож на круглую чашу. `ε` (около `1e-8`) защищает от деления на ноль.

**Adam** (Кингма и Ба, 2014) соединяет оба приёма: скользящее среднее градиента `m` (импульс) и скользящее среднее квадрата `s` (RMSProp). В начале `m` и `s` ещё близки к нулю (их начальное значение), поэтому их делят на `1 − βᵗ` — **поправка на смещение**:

```
m ← β1·m + (1 − β1)·g          s ← β2·s + (1 − β2)·g²
m̂ = m / (1 − β1ᵗ)               ŝ = s / (1 − β2ᵗ)
w ← w − η · m̂ / (√ŝ + ε)
```

Обычные значения: `β1 = 0,9`, `β2 = 0,999`, `η = 0,001` для больших сетей.

```python
import numpy as np

A = np.array([1.0, 100.0])                  # the ravine f = 0.5 * (x² + 100·y²)


def adam_steps(lr, limit=3000, b1=0.9, b2=0.999, eps=1e-8):
    p, m, s = np.array([-4.0, 1.0]), np.zeros(2), np.zeros(2)
    for t in range(1, limit + 1):
        g = A * p
        m = b1 * m + (1 - b1) * g
        s = b2 * s + (1 - b2) * g ** 2
        m_hat, s_hat = m / (1 - b1 ** t), s / (1 - b2 ** t)
        p = p - lr * m_hat / (np.sqrt(s_hat) + eps)
        if 0.5 * float((A * p ** 2).sum()) < 1e-6:
            return t
    return "not reached"


for lr in (0.05, 0.1, 0.3, 0.5):
    print(f"Adam, lr {lr}: {adam_steps(lr)} steps")
print("the first Adam step moves every weight by about lr:")
g = A * np.array([-4.0, 1.0])
m, s = 0.1 * g, 0.001 * g ** 2
print("  step =", (0.1 * (m / 0.1) / (np.sqrt(s / 0.001) + 1e-8)).round(4), " gradient was", g)
```

Обратите внимание на две вещи. Первый шаг Adam сдвигает **каждый** вес примерно на `η`, хотя градиенты различались в 25 раз: Adam смотрит на знак и «привычный» размер градиента, а не на его величину. И результат почти не зависит от `η` в широком диапазоне — поэтому Adam так любят: его не нужно долго настраивать.

## Оптимизаторы на настоящей сети

Сравним на сети для цифр из урока 7.6 (64 → 32 → 10, мини-пачки по 32) три оптимизатора — по 10 эпох каждый, с одинаковыми начальными весами. Оптимизатор — это функция, которая получает вес, его градиент и своё «состояние» (скорость, средние) и делает шаг:

```python
import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X_train, X_test, y_train, y_test = train_test_split(digits.data / 16, digits.target,
                                                    test_size=0.25, random_state=0, stratify=digits.target)


def sgd(w, g, state, lr=0.1):
    w -= lr * g


def momentum(w, g, state, lr=0.05, beta=0.9):
    state["v"] = beta * state.get("v", 0) + g
    w -= lr * state["v"]


def adam(w, g, state, lr=0.01, b1=0.9, b2=0.999, eps=1e-8):
    t = state["t"] = state.get("t", 0) + 1
    state["m"] = b1 * state.get("m", 0) + (1 - b1) * g
    state["s"] = b2 * state.get("s", 0) + (1 - b2) * g ** 2
    w -= lr * (state["m"] / (1 - b1 ** t)) / (np.sqrt(state["s"] / (1 - b2 ** t)) + eps)


def train(step, epochs=10):
    rng = np.random.default_rng(0)
    params = [rng.normal(0, np.sqrt(2 / 64), (64, 32)), np.zeros(32),
              rng.normal(0, np.sqrt(2 / 32), (32, 10)), np.zeros(10)]
    states = [{} for _ in params]
    for _ in range(epochs):
        order = rng.permutation(len(X_train))
        for start in range(0, len(order), 32):
            idx = order[start:start + 32]
            W1, b1, W2, b2 = params
            h_pre = X_train[idx] @ W1 + b1
            h = np.maximum(0, h_pre)
            z = h @ W2 + b2
            p = np.exp(z - z.max(axis=1, keepdims=True))
            p /= p.sum(axis=1, keepdims=True)
            dz = (p - np.eye(10)[y_train[idx]]) / len(idx)
            dh = dz @ W2.T
            dh[h_pre <= 0] = 0
            grads = [X_train[idx].T @ dh, dh.sum(axis=0), h.T @ dz, dz.sum(axis=0)]
            for w, g, state in zip(params, grads, states):
                step(w, g, state)
    W1, b1, W2, b2 = params
    z = np.maximum(0, X_train @ W1 + b1) @ W2 + b2
    p = np.exp(z - z.max(axis=1, keepdims=True))
    p /= p.sum(axis=1, keepdims=True)
    loss = -np.log(p[np.arange(len(y_train)), y_train]).mean()
    test = ((np.maximum(0, X_test @ W1 + b1) @ W2 + b2).argmax(axis=1) == y_test).mean()
    return loss, test


for name, step in (("SGD", sgd), ("momentum", momentum), ("Adam", adam)):
    loss, test = train(step)
    print(f"{name:8}: train loss {loss:.3f}, test accuracy {test:.3f}")
```

За то же число эпох импульс и Adam снизили потерю на обучающей выборке в 3–4 раза сильнее, чем простой SGD, и точность на тесте у них выше на 3 с лишним процента. На больших сетях выбор оптимизатора — это часы или дни обучения. Практическое правило: начинать с Adam; для сверхточного результата на больших задачах часто берут SGD с импульсом и долго подбирают шаг.

```quiz
? Что делает RMSProp со скоростью обучения каждого веса?
+ делит её на корень из скользящего среднего квадрата градиента этого веса
- умножает на номер шага
- делает одинаковой для всех весов
> Крутые направления получают маленький шаг, пологие — большой.

? Из каких двух идей состоит Adam?
+ импульс (среднее градиента) и RMSProp (среднее квадрата градиента)
- dropout и нормализация
- перцептрон и softmax
> Плюс поправка на смещение в начале обучения.

? Зачем в Adam поправка `1 / (1 − βᵗ)`?
+ в начале средние m и s занижены, потому что стартуют с нуля
- чтобы шаг рос со временем
- чтобы не делить на ноль
> Через несколько сотен шагов поправка почти равна 1.

? Почему Adam популярен?
+ хорошо работает при широком диапазоне скорости обучения, мало настройки
- он всегда даёт лучшую точность
- ему не нужны градиенты
> На больших задачах SGD с импульсом иногда даёт результат чуть лучше.
```

## Практика

````task
id: ai-ex-8-adam-steps
title: Шаги Adam вручную
---
Функция `f(w) = (w − 3)²`, градиент `2(w − 3)`. В строке ввода — `w0 lr steps`. Сделайте `steps` шагов Adam (`β1 = 0.9`, `β2 = 0.999`, `ε = 1e-8`, `m = s = 0`, `t` с 1) и после каждого печатайте `t m_hat s_hat w` (4 знака, `+ 0.0`).
---starter
import math

w, lr, steps = input().split()
w, lr, steps = float(w), float(lr), int(steps)
m = s = 0.0
---solution
import math

w, lr, steps = input().split()
w, lr, steps = float(w), float(lr), int(steps)
m = s = 0.0
for t in range(1, steps + 1):
    g = 2 * (w - 3)
    m = 0.9 * m + 0.1 * g
    s = 0.999 * s + 0.001 * g * g
    m_hat = m / (1 - 0.9 ** t)
    s_hat = s / (1 - 0.999 ** t)
    w -= lr * m_hat / (math.sqrt(s_hat) + 1e-8)
    print(t, round(m_hat, 4) + 0.0, round(s_hat, 4) + 0.0, round(w, 4) + 0.0)
---tests
stdin: 0 0.5 4
stdout:
1 -6.0 36.0 0.5
2 -5.4737 30.4972 0.9956
3 -4.9331 25.6836 1.4823
4 -4.3813 21.5599 1.9541
===
stdin: 10 1 3
stdout:
1 14.0 196.0 9.0
2 12.9474 169.987 8.0069
3 11.8649 146.7274 7.0274
---hint
На первом шаге `m̂ = g`, `ŝ = g²`, и вес сдвигается ровно на `lr` в сторону минимума.
````

````task
id: ai-ex-8-rmsprop
title: RMSProp в овраге
---
Овраг `f(x, y) = ½(x² + 100·y²)` с началом `(−4, 1)`. В строке ввода — `lr rho steps`. Сделайте `steps` шагов RMSProp (`s = 0`; `s ← rho·s + (1 − rho)·g²`, `p ← p − lr·g / (√s + 1e-8)`, всё по компонентам). Напечатайте конечную точку `x y` и значение `f` (4 знака, `+ 0.0`).
---starter
import numpy as np

lr, rho, steps = input().split()
lr, rho, steps = float(lr), float(rho), int(steps)
A = np.array([1.0, 100.0])
p = np.array([-4.0, 1.0])
---solution
import numpy as np

lr, rho, steps = input().split()
lr, rho, steps = float(lr), float(rho), int(steps)
A = np.array([1.0, 100.0])
p = np.array([-4.0, 1.0])
s = np.zeros(2)
for _ in range(steps):
    g = A * p
    s = rho * s + (1 - rho) * g ** 2
    p = p - lr * g / (np.sqrt(s) + 1e-8)
f = 0.5 * float((A * p ** 2).sum())
print(round(float(p[0]), 4) + 0.0, round(float(p[1]), 4) + 0.0, round(f, 4) + 0.0)
---tests
stdin: 0.01 0.9 100
stdout:
-2.9323 0.0876 4.6828
===
stdin: 0.1 0.9 30
stdout:
-0.8813 0.0 0.3884
---hint
Все операции — над массивами из двух чисел; numpy делает их по компонентам.
````
