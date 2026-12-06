---
id: ai-rl-policy
title: Градиент политики
summary: Учить сразу политику, а не ценности — вероятности действий как выход модели; среда «тележка с шестом» своими руками на уравнениях движения; логистическая политика; REINFORCE — сделать удачные действия вероятнее пропорционально возврату; градиент логарифма вероятности; нормировка возвратов как базовая линия; проверка обученной политики; где градиент политики удобнее Q-обучения.
---

## Политика как модель

Q-обучение (урок AI 17.4) учит ценности, а политика получается из них: «бери действие с наибольшим `Q`». Можно иначе — учить **саму политику**: модель с весами `θ` по состоянию выдаёт **вероятности** действий, а обучение сдвигает веса так, чтобы удачные действия становились вероятнее. Это **методы градиента политики** (*policy gradient*). Они естественно работают с непрерывными состояниями и действиями, а случайность выбора встроена в политику — отдельное ε-исследование не нужно.

## Тележка с шестом

Классическая задача управления (Барто, Саттон и Андерсон, 1983): на тележке на шарнире стоит шест, тележку можно толкать влево или вправо с силой 10 Н. Нужно как можно дольше удерживать шест — эпизод кончается, если он наклонился больше чем на 12° или тележка уехала дальше 2,4 м от центра. Награда +1 за каждый шаг по 0,02 с. Состояние — 4 числа: положение и скорость тележки, угол и угловая скорость шеста.

Напишем среду сами по уравнениям движения — тем же, что в библиотеке Gymnasium. Каждый шаг — метод Эйлера: ускорения из уравнений, затем скорость и положение на `τ = 0,02` с вперёд:

```python
import math


class CartPole:
    """Cart-pole balancing, the classic equations (Barto, Sutton & Anderson, 1983); Euler steps of 0.02 s."""
    GRAVITY, CART_MASS, POLE_MASS, HALF_LENGTH, FORCE, TAU = 9.8, 1.0, 0.1, 0.5, 10.0, 0.02

    def __init__(self, rng):
        self.rng = rng

    def reset(self):
        self.state = [float(v) for v in self.rng.uniform(-0.05, 0.05, 4)]
        return list(self.state)

    def step(self, action):
        x, x_dot, theta, theta_dot = self.state
        force = self.FORCE if action == 1 else -self.FORCE
        total = self.CART_MASS + self.POLE_MASS
        pml = self.POLE_MASS * self.HALF_LENGTH
        cos, sin = math.cos(theta), math.sin(theta)
        temp = (force + pml * theta_dot ** 2 * sin) / total
        theta_acc = (self.GRAVITY * sin - cos * temp) / (
            self.HALF_LENGTH * (4 / 3 - self.POLE_MASS * cos ** 2 / total))
        x_acc = temp - pml * theta_acc * cos / total
        x, x_dot = x + self.TAU * x_dot, x_dot + self.TAU * x_acc
        theta, theta_dot = theta + self.TAU * theta_dot, theta_dot + self.TAU * theta_acc
        # 6 decimals, like a sensor: the last bits of cos/sin differ between platforms,
        # and an unstable system would blow them up into a different trajectory
        self.state = [round(v, 6) for v in (x, x_dot, theta, theta_dot)]
        done = abs(x) > 2.4 or abs(theta) > math.radians(12)
        return list(self.state), 1.0, done


import numpy as np

env = CartPole(np.random.default_rng(0))
for name, policy in (("always right", lambda s: 1),
                     ("random", None),
                     ("push towards the lean", lambda s: 1 if s[2] > 0 else 0)):
    rng = np.random.default_rng(1)
    lengths = []
    for _ in range(20):
        s, steps = env.reset(), 0
        while steps < 500:
            a = int(rng.integers(2)) if policy is None else policy(s)
            s, r, done = env.step(a)
            steps += 1
            if done:
                break
        lengths.append(steps)
    print(f"{name:22} mean length {np.mean(lengths):6.1f}")
```

Простое правило «толкать в сторону наклона» лучше случайного, но шест всё равно падает: оно не учитывает скорость. Пусть агент научится сам.

## REINFORCE

Политика — **логистическая** (урок AI 6.4): вероятность толкнуть вправо `p = σ(θ · s)`, четыре веса на четыре числа состояния. Алгоритм **REINFORCE** (Уильямс, 1992):

1. сыграть эпизод по текущей политике, запоминая состояния, действия и награды;
2. для каждого шага посчитать возврат `G_t` от этого шага до конца (урок AI 17.1);
3. сдвинуть веса: `θ ← θ + α · Σ_t ∇ log π(a_t | s_t) · G_t`.

Смысл: действия, после которых возврат был большим, делаются вероятнее, а после которых маленьким — менее вероятными. Для логистической политики градиент логарифма вероятности простой: `∇ log π = (a − p) · s` — та же форма, что у градиента логистической регрессии.

