---
id: tuples
title: Кортежи и распаковка
summary: Кортеж — неизменяемая последовательность; круглые скобки и запятая, кортеж из одного элемента; распаковка, обмен значений, *rest; распаковка в for; когда кортеж, а когда список; структурные образцы match для последовательностей и словарей.
---

## Кортеж

**Кортеж** (`tuple`) — последовательность, которую нельзя изменить. Его пишут в круглых скобках через запятую:

```python
point = (3, 4)
rgb = (255, 128, 0)
print(point[0], rgb[-1], len(rgb))
print(rgb[:2])
print(128 in rgb)
```

Индексы, срезы, `in`, `len`, перебор — всё как у списка. Но менять нельзя: ни присвоить элементу, ни добавить.

```python error="TypeError"
point = (3, 4)
point[0] = 10
```

Кортеж создаёт **запятая**, а не скобки. Поэтому кортеж из одного элемента пишут с запятой в конце, а пустой — `()`:

```python
a = (5)
b = (5,)
c = 1, 2, 3
print(type(a), type(b), c)
print(len(()), len(b))
```

`(5)` — просто число в скобках.

## Распаковка

Значения кортежа (и любой последовательности) можно разложить по переменным одним присваиванием — слева столько имён, сколько элементов:

```python
point = (3, 4)
x, y = point
print(x, y)
name, age, city = ["Ann", 25, "Riga"]
print(name, city)
first, second = "ab"
print(second)
```

Справа тоже можно писать без скобок, поэтому обмен двух переменных — одна строка (урок 2.1): сначала собирается кортеж `(b, a)`, потом раскладывается.

```python
a, b = 1, 2
a, b = b, a
print(a, b)
```

Если число имён и элементов не совпадает — ошибка:

```python error="ValueError"
x, y = (1, 2, 3)
```

Имя со звёздочкой забирает «всё остальное» в список:

```python
first, *rest = [10, 20, 30, 40]
print(first, rest)
*init, last = "hello"
print(init, last)
head, *middle, tail = (1, 2, 3, 4, 5)
print(head, middle, tail)
```

## Распаковка в цикле

`enumerate` и `zip` (урок 5.2) дают кортежи, и `for` распаковывает их сразу. Так же перебирают список пар:

```python
cities = [("Riga", 605), ("Tartu", 97), ("Vilnius", 592)]
for name, population in cities:
    print(f"{name:8} {population:4} thousand")
```

## Кортеж или список

- **Список** — много однородных элементов, число которых меняется: оценки, имена, строки файла.
- **Кортеж** — запись фиксированной длины, где у каждого места свой смысл: точка `(x, y)`, цвет `(r, g, b)`, пара «имя, возраст».

Кортеж может быть ключом словаря (урок 5.4), а список — нет: ключ должен быть неизменяемым.

## Образцы в match

В уроке 3.6 `match` сравнивал значение с константами. С коллекциями `match` умеет больше: образец описывает **форму** значения и сразу распаковывает его.

```python
for command in [["go", "north"], ["take", "lamp", "key"], ["look"], ["dance", "x"], []]:
    match command:
        case ["look"]:
            print("You see a room.")
        case ["go", direction]:
            print("Going", direction)
        case ["take", *things]:
            print("Taking", ", ".join(things))
        case []:
            print("Say something.")
        case _:
            print("Unknown:", command)
```

Образец `["go", direction]` подходит только к последовательности **из двух** элементов, первый из которых — `"go"`; второй попадает в переменную `direction`. `*things` собирает остаток, как при распаковке.

Образец в фигурных скобках проверяет словарь (урок 5.4): нужны указанные ключи, остальные не мешают.

```python
events = [
    {"type": "click", "x": 10, "y": 20},
    {"type": "key", "key": "Enter"},
    {"type": "scroll"},
]
for event in events:
    match event:
        case {"type": "click", "x": x, "y": y}:
            print(f"click at ({x}, {y})")
        case {"type": "key", "key": key}:
            print("key", key)
        case {"type": other}:
            print("unhandled", other)
```

```quiz
? Что такое `(7)`?
+ число 7
- кортеж из одного элемента
- ошибка
> Кортеж из одного элемента пишут `(7,)`.

? Что будет в `rest` после `a, *rest = [1, 2, 3]`?
= [2, 3]

? Что будет при `x, y = [1, 2, 3]`?
+ ValueError: слишком много значений
- x = 1, y = 2
- x = 1, y = [2, 3]

? К какому значению подходит образец `case ["go", direction]:`?
+ ["go", "east"]
- ["go"]
- ["go", "east", "fast"]
- "go east"
> Строка не считается последовательностью в образцах match.
```

## Практика

````task
id: py5-min-max-pair
title: Минимум и максимум с позициями
---
В строке ввода — целые числа через пробел. Найдите наименьшее и наибольшее **одним проходом** и напечатайте `min X at I` и `max Y at J` (индексы первых вхождений). Храните лучший результат как кортеж `(значение, индекс)`.
---starter
numbers = input().split()
---solution
numbers = input().split()
lo = (int(numbers[0]), 0)
hi = (int(numbers[0]), 0)
for i, s in enumerate(numbers):
    x = int(s)
    if x < lo[0]:
        lo = (x, i)
    if x > hi[0]:
        hi = (x, i)
value, index = lo
print("min", value, "at", index)
value, index = hi
print("max", value, "at", index)
---tests
stdin: 4 -2 9 0 9 -2
stdout:
min -2 at 1
max 9 at 2
===
stdin: 5
stdout:
min 5 at 0
max 5 at 0
---rules
forbid /\bmin\(|\bmax\(/ Find both in one loop without min() and max().
---hint
`enumerate` даёт и индекс, и строку; кортеж `(x, i)` заменяют целиком, когда найдено число меньше (больше) сохранённого.
````

````task
id: py5-robot
title: Робот на плоскости
---
Робот стоит в точке `(0, 0)`. В строке ввода — команды через запятую: `up 3`, `down 1`, `left 2`, `right 5`, `jump X Y` (переместиться в точку). Выполните их с помощью `match` и напечатайте конечную точку как кортеж, а на второй строке — число непонятых команд `unknown N`.
---starter
commands = input().split(",")
x, y = 0, 0
---solution
commands = input().split(",")
x, y = 0, 0
unknown = 0
for command in commands:
    match command.split():
        case ["up", n]:
            y += int(n)
        case ["down", n]:
            y -= int(n)
        case ["left", n]:
            x -= int(n)
        case ["right", n]:
            x += int(n)
        case ["jump", nx, ny]:
            x, y = int(nx), int(ny)
        case _:
            unknown += 1
print((x, y))
print("unknown", unknown)
---tests
stdin: up 3, right 5, down 1, left 2
stdout:
(3, 2)
unknown 0
===
stdin: up 1, fly 9, jump -4 7, right 1, up
stdout:
(-3, 7)
unknown 2
---rules
require /match/ Dispatch commands with match.
---hint
`command.split()` превращает `" right 5"` в `["right", "5"]` (пробелы по краям не мешают); образец `["right", n]` распакует число в `n`.
````
