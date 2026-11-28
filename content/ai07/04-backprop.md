---
id: ai-backprop
title: Обратное распространение ошибки
summary: Цепное правило на графе вычислений; обратный проход двухслойной сети с ReLU и softmax по формулам; проверка градиентов численно.
---

## Цепное правило

Обучение — это градиентный спуск (урок 2.5): каждый вес сдвигается против производной потери по нему. Весов тысячи, и для каждого нужна производная. Численно, сдвигая каждый вес по очереди, — слишком долго: на каждый вес по два прохода сети. **Обратное распространение ошибки** (*backpropagation*; Румельхарт, Хинтон и Уильямс, 1986) находит все производные за **один** обратный проход.

Основа — **цепное правило**: если `L` зависит от `a`, а `a` — от `w`, то `∂L/∂w = ∂L/∂a · ∂a/∂w`. Сеть — цепочка простых шагов; производные шагов перемножаются, двигаясь от потери назад к весам. Маленький пример — один нейрон с сигмоидой и квадратом ошибки:

```python
import numpy as np

x, w, b, y = 2.0, 0.5, -0.3, 1.0
# forward: remember every intermediate value
z = w * x + b
a = 1 / (1 + np.exp(-z))
L = (a - y) ** 2
# backward: multiply the local derivatives from the end
dL_da = 2 * (a - y)
da_dz = a * (1 - a)
dL_dz = dL_da * da_dz
dL_dw = dL_dz * x          # dz/dw = x
dL_db = dL_dz * 1          # dz/db = 1
print(f"z = {z:.3f}, a = {a:.4f}, L = {L:.4f}")
print(f"dL/dw = {dL_dw:.4f}, dL/db = {dL_db:.4f}")

eps = 1e-6
numeric = ((1 / (1 + np.exp(-((w + eps) * x + b))) - y) ** 2 - L) / eps
print(f"numeric dL/dw = {numeric:.4f}")
```

Прямой проход запоминает промежуточные значения (`z`, `a`) — они нужны обратному. Поэтому обучение тратит больше памяти, чем предсказание.

## Обратный проход двухслойной сети

Сеть: `h = ReLU(x @ W1 + b1)`, `z = h @ W2 + b2`, softmax и кросс-энтропия, средняя по пачке из `n` примеров. Идём назад, слой за слоем:

| Шаг назад | Формула | Почему |
|---|---|---|
| выход | `dz = (p − Y) / n` | урок 7.3; делим на `n`, потому что потеря средняя |
| веса слоя 2 | `dW2 = hᵀ @ dz`, `db2 = dz.sum(axis=0)` | `z` линейно зависит от `W2` с множителем `h` |
| скрытый слой | `dh = dz @ W2ᵀ` | ошибка «раздаётся» назад по тем же весам |
| ReLU | `dh[h_pre ≤ 0] = 0` | производная ReLU — 0 или 1 |
| веса слоя 1 | `dW1 = xᵀ @ dh`, `db1 = dh.sum(axis=0)` | как для слоя 2 |

Проверка форм помогает не ошибиться: градиент `dW` всегда той же формы, что и сама `W`.

```python
import numpy as np

rng = np.random.default_rng(0)
n, d, H, K = 6, 4, 5, 3
X = rng.normal(size=(n, d))
labels = np.array([0, 2, 1, 2, 0, 1])
Y = np.eye(K)[labels]
params = {"W1": rng.normal(0, 0.5, (d, H)), "b1": np.zeros(H),
          "W2": rng.normal(0, 0.5, (H, K)), "b2": np.zeros(K)}


def forward_backward(params):
    W1, b1, W2, b2 = params["W1"], params["b1"], params["W2"], params["b2"]
    h_pre = X @ W1 + b1
    h = np.maximum(0, h_pre)
    z = h @ W2 + b2
    p = np.exp(z - z.max(axis=1, keepdims=True))
    p /= p.sum(axis=1, keepdims=True)
    loss = -np.log(p[np.arange(n), labels]).mean()
    dz = (p - Y) / n
    grads = {"W2": h.T @ dz, "b2": dz.sum(axis=0)}
    dh = dz @ W2.T
    dh[h_pre <= 0] = 0
    grads["W1"] = X.T @ dh
    grads["b1"] = dh.sum(axis=0)
    return loss, grads


loss, grads = forward_backward(params)
print("loss:", round(float(loss), 4))
for name in params:
    print(f"{name}: shape {params[name].shape}, gradient shape {grads[name].shape}")
```

