---
id: np-random
title: Случайные числа
group: NumPy
track: ai
summary: Генератор с зерном, целые и дробные числа, нормальное распределение, выбор и перемешивание.
---

Всё начинается с генератора `rng = np.random.default_rng(seed)`. Старые функции `np.random.rand`, `np.random.seed` ещё встречаются в чужом коде; в новом берите генератор: он быстрее, а его состояние не общее на всю программу.

## np.random.default_rng — генератор {#rng}

```python norun
rng = np.random.default_rng(seed=None)
```

С одним и тем же зерном последовательность всегда одна и та же — опыт можно повторить. Без зерна каждый запуск даёт новые числа. Создавайте генератор **один раз** в начале программы: если создавать его с тем же зерном в цикле, числа будут повторяться.

```python
import numpy as np

print(np.random.default_rng(7).integers(0, 100, 5))
print(np.random.default_rng(7).integers(0, 100, 5))
rng = np.random.default_rng(7)
print(rng.integers(0, 100, 3), rng.integers(0, 100, 2))
```

## rng.integers, rng.random, rng.uniform — равномерно {#integers}

```python norun
rng.integers(low, high, size=None, endpoint=False)
rng.random(size=None)
rng.uniform(low, high, size=None)
```

`integers` — целые, `high` **не входит** (как в `range`; `random.randint` из стандартной библиотеки его включает). `random` — дробные от 0 до 1, `uniform` — от `low` до `high`.

```python
import numpy as np

rng = np.random.default_rng(1)
dice = rng.integers(1, 7, size=1000)
print(dice.min(), dice.max(), np.bincount(dice)[1:].sum())
print(rng.random((2, 2)).shape, rng.uniform(20, 30, 3).round(1))
```

## rng.normal — нормальное распределение {#normal}

```python norun
rng.normal(loc=0.0, scale=1.0, size=None)
```

`loc` — среднее, `scale` — **стандартное отклонение** (не дисперсия). Так моделируют шум измерений. Около 68 % чисел отстоят от среднего не дальше `scale`, 95 % — не дальше `2·scale`.

```python
import numpy as np

rng = np.random.default_rng(3)
size = rng.normal(50, 0.1, 10_000)
print(size.mean().round(2), size.std().round(2))
print((np.abs(size - 50) < 0.2).mean().round(2))
```

## rng.choice — случайный выбор {#choice}

```python norun
rng.choice(a, size=None, replace=True, p=None)
```

По умолчанию — **с возвращением**: один элемент может выпасть дважды. Для выбора без повторов нужно `replace=False`. `p` — вероятности, их сумма должна быть 1.

```python
import numpy as np

rng = np.random.default_rng(5)
parts = np.array(["A", "B", "C", "D", "E"])
sample = rng.choice(parts, 3, replace=False)
print(len(set(sample.tolist())), "different parts")
often = rng.choice(["ok", "bad"], 1000, p=[0.9, 0.1])
print((often == "bad").mean().round(1))
```

## rng.permutation, rng.shuffle — перемешать {#permutation}

```python norun
rng.permutation(x)       # a new array
rng.shuffle(x)           # in place, returns None
```

`rng.permutation(n)` с числом даёт перемешанные номера `0 … n−1`: ими одинаково переставляют данные и ответы. Перемешать их по отдельности — классическая ошибка: пары распадутся.

```python
import numpy as np

rng = np.random.default_rng(0)
x = np.array([10, 20, 30, 40], dtype=np.int64)
y = x // 10
order = rng.permutation(len(x))
print(sorted(order.tolist()), np.array_equal(x[order], y[order] * 10))
```
