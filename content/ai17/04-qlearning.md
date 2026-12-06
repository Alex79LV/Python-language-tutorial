---
id: ai-rl-qlearning
title: Q-обучение и SARSA
summary: Учиться без модели среды — обновлять оценку после каждого шага по наблюдённой награде (обучение временными разностями, TD); Q-обучение — цель по лучшему следующему действию; SARSA — по действию, которое агент на самом деле сделает; ε-жадный выбор; мир с обрывом — Q-обучение находит короткий путь по краю, SARSA — безопасный; скорость обучения α; таблица Q и её пределы.
---

## Учиться на ходу

В уроке AI 17.3 ценности вычислялись по известной модели. Без модели агент может только **пробовать**: сделать действие, увидеть награду и новое состояние — и подправить свою оценку. Ключевая идея — **обучение временными разностями** (*temporal difference*, TD): не ждать конца эпизода, а после каждого шага сдвигать оценку к «награда сейчас + оценка того, что будет»:

```text
Q(s, a) ← Q(s, a) + α · [ r + γ · Q(s', a') − Q(s, a) ]
                           ───────── цель ─────────
```

Разница в скобках — **ошибка TD**: насколько опыт разошёлся с ожиданием. `α` — скорость обучения (урок AI 2.5), как шаг `1/N` у бандита (урок AI 17.2), только постоянный: старый опыт постепенно забывается, что полезно, если среда меняется.

Остаётся вопрос, что взять за `a'` — следующее действие.

- **Q-обучение** (*Q-learning*, Уоткинс, 1989): лучшее, `max Q(s', ·)`. Агент учится ценностям **оптимальной** политики, даже если сам пока действует иначе (исследует).
- **SARSA** (по буквам `s, a, r, s', a'`): то действие, которое агент **на самом деле** сделает следующим, с учётом своих случайных исследовательских ходов.

## Мир с обрывом

Сетка 4 × 12: старт в левом нижнем углу, цель — в правом нижнем, между ними по нижнему краю — **обрыв**. Шаг стоит −1, падение — −100 и возврат на старт. Агент выбирает действия **ε-жадно** (урок AI 17.2): с вероятностью 0,1 — случайно.

```python
import numpy as np

H, W = 4, 12
START, GOAL = (3, 0), (3, 11)
MOVES = [(-1, 0), (0, 1), (1, 0), (0, -1)]      # up, right, down, left


def step(s, a):
    r = min(max(s[0] + MOVES[a][0], 0), H - 1)
    c = min(max(s[1] + MOVES[a][1], 0), W - 1)
    if r == 3 and 0 < c < 11:                   # the cliff
        return START, -100, False
    return (r, c), -1, (r, c) == GOAL


def learn(method, episodes=500, alpha=0.1, gamma=1.0, eps=0.1, seed=0):
    rng = np.random.default_rng(seed)
    Q = np.zeros((H, W, 4))
    returns = []

    def choose(s):
        return int(rng.integers(4)) if rng.random() < eps else int(np.argmax(Q[s]))

    for _ in range(episodes):
        s = START
        a = choose(s)
        total = 0
        while True:
            s2, r, done = step(s, a)
            total += r
            a2 = choose(s2)
            if done:
                target = r
            elif method == "q-learning":
                target = r + gamma * Q[s2].max()          # the best next action
            else:
                target = r + gamma * Q[s2][a2]            # the action that will really be taken
            Q[s][a] += alpha * (target - Q[s][a])
            s, a = s2, a2
            if done:
                break
        returns.append(total)
    return Q, returns


def greedy_path(Q):
    s, path = START, [START]
    while s != GOAL and len(path) < 50:
        s, _, _ = step(s, int(np.argmax(Q[s])))
        path.append(s)
    return path


def draw(path):
    rows = []
    for r in range(H):
        row = ""
        for c in range(W):
            if (r, c) == START:
                row += "S"
            elif (r, c) == GOAL:
                row += "G"
            elif r == 3:
                row += "~"
            else:
                row += "*" if (r, c) in path else "."
        rows.append(row)
    return rows


for method in ("q-learning", "sarsa"):
    Q, returns = learn(method)
    path = greedy_path(Q)
    print(f"{method}: mean return of the last 100 episodes {np.mean(returns[-100:]):.1f}, "
          f"greedy path {len(path) - 1} steps")
    print("\n".join(draw(path)))
```

