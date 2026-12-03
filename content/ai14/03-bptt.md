---
id: ai-rnn-bptt
title: Обучение через время
summary: Обратное распространение по развёрнутой сети (BPTT) — градиенты весов складываются по всем шагам, градиент состояния идёт назад во времени; формулы для tanh и softmax; проверка численным градиентом; обрезка градиента по норме; усечённое обучение кусками; символьная RNN на NumPy учится писать басню.
---

## Градиент течёт назад во времени

Развёрнутая RNN (урок AI 14.2) — обычная глубокая сеть, только очень длинная и с общими весами. Поэтому учат её тем же обратным распространением (урок AI 7.4), пройдя развёртку с конца в начало. Это называют **обратным распространением во времени** (*backpropagation through time*, BPTT; Вербос, 1990). Два отличия от обычной сети:

1. Веса общие, поэтому их градиенты **складываются** по всем шагам: `dWh = Σ_t h_(t−1)ᵀ · da_t`.
2. Состояние `h_t` влияет и на выход шага `t`, и на следующее состояние, поэтому его градиент — сумма двух вкладов: от потери на этом шаге и от будущего, `dh_t = dy_t · Wyᵀ + da_(t+1) · Whᵀ`.

Возьмём символьную задачу: на каждом шаге — вероятности следующего символа (softmax), потеря — кросс-энтропия, сложенная по шагам. Градиент softmax с кросс-энтропией по логитам — `p − y` (урок AI 7.3), производная `tanh` — `1 − h²`:

```python
import numpy as np

V, H = 5, 4                                    # vocabulary, state size
rng = np.random.default_rng(0)
P = {"Wx": rng.normal(0, 0.3, (V, H)), "Wh": rng.normal(0, 0.3, (H, H)), "b": np.zeros(H),
     "Wy": rng.normal(0, 0.3, (H, V)), "by": np.zeros(V)}


def loss_and_grads(P, xs, ys, h0):
    hs, ps = {-1: h0}, {}
    loss = 0.0
    for t in range(len(xs)):                                   # forward: remember everything
        hs[t] = np.tanh(P["Wx"][xs[t]] + hs[t - 1] @ P["Wh"] + P["b"])
        z = hs[t] @ P["Wy"] + P["by"]
        e = np.exp(z - z.max())
        ps[t] = e / e.sum()
        loss -= np.log(ps[t][ys[t]])
    G = {k: np.zeros_like(v) for k, v in P.items()}
    dh_next = np.zeros(H)                                      # gradient coming from the future
    for t in reversed(range(len(xs))):                         # backward through time
        dz = ps[t].copy()
        dz[ys[t]] -= 1                                         # softmax + cross-entropy: p - y
        G["Wy"] += np.outer(hs[t], dz)
        G["by"] += dz
        dh = dz @ P["Wy"].T + dh_next                          # two contributions
        da = dh * (1 - hs[t] ** 2)                             # through tanh
        G["Wx"][xs[t]] += da                                   # the input row that was used
        G["Wh"] += np.outer(hs[t - 1], da)
        G["b"] += da
        dh_next = da @ P["Wh"].T
    return loss, G, hs[len(xs) - 1]


xs = np.array([0, 1, 2, 3, 1, 2], dtype=np.int64)
ys = np.array([1, 2, 3, 1, 2, 4], dtype=np.int64)
loss, G, _ = loss_and_grads(P, xs, ys, np.zeros(H))
print(f"loss {loss:.4f}")
for k in P:
    print(k, G[k].shape, f"|grad| = {np.linalg.norm(G[k]):.4f}")
```

## Проверка численно

Ошибиться в индексах здесь легко, поэтому градиенты проверяют численно (урок AI 7.4): сдвигаем один вес на `±ε` и смотрим, как меняется потеря.

