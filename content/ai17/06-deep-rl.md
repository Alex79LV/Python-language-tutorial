---
id: ai-rl-deep
title: Глубокое RL и подвохи наград
summary: DQN — Q-функция нейросетью; буфер воспроизведения и целевая сеть делают обучение устойчивым; DQN на тележке с шестом в PyTorch — локально; агент обходит замысел награды (reward hacking) — бонус, который выгоднее собирать по кругу, чем дойти до цели; щит безопасности — запрещённые действия маской, ни одного падения за всё обучение; от симулятора к железу.
---

## Q-функция нейросетью

У тележки с шестом (урок AI 17.5) состояние — четыре непрерывных числа: таблица Q не подходит (урок AI 17.4). **DQN** (*deep Q-network*; DeepMind, 2013–2015 — сеть, научившаяся играть в игры Atari по пикселям экрана) заменяет таблицу нейросетью: на вход — состояние, на выходе — по одной оценке `Q(s, a)` на каждое действие. Учится она той же цели Q-обучения: `r + γ · max Q(s', ·)`, как регрессия (урок AI 7.3, потеря — квадрат разности).

Просто подставить сеть в Q-обучение — плохо: обучение раскачивается и расходится. Два приёма, которые сделали DQN рабочим:

- **буфер воспроизведения** (*replay buffer*): переходы `(s, a, r, s', конец)` складываются в большой буфер, а сеть учится на **случайных** пачках из него. Соседние шаги эпизода очень похожи; случайная пачка разбивает эту связь, как перемешивание данных в обычном обучении, и каждый опыт используется много раз;
- **целевая сеть** (*target network*): цель `r + γ · max Q(s', ·)` считает **копия** сети, которую обновляют редко (раз в несколько сотен шагов). Иначе сеть гонится за целью, которая сдвигается при каждом её же шаге.

Пример выполняется только на компьютере с PyTorch (часть 10), около полуминуты. Среда — наша тележка из урока AI 17.5:

```python local
import math
import random
from collections import deque

import numpy as np
import torch
from torch import nn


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


def make_net():
    return nn.Sequential(nn.Linear(4, 64), nn.ReLU(), nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 2))


torch.manual_seed(0)
random.seed(0)
env = CartPole(np.random.default_rng(0))
q_net, target_net = make_net(), make_net()
target_net.load_state_dict(q_net.state_dict())
opt = torch.optim.Adam(q_net.parameters(), lr=1e-3)
buffer = deque(maxlen=20000)                     # the replay buffer: old transitions drop out
steps, lengths = 0, []
for episode in range(250):
    s = env.reset()
    eps = max(0.05, 1.0 - episode / 100)         # explore a lot at first, then less
    for t in range(500):
        if random.random() < eps:
            a = random.randrange(2)
        else:
            with torch.no_grad():
                a = int(q_net(torch.tensor(s)).argmax())
        s2, r, done = env.step(a)
        buffer.append((s, a, r, s2, float(done)))
        s = s2
        steps += 1
        if len(buffer) >= 500 and steps % 2 == 0:
            batch = random.sample(buffer, 64)     # a random batch breaks the link between neighbours
            S, A, R, S2, D = (torch.tensor(np.array(col), dtype=torch.float32) for col in zip(*batch))
            with torch.no_grad():
                target = R + 0.99 * (1 - D) * target_net(S2).max(dim=1).values
            pred = q_net(S).gather(1, A.long()[:, None]).squeeze(1)
            loss = nn.functional.smooth_l1_loss(pred, target)
            opt.zero_grad()
            loss.backward()
            opt.step()
        if steps % 500 == 0:
            target_net.load_state_dict(q_net.state_dict())      # the target moves rarely
        if done:
            break
    lengths.append(t + 1)
    if (episode + 1) % 50 == 0:
        print(f"episodes {episode - 48:3}-{episode + 1:3}: mean length {np.mean(lengths[-50:]):6.1f}")
```