Результат — классический пример из учебника Саттона и Барто. **Q-обучение** выучило самый короткий путь — прямо по краю обрыва: ценности оптимальной политики не учитывают, что агент иногда делает случайный шаг. **SARSA** учла собственные случайные ходы и выбрала путь подальше от края. Зато во время обучения SARSA набирает больше: Q-обучение, гуляя по краю, то и дело срывается со своими 10 % случайных шагов.

Что лучше, зависит от задачи. Если после обучения исследование выключат (`ε = 0`) — путь Q-обучения короче. Если робот и дальше будет иногда ошибаться (шум приводов, проскальзывание) — безопаснее путь SARSA. Для станков и машин это не теория: «оптимальный, но у самого края» — плохой выбор, когда край — это авария.

## Таблица Q

Всё, что выучил агент, — таблица `Q[состояние, действие]`, здесь 4 · 12 · 4 = 192 числа. Посмотрим её для нескольких клеток:

```python
import numpy as np

H, W = 4, 12
START, GOAL = (3, 0), (3, 11)
MOVES = [(-1, 0), (0, 1), (1, 0), (0, -1)]


def step(s, a):
    r = min(max(s[0] + MOVES[a][0], 0), H - 1)
    c = min(max(s[1] + MOVES[a][1], 0), W - 1)
    if r == 3 and 0 < c < 11:
        return START, -100, False
    return (r, c), -1, (r, c) == GOAL


rng = np.random.default_rng(0)
Q = np.zeros((H, W, 4))
for _ in range(500):
    s = START
    while True:
        a = int(rng.integers(4)) if rng.random() < 0.1 else int(np.argmax(Q[s]))
        s2, r, done = step(s, a)
        Q[s][a] += 0.1 * ((r if done else r + Q[s2].max()) - Q[s][a])
        s = s2
        if done:
            break

for cell in ((2, 0), (2, 5), (2, 10), (0, 0)):
    print(cell, "up/right/down/left:", Q[cell].round(1), "->", "^>v<"[int(np.argmax(Q[cell]))])
```

Над обрывом (`(2, 5)`) действие «вниз» оценено около −100: агент выучил, что туда нельзя. В клетке `(0, 0)`, где он почти не бывает, оценки неточные — таблица знает только то, что видела.

## Пределы таблицы

Таблица работает, пока состояний немного. У шахмат их больше, чем атомов во Вселенной; у робота состояние — непрерывные углы и скорости. Тогда `Q` приближают **функцией** — линейной моделью или нейросетью (`Q(s, a) ≈ сеть(s)[a]`), которая обобщает: похожие состояния получают похожие оценки. Так устроен DQN (урок AI 17.6).

```quiz
? Что такое ошибка TD?
+ разница между целью r + γ·Q(s', a') и текущей оценкой Q(s, a)
- разница между двумя эпизодами
- ошибка округления в таблице Q

? Чем Q-обучение отличается от SARSA?
+ Q-обучение берёт в цель лучшее следующее действие, SARSA — то, которое агент действительно сделает
- SARSA не использует награды
- Q-обучение работает только с моделью среды

? Почему SARSA в мире с обрывом выбирает путь подальше от края?
+ её ценности учитывают собственные случайные ходы агента, а у края случайный ход ведёт в обрыв
- она не видит обрыв
- у неё больше дисконт

? Когда таблица Q перестаёт подходить?
+ когда состояний очень много или они непрерывные
- когда действий больше двух
- когда награды отрицательные
```

## Практика

````task
id: ai-ex-17-td-update
title: Шаг Q-обучения
---
Напишите `q_update(Q, s, a, r, s2, done, alpha, gamma)` — один шаг Q-обучения для таблицы-словаря `Q[(s, a)]` (отсутствующие пары считаются 0). Действий у состояния — `ACTIONS`. Функция меняет `Q` и возвращает ошибку TD (до умножения на `alpha`). Проверьте серию обновлений: как ценность «доползает» от цели к началу коридора.
---starter
ACTIONS = ("left", "right")


def q_update(Q, s, a, r, s2, done, alpha, gamma):
    pass


Q = {}
# corridor 0..3: the cheese is reached by "right" from cell 2
for episode in range(3):
    for s in (0, 1, 2):
        done = s == 2
        td = q_update(Q, s, "right", 1.0 if done else 0.0, s + 1, done, 0.5, 0.9)
        print(episode, s, round(td, 4), round(Q[(s, "right")], 4))
print(sorted((k, round(v, 4)) for k, v in Q.items()))
---solution
ACTIONS = ("left", "right")


