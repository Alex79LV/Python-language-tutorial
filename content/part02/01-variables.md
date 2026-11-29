---
id: variables
title: Переменные и имена
summary: Присваивание, имя как ярлык на значение, новое значение у старого имени, правила имён и ключевые слова, ошибка NameError, несколько присваиваний в одной строке, константы.
---

## Присваивание

Программа работает с данными: ценами, именами, температурами. Чтобы значение можно было использовать дальше, ему дают **имя**. Строка вида `имя = значение` — **присваивание**:

```python
city = "Kazan"
population = 1_300_000
temperature = -7.5
print(city, population, temperature)
```

Знак `=` в Python — не «равно» из математики, а команда «**запомни** значение справа под именем слева». Сначала вычисляется правая часть, потом имя связывается с результатом:

```python
price = 120
count = 3
total = price * count
print("Total:", total)
```

Имя с присвоенным значением называют **переменной**. Её можно использовать везде, где можно написать само значение.

## Имя — это ярлык

Удобно представлять имя как **ярлык**, привязанный к значению. Новое присваивание перевешивает ярлык на другое значение, старое больше не связано с этим именем:

```python
score = 10
print(score)
score = 25
print(score)
score = score + 5        # take the current value, add 5, attach the label to the result
print(score)
```

Строка `score = score + 5` в математике бессмысленна, а в Python обычна: справа берётся **текущее** значение `score` (25), к нему прибавляется 5, и ярлык `score` перевешивается на 30.

Переменная в Python не привязана к типу: сейчас в ней число, потом можно положить строку. Это законно, но путает читателя — лучше так не делать.

```python
answer = 42
answer = "forty-two"
print(answer)
```

## Какими бывают имена

Правила (их проверяет Python):

- имя состоит из букв, цифр и знака подчёркивания `_`;
- имя **не начинается с цифры**: `2nd_place` — ошибка, `place_2` — можно;
- регистр важен: `total`, `Total` и `TOTAL` — три разных имени (урок 1.3);
- нельзя брать **ключевые слова** — слова, из которых строится сам язык: `if`, `for`, `class`, `True`…

```python
import keyword

print(len(keyword.kwlist), "keywords:")
print(keyword.kwlist)
```

Попытка назвать переменную ключевым словом — синтаксическая ошибка:

```python error="SyntaxError"
class = "9A"
```

Соглашения (их Python не проверяет, но по ним живут все — PEP 8, урок 1.3):

- имена переменных — маленькими буквами через подчёркивание: `max_speed`, `user_name` (*snake_case*);
- имя говорит, **что** хранится: `width` лучше, чем `w`, а `seconds_left` — лучше, чем `x2`;
- не называйте переменные как встроенные функции — `print`, `input`, `sum`, `max`: имя закроет функцию, и вызвать её станет нельзя.

## NameError

Если имя ещё не получило значения (или написано с опечаткой), Python останавливается с `NameError`:

```python error="NameError"
speed = 60
time = 2
distance = sped * time
print(distance)
```

Сообщение показывает строку и имя, а часто и подсказку «Did you mean: …?». Две частые причины: опечатка и порядок — переменную используют **раньше**, чем присвоили.

## Несколько присваиваний в одной строке

Через запятую можно присвоить сразу несколько имён — слева и справа столько же элементов:

```python
x, y, z = 1, 2, 3
print(x, y, z)

a = b = 0                 # both names get the same value
print(a, b)

left, right = "L", "R"
left, right = right, left # swap without a temporary variable
print(left, right)
```

Обмен значениями `a, b = b, a` работает, потому что Python сначала вычисляет **всю** правую часть, а потом раздаёт значения по именам.

## Константы

Значения, которые в программе не должны меняться, по соглашению называют **большими буквами**: `MAX_SPEED = 120`, `VAT_RATE = 0.2`. Python не запрещает их менять — это сигнал читателю. Такие имена делают формулы понятнее и позволяют поменять значение в одном месте:

```python
SECONDS_PER_MINUTE = 60
MINUTES_PER_HOUR = 60

hours = 3
seconds = hours * MINUTES_PER_HOUR * SECONDS_PER_MINUTE
print(hours, "hours =", seconds, "seconds")
```

```quiz
? Что делает строка `count = count + 1`?
+ берёт текущее значение count, прибавляет 1 и связывает имя count с результатом
- проверяет, равны ли две стороны
- вызывает ошибку: count не может быть равно count + 1
> В Python `=` — присваивание, а не равенство.

? Какое имя переменной допустимо?
- 2nd_place
+ place_2
- max-speed
- for
> Имя не начинается с цифры, не содержит `-` и не совпадает с ключевым словом.

? Что напечатает программа `a, b = 1, 2` и затем `a, b = b, a`, `print(a, b)`?
= 2 1
> Правая часть вычисляется целиком до присваивания.

? Почему переменную не стоит называть `print`?
+ имя закроет встроенную функцию print, и вызвать её станет нельзя
- это ключевое слово, будет SyntaxError
- имена из пяти букв запрещены
> print — не ключевое слово, а имя встроенной функции.
```

## Практика

````task
id: py2-swap
title: Поменять местами
---
В программе две переменные: `first = "tea"` и `second = "coffee"`. Поменяйте их значения местами **одной строкой**, не создавая третьей переменной, и напечатайте `first second`.
---starter
first = "tea"
second = "coffee"
# swap the values here

print(first, second)
---solution
first = "tea"
second = "coffee"
first, second = second, first
print(first, second)
---tests
stdout:
coffee tea
---rules
forbid /first\s*=\s*"coffee"/ Do not just write the other value: swap the variables.
require /first\s*,\s*second\s*=\s*second\s*,\s*first/ Swap with one multiple assignment.
---hint
Запись `a, b = b, a` вычисляет правую часть целиком, а потом раздаёт значения.
````

````task
id: py2-fix-names
title: Исправить имена
---
Программа считает площадь и периметр прямоугольника, но в ней три ошибки с именами: имя с цифрой в начале, имя с дефисом и опечатка. Исправьте имена (смысл и значения не меняйте), чтобы программа напечатала `area 12` и `perimeter 14`.
---starter
2width = 3
rect-height = 4
area = 2width * rect-height
perimeter = 2 * (2width + rect_hieght)
print("area", area)
print("perimeter", perimeter)
---solution
width = 3
rect_height = 4
area = width * rect_height
perimeter = 2 * (width + rect_height)
print("area", area)
print("perimeter", perimeter)
---tests
stdout:
area 12
perimeter 14
---hint
Имя не начинается с цифры и не содержит `-` (это минус). Сверьте написание имени высоты во всех строках.
````

````task
id: py2-seconds
title: Секунды в неделе
---
Заведите константы `SECONDS_PER_MINUTE`, `MINUTES_PER_HOUR`, `HOURS_PER_DAY`, `DAYS_PER_WEEK` и с их помощью посчитайте, сколько секунд в одной неделе. Напечатайте `seconds in a week: N`.
---starter
# define the constants here

---solution
SECONDS_PER_MINUTE = 60
MINUTES_PER_HOUR = 60
HOURS_PER_DAY = 24
DAYS_PER_WEEK = 7
seconds = SECONDS_PER_MINUTE * MINUTES_PER_HOUR * HOURS_PER_DAY * DAYS_PER_WEEK
print("seconds in a week:", seconds)
---tests
stdout:
seconds in a week: 604800
---rules
require /DAYS_PER_WEEK/ Use the named constants.
forbid /604800/ Compute the number, do not type it.
---hint
Перемножьте четыре константы.
````
