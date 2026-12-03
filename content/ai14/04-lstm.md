---
id: ai-lstm
title: Затухание градиента и LSTM
summary: Градиент через много шагов — произведение множителей; при множителе меньше 1 он затухает, больше 1 — взрывается; опыт на матрице Wh разного масштаба; почему простая RNN не помнит далёкое; LSTM — ячейка памяти и ворота забывания, входа и выхода, сложение вместо умножения; прямой проход LSTM на NumPy; GRU; nn.LSTM в PyTorch — локально.
---

## Произведение множителей

Градиент от потери на шаге `t` до состояния на шаге `k` проходит через `t − k` копий ячейки, и на каждой умножается на производную шага (урок AI 14.3: `dh_next = da · Whᵀ`, а `da = dh · (1 − h²)`). Для одного нейрона это просто `(w · tanh′)^(t−k)`: число, возведённое в большую степень. Если множитель меньше 1, градиент **затухает** экспоненциально, если больше 1 — **взрывается**:

```python
for factor in (0.5, 0.9, 1.0, 1.1, 1.5):
    print(f"factor {factor}:", [f"{factor ** n:.1e}" for n in (1, 10, 30, 100)])
```

Для матрицы всё так же, только роль множителя играет «растяжение» матрицы `Wh`. Опыт: прогоняем RNN с весами `Wh` разного масштаба на 60 шагов и смотрим, насколько градиент последнего состояния доходит до каждого из прошлых:

```python
import numpy as np

H, T = 16, 60
for scale in (0.5, 1.0, 2.0):
    rng = np.random.default_rng(0)
    Wh = rng.normal(0, scale / np.sqrt(H), (H, H))
    Wx = rng.normal(0, 1.0, (1, H))
    xs = rng.normal(size=(T, 1))
    hs = [np.zeros(H)]
    for x in xs:
        hs.append(np.tanh(x @ Wx + hs[-1] @ Wh))
    g = np.ones(H)                                 # gradient at the last state
    norms = {}
    for t in range(T, 0, -1):
        g = (g * (1 - hs[t] ** 2)) @ Wh.T          # one step back
        norms[T - t + 1] = np.linalg.norm(g)
    print(f"scale {scale}:", "  ".join(f"{k} back: {norms[k]:.1e}" for k in (1, 10, 30, 60)))
```

При масштабе 0,5 и 1 до шагов, бывших 30 шагов назад, доходит почти ноль: сеть **не может научиться** связи между тем, что было давно, и тем, что сейчас, — сигнала ошибки для этого нет. При масштабе 2 сигнал живёт дольше, но его сдерживает только насыщение `tanh`; у линейной RNN с таким масштабом градиент рос бы экспоненциально — это **взрыв**. Взрыв лечит обрезка (урок AI 14.3), затухание — только другая ячейка.

## LSTM

**LSTM** (*long short-term memory*; Хохрайтер и Шмидхубер, 1997) добавляет к состоянию `h` второй вектор — **ячейку памяти** `c`. Главная идея: память меняется **сложением**, а не умножением на матрицу. Что стирать и что записывать, решают **ворота** — векторы чисел от 0 до 1 (сигмоида, урок AI 7.2), на которые поэлементно умножают:

| Ворота | Формула | Что решают |
|---|---|---|
| забывания `f` | `σ(x·Wf + h·Uf + bf)` | какую часть старой памяти оставить |
| входа `i` | `σ(x·Wi + h·Ui + bi)` | сколько нового записать |
| кандидат `g` | `tanh(x·Wg + h·Ug + bg)` | что именно записать |
| выхода `o` | `σ(x·Wo + h·Uo + bo)` | какую часть памяти показать наружу |

```text
c_t = f ⊙ c_(t−1) + i ⊙ g          h_t = o ⊙ tanh(c_t)
```

Если ворота забывания близки к 1, а входа — к 0, ячейка хранит значение сколько угодно шагов, и градиент по `c` проходит назад почти без изменений: множитель — `f`, а не матрица. Ворота забывания добавили в 2000 году (Герс, Шмидхубер, Камминс); их смещение часто начинают с 1, чтобы сеть по умолчанию помнила.