```python
import numpy as np

V, H = 5, 4
rng = np.random.default_rng(0)
P = {"Wx": rng.normal(0, 0.3, (V, H)), "Wh": rng.normal(0, 0.3, (H, H)), "b": np.zeros(H),
     "Wy": rng.normal(0, 0.3, (H, V)), "by": np.zeros(V)}


def loss_and_grads(P, xs, ys, h0):
    hs, ps = {-1: h0}, {}
    loss = 0.0
    for t in range(len(xs)):
        hs[t] = np.tanh(P["Wx"][xs[t]] + hs[t - 1] @ P["Wh"] + P["b"])
        z = hs[t] @ P["Wy"] + P["by"]
        e = np.exp(z - z.max())
        ps[t] = e / e.sum()
        loss -= np.log(ps[t][ys[t]])
    G = {k: np.zeros_like(v) for k, v in P.items()}
    dh_next = np.zeros(H)
    for t in reversed(range(len(xs))):
        dz = ps[t].copy()
        dz[ys[t]] -= 1
        G["Wy"] += np.outer(hs[t], dz)
        G["by"] += dz
        dh = dz @ P["Wy"].T + dh_next
        da = dh * (1 - hs[t] ** 2)
        G["Wx"][xs[t]] += da
        G["Wh"] += np.outer(hs[t - 1], da)
        G["b"] += da
        dh_next = da @ P["Wh"].T
    return loss, G, hs[len(xs) - 1]


xs = np.array([0, 1, 2, 3, 1, 2], dtype=np.int64)
ys = np.array([1, 2, 3, 1, 2, 4], dtype=np.int64)
_, G, _ = loss_and_grads(P, xs, ys, np.zeros(H))
eps = 1e-5
for name in ("Wh", "Wx", "Wy"):
    worst = 0.0
    for idx in np.ndindex(P[name].shape):
        old = P[name][idx]
        P[name][idx] = old + eps
        plus = loss_and_grads(P, xs, ys, np.zeros(H))[0]
        P[name][idx] = old - eps
        minus = loss_and_grads(P, xs, ys, np.zeros(H))[0]
        P[name][idx] = old
        numeric = (plus - minus) / (2 * eps)
        worst = max(worst, abs(numeric - G[name][idx]))
    print(name, "max difference:", "< 1e-8" if worst < 1e-8 else worst)
```

## Обрезка и куски

Две практические меры без которых RNN учится плохо:

- **Обрезка градиента** (*gradient clipping*): в длинной развёртке градиент иногда «взрывается» — становится огромным, и один шаг обучения ломает всё выученное (почему так — урок AI 14.4). Если общая длина вектора всех градиентов больше порога, его уменьшают до порога, сохраняя направление.
- **Усечённое BPTT** (*truncated*): длинный текст режут на куски по `T` шагов. Состояние из конца куска передают в начало следующего (память сохраняется), а градиент через границу кусков не идёт — иначе развёртка длиной во весь текст.

```python
import numpy as np


def clip_by_norm(grads, max_norm):
    total = np.sqrt(sum(float((g ** 2).sum()) for g in grads))
    if total > max_norm:
        grads = [g * (max_norm / total) for g in grads]
    return grads, total


grads = [np.array([30.0, -40.0]), np.array([[0.0]])]
clipped, before = clip_by_norm(grads, 5.0)
print(before, [g.tolist() for g in clipped])
print(np.sqrt(sum((g ** 2).sum() for g in clipped)))
```

## RNN пишет басню

Соберём всё: символьная RNN из 48 нейронов учится на басне «Лиса и ворона» (около 540 символов) кусками по 20 шагов с Adam (урок AI 8.2) и обрезкой. Потом генерирует текст, выбирая символы с температурой 0,5 (урок AI 13.6). Обучение занимает несколько секунд:

```python
import numpy as np

with open("tales.txt", encoding="utf-8") as f:
    fable = f.read().strip().split("\n\n")[1].lower()
chars = sorted(set(fable))
V, H, T = len(chars), 48, 20
stoi = {c: i for i, c in enumerate(chars)}
data = np.array([stoi[c] for c in fable], dtype=np.int64)

rng = np.random.default_rng(0)
P = {"Wx": rng.normal(0, 0.1, (V, H)), "Wh": rng.normal(0, 0.1, (H, H)), "b": np.zeros(H),
     "Wy": rng.normal(0, 0.1, (H, V)), "by": np.zeros(V)}
M = {k: np.zeros_like(v) for k, v in P.items()}
S = {k: np.zeros_like(v) for k, v in P.items()}


def loss_and_grads(xs, ys, h0):
    hs, ps = {-1: h0}, {}
    loss = 0.0
    for t in range(len(xs)):
        hs[t] = np.tanh(P["Wx"][xs[t]] + hs[t - 1] @ P["Wh"] + P["b"])
        z = hs[t] @ P["Wy"] + P["by"]
        e = np.exp(z - z.max())
        ps[t] = e / e.sum()
        loss -= np.log(ps[t][ys[t]])
    G = {k: np.zeros_like(v) for k, v in P.items()}
    dh_next = np.zeros(H)
    for t in reversed(range(len(xs))):
        dz = ps[t].copy()
        dz[ys[t]] -= 1
        G["Wy"] += np.outer(hs[t], dz)
        G["by"] += dz
        dh = dz @ P["Wy"].T + dh_next
        da = dh * (1 - hs[t] ** 2)
        G["Wx"][xs[t]] += da
        G["Wh"] += np.outer(hs[t - 1], da)
        G["b"] += da
        dh_next = da @ P["Wh"].T
    return loss / len(xs), G, hs[len(xs) - 1]


step = 0
for epoch in range(1, 61):
    h = np.zeros(H)
    losses = []
    for start in range(0, len(data) - T - 1, T):
        xs, ys = data[start:start + T], data[start + 1:start + T + 1]
        loss, G, h = loss_and_grads(xs, ys, h)            # h goes on, the gradient does not
        total = np.sqrt(sum((g ** 2).sum() for g in G.values()))
        scale = min(1.0, 5.0 / total)                     # clipping by norm
        step += 1
        for k in P:                                       # Adam
            g = G[k] * scale
            M[k] = 0.9 * M[k] + 0.1 * g
            S[k] = 0.999 * S[k] + 0.001 * g * g
            P[k] -= 0.005 * (M[k] / (1 - 0.9 ** step)) / (np.sqrt(S[k] / (1 - 0.999 ** step)) + 1e-8)
        losses.append(loss)
    if epoch % 15 == 0:
        print(f"epoch {epoch}: loss {np.mean(losses):.2f}")


def sample(start, n, temperature, seed):
    r = np.random.default_rng(seed)
    h = np.zeros(H)
    for ch in start[:-1]:
        h = np.tanh(P["Wx"][stoi[ch]] + h @ P["Wh"] + P["b"])
    x, out = stoi[start[-1]], start
    for _ in range(n):
        h = np.tanh(P["Wx"][x] + h @ P["Wh"] + P["b"])
        z = (h @ P["Wy"] + P["by"]) / temperature
        p = np.exp(z - z.max())
        x = int(r.choice(V, p=p / p.sum()))
        out += chars[x]
    return out


print(repr(sample("the fox ", 120, 0.5, seed=1)))
```

Потеря падает с `ln 29 ≈ 3,4` (равномерное угадывание из 29 символов) до долей единицы: сеть почти выучила басню наизусть — текст крошечный. Но это уже не таблица n-грамм: сеть хранит контекст в 48 числах состояния и сама решает, что в нём помнить.

```quiz
? Как в BPTT получается градиент общего веса Wh?
+ складываются вклады всех шагов развёртки
- берётся градиент только последнего шага
- градиенты шагов перемножаются

? Из чего складывается градиент состояния h_t?
+ из вклада потери на шаге t и вклада от следующего состояния
- только из потери на шаге t
- только из следующего состояния

? Что делает обрезка градиента по норме?
+ уменьшает слишком длинный вектор градиента до порога, сохраняя направление
- обнуляет маленькие градиенты
- обрезает последовательность до T шагов

? Что передаётся между кусками при усечённом BPTT?
+ состояние h — да, градиент — нет
- и состояние, и градиент
- ничего: каждый кусок начинается с нуля
```

## Практика

````task
id: ai-ex-14-sum-rnn
title: Сеть учится складывать
---
Линейная RNN с одним нейроном: `h_t = w · h_(t−1) + u · x_t`, `h₀ = 0`, ответ — `h_T`. Её нужно научить считать сумму последовательности: потеря `(h_T − sum(x))²`. Напишите `grads(w, u, xs)` — потерю и производные по `w` и `u` обратным проходом во времени, и обучите сеть градиентным спуском (скорость 0,002, 300 шагов; при 0,01 обучение разносит в `nan` — попробуйте) на последовательностях из списка по очереди. Начало: `w = 0.5`, `u = 0.5`. Напечатайте `w`, `u` (3 знака) каждые 100 шагов и ответ сети для новой последовательности.
---starter
import numpy as np