Первые 100 эпизодов агент почти всё время действует случайно и шест падает за десяток шагов; потом, когда исследования становится меньше, средняя длина растёт до двухсот. Для тележки линейная политика из урока AI 17.5 проще и не хуже, но DQN тем же кодом учится на задачах, где никакая линейная модель не справится, — например, по пикселям экрана, со свёрточной сетью (часть 9) на входе.

## Агент обходит замысел награды

Агент оптимизирует **ровно то, что написано в награде** (урок AI 17.3), — не то, что имел в виду человек. Если в награде есть лазейка, агент её найдёт. Это называют **reward hacking** (подгонкой под награду). Пример: сетка, цель `G` (+10, конец), и мы решили «помочь» агенту бонусом `$` (+3) за клетку по пути, который появляется снова каждые 4 шага:

```python
import numpy as np

ROWS = ["S..$..G"]
MOVES = [1, -1]                                  # right, left


def step(pos, bonus_timer, a):
    pos = min(max(pos + MOVES[a], 0), len(ROWS[0]) - 1)
    bonus_timer = max(bonus_timer - 1, 0)        # the bonus grows back one step at a time
    reward, done = -0.1, False
    if ROWS[0][pos] == "G":
        reward, done = 10.0, True
    elif ROWS[0][pos] == "$" and bonus_timer == 0:
        reward, bonus_timer = 3.0, 2             # taken: back after 2 steps
    return pos, bonus_timer, reward, done


def train(episodes=3000, gamma=0.95, alpha=0.1, eps=0.1, seed=0, max_steps=60):
    rng = np.random.default_rng(seed)
    Q = np.zeros((len(ROWS[0]), 3, 2))           # state = (position, bonus timer)
    for _ in range(episodes):
        pos, timer = 0, 0
        for _ in range(max_steps):
            a = int(rng.integers(2)) if rng.random() < eps else int(np.argmax(Q[pos, timer]))
            pos2, timer2, r, done = step(pos, timer, a)
            target = r if done else r + gamma * Q[pos2, timer2].max()
            Q[pos, timer, a] += alpha * (target - Q[pos, timer, a])
            pos, timer = pos2, timer2
            if done:
                break
    return Q


Q = train()
pos, timer, total, path = 0, 0, 0.0, "S"
for _ in range(30):
    a = int(np.argmax(Q[pos, timer]))
    pos, timer, r, done = step(pos, timer, a)
    total += r
    path += ">" if a == 0 else "<"
    if done:
        break
print("greedy moves:", path)
print("reached the goal:", done, " total reward in 30 steps:", round(total, 1))
```

Вместо того чтобы дойти до цели, агент ходит туда-обратно возле бонуса и собирает его снова и снова: при `γ = 0,95` бесконечный ручеёк по +3 через шаг дороже одного приза +10. Формально он прав — мы сами так написали награду. В настоящих системах это выглядит так же: робот в симуляторе использует ошибку физики, программа для игры находит место, где очки капают бесконечно. Лекарство — награждать **за результат, а не за признаки результата**, и смотреть на поведение агента глазами, а не только на сумму наград.

## Щит безопасности

Для станков и машин важнее всего: **во время обучения** агент пробует случайные действия. В симуляторе падение с обрыва стоит −100 очков, на настоящем оборудовании — аварию. Один из практических приёмов — **щит** (*safety shield*): заранее известные опасные действия запрещаются маской ещё до выбора — агент учится только среди разрешённых. Мир с обрывом (урок AI 17.4) без щита и со щитом, «шаг вниз над обрывом и шаг в обрыв со старта запрещены»:

