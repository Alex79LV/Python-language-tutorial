---
id: ai-conv-layer
title: Свёртка как слой сети
summary: Почему полносвязный слой плох для картинок; свёрточный слой — ядро, которое учится; ядро Собеля, выученное градиентным спуском; размер выхода, отступ и шаг.
---

## Картинки и полносвязный слой

В уроке 7.6 картинку 8 × 8 разворачивали в 64 числа, и каждый нейрон смотрел на все пиксели сразу. Для картинок это расточительно и неудобно:

- **Много весов.** Снимок 224 × 224 × 3 — это 150 тысяч входов; слой из 1000 нейронов — 150 миллионов весов.
- **Нет «соседства».** Сеть не знает, что пиксели рядом связаны: перемешайте пиксели всех снимков одинаково — полносвязной сети всё равно.
- **Нет повторного использования.** Детектор «уголка» в левом верхнем углу ничего не знает о таком же уголке справа — его надо выучивать заново для каждого места.

В уроке 3.4 мы уже видели инструмент, у которого этих недостатков нет: **свёртку**. Маленькое ядро 3 × 3 скользит по снимку, смотрит только на соседей и в каждом месте использует **одни и те же** 9 чисел. Свёрточный слой сети — это свёртка, ядро которой не задаёт человек, а **подбирает обучение**.

## Ядро можно выучить

Проверим, что ядро учится градиентным спуском. Возьмём снимок, свернём его с ядром Собеля из урока 3.6 — это будет «правильный ответ». Затем начнём с нулевого ядра и будем подбирать его так, чтобы свёртка давала тот же ответ:

```python
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

rng = np.random.default_rng(0)
image = rng.random((20, 20))
sobel_x = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=np.float64)

windows = sliding_window_view(image, (3, 3))             # (18, 18, 3, 3): every 3x3 window
target = np.einsum("hwij,ij->hw", windows, sobel_x)      # what the hidden kernel produces

kernel = np.zeros((3, 3))
for step in range(1, 301):
    out = np.einsum("hwij,ij->hw", windows, kernel)
    error = out - target
    grad = np.einsum("hwij,hw->ij", windows, 2 * error) / error.size   # d(mean squared error)/d(kernel)
    kernel -= 0.3 * grad
    if step in (1, 10, 100, 300):
        print(f"step {step:3}: loss {np.mean(error ** 2):.6f}")
print(kernel.round(2) + 0.0)            # + 0.0 turns -0. into 0.
```

Ядро восстановилось: градиент по ядру — сумма по всем окнам «окно × ошибка в этом месте». Каждый вес ядра получает вклад от **всех** положений — это и есть совместное использование весов (*weight sharing*). В настоящей сети ядро подбирается не под готовый ответ, а под общую потерю всей сети, и получаются не известные нам фильтры, а те, что полезны для задачи.

Шаг 0,3 выбран не случайно: при шаге 0,5 и больше этот спуск разлетается — ошибка растёт до огромных чисел (урок 2.5). Попробуйте изменить шаг и посмотреть.

## Размер выхода: отступ и шаг

Свёртка ядром `k × k` по картинке `n × n` даёт `n − k + 1` значений по каждой стороне: ядро должно целиком помещаться. Два параметра меняют это:

- **отступ** (*padding*) `p` — дополнить картинку `p` рядами нулей по краям; при `p = (k − 1) / 2` («same») выход того же размера, что вход;
- **шаг** (*stride*) `s` — сдвигать ядро не на 1, а на `s` пикселей; выход уменьшается примерно в `s` раз.

`выход = (n + 2p − k) / s + 1` (деление нацело вниз).

```python
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def conv2d(image, kernel, pad=0, stride=1):
    padded = np.pad(image, pad)
    windows = sliding_window_view(padded, kernel.shape)[::stride, ::stride]
    return np.einsum("hwij,ij->hw", windows, kernel)


image = np.arange(36, dtype=np.float64).reshape(6, 6)
kernel = np.ones((3, 3)) / 9
for pad, stride in ((0, 1), (1, 1), (1, 2), (0, 3)):
    out = conv2d(image, kernel, pad, stride)
    formula = (6 + 2 * pad - 3) // stride + 1
    print(f"pad {pad}, stride {stride}: output {out.shape}, formula {formula}")
print(conv2d(image, kernel, pad=1, stride=2).round(2))
```

