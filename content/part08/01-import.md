---
id: modules
title: Модули и import
summary: Модуль — файл с кодом; import, from ... import, as; где Python ищет модули; свой модуль из файла урока; модуль выполняется один раз; __name__ и if __name__ == "__main__"; dir и help; стандартная библиотека и сторонние пакеты.
---

## Модуль — файл с кодом

Программа из сотен строк не помещается в один файл. Код раскладывают по **модулям**: модуль — это просто файл `.py`, а его функции, переменные и классы можно использовать в другой программе, **импортировав** его. Мы уже делали это с `math`, `copy`, `operator`, `logging`:

```python
import math

print(math.sqrt(2))
print(math.pi)
print(math.floor(-2.5), math.ceil(-2.5))
```

`import math` создаёт имя `math`, а функции модуля доступны через точку: `math.sqrt`. Так имена разных модулей не путаются: `math.floor` и, например, `numpy.floor` — разные функции.

## Формы import

```python
from math import sqrt, pi
import statistics as st

print(sqrt(16), round(pi, 3))
print(st.mean([1, 2, 3, 4]))
```

- `from модуль import имя` — берёт имя прямо в программу, без точки;
- `import модуль as псевдоним` — короткое имя для модуля (так принято: `import numpy as np`).

Есть и `from math import *` — «всё из модуля». Так не пишут: непонятно, откуда взялось имя, и можно незаметно заслонить своё.

Импорты собирают в начале файла: сначала стандартная библиотека, потом сторонние пакеты, потом свои модули (PEP 8).

## Свой модуль

В этом уроке есть файл `geometry.py` — он виден на странице ниже и лежит рядом с программой. Его можно импортировать по имени файла без `.py`:

```file geometry.py
"""Small geometry helpers."""

import math

UNIT = "cm"


def circle_area(r):
    return math.pi * r * r


def distance(p, q):
    return math.hypot(q[0] - p[0], q[1] - p[1])


print("geometry module loaded")
```

```python
import geometry

print(geometry.UNIT)
print(round(geometry.circle_area(2), 2))
print(geometry.distance((0, 0), (3, 4)))
print(geometry.__doc__)
```

Python ищет модуль сначала в папке программы, потом в стандартной библиотеке и установленных пакетах (список — `sys.path`). Поэтому не называйте свои файлы как модули стандартной библиотеки: файл `random.py` рядом с программой заслонит настоящий `random`.

## Модуль выполняется один раз

При первом `import` Python **выполняет** весь файл модуля сверху вниз — поэтому напечаталось `geometry module loaded`. Повторный `import` того же модуля ничего не выполняет: модуль уже загружен и хранится в `sys.modules`.

```python
import geometry
import geometry
from geometry import distance

print(distance((1, 1), (4, 5)))
```

Строка про загрузку напечаталась один раз.

## `__name__` и `__main__`

Обычно модуль не должен ничего печатать при импорте. Но удобно, когда файл можно и импортировать, и запустить как программу — например, чтобы проверить его функции. Для этого есть переменная `__name__`: у запущенного файла она равна `"__main__"`, а у импортированного модуля — его имени.

```file temperature.py
def c_to_f(c):
    return c * 9 / 5 + 32


def f_to_c(f):
    return (f - 32) * 5 / 9


if __name__ == "__main__":
    # runs only when the file is started directly, not on import
    for c in [-40, 0, 100]:
        print(c, "C =", c_to_f(c), "F")
```

```python
import temperature

print(__name__)
print(temperature.__name__)
print(temperature.c_to_f(36.6))
```

Блок `if __name__ == "__main__":` не выполнился: `temperature` импортирован, его `__name__` — `"temperature"`. А у нашей программы `__name__` — `"__main__"`.

## Что есть в модуле

`dir(модуль)` перечисляет имена модуля, `help(функция)` печатает документацию (в учебнике — длинный текст, поэтому лучше короче: `функция.__doc__`):

```python
import math

names = [n for n in dir(math) if not n.startswith("_")]
print(len(names) > 40, names[:6])
print(math.gcd.__doc__.splitlines()[0])
```

## Стандартная библиотека и пакеты

**Стандартная библиотека** — сотни модулей, которые устанавливаются вместе с Python: математика, случайные числа, даты, файлы, сжатие, интернет. Девиз — «батарейки в комплекте». Следующие уроки этой части — обзор самых нужных.

**Сторонние пакеты** (NumPy, requests, pandas) ставят отдельно командой `pip install имя` из каталога PyPI. В браузерном учебнике пакеты ветки AI уже подготовлены; основной курс обходится стандартной библиотекой.

```quiz
? Как вызвать функцию `sqrt` после `import math`?
+ math.sqrt(9)
- sqrt(9)
- math(sqrt, 9)

? Сколько раз выполнится код модуля при трёх `import geometry` подряд?
= 1

? Чему равно `__name__` в файле, запущенном как программа?
+ "__main__"
- имени файла
- None

? Почему нельзя называть свой файл `random.py`?
+ он заслонит модуль random из стандартной библиотеки
- такое имя запрещено
- файл не запустится
```

## Практика

````task
id: py8-use-module
title: Модуль со статистикой
---
Файл `stats_tools.py` рядом с программой содержит функции `mean` и `median`, но в нём не хватает функции `mode(values)` — самого частого значения (при равенстве — меньшего). Допишите её в модуле. Программа импортирует модуль и печатает три характеристики для каждой строки ввода.
---file stats_tools.py
def mean(values):
    return sum(values) / len(values)


def median(values):
    s = sorted(values)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
---starter
import stats_tools


def mode(values):
    pass


stats_tools.mode = mode          # put your function into the module
for line in ["1 2 2 3 4", "5 1 5 1 3", "7"]:
    values = [int(s) for s in line.split()]
    print(stats_tools.mean(values), stats_tools.median(values), stats_tools.mode(values))
---solution
import stats_tools


def mode(values):
    counts = {}
    for v in values:
        counts[v] = counts.get(v, 0) + 1
    best = max(counts.values())
    return min(v for v in counts if counts[v] == best)


stats_tools.mode = mode          # put your function into the module
for line in ["1 2 2 3 4", "5 1 5 1 3", "7"]:
    values = [int(s) for s in line.split()]
    print(stats_tools.mean(values), stats_tools.median(values), stats_tools.mode(values))
---tests
stdout:
2.4 2 2
3.0 3 1
7.0 7 7
---hint
Посчитайте частоты словарём (урок 5.4), найдите наибольшую частоту и среди значений с ней возьмите `min`.
````

````task
id: py8-main-guard
title: Модуль и программа сразу
---
Программа ниже — одновременно модуль: в ней функция `word_count(text)`. Добавьте блок `if __name__ == "__main__":`, который читает строку ввода и печатает `words: N`. Проверка запускает файл как программу, поэтому блок должен сработать.
---starter
def word_count(text):
    return len(text.split())
---solution
def word_count(text):
    return len(text.split())


if __name__ == "__main__":
    print("words:", word_count(input()))
---tests
stdin: the quick brown fox
stdout:
words: 4
===
stdin:   one  
stdout:
words: 1
---rules
require /if\s+__name__\s*==/ Guard the program part with if __name__ == "__main__".
---hint
Внутри блока — обычный код программы: `print("words:", word_count(input()))`.
````
