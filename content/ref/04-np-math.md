---
id: np-math
title: Поэлементные вычисления
group: NumPy
track: ai
summary: Арифметика и broadcasting, корень, экспонента и логарифм, округление, углы, сравнение с допуском.
---

Операции `+ - * / ** %` и функции этого раздела действуют на **каждый** элемент. Массивы разной формы подгоняются друг к другу по правилам broadcasting (урок [Broadcasting](#/l/ai-broadcasting)): формы сравнивают с конца, длины должны совпасть, или одна из них — 1.

## np.sqrt, np.exp, np.log, np.log2, np.log10 — корень, экспонента, логарифм {#exp}

`np.log` — натуральный логарифм. Вне области определения исключения **нет**: `np.sqrt(-1)` даёт `nan`, `np.log(0)` — `-inf`, и печатается предупреждение `RuntimeWarning` (в браузере — не печатается). Функции `math` принимают только одно число.

```python
import numpy as np

x = np.array([1.0, 4.0, 100.0])
print(np.sqrt(x), np.log10(x).round(3))
p = np.array([0.0, 0.5, 1.0])
print(np.log(np.maximum(p, 1e-12)).round(2))       # a guard against log(0)
```

## np.errstate — отключить предупреждение на время {#errstate}

```python norun
with np.errstate(divide="ignore", invalid="ignore"):
    ...
```

`divide` — деление на ноль, `invalid` — неопределённый результат (`0/0`), `over` — переполнение. Значение `"raise"` превращает предупреждение в исключение — удобно искать, где появился `nan`. В браузере предупреждений о вычислениях нет, и `"raise"` там не действует: искать придётся через `np.isfinite`.

```python
import numpy as np

hits, shots = np.array([3.0, 0.0, 5.0]), np.array([4.0, 0.0, 5.0])
with np.errstate(invalid="ignore"):
    rate = hits / shots
print(rate, np.nan_to_num(rate, nan=0.0))
```

## np.abs, np.sign — модуль и знак {#abs}

`np.abs` у знаковых целых не спасает от переполнения: модуль наименьшего числа `int8` (−128) в `int8` не помещается. А разность снимков `uint8` считайте в знаковом типе или через `cv2.absdiff`.

```python
import numpy as np

print(np.abs(np.array([-3, 0, 2])), np.sign(np.array([-3.5, 0, 2])))
a, b = np.array([10], dtype=np.uint8), np.array([20], dtype=np.uint8)
print(np.abs(a - b), np.abs(a.astype(np.int16) - b))
```

## np.maximum, np.minimum, np.clip — большее из двух, ограничить {#clip}

```python norun
np.maximum(a, b)
np.clip(a, low, high)
```

`np.maximum(a, b)` сравнивает **два массива** поэлементно, а `np.max(a)` ищет одно наибольшее в массиве: их часто путают. `np.clip` зажимает в границы; `None` — границы нет.

```python
import numpy as np

x = np.array([-2, 0.5, 300])
print(np.maximum(x, 0))
print(np.clip(x, 0, 255).astype(np.uint8))
print(np.clip(np.array([np.nan, 5.0]), 0, 1))       # nan stays nan
```

## np.round, np.floor, np.ceil, np.trunc — округление {#round}

```python norun
np.round(a, decimals=0)
```

Половина округляется **к чётному**: 0,5 → 0, 1,5 → 2, 2,5 → 2, как и в `round` языка Python. Тип остаётся дробным, для индексов добавьте `.astype(int)`. `decimals=-1` округляет до десятков.

```python
import numpy as np

print(np.round([0.5, 1.5, 2.5, -1.5]))
print(np.floor(-1.2), np.ceil(-1.2), np.trunc(-1.2))
print(np.round(1234.567, 1), np.round(1234.567, -2))
```

## np.sin, np.cos, np.arctan2, np.radians, np.degrees, np.hypot — углы и расстояния {#trig}

```python norun
np.arctan2(y, x)
np.hypot(dx, dy)
```

Углы — в **радианах**; переводят `np.radians` и `np.degrees`. `np.arctan2` принимает сначала `y`, потом `x`, знает четверть и не боится `x = 0`; результат от −π до π. `np.hypot` — длина вектора, `√(dx² + dy²)`.

```python
import numpy as np

print(np.sin(np.radians([0, 30, 90])).round(3))
dx, dy = np.array([1, 0, -1]), np.array([1, 2, 0])
print(np.degrees(np.arctan2(dy, dx)), np.hypot(dx, dy).round(3))
```

## np.cumsum, np.diff — накопленная сумма и разности соседей {#cumsum}

```python norun
np.cumsum(a, axis=None)
np.diff(a, n=1, axis=-1)
```

Обратные друг другу действия. `np.diff` возвращает на один элемент меньше. Без `axis` `np.cumsum` вытягивает таблицу в строку.

```python
import numpy as np

steps = np.array([3, 1, 4, 1], dtype=np.int64)
total = np.cumsum(steps)
print(total, np.diff(total))
print(np.diff(total, prepend=0))
```

## np.isnan, np.isfinite, np.nan_to_num — найти и убрать nan {#isnan}

`nan` не равен ничему, даже себе, поэтому `a == np.nan` всегда ложно. Ищут его `np.isnan`; `np.isfinite` отсеивает и `nan`, и бесконечности. Среднее без пропусков считает `np.nanmean`.

```python
import numpy as np

a = np.array([1.0, np.nan, 3.0, np.inf])
print(a == np.nan)
print(np.isnan(a), np.isfinite(a))
print(a[np.isfinite(a)].mean(), np.nanmean([1.0, np.nan, 3.0]))
```

## np.allclose, np.isclose, np.array_equal — сравнить массивы {#allclose}

```python norun
np.allclose(a, b, rtol=1e-05, atol=1e-08)
np.array_equal(a, b)
```

Дробные сравнивают с допуском: `|a − b| ≤ atol + rtol · |b|`. `np.isclose` отвечает по каждому элементу, `np.allclose` — одним словом. `np.array_equal` требует точного совпадения формы и значений. Для очень маленьких чисел (меньше `1e-8`) уменьшите `atol`: иначе всё «равно» нулю.

```python
import numpy as np

a = np.array([0.1 + 0.2, 1.0])
b = np.array([0.3, 1.0])
print(np.array_equal(a, b), np.allclose(a, b))
print(np.isclose(1e-10, 5e-10), np.isclose(1e-10, 5e-10, atol=0))
```
