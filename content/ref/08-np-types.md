---
id: np-types
title: Типы, байты, файлы
group: NumPy
track: ai
summary: Тип элементов и его смена, переполнение, границы типов, биты и байты, сохранение и чтение.
---

## a.dtype, a.astype — узнать и сменить тип {#dtype}

```python norun
a.dtype
a.astype(np.float32)
```

Все элементы массива — одного типа. `astype` возвращает **копию**. Дробные при переводе в целые обрезаются в сторону нуля, а не округляются: сначала `np.round`. Числа вне диапазона дают мусор — сначала `np.clip`.

| Тип | Что хранит |
|---|---|
| `np.uint8` | 0…255 — пиксели |
| `np.int32`, `np.int64` | целые |
| `np.float32` | около 7 цифр — нейросети, OpenCV |
| `np.float64` | около 16 цифр — по умолчанию |
| `bool` | маски |

```python
import numpy as np

x = np.array([1.9, -1.9, 254.7])
print(x.astype(np.int64), np.round(x).astype(np.int64))
print(np.clip(np.round(x), 0, 255).astype(np.uint8))
print(np.float32(0.1) == np.float64(0.1), float(np.float32(0.1)))
```

## np.iinfo, np.finfo — границы типов и переполнение {#iinfo}

```python norun
np.iinfo(np.uint8).max
np.finfo(np.float32).eps
```

Целые переполняются **молча**: результат берётся по модулю. С `uint8` это случается постоянно — складывайте снимки в более широком типе. У дробных `eps` — разница между 1 и следующим числом, `tiny` — наименьшее обычное положительное.

```python
import numpy as np

a = np.array([200, 100], dtype=np.uint8)
print(a + a, a.astype(np.int64) + a)
print(np.iinfo(np.int16).min, np.iinfo(np.int16).max)
print(np.finfo(np.float32).eps, np.finfo(np.float64).eps)
```

## np.frombuffer, a.tobytes — массив и сырые байты {#bytes}

```python norun
np.frombuffer(data, dtype=np.uint8)
a.tobytes()
```

Разобрать ответ прибора или кусок файла без цикла. Порядок байтов указывают в типе: `"<u2"` — `uint16`, младший байт первым, `">u2"` — старший первым (так в Modbus). Массив из `np.frombuffer` только для чтения: чтобы менять, сделайте `.copy()`.

```python
import numpy as np

answer = bytes([0x01, 0x02, 0xFF, 0xFE])
print(np.frombuffer(answer, dtype=np.uint8))
print(np.frombuffer(answer, dtype=">u2"), np.frombuffer(answer, dtype=">i2"))
print(np.array([258], dtype=">u2").tobytes())
```

## np.unpackbits, np.packbits — байты и биты {#bits}

```python norun
np.unpackbits(a, axis=None, bitorder="big")
```

Вход — только `uint8`. По умолчанию старший бит — первый; для входов ПЛК, где бит 0 — первый, нужно `bitorder="little"`.

```python
import numpy as np

port = np.array([0b00000101], dtype=np.uint8)
print(np.unpackbits(port))
bits = np.unpackbits(port, bitorder="little")
print(bits, np.flatnonzero(bits))
print(np.packbits(bits, bitorder="little"))
```

## np.save, np.load, np.savez_compressed — свой формат файлов {#save}

```python norun
np.save("a.npy", a)
np.savez_compressed("data.npz", x=x, y=y)
```

`.npy` — один массив, `.npz` — несколько с именами. Тип и форма сохраняются точно. Файлы из чужих рук не открывайте с `allow_pickle=True`: это выполнение чужого кода.

```python
import numpy as np

x, y = np.eye(2, dtype=np.float32), np.array([1, 0], dtype=np.uint8)
np.savez_compressed("data.npz", x=x, y=y)
with np.load("data.npz") as data:
    print(sorted(data.files), data["x"].dtype, data["y"])
```

## np.loadtxt, np.genfromtxt, np.savetxt — текстовые таблицы {#loadtxt}

```python norun
np.loadtxt(fname, delimiter=None, skiprows=0, usecols=None)
np.genfromtxt(fname, delimiter=None, skip_header=0)
```

`fname` — имя файла или список строк. `np.loadtxt` требует, чтобы каждая ячейка была числом, `np.genfromtxt` заменяет пропуски на `nan`. Таблицы с текстом и датами удобнее читать модулем `csv` или pandas.

```python
import numpy as np

lines = ["time,temp", "0,20.5", "1,21.0", "2,"]
print(np.loadtxt(lines[:3], delimiter=",", skiprows=1))
print(np.genfromtxt(lines, delimiter=",", skip_header=1))
```