Возвраты **нормируют** (вычесть среднее, разделить на разброс): тогда половина действий эпизода «поощряется», половина «наказывается», и обучение идёт заметно устойчивее. Это простейшая **базовая линия** (*baseline*).

```python
import math
import numpy as np


class CartPole:
    GRAVITY, CART_MASS, POLE_MASS, HALF_LENGTH, FORCE, TAU = 9.8, 1.0, 0.1, 0.5, 10.0, 0.02

    def __init__(self, rng):
        self.rng = rng

    def reset(self):
        self.state = [float(v) for v in self.rng.uniform(-0.05, 0.05, 4)]
        return list(self.state)

    def step(self, action):
        x, x_dot, theta, theta_dot = self.state
        force = self.FORCE if action == 1 else -self.FORCE
        total = self.CART_MASS + self.POLE_MASS
        pml = self.POLE_MASS * self.HALF_LENGTH
        cos, sin = math.cos(theta), math.sin(theta)
        temp = (force + pml * theta_dot ** 2 * sin) / total
        theta_acc = (self.GRAVITY * sin - cos * temp) / (
            self.HALF_LENGTH * (4 / 3 - self.POLE_MASS * cos ** 2 / total))
        x_acc = temp - pml * theta_acc * cos / total
        x, x_dot = x + self.TAU * x_dot, x_dot + self.TAU * x_acc
        theta, theta_dot = theta + self.TAU * theta_dot, theta_dot + self.TAU * theta_acc
        # 6 decimals, like a sensor: the last bits of cos/sin differ between platforms,
        # and an unstable system would blow them up into a different trajectory
        self.state = [round(v, 6) for v in (x, x_dot, theta, theta_dot)]
        done = abs(x) > 2.4 or abs(theta) > math.radians(12)
        return list(self.state), 1.0, done


def prob_right(theta, s):
    z = theta[0] * s[0] + theta[1] * s[1] + theta[2] * s[2] + theta[3] * s[3]   # plain Python: same bits everywhere
    return round(1 / (1 + math.exp(-z)), 9)    # rounded: math.exp differs in the last bit between platforms


rng = np.random.default_rng(0)
env = CartPole(rng)
theta = [0.0, 0.0, 0.0, 0.0]
lengths = []
for episode in range(300):
    s = env.reset()
    grads, rewards = [], []
    while len(rewards) < 500:
        p = prob_right(theta, s)
        a = 1 if rng.random() < p else 0
        grads.append([(a - p) * v for v in s])           # grad of log pi for a logistic policy
        s, r, done = env.step(a)
        rewards.append(r)
        if done:
            break
    G, returns = 0.0, []
    for r in reversed(rewards):
        G = r + G                                        # gamma = 1
        returns.append(G)
    returns.reverse()
    mean = sum(returns) / len(returns)                   # normalized returns: a baseline
    std = math.sqrt(sum((g - mean) ** 2 for g in returns) / len(returns))
    for g, Gt in zip(grads, returns):
        for i in range(4):
            theta[i] += 0.05 * g[i] * (Gt - mean) / (std + 1e-8)
    lengths.append(len(rewards))
    if (episode + 1) % 50 == 0:
        print(f"episodes {episode - 48:3}-{episode + 1:3}: mean length {np.mean(lengths[-50:]):6.1f}")
print("weights:", [round(t, 2) for t in theta])
```

За 300 эпизодов средняя длина выросла почти в восемь раз. Веса — тоже урок: наибольший у угловой скорости шеста, затем у угла и у скорости тележки, то есть политика «толкай в сторону, куда шест наклоняется **и падает**», с поправкой на то, куда едет тележка.

Скалярное произведение и нормировка здесь нарочно посчитаны обычным Python, а состояние среды округляется до 6 знаков после каждого шага. Тележка с шестом — система неустойчивая: разница в последнем бите числа через сотню шагов превращается в другую траекторию. А последний бит разный бывает: NumPy на разных процессорах складывает числа в разном порядке, а `math.cos` и `math.sin` в браузере и в Windows вычисляет разная математическая библиотека. Округление, как у настоящего датчика с конечной точностью, отрезает эти биты — и вывод одинаков в браузере и на компьютере. NumPy здесь — только генератор случайных чисел: он выдаёт одну и ту же последовательность везде.

## Проверка без случайности

Во время обучения действия случайны. Проверяют политику обычно **детерминированно**: толкать вправо, если `p > 0,5`. И не на одном эпизоде, а на нескольких разных начальных положениях:

