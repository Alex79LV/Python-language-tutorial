---
id: ai-rl-intro
title: Агент и среда
summary: Обучение с подкреплением — учиться на награде, а не на правильных ответах; агент, среда, состояние, действие, награда, эпизод; своя среда-класс с reset и step; политика — правило выбора действия; возврат и коэффициент дисконтирования γ; случайная политика против правила; марковское свойство.
---

## Учиться на награде

В обучении с учителем (часть 6) у каждого примера есть правильный ответ. Но как научить программу ходить роботом, вести машину по трассе, держать маятник или играть в игру? Правильного движения на каждый момент никто не знает. Зато можно сказать, **хорошо ли всё кончилось**: робот дошёл, маятник не упал, игра выиграна. **Обучение с подкреплением** (*reinforcement learning*, RL) учится именно так — пробуя действия и получая за них **награду**.

| Слово | Что это | Пример: робот-пылесос |
|---|---|---|
| **агент** | тот, кто выбирает действия | программа пылесоса |
| **среда** | всё, с чем он взаимодействует | квартира |
| **состояние** `s` | что агент знает о среде сейчас | клетка на карте, заряд |
| **действие** `a` | что агент может сделать | вперёд, повернуть, на зарядку |
| **награда** `r` | число после каждого шага | +1 за чистую клетку, −10 за сел аккумулятор |
| **эпизод** | от начала до конца | одна уборка |
| **политика** `π` | правило «состояние → действие» | то, чему агент учится |

Цикл всегда один: агент видит состояние → выбирает действие → среда отвечает новым состоянием и наградой → и так до конца эпизода.

## Своя среда

Готовые наборы сред (Gymnasium, бывший OpenAI Gym) в браузере не работают, поэтому среды напишем сами — это несложно. Интерфейс тот же, что у Gymnasium: `reset()` начинает эпизод и возвращает состояние, `step(a)` делает шаг и возвращает `(состояние, награда, конец)`.

Среда «Коридор»: 7 клеток, агент начинает в середине. Слева — яма (награда −1, конец), справа — сыр (+1, конец). Действия: `0` — влево, `1` — вправо.

```python
class Corridor:
    """A 1-D corridor: cell 0 is a pit (-1), cell 6 is cheese (+1), the agent starts in cell 3."""

    def __init__(self, length=7):
        self.length = length

    def reset(self):
        self.pos = self.length // 2
        return self.pos

    def step(self, action):
        self.pos += 1 if action == 1 else -1
        if self.pos == 0:
            return self.pos, -1.0, True
        if self.pos == self.length - 1:
            return self.pos, 1.0, True
        return self.pos, 0.0, False


env = Corridor()
s = env.reset()
print("start:", s)
for a in (1, 1, 0, 1, 1):
    s, r, done = env.step(a)
    print(f"action {a} -> state {s}, reward {r}, done {done}")
    if done:
        break
```

## Политика и эпизод

**Политика** — функция «состояние → действие». Сравним две: случайную (подбрасывает монетку) и «всегда вправо». Чтобы сравнить честно, прогоним много эпизодов и посчитаем среднюю награду — случайность с зерном (урок AI 1.5):

```python
import random


class Corridor:
    def __init__(self, length=7):
        self.length = length

    def reset(self):
        self.pos = self.length // 2
        return self.pos

    def step(self, action):
        self.pos += 1 if action == 1 else -1
        if self.pos == 0:
            return self.pos, -1.0, True
        if self.pos == self.length - 1:
            return self.pos, 1.0, True
        return self.pos, 0.0, False


def run_episode(env, policy, rng, max_steps=100):
    s = env.reset()
    total, steps = 0.0, 0
    for steps in range(1, max_steps + 1):
        s, r, done = env.step(policy(s, rng))
        total += r
        if done:
            break
    return total, steps


def random_policy(state, rng):
    return rng.randrange(2)


def go_right(state, rng):
    return 1


rng = random.Random(0)
env = Corridor()
for name, policy in (("random", random_policy), ("always right", go_right)):
    results = [run_episode(env, policy, rng) for _ in range(1000)]
    mean_reward = sum(r for r, _ in results) / len(results)
    mean_steps = sum(n for _, n in results) / len(results)
    print(f"{name:12}: mean reward {mean_reward:+.3f}, mean episode length {mean_steps:.1f}")
```

Случайный агент одинаково часто падает в яму и находит сыр — средняя награда около нуля, и бродит он долго. Политика «вправо» идеальна — но её придумали мы. Задача RL — чтобы агент **сам** нашёл такую политику, только по наградам.

## Возврат и дисконт

Агенту важна не награда за один шаг, а сумма наград за весь эпизод — **возврат** (*return*). Обычно будущие награды учитывают с **дисконтом** `γ` (гамма, от 0 до 1):

```text
G = r₁ + γ·r₂ + γ²·r₃ + …
```

Награда через `k` шагов весит `γᵏ`. При `γ = 0,9` сыр через 3 шага стоит `0,9³ ≈ 0,73`, а через 10 — уже `0,35`: **раньше — лучше**. Дисконт делает сумму конечной даже в бесконечных задачах и заставляет агента не тянуть с наградой:

```python
def discounted_return(rewards, gamma):
    G = 0.0
    for r in reversed(rewards):          # from the end: G_t = r_t + gamma * G_(t+1)
        G = r + gamma * G
    return G


short_path = [0, 0, 1]                   # cheese after 3 steps
long_path = [0, 0, 0, 0, 0, 0, 0, 0, 0, 1]
for gamma in (1.0, 0.9, 0.5):
    print(f"gamma {gamma}: short {discounted_return(short_path, gamma):.3f}, long {discounted_return(long_path, gamma):.3f}")
```