```python
import numpy as np

H, W = 4, 12
START, GOAL = (3, 0), (3, 11)
MOVES = [(-1, 0), (0, 1), (1, 0), (0, -1)]


def next_cell(s, a):
    return (min(max(s[0] + MOVES[a][0], 0), H - 1), min(max(s[1] + MOVES[a][1], 0), W - 1))


def is_cliff(cell):
    return cell[0] == 3 and 0 < cell[1] < 11


def allowed(s):
    """The shield: actions that do not lead into the cliff."""
    return [a for a in range(4) if not is_cliff(next_cell(s, a))]


def learn(shield, episodes=500, alpha=0.1, eps=0.1, seed=0):
    rng = np.random.default_rng(seed)
    Q = np.zeros((H, W, 4))
    falls, returns = 0, []
    for _ in range(episodes):
        s, total = START, 0
        while s != GOAL:
            acts = allowed(s) if shield else list(range(4))
            if rng.random() < eps:
                a = acts[int(rng.integers(len(acts)))]
            else:
                a = max(acts, key=lambda x: Q[s][x])
            s2 = next_cell(s, a)
            if is_cliff(s2):
                falls += 1
                r, s2 = -100, START
            else:
                r = -1
            nxt = allowed(s2) if shield else list(range(4))
            target = r if s2 == GOAL else r + max(Q[s2][x] for x in nxt)
            Q[s][a] += alpha * (target - Q[s][a])
            s, total = s2, total + r
        returns.append(total)
    return falls, np.mean(returns[-100:])


for shield in (False, True):
    falls, mean_return = learn(shield)
    print(f"shield {shield!s:5}: falls during training {falls:4}, mean return of the last 100 episodes {mean_return:6.1f}")
```

Со щитом агент не упал ни разу за всё обучение, а средний возврат стал заметно лучше: шаг в обрыв просто недоступен, и случайные ходы больше не стоят −100. Щит — не замена обычной защите: на станке это всё те же концевые выключатели, ограничения в контроллере, аварийный стоп, которые работают независимо от того, что «решила» программа (навык `safety-review` разбирает такие сценарии).

## От симулятора к железу

Почти всё RL для реальных машин учится **в симуляторе**: миллионы эпизодов на настоящем оборудовании невозможны. Перенос на железо (*sim-to-real*) — отдельная трудность: настоящие трение, задержки, люфты и шум датчиков не совпадают с моделью. Помогают **рандомизация** (менять массы, трение, задержки в симуляторе случайно, чтобы политика не привыкала к одной модели), запас по ограничениям и осторожный первый запуск с человеком у аварийной кнопки. Для многих задач управления (держать температуру, скорость, положение) по-прежнему лучше подходит классическое управление — ПИД-регулятор и его родственники: оно проверено, объяснимо и не требует обучения.

```quiz
? Зачем DQN буфер воспроизведения?
+ учиться на случайных пачках старого опыта: соседние шаги похожи, а каждый опыт используется много раз
- хранить лучшую политику
- воспроизводить эпизоды для зрителя

? Зачем целевая сеть?
+ цель обучения считает редко обновляемая копия, и сеть не гонится за целью, которая сдвигается при каждом шаге
- чтобы обучать две политики сразу
- она выбирает действия при исследовании

? Что такое reward hacking?
+ агент находит способ набрать награду, не делая того, что задумал человек
- взлом программы агента
- слишком большая награда за цель

? Что делает щит безопасности?
+ заранее запрещает опасные действия, и агент выбирает только среди разрешённых
- штрафует агента после аварии
- выключает исследование
```

## Практика

````task
id: ai-ex-17-replay
title: Буфер воспроизведения
---
Напишите класс `ReplayBuffer(capacity, seed)`: `add(transition)` — добавить переход (старейший вытесняется, когда буфер полон), `len(buffer)` — сколько хранится, `sample(n)` — `n` разных переходов, выбранных `random.Random(seed).sample` по текущему содержимому (порядок буфера — от старых к новым). Если запрошено больше, чем есть, — `ValueError` с сообщением `not enough transitions`.
---starter
import random
from collections import deque


