---
id: ai-ind-tracking
title: Видео и слежение
summary: Видео — ряд кадров; фон по медиане и его вычитание; слежение — связать находки соседних кадров, сосчитать детали на линии ровно один раз; скорость ленты; оптический поток; фильтр Калмана — предсказать, поправить и пережить кадры, где детали не видно.
---

## Видео — это кадры

Видео — последовательность снимков. С настоящей камерой цикл выглядит так (на этой странице он не выполняется — камеры здесь нет):

```python norun
import cv2

camera = cv2.VideoCapture(0)                   # or a file name: "belt.mp4"
while True:
    ok, frame = camera.read()
    if not ok:                                 # the camera is unplugged or the file is over
        break
    ...                                        # process one frame
camera.release()
```

Проверка `ok` обязательна: отключённая камера не бросает исключение, а молча перестаёт отдавать кадры.

Для уроков «снимем» ленту сами: четыре круглые детали едут вправо, по 6 пикселей за кадр. Функция `frame(t)` рисует кадр номер `t`, поверхность ленты неровная, матрица шумит.

## Убрать фон

Камера неподвижна, и всё, что **не меняется**, — фон. Возьмём десяток кадров и в каждом пикселе найдём **медиану** по времени: деталь закрывает пиксель лишь изредка, и медиана её не заметит. Дальше — разность с фоном и порог, как в [прошлом уроке](#/l/ai-ind-defects):

```python
import numpy as np
import cv2
import matplotlib.pyplot as plt

belt = np.random.default_rng(5).integers(70, 100, (160, 320)).astype(np.float64)
belt = cv2.GaussianBlur(belt, (5, 5), 0)
PARTS = [(-20, 50, 12), (-110, 105, 16), (-170, 60, 14), (-290, 95, 12)]     # x at frame 0, y, radius


def frame(t):
    img = belt.copy()
    for x, y, r in PARTS:
        cv2.circle(img, (x + 6 * t, y), r, 200, -1)
    noise = np.random.default_rng(100 + t).normal(0, 4, img.shape)
    return np.clip(img + noise, 0, 255).astype(np.uint8)


background = np.median(np.stack([frame(t) for t in range(0, 100, 7)]), axis=0).astype(np.uint8)


def find(img):
    """Centres (x, y) of the moving parts, from left to right."""
    mask = (cv2.absdiff(img, background) > 40).astype(np.uint8)
    count, _, stats, centres = cv2.connectedComponentsWithStats(mask)
    return sorted((round(float(x)), round(float(y))) for (x, y), s in zip(centres[1:], stats[1:]) if s[4] >= 100)


for t in (10, 30, 45, 60):
    print(f"frame {t}: {find(frame(t))}")

fig, axes = plt.subplots(1, 3, figsize=(10, 2))
for ax, image, title in zip(axes, (frame(45), background, cv2.absdiff(frame(45), background)),
                            ("frame 45", "background", "difference")):
    ax.imshow(image, cmap="gray", vmin=0, vmax=255)
    ax.set_title(title)
    ax.axis("off")
plt.show()
```

Если свет медленно меняется, фон обновляют на ходу: понемногу подмешивают новые кадры. Готовый вариант — `cv2.createBackgroundSubtractorMOG2()`.

## Одна деталь — один номер

В кадре 45 три находки, в кадре 46 — тоже три. Те же это детали? Чтобы сосчитать их, нужно **слежение**: каждой детали дать номер и в следующем кадре найти её продолжение. Простое правило: деталь продолжает ближайшая находка, если она не дальше разумного предела. Новая находка без пары — новая деталь.

Считать будем пересечения линии `x = 160`: деталь была левее, стала правее (или на линии) — плюс один.

```python
import numpy as np
import cv2

belt = cv2.GaussianBlur(np.random.default_rng(5).integers(70, 100, (160, 320)).astype(np.float64), (5, 5), 0)
PARTS = [(-20, 50, 12), (-110, 105, 16), (-170, 60, 14), (-290, 95, 12)]


def frame(t):
    img = belt.copy()
    for x, y, r in PARTS:
        cv2.circle(img, (x + 6 * t, y), r, 200, -1)
    return np.clip(img + np.random.default_rng(100 + t).normal(0, 4, img.shape), 0, 255).astype(np.uint8)


background = np.median(np.stack([frame(t) for t in range(0, 100, 7)]), axis=0).astype(np.uint8)


def find(img):
    mask = (cv2.absdiff(img, background) > 40).astype(np.uint8)
    _, _, stats, centres = cv2.connectedComponentsWithStats(mask)
    return [tuple(map(float, c)) for c, s in zip(centres[1:], stats[1:]) if s[4] >= 100]


LINE, REACH = 160, 20
tracks, next_id, counted = {}, 1, 0            # tracks: number -> last position
naive = 0
for t in range(100):
    found = find(frame(t))
    naive += len(found)
    updated = {}
    for number, (x, y) in tracks.items():
        if not found:
            break
        near = min(found, key=lambda p: np.hypot(p[0] - x, p[1] - y))
        if np.hypot(near[0] - x, near[1] - y) <= REACH:
            found.remove(near)
            updated[number] = near
            if x < LINE <= near[0]:
                counted += 1
                print(f"frame {t}: part {number} crossed the line, total {counted}")
    for position in found:                     # nobody claimed them: new parts
        updated[next_id] = position
        next_id += 1
    tracks = updated
print("without tracking:", naive, "detections in 100 frames")
```

Без слежения та же деталь посчиталась бы в каждом кадре заново. Предел `REACH` выбирают так: больше, чем деталь проезжает за кадр, но меньше половины расстояния между деталями. Если лента слишком быстрая и условие не выполнить, нужна камера с большей частотой кадров.

## Скорость и оптический поток

Скорость ленты — сдвиг за кадр, умноженный на масштаб и частоту кадров: `6 px · 0,5 мм/px · 50 кадров/с = 150 мм/с`. Сдвиг можно найти и **не выделяя деталей**: взять заметные точки (углы, урок [Особые точки](#/l/ai-corners)) и посмотреть, куда каждая переехала. Это **оптический поток**, метод Лукаса — Канаде:

```python
import numpy as np
import cv2

belt = cv2.GaussianBlur(np.random.default_rng(5).integers(70, 100, (160, 320)).astype(np.float64), (5, 5), 0)
PARTS = [(-20, 50, 12), (-110, 105, 16), (-170, 60, 14), (-290, 95, 12)]


def frame(t):
    img = belt.copy()
    for x, y, r in PARTS:
        cv2.circle(img, (x + 6 * t, y), r, 200, -1)
    return np.clip(img + np.random.default_rng(100 + t).normal(0, 4, img.shape), 0, 255).astype(np.uint8)


before, after = frame(45), frame(46)
points = cv2.goodFeaturesToTrack(before, 20, 0.2, 8)
moved, status, _ = cv2.calcOpticalFlowPyrLK(before, after, points, None)
shift = (moved - points)[status.ravel() == 1].reshape(-1, 2)
dx, dy = np.median(shift, axis=0)
print(f"median shift: {dx:.1f} px right, {abs(dy):.1f} px down")
print(f"belt speed: {dx * 0.5 * 50:.0f} mm/s")
```

Медиана защищает от точек, которые «перепрыгнули» не туда.

## Фильтр Калмана: когда деталь не видно

Деталь проехала под балкой, её закрыла рука, кадр пропал — находки нет. Но мы знаем, где деталь была и с какой скоростью ехала, — значит, можем **предсказать**, где она сейчас. **Фильтр Калмана** на каждом шаге делает два действия:

1. **предсказание**: положение += скорость, уверенность немного падает;
2. **поправка**: пришло измерение — сдвинуть оценку к нему. Насколько — зависит от того, чему верим больше: предсказанию или измерению.

```python
import numpy as np
import cv2

rng = np.random.default_rng(3)
kalman = cv2.KalmanFilter(2, 1)                               # state: position, speed; we measure position
kalman.transitionMatrix = np.array([[1, 1], [0, 1]], np.float32)
kalman.measurementMatrix = np.array([[1, 0]], np.float32)
kalman.processNoiseCov = np.diag([0.01, 0.01]).astype(np.float32)     # the belt runs smoothly
kalman.measurementNoiseCov = np.array([[4]], np.float32)              # the camera is wrong by about 2 px
kalman.errorCovPost = np.diag([100, 100]).astype(np.float32)          # at first we know nothing

print("frame  true  measured  estimate  speed")
for t in range(26):
    true = 20 + 6 * t
    estimate = kalman.predict()
    hidden = 14 <= t < 21                                     # the part is under the beam
    if not hidden:
        measured = true + rng.normal(0, 2)
        estimate = kalman.correct(np.array([[measured]], np.float32))
    if t in (0, 1, 5, 13, 14, 17, 20, 21, 25):
        seen = "   hidden" if hidden else f"{measured:9.1f}"
        print(f"{t:5} {true:5} {seen} {estimate[0, 0]:9.1f} {estimate[1, 0]:6.2f}")
```

Сначала фильтр ничего не знает о скорости, через несколько кадров находит её — хотя скорость мы ему **не измеряли**. Под балкой он семь кадров ведёт деталь вслепую и ошибается меньше чем на пиксель: когда деталь снова видна, она ровно там, где её ждут, и номер не теряется.

> [!WARNING]
> Предсказание — догадка. Лента могла остановиться, пока деталь под балкой, а фильтр «везёт» её дальше. Поэтому число кадров без подтверждения ограничивают, а команды станку (схватить, отрезать) дают по измерению, а не по предсказанию.

## Что получилось

Весь путь промышленного зрения — в одной таблице:

| Шаг | Урок | Чего бояться |
|---|---|---|
| выбрать камеру, линзу, свет | 19.1 | толщина детали, смаз |
| откалибровать | 19.2 | мало наклонов доски, сбитая резкость |
| узнать место и номер | 19.3 | слепая вера коду |
| измерить | 19.4 | систематическая ошибка |
| найти дефект | 19.5 | несовмещённый эталон, случайный порог |
| проследить | 19.6 | двойной счёт, предсказание вместо измерения |
| найти дефект, когда эталона нет | 19.7 | изменившаяся норма, брак среди «годных» |

```quiz
? Почему фон ищут медианой, а не средним по кадрам?
+ редкие проезды деталей медиану не сдвигают, а среднее — сдвигают
- медиана быстрее
- среднее нельзя посчитать для uint8
> Медиана устойчива к выбросам, а деталь для пикселя фона — выброс.

? Деталь за кадр проезжает 30 пикселей, а соседние детали отстоят на 40. Чем опасно правило «ближайшая находка»?
+ ближайшей окажется соседняя деталь
- находок не будет совсем
- номера станут отрицательными
> Через кадр сосед сзади окажется всего в 10 пикселях от прежнего места детали. Нужна большая частота кадров или предсказание.

? Лента: сдвиг 4 px за кадр, 0,25 мм на пиксель, 100 кадров в секунду. Скорость в мм/с?
= 100
> 4 · 0,25 · 100.

? Что делает фильтр Калмана в кадре без измерения?
+ только предсказание
- повторяет последнее измерение
- сбрасывает скорость
> Поправлять нечем; уверенность с каждым таким шагом падает.
```

## Практика

````task
id: ai-ex-19-count
title: Счётчик деталей
---
В первой строке ввода: координата линии `L`, предел `R` и число кадров `n`. Дальше `n` строк — координаты `x` найденных в кадре деталей (целые через пробел; строка `-` — ничего не найдено). Все детали едут вправо по одной дорожке.

Следите за ними, как в уроке, но пары подбирайте **справа налево**: берите прежние детали от большей координаты к меньшей, и каждой — ближайшую ещё не занятую находку, не дальше `R` (при равных расстояниях — правую). Деталь без пары забывается, находка без пары — новая деталь. Пересечение — прежняя координата `< L`, новая `>= L`.

Напечатайте `frame T total C` для каждого кадра (с нуля), в котором счёт увеличился, и последней строкой `parts P` — сколько всего номеров было выдано.
---starter
L, R, n = map(int, input().split())
---solution
L, R, n = map(int, input().split())
tracks, issued, total = [], 0, 0
for t in range(n):
    line = input()
    found = [] if line == "-" else [int(v) for v in line.split()]
    updated, before = [], total
    for x in sorted(tracks, reverse=True):
        if not found:
            break
        near = min(found, key=lambda v: (abs(v - x), -v))
        if abs(near - x) <= R:
            found.remove(near)
            updated.append(near)
            if x < L <= near:
                total += 1
    issued += len(found)
    tracks = updated + found
    if total > before:
        print("frame", t, "total", total)
print("parts", issued)
---tests
stdin: 100 25 7\n40\n60 10\n80 30\n100 50\n120 70\n90\n110
stdout:
frame 3 total 1
frame 6 total 2
parts 2
===
stdin: 50 15 6\n20 45\n30 55\n40 65\n50 75\n-\n60
stdout:
frame 1 total 1
frame 3 total 2
parts 3
===
stdin: 50 15 3\n30 45\n40 55\n50 65
stdout:
parts 4
===
stdin: 100 10 3\n80\n95\n110
stdout:
parts 3
---hint
`min(found, key=lambda v: (abs(v - x), -v))` выберет ближайшую, а при равенстве — правую. В третьем тесте детали идут слишком близко: ближайшей к передней детали оказывается соседка сзади, и счётчик пропускает обе. В последнем предел `R` слишком мал, и каждая находка становится «новой деталью».
````

````task
id: ai-ex-19-filter
title: Предсказать и поправить
---
Упрощённый фильтр Калмана с постоянными долями поправки (*альфа-бета фильтр*). В первой строке ввода — `alpha beta`, во второй — измерения положения через пробел, `-` вместо числа — детали не видно. Первое измерение всегда есть: начальное положение — оно, начальная скорость — 0.

На каждом следующем шаге: предсказание `p = x + v`; если измерение `z` есть, то `r = z − p`, `x = p + alpha · r`, `v = v + beta · r`; если нет — `x = p`, скорость прежняя. После трёх пропусков **подряд** деталь считается потерянной: напечатайте `lost` и закончите.

Для каждого шага, начиная с нулевого, печатайте `x v` с 2 знаками и в конце строки `?`, если измерения не было.
---starter
alpha, beta = map(float, input().split())
values = input().split()
---solution
alpha, beta = map(float, input().split())
values = input().split()
x, v, missed = float(values[0]), 0.0, 0
print(f"{x:.2f} {v:.2f}")
for z in values[1:]:
    x += v
    if z == "-":
        missed += 1
        if missed == 3:
            print("lost")
            break
        print(f"{x:.2f} {v:.2f} ?")
    else:
        missed = 0
        r = float(z) - x
        x += alpha * r
        v += beta * r
        print(f"{x:.2f} {v:.2f}")
---tests
stdin: 0.5 0.25\n0 6 12 18 - - 36
stdout:
0.00 0.00
3.00 1.50
8.25 3.38
14.81 4.97
19.78 4.97 ?
24.75 4.97 ?
32.86 6.54
===
stdin: 1 1\n10 13 16 - - - 31
stdout:
10.00 0.00
13.00 3.00
16.00 3.00
19.00 3.00 ?
22.00 3.00 ?
lost
===
stdin: 0.5 0.1\n5
stdout:
5.00 0.00
---hint
Счётчик пропусков обнуляется при каждом измерении. При `alpha = beta = 1` фильтр верит только измерению — посмотрите, как он тогда ведёт себя в пропусках.
````
