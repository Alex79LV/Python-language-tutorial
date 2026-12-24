---
id: ai-ind-defects
title: Поиск дефектов
summary: Проверка по правилам — сосчитать отверстия; сравнение с эталоном — почему сначала совмещение, а потом разность; порог яркости и порог площади; карта дефектов; пропуск брака и ложная тревога, выбор порога по цене ошибок; когда нужна нейросеть.
---

## Правило: сосчитать отверстия

На `plates.png` шесть фланцев (сетка 3 × 2, клетка 200 × 200). Нулевой — **эталон**: проверенная хорошая деталь. Среди остальных есть годные и бракованные.

Самый простой контроль — проверить то, что можно описать словами: «отверстий должно быть семь». `cv2.findContours` в режиме `RETR_CCOMP` находит и внешние контуры, и дырки в них; у дырки в таблице `hierarchy` записан «родитель»:

```python
import cv2

sheet = cv2.imread("plates.png", cv2.IMREAD_GRAYSCALE)

for number in range(6):
    top, left = number // 3 * 200, number % 3 * 200
    part = cv2.GaussianBlur(sheet[top:top + 200, left:left + 200], (3, 3), 0)
    _, mask = cv2.threshold(part, 105, 255, cv2.THRESH_BINARY)
    contours, hierarchy = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    holes = sum(1 for c, links in zip(contours, hierarchy[0]) if links[3] >= 0 and cv2.contourArea(c) > 30)
    print(f"part {number}: holes {holes}", "" if holes == 7 else "<- reject")
```

Пропущенное отверстие нашли. Но царапину, пятно и скол правило не видит: про них его не спрашивали.

## Сравнение с эталоном