Срез `[::stride, ::stride]` берёт каждое `s`-е окно. Шаг 2 — простой способ уменьшить карту вдвое; другой способ — пулинг (урок 9.3).

```quiz
? Почему полносвязный слой плох для больших картинок?
+ у него огромное число весов, и он не использует то, что соседние пиксели связаны
- он не умеет работать с дробными числами
- он не дифференцируем
> Свёрточный слой смотрит на соседей и повторно использует одно ядро.

? Что значит «совместное использование весов» в свёртке?
+ одно и то же ядро применяется во всех местах картинки
- все ядра одинаковые
- веса делятся между слоями
> Поэтому детектор уголка один на всю картинку.

? Какого размера выход свёртки ядром 3 × 3 по картинке 32 × 32 без отступа с шагом 1?
= 30
> 32 − 3 + 1.

? Какой отступ сохраняет размер при ядре 5 × 5 и шаге 1?
= 2
> (k − 1) / 2.
```

## Практика

````task
id: ai-ex-9-out-size
title: Размер выхода
---
В первой строке ввода — размер картинки `n` и число слоёв `m`. Далее `m` строк `k p s` — свёрточные слои по порядку (ядро, отступ, шаг). Пропустите размер через все слои по формуле `(n + 2p − k) // s + 1` и печатайте после каждого `k×k pad p stride s: n_out`. Если размер станет меньше 1, напечатайте `too small` и остановитесь.
---starter
n, m = map(int, input().split())
---solution
n, m = map(int, input().split())
for _ in range(m):
    k, p, s = map(int, input().split())
    n = (n + 2 * p - k) // s + 1
    if n < 1:
        print("too small")
        break
    print(f"{k}x{k} pad {p} stride {s}: {n}")
---tests
stdin: 32 4\n3 1 1\n3 1 2\n5 0 1\n3 0 2
stdout:
3x3 pad 1 stride 1: 32
3x3 pad 1 stride 2: 16
5x5 pad 0 stride 1: 12
3x3 pad 0 stride 2: 5
===
stdin: 8 2\n5 0 1\n5 0 1
stdout:
5x5 pad 0 stride 1: 4
too small
---hint
Деление нацело `//` отбрасывает остаток: окно, не поместившееся целиком, не считается.
````

````task
id: ai-ex-9-conv-small
title: Свёртка с отступом и шагом
---
В первой строке ввода — `n k pad stride`, далее `n` строк картинки (`n` целых чисел), затем `k` строк ядра. Посчитайте свёртку (без переворота ядра, как в уроке) с отступом нулями и шагом и напечатайте результат строками целых чисел через пробел. Последней строкой — `shape h w`.
---starter
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

n, k, pad, stride = map(int, input().split())
image = np.array([input().split() for _ in range(n)], dtype=np.int64)
kernel = np.array([input().split() for _ in range(k)], dtype=np.int64)
---solution
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

n, k, pad, stride = map(int, input().split())
image = np.array([input().split() for _ in range(n)], dtype=np.int64)
kernel = np.array([input().split() for _ in range(k)], dtype=np.int64)
padded = np.pad(image, pad)
windows = sliding_window_view(padded, (k, k))[::stride, ::stride]
out = np.einsum("hwij,ij->hw", windows, kernel)
for row in out:
    print(*row.tolist())
print("shape", *out.shape)
---tests
stdin: 4 3 0 1\n1 2 3 4\n5 6 7 8\n9 10 11 12\n13 14 15 16\n1 0 -1\n1 0 -1\n1 0 -1
stdout:
-6 -6
-6 -6
shape 2 2
===
stdin: 3 2 1 2\n1 1 1\n1 1 1\n1 1 1\n1 1\n1 1
stdout:
1 2
2 4
shape 2 2
---hint
`np.pad(image, pad)` добавляет `pad` нулей со всех сторон; окна — `sliding_window_view(padded, (k, k))`, каждое `stride`-е — срез `[::stride, ::stride]`.
````