```python
import numpy as np


def sigmoid(z):
    return 1 / (1 + np.exp(-z))


rng = np.random.default_rng(0)
D, H = 3, 4
W = rng.normal(0, 0.5, (D, 4 * H))             # all four gates in one matrix
U = rng.normal(0, 0.5, (H, 4 * H))
b = np.zeros(4 * H)
b[:H] = 1.0                                    # forget gate bias = 1: "remember by default"


def lstm_step(x, h, c):
    z = x @ W + h @ U + b
    f = sigmoid(z[:H])
    i = sigmoid(z[H:2 * H])
    g = np.tanh(z[2 * H:3 * H])
    o = sigmoid(z[3 * H:])
    c = f * c + i * g                          # memory: addition, not a matrix product
    h = o * np.tanh(c)
    return h, c, f


h, c = np.zeros(H), np.zeros(H)
for t, x in enumerate(rng.normal(size=(4, D)), 1):
    h, c, f = lstm_step(x, h, c)
    print(t, "h", h.round(3), " forget", f.round(2))
print("weights:", W.size + U.size + b.size, "- four times a plain RNN of the same size")
```

Четыре группы весов вместо одной — LSTM вчетверо тяжелее простой RNN того же размера. Упрощённый вариант — **GRU** (2014): двое ворот и одно состояние вместо двух; работает обычно не хуже, а весов меньше.

## LSTM в PyTorch

В PyTorch (часть 10) LSTM — готовый слой `nn.LSTM`; вместе с `nn.Embedding` (урок AI 13.5) получается символьная языковая модель. Обучим её на всех баснях. Пример выполняется только на компьютере с PyTorch:

```python local
import torch
from torch import nn

torch.manual_seed(0)
with open("tales.txt", encoding="utf-8") as f:
    text = f.read().lower()
chars = sorted(set(text))
stoi = {c: i for i, c in enumerate(chars)}
data = torch.tensor([stoi[c] for c in text])
V, T, B = len(chars), 64, 32


class CharLSTM(nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = nn.Embedding(V, 32)
        self.lstm = nn.LSTM(32, 128, batch_first=True)    # input (B, T, 32)
        self.out = nn.Linear(128, V)

    def forward(self, x, state=None):
        y, state = self.lstm(self.emb(x), state)
        return self.out(y), state


model = CharLSTM()
opt = torch.optim.Adam(model.parameters(), lr=0.005)
for step in range(1, 601):
    starts = torch.randint(0, len(data) - T - 1, (B,))
    x = torch.stack([data[s:s + T] for s in starts])
    y = torch.stack([data[s + 1:s + T + 1] for s in starts])
    logits, _ = model(x)
    loss = nn.functional.cross_entropy(logits.reshape(-1, V), y.reshape(-1))
    opt.zero_grad()
    loss.backward()
    nn.utils.clip_grad_norm_(model.parameters(), 1.0)
    opt.step()
    if step % 200 == 0:
        print(f"step {step}: loss {loss.item():.2f}")

model.eval()
with torch.no_grad():
    out, state = "the fox ", None
    x = torch.tensor([[stoi[c] for c in out]])
    for _ in range(150):
        logits, state = model(x, state)
        p = torch.softmax(logits[0, -1] / 0.6, dim=0)
        nxt = torch.multinomial(p, 1).item()
        out += chars[nxt]
        x = torch.tensor([[nxt]])
print(out)
```

`clip_grad_norm_` — та же обрезка по норме, `batch_first=True` — вход формы `(N, T, D)`, как у нас. При генерации состояние `state` передаётся от шага к шагу, и на каждом шаге сеть получает только один новый символ.

```quiz
? Почему градиент простой RNN затухает на длинных последовательностях?
+ на каждом шаге назад он умножается на множитель, обычно меньше 1, и эти множители перемножаются
- веса RNN со временем обнуляются
- tanh не имеет производной

? Чем лечат взрыв градиента?
+ обрезкой градиента по норме
- увеличением скорости обучения
- удалением tanh

? Что делают ворота забывания LSTM?
+ решают, какую часть старой памяти c сохранить
- сбрасывают состояние в начале каждой фразы
- выбирают, какой символ выдать

? Почему по ячейке LSTM градиент проходит лучше?
+ память обновляется сложением, и множитель на шаге — ворота f, а не матрица весов
- LSTM учится без градиентов
- у LSTM нет нелинейностей
```