## Проверка градиентов

Ошибку в обратном проходе легко сделать и трудно заметить: сеть всё равно как-то учится, только хуже. Поэтому формулы сверяют с численными производными на маленькой сети — **gradient check**. Мерой берут относительную разницу; около `1e-7` и меньше — формулы верны.

```python
import numpy as np

rng = np.random.default_rng(0)
n, d, H, K = 6, 4, 5, 3
X = rng.normal(size=(n, d))
labels = np.array([0, 2, 1, 2, 0, 1])
Y = np.eye(K)[labels]
params = {"W1": rng.normal(0, 0.5, (d, H)), "b1": np.zeros(H),
          "W2": rng.normal(0, 0.5, (H, K)), "b2": np.zeros(K)}


def forward_backward(params):
    W1, b1, W2, b2 = params["W1"], params["b1"], params["W2"], params["b2"]
    h_pre = X @ W1 + b1
    h = np.maximum(0, h_pre)
    z = h @ W2 + b2
    p = np.exp(z - z.max(axis=1, keepdims=True))
    p /= p.sum(axis=1, keepdims=True)
    loss = -np.log(p[np.arange(n), labels]).mean()
    dz = (p - Y) / n
    grads = {"W2": h.T @ dz, "b2": dz.sum(axis=0)}
    dh = dz @ W2.T
    dh[h_pre <= 0] = 0
    grads["W1"] = X.T @ dh
    grads["b1"] = dh.sum(axis=0)
    return loss, grads


_, grads = forward_backward(params)
eps = 1e-5
for name, value in params.items():
    numeric = np.zeros_like(value)
    for i in np.ndindex(value.shape):
        old = value[i]
        value[i] = old + eps
        plus, _ = forward_backward(params)
        value[i] = old - eps
        minus, _ = forward_backward(params)
        value[i] = old
        numeric[i] = (plus - minus) / (2 * eps)
    diff = np.abs(numeric - grads[name]).max() / max(1e-12, np.abs(numeric).max() + np.abs(grads[name]).max())
    print(f"{name}: relative difference {'below 1e-7' if diff < 1e-7 else diff}")
```

Все четыре градиента совпали с численными. Численный способ сделал по два прохода на каждый из 43 параметров; обратное распространение — один проход на все. В сети с миллионом весов это разница между секундой и неделей.

```quiz
? Чем обратное распространение лучше численных производных?
+ находит производные по всем весам за один обратный проход
- оно точнее до последнего знака
- ему не нужен прямой проход
> Численно — по два прохода на каждый вес.

? Какой формы градиент `dW` для матрицы весов `W` формы 64 × 32?
+ 64 × 32
- 32 × 64
- 64
> Градиент по параметру всегда той же формы, что параметр.

? Что делает ReLU с градиентом при обратном проходе?
+ пропускает его там, где вход ReLU был положительным, и обнуляет там, где не был
- умножает на 2
- ничего
> Производная ReLU — 1 при z > 0 и 0 при z < 0.

? Зачем нужна проверка градиентов?
+ найти ошибку в формулах обратного прохода, сравнив их с численными производными
- ускорить обучение
- выбрать скорость обучения
> Ошибка в градиентах не роняет программу, но портит обучение.
```

## Практика

