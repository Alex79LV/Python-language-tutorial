---
id: ai-rnn
title: Рекуррентная сеть
summary: Ячейка RNN — новое состояние из входа и прошлого состояния, h = tanh(x·Wx + h·Wh + b); одни и те же веса на каждом шаге; развёртка во времени; число весов не зависит от длины; сеть, собранная вручную, — счётчик скобок; пачка последовательностей (N, T, D); выход на каждом шаге и выход в конце.
---

## Ячейка с памятью

**Рекуррентная сеть** (*recurrent neural network*, RNN) читает последовательность по одному элементу. У неё есть вектор **состояния** `h` (*hidden state*) — память о прочитанном. На каждом шаге новое состояние считается из входа `x_t` и прошлого состояния:

```text
h_t = tanh(x_t · Wx + h_(t−1) · Wh + b)        y_t = h_t · Wy + by
```

Это обычный слой (урок AI 2.3), у которого есть второй вход — его собственный выход на прошлом шаге. Отсюда название: *recurrent* — «возвращающийся». Главное: `Wx`, `Wh`, `b` **одни и те же** на всех шагах — сеть учит одно правило «как обновить память», а не отдельное правило для каждой позиции.

```python
import numpy as np

rng = np.random.default_rng(0)
D, H = 3, 4                                  # input size, state size
Wx = rng.normal(0, 0.5, (D, H))
Wh = rng.normal(0, 0.5, (H, H))
b = np.zeros(H)


def rnn_forward(xs, h0):
    """xs: (T, D) -> all states (T, H)."""
    h = h0
    states = []
    for x in xs:                             # the same weights at every step
        h = np.tanh(x @ Wx + h @ Wh + b)
        states.append(h)
    return np.array(states)


xs = rng.normal(size=(5, D))
H_all = rnn_forward(xs, np.zeros(H))
print("states:", H_all.shape)
print(H_all.round(3))
print("weights:", Wx.size + Wh.size + b.size, "for a sequence of any length")
```

## Развёртка во времени

Цикл по шагам удобно представить как **развёрнутую** сеть: копия ячейки на каждый шаг, и копии соединены состоянием. Все копии делят одни веса:

```text
        x₁           x₂           x₃
        │            │            │
h₀ ──▶ [RNN] ─h₁──▶ [RNN] ─h₂──▶ [RNN] ─h₃──▶ …
        │            │            │
        y₁           y₂           y₃
```

Для задачи «много → один» (урок AI 14.1) берут только последнее состояние `h_T` — сжатое описание всей последовательности — и ставят после него классификатор. Для «много → много» выход считают на каждом шаге.

## Сеть, собранная руками

Чтобы почувствовать, что состояние действительно **помнит**, соберём веса вручную. Задача — проверить скобки (урок A 3.1): вход на шаге — `[1, 0]` для `(` и `[0, 1]` для `)`. Вместо `tanh` возьмём **ReLU** (урок AI 7.2): с ним счётчик не насыщается. Состояние из трёх чисел:

- `h[0]` — текущая глубина;
- `h[1]` — сигнал «вот сейчас закрылась лишняя скобка»: `)` при глубине 0;
- `h[2]` — сколько раз такое уже было: копилка сигналов `h[1]`.

```python
import numpy as np

#              depth  now  ever
Wx = np.array([[1.0, 0.0, 0.0],              # "(": depth + 1
               [-1.0, 1.0, 0.0]])            # ")": depth - 1; a candidate for "broken now"
Wh = np.array([[1.0, -1.0, 0.0],             # the old depth goes on; a positive depth cancels the candidate
               [0.0, 0.0, 1.0],              # "broken now" goes into the counter
               [0.0, 0.0, 1.0]])             # the counter keeps everything
b = np.zeros(3)


def relu(z):
    return np.maximum(z, 0)


def check(s):
    h = np.zeros(3)
    for ch in s:
        x = np.array([1.0, 0.0]) if ch == "(" else np.array([0.0, 1.0])
        h = relu(x @ Wx + h @ Wh + b)
    depth, now, ever = h
    return bool(depth == 0 and now + ever == 0), h.tolist()


for s in ("(()())", "(()", "())((", ")(", ""):
    print(f"{s!r:10}", check(s))
```