```python
import math
import numpy as np


class CartPole:
    GRAVITY, CART_MASS, POLE_MASS, HALF_LENGTH, FORCE, TAU = 9.8, 1.0, 0.1, 0.5, 10.0, 0.02

    def __init__(self, rng):
        self.rng = rng

    def reset(self):
        self.state = [float(v) for v in self.rng.uniform(-0.05, 0.05, 4)]
        return list(self.state)

    def step(self, action):
        x, x_dot, theta, theta_dot = self.state
        force = self.FORCE if action == 1 else -self.FORCE
        total = self.CART_MASS + self.POLE_MASS
        pml = self.POLE_MASS * self.HALF_LENGTH
        cos, sin = math.cos(theta), math.sin(theta)
        temp = (force + pml * theta_dot ** 2 * sin) / total
        theta_acc = (self.GRAVITY * sin - cos * temp) / (
            self.HALF_LENGTH * (4 / 3 - self.POLE_MASS * cos ** 2 / total))
        x_acc = temp - pml * theta_acc * cos / total
        x, x_dot = x + self.TAU * x_dot, x_dot + self.TAU * x_acc
        theta, theta_dot = theta + self.TAU * theta_dot, theta_dot + self.TAU * theta_acc
        # 6 decimals, like a sensor: the last bits of cos/sin differ between platforms,
        # and an unstable system would blow them up into a different trajectory
        self.state = [round(v, 6) for v in (x, x_dot, theta, theta_dot)]
        done = abs(x) > 2.4 or abs(theta) > math.radians(12)
        return list(self.state), 1.0, done


def evaluate(theta, episodes=20, seed=123):
    env = CartPole(np.random.default_rng(seed))
    lengths = []
    for _ in range(episodes):
        s, steps = env.reset(), 0
        while steps < 500:
            z = theta[0] * s[0] + theta[1] * s[1] + theta[2] * s[2] + theta[3] * s[3]
            s, r, done = env.step(1 if z > 0 else 0)          # p > 0.5  <=>  z > 0
            steps += 1
            if done:
                break
        lengths.append(steps)
    return lengths


hand_made = [0.0, 0.0, 1.0, 0.0]                  # "push towards the lean"
with_speed = [0.0, 0.0, 1.0, 0.2]                 # ... and towards where it is falling
for name, theta in (("lean only", hand_made), ("lean + angular speed", with_speed),
                    ("learned by REINFORCE", [0.44, 1.41, 3.9, 6.85])):
    lengths = evaluate(theta)
    print(f"{name:22} mean {np.mean(lengths):6.1f}  min {min(lengths):3}  max {max(lengths):3}")
```

Ручная политика «наклон плюс угловая скорость» держит шест все 500 шагов в каждом из 20 эпизодов: для тележки линейная политика очень сильна. Веса, выученные REINFORCE (из примера выше), тоже держат все 500 шагов, хотя во время обучения средняя длина в последних эпизодах была 324: там действия выбирались случайно с вероятностью `p`, и «неправильные» толчки иногда роняли шест. Без случайности та же политика безупречна — поэтому обученного агента проверяют отдельно от обучения и сравнивают с простыми правилами.

## Плюсы и минусы

- Градиент политики работает с **непрерывными** действиями: модель выдаёт не вероятности двух кнопок, а, например, среднее и разброс силы — так управляют роботами.
- Политика может быть **случайной по-настоящему** — это нужно в играх, где предсказуемого игрока обыгрывают.
- Минус — **большой разброс** оценок: возвраты одного эпизода шумные, обучение неровное и требует многих эпизодов. Поэтому на практике к политике добавляют **критика** — модель ценности как базовую линию (методы *actor-critic*, а из них — PPO, которым дообучают и языковые модели по оценкам людей, урок AI 16.2).

```quiz
? Что учат методы градиента политики?
+ саму политику: модель, которая по состоянию выдаёт вероятности действий
- только таблицу Q
- модель среды

? Как REINFORCE меняет вероятности?
+ действия, после которых возврат был большим, становятся вероятнее
- все действия становятся равновероятными
- вероятность лучшего действия сразу становится 1

? Зачем нормировать возвраты в REINFORCE?
+ это базовая линия: уменьшает разброс оценок и делает обучение устойчивее
- чтобы возвраты были целыми
- чтобы ускорить симуляцию

? Как проверяют обученную политику?
+ детерминированно и на многих эпизодах с разными начальными состояниями
- на одном эпизоде обучения
- по сумме весов модели
```

## Практика

````task
id: ai-ex-17-grad-log
title: Градиент логарифма вероятности
---
Для политики-softmax с линейными признаками `π(a | s) = softmax(W · s)[a]` (матрица `W` формы `(действия, признаки)`) градиент логарифма вероятности по `W` — матрица `(onehot(a) − π) ⊗ s` (внешнее произведение). Напишите `grad_log_pi(W, s, a)` и проверьте его численно: сдвиньте каждый вес на `±1e-6` и сравните с разностью `log π`. Напечатайте вероятности, градиент (3 знака) и наибольшее расхождение с численным (меньше ли `1e-6`).
---starter
import numpy as np


