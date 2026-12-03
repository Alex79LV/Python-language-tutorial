---
id: sets
title: Множества
summary: Множество — уникальные элементы без порядка; set() и {1, 2}; пустое множество; add, discard, remove; in за O(1); объединение, пересечение, разность, симметрическая разность; подмножество; порядок элементов не гарантирован — печатать sorted; frozenset.
---

## Только уникальные

**Множество** (`set`) хранит элементы **без повторов** и **без порядка**. Его пишут в фигурных скобках или делают функцией `set()` из любой последовательности — повторы при этом исчезают:

```python
numbers = {3, 1, 3, 2, 1}
print(len(numbers), sorted(numbers))
letters = set("mississippi")
print(sorted(letters))
words = "to be or not to be".split()
print(len(words), len(set(words)))
```

У множества нет индексов: «третий элемент множества» не имеет смысла. Порядок, в котором Python **печатает** множество строк, меняется от запуска к запуску (урок A 3.4 объясняет почему). Поэтому множество для вывода превращают в отсортированный список: `sorted(s)`.

Пустое множество — только `set()`: запись `{}` означает пустой **словарь**.

```python
empty = set()
print(type(empty), type({}))
```

## Добавление и удаление

```python
tags = {"python", "code"}
tags.add("tutorial")
tags.add("python")
print(sorted(tags))
tags.discard("code")
tags.discard("missing")
print(sorted(tags))
```

`add` уже имеющегося элемента ничего не меняет. `discard` удаляет элемент, если он есть, а `remove` при отсутствии даёт `KeyError`.

## Быстрая проверка

Главное достоинство множества — `in` за `O(1)`, как поиск ключа в словаре, а не за `O(n)`, как в списке (урок A 1.3). Если по большому набору много раз проверяют «есть ли», его делают множеством:

```python
stop_words = set("a an the and or of to in".split())
text = "the history of the art of programming in a nutshell"
useful = []
for w in text.split():
    if w not in stop_words:
        useful.append(w)
print(useful)
```

## Операции над множествами

| Операция | Запись | Результат |
|---|---|---|
| объединение | `a \| b` | элементы из `a` или из `b` |
| пересечение | `a & b` | элементы, которые есть и в `a`, и в `b` |
| разность | `a - b` | элементы `a`, которых нет в `b` |
| симметрическая разность | `a ^ b` | элементы ровно одного из двух |

```python
python_fans = {"Ann", "Ben", "Cid", "Dan"}
java_fans = {"Cid", "Dan", "Eve"}
print("both:", sorted(python_fans & java_fans))
print("any:", sorted(python_fans | java_fans))
print("only python:", sorted(python_fans - java_fans))
print("exactly one:", sorted(python_fans ^ java_fans))
```

Сравнения проверяют вложение: `a <= b` — все элементы `a` есть в `b` (подмножество).

```python
required = {"name", "email"}
form = {"name", "email", "phone"}
print(required <= form)
print(required - {"name"} <= {"phone"})
```

## frozenset

Множество изменяемо, поэтому не может быть ключом словаря или элементом другого множества. Неизменяемый вариант — `frozenset`:

```python
pair = frozenset({"Ann", "Ben"})
meetings = {pair: "Monday"}
print(meetings[frozenset({"Ben", "Ann"})])
```

Порядок элементов не важен: `{"Ann", "Ben"}` и `{"Ben", "Ann"}` — одно и то же множество.

```quiz
? Сколько элементов в `set("hello")`?
= 4
> h, e, l, o — повторы исчезают.

? Что создаёт `{}`?
+ пустой словарь
- пустое множество

? Что даёт `{1, 2, 3} & {2, 3, 4}`?
+ {2, 3}
- {1, 2, 3, 4}
- {1, 4}

? Почему множество строк печатают через `sorted`?
+ порядок элементов множества строк меняется от запуска к запуску
- иначе будет ошибка
- sorted убирает повторы
```

## Практика

````task
id: py5-common-letters
title: Общие буквы
---
В двух строках ввода — два слова. Напечатайте три строки: буквы, которые есть в обоих словах; буквы только первого; буквы только второго. Буквы — без повторов, в алфавитном порядке, слитно; пустой результат — `-`. Регистр не учитывается.
---starter
a = input()
b = input()
---solution
a = set(input().lower())
b = set(input().lower())
for part in (a & b, a - b, b - a):
    text = "".join(sorted(part))
    print(text if text else "-")
---tests
stdin: Python\nTyphoon
stdout:
hnopty
-
-
===
stdin: Listen\nsilver
stdout:
eils
nt
rv
===
stdin: abc\nxyz
stdout:
-
abc
xyz
===
stdin: same\nmeas
stdout:
aems
-
-
---hint
`set(word)` — множество букв; `sorted` вернёт список букв по алфавиту, `"".join` склеит его.
````

````task
id: py5-first-repeat
title: Первый повтор
---
В строке ввода — целые числа через пробел. Найдите первое число, которое уже встречалось раньше, и напечатайте его и индекс второго вхождения: `7 at 4`. Если повторов нет — `all unique`. Решение — за один проход с множеством увиденных чисел.
---starter
numbers = input().split()
---solution
numbers = input().split()
seen = set()
answer = "all unique"
for i, s in enumerate(numbers):
    x = int(s)
    if x in seen:
        answer = f"{x} at {i}"
        break
    seen.add(x)
print(answer)
---tests
stdin: 3 7 1 9 7 3
stdout:
7 at 4
===
stdin: 1 2 3
stdout:
all unique
===
stdin: 5 5
stdout:
5 at 1
---rules
require /set\(\)/ Remember the numbers you have seen in a set.
---hint
Проверка `x in seen` для множества — `O(1)`; для списка она была бы `O(n)`, и всё решение — `O(n²)`.
````
