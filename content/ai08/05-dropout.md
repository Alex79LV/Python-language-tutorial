---
id: ai-dropout
title: Dropout
summary: Случайное выключение нейронов при обучении; обратный dropout и масштаб 1/(1 − p); режимы обучения и предсказания; dropout как ансамбль сетей.
---

## Выключать нейроны случайно

**Dropout** (Хинтон, Шривастава и др., 2012–2014) — на каждом шаге обучения каждый нейрон скрытого слоя с вероятностью `p` **выключается**: его выход заменяют нулём. На следующем шаге выключаются другие, случайные.

Зачем ломать сеть нарочно? Нейрон не может рассчитывать на конкретных соседей — их может не оказаться. Ему приходится выучивать признак, полезный сам по себе, а не «подогнанный» под ошибки других нейронов. Другой взгляд: каждый шаг обучает **другую** подсеть, а готовая сеть — как бы усреднение огромного ансамбля подсетей (урок 6.5 про случайный лес — та же идея).

## Обратный dropout

При предсказании dropout выключают: нужны все нейроны и стабильный ответ. Но тогда на вход следующего слоя приходит больше сигнала, чем при обучении (выключенных нет). Поэтому при обучении выжившие значения **делят на `1 − p`**: в среднем сигнал тот же, что без dropout. Это **обратный dropout** (*inverted dropout*) — так он устроен в PyTorch и других библиотеках.

```python
import numpy as np

rng = np.random.default_rng(0)
h = np.ones((4, 8))                              # 4 examples, 8 hidden neurons, all = 1
p = 0.5


def dropout(h, p, training):
    if not training or p == 0:
        return h, None
    mask = (rng.random(h.shape) >= p) / (1 - p)   # 0 for dropped, 1/(1-p) for kept
    return h * mask, mask


out, mask = dropout(h, p, training=True)
print(out)
print("mean while training:", out.mean().round(3), " kept:", int((mask > 0).sum()), "of", mask.size)
print("prediction mode:", dropout(h, p, training=False)[0].mean())

big = np.ones((1000, 100))
print("mean over 100 000 values:", dropout(big, p, training=True)[0].mean().round(3))
```

На маленьком примере выжило 20 значений из 32, и среднее вышло 1,25 — случайность. На 100 000 значений среднее почти ровно 1, как и без dropout. При обратном проходе градиент проходит только через выжившие нейроны и умножается на ту же маску.

## Dropout на маленькой выборке

Та же сеть и те же 150 цифр, что в прошлом уроке. Сравним обучение без dropout и с `p = 0.5` на скрытом слое:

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


def train(drop, epochs=800, lr=0.5, H=128):
    rng = np.random.default_rng(0)
    W1, b1 = rng.normal(0, np.sqrt(2 / 64), (64, H)), np.zeros(H)
    W2, b2 = rng.normal(0, np.sqrt(2 / H), (H, 10)), np.zeros(10)
    Y = np.eye(10)[y_train]
    for _ in range(epochs):
        h_pre = X_train @ W1 + b1
        h = np.maximum(0, h_pre)
        mask = (rng.random(h.shape) >= drop) / (1 - drop)      # training mode
        h = h * mask
        p = softmax(h @ W2 + b2)
        dz = (p - Y) / len(y_train)
        dh = (dz @ W2.T) * mask
        dh[h_pre <= 0] = 0
        W2 -= lr * h.T @ dz; b2 -= lr * dz.sum(axis=0)
        W1 -= lr * X_train.T @ dh; b1 -= lr * dh.sum(axis=0)
    pv = softmax(np.maximum(0, X_val @ W1 + b1) @ W2 + b2)    # prediction mode: no dropout
    val_loss = -np.log(pv[np.arange(len(y_val)), y_val]).mean()
    return val_loss, (pv.argmax(axis=1) == y_val).mean()


for drop in (0.0, 0.2, 0.5):
    val_loss, accuracy = train(drop)
    print(f"dropout {drop}: validation loss {val_loss:.3f}, accuracy {accuracy:.3f}")
