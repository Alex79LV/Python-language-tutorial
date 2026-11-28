---
id: ai-layers
title: Слои и функции активации
summary: Многослойная сеть и прямой проход; формы матриц; зачем нелинейность — два линейных слоя равны одному; сигмоида, tanh, ReLU; XOR сетью из двух слоёв.
---

## Сеть из слоёв

В уроке 2.3 слой нейронов был умножением на матрицу: `z = x @ W + b`. **Многослойная сеть** (*multilayer perceptron, MLP*) ставит слои друг за другом: выход одного — вход следующего, а между ними — **функция активации** `f`:

```
x  →  h = f(x @ W1 + b1)  →  out = h @ W2 + b2
```

Слои между входом и выходом называют **скрытыми**: их значения не видны в данных, сеть сама решает, что в них считать. Пусть на входе 4 признака, в скрытом слое 3 нейрона, на выходе 2 числа. Тогда `W1` — `4 × 3`, `b1` — 3 числа, `W2` — `3 × 2`, `b2` — 2. Сразу для пачки из `n` примеров `x` — таблица `n × 4`, и все `n` примеров проходят одним умножением матриц:

```python
import numpy as np

rng = np.random.default_rng(0)
x = rng.normal(size=(5, 4))                    # 5 examples, 4 features
W1, b1 = rng.normal(size=(4, 3)), np.zeros(3)  # layer 1: 4 -> 3
W2, b2 = rng.normal(size=(3, 2)), np.zeros(2)  # layer 2: 3 -> 2

h = np.maximum(0, x @ W1 + b1)                 # hidden layer with ReLU
out = h @ W2 + b2
print("x", x.shape, "-> h", h.shape, "-> out", out.shape)
print("parameters:", W1.size + b1.size + W2.size + b2.size)
print(out.round(3))
```

Число параметров сети — все веса и сдвиги. У сетей для распознавания изображений их миллионы, у больших языковых моделей — миллиарды, но устроены они из тех же умножений матриц.

## Зачем нелинейность

Почему между слоями обязательно `f`? Без неё два слоя схлопываются в один: `(x @ W1) @ W2 = x @ (W1 @ W2)` — снова одна матрица, снова одна прямая (плоскость), и XOR по-прежнему не решить. Проверим:

```python
import numpy as np

rng = np.random.default_rng(1)
x = rng.normal(size=(3, 4))
W1, W2 = rng.normal(size=(4, 5)), rng.normal(size=(5, 2))
two_layers = (x @ W1) @ W2
one_layer = x @ (W1 @ W2)
print("same result:", bool(np.allclose(two_layers, one_layer)))
print("with ReLU between them:", bool(np.allclose(np.maximum(0, x @ W1) @ W2, one_layer)))
```

Нелинейная активация «сгибает» пространство, и следующий слой может провести прямую там, где раньше её провести было нельзя.

## Функции активации

| Функция | Формула | Значения | Производная | Где |
|---|---|---|---|---|
| сигмоида | `1 / (1 + e^−z)` | 0 … 1 | `σ(1 − σ)` | выход «да/нет» |
| tanh | `(e^z − e^−z) / (e^z + e^−z)` | −1 … 1 | `1 − tanh²` | старые скрытые слои |
| **ReLU** | `max(0, z)` | 0 … ∞ | 0 при `z < 0`, 1 при `z > 0` | скрытые слои сейчас |

У сигмоиды и tanh вдали от нуля производная почти 0 — в глубокой сети малые множители перемножаются, и первые слои почти не учатся (**затухание градиента**). ReLU этим не страдает и считается быстрее всех, поэтому с 2010-х годов это стандарт для скрытых слоёв.

```python
import numpy as np
import matplotlib.pyplot as plt

z = np.linspace(-4, 4, 200)
fig, axes = plt.subplots(1, 3, figsize=(12, 2.8), sharey=True)
for ax, name, f in zip(axes, ("sigmoid", "tanh", "ReLU"),
                       (1 / (1 + np.exp(-z)), np.tanh(z), np.maximum(0, z))):
    ax.plot(z, f, color="tab:red")
    ax.axhline(0, color="gray", linewidth=0.5)
    ax.axvline(0, color="gray", linewidth=0.5)
    ax.set_ylim(-1.2, 2.2)
    ax.set_title(name)
plt.show()
```

## XOR двумя слоями

Подберём веса руками. Скрытый нейрон `a` считает «хотя бы одна единица» (ИЛИ), нейрон `c` — «обе единицы» (И). Выход — «ИЛИ, но не И»:

```python
import numpy as np

X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=np.float64)
W1 = np.array([[1.0, 1.0],
               [1.0, 1.0]])
b1 = np.array([0.0, -1.0])          # neuron a: x1 + x2;  neuron c: x1 + x2 - 1
W2 = np.array([[1.0], [-2.0]])      # output: a - 2c

h = np.maximum(0, X @ W1 + b1)
out = h @ W2
for x, hidden, o in zip(X, h, out):
    print(x.astype(np.int64), "-> hidden", hidden, "-> out", o)
```

