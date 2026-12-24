---
id: cv-features
title: Поиск образцов и точек
group: OpenCV
track: ai
summary: Шаблон, прямые и круги, углы, ключевые точки ORB и их сопоставление, гомография.
---

## cv2.matchTemplate, cv2.minMaxLoc — найти образец {#template}

```python norun
result = cv2.matchTemplate(image, templ, cv2.TM_CCOEFF_NORMED)
low, high, low_xy, high_xy = cv2.minMaxLoc(result)
```

Прикладывает образец к каждому месту. Результат меньше снимка: `(H − h + 1, W − w + 1)`; найденная точка — **левый верхний угол**. У `TM_CCOEFF_NORMED` лучшее — наибольшее (до 1), у `TM_SQDIFF` — наименьшее.

Образец должен быть того же размера и поворота. Наибольшее значение есть всегда, даже если образца на снимке нет, поэтому сравнивайте его с порогом. Урок — [Поиск по шаблону](#/l/ai-template).

```python
import cv2

sheet = cv2.imread("icons.png", cv2.IMREAD_GRAYSCALE)
icon = sheet[100:170, 90:150]
result = cv2.matchTemplate(sheet, icon, cv2.TM_CCOEFF_NORMED)
_, best, _, place = cv2.minMaxLoc(result)
print(result.shape, round(best, 3), place)
```

## cv2.HoughLinesP, cv2.HoughCircles — прямые и круги {#hough}

```python norun
lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold, minLineLength=0, maxLineGap=0)
circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, dp, minDist, param1=100, param2=100, minRadius=0, maxRadius=0)
```

- `HoughLinesP` получает **границы** (после `cv2.Canny`), возвращает отрезки `x1, y1, x2, y2`;
- `HoughCircles` получает **серый** снимок и сам ищет границы; возвращает `x, y, r`. `param1` — верхний порог Кэнни, `param2` — сколько точек должно «проголосовать»: меньше — больше кругов, в том числе ложных; `minDist` не даёт найти один круг дважды.

Не нашлось — вернётся `None`, а не пустой массив.

```python
import numpy as np
import cv2

img = np.zeros((120, 200), dtype=np.uint8)
cv2.circle(img, (60, 60), 30, 255, 2)
cv2.line(img, (120, 20), (190, 20), 255, 1)
circles = cv2.HoughCircles(img, cv2.HOUGH_GRADIENT, 1, 50, param1=100, param2=20, minRadius=20, maxRadius=40)
x, y, r = circles[0, 0]
print("circle near (60, 60):", bool(abs(x - 60) < 3 and abs(y - 60) < 3 and abs(r - 30) < 3))
lines = cv2.HoughLinesP(img, 1, np.pi / 180, 40, minLineLength=50, maxLineGap=2)
print("lines:", None if lines is None else len(lines))
print("nothing:", cv2.HoughLinesP(np.zeros_like(img), 1, np.pi / 180, 40))
```

## cv2.goodFeaturesToTrack, cv2.cornerHarris — углы {#corners}

```python norun
cv2.goodFeaturesToTrack(gray, maxCorners, qualityLevel, minDistance)
cv2.cornerHarris(np.float32(gray), blockSize=2, ksize=3, k=0.04)
```

Первая возвращает готовые точки `(n, 1, 2)`, от сильных к слабым; `qualityLevel` — доля от силы лучшего угла. Вторая — карту «угловатости», порог и отбор на вас. Урок — [Особые точки: углы](#/l/ai-corners).

```python
import numpy as np
import cv2

img = np.zeros((60, 80), dtype=np.uint8)
cv2.rectangle(img, (20, 15), (59, 44), 255, -1)
points = cv2.goodFeaturesToTrack(img, 10, 0.1, 5)
print(sorted(tuple(int(v) for v in p[0]) for p in points))
```

## cv2.cornerSubPix — угол точнее пикселя {#subpix}

```python norun
cv2.cornerSubPix(gray, corners, winSize, (-1, -1), criteria)
```

Уточняет уже найденные углы. `corners` — `float32`, **меняется на месте**: нужны старые — передайте копию. `winSize=(5, 5)` — окно 11 × 11; в него не должен попадать другой угол. `criteria=(3, 30, 0.001)` — остановиться после 30 шагов или при сдвиге меньше 0,001.

```python
import numpy as np
import cv2

big = np.zeros((400, 400), dtype=np.uint8)
big[:205, :213] = 255
big[205:, 213:] = 255                                  # a chessboard corner at (213, 205)
small = cv2.resize(big, (40, 40), interpolation=cv2.INTER_AREA)
corner = np.array([[[21, 20]]], dtype=np.float32)
exact = cv2.cornerSubPix(small, corner.copy(), (5, 5), (-1, -1), (3, 30, 0.001))
print("true:", 213 / 10 - 0.5, 205 / 10 - 0.5, "found:", exact.ravel().round(1))
```

## cv2.ORB_create, cv2.BFMatcher — ключевые точки и пары {#orb}

```python norun
orb = cv2.ORB_create(nfeatures=500)
keypoints, descriptors = orb.detectAndCompute(gray, None)
pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(d1, d2, k=2)
```

Находит узнаваемые точки и описывает каждую 256 битами; описания переживают поворот и небольшое изменение размера. ORB сравнивают **расстоянием Хэмминга**. Пары отсеивают тестом отношения: лучшая должна быть заметно ближе второй. На гладком снимке `descriptors` — `None`. Уроки: [ORB](#/l/ai-orb) и [Сопоставление точек](#/l/ai-matching).

```python
import cv2

card = cv2.imread("card.png", cv2.IMREAD_GRAYSCALE)
scene = cv2.imread("scene.png", cv2.IMREAD_GRAYSCALE)
orb = cv2.ORB_create(1000)
k1, d1 = orb.detectAndCompute(card, None)
k2, d2 = orb.detectAndCompute(scene, None)
pairs = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(d1, d2, k=2)
good = [a for a, b in pairs if a.distance < 0.75 * b.distance]
print(d1.shape[1], d1.dtype, "enough pairs:", len(good) > 30)
```

## cv2.findHomography — перспектива по многим парам {#homography}

```python norun
H, mask = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)
```

Нужно не меньше 4 пар. С `cv2.RANSAC` ошибочные пары отбрасываются: 5.0 — на сколько пикселей пара может отклониться; в `mask` единицами отмечены принятые. Без него одна грубая ошибка портит всё. Может вернуть `None` — проверяйте. Урок — [Гомография и RANSAC](#/l/ai-homography).

```python
import numpy as np
import cv2

rng = np.random.default_rng(0)
H_true = np.array([[1.1, 0.1, 20], [-0.05, 0.9, 10], [0.0002, 0.0001, 1]])
src = rng.uniform(0, 300, (40, 1, 2))
dst = cv2.perspectiveTransform(src, H_true)
dst[:10] = rng.uniform(0, 300, (10, 1, 2))                       # ten wrong pairs
H, mask = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
print("accepted:", int(mask.sum()), "wrong among them:", int(mask[:10].sum()))
print(np.allclose(H, H_true, atol=0.01))
```

## cv2.integral — суммы по прямоугольникам {#integral}

```python norun
s = cv2.integral(gray)
s[y2, x2] - s[y1, x2] - s[y2, x1] + s[y1, x1]
```

Таблица накопленных сумм, на строку и столбец больше снимка. По ней сумма в **любом** прямоугольнике `[y1:y2, x1:x2]` — четыре обращения, независимо от размера.

```python
import numpy as np
import cv2

img = np.arange(12, dtype=np.uint8).reshape(3, 4)
s = cv2.integral(img)
print(s.shape, s[3, 3] - s[1, 3] - s[3, 1] + s[1, 1], img[1:3, 1:3].sum())
```

## cv2.CascadeClassifier — детектор лиц Хаара {#cascade}

```python norun
cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
boxes = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
```

Быстрый, но находит только лица анфас и ошибается на похожих узорах. `minNeighbors` больше — меньше ложных находок. Если файл не найден, исключения нет: проверьте `cascade.empty()`.

```python
import cv2

cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
print("loaded:", not cascade.empty())
cv2.setLogLevel(0)                         # hide the message of OpenCV
print("wrong name:", cv2.CascadeClassifier("no_such_file.xml").empty())
```
