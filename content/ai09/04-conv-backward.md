---
id: ai-conv-backward
title: Обратный проход через свёртку и пулинг
summary: Градиент по ядру — сумма «окно × ошибка»; градиент по входу — ошибка, разнесённая обратно по окнам; максимальный пулинг передаёт градиент только победителю; проверка численно.
---

## Градиент по ядру и по входу

Чтобы обучать свёрточный слой, нужны производные потери по его ядрам `W` (их меняет шаг) и по его входу `x` (их передают предыдущему слою). Пусть `dout` — градиент по выходу слоя, форма `(N, F, H', W')`. Свёртка — это много маленьких скалярных произведений «окно · ядро», поэтому всё следует из урока 7.4:

- **по ядру**: каждое окно входа умножить на градиент в своём месте выхода и сложить по всем местам и примерам — `dW = Σ окно · dout` (в уроке 9.1 так мы учили ядро Собеля);
- **по сдвигу**: `db = Σ dout` по примерам и местам;
- **по входу**: каждый пиксель входа участвовал в нескольких окнах; его градиент — сумма вкладов «вес ядра × dout» от всех этих окон. Удобно идти по 9 позициям ядра `(i, j)` и добавлять сдвинутый на `(i, j)` вклад.

```python
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def conv_forward(x, W, b):
    """Свёртка с отступом 1 (размер сохраняется); x: (N, C, H, W), W: (F, C, 3, 3)."""
    xp = np.pad(x, ((0, 0), (0, 0), (1, 1), (1, 1)))
    windows = sliding_window_view(xp, (3, 3), axis=(2, 3))
    return np.einsum("nchwij,fcij->nfhw", windows, W) + b[None, :, None, None], windows


def conv_backward(dout, windows, W, x_shape):
    dW = np.einsum("nchwij,nfhw->fcij", windows, dout)
    db = dout.sum(axis=(0, 2, 3))
    n, c, h, w = x_shape
    dxp = np.zeros((n, c, h + 2, w + 2))
    for i in range(3):
        for j in range(3):
            dxp[:, :, i:i + h, j:j + w] += np.einsum("nfhw,fc->nchw", dout, W[:, :, i, j])
    return dW, db, dxp[:, :, 1:-1, 1:-1]               # drop the padding


rng = np.random.default_rng(0)
x = rng.normal(size=(2, 2, 5, 5))
W = rng.normal(size=(3, 2, 3, 3))
b = rng.normal(size=3)
target = rng.normal(size=(2, 3, 5, 5))


def loss_of(x, W, b):
    out, _ = conv_forward(x, W, b)
    return 0.5 * ((out - target) ** 2).sum()


out, windows = conv_forward(x, W, b)
dW, db, dx = conv_backward(out - target, windows, W, x.shape)


def numeric(f, value, eps=1e-6):
    grad = np.zeros_like(value)
    for idx in np.ndindex(value.shape):
        old = value[idx]
        value[idx] = old + eps
        plus = f()
        value[idx] = old - eps
        minus = f()
        value[idx] = old
        grad[idx] = (plus - minus) / (2 * eps)
    return grad


for name, analytic, value in (("dW", dW, W), ("db", db, b), ("dx", dx, x)):
    num = numeric(lambda: loss_of(x, W, b), value)
    print(f"{name}: shape {analytic.shape}, matches numeric: {bool(np.allclose(analytic, num, atol=1e-5))}")
```

Все три градиента совпали с численными. Градиент по входу снова оказался свёрткой — ошибки с «перевёрнутым» ядром; именно поэтому в библиотеках обратный проход свёртки так же быстр, как прямой.

## Обратный проход через максимальный пулинг

Максимум из четырёх чисел зависит только от самого большого: чуть сдвиньте остальные — ответ не изменится. Поэтому градиент проходит **только к победителю** окна, остальным трём — ноль. Победителей отмечает маска «значение равно максимуму окна»:

```python
import numpy as np

a = np.array([[[[1.0, 3.0, 2.0, 0.0],
                [4.0, 6.0, 1.0, 1.0],
                [0.0, 2.0, 9.0, 5.0],
                [1.0, 1.0, 7.0, 8.0]]]])                 # (1, 1, 4, 4)
blocks = a.reshape(1, 1, 2, 2, 2, 2)
pooled = blocks.max(axis=(3, 5))
print("pooled:\n", pooled[0, 0])

dpooled = np.array([[[[10.0, 20.0], [30.0, 40.0]]]])     # gradient arriving from the next layer
mask = blocks == pooled[:, :, :, None, :, None]          # True at the winner of every window
da = (mask * dpooled[:, :, :, None, :, None]).reshape(a.shape)
print("gradient after pooling backward:\n", da[0, 0])
```

