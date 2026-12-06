---
id: ai-rl-bandit
title: Многорукий бандит
summary: Простейшая задача RL — несколько автоматов с неизвестным средним выигрышем; оценка ценности средним и его пошаговое обновление; исследование или использование; жадная стратегия застревает; ε-жадная; UCB — оптимизм при неопределённости; сожаление (regret); бандиты в жизни — A/B-тесты и выбор настроек.
---

## Десять автоматов

У игрового автомата «однорукий бандит» одна ручка. Представим **многорукого**: `k` ручек, у каждой свой средний выигрыш, но мы его не знаем — каждое нажатие даёт случайную награду вокруг этого среднего. Ходов — 1000. Как набрать побольше?

Это RL без состояний: одна и та же ситуация, только выбор действия и награда. Зато здесь в чистом виде видна главная дилемма всего RL — **исследование или использование** (*exploration vs exploitation*): нажимать ручку, которая пока кажется лучшей, или пробовать другие — вдруг какая-то ещё лучше?

```python
import numpy as np

true_means = np.random.default_rng(1).normal(0, 1, 10)     # hidden from the agent
print("true means:", true_means.round(2))
print("best arm:", int(np.argmax(true_means)), "with mean", round(float(true_means.max()), 2))

rng = np.random.default_rng(0)
rewards = rng.normal(true_means[3], 1, 8)                    # 8 pulls of arm 3: a lot of noise
print("8 pulls of arm 3:", rewards.round(2), "-> mean", round(float(rewards.mean()), 2))
```

Награды шумные: по нескольким нажатиям легко ошибиться, какая ручка лучше.

## Оценка ценности

**Ценность** действия `Q(a)` — ожидаемая награда за него; оцениваем её средним полученных наград. Хранить все награды не нужно: среднее обновляется на ходу (урок AI 2.4 — тот же шаг «к цели»):

```text
Q ← Q + (r − Q) / N
```

`N` — сколько раз ручку уже нажимали. Это формула среднего, переписанная как маленький шаг от старой оценки к новой награде; позже (урок AI 17.4) вместо `1/N` встанет постоянный шаг `α`.

```python
values = [3.0, 5.0, 1.0, 7.0]
Q, N = 0.0, 0
for r in values:
    N += 1
    Q += (r - Q) / N
    print(f"after {r}: Q = {Q:.3f}")
print("plain mean:", sum(values) / len(values))
```

## Три стратегии

- **жадная**: всегда ручка с наибольшей оценкой `Q`;
- **ε-жадная**: с вероятностью `ε` — случайная ручка (исследование), иначе — жадная;
- **UCB** (*upper confidence bound*): выбрать ручку с наибольшим `Q(a) + c·√(ln t / N(a))`. Добавка велика у редко нажатых ручек — **оптимизм при неопределённости**: «пока не доказано, что ручка плоха, считаем, что она может быть хорошей».

Сравним по средней награде за 1000 ходов, усреднив 20 запусков с разными зёрнами:

```python
import numpy as np

true_means = np.random.default_rng(1).normal(0, 1, 10)


def play(strategy, steps=1000, seed=0, eps=0.1, c=1.0):
    rng = np.random.default_rng(seed)
    Q = np.zeros(10)
    N = np.zeros(10)
    total = 0.0
    best_count = 0
    for t in range(1, steps + 1):
        if strategy == "greedy":
            a = int(np.argmax(Q))
        elif strategy == "epsilon":
            a = int(rng.integers(10)) if rng.random() < eps else int(np.argmax(Q))
        else:                                                   # UCB: untried arms first
            bonus = c * np.sqrt(np.log(t) / np.maximum(N, 1))
            a = int(np.argmax(np.where(N == 0, np.inf, Q + bonus)))
        r = rng.normal(true_means[a], 1)
        N[a] += 1
        Q[a] += (r - Q[a]) / N[a]
        total += r
        best_count += a == int(np.argmax(true_means))
    return total / steps, best_count / steps


for strategy in ("greedy", "epsilon", "ucb"):
    results = [play(strategy, seed=k) for k in range(20)]
    reward = np.mean([r for r, _ in results])
    best = np.mean([b for _, b in results])
    print(f"{strategy:8} mean reward {reward:.3f}, best arm chosen {best:.0%} of the time")
print(f"ideal: {true_means.max():.3f}")
```