Разберём `h[1]`: на `)` к нему приходит `+1`, а из прошлой глубины — `−глубина`. Если глубина была положительной, `1 − глубина ≤ 0`, и ReLU даёт 0: всё в порядке. Если глубина была 0, получается 1 — скобка лишняя. На следующем шаге эта единица уходит в `h[2]`, и там остаётся навсегда: вес `h[2] → h[2]` равен 1. Глубину в минус не пускает ReLU, но копилка уже всё запомнила. Без неё строка `")("` выглядела бы как `"("`: лишняя `)` в начале просто потерялась бы.

Обученная сеть находит такие веса сама — правда, обычно не такие красивые.

## Пачка последовательностей

Как и раньше (урок AI 7.5), учат на **пачках**: массив формы `(N, T, D)` — `N` последовательностей по `T` шагов, на каждом шаге вектор из `D` чисел. Цикл идёт по времени, а все последовательности пачки обрабатываются разом — матричным умножением:

```python
import numpy as np

rng = np.random.default_rng(1)
N, T, D, H, C = 4, 6, 3, 5, 2          # batch, steps, inputs, state, classes
Wx = rng.normal(0, 0.5, (D, H))
Wh = rng.normal(0, 0.5, (H, H))
b = np.zeros(H)
Wy = rng.normal(0, 0.5, (H, C))

X = rng.normal(size=(N, T, D))
h = np.zeros((N, H))
for t in range(T):
    h = np.tanh(X[:, t] @ Wx + h @ Wh + b)       # (N, D) @ (D, H) + (N, H) @ (H, H)
logits = h @ Wy                                  # many-to-one: only the last state
print("last states:", h.shape, " logits:", logits.shape)
print(logits.round(3))
```

Текст — это последовательности номеров токенов. Вход шага — вектор one-hot или, лучше, **эмбеддинг** токена (урок AI 13.5): `X = E[ids]`, форма `(N, T, d)`.

```quiz
? Что делает RNN на каждом шаге?
+ считает новое состояние по текущему входу и прошлому состоянию
- запоминает вход в отдельную ячейку списка
- обучает новые веса для текущей позиции

? Почему число весов RNN не зависит от длины последовательности?
+ на всех шагах используются одни и те же веса
- длинные последовательности обрезаются
- состояние сбрасывается на каждом шаге

? Какое состояние используют для задачи «много → один»?
+ последнее, h_T
- первое, h_1
- среднее входов

? Какой формы вход RNN при обучении на пачке?
+ (N, T, D): последовательности, шаги, признаки шага
- (T, N)
- (D, H)
```

## Практика

````task
id: ai-ex-14-rnn-forward
title: Прямой проход по пачке
---
Напишите `rnn_forward(X, Wx, Wh, b, h0=None)`: `X` формы `(N, T, D)`, начальное состояние — нули, если `h0` не дано; вернуть все состояния формы `(N, T, H)` и последнее `(N, H)`. Проверьте, что результат для первой последовательности пачки совпадает с прогоном её одной, а для пустой последовательности (`T = 0`) последнее состояние равно `h0`.
---starter
import numpy as np


def rnn_forward(X, Wx, Wh, b, h0=None):
    pass


rng = np.random.default_rng(2)
Wx, Wh, b = rng.normal(0, 0.5, (3, 4)), rng.normal(0, 0.5, (4, 4)), rng.normal(0, 0.1, 4)
X = rng.normal(size=(2, 5, 3))
states, last = rnn_forward(X, Wx, Wh, b)
print(states.shape, last.shape)
print(last.round(3))
one, _ = rnn_forward(X[:1], Wx, Wh, b)
print(np.allclose(one[0], states[0]), np.allclose(states[:, -1], last))
_, empty_last = rnn_forward(np.zeros((2, 0, 3)), Wx, Wh, b, h0=np.ones((2, 4)))
print(empty_last.tolist())
---solution
import numpy as np


