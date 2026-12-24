---
id: cv-camera
title: Камера, метки и коды
group: OpenCV
track: ai
summary: Калибровка и дисторсия, проекция точек, положение предмета, метки ArUco, QR-коды.
---

Обозначения: `K` — матрица камеры 3 × 3 (фокусное расстояние и центр в пикселях), `dist` — коэффициенты дисторсии `k1, k2, p1, p2, k3`, `rvec` и `tvec` — поворот и сдвиг предмета относительно камеры. Всё это по шагам — в уроках [Калибровка камеры](#/l/ai-ind-calib) и [Измерение в миллиметрах](#/l/ai-ind-measure).

## cv2.findChessboardCorners, cv2.findChessboardCornersSB — углы доски {#chessboard}

```python norun
found, corners = cv2.findChessboardCorners(gray, (cols, rows))
```

Размер — число **внутренних** углов, не клеток: у доски 10 × 7 клеток это `(9, 6)`. Доска должна быть видна целиком, со светлым полем вокруг. После неё нужен `cv2.cornerSubPix`; вариант `SB` новее и уточняет углы сам.

```python
import cv2

view = cv2.imread("calib.png", cv2.IMREAD_GRAYSCALE)[:480, :640]
print(cv2.findChessboardCorners(view, (9, 6))[0], cv2.findChessboardCorners(view, (10, 7))[0])
```

## cv2.calibrateCamera — параметры камеры по снимкам доски {#calibrate}

```python norun
rms, K, dist, rvecs, tvecs = cv2.calibrateCamera(object_points, image_points, (width, height), None, None)
```

`object_points` — список массивов `(n, 3)` `float32` в миллиметрах (`Z = 0`), `image_points` — список найденных углов, по элементу на снимок. Нужны **наклонные** положения доски, лучше 10–20. `rms` — средняя ошибка в пикселях; маленькая ошибка не доказывает, что калибровка верна. Полный пример — в уроке [Калибровка камеры](#/l/ai-ind-calib).

## cv2.undistort, cv2.undistortPoints — убрать дисторсию {#undistort}

```python norun
flat = cv2.undistort(img, K, dist)
points = cv2.undistortPoints(points, K, dist, P=K)
```

`undistortPoints` дешевле, если нужны только несколько точек. Без `P=K` она вернёт не пиксели, а координаты в долях фокусного расстояния — частая причина «странных маленьких чисел».

```python
import numpy as np
import cv2

K = np.array([[800, 0, 320], [0, 800, 240], [0, 0, 1]], dtype=np.float64)
dist = np.array([-0.3, 0.1, 0, 0, 0])
seen = np.array([[[600.0, 240.0]]])
print(cv2.undistortPoints(seen, K, dist, P=K).round(1), cv2.undistortPoints(seen, K, dist).round(3))
```

## cv2.projectPoints, cv2.Rodrigues — где точка окажется на снимке {#project}

```python norun
pixels, _ = cv2.projectPoints(points3d, rvec, tvec, K, dist)
R, _ = cv2.Rodrigues(rvec)
```

Прямая задача: из миллиметров — в пиксели. `rvec` — ось поворота, умноженная на угол в радианах; `cv2.Rodrigues` превращает его в матрицу 3 × 3 и обратно.

```python
import numpy as np
import cv2

K = np.array([[800, 0, 320], [0, 800, 240], [0, 0, 1]], dtype=np.float64)
points = np.array([[0, 0, 0], [50, 0, 0]], dtype=np.float64)                    # mm
pixels, _ = cv2.projectPoints(points, np.zeros(3), np.array([0.0, 0.0, 400.0]), K, None)
print(pixels.reshape(-1, 2))
print(cv2.Rodrigues(np.array([0, 0, np.pi / 2]))[0].round(3))
```

## cv2.solvePnP — где предмет относительно камеры {#solvepnp}

```python norun
ok, rvec, tvec = cv2.solvePnP(object_points, image_points, K, dist)
```

Обратная задача: по известным размерам предмета и точкам на снимке — его поворот и расстояние. Нужно не меньше 4 точек, порядок в обоих списках одинаковый. `tvec[2]` — расстояние вдоль оси камеры. Точность не выше точности калибровки.

```python
import numpy as np
import cv2

K = np.array([[800, 0, 320], [0, 800, 240], [0, 0, 1]], dtype=np.float64)
marker = np.array([[0, 0, 0], [40, 0, 0], [40, 40, 0], [0, 40, 0]], dtype=np.float64)          # mm
rvec, tvec = np.array([0.3, -0.2, 0.1]), np.array([10.0, -20.0, 500.0])
pixels, _ = cv2.projectPoints(marker, rvec, tvec, K, None)
ok, r, t = cv2.solvePnP(marker, pixels, K, None)
print(ok, t.ravel().round(1), np.allclose(r.ravel(), rvec, atol=0.001))
```

## cv2.aruco.ArucoDetector, cv2.aruco.getPredefinedDictionary, cv2.aruco.generateImageMarker — метки ArUco {#aruco}

```python norun
dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
corners, ids, rejected = cv2.aruco.ArucoDetector(dictionary).detectMarkers(gray)
marker = cv2.aruco.generateImageMarker(dictionary, number, side_px)
```

У каждой метки — четыре угла по часовой стрелке от её собственного левого верхнего. Если меток нет, `ids` — `None`. Вокруг метки нужно светлое поле. До OpenCV 4.7 вызов был другим: `cv2.aruco.detectMarkers(gray, dictionary)`.

```python
import numpy as np
import cv2

dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
page = np.full((200, 200), 255, dtype=np.uint8)
page[60:140, 50:130] = cv2.aruco.generateImageMarker(dictionary, 7, 80)
detector = cv2.aruco.ArucoDetector(dictionary)
corners, ids, _ = detector.detectMarkers(page)
print(ids.ravel(), corners[0][0].astype(int).tolist())
print(detector.detectMarkers(np.full_like(page, 255))[1])
```

## cv2.QRCodeDetector, cv2.QRCodeEncoder.create — QR-коды {#qr}

```python norun
text, points, straight = cv2.QRCodeDetector().detectAndDecode(img)
code = cv2.QRCodeEncoder.create().encode(text)
```

Не прочитался — пустая строка. Кодировщик рисует по пикселю на клетку: увеличьте с `INTER_NEAREST` и добавьте белое поле. Текст кода — чужой ввод, проверяйте его.

```python
import cv2

code = cv2.QRCodeEncoder.create().encode("PART-0042")
code = cv2.resize(code, None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST)
code = cv2.copyMakeBorder(code, 30, 30, 30, 30, cv2.BORDER_CONSTANT, value=255)
print(repr(cv2.QRCodeDetector().detectAndDecode(code)[0]))
print(repr(cv2.QRCodeDetector().detectAndDecode(code[:90])[0]))
```