Жадная стратегия хуже всех: в начале все оценки равны нулю, она хватается за первую ручку с положительной наградой и больше не пробует другие. Немного исследования (`ε = 0,1`) уже даёт заметный выигрыш.

## Сожаление

Насколько стратегия хуже идеальной, которая с самого начала знает лучшую ручку? Разницу их суммарных наград называют **сожалением** (*regret*). Хорошая стратегия не может обойтись без потерь на исследование, но её сожаление растёт медленно: для UCB — как логарифм числа ходов, а у ε-жадной с постоянным `ε` — линейно, ведь она случайничает всю игру. Здесь и выше у UCB `c = 1`; с большим `c` она дольше исследует и в начале проигрывает.

```python
import numpy as np

true_means = np.random.default_rng(1).normal(0, 1, 10)
best = true_means.max()


def regret_curve(strategy, steps=4000, seed=0, eps=0.1, c=1.0):
    rng = np.random.default_rng(seed)
    Q, N = np.zeros(10), np.zeros(10)
    regret, marks = 0.0, {}
    for t in range(1, steps + 1):
        if strategy == "epsilon":
            a = int(rng.integers(10)) if rng.random() < eps else int(np.argmax(Q))
        else:
            a = int(np.argmax(np.where(N == 0, np.inf, Q + c * np.sqrt(np.log(t) / np.maximum(N, 1)))))
        r = rng.normal(true_means[a], 1)
        N[a] += 1
        Q[a] += (r - Q[a]) / N[a]
        regret += best - true_means[a]                 # expected loss of this choice
        if t in (500, 1000, 2000, 4000):
            marks[t] = regret
    return marks


for strategy in ("epsilon", "ucb"):
    curves = [regret_curve(strategy, seed=k) for k in range(10)]
    mean = {t: np.mean([c[t] for c in curves]) for t in curves[0]}
    print(strategy, "  ".join(f"t={t}: {v:6.1f}" for t, v in mean.items()))
```

## Бандиты вокруг нас

Задача бандита встречается везде, где выбирают из вариантов и учатся на ходу: какой вариант страницы показать посетителю (вместо A/B-теста с жёстким разделением — бандит, который быстрее переводит трафик на лучший вариант), какой заголовок новости, какие настройки станка дают меньше брака. Если награда зависит ещё и от ситуации (кто посетитель, какой материал), получается **контекстный бандит** — шаг к полному RL, где действия ещё и меняют состояние.

```quiz
? В чём дилемма исследования и использования?
+ брать лучшее известное действие или пробовать другие, которые могут оказаться лучше
- учиться на обучающей или на тестовой выборке
- использовать GPU или CPU

? Почему чисто жадная стратегия часто застревает?
+ она больше не пробует ручки, которые однажды показались хуже, и не узнаёт их настоящую ценность
- она выбирает ручки случайно
- она не умеет считать среднее

? Что делает добавка в UCB?
+ повышает оценку редко нажатых ручек: неизвестное считается возможно хорошим
- наказывает за частый выбор лучшей ручки
- уменьшает шум наград

? Что такое сожаление (regret)?
+ разница между наградой идеальной стратегии и набранной нашей
- число неудачных нажатий
- дисперсия наград
```

## Практика

````task
id: ai-ex-17-ucb
title: Выбор UCB
---
Напишите `ucb_choice(Q, N, t, c)` — номер ручки по правилу UCB: сначала любая ещё не нажатая (`N == 0`, наименьший номер), иначе — наибольшее `Q + c·√(ln t / N)`, при равенстве — наименьший номер. Без NumPy: `Q`, `N` — списки, `math.log`, `math.sqrt`. Напечатайте выбор в нескольких ситуациях.
---starter
import math


