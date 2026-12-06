---
id: ai-rl-values
title: Ценности и уравнение Беллмана
summary: Ценность состояния V(s) и действия Q(s, a) — ожидаемый возврат; уравнение Беллмана связывает ценность клетки с ценностями соседей; оценка политики итерациями; итерация по ценностям находит лучшую политику, когда модель среды известна; скользкий пол и вероятности переходов; как цена шага меняет поведение — осторожный и рискованный путь.
---

## Сколько стоит клетка

Чтобы выбирать действия, агенту полезно знать, **насколько хорошо** находиться в каждом состоянии. **Ценность** состояния `V(s)` — ожидаемый (средний) возврат (урок AI 17.1), если начать в `s` и дальше действовать по политике. **Ценность действия** `Q(s, a)` — то же, но первым шагом сделать `a`. Зная `Q`, выбирать просто: в каждом состоянии действие с наибольшим `Q`.

Ценности связаны **уравнением Беллмана** (Ричард Беллман, 1957): ценность клетки — это награда за шаг плюс дисконтированная ценность того, куда этот шаг приведёт:

```text
V(s) = max над a  Σ по s'  P(s' | s, a) · [ r + γ · V(s') ]
```

`P(s' | s, a)` — вероятность попасть в `s'`: в настоящем мире действие не всегда срабатывает как задумано. Это та же идея, что в ДП (урок A 5.2): ответ для большой задачи собирается из ответов для меньших.

## Скользкий мир

Сетка 4 × 3, как в классическом учебнике Рассела и Норвига: цель `+1`, яма `−1` (обе — конец эпизода), стена `#`. Пол **скользкий**: действие удаётся с вероятностью 0,8, а с вероятностью 0,1 + 0,1 агента сносит вбок, перпендикулярно задуманному. Каждый шаг стоит −0,04 — чтобы агент не бродил бесконечно.

```python
ROWS = ["...+",
        ".#.-",
        "...."]
MOVES = {"^": (-1, 0), ">": (0, 1), "v": (1, 0), "<": (0, -1)}
SIDE = {"^": "<>", "v": "<>", "<": "^v", ">": "^v"}       # where a slip sends you


def move(s, a):
    r, c = s[0] + MOVES[a][0], s[1] + MOVES[a][1]
    if 0 <= r < 3 and 0 <= c < 4 and ROWS[r][c] != "#":
        return (r, c)
    return s                                               # bumped into a wall: stay


def transitions(s, a):
    """[(probability, next state)] for action a in state s."""
    return [(0.8, move(s, a))] + [(0.1, move(s, side)) for side in SIDE[a]]


print(transitions((2, 0), "^"))
print(transitions((0, 2), ">"))
print(transitions((1, 0), "<"))
```

Из нижнего левого угла «вверх» даёт 80 % — подняться, 10 % — упереться в левый край и остаться, 10 % — сдвинуться вправо.

## Итерация по ценностям

Когда модель среды (`transitions` и награды) известна, ценности можно просто **вычислить**. **Итерация по ценностям** (*value iteration*): начать с нулей и много раз применять уравнение Беллмана ко всем клеткам — значения сходятся к настоящим ценностям. Потом лучшая политика — в каждой клетке действие с наибольшим `Q`:

```python
ROWS = ["...+",
        ".#.-",
        "...."]
MOVES = {"^": (-1, 0), ">": (0, 1), "v": (1, 0), "<": (0, -1)}
SIDE = {"^": "<>", "v": "<>", "<": "^v", ">": "^v"}
TERMINAL = {(0, 3): 1.0, (1, 3): -1.0}


def move(s, a):
    r, c = s[0] + MOVES[a][0], s[1] + MOVES[a][1]
    if 0 <= r < 3 and 0 <= c < 4 and ROWS[r][c] != "#":
        return (r, c)
    return s


def transitions(s, a):
    return [(0.8, move(s, a))] + [(0.1, move(s, side)) for side in SIDE[a]]


STATES = [(r, c) for r in range(3) for c in range(4) if ROWS[r][c] != "#"]


def q_value(V, s, a, step_reward, gamma):
    return sum(p * (step_reward + gamma * V[s2]) for p, s2 in transitions(s, a))


def value_iteration(step_reward=-0.04, gamma=1.0, tol=1e-6):
    V = {s: TERMINAL.get(s, 0.0) for s in STATES}
    sweeps = 0
    while True:
        sweeps += 1
        delta = 0.0
        for s in STATES:
            if s in TERMINAL:
                continue
            best = max(q_value(V, s, a, step_reward, gamma) for a in MOVES)
            delta = max(delta, abs(best - V[s]))
            V[s] = best
        if delta < tol:
            return V, sweeps


def show(V, step_reward, gamma=1.0):
    for r in range(3):
        cells, arrows = [], []
        for c in range(4):
            s = (r, c)
            if ROWS[r][c] == "#":
                cells.append("  #   ")
                arrows.append("#")
            elif s in TERMINAL:
                cells.append(f"{V[s]:+6.2f}")
                arrows.append(ROWS[r][c])
            else:
                cells.append(f"{V[s]:+6.2f}")
                arrows.append(max(MOVES, key=lambda a: q_value(V, s, a, step_reward, gamma)))
        print(" ".join(cells), "   ", " ".join(arrows))


V, sweeps = value_iteration()
print("converged after", sweeps, "sweeps")
show(V, -0.04)
```

