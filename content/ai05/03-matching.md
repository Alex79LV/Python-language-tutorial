---
id: ai-matching
title: Сопоставление точек
summary: Перебор ближайших дескрипторов, перекрёстная проверка, тест отношения Лоу, картинка сопоставлений.
---
## Перебор: `BFMatcher`

Есть точки и дескрипторы образца (`card.png`) и сцены (`scene.png`, где та же открытка лежит под углом на цветке). Самый простой способ сопоставить их — для каждого дескриптора образца найти ближайший дескриптор сцены полным перебором. Это делает `cv2.BFMatcher` (*brute force*). Для ORB расстояние — Хэмминга (`cv2.NORM_HAMMING`).

Результат — список `cv2.DMatch`: `queryIdx` — номер точки образца, `trainIdx` — номер точки сцены, `distance` — расстояние между дескрипторами.

```python approx="0.05"
import cv2

card = cv2.imread("card.png", cv2.IMREAD_GRAYSCALE)
scene = cv2.imread("scene.png", cv2.IMREAD_GRAYSCALE)
orb = cv2.ORB_create(nfeatures=500)
kp1, des1 = orb.detectAndCompute(card, None)
kp2, des2 = orb.detectAndCompute(scene, None)
print("points:", len(kp1), "on the card,", len(kp2), "in the scene")

plain = cv2.BFMatcher(cv2.NORM_HAMMING).match(des1, des2)
cross = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(des1, des2)
print("nearest for every card point:", len(plain))
print("with cross-check:", len(cross))
best = sorted(cross, key=lambda m: m.distance)[:3]
print("best distances:", [int(m.distance) for m in best])
```

Ближайший сосед есть у **каждой** точки образца — даже у той, которой на сцене нет (её закрыл цветок или она за краем). Значит, среди сопоставлений много ложных. Два простых фильтра:

- **Перекрёстная проверка** (`crossCheck=True`): пара остаётся, только если точки выбрали друг друга — A ближайшая к B, и B ближайшая к A.
- **Тест отношения Лоу** (из статьи о SIFT, 2004): найти **двух** ближайших соседей (`knnMatch(…, k=2)`) и оставить пару, только если первый заметно ближе второго: `d1 < 0.75 · d2`. Если два кандидата почти одинаково похожи, точка неоднозначна — лучше её отбросить.

## Тест отношения и картинка сопоставлений

```python approx="0.05"
import cv2
import matplotlib.pyplot as plt

card = cv2.imread("card.png", cv2.IMREAD_GRAYSCALE)
scene = cv2.imread("scene.png", cv2.IMREAD_GRAYSCALE)
orb = cv2.ORB_create(nfeatures=500)
kp1, des1 = orb.detectAndCompute(card, None)
kp2, des2 = orb.detectAndCompute(scene, None)

pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(des1, des2, k=2)
for ratio in (0.6, 0.75, 0.9):
    good = [first for first, second in pairs if first.distance < ratio * second.distance]
    print(f"ratio {ratio}: {len(good)} matches")

good = [first for first, second in pairs if first.distance < 0.75 * second.distance]
picture = cv2.drawMatches(card, kp1, scene, kp2, good, None,
                          matchColor=(0, 200, 0), flags=cv2.DrawMatchesFlags_NOT_DRAW_SINGLE_POINTS)
plt.figure(figsize=(11, 4.6))
plt.imshow(picture[:, :, ::-1])
plt.axis("off")
plt.show()
```

`cv2.drawMatches` ставит снимки рядом и соединяет пары линиями. Почти все линии сходятся к открытке на сцене — это и значит, что открытка найдена. Строгий порог `0.6` оставляет меньше пар, но надёжнее; мягкий `0.9` — больше пар и больше ошибок.

Если запускать в браузере, числа могут разойтись с компьютером на пару-другую сопоставлений: OpenCV там собран для WebAssembly, и направление некоторых точек вычисляется чуть иначе — у пограничной точки меняется несколько бит дескриптора. Поэтому ответы в этом уроке проверяются с допуском. Алгоритмы зрения вообще чувствительны к мелочам — это нормально, если итог (открытка найдена) от них не зависит.

Когда точек десятки тысяч, перебор медленный; тогда берут приближённый поиск `cv2.FlannBasedMatcher`. Для учебных снимков перебора хватает.

