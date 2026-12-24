---
id: cv-video
title: Видео и движение
group: OpenCV
track: ai
summary: Кадры с камеры и из файла, запись, вычитание фона, оптический поток, фильтр Калмана.
---

Урок — [Видео и слежение](#/l/ai-ind-tracking).

## cv2.VideoCapture, cv2.VideoWriter — читать и писать видео {#capture}

```python norun
import cv2

camera = cv2.VideoCapture(0)                       # a camera number or a file name
if not camera.isOpened():
    raise SystemExit("no camera")
fps = camera.get(cv2.CAP_PROP_FPS)
size = (int(camera.get(cv2.CAP_PROP_FRAME_WIDTH)), int(camera.get(cv2.CAP_PROP_FRAME_HEIGHT)))
writer = cv2.VideoWriter("out.avi", cv2.VideoWriter_fourcc(*"MJPG"), fps or 25, size)
while True:
    ok, frame = camera.read()
    if not ok:                                     # the end of the file or a lost camera
        break
    writer.write(frame)
camera.release()
writer.release()
```

- Нет камеры — исключения не будет: проверяйте `isOpened()` и `ok` **у каждого кадра**.
- `CAP_PROP_FPS` у камеры бывает 0 или неверным.
- `VideoWriter` молча пропускает кадры не того размера или не того типа (нужен цветной `uint8`).
- Камера копит кадры: если обработка медленная, `read()` отдаёт **старые**. Для станка читают в отдельном потоке и берут последний.

## cv2.createBackgroundSubtractorMOG2 — отделить движущееся {#mog2}

```python norun
subtractor = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=16, detectShadows=True)
mask = subtractor.apply(frame)
```

Сам учит фон и постепенно обновляет его. Камера должна стоять неподвижно. В маске 255 — движение, **127 — тень** (если `detectShadows=True`): берите `mask == 255`. Остановившийся предмет со временем станет фоном.

```python
import numpy as np
import cv2

rng = np.random.default_rng(0)
subtractor = cv2.createBackgroundSubtractorMOG2(history=50, detectShadows=False)
for t in range(40):
    frame = np.clip(90 + rng.normal(0, 3, (80, 160)), 0, 255).astype(np.uint8)
    if t >= 30:
        cv2.circle(frame, (20 + 3 * (t - 30), 40), 10, 220, -1)
    mask = subtractor.apply(frame)
x, y, w, h = cv2.boundingRect(cv2.medianBlur(mask, 5))         # the last frame, without specks
print("true centre 47, found", x + w // 2)
```

## cv2.calcOpticalFlowPyrLK — куда переехали точки {#lk}

```python norun
moved, status, error = cv2.calcOpticalFlowPyrLK(before, after, points, None, winSize=(21, 21), maxLevel=3)
```

Метод Лукаса — Канаде для **отдельных** точек, обычно из `cv2.goodFeaturesToTrack`; точки — `float32` `(n, 1, 2)`. Берите только те, где `status == 1`. Большие сдвиги помогает поймать `maxLevel`. По гладкому месту или вдоль прямой линии движение не определить. Поток для всех пикселей считает `cv2.calcOpticalFlowFarneback`.

```python
import numpy as np
import cv2

rng = np.random.default_rng(1)
before = cv2.GaussianBlur(rng.integers(0, 255, (100, 100), dtype=np.uint8), (7, 7), 0)
after = np.roll(before, (2, 3), axis=(0, 1))                  # 2 down, 3 right
points = cv2.goodFeaturesToTrack(before[20:80, 20:80], 20, 0.1, 5) + 20
moved, status, _ = cv2.calcOpticalFlowPyrLK(before, after, points, None)
print(np.median((moved - points)[status == 1], axis=0).round(1))
```

## cv2.phaseCorrelate — общий сдвиг двух снимков {#phase}

```python norun
(dx, dy), response = cv2.phaseCorrelate(np.float32(a), np.float32(b))
```

Сдвиг всего кадра с точностью до долей пикселя: дрожание камеры, лента. Только сдвиг, без поворота. `response` ближе к 1 — уверенный ответ.

```python
import numpy as np
import cv2

rng = np.random.default_rng(2)
a = cv2.GaussianBlur(rng.random((64, 64)).astype(np.float32), (5, 5), 0)
b = np.roll(a, (4, -6), axis=(0, 1))
(dx, dy), response = cv2.phaseCorrelate(a, b)
print(round(dx, 1), round(dy, 1), response > 0.5)
```

## cv2.KalmanFilter — предсказать и поправить {#kalman}

```python norun
kf = cv2.KalmanFilter(states, measurements)
prediction = kf.predict()
estimate = kf.correct(measurement)
```

Нужно задать матрицы `float32`: `transitionMatrix` — как состояние меняется за шаг, `measurementMatrix` — что из него видно, `processNoiseCov` — насколько движение непредсказуемо, `measurementNoiseCov` — насколько врёт измерение. `errorCovPost` по умолчанию нулевая — фильтр «уверен», что начальное состояние верно; если это не так, задайте большую.

Нет измерения — вызывайте только `predict()`. Измерение — столбец `float32`.

```python
import numpy as np
import cv2

kf = cv2.KalmanFilter(2, 1)                                   # position and speed; position is measured
kf.transitionMatrix = np.array([[1, 1], [0, 1]], np.float32)
kf.measurementMatrix = np.array([[1, 0]], np.float32)
kf.processNoiseCov = np.eye(2, dtype=np.float32) * 0.001
kf.measurementNoiseCov = np.array([[1]], np.float32)
kf.errorCovPost = np.eye(2, dtype=np.float32) * 100
for z in (0, 5, 10, 15, 20):
    kf.predict()
    state = kf.correct(np.array([[z]], np.float32))
print("speed", round(float(state[1, 0]), 1), "next", round(float(kf.predict()[0, 0]), 1))
```
