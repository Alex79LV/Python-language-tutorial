---
id: ai-batchnorm
title: Нормализация по пачке
summary: Batch normalization — привести значения каждого нейрона к среднему 0 и разбросу 1 по пачке; обучаемые γ и β; скользящие средние для предсказания; глубокая сеть с плохими начальными весами учится с нормализацией.
---

## Нормировать внутри сети

В уроке 6.2 признаки стандартизировали перед обучением: вычесть среднее, разделить на разброс. Входы следующих слоёв — это выходы предыдущих, и их масштаб меняется по ходу обучения. **Нормализация по пачке** (*batch normalization*; Иоффе и Сегеди, 2015) стандартизирует значения **внутри** сети, перед активацией, по текущей мини-пачке:

```
μ = среднее по пачке,  σ² = дисперсия по пачке      (для каждого нейрона отдельно)
x̂ = (x − μ) / √(σ² + ε)
y = γ · x̂ + β
```

`γ` и `β` — **обучаемые** параметры (по одному на нейрон): если сети выгоднее другой масштаб или сдвиг, она его выучит. `ε` (около `1e-5`) защищает от деления на ноль.

Вспомним опыт из урока 8.3: сигнал в 10 слоях ReLU затухал при слишком маленьких весах. Добавим нормализацию перед каждой активацией:

```python
import numpy as np

rng = np.random.default_rng(0)
x = rng.normal(size=(500, 100))


def batchnorm(z, eps=1e-5):
    return (z - z.mean(axis=0)) / np.sqrt(z.var(axis=0) + eps)    # gamma = 1, beta = 0


for use_bn in (False, True):
    h, spreads = x, []
    for _ in range(10):
        z = h @ rng.normal(0, 0.01, (100, 100))                     # far too small weights
        h = np.maximum(0, batchnorm(z) if use_bn else z)
        spreads.append(f"{h.std():.2g}")
    print("with batch norm   " if use_bn else "without batch norm", spreads)
```

С нормализацией масштаб весов почти перестаёт важен: каждый слой получает значения среднего 0 и разброса 1, как бы ни были инициализированы веса.

## Обучение и предсказание

При обучении среднее и дисперсия считаются по текущей пачке. При предсказании пачки может не быть (один снимок), а ответ не должен зависеть от соседей по пачке. Поэтому во время обучения копят **скользящие средние** `μ` и `σ²` и при предсказании используют их — как `StandardScaler`, запомнивший статистику обучающей выборки. Поэтому у слоёв с нормализацией, как и у dropout, два режима (`model.train()` и `model.eval()` в PyTorch).

Обратный проход через нормализацию выводится по цепному правилу; итог компактный (`N` — размер пачки):

```
dγ = Σ dy · x̂          dβ = Σ dy
dx̂ = dy · γ
dx = (N·dx̂ − Σ dx̂ − x̂ · Σ(dx̂ · x̂)) / (N · √(σ² + ε))
```

## Глубокая сеть с плохими весами

Сеть для цифр с тремя скрытыми слоями по 64 нейрона. Два опыта по 5 эпох, каждый — с нормализацией и без: начальные веса нарочно слишком малые (разброс 0,05 вместо `√(2/64) ≈ 0,18`) при обычном шаге 0,1, и правильные веса при очень большом шаге 1,0.

Одна тонкость: 1347 обучающих цифр не делятся на пачки по 32 — последняя пачка в эпохе была бы из 3 примеров. Среднее и дисперсия по трём примерам почти случайны и портят и шаг, и скользящие средние, поэтому неполную пачку пропускаем (в PyTorch — `DataLoader(…, drop_last=True)`).