def softmax(z):
    e = np.exp(z - z.max())
    return e / e.sum()


def grad_log_pi(W, s, a):
    pass


W = np.array([[0.2, -0.5, 1.0], [0.0, 0.3, -0.2], [-0.4, 0.1, 0.5]])
s = np.array([1.0, 2.0, -1.0])
a = 1
print(softmax(W @ s).round(3))
G = grad_log_pi(W, s, a)
print(G.round(3))
eps = 1e-6
worst = 0.0
for i in range(W.shape[0]):
    for j in range(W.shape[1]):
        Wp, Wm = W.copy(), W.copy()
        Wp[i, j] += eps
        Wm[i, j] -= eps
        numeric = (np.log(softmax(Wp @ s)[a]) - np.log(softmax(Wm @ s)[a])) / (2 * eps)
        worst = max(worst, abs(numeric - G[i, j]))
print(worst < 1e-6)
---solution
import numpy as np


def softmax(z):
    e = np.exp(z - z.max())
    return e / e.sum()


def grad_log_pi(W, s, a):
    p = softmax(W @ s)
    onehot = np.zeros(len(p))
    onehot[a] = 1.0
    return np.outer(onehot - p, s)


W = np.array([[0.2, -0.5, 1.0], [0.0, 0.3, -0.2], [-0.4, 0.1, 0.5]])
s = np.array([1.0, 2.0, -1.0])
a = 1
print(softmax(W @ s).round(3))
G = grad_log_pi(W, s, a)
print(G.round(3))
eps = 1e-6
worst = 0.0
for i in range(W.shape[0]):
    for j in range(W.shape[1]):
        Wp, Wm = W.copy(), W.copy()
        Wp[i, j] += eps
        Wm[i, j] -= eps
        numeric = (np.log(softmax(Wp @ s)[a]) - np.log(softmax(Wm @ s)[a])) / (2 * eps)
        worst = max(worst, abs(numeric - G[i, j]))
print(worst < 1e-6)
---tests
stdout:
[0.057 0.771 0.172]
[[-0.057 -0.114  0.057]
 [ 0.229  0.458 -0.229]
 [-0.172 -0.344  0.172]]
True
---hint
Это та же формула `p − y`, что у softmax с кросс-энтропией (урок AI 7.3), только с обратным знаком и умноженная на признаки: `np.outer(onehot − p, s)`.
````

````task
id: ai-ex-17-gradient-bandit
title: Бандит градиентом политики
---
Градиентный бандит: у каждой ручки «предпочтение» `H[a]`, политика — `softmax(H)`. После выбора `a` и награды `r` с базовой линией `b` (среднее всех полученных наград) обновление: `H[a] += α(r − b)(1 − π[a])`, а для остальных ручек `H[x] −= α(r − b)π[x]`. Ручки — из урока AI 17.2 (`true_means` с зерном 1, награда `N(true_mean, 1)`), шагов 2000, `α = 0,1`. Напечатайте вероятности ручек в конце (2 знака), номер самой вероятной и среднюю награду.
---starter
import numpy as np

true_means = np.random.default_rng(1).normal(0, 1, 10)


def gradient_bandit(steps, alpha, seed):
    pass


probs, mean_reward = gradient_bandit(2000, 0.1, seed=0)
print(probs.round(2))
print(int(np.argmax(probs)), int(np.argmax(true_means)), round(mean_reward, 3))
---solution
import numpy as np

true_means = np.random.default_rng(1).normal(0, 1, 10)


def gradient_bandit(steps, alpha, seed):
    rng = np.random.default_rng(seed)
    H = np.zeros(10)
    baseline, total = 0.0, 0.0
    for t in range(1, steps + 1):
        e = np.exp(H - H.max())
        pi = e / e.sum()
        a = int(rng.choice(10, p=pi))
        r = rng.normal(true_means[a], 1)
        total += r
        baseline += (r - baseline) / t
        onehot = np.zeros(10)
        onehot[a] = 1.0
        H += alpha * (r - baseline) * (onehot - pi)
    e = np.exp(H - H.max())
    return e / e.sum(), total / steps


probs, mean_reward = gradient_bandit(2000, 0.1, seed=0)
print(probs.round(2))
print(int(np.argmax(probs)), int(np.argmax(true_means)), round(mean_reward, 3))
---tests
stdout:
[0.   0.   0.   0.   0.99 0.   0.   0.   0.   0.  ]
4 4 0.83
---hint
Оба обновления записываются одной строкой: `H += alpha * (r - b) * (onehot(a) - pi)`. Базовую линию обновляйте средним, как ценность у бандита. Выбор ручки — `rng.choice(10, p=pi)`.
````