def ucb_choice(Q, N, t, c):
    pass


print(ucb_choice([0.0, 0.0, 0.0], [0, 0, 0], 1, 2.0))
print(ucb_choice([0.5, 0.0, 0.0], [1, 0, 3], 5, 2.0))
print(ucb_choice([0.9, 0.5, 0.2], [50, 3, 2], 55, 2.0))
print(ucb_choice([0.9, 0.5, 0.2], [50, 3, 2], 55, 0.0))
print(ucb_choice([1.0, 1.0], [4, 4], 8, 1.0))
---solution
import math


def ucb_choice(Q, N, t, c):
    for a, n in enumerate(N):
        if n == 0:
            return a
    best, best_value = 0, None
    for a in range(len(Q)):
        value = Q[a] + c * math.sqrt(math.log(t) / N[a])
        if best_value is None or value > best_value:
            best, best_value = a, value
    return best


print(ucb_choice([0.0, 0.0, 0.0], [0, 0, 0], 1, 2.0))
print(ucb_choice([0.5, 0.0, 0.0], [1, 0, 3], 5, 2.0))
print(ucb_choice([0.9, 0.5, 0.2], [50, 3, 2], 55, 2.0))
print(ucb_choice([0.9, 0.5, 0.2], [50, 3, 2], 55, 0.0))
print(ucb_choice([1.0, 1.0], [4, 4], 8, 1.0))
---tests
stdout:
0
1
2
0
0
---rules
forbid /numpy/ Use plain Python lists and the math module.
---hint
Строгое `>` при сравнении оставляет меньший номер при равенстве. При `c = 0` UCB превращается в жадную стратегию.
````

````task
id: ai-ex-17-decay
title: Угасающее исследование
---
У ε-жадной стратегии с постоянным `ε` исследование не кончается никогда. Напишите `play_decay(steps, seed, eps0, decay)` — бандит из урока (10 ручек, те же `true_means`), где на шаге `t` (с 1) вероятность исследования `ε = eps0 / (1 + decay·t)`. Верните среднюю награду и долю выборов лучшей ручки, округлённые до 3 знаков. Сравните `decay = 0` (постоянное) с угасающим на 3000 шагах.
---starter
import numpy as np

true_means = np.random.default_rng(1).normal(0, 1, 10)


def play_decay(steps, seed, eps0, decay):
    pass


for decay in (0.0, 0.01, 0.1):
    res = [play_decay(3000, k, 0.5, decay) for k in range(5)]
    print(decay, round(float(np.mean([r for r, _ in res])), 3), round(float(np.mean([b for _, b in res])), 3))
---solution
import numpy as np

true_means = np.random.default_rng(1).normal(0, 1, 10)


def play_decay(steps, seed, eps0, decay):
    rng = np.random.default_rng(seed)
    Q, N = np.zeros(10), np.zeros(10)
    total, best_count = 0.0, 0
    best_arm = int(np.argmax(true_means))
    for t in range(1, steps + 1):
        eps = eps0 / (1 + decay * t)
        a = int(rng.integers(10)) if rng.random() < eps else int(np.argmax(Q))
        r = rng.normal(true_means[a], 1)
        N[a] += 1
        Q[a] += (r - Q[a]) / N[a]
        total += r
        best_count += a == best_arm
    return round(total / steps, 3), round(best_count / steps, 3)


for decay in (0.0, 0.01, 0.1):
    res = [play_decay(3000, k, 0.5, decay) for k in range(5)]
    print(decay, round(float(np.mean([r for r, _ in res])), 3), round(float(np.mean([b for _, b in res])), 3))
---tests
stdout:
0.0 0.575 0.519
0.01 0.831 0.813
0.1 0.866 0.583
---hint
Порядок вызовов генератора важен: сначала `rng.random()`, при исследовании — `rng.integers(10)`, затем `rng.normal(...)` для награды — как в уроке.
````