```quiz
? Почему без фильтров среди сопоставлений много ложных?
+ ближайший сосед находится для каждой точки, даже если её нет на второй картинке
- `BFMatcher` ошибается при переборе
- расстояние Хэмминга неточное
> Перебор честно находит ближайшего, но ближайший не обязательно правильный.

? Когда пара проходит перекрёстную проверку?
+ когда каждая из двух точек — ближайшая для другой
- когда расстояние меньше 50
- когда точки на одинаковых координатах
> `crossCheck=True` оставляет только взаимный выбор.

? Пара прошла тест отношения 0,75, если…
+ ближайший сосед заметно ближе второго: d1 < 0,75 · d2
- d1 < 0,75
- второй сосед ближе первого
> Неоднозначные точки, у которых два кандидата почти равны, отбрасываются.

? Что нужно для теста отношения?
+ `knnMatch` с `k=2`
- `match` с `crossCheck=True`
- `drawMatches`
> Нужны расстояния до двух ближайших соседей.
```

## Практика

````task
id: ai-ex-5-ratio
title: Тест отношения вручную
---
В первой строке ввода — порог отношения `r`. Во второй — число точек образца `n`, далее `n` строк: расстояния от этой точки до всех кандидатов на сцене через пробел (не меньше двух чисел). Для каждой точки найдите ближайшего кандидата и второго по близости; если `d1 < r · d2`, напечатайте `i -> j`, где `i` — номер точки, `j` — номер ближайшего кандидата (с нуля); иначе — `i rejected`. Последней строкой — `kept K`.
---starter
r = float(input())
n = int(input())
---solution
r = float(input())
n = int(input())
kept = 0
for i in range(n):
    dist = [float(v) for v in input().split()]
    order = sorted(range(len(dist)), key=lambda j: dist[j])
    first, second = order[0], order[1]
    if dist[first] < r * dist[second]:
        print(i, "->", first)
        kept += 1
    else:
        print(i, "rejected")
print("kept", kept)
---tests
stdin: 0.75\n3\n10 80 90\n40 45 100\n70 20 60 30
stdout:
0 -> 0
1 rejected
2 -> 1
kept 2
===
stdin: 0.5\n2\n5 9\n9 30 3
stdout:
0 rejected
1 -> 2
kept 1
---hint
Номера, отсортированные по расстоянию: `sorted(range(len(d)), key=lambda j: d[j])`. Первые два — ближайший и второй.
````

````task
id: ai-ex-5-good-matches
title: Сколько пар надёжны
approx: 0.05
---
Найдите точки ORB (`nfeatures=500`) на `card.png` и `scene.png` (в оттенках серого) и сопоставьте их `knnMatch` с `k=2`. В строке ввода — несколько порогов отношения через пробел. Для каждого порога `r` напечатайте `r good`, где `good` — число пар, прошедших тест `d1 < r · d2`. Последней строкой — среднее расстояние пар, прошедших самый строгий из порогов, с 1 знаком: `mean distance D`.
---starter
import cv2

card = cv2.imread("card.png", cv2.IMREAD_GRAYSCALE)
scene = cv2.imread("scene.png", cv2.IMREAD_GRAYSCALE)
ratios = [float(v) for v in input().split()]
---solution
import cv2

card = cv2.imread("card.png", cv2.IMREAD_GRAYSCALE)
scene = cv2.imread("scene.png", cv2.IMREAD_GRAYSCALE)
ratios = [float(v) for v in input().split()]
orb = cv2.ORB_create(nfeatures=500)
kp1, des1 = orb.detectAndCompute(card, None)
kp2, des2 = orb.detectAndCompute(scene, None)
pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(des1, des2, k=2)
for r in ratios:
    good = [a for a, b in pairs if a.distance < r * b.distance]
    print(r, len(good))
strict = [a for a, b in pairs if a.distance < min(ratios) * b.distance]
print("mean distance", round(sum(m.distance for m in strict) / len(strict), 1))
---tests
stdin: 0.6 0.75 0.9
stdout:
0.6 18
0.75 37
0.9 140
mean distance 27.1
===
stdin: 0.7
stdout:
0.7 32
mean distance 32.2
---hint
`knnMatch` возвращает список пар `(first, second)` — двух ближайших соседей каждой точки.
````