Стрелки — найденная политика. Обратите внимание на клетку под стеной справа внизу (`(2, 3)`) и на клетку `(1, 2)` рядом с ямой: путь к цели выбирается так, чтобы случайный снос не бросил агента в яму.

## Цена шага меняет поведение

Ценности зависят от наград. Если шаг почти ничего не стоит, агент может позволить себе долгий осторожный обход ямы, даже упираясь в стену, чтобы снос его не задел. Если шаг дорог — выгоднее рискнуть и пройти мимо ямы. А если жизнь хуже ямы, агент сам прыгнет в неё:

```python
ROWS = ["...+",
        ".#.-",
        "...."]
MOVES = {"^": (-1, 0), ">": (0, 1), "v": (1, 0), "<": (0, -1)}
SIDE = {"^": "<>", "v": "<>", "<": "^v", ">": "^v"}
TERMINAL = {(0, 3): 1.0, (1, 3): -1.0}
STATES = [(r, c) for r in range(3) for c in range(4) if ROWS[r][c] != "#"]


def move(s, a):
    r, c = s[0] + MOVES[a][0], s[1] + MOVES[a][1]
    return (r, c) if 0 <= r < 3 and 0 <= c < 4 and ROWS[r][c] != "#" else s


def q_value(V, s, a, step):
    return sum(p * (step + V[s2]) for p, s2 in
               [(0.8, move(s, a))] + [(0.1, move(s, x)) for x in SIDE[a]])


def policy_for(step):
    V = {s: TERMINAL.get(s, 0.0) for s in STATES}
    for _ in range(1000):
        for s in STATES:
            if s not in TERMINAL:
                V[s] = max(q_value(V, s, a, step) for a in MOVES)
    rows = []
    for r in range(3):
        row = ""
        for c in range(4):
            s = (r, c)
            row += "#" if ROWS[r][c] == "#" else ROWS[r][c] if s in TERMINAL else \
                max(MOVES, key=lambda a: q_value(V, s, a, step))
        rows.append(row)
    return rows


for step in (-0.01, -0.04, -0.4, -2.0):
    print(f"step {step:5}:", " | ".join(policy_for(step)))
```

Это главный урок о наградах: **агент оптимизирует ровно то, за что его награждают**. Неудачно выбранная награда даёт поведение, которое формально лучшее, а по сути — не то, чего хотели (урок AI 17.6).

## Модель известна — редкость

Итерация по ценностям требует знать `P(s' | s, a)` и награды заранее — **модель среды**. Для настольных игр и тщательно описанных процессов так бывает, но обычно модели нет: робот не знает формул своего скольжения, а игрок — правил чужой стратегии. Тогда ценности приходится **учить из опыта** — пробуя действия (урок AI 17.4).

```quiz
? Что такое ценность состояния V(s)?
+ ожидаемый возврат, если начать в s и действовать по политике
- награда за попадание в s
- число посещений s

? Что связывает уравнение Беллмана?
+ ценность состояния с наградой за шаг и ценностями следующих состояний
- награду с политикой
- число шагов с дисконтом

? Что нужно знать для итерации по ценностям?
+ модель среды: вероятности переходов и награды
- только начальное состояние
- готовую политику

? Почему при большой цене шага агент может прыгнуть в яму?
+ если каждый шаг дороже, чем штраф ямы, быстрее закончить эпизод выгоднее
- из-за ошибки округления
- потому что пол скользкий
```

## Практика