Скрытый слой перевёл четыре точки в новые координаты: `(0, 1)` и `(1, 0)` обе попали в `(1, 0)`, а `(0, 0)` и `(1, 1)` — в `(0, 0)` и `(2, 1)`. В новых координатах классы разделяются прямой. Это и есть главная мысль глубокого обучения: скрытые слои **сами строят признаки**, в которых задача становится простой. Подбирать веса руками для настоящих задач невозможно — их находит обучение (уроки 7.4–7.5).

```quiz
? Какой формы матрица весов слоя с 64 входами и 32 нейронами (для записи `x @ W`)?
+ 64 × 32
- 32 × 64
- 64 × 64
> Строки — входы, столбцы — нейроны слоя.

? Что получится из двух линейных слоёв без функции активации?
+ один линейный слой с матрицей W1 @ W2
- более сильная сеть
- сеть, решающая XOR
> Умножение матриц ассоциативно.

? Почему в скрытых слоях обычно берут ReLU, а не сигмоиду?
+ у сигмоиды вдали от нуля производная почти 0, и глубокие сети плохо учатся
- ReLU всегда даёт вероятности
- сигмоида не дифференцируема
> Это называется затуханием градиента.

? Сколько параметров у слоя 3 → 2 со сдвигами?
= 8
> 3·2 веса и 2 сдвига.
```

## Практика

````task
id: ai-ex-7-forward
title: Прямой проход
---
Сеть `2 → H → 1`: скрытый слой с ReLU, выход без активации. В первой строке ввода — `H`, далее `2` строки по `H` чисел (матрица `W1`), строка `b1` (`H` чисел), строка `W2` (`H` чисел, столбец выходного нейрона) и число `b2`. Затем `n` и `n` строк входов `x1 x2`. Для каждого входа напечатайте скрытые значения через пробел, `->` и выход (всё с 2 знаками, прибавьте `0.0`, чтобы не было `-0.0`). Последней строкой — `parameters P`.
---starter
import numpy as np

H = int(input())
W1 = np.array([input().split() for _ in range(2)], dtype=np.float64)
b1 = np.array(input().split(), dtype=np.float64)
W2 = np.array(input().split(), dtype=np.float64).reshape(H, 1)
b2 = float(input())
n = int(input())
---solution
import numpy as np

H = int(input())
W1 = np.array([input().split() for _ in range(2)], dtype=np.float64)
b1 = np.array(input().split(), dtype=np.float64)
W2 = np.array(input().split(), dtype=np.float64).reshape(H, 1)
b2 = float(input())
n = int(input())
X = np.array([input().split() for _ in range(n)], dtype=np.float64)
h = np.maximum(0, X @ W1 + b1)
out = h @ W2 + b2
for hidden, o in zip(h, out):
    print(*[round(float(v), 2) + 0.0 for v in hidden], "->", round(float(o[0]), 2) + 0.0)
print("parameters", W1.size + b1.size + W2.size + 1)
---tests
stdin: 2\n1 1\n1 1\n0 -1\n1 -2\n0\n4\n0 0\n0 1\n1 0\n1 1
stdout:
0.0 0.0 -> 0.0
1.0 0.0 -> 1.0
1.0 0.0 -> 1.0
2.0 1.0 -> 0.0
parameters 9
===
stdin: 3\n0.5 -1 2\n1 0.5 -1\n0 0.1 -0.5\n1 -1 0.5\n0.2\n2\n1 2\n-1 0.5
stdout:
2.5 0.1 0.0 -> 2.6
0.0 1.35 0.0 -> -1.15
parameters 13
---hint
Пачка входов `X` — таблица `n × 2`; скрытый слой — `np.maximum(0, X @ W1 + b1)`.
````

````task
id: ai-ex-7-activations
title: Активации и их наклон
---
В первой строке ввода — имя активации: `sigmoid`, `tanh` или `relu`; во второй — значения `z` через пробел. Напечатайте две строки: `f:` и значения функции, `df:` и значения её производной (для ReLU в нуле производная — 0), всё с 3 знаками; прибавьте `0.0`, чтобы не было `-0.0`.
---starter
import numpy as np

name = input().strip()
z = np.array(input().split(), dtype=np.float64)
---solution
import numpy as np

name = input().strip()
z = np.array(input().split(), dtype=np.float64)
if name == "sigmoid":
    f = 1 / (1 + np.exp(-z))
    df = f * (1 - f)
elif name == "tanh":
    f = np.tanh(z)
    df = 1 - f ** 2
else:
    f = np.maximum(0, z)
    df = (z > 0).astype(np.float64)
print("f:", *[round(float(v), 3) + 0.0 for v in f])
print("df:", *[round(float(v), 3) + 0.0 for v in df])
---tests
stdin: sigmoid\n-2 0 2
stdout:
f: 0.119 0.5 0.881
df: 0.105 0.25 0.105
===
stdin: tanh\n-1 0 0.5 3
stdout:
f: -0.762 0.0 0.462 0.995
df: 0.42 1.0 0.786 0.01
===
stdin: relu\n-1.5 0 2
stdout:
f: 0.0 0.0 2.0
df: 0.0 0.0 1.0
---hint
Производные удобно выражать через уже посчитанное значение функции: `σ(1 − σ)`, `1 − tanh²`.
````