```python
import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

digits = load_digits()
X_train, X_test, y_train, y_test = train_test_split(digits.data / 16, digits.target,
                                                    test_size=0.25, random_state=0, stratify=digits.target)
EPS = 1e-5


def train(use_bn, epochs=5, lr=0.1, sizes=(64, 64, 64, 64, 10), scale=0.05):
    rng = np.random.default_rng(0)
    Ws = [rng.normal(0, scale, (a, b)) for a, b in zip(sizes, sizes[1:])]
    bs = [np.zeros(b) for b in sizes[1:]]
    gammas = [np.ones(b) for b in sizes[1:-1]]
    betas = [np.zeros(b) for b in sizes[1:-1]]
    run_mean = [np.zeros(b) for b in sizes[1:-1]]
    run_var = [np.ones(b) for b in sizes[1:-1]]

    def forward(X, training):
        h, cache = X, []
        for i, (W, b) in enumerate(zip(Ws, bs)):
            z = h @ W + b
            if i == len(Ws) - 1:
                return z, cache
            if use_bn:
                if training:
                    mu, var = z.mean(axis=0), z.var(axis=0)
                    run_mean[i][:] = 0.9 * run_mean[i] + 0.1 * mu
                    run_var[i][:] = 0.9 * run_var[i] + 0.1 * var
                else:
                    mu, var = run_mean[i], run_var[i]
                x_hat = (z - mu) / np.sqrt(var + EPS)
                a = gammas[i] * x_hat + betas[i]
            else:
                x_hat, var, a = None, None, z
            cache.append((h, x_hat, var, a))
            h = np.maximum(0, a)

    for _ in range(epochs):
        order = rng.permutation(len(X_train))
        for start in range(0, len(order) - 31, 32):          # full batches only
            idx = order[start:start + 32]
            z, cache = forward(X_train[idx], training=True)
            p = np.exp(z - z.max(axis=1, keepdims=True))
            p /= p.sum(axis=1, keepdims=True)
            dz = (p - np.eye(10)[y_train[idx]]) / len(idx)
            h_last = np.maximum(0, cache[-1][3])
            grads_W, grads_b = [h_last.T @ dz], [dz.sum(axis=0)]
            dh = dz @ Ws[-1].T
            for i in range(len(cache) - 1, -1, -1):
                h_in, x_hat, var, a = cache[i]
                da = dh * (a > 0)
                if use_bn:
                    n = len(da)
                    dx_hat = da * gammas[i]
                    gammas[i] -= lr * (da * x_hat).sum(axis=0)
                    betas[i] -= lr * da.sum(axis=0)
                    da = (n * dx_hat - dx_hat.sum(axis=0) - x_hat * (dx_hat * x_hat).sum(axis=0)) / (n * np.sqrt(var + EPS))
                grads_W.insert(0, h_in.T @ da)
                grads_b.insert(0, da.sum(axis=0))
                dh = da @ Ws[i].T
            for W, b, gW, gb in zip(Ws, bs, grads_W, grads_b):
                W -= lr * gW
                b -= lr * gb
    z, _ = forward(X_test, training=False)
    return (z.argmax(axis=1) == y_test).mean()


for scale, lr in ((0.05, 0.1), (0.18, 1.0)):
    plain, normed = train(False, lr=lr, scale=scale), train(True, lr=lr, scale=scale)
    print(f"init {scale}, lr {lr}: test accuracy without batch norm {plain:.3f}, with batch norm {normed:.3f}")
```

Без нормализации сеть с малыми весами за 5 эпох научилась плохо: сигнал и градиенты затухали. С нормализацией та же сеть учится не хуже сети с правильными весами. А с огромным шагом 1,0 сеть без нормализации разлетается (точность 10 % — угадывание), с нормализацией — учится. Нормализация позволяет брать больший шаг и меньше зависеть от инициализации; поэтому её (или её родственницу — нормализацию по слою, *layer norm*, в трансформерах) ставят почти во все глубокие сети.

Код вышел длинным — и это хороший повод для части 10: в PyTorch нормализация — одна строка `nn.BatchNorm1d(64)`, а обратный проход строится автоматически.

```quiz
? По каким значениям нормализация по пачке считает среднее и дисперсию при обучении?
+ по значениям каждого нейрона в текущей мини-пачке
- по всем весам сети
- по всей обучающей выборке сразу
> Для каждого нейрона — своё среднее и дисперсия.

? Зачем нужны обучаемые γ и β?
+ чтобы сеть могла выбрать другой масштаб и сдвиг, если стандартный ей невыгоден
- чтобы не делить на ноль
- чтобы ускорить предсказание
> При γ = σ и β = μ нормализация «отменяется» — сеть может и это.

? Что используют вместо статистики пачки при предсказании?
+ скользящие средние μ и σ², накопленные при обучении
- статистику одного входного примера
- нули и единицы
> Ответ не должен зависеть от соседей по пачке.

? Что ещё, кроме нормализации, ведёт себя по-разному при обучении и предсказании?
+ dropout
- ReLU
- softmax
> Отсюда режимы train и eval.
```

