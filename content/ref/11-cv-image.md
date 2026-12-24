---
id: cv-image
title: Снимок: чтение, цвет, размер
group: OpenCV
track: ai
summary: Открыть и сохранить, перевести цвет, изменить размер, повернуть, добавить поля.
---

В примерах подразумевается `import cv2`. Снимок в OpenCV — обычный массив NumPy `uint8` формы `(высота, ширина)` или `(высота, ширина, 3)`. Три отличия, на которых спотыкаются все:

- каналы идут в порядке **B, G, R**, а не R, G, B;
- в функциях точки и размеры — `(x, y)` и `(ширина, высота)`, а в индексах массива — `img[y, x]`;
- арифметика `uint8` в NumPy переполняется по кругу, а функции OpenCV зажимают результат в 0…255.

Начало — в уроке [Знакомство с OpenCV](#/l/ai-cv-basics).

## cv2.imread, cv2.imwrite — открыть и сохранить файл {#imread}

```python norun
img = cv2.imread(filename, flags=cv2.IMREAD_COLOR)
ok = cv2.imwrite(filename, img)
```

- `cv2.IMREAD_GRAYSCALE` — сразу в серый, `cv2.IMREAD_UNCHANGED` — как в файле, с прозрачностью и 16 битами.
- **Нет файла — нет исключения**: `imread` вернёт `None` (и напечатает предупреждение в stderr), а ошибка всплывёт позже в другом месте. Проверяйте сразу.
- На Windows имена с русскими буквами `imread` может не открыть: читайте байты и вызывайте `cv2.imdecode`.
- Формат выбирается по расширению. JPEG теряет детали — для измерений сохраняйте PNG.

```python
import cv2

img = cv2.imread("shapes.png")
gray = cv2.imread("shapes.png", cv2.IMREAD_GRAYSCALE)
print(img.shape, gray.shape, img.dtype)
cv2.setLogLevel(0)                         # hide the warning of OpenCV
print("missing file:", cv2.imread("no_such_file.jpg"))
```

## cv2.imdecode, cv2.imencode — снимок из байтов и в байты {#imdecode}

```python norun
img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
ok, buffer = cv2.imencode(".png", img)
```

Нужны, когда снимок пришёл по сети или путь к файлу содержит русские буквы. Байты файла читает `pathlib`: `Path(name).read_bytes()`.

```python
import numpy as np
import cv2

img = np.zeros((40, 60), dtype=np.uint8)
ok, buffer = cv2.imencode(".png", img)
back = cv2.imdecode(np.frombuffer(buffer.tobytes(), np.uint8), cv2.IMREAD_GRAYSCALE)
print(ok, buffer.tobytes()[1:4], np.array_equal(img, back))
```

## cv2.cvtColor — перевести цвет {#cvtcolor}

```python norun
cv2.cvtColor(src, code)
```

Частые коды: `COLOR_BGR2GRAY`, `COLOR_BGR2RGB` (перед matplotlib), `COLOR_BGR2HSV`, `COLOR_GRAY2BGR` (чтобы рисовать цветом на сером).

У `uint8` тон `H` в HSV — от 0 до **179**, а не до 360: градусы делят на два. `S` и `V` — 0…255. Перепутанный код (`RGB2HSV` вместо `BGR2HSV`) ошибки не даёт, но меняет местами красный и синий.

```python
import numpy as np
import cv2

red = np.array([[[0, 0, 255]]], dtype=np.uint8)            # B, G, R
print(cv2.cvtColor(red, cv2.COLOR_BGR2HSV), cv2.cvtColor(red, cv2.COLOR_BGR2GRAY))
print(cv2.cvtColor(red, cv2.COLOR_BGR2RGB))
```

## cv2.split, cv2.merge — каналы по отдельности {#split}

```python norun
b, g, r = cv2.split(img)
img = cv2.merge([b, g, r])
```

Один канал проще взять срезом: `img[:, :, 2]` — красный, без копирования.

```python
import numpy as np
import cv2

img = np.dstack([np.full((2, 2), v, np.uint8) for v in (10, 20, 30)])
b, g, r = cv2.split(img)
print(b[0, 0], g[0, 0], r[0, 0], np.array_equal(cv2.merge([b, g, r]), img))
```

## cv2.resize — изменить размер {#resize}

```python norun
cv2.resize(src, dsize, fx=0, fy=0, interpolation=cv2.INTER_LINEAR)
```

`dsize` — **(ширина, высота)**, наоборот по сравнению с `shape`. Либо `dsize=None` и множители `fx`, `fy`. Способ:

- уменьшение — `INTER_AREA`: усредняет, без ряби;
- увеличение — `INTER_LINEAR` или `INTER_CUBIC`;
- маски и метки — только `INTER_NEAREST`, иначе появятся значения, которых не было.

```python
import numpy as np
import cv2

mask = np.array([[0, 255], [255, 0]], dtype=np.uint8)
print(np.unique(cv2.resize(mask, (6, 6), interpolation=cv2.INTER_NEAREST)))
print(len(np.unique(cv2.resize(mask, (6, 6)))), "values after linear interpolation")
print(cv2.resize(np.zeros((480, 640)), (320, 240)).shape)
```

## cv2.flip, cv2.rotate — отразить и повернуть на 90° {#rotate}

```python norun
cv2.flip(src, flipCode)          # 1 left-right, 0 up-down, -1 both
cv2.rotate(src, cv2.ROTATE_90_CLOCKWISE)
```

Без потерь: пиксели только меняют места. Для другого угла нужен `cv2.warpAffine`.

```python
import numpy as np
import cv2

a = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.uint8)
print(cv2.flip(a, 1).tolist())
print(cv2.rotate(a, cv2.ROTATE_90_CLOCKWISE).tolist())
```

## cv2.copyMakeBorder — добавить поля {#border}

```python norun
cv2.copyMakeBorder(src, top, bottom, left, right, borderType, value=0)
```

`BORDER_CONSTANT` — цветом `value`, `BORDER_REPLICATE` — крайним пикселем, `BORDER_REFLECT_101` — отражением без повтора края (так поступают фильтры по умолчанию).

```python
import numpy as np
import cv2

a = np.array([[1, 2, 3]], dtype=np.uint8)
for kind in (cv2.BORDER_CONSTANT, cv2.BORDER_REPLICATE, cv2.BORDER_REFLECT_101):
    print(cv2.copyMakeBorder(a, 0, 0, 2, 2, kind, value=9)[0])
```