Градиент 10 ушёл к шестёрке, 20 — к двойке, 30 — к двойке в нижнем левом окне, 40 — к девятке. Если в окне два равных максимума, маска отметит оба; на реальных дробных данных так почти не бывает, а библиотеки в этом случае выбирают один.

Теперь у нас есть все детали свёрточной сети: свёртка, ReLU, пулинг, полносвязный слой, softmax — и обратный проход через каждую. Следующий урок собирает их вместе.

```quiz
? Как посчитать градиент по ядру свёртки?
+ сложить по всем местам и примерам произведения «окно входа × градиент выхода в этом месте»
- умножить ядро на градиент
- взять градиент только в центре картинки
> Одно ядро участвовало во всех местах, поэтому вклады суммируются.

? Почему градиент по пикселю входа — сумма нескольких вкладов?
+ пиксель попадал в несколько окон свёртки
- из-за отступа
- из-за сдвига b
> При ядре 3 × 3 и шаге 1 — до 9 окон.

? Куда идёт градиент при обратном проходе через максимальный пулинг?
+ только к самому большому значению каждого окна
- поровну ко всем четырём
- никуда, у пулинга нет весов
> У пулинга нет весов, но градиент по входу он передаёт.

? Есть ли у максимального пулинга обучаемые параметры?
- да, по одному на окно
+ нет
> Его обратный проход только раздаёт градиент.
```

## Практика

````task
id: ai-ex-9-kernel-grad
title: Градиент по ядру
---
Одноканальная картинка и одно ядро `k × k`, свёртка без отступа, шаг 1. В первой строке ввода — `n k`, затем `n` строк картинки, затем `n − k + 1` строк градиента по выходу `dout`. Посчитайте градиент по ядру `dW[i, j] = Σ x[h + i, w + j] · dout[h, w]` и по сдвигу (сумма `dout`). Напечатайте строки `dW` (целые) и `db D`.
---starter
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

n, k = map(int, input().split())
x = np.array([input().split() for _ in range(n)], dtype=np.int64)
dout = np.array([input().split() for _ in range(n - k + 1)], dtype=np.int64)
---solution
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

n, k = map(int, input().split())
x = np.array([input().split() for _ in range(n)], dtype=np.int64)
dout = np.array([input().split() for _ in range(n - k + 1)], dtype=np.int64)
windows = sliding_window_view(x, (k, k))
dW = np.einsum("hwij,hw->ij", windows, dout)
for row in dW:
    print(*row.tolist())
print("db", int(dout.sum()))
---tests
stdin: 3 2\n1 2 3\n4 5 6\n7 8 9\n1 0\n0 1
stdout:
6 8
12 14
db 2
===
stdin: 4 3\n1 0 0 1\n0 1 1 0\n0 1 1 0\n1 0 0 1\n1 -1\n-1 1
stdout:
2 0 -2
0 0 0
-2 0 2
db 0
---hint
Окна — `sliding_window_view(x, (k, k))`; градиент — `einsum("hwij,hw->ij", windows, dout)`.
````

````task
id: ai-ex-9-pool-backward
title: Назад через пулинг
---
В первой строке ввода — `H W` (чётные), далее `H` строк карты до пулинга (целые, в каждом окне 2 × 2 максимум единственный), затем `H/2` строк градиента после пулинга. Напечатайте результат пулинга (`pooled:` и строки), затем градиент до пулинга (`gradient:` и строки) — всё целыми через пробел.
---starter
import numpy as np

H, W = map(int, input().split())
a = np.array([input().split() for _ in range(H)], dtype=np.int64)
dpooled = np.array([input().split() for _ in range(H // 2)], dtype=np.int64)
---solution
import numpy as np

H, W = map(int, input().split())
a = np.array([input().split() for _ in range(H)], dtype=np.int64)
dpooled = np.array([input().split() for _ in range(H // 2)], dtype=np.int64)
blocks = a.reshape(H // 2, 2, W // 2, 2)
pooled = blocks.max(axis=(1, 3))
mask = blocks == pooled[:, None, :, None]
da = (mask * dpooled[:, None, :, None]).reshape(H, W)
print("pooled:")
for row in pooled:
    print(*row.tolist())
print("gradient:")
for row in da:
    print(*row.tolist())
---tests
stdin: 4 4\n1 3 2 0\n4 6 1 1\n0 2 9 5\n1 1 7 8\n10 20\n30 40
stdout:
pooled:
6 2
2 9
gradient:
0 0 20 0
0 10 0 0
0 30 40 0
0 0 0 0
===
stdin: 2 4\n5 1 0 0\n2 3 0 7\n-1 2
stdout:
pooled:
5 7
gradient:
-1 0 0 0
0 0 0 2
---hint
Маска победителей — `blocks == pooled[:, None, :, None]`; умножьте её на градиент, растянутый так же, и верните форму `(H, W)`.
````