## Практика

````task
id: ai-ex-8-bn-forward
title: Нормализация пачки вручную
---
В первой строке ввода — `n d`, далее `n` строк по `d` чисел — значения `d` нейронов на пачке из `n` примеров; затем строка `γ` (`d` чисел) и строка `β` (`d` чисел). Посчитайте нормализацию по пачке с `ε = 1e-5` (дисперсия — `var` с делением на `n`). Напечатайте `mean:` и средние по нейронам, `var:` и дисперсии, затем строки результата (всё с 3 знаками, `+ 0.0`).
---starter
import numpy as np

n, d = map(int, input().split())
z = np.array([input().split() for _ in range(n)], dtype=np.float64)
gamma = np.array(input().split(), dtype=np.float64)
beta = np.array(input().split(), dtype=np.float64)
---solution
import numpy as np

n, d = map(int, input().split())
z = np.array([input().split() for _ in range(n)], dtype=np.float64)
gamma = np.array(input().split(), dtype=np.float64)
beta = np.array(input().split(), dtype=np.float64)
mu, var = z.mean(axis=0), z.var(axis=0)
y = gamma * (z - mu) / np.sqrt(var + 1e-5) + beta
print("mean:", *[round(float(v), 3) + 0.0 for v in mu])
print("var:", *[round(float(v), 3) + 0.0 for v in var])
for row in y:
    print(*[round(float(v), 3) + 0.0 for v in row])
---tests
stdin: 4 2\n1 10\n2 20\n3 30\n4 40\n1 1\n0 0
stdout:
mean: 2.5 25.0
var: 1.25 125.0
-1.342 -1.342
-0.447 -0.447
0.447 0.447
1.342 1.342
===
stdin: 3 1\n5\n5\n8\n2\n1
stdout:
mean: 6.0
var: 2.0
-0.414
-0.414
3.828
---hint
Среднее и дисперсия — по оси 0 (по примерам), отдельно для каждого столбца-нейрона.
````

````task
id: ai-ex-8-running-stats
title: Скользящие средние
---
В первой строке ввода — коэффициент `momentum` (доля старого значения) и число пачек `k`; далее `k` строк — значения одного нейрона в каждой пачке. Начиная с `running_mean = 0`, `running_var = 1`, после каждой пачки обновляйте `running = momentum·running + (1 − momentum)·статистика пачки` (среднее и дисперсия с делением на размер пачки). Печатайте после каждой пачки `batch i: mean M var V running R_M R_V` (4 знака, `+ 0.0`).
---starter
import numpy as np

momentum, k = input().split()
momentum, k = float(momentum), int(k)
running_mean, running_var = 0.0, 1.0
---solution
import numpy as np

momentum, k = input().split()
momentum, k = float(momentum), int(k)
running_mean, running_var = 0.0, 1.0
for i in range(1, k + 1):
    batch = np.array(input().split(), dtype=np.float64)
    m, v = float(batch.mean()), float(batch.var())
    running_mean = momentum * running_mean + (1 - momentum) * m
    running_var = momentum * running_var + (1 - momentum) * v
    print(f"batch {i}: mean {round(m, 4) + 0.0} var {round(v, 4) + 0.0} "
          f"running {round(running_mean, 4) + 0.0} {round(running_var, 4) + 0.0}")
---tests
stdin: 0.9 3\n1 2 3\n2 4 6\n0 0 0
stdout:
batch 1: mean 2.0 var 0.6667 running 0.2 0.9667
batch 2: mean 4.0 var 2.6667 running 0.58 1.1367
batch 3: mean 0.0 var 0.0 running 0.522 1.023
===
stdin: 0.5 2\n10 10\n-2 2
stdout:
batch 1: mean 10.0 var 0.0 running 5.0 0.5
batch 2: mean 0.0 var 4.0 running 2.5 2.25
---hint
В PyTorch коэффициент называется наоборот: `momentum=0.1` — доля **нового** значения.
````