При `γ = 1` оба пути одинаково хороши; при `γ < 1` короткий лучше. Счёт с конца — тот же приём, что в ДП (урок A 5.2): возврат с шага `t` равен награде шага плюс `γ` · возврат со следующего шага.

## Марковское свойство

Почти вся теория RL опирается на одно допущение: **будущее зависит только от текущего состояния и действия**, а не от того, как агент сюда пришёл. Такую среду называют **марковским процессом принятия решений** (*MDP*). Для коридора это верно: позиция — всё, что важно. Если бы в коридоре был ключ, который надо подобрать раньше, «позиция» перестала бы быть полным состоянием — в него пришлось бы добавить «ключ подобран». Хорошо выбрать состояние — половина работы: в него должно входить всё, что влияет на будущее.

```quiz
? Чем обучение с подкреплением отличается от обучения с учителем?
+ правильных ответов на каждый шаг нет, есть только награда за последствия действий
- в нём нет нейросетей
- оно не использует данные

? Что возвращает метод step(action) среды?
+ новое состояние, награду и признак конца эпизода
- лучшее действие
- политику агента

? Что делает дисконт γ < 1?
+ уменьшает вес далёких наград: раньше полученная награда ценнее
- увеличивает награды в конце эпизода
- запрещает отрицательные награды

? Что значит марковское свойство?
+ будущее зависит только от текущего состояния и действия, а не от истории
- среда случайна
- награда всегда положительна
```

## Практика

````task
id: ai-ex-17-returns
title: Возврат с каждого шага
---
Напишите `returns_to_go(rewards, gamma)` — список возвратов `G_t` для **каждого** шага эпизода: `G_t = r_t + γ·G_(t+1)`, у последнего шага `G = r`. Один проход с конца, без вложенных циклов. Значения округлите до 4 знаков. Такой список понадобится в уроке AI 17.5.
---starter
def returns_to_go(rewards, gamma):
    pass


print(returns_to_go([0, 0, 1], 0.9))
print(returns_to_go([1, 1, 1, 1], 0.5))
print(returns_to_go([1, 1, 1, 1], 1.0))
print(returns_to_go([-1, 0, 0, 10], 0.9))
print(returns_to_go([], 0.9))
---solution
def returns_to_go(rewards, gamma):
    result = []
    G = 0.0
    for r in reversed(rewards):
        G = r + gamma * G
        result.append(round(G, 4))
    return result[::-1]


print(returns_to_go([0, 0, 1], 0.9))
print(returns_to_go([1, 1, 1, 1], 0.5))
print(returns_to_go([1, 1, 1, 1], 1.0))
print(returns_to_go([-1, 0, 0, 10], 0.9))
print(returns_to_go([], 0.9))
---tests
stdout:
[0.81, 0.9, 1.0]
[1.875, 1.75, 1.5, 1.0]
[4.0, 3.0, 2.0, 1.0]
[6.29, 8.1, 9.0, 10.0]
[]
---hint
Идите с конца и держите текущий `G`: на каждом шаге `G = r + gamma * G`, добавляйте его в список, а в конце разверните список.
````

````task
id: ai-ex-17-gridworld
title: Среда-сетка
---
Напишите класс `Grid` — сетку из строк: `S` — старт, `G` — цель (+10, конец), `#` — стена (на неё нельзя встать: агент остаётся на месте), `.` — пол. Каждый шаг стоит −1. Действия: `0` вверх, `1` вправо, `2` вниз, `3` влево; выход за край — как в стену. Состояние — пара `(строка, столбец)`. Методы `reset()` и `step(a)` → `(состояние, награда, конец)`. Проверьте на последовательности действий.
---starter
class Grid:
    MOVES = [(-1, 0), (0, 1), (1, 0), (0, -1)]

    def __init__(self, rows):
        pass

    def reset(self):
        pass

    def step(self, action):
        pass


env = Grid(["S.#",
            ".##",
            "..G"])
print(env.reset())
total = 0
for a in (1, 1, 2, 3, 2, 2, 1, 1):
    s, r, done = env.step(a)
    total += r
    print(a, s, r, done)
    if done:
        break
print("total", total)
---solution
class Grid:
    MOVES = [(-1, 0), (0, 1), (1, 0), (0, -1)]

    def __init__(self, rows):
        self.rows = rows
        self.start = next((r, c) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == "S")

    def reset(self):
        self.pos = self.start
        return self.pos

    def step(self, action):
        dr, dc = self.MOVES[action]
        r, c = self.pos[0] + dr, self.pos[1] + dc
        if 0 <= r < len(self.rows) and 0 <= c < len(self.rows[0]) and self.rows[r][c] != "#":
            self.pos = (r, c)
        if self.rows[self.pos[0]][self.pos[1]] == "G":
            return self.pos, 10, True
        return self.pos, -1, False


env = Grid(["S.#",
            ".##",
            "..G"])
print(env.reset())
total = 0
for a in (1, 1, 2, 3, 2, 2, 1, 1):
    s, r, done = env.step(a)
    total += r
    print(a, s, r, done)
    if done:
        break
print("total", total)
---tests
stdout:
(0, 0)
1 (0, 1) -1 False
1 (0, 1) -1 False
2 (0, 1) -1 False
3 (0, 0) -1 False
2 (1, 0) -1 False
2 (2, 0) -1 False
1 (2, 1) -1 False
1 (2, 2) 10 True
total 3
---hint
Сначала вычислите новую клетку; если она за краем или это стена — позиция не меняется. Награда +10 и конец — если агент стоит на `G` после хода, иначе −1.
````