```

Dropout немного улучшил ответы на незнакомых цифрах. Выигрыш на этой маленькой сети скромный; в больших сетях, где нейронов тысячи и переобучение сильнее, dropout в своё время дал прорыв (сеть AlexNet, 2012). Обычные значения: `p = 0.5` для больших полносвязных слоёв, 0,1–0,3 — для остальных.

```quiz
? Что делает dropout при обучении?
+ случайно обнуляет выходы части нейронов на каждом шаге
- удаляет нейроны из сети навсегда
- уменьшает скорость обучения
> На каждом шаге — новые случайные нейроны.

? Зачем при обратном dropout выжившие значения делят на 1 − p?
+ чтобы средний сигнал при обучении был таким же, как при предсказании без dropout
- чтобы ускорить обучение
- чтобы значения стали меньше 1
> При предсказании все нейроны работают, и масштаб должен совпадать.

? Используется ли dropout при предсказании?
- да, с той же вероятностью
+ нет, сеть работает целиком
> В PyTorch режимы переключают `model.train()` и `model.eval()`.

? Какая идея объясняет, почему dropout помогает?
+ каждый шаг обучает другую подсеть, итог — как ансамбль многих сетей
- dropout увеличивает число весов
- dropout делает сеть линейной
> Как случайный лес усредняет деревья.
```

## Практика

````task
id: ai-ex-8-dropout-mask
title: Маска dropout
---
В первой строке ввода — `p seed`, во второй — числа выходов слоя (одна строка). Постройте маску обратного dropout: `keep = rng.random(n) >= p` с `rng = np.random.default_rng(seed)`, выход — `h · keep / (1 − p)`. Напечатайте `kept K of N`, затем выход через пробел (2 знака, `+ 0.0`), затем `mean before M1 after M2` (3 знака).
---starter
import numpy as np

p, seed = input().split()
p, seed = float(p), int(seed)
h = np.array(input().split(), dtype=np.float64)
rng = np.random.default_rng(seed)
---solution
import numpy as np

p, seed = input().split()
p, seed = float(p), int(seed)
h = np.array(input().split(), dtype=np.float64)
rng = np.random.default_rng(seed)
keep = rng.random(len(h)) >= p
out = h * keep / (1 - p)
print("kept", int(keep.sum()), "of", len(h))
print(*[round(float(v), 2) + 0.0 for v in out])
print("mean before", round(float(h.mean()), 3), "after", round(float(out.mean()), 3))
---tests
stdin: 0.5 0\n1 2 3 4 5 6 7 8
stdout:
kept 5 of 8
2.0 0.0 0.0 0.0 10.0 12.0 14.0 16.0
mean before 4.5 after 6.75
===
stdin: 0.25 7\n2 2 2 2
stdout:
kept 3 of 4
2.67 2.67 2.67 0.0
mean before 2.0 after 2.0
---hint
`rng.random(n)` — `n` чисел от 0 до 1; нейрон остаётся, если его число не меньше `p`.
````

````task
id: ai-ex-8-dropout-expectation
title: Среднее при dropout
---
Проверьте, что обратный dropout сохраняет среднее. В строке ввода — `p trials seed`. Для слоя из одного нейрона со значением 3 сделайте `trials` независимых испытаний генератором `np.random.default_rng(seed)` (`rng.random(trials) >= p`) и напечатайте среднее выхода **без** деления на `1 − p` и **с** делением: `plain A inverted B` (3 знака). Затем `expected 3.0`.
---starter
import numpy as np

p, trials, seed = input().split()
p, trials, seed = float(p), int(trials), int(seed)
rng = np.random.default_rng(seed)
---solution
import numpy as np

p, trials, seed = input().split()
p, trials, seed = float(p), int(trials), int(seed)
rng = np.random.default_rng(seed)
keep = rng.random(trials) >= p
plain = 3.0 * keep
inverted = plain / (1 - p)
print("plain", round(float(plain.mean()), 3), "inverted", round(float(inverted.mean()), 3))
print("expected 3.0")
---tests
stdin: 0.5 100000 1
stdout:
plain 1.498 inverted 2.997
expected 3.0
===
stdin: 0.2 100000 2
stdout:
plain 2.401 inverted 3.001
expected 3.0
---hint
Без деления среднее — `3·(1 − p)`: часть испытаний дала ноль.
````