````task
id: ai-ex-17-policy-eval
title: Оценка политики
---
Коридор из `n` клеток: клетка 0 — яма (−1, конец), клетка `n−1` — сыр (+1, конец), шаг без награды, дисконт `gamma`. Политика: с вероятностью `p_right` агент идёт вправо, иначе влево. Напишите `evaluate(n, p_right, gamma)` — ценности всех клеток итерациями уравнения Беллмана для **заданной** политики (без `max`), пока изменение не станет меньше `1e-10`; концевые клетки — 0. Верните список, округлённый до 3 знаков.
---starter
def evaluate(n, p_right, gamma):
    pass


print(evaluate(7, 0.5, 1.0))
print(evaluate(7, 0.5, 0.9))
print(evaluate(7, 1.0, 0.9))
print(evaluate(5, 0.8, 1.0))
---solution
def evaluate(n, p_right, gamma):
    V = [0.0] * n
    while True:
        delta = 0.0
        for s in range(1, n - 1):
            total = 0.0
            for p, s2 in ((p_right, s + 1), (1 - p_right, s - 1)):
                r = 1.0 if s2 == n - 1 else -1.0 if s2 == 0 else 0.0
                total += p * (r + gamma * V[s2])
            delta = max(delta, abs(total - V[s]))
            V[s] = total
        if delta < 1e-10:
            return [round(v, 3) + 0.0 for v in V]        # + 0.0 turns -0.0 into 0.0


print(evaluate(7, 0.5, 1.0))
print(evaluate(7, 0.5, 0.9))
print(evaluate(7, 1.0, 0.9))
print(evaluate(5, 0.8, 1.0))
---tests
stdout:
[0.0, -0.667, -0.333, 0.0, 0.333, 0.667, 0.0]
[0.0, -0.627, -0.282, 0.0, 0.282, 0.627, 0.0]
[0.0, 0.656, 0.729, 0.81, 0.9, 1.0, 0.0]
[0.0, 0.506, 0.882, 0.976, 0.0]
---hint
Награда — за переход: попал в сыр — +1, в яму — −1. Ценности концевых клеток остаются 0. При случайной политике без дисконта ценности идут ровной лесенкой от −1 к +1.
````

````task
id: ai-ex-17-greedy-policy
title: Политика из ценностей
---
Даны ценности `V` клеток сетки (словарь «клетка → число»), список действий `MOVES` и детерминированная функция `move(s, a)`. Напишите `greedy_policy(V, step_reward, gamma)` — для каждой не концевой клетки действие с наибольшим `step_reward + gamma · V[move(s, a)]`; при равенстве — первое в порядке `MOVES`. Верните строки сетки со стрелками, стенами `#` и концевыми клетками `G`.
---starter
ROWS = ["..G",
        ".#.",
        "..."]
MOVES = {"^": (-1, 0), ">": (0, 1), "v": (1, 0), "<": (0, -1)}


def move(s, a):
    r, c = s[0] + MOVES[a][0], s[1] + MOVES[a][1]
    return (r, c) if 0 <= r < 3 and 0 <= c < 3 and ROWS[r][c] != "#" else s


V = {(0, 0): 0.81, (0, 1): 0.9, (0, 2): 1.0, (1, 0): 0.73, (1, 2): 0.9,
     (2, 0): 0.66, (2, 1): 0.73, (2, 2): 0.81}


def greedy_policy(V, step_reward, gamma):
    pass


for row in greedy_policy(V, 0.0, 0.9):
    print(row)
---solution
ROWS = ["..G",
        ".#.",
        "..."]
MOVES = {"^": (-1, 0), ">": (0, 1), "v": (1, 0), "<": (0, -1)}


def move(s, a):
    r, c = s[0] + MOVES[a][0], s[1] + MOVES[a][1]
    return (r, c) if 0 <= r < 3 and 0 <= c < 3 and ROWS[r][c] != "#" else s


V = {(0, 0): 0.81, (0, 1): 0.9, (0, 2): 1.0, (1, 0): 0.73, (1, 2): 0.9,
     (2, 0): 0.66, (2, 1): 0.73, (2, 2): 0.81}


def greedy_policy(V, step_reward, gamma):
    rows = []
    for r, line in enumerate(ROWS):
        out = ""
        for c, ch in enumerate(line):
            if ch in "#G":
                out += ch
                continue
            best_a, best_v = None, None
            for a in MOVES:
                v = step_reward + gamma * V[move((r, c), a)]
                if best_v is None or v > best_v:
                    best_a, best_v = a, v
            out += best_a
        rows.append(out)
    return rows


for row in greedy_policy(V, 0.0, 0.9):
    print(row)
---tests
stdout:
>>G
^#^
^>^
---hint
Перебирайте действия в порядке словаря `MOVES` и меняйте лучшее только при строго большем значении — так при равенстве останется первое.
````