def q_update(Q, s, a, r, s2, done, alpha, gamma):
    best_next = 0.0 if done else max(Q.get((s2, b), 0.0) for b in ACTIONS)
    td = r + gamma * best_next - Q.get((s, a), 0.0)
    Q[(s, a)] = Q.get((s, a), 0.0) + alpha * td
    return td


Q = {}
# corridor 0..3: the cheese is reached by "right" from cell 2
for episode in range(3):
    for s in (0, 1, 2):
        done = s == 2
        td = q_update(Q, s, "right", 1.0 if done else 0.0, s + 1, done, 0.5, 0.9)
        print(episode, s, round(td, 4), round(Q[(s, "right")], 4))
print(sorted((k, round(v, 4)) for k, v in Q.items()))
---tests
stdout:
0 0 0.0 0.0
0 1 0.0 0.0
0 2 1.0 0.5
1 0 0.0 0.0
1 1 0.45 0.225
1 2 0.5 0.75
2 0 0.2025 0.1013
2 1 0.45 0.45
2 2 0.25 0.875
[((0, 'right'), 0.1013), ((1, 'right'), 0.45), ((2, 'right'), 0.875)]
---hint
Если `done`, будущего нет — цель равна награде. Иначе цель — `r + gamma * max(Q[(s2, b)])` по действиям `b`. Ценность сыра за три эпизода продвигается по коридору на клетку за эпизод.
````

````task
id: ai-ex-17-cliff-alpha
title: Скорость обучения на обрыве
---
Используя мир с обрывом из урока, напишите `compare(alphas, episodes)` — для каждого `α` обучите SARSA и Q-обучение (зерно 0, `ε = 0,1`) и верните строки `alpha method mean_last_100 path_len reached`, где `path_len` — длина жадного пути, `reached` — дошёл ли жадный путь до цели за 50 шагов. Средняя награда — до 1 знака.
---starter
import numpy as np

H, W = 4, 12
START, GOAL = (3, 0), (3, 11)
MOVES = [(-1, 0), (0, 1), (1, 0), (0, -1)]


def step(s, a):
    r = min(max(s[0] + MOVES[a][0], 0), H - 1)
    c = min(max(s[1] + MOVES[a][1], 0), W - 1)
    if r == 3 and 0 < c < 11:
        return START, -100, False
    return (r, c), -1, (r, c) == GOAL


def compare(alphas, episodes):
    pass


for line in compare((0.1, 0.5), 500):
    print(line)
---solution
import numpy as np

H, W = 4, 12
START, GOAL = (3, 0), (3, 11)
MOVES = [(-1, 0), (0, 1), (1, 0), (0, -1)]


def step(s, a):
    r = min(max(s[0] + MOVES[a][0], 0), H - 1)
    c = min(max(s[1] + MOVES[a][1], 0), W - 1)
    if r == 3 and 0 < c < 11:
        return START, -100, False
    return (r, c), -1, (r, c) == GOAL


def learn(method, episodes, alpha, eps=0.1, seed=0):
    rng = np.random.default_rng(seed)
    Q = np.zeros((H, W, 4))
    returns = []

    def choose(s):
        return int(rng.integers(4)) if rng.random() < eps else int(np.argmax(Q[s]))

    for _ in range(episodes):
        s, total = START, 0
        a = choose(s)
        while True:
            s2, r, done = step(s, a)
            total += r
            a2 = choose(s2)
            if done:
                target = r
            elif method == "q-learning":
                target = r + Q[s2].max()
            else:
                target = r + Q[s2][a2]
            Q[s][a] += alpha * (target - Q[s][a])
            s, a = s2, a2
            if done:
                break
        returns.append(total)
    return Q, returns


def compare(alphas, episodes):
    lines = []
    for alpha in alphas:
        for method in ("q-learning", "sarsa"):
            Q, returns = learn(method, episodes, alpha)
            s, steps = START, 0
            while s != GOAL and steps < 50:
                s, _, _ = step(s, int(np.argmax(Q[s])))
                steps += 1
            lines.append(f"{alpha} {method} {np.mean(returns[-100:]):.1f} {steps} {s == GOAL}")
    return lines


for line in compare((0.1, 0.5), 500):
    print(line)
---tests
stdout:
0.1 q-learning -40.9 13 True
0.1 sarsa -22.6 15 True
0.5 q-learning -40.0 13 True
0.5 sarsa -24.6 50 False
---hint
Порядок вызовов генератора — как в уроке: выбор первого действия, затем на каждом шаге выбор следующего. Большое `α` быстрее, но SARSA может выучить жадную политику, которая ходит по кругу и не доходит до цели, — поэтому `reached` и проверяется.
````