rng = np.random.default_rng(0)
train = [rng.integers(-3, 4, size=rng.integers(2, 7)).astype(np.float64) for _ in range(50)]


def grads(w, u, xs):
    pass


w, u = 0.5, 0.5
for step in range(1, 301):
    xs = train[step % len(train)]
    loss, dw, du = grads(w, u, xs)
    w -= 0.002 * dw
    u -= 0.002 * du
    if step % 100 == 0:
        print(step, round(w, 3), round(u, 3), round(loss, 4))
xs = np.array([4.0, -1.0, 2.0, 5.0])
h = 0.0
for x in xs:
    h = w * h + u * x
print(round(h, 2), xs.sum())
---solution
import numpy as np

rng = np.random.default_rng(0)
train = [rng.integers(-3, 4, size=rng.integers(2, 7)).astype(np.float64) for _ in range(50)]


def grads(w, u, xs):
    hs = [0.0]
    for x in xs:                         # forward, remember all states
        hs.append(w * hs[-1] + u * x)
    err = hs[-1] - xs.sum()
    loss = err ** 2
    dh = 2 * err                         # dL/dh_T
    dw = du = 0.0
    for t in range(len(xs), 0, -1):      # backward through time
        dw += dh * hs[t - 1]
        du += dh * xs[t - 1]
        dh = dh * w                      # to the previous state
    return loss, dw, du


w, u = 0.5, 0.5
for step in range(1, 301):
    xs = train[step % len(train)]
    loss, dw, du = grads(w, u, xs)
    w -= 0.002 * dw
    u -= 0.002 * du
    if step % 100 == 0:
        print(step, round(w, 3), round(u, 3), round(loss, 4))
xs = np.array([4.0, -1.0, 2.0, 5.0])
h = 0.0
for x in xs:
    h = w * h + u * x
print(round(h, 2), xs.sum())
---tests
stdout:
100 1.002 0.997 0.0003
200 1.0 1.0 0.0
300 1.0 1.0 0.0
10.0 10.0
---hint
Прямой проход сохраняет все `h`. Назад: на шаге `t` к `dw` прибавляется `dh · h_(t−1)`, к `du` — `dh · x_t`, затем `dh` умножается на `w` — так градиент уходит к прошлому состоянию. Сеть должна прийти к `w = u = 1`.
````

````task
id: ai-ex-14-truncate
title: Нарезка на куски
---
Для усечённого BPTT напишите `chunks(data, T)` — список пар `(xs, ys)`: куски по `T` символов подряд, `ys` — те же символы со сдвигом на один вперёд; последний кусок может быть короче, но не пустым; лишний символ в конце, для которого нет ответа, не используется. Проверьте на строке и посчитайте, сколько кусков получится у басни «Лиса и ворона» при `T = 20`.
---starter
def chunks(data, T):
    pass


for xs, ys in chunks("abcdefgh", 3):
    print(repr(xs), repr(ys))
print(chunks("ab", 5), chunks("a", 5))

with open("tales.txt", encoding="utf-8") as f:
    fable = f.read().strip().split("\n\n")[1].lower()
parts = chunks(fable, 20)
print(len(fable), len(parts), len(parts[-1][0]))
print(all(x[1:] == y[:-1] for x, y in parts))
---solution
def chunks(data, T):
    result = []
    for start in range(0, len(data) - 1, T):
        xs = data[start:start + T]
        ys = data[start + 1:start + T + 1]
        xs = xs[:len(ys)]
        result.append((xs, ys))
    return result


for xs, ys in chunks("abcdefgh", 3):
    print(repr(xs), repr(ys))
print(chunks("ab", 5), chunks("a", 5))

with open("tales.txt", encoding="utf-8") as f:
    fable = f.read().strip().split("\n\n")[1].lower()
parts = chunks(fable, 20)
print(len(fable), len(parts), len(parts[-1][0]))
print(all(x[1:] == y[:-1] for x, y in parts))
---tests
stdout:
'abc' 'bcd'
'def' 'efg'
'g' 'h'
[('a', 'b')] []
540 27 19
True
---hint
Начала кусков — `range(0, len(data) − 1, T)`: последнему символу нужен «следующий». Срез `ys` может оказаться короче `xs` в конце — обрежьте `xs` до длины `ys`.
````