````task
id: ai-ex-7-neuron-grad
title: Градиент одного нейрона
---
Один нейрон с сигмоидой и квадратом ошибки: `a = σ(w·x + b)`, `L = (a − y)²`. В первой строке ввода — веса `w` и последним числом `b`; во второй — вход `x` (той же длины, что `w`) и последним числом ответ `y`. Посчитайте обратным проходом градиенты по каждому весу и по сдвигу. Напечатайте `loss L`, затем `dw` и градиенты весов через пробел, затем `db` и градиент сдвига — всё с 4 знаками, с `+ 0.0`.
---starter
import numpy as np

*w, b = map(float, input().split())
*x, y = map(float, input().split())
w, x = np.array(w), np.array(x)
---solution
import numpy as np

*w, b = map(float, input().split())
*x, y = map(float, input().split())
w, x = np.array(w), np.array(x)
a = 1 / (1 + np.exp(-(w @ x + b)))
loss = (a - y) ** 2
dz = 2 * (a - y) * a * (1 - a)
print("loss", round(float(loss), 4) + 0.0)
print("dw", *[round(float(v), 4) + 0.0 for v in dz * x])
print("db", round(float(dz), 4) + 0.0)
---tests
stdin: 0.5 -0.3\n2 1
stdout:
loss 0.1101
dw -0.2943
db -0.1471
===
stdin: 1 -1 0.5 0\n1 2 -1 0
stdout:
loss 0.0333
dw 0.0544 0.1088 -0.0544
db 0.0544
---hint
`dz = 2(a − y) · a(1 − a)`; градиент веса — `dz · x`, сдвига — `dz`.
````

````task
id: ai-ex-7-relu-backward
title: Назад через ReLU
---
Обратный проход через скрытый слой. В первой строке ввода — `n H K`; далее `n` строк по `H` чисел — значения **до** ReLU (`h_pre`); затем `H` строк по `K` чисел — матрица `W2`; затем `n` строк по `K` чисел — градиент `dz` выхода. Посчитайте `dW2 = hᵀ @ dz` (где `h = ReLU(h_pre)`) и `dh_pre = (dz @ W2ᵀ)`, обнулённый там, где `h_pre ≤ 0`. Напечатайте `dW2:` и её строки, затем `dh_pre:` и его строки (числа через пробел, 2 знака, `+ 0.0`).
---starter
import numpy as np

n, H, K = map(int, input().split())
h_pre = np.array([input().split() for _ in range(n)], dtype=np.float64)
W2 = np.array([input().split() for _ in range(H)], dtype=np.float64)
dz = np.array([input().split() for _ in range(n)], dtype=np.float64)
---solution
import numpy as np

n, H, K = map(int, input().split())
h_pre = np.array([input().split() for _ in range(n)], dtype=np.float64)
W2 = np.array([input().split() for _ in range(H)], dtype=np.float64)
dz = np.array([input().split() for _ in range(n)], dtype=np.float64)
h = np.maximum(0, h_pre)
dW2 = h.T @ dz
dh = dz @ W2.T
dh[h_pre <= 0] = 0
print("dW2:")
for row in dW2:
    print(*[round(float(v), 2) + 0.0 for v in row])
print("dh_pre:")
for row in dh:
    print(*[round(float(v), 2) + 0.0 for v in row])
---tests
stdin: 2 2 2\n1 -1\n0.5 2\n1 0\n0 1\n0.1 -0.1\n-0.2 0.3
stdout:
dW2:
0.0 0.05
-0.4 0.6
dh_pre:
0.1 0.0
-0.2 0.3
===
stdin: 1 3 1\n-1 0 2\n0.5\n1\n-1\n1
stdout:
dW2:
0.0
0.0
2.0
dh_pre:
0.0 0.0 -1.0
---hint
Формы: `h` — `n × H`, `dz` — `n × K`, значит `dW2 = h.T @ dz` — `H × K`, как `W2`.
````