def rnn_forward(X, Wx, Wh, b, h0=None):
    N, T, _ = X.shape
    H = Wh.shape[0]
    h = np.zeros((N, H)) if h0 is None else h0
    states = np.zeros((N, T, H))
    for t in range(T):
        h = np.tanh(X[:, t] @ Wx + h @ Wh + b)
        states[:, t] = h
    return states, h


rng = np.random.default_rng(2)
Wx, Wh, b = rng.normal(0, 0.5, (3, 4)), rng.normal(0, 0.5, (4, 4)), rng.normal(0, 0.1, 4)
X = rng.normal(size=(2, 5, 3))
states, last = rnn_forward(X, Wx, Wh, b)
print(states.shape, last.shape)
print(last.round(3))
one, _ = rnn_forward(X[:1], Wx, Wh, b)
print(np.allclose(one[0], states[0]), np.allclose(states[:, -1], last))
_, empty_last = rnn_forward(np.zeros((2, 0, 3)), Wx, Wh, b, h0=np.ones((2, 4)))
print(empty_last.tolist())
---tests
stdout:
(2, 5, 4) (2, 4)
[[ 0.854  0.507 -0.847  0.966]
 [ 0.183  0.058 -0.783  0.97 ]]
True True
[[1.0, 1.0, 1.0, 1.0], [1.0, 1.0, 1.0, 1.0]]
---hint
Цикл по `t` от 0 до `T − 1`, на каждом шаге `X[:, t]` — входы всех последовательностей пачки. Массив состояний заведите заранее: `np.zeros((N, T, H))`.
````

````task
id: ai-ex-14-counter
title: Сеть-счётчик
---
Подберите веса RNN с ReLU, которая находит **наибольшую длину серии подряд идущих `a`** в строке из `a` и `b`. Состояние — два числа: `h[0]` — длина текущей серии `a`, `h[1]` — наибольшая серия до сих пор. Вход: `[1, 0]` для `a`, `[0, 1]` для `b`. Шаг: `h = relu(x @ Wx + h @ Wh + b)`, а наибольшую серию обновляйте отдельным выражением `h[1] = max(h[1], h[0])` — это одна «ячейка максимума», которую в настоящих сетях заменяют ещё одним слоем. Заполните `Wx`, `Wh`, `bias`.
---starter
import numpy as np

Wx = np.zeros((2, 2))
Wh = np.zeros((2, 2))
bias = np.zeros(2)


def longest_run(s):
    h = np.zeros(2)
    for ch in s:
        x = np.array([1.0, 0.0]) if ch == "a" else np.array([0.0, 1.0])
        h = np.maximum(x @ Wx + h @ Wh + bias, 0)
        h[1] = max(h[1], h[0])
    return int(h[1])


for s in ("aab", "abaaab", "bbb", "aaaa", "", "baabaaaba"):
    print(f"{s!r:12}", longest_run(s))
---solution
import numpy as np

# h0: the current run of "a": +1 on "a", reset to 0 on "b"; h1: the best run is kept as it is
Wx = np.array([[1.0, 0.0],
               [-100.0, 0.0]])
Wh = np.array([[1.0, 0.0],
               [0.0, 1.0]])
bias = np.zeros(2)


def longest_run(s):
    h = np.zeros(2)
    for ch in s:
        x = np.array([1.0, 0.0]) if ch == "a" else np.array([0.0, 1.0])
        h = np.maximum(x @ Wx + h @ Wh + bias, 0)
        h[1] = max(h[1], h[0])
    return int(h[1])


for s in ("aab", "abaaab", "bbb", "aaaa", "", "baabaaaba"):
    print(f"{s!r:12}", longest_run(s))
---tests
stdout:
'aab'        2
'abaaab'     3
'bbb'        0
'aaaa'       4
''           0
'baabaaaba'  3
---hint
Текущая серия: старое значение с весом 1, плюс 1 на `a`. На `b` её нужно обнулить: большой отрицательный вход (например, −100) после ReLU даёт 0. Наибольшая серия просто переносится: `Wh[1, 1] = 1`.
````