## Практика

````task
id: ai-ex-14-vanish
title: Сколько шагов доходит сигнал
---
Для линейной RNN с одним нейроном и весом `w` градиент через `n` шагов умножается на `w ** n`. Напишите `reach(w, threshold=0.01)` — сколько шагов назад градиент ещё не меньше `threshold` по модулю (наибольшее `n ≥ 0` с `|w| ** n ≥ threshold`), для `|w| ≥ 1` — строку `"forever"`; и `blow_up(w, limit=1e6)` — через сколько шагов `|w| ** n` впервые превысит `limit` (для `|w| ≤ 1` — `None`). Считайте циклом, без логарифмов.
---starter
def reach(w, threshold=0.01):
    pass


def blow_up(w, limit=1e6):
    pass


for w in (0.5, 0.9, 0.99, -0.5, 1.0, 0.0):
    print(w, reach(w))
for w in (1.1, 2.0, -3.0, 1.0, 0.5):
    print(w, blow_up(w))
---solution
def reach(w, threshold=0.01):
    if abs(w) >= 1:
        return "forever"
    n, g = 0, 1.0
    while g * abs(w) >= threshold:
        g *= abs(w)
        n += 1
    return n


def blow_up(w, limit=1e6):
    if abs(w) <= 1:
        return None
    n, g = 0, 1.0
    while g <= limit:
        g *= abs(w)
        n += 1
    return n


for w in (0.5, 0.9, 0.99, -0.5, 1.0, 0.0):
    print(w, reach(w))
for w in (1.1, 2.0, -3.0, 1.0, 0.5):
    print(w, blow_up(w))
---tests
stdout:
0.5 6
0.9 43
0.99 458
-0.5 6
1.0 forever
0.0 0
1.1 145
2.0 20
-3.0 13
1.0 None
0.5 None
---rules
forbid /\blog/ Count the steps in a loop, without logarithms.
---hint
Держите текущий множитель `g = |w| ** n`; пока следующий `g · |w|` не меньше порога — делайте шаг. При `w = 0` сигнал не доходит даже на один шаг: ответ 0.
````

````task
id: ai-ex-14-lstm-memory
title: Ячейка, которая помнит
---
Соберите LSTM с одним нейроном вручную. Вход шага — `[x, write]`: число и флаг «записать». Подберите веса так, чтобы ячейка запоминала `x` в шаги с `write = 1` (стирая старое) и хранила его без изменений в остальные шаги: ворота забывания `f = σ(−20·write + 10)`, входа `i = σ(20·write − 10)`, кандидат `g = x` (без `tanh`, для простоты), выход — сама ячейка `c`. Напишите `run(steps)` — значения `c` после каждого шага, округлённые до 3 знаков.
---starter
import math


def sigmoid(z):
    return 1 / (1 + math.exp(-z))


def run(steps):
    pass


print(run([(5.0, 1), (0.3, 0), (-2.0, 0), (7.0, 0)]))
print(run([(1.0, 1), (9.0, 0), (2.5, 1), (4.0, 0), (4.0, 0)]))
print(run([(3.0, 0)]))
---solution
import math


def sigmoid(z):
    return 1 / (1 + math.exp(-z))


def run(steps):
    c = 0.0
    out = []
    for x, write in steps:
        f = sigmoid(-20 * write + 10)       # write = 0: f ~ 1 (keep); write = 1: f ~ 0 (erase)
        i = sigmoid(20 * write - 10)        # write = 0: i ~ 0; write = 1: i ~ 1 (write)
        c = f * c + i * x
        out.append(round(c, 3))
    return out


print(run([(5.0, 1), (0.3, 0), (-2.0, 0), (7.0, 0)]))
print(run([(1.0, 1), (9.0, 0), (2.5, 1), (4.0, 0), (4.0, 0)]))
print(run([(3.0, 0)]))
---tests
stdout:
[5.0, 5.0, 4.999, 4.999]
[1.0, 1.0, 2.5, 2.5, 2.5]
[0.0]
---hint
При `write = 0` ворота забывания почти 1, входа почти 0: `c` почти не меняется. При `write = 1` — наоборот. Обратите внимание: `σ(10) ≈ 0,99995`, так что за много шагов память всё же чуть «утекает».
````