class ReplayBuffer:
    def __init__(self, capacity, seed):
        pass

    def add(self, transition):
        pass

    def __len__(self):
        pass

    def sample(self, n):
        pass


buf = ReplayBuffer(5, seed=0)
for t in range(8):
    buf.add((t, t % 2, float(t), t + 1, t == 7))
print(len(buf), [tr[0] for tr in buf.data])
print([tr[0] for tr in buf.sample(3)])
print([tr[0] for tr in buf.sample(3)])
try:
    buf.sample(6)
except ValueError as e:
    print("ValueError:", e)
---solution
import random
from collections import deque


class ReplayBuffer:
    def __init__(self, capacity, seed):
        self.data = deque(maxlen=capacity)
        self.rng = random.Random(seed)

    def add(self, transition):
        self.data.append(transition)

    def __len__(self):
        return len(self.data)

    def sample(self, n):
        if n > len(self.data):
            raise ValueError("not enough transitions")
        return self.rng.sample(list(self.data), n)


buf = ReplayBuffer(5, seed=0)
for t in range(8):
    buf.add((t, t % 2, float(t), t + 1, t == 7))
print(len(buf), [tr[0] for tr in buf.data])
print([tr[0] for tr in buf.sample(3)])
print([tr[0] for tr in buf.sample(3)])
try:
    buf.sample(6)
except ValueError as e:
    print("ValueError:", e)
---tests
stdout:
5 [3, 4, 5, 6, 7]
[6, 7, 3]
[5, 6, 4]
ValueError: not enough transitions
---hint
`deque(maxlen=capacity)` сам выбрасывает старейший элемент. Генератор `random.Random(seed)` создаётся один раз в конструкторе — тогда две выборки подряд разные, но повторяются от запуска к запуску.
````

````task
id: ai-ex-17-shield
title: Щит для тележки
---
Щит для тележки на рельсе длиной ±2,4 м: если тележка у края и едет к нему, толкать дальше к краю запрещено. Напишите `allowed_actions(state, margin, dt)` — список разрешённых действий (`0` — влево, `1` — вправо): действие запрещено, если **без учёта силы** через `dt` секунд тележка окажется дальше `2.4 − margin` от центра (`x + x_dot · dt`) и толчок направлен в ту же сторону. Если запрещены оба — вернуть оба (щит не должен оставлять агента без выбора). Напечатайте ответы для нескольких состояний.
---starter
def allowed_actions(state, margin, dt):
    pass


for state in ([0.0, 0.0, 0.0, 0.0], [2.2, 0.5, 0.0, 0.0], [2.2, -0.5, 0.0, 0.0],
              [-2.3, -1.0, 0.05, 0.0], [1.0, 3.0, 0.0, 0.0]):
    print(state[:2], allowed_actions(state, 0.3, 0.2))
---solution
def allowed_actions(state, margin, dt):
    x, x_dot = state[0], state[1]
    future = x + x_dot * dt
    limit = 2.4 - margin
    acts = []
    for a in (0, 1):
        towards = 1 if a == 1 else -1
        dangerous = abs(future) > limit and future * towards > 0
        if not dangerous:
            acts.append(a)
    return acts or [0, 1]


for state in ([0.0, 0.0, 0.0, 0.0], [2.2, 0.5, 0.0, 0.0], [2.2, -0.5, 0.0, 0.0],
              [-2.3, -1.0, 0.05, 0.0], [1.0, 3.0, 0.0, 0.0]):
    print(state[:2], allowed_actions(state, 0.3, 0.2))
---tests
stdout:
[0.0, 0.0] [0, 1]
[2.2, 0.5] [0]
[2.2, -0.5] [0, 1]
[-2.3, -1.0] [1]
[1.0, 3.0] [0, 1]
---hint
Опасно толкать в ту сторону, где окажется тележка: знак будущего положения совпадает с направлением толчка, а модуль больше предела. Пустой список заменяйте на `[0, 1]`: `acts or [0, 1]`.
````
