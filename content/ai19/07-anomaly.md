---
id: ai-ind-anomaly
title: Дефекты без примеров брака — автоэнкодер
summary: Когда эталон бесполезен — рисунок поверхности каждый раз другой; научиться норме по одним годным деталям; сжать и восстановить — сначала линейно (PCA), потом автоэнкодером на NumPy; карта ошибки восстановления и порог по отдельным годным образцам; что выбрать и где метод обманывает.
---

## Эталон не помог

В уроке [Поиск дефектов](#/l/ai-ind-defects) детали были одинаковыми, и хватало сравнения с эталоном. Теперь проверяем **ткань**. Рисунок переплетения у всех кусков один, но камера каждый раз видит его с другим сдвигом — двух одинаковых снимков не бывает.

Снимки 16 × 16 нарисуем сами: `cloth(n, rng)` даёт `n` годных кусков, `spoil` портит их по очереди тремя способами — тёмное пятно, светлая царапина, выпавшая нить. Сравним каждый с эталоном — средним по многим годным:

```python
import numpy as np
import matplotlib.pyplot as plt

SIZE = 16


def cloth(n, rng):
    """n good pieces: the same weave, but a random shift, brightness and noise."""
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    shift_x, shift_y = rng.uniform(0, 8, (2, n, 1, 1))
    bright = rng.uniform(0.85, 1.15, (n, 1, 1))
    threads = np.maximum(np.cos(2 * np.pi * (x + shift_x) / 8), np.cos(2 * np.pi * (y + shift_y) / 8))
    return (0.4 + 0.3 * threads) * bright + rng.normal(0, 0.03, (n, SIZE, SIZE))


def spoil(pieces, rng):
    """Add a defect to every piece: a dark spot, a bright scratch, a missing thread - in turn."""
    out = pieces.copy()
    for i, piece in enumerate(out):
        r, c = rng.integers(3, 12, 2)
        if i % 3 == 0:
            piece[r - 1:r + 2, c - 1:c + 2] -= 0.3
        elif i % 3 == 1:
            for step in range(9):
                piece[min(15, r - 3 + step), min(15, c - 3 + step // 2)] += 0.3
        else:
            piece[:, c] = piece.mean() * 0.75
    return out


rng = np.random.default_rng(0)
golden = cloth(800, rng).mean(axis=0)
good = cloth(300, rng)
bad = spoil(cloth(300, rng), rng)

for name, pieces in (("good", good), ("bad", bad)):
    difference = np.sqrt(((pieces - golden) ** 2).mean(axis=(1, 2)))
    print(f"{name:4} pieces differ from the golden one by {difference.min():.2f} ... {difference.max():.2f}, "
          f"mean {difference.mean():.2f}")

fig, axes = plt.subplots(1, 7, figsize=(10, 1.8))
pictures = [golden, good[0], good[1], good[2], bad[0], bad[1], bad[2]]
for ax, image, title in zip(axes, pictures, ["golden", "good", "good", "good", "spot", "scratch", "no thread"]):
    ax.imshow(image, cmap="gray", vmin=0, vmax=1)
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

Годные и бракованные отличаются от эталона **одинаково**: сдвиг рисунка меняет снимок сильнее любого дефекта. А «средняя ткань» — просто серое поле.

Можно обучить классификатор «годный — брак» (часть 9), но ему нужны сотни снимков **каждого** вида брака. На хорошем производстве их нет, и завтра появится дефект, которого никто не видел. Зато годных деталей сколько угодно. Научимся по ним одним.

## Сжать и восстановить

Идея: пусть модель перескажет снимок **несколькими числами**, а потом по ним его нарисует. Учим её только на годных. Норму она научится пересказывать хорошо, а для дефекта у неё «нет слов»: на рисунке он пропадёт. Значит, **ошибка восстановления** и покажет дефект.

Самый простой такой пересказ — линейный: найти несколько главных направлений, в которых меняются годные снимки, и оставить только координаты вдоль них. Это **метод главных компонент** (*PCA*); направления даёт SVD, как в уроке [Векторы слов](#/l/ai-text-embeddings).

Порог выбираем по **отдельным** годным снимкам, которых модель не видела: 99 % из них должны пройти.

```python
import numpy as np

SIZE = 16


def cloth(n, rng):
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    shift_x, shift_y = rng.uniform(0, 8, (2, n, 1, 1))
    bright = rng.uniform(0.85, 1.15, (n, 1, 1))
    threads = np.maximum(np.cos(2 * np.pi * (x + shift_x) / 8), np.cos(2 * np.pi * (y + shift_y) / 8))
    return (0.4 + 0.3 * threads) * bright + rng.normal(0, 0.03, (n, SIZE, SIZE))


def spoil(pieces, rng):
    out = pieces.copy()
    for i, piece in enumerate(out):
        r, c = rng.integers(3, 12, 2)
        if i % 3 == 0:
            piece[r - 1:r + 2, c - 1:c + 2] -= 0.3
        elif i % 3 == 1:
            for step in range(9):
                piece[min(15, r - 3 + step), min(15, c - 3 + step // 2)] += 0.3
        else:
            piece[:, c] = piece.mean() * 0.75
    return out


def worst_place(pieces, restored):
    """The largest mean squared error in a 3 x 3 window - one number per piece."""
    error = (pieces - restored).reshape(-1, SIZE, SIZE) ** 2
    windows = np.lib.stride_tricks.sliding_window_view(error, (3, 3), axis=(1, 2))
    return windows.mean(axis=(3, 4)).max(axis=(1, 2))


rng = np.random.default_rng(0)
train, check, good = (cloth(n, rng).reshape(n, -1) for n in (800, 300, 300))
bad = spoil(cloth(300, rng), rng).reshape(300, -1)

mean = train.mean(axis=0)
directions = np.linalg.svd(train - mean, full_matrices=False)[2]

print("numbers kept  defects found  false alarms")
for k in (0, 4, 8, 12, 250):
    keep = directions[:k]

    def restore(x):
        return (x - mean) @ keep.T @ keep + mean

    limit = np.quantile(worst_place(check, restore(check)), 0.99)
    found = (worst_place(bad, restore(bad)) > limit).mean()
    alarms = (worst_place(good, restore(good)) > limit).mean()
    print(f"{k:12} {found:14.0%} {alarms:13.1%}")
```

Ноль чисел — это и есть сравнение с эталоном. Чем больше чисел, тем лучше модель знает норму, — и на двенадцати находит всё. Но в последней строке их 250 из 256, и половина дефектов снова пропала: такой пересказ слишком подробен, он сохраняет **и дефект**. Место, где модель вынуждена быть краткой, называют **узким горлом**; его ширина — главный параметр метода.

Оценка — худшее окно 3 × 3, а не среднее по снимку: маленький дефект в среднем утонул бы, как это было с общим сходством `score` в уроке 19.5.

## Автоэнкодер

Четырёх чисел линейному методу мало, хотя годный кусок ткани описывают всего **три**: сдвиг по `x`, сдвиг по `y` и яркость. Но снимок зависит от сдвига нелинейно, и прямыми направлениями этого не выразить. Нужна модель с изгибами — нейросеть.

**Автоэнкодер** — сеть, которая учится выдавать на выходе то же, что на входе, через узкое горло: *кодировщик* 256 → 48 → 4, *декодировщик* 4 → 48 → 256. Правильных ответов размечать не нужно: ответ — сам вход. Всё остальное знакомо: слои и `tanh` (часть 7), обратное распространение, Adam (часть 8).

```python approx="0.05"
import numpy as np
import matplotlib.pyplot as plt

SIZE = 16


def cloth(n, rng):
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    shift_x, shift_y = rng.uniform(0, 8, (2, n, 1, 1))
    bright = rng.uniform(0.85, 1.15, (n, 1, 1))
    threads = np.maximum(np.cos(2 * np.pi * (x + shift_x) / 8), np.cos(2 * np.pi * (y + shift_y) / 8))
    return (0.4 + 0.3 * threads) * bright + rng.normal(0, 0.03, (n, SIZE, SIZE))


def spoil(pieces, rng):
    out = pieces.copy()
    for i, piece in enumerate(out):
        r, c = rng.integers(3, 12, 2)
        if i % 3 == 0:
            piece[r - 1:r + 2, c - 1:c + 2] -= 0.3
        elif i % 3 == 1:
            for step in range(9):
                piece[min(15, r - 3 + step), min(15, c - 3 + step // 2)] += 0.3
        else:
            piece[:, c] = piece.mean() * 0.75
    return out


def worst_place(pieces, restored):
    error = (pieces - restored).reshape(-1, SIZE, SIZE) ** 2
    windows = np.lib.stride_tricks.sliding_window_view(error, (3, 3), axis=(1, 2))
    return windows.mean(axis=(3, 4)).max(axis=(1, 2))


rng = np.random.default_rng(0)
train, check, good = (cloth(n, rng).reshape(n, -1) for n in (800, 300, 300))
bad = spoil(cloth(300, rng), rng).reshape(300, -1)
mean = train.mean(axis=0)

sizes = [256, 48, 4, 48, 256]                              # 4 is the bottleneck
weights = [rng.normal(0, 1 / np.sqrt(a), (a, b)) for a, b in zip(sizes, sizes[1:])]
biases = [np.zeros(b) for b in sizes[1:]]


def forward(x):
    """Outputs of all layers; tanh after layers 0 and 2, no activation in the bottleneck and at the end."""
    outputs = [x]
    for i, (w, b) in enumerate(zip(weights, biases)):
        z = outputs[-1] @ w + b
        outputs.append(np.tanh(z) if i % 2 == 0 else z)
    return outputs


def restore(pieces):
    return forward((pieces - mean) * 4)[-1] / 4 + mean      # * 4: inputs of a convenient size


params = weights + biases
m, v = [np.zeros_like(p) for p in params], [np.zeros_like(p) for p in params]
x_train, step, epochs = (train - mean) * 4, 0, 50
for epoch in range(epochs):
    order = rng.permutation(len(x_train))
    for start in range(0, len(order), 40):
        x = x_train[order[start:start + 40]]
        outputs = forward(x)
        delta = 2 * (outputs[-1] - x) / len(x)              # the answer is the input itself
        grads = [None] * 8
        for i in (3, 2, 1, 0):
            if i % 2 == 0:
                delta = delta * (1 - outputs[i + 1] ** 2)
            grads[i], grads[i + 4] = outputs[i].T @ delta, delta.sum(axis=0)
            delta = delta @ weights[i].T
        step += 1
        rate = 0.004 * (1 - epoch / epochs) + 0.0001
        for p, g, m1, v1 in zip(params, grads, m, v):       # Adam
            m1 += 0.1 * (g - m1)
            v1 += 0.001 * (g * g - v1)
            p -= rate * (m1 / (1 - 0.9 ** step)) / (np.sqrt(v1 / (1 - 0.999 ** step)) + 1e-8)
    if epoch in (0, 9, 49):
        print(f"epoch {epoch + 1:2}: restoring error {np.sqrt(((restore(check) - check) ** 2).mean()):.2f}")

limit = np.quantile(worst_place(check, restore(check)), 0.99)
print(f"defects found: {(worst_place(bad, restore(bad)) > limit).mean():.0%}")
print(f"false alarms:  {(worst_place(good, restore(good)) > limit).mean():.0%}")
dark = good * 0.6
print(f"false alarms after the lamp became dimmer: {(worst_place(dark, restore(dark)) > limit).mean():.0%}")

fig, axes = plt.subplots(3, 4, figsize=(7, 5.2))
for column, piece in enumerate((good[0], bad[0], bad[1], bad[2])):
    drawn = restore(piece[None])[0]
    rows = ((piece, "gray", 1), (drawn, "gray", 1), (np.abs(piece - drawn), "hot", 0.3))
    for ax, (image, colours, top) in zip(axes[:, column], rows):
        ax.imshow(image.reshape(SIZE, SIZE), cmap=colours, vmin=0, vmax=top)
        ax.axis("off")
for ax, title in zip(axes[0], ("good", "spot", "scratch", "no thread")):
    ax.set_title(title)
plt.show()
```

На рисунке: вверху снимок, в середине — что нарисовала сеть, внизу — разница. Сеть рисует ткань **без дефекта**, потому что другой не видела, и дефект вспыхивает на нижнем ряду. Мы ни разу не показали ей брак — и всё же знаем, где он.

Тех же четырёх чисел, с которыми линейный метод пропускал больше половины брака, автоэнкодеру хватило, чтобы найти почти весь.

## Что выбрать

Честно сравним. Автоэнкодер победил при **равном** горле, но PCA с двенадцатью числами нашёл не меньше — без долгого обучения, за доли секунды и всегда с одним и тем же ответом. Поэтому порядок такой:

1. детали одинаковы и свет ровный — **эталон** (урок 19.5);
2. поверхность меняется, но просто — **PCA**: десять строк, ничего не надо подбирать;
3. PCA не справился — **автоэнкодер**, для больших снимков — свёрточный (части 9–10), который обходит снимок по кусочкам.

И посмотрите на строку про лампу: свет стал слабее — и сеть забраковала все годные куски. Для неё любое непривычное — дефект. У метода три слабых места:

- **изменилась норма** — новая партия, пыль на стекле, лампа постарела: ложные тревоги. Следите за их долей и переучивайте;
- **брак среди «годных»** в обучении: сеть выучит и его. Обучающие снимки просматривает человек;
- **горло слишком широкое**: сеть просто копирует вход вместе с дефектом.

> [!NOTE]
> Почти сто процентов находок — потому, что ткань нарисована, а дефекты заметные. На настоящих снимках так не бывает: собирайте хотя бы несколько десятков бракованных деталей — не для обучения, а чтобы **честно проверить**, что находит система.

```quiz
? На чём учат автоэнкодер для поиска дефектов?
+ только на годных деталях
- только на бракованных
- поровну на тех и других
> Он должен уметь рисовать норму и не уметь — дефект.

? Что показывает большая ошибка восстановления в одном месте снимка?
+ там что-то непохожее на норму
- сеть плохо обучена
- там всегда дефект
> Непривычное — не обязательно брак: это может быть блик или новый рисунок.

? Почему слишком широкое узкое горло вредит?
+ сеть сохраняет и дефект, и разницы не видно
- обучение не сходится
- снимок не помещается в память
> В уроке PCA с 250 числами из 256 находит почти вдвое меньше, чем с 12.

? По каким снимкам выбирать порог?
+ по годным, которых не было в обучении
- по обучающим
- по бракованным
> На обучающих ошибка занижена, и порог вышел бы слишком строгим.
```

## Практика

````task
id: ai-ex-19-limit
title: Порог по годным
---
В первой строке ввода — допустимая доля ложных тревог `p` (например, `0.1`). Во второй — оценки годных деталей, отложенных для проверки, в третьей — оценки новых деталей.

Порог — самая **маленькая** из оценок годных, при которой доля годных деталей со оценкой **строго больше** порога не превышает `p`. Напечатайте `limit L`, затем для каждой новой детали её номер (с 1) и `ok` или `defect` (оценка строго больше порога). Последней строкой — `defects D of N`. Порог печатайте так, как он записан во вводе.
---starter
p = float(input())
good = input().split()
new = input().split()
---solution
p = float(input())
good = input().split()
new = input().split()
for text in sorted(good, key=float):
    if sum(float(g) > float(text) for g in good) <= p * len(good) + 1e-9:
        limit = text
        break
print("limit", limit)
defects = 0
for number, value in enumerate(new, 1):
    bad = float(value) > float(limit)
    defects += bad
    print(number, "defect" if bad else "ok")
print("defects", defects, "of", len(new))
---tests
stdin: 0.1\n0.31 0.28 0.35 0.30 0.90 0.33 0.29 0.32 0.34 0.27\n0.30 0.35 0.36 1.20
stdout:
limit 0.35
1 ok
2 ok
3 defect
4 defect
defects 2 of 4
===
stdin: 0\n0.31 0.28 0.35 0.30 0.90 0.33 0.29 0.32 0.34 0.27\n0.30 0.36 0.90 1.20
stdout:
limit 0.90
1 ok
2 ok
3 ok
4 defect
defects 1 of 4
===
stdin: 0.5\n3 1 2 2\n1 2 3
stdout:
limit 2
1 ok
2 ok
3 defect
defects 1 of 3
---hint
Идите по отсортированным оценкам годных и остановитесь на первой, для которой ложных тревог достаточно мало. Второй тест показывает цену нуля ложных тревог: один странный «годный» образец поднял порог, и дефект 0,36 прошёл.
````

````task
id: ai-ex-19-pca
title: Непохоже на норму
---
Датчики станка дают по несколько чисел на деталь. В первой строке ввода: число годных деталей `n`, число новых `m`, число чисел в пересказе `k`. Дальше `n` строк годных и `m` строк новых.

По годным найдите среднее и `k` главных направлений (`np.linalg.svd`, как в уроке). Ошибка детали — длина (`np.linalg.norm`) разности между ней и её восстановлением. Порог — **удвоенная** наибольшая ошибка среди годных. Для каждой новой детали напечатайте ошибку с 2 знаками и `ok` или `unusual` (строго больше порога); если `unusual` — ещё и номер (с 1) числа, которое восстановилось хуже всего.
---starter
import numpy as np

n, m, k = map(int, input().split())
good = np.array([input().split() for _ in range(n)], dtype=np.float64)
new = np.array([input().split() for _ in range(m)], dtype=np.float64)
---solution
import numpy as np

n, m, k = map(int, input().split())
good = np.array([input().split() for _ in range(n)], dtype=np.float64)
new = np.array([input().split() for _ in range(m)], dtype=np.float64)
mean = good.mean(axis=0)
keep = np.linalg.svd(good - mean, full_matrices=False)[2][:k]


def miss(x):
    return x - ((x - mean) @ keep.T @ keep + mean)


limit = 2 * np.linalg.norm(miss(good), axis=1).max()
for row in miss(new):
    error = np.linalg.norm(row)
    if error > limit:
        print(f"{error:.2f} unusual {np.abs(row).argmax() + 1}")
    else:
        print(f"{error:.2f} ok")
---tests
stdin: 6 3 1\n1 2.1 10\n2 3.9 10.1\n3 6.0 9.9\n4 8.1 10\n5 9.9 10.1\n6 12.0 9.9\n7 14 10\n3.5 7 13\n4 5 10
stdout:
0.05 ok
3.00 unusual 3
1.34 unusual 1
===
stdin: 5 3 2\n0 0 0 1\n1 0 1 1\n0 1 2 1\n1 1 3 1\n2 1 4.1 1\n3 2 7 1\n1 1 3 3\n1 3 5 1
stdout:
0.05 unusual 2
2.00 unusual 4
0.83 unusual 2
---hint
Восстановление: `(x - mean) @ keep.T @ keep + mean`. Первая новая деталь в первом тесте больше всех годных, но подчиняется той же связи «второе число вдвое больше первого» — поэтому она в норме.
````