Другой подход: не описывать дефекты, а сравнить деталь с эталоном и показать, **что не так, как у него**. Разность снимков считает `cv2.absdiff` — она не переполняется, в отличие от вычитания `uint8` (урок [Фотография как массив](#/l/ai-photo)):

```python
import cv2

sheet = cv2.GaussianBlur(cv2.imread("plates.png", cv2.IMREAD_GRAYSCALE), (3, 3), 0)
golden = sheet[:200, :200]

for number in range(1, 6):
    top, left = number // 3 * 200, number % 3 * 200
    part = sheet[top:top + 200, left:left + 200]
    different = int((cv2.absdiff(part, golden) > 35).sum())
    print(f"part {number}: {different} pixels differ")
```

Отличаются все, и сильно — даже годная деталь 1. Причина не в дефектах: деталь лежит на пару пикселей в стороне, и каждый край дал полоску «отличий».

## Сначала совместить

Найдём сдвиг поиском по шаблону (урок [Поиск по шаблону](#/l/ai-template)): середину эталона, 160 × 160, ищем на снимке детали. После совмещения остаются только настоящие отличия:

```python
import numpy as np
import cv2
import matplotlib.pyplot as plt

sheet = cv2.GaussianBlur(cv2.imread("plates.png", cv2.IMREAD_GRAYSCALE), (3, 3), 0)
golden = sheet[20:180, 20:180]                       # a 20 px margin is left for the shift

fig, axes = plt.subplots(2, 5, figsize=(10, 4.2))
for number in range(1, 6):
    top, left = number // 3 * 200, number % 3 * 200
    part = sheet[top:top + 200, left:left + 200]
    _, score, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(part, golden, cv2.TM_CCOEFF_NORMED))
    aligned = part[y:y + 160, x:x + 160]
    mask = (cv2.absdiff(aligned, golden) > 20).astype(np.uint8)
    count, _, stats, _ = cv2.connectedComponentsWithStats(mask)
    spots = [tuple(int(v) for v in s) for s in stats[1:] if s[4] >= 20]        # x, y, w, h, area
    print(f"part {number}: shift ({x - 20:2}, {y - 20:2}), score {score:.3f}, spots {spots}")

    shown = cv2.cvtColor(aligned, cv2.COLOR_GRAY2RGB)
    shown[mask > 0] = (255, 0, 0)
    for ax, image in zip(axes[:, number - 1], (part, shown)):
        ax.imshow(image, cmap="gray", vmin=0, vmax=255)
        ax.axis("off")
plt.show()
```

Годная деталь чиста, у каждой бракованной — одно пятно, и известно, где оно и какого размера. Заметьте, что общая похожесть (`score`) царапину почти не чувствует: 0,998 — почти единица. Дефект мал, а оценка усреднена по всей детали. Поэтому решают по **самому крупному пятну**, а не по среднему сходству.

Мы исправили только сдвиг. Если деталь ещё и повёрнута, сначала находят угол (по меткам, отверстиям или ключевым точкам) и поворачивают снимок.

## Два порога

В контроле два порога: **яркости** (насколько пиксель должен отличаться) и **площади** (сколько таких пикселей вместе — уже дефект). Посмотрим, как первый влияет на площадь крупнейшего пятна:

```python
import numpy as np
import cv2

sheet = cv2.GaussianBlur(cv2.imread("plates.png", cv2.IMREAD_GRAYSCALE), (3, 3), 0)
golden = sheet[20:180, 20:180]
names = ["golden", "good", "scratch", "no hole", "stain", "chip"]

print("threshold  " + "".join(f"{name:>9}" for name in names[1:]))
for threshold in (4, 6, 10, 20, 35, 50):
    row = []
    for number in range(1, 6):
        top, left = number // 3 * 200, number % 3 * 200
        part = sheet[top:top + 200, left:left + 200]
        x, y = cv2.minMaxLoc(cv2.matchTemplate(part, golden, cv2.TM_CCOEFF_NORMED))[3]
        mask = (cv2.absdiff(part[y:y + 160, x:x + 160], golden) > threshold).astype(np.uint8)
        stats = cv2.connectedComponentsWithStats(mask)[2]
        row.append(int(stats[1:, 4].max()) if len(stats) > 1 else 0)
    print(f"{threshold:9}  " + "".join(f"{v:9}" for v in row))
```

Слишком низкий порог принимает за отличия шум: у годной детали появляются пятна. Слишком высокий теряет слабые дефекты: пятно пропадает совсем. Между ними — широкая полоса, где годная деталь даёт ноль, а каждый дефект виден. Чем шире полоса, тем надёжнее контроль, — и расширяет её прежде всего **свет**, а не программа.

## Какая ошибка дороже

Любой контроль ошибается двумя способами:

- **пропуск** — брак признан годным и ушёл заказчику;
- **ложная тревога** — годная деталь отправлена в брак.

Сдвигая порог, мы меняем одну ошибку на другую (точность и полнота из урока [Логистическая регрессия](#/l/ai-logreg)). Выбирают порог по **цене**: сколько стоит пропуск и сколько — лишний брак.

```python
good = [0, 0, 2, 3, 9, 5, 1, 12, 9, 14]             # the largest spot on good parts, pixels
bad = [11, 25, 40, 18, 160, 33, 8, 75]              # the same on defective parts

print("limit  missed  false alarms  cost 50:1  cost 1:1")
for limit in (4, 8, 10, 15, 20):
    missed = sum(v < limit for v in bad)
    alarms = sum(v >= limit for v in good)
    print(f"{limit:5} {missed:7} {alarms:13} {missed * 50 + alarms:10} {missed + alarms:9}")
```

Если пропуск в 50 раз дороже, выгоден низкий порог: лучше перепроверить несколько годных деталей. При равной цене порог почти вдвое выше. Число для «цены» должен назвать хозяин производства, а не программист.

> [!NOTE]
> Порог подбирают на одних деталях, а проверяют на других — как в любом машинном обучении (урок [Переобучение и кросс-валидация](#/l/ai-validation)). И бракованных образцов всегда мало: их начинают собирать в первый же день.

## Когда нужна нейросеть

Сравнение с эталоном работает, пока детали одинаковые, а свет постоянный. Если поверхность каждый раз разная (дерево, литьё, ткань), «отличие от эталона» есть всегда. Тогда берут нейросеть: классификацию или сегментацию дефектов (часть 11) или обучение **только на годных** деталях — сеть запоминает, как выглядит норма, и отмечает необычное (урок [Дефекты без примеров брака](#/l/ai-ind-anomaly)). Начинать всё равно стоит с простого способа: он часто достаточен, его легко объяснить и он не требует тысяч снимков брака.

```quiz
? Годная деталь отличается от эталона на тысячи пикселей. Что проверить первым?
+ совмещены ли снимки
- не бракован ли эталон
- хватает ли обучающих примеров
> Сдвиг в пару пикселей даёт полоску отличий вдоль каждого края.

? Почему решают по самому крупному пятну, а не по общему сходству?
+ маленький дефект почти не меняет среднее по всей детали
- сходство считается слишком долго
- сходство бывает только у годных деталей
> В уроке у детали с царапиной сходство 0,998.

? Пропущенный брак стоит в 50 раз дороже ложной тревоги. Каким сделать порог площади?
+ низким
- высоким
- цена на порог не влияет
> Низкий порог ловит больше брака ценой лишних перепроверок.

? Чем `cv2.absdiff(a, b)` лучше, чем `a - b` для снимков uint8?
+ не переполняется: 10 − 20 даёт 10, а не 246
- работает с цветом
- сама совмещает снимки
> Вычитание uint8 идёт по модулю 256.
```

## Практика

````task
id: ai-ex-19-inspect
title: Протокол контроля
---
В строке ввода: номер детали (0–5) на `plates.png`, порог яркости и порог площади. Сделайте как в уроке: сгладьте весь лист `GaussianBlur` 3 × 3, эталон — `sheet[20:180, 20:180]`, найдите сдвиг `matchTemplate` (`TM_CCOEFF_NORMED`), сравните `absdiff` со строгим `>` и найдите связные пятна.

Пятна площадью **не меньше** порога — дефекты. Напечатайте `shift DX DY`, затем по дефекту в строке — `spot x y area`, где `x y` — центр пятна в координатах эталонной клетки 200 × 200 (центр из `connectedComponentsWithStats` плюс 20, округлить до целого), от крупного к мелкому. Последняя строка — `OK` или `NG`.
---starter
import numpy as np
import cv2

number, threshold, min_area = map(int, input().split())
sheet = cv2.GaussianBlur(cv2.imread("plates.png", cv2.IMREAD_GRAYSCALE), (3, 3), 0)
golden = sheet[20:180, 20:180]
---solution
import numpy as np
import cv2

number, threshold, min_area = map(int, input().split())
sheet = cv2.GaussianBlur(cv2.imread("plates.png", cv2.IMREAD_GRAYSCALE), (3, 3), 0)
golden = sheet[20:180, 20:180]
top, left = number // 3 * 200, number % 3 * 200
part = sheet[top:top + 200, left:left + 200]
_, _, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(part, golden, cv2.TM_CCOEFF_NORMED))
print("shift", x - 20, y - 20)
mask = (cv2.absdiff(part[y:y + 160, x:x + 160], golden) > threshold).astype(np.uint8)
count, _, stats, centres = cv2.connectedComponentsWithStats(mask)
spots = [(int(stats[i][4]), round(float(centres[i][0]) + 20), round(float(centres[i][1]) + 20))
         for i in range(1, count) if stats[i][4] >= min_area]
for area, cx, cy in sorted(spots, reverse=True):
    print("spot", cx, cy, area)
print("NG" if spots else "OK")
---tests
stdin: 1 20 20
stdout:
shift 3 -2
OK
===
stdin: 2 20 20
stdout:
shift -4 3
spot 86 56 120
NG
===
stdin: 2 35 5
stdout:
shift -4 3
spot 76 52 42
spot 91 58 5
NG
===
stdin: 3 20 20
stdout:
shift 2 4
spot 74 56 186
NG
===
stdin: 5 20 200
stdout:
shift 4 2
OK
---hint
Метка 0 в `connectedComponentsWithStats` — фон, начинайте с 1. Площадь — пятый столбец `stats`, центры — четвёртый результат.
````

````task
id: ai-ex-19-cost
title: Порог по цене ошибок
---
В первой строке ввода — цена пропуска и цена ложной тревоги (целые). Во второй — площади крупнейших пятен у годных деталей, в третьей — у бракованных. Деталь бракуют, если её площадь **не меньше** порога.

Переберите пороги от 1 до `наибольшая площадь + 1` и найдите порог с наименьшей суммарной ценой; при равенстве — наименьший порог. Напечатайте `limit L missed M alarms A cost C`.
---starter
miss_cost, alarm_cost = map(int, input().split())
good = [int(v) for v in input().split()]
bad = [int(v) for v in input().split()]
---solution
miss_cost, alarm_cost = map(int, input().split())
good = [int(v) for v in input().split()]
bad = [int(v) for v in input().split()]


def count(limit):
    return sum(v < limit for v in bad), sum(v >= limit for v in good)


def cost(limit):
    missed, alarms = count(limit)
    return missed * miss_cost + alarms * alarm_cost


best = min(range(1, max(good + bad) + 2), key=cost)
missed, alarms = count(best)
print("limit", best, "missed", missed, "alarms", alarms, "cost", cost(best))
---tests
stdin: 50 1\n0 0 2 3 9 5 1 12 9 14\n11 25 40 18 160 33 8 75
stdout:
limit 6 missed 0 alarms 4 cost 4
===
stdin: 1 1\n0 0 2 3 9 5 1 12 9 14\n11 25 40 18 160 33 8 75
stdout:
limit 15 missed 2 alarms 0 cost 2
===
stdin: 1 50\n0 0 2 3 9 5 1 12 9 14\n11 25 40 18 160 33 8 75
stdout:
limit 15 missed 2 alarms 0 cost 2
===
stdin: 5 1\n1 2 3\n10 20
stdout:
limit 4 missed 0 alarms 0 cost 0
---hint
`min(range(...), key=cost)` при равной цене возвращает первый, то есть наименьший порог.
````
