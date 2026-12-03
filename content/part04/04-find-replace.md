---
id: str-find
title: Поиск и замена
summary: find и rfind возвращают индекс или −1, index — ValueError; поиск с позиции и все вхождения в цикле; count — непересекающиеся вхождения; replace с ограничением числа замен; цепочка замен; шифр подстановки через find.
---

## find: где подстрока

`s.find(sub)` возвращает индекс, с которого `sub` **впервые** входит в `s`, или `-1`, если не входит. `rfind` ищет последнее вхождение:

```python
text = "banana"
print(text.find("an"))
print(text.rfind("an"))
print(text.find("x"))
print(text.find("b"))
```

`-1` — сигнал «не найдено», а не индекс последнего символа. Ошибка новичка — сразу брать срез по результату `find`:

```python
email = "no-at-sign.com"
at = email.find("@")
print("user:", email[:at])
```

Строки нет, а программа «работает» и печатает мусор: `email[:-1]` — всё, кроме последнего символа. Результат `find` проверяют, прежде чем им пользоваться:

```python
email = "anna@example.com"
at = email.find("@")
if at == -1:
    print("no @ in", email)
else:
    print("user:", email[:at])
    print("domain:", email[at + 1:])
```

Метод `index` делает то же, но при неудаче вызывает ошибку `ValueError` — так проблема не пройдёт незамеченной:

```python error="ValueError"
print("banana".index("x"))
```

Если нужно только узнать, есть ли подстрока, без индекса, проще `in` (урок 4.1).

## Все вхождения

Второй аргумент `find` — откуда начинать поиск. Чтобы найти все вхождения, ищут снова и снова, каждый раз сразу за найденным:

```python
text = "the cat sat on the mat with the hat"
word = "the"
pos = text.find(word)
while pos != -1:
    print("found at", pos)
    pos = text.find(word, pos + 1)
```

Цикл заканчивается, когда `find` вернул `-1`. Начинать следующий поиск надо с `pos + 1`, а не с `pos` — иначе тот же индекс найдётся снова, и цикл станет бесконечным.

## count

`count` считает вхождения подстроки. Вхождения не перекрываются: после найденного счёт продолжается за ним.

```python
print("banana".count("a"))
print("banana".count("an"))
print("aaaa".count("aa"))
print("Mississippi".lower().count("s"))
```

В `"aaaa"` подстрока `"aa"` начинается с индексов 0, 1 и 2, но `count` насчитает 2: после пары с индекса 0 поиск идёт с индекса 2. Если перекрытия нужны, считают циклом, сдвигаясь на один символ (задача ниже).

## replace

`s.replace(old, new)` возвращает новую строку, где **все** вхождения `old` заменены на `new`. Третий аргумент ограничивает число замен (слева направо):

```python
s = "one two one two one"
print(s.replace("one", "1"))
print(s.replace("one", "1", 2))
print(s.replace(" ", ""))
print(s.replace("three", "3"))
```

Замена на пустую строку удаляет подстроку. Если `old` не встречается, строка возвращается без изменений — ошибки нет.

## Цепочки замен и их порядок

Замены можно выполнять одну за другой, но порядок важен: следующая замена видит результат предыдущей.

```python
s = "cat and dog"
print(s.replace("cat", "dog").replace("dog", "cat"))
```

Хотели поменять кошку и собаку местами, а получили двух кошек: вторая замена заменила и ту собаку, что появилась после первой. Обмен делают через временную метку, которой в тексте точно нет:

```python
s = "cat and dog"
s = s.replace("cat", "#").replace("dog", "cat").replace("#", "dog")
print(s)
```

## Шифр подстановки

`find` помогает переводить символы по таблице: номер символа в одной строке — номер замены в другой. Так работает шифр Цезаря со сдвигом 3:

```python
plain = "abcdefghijklmnopqrstuvwxyz"
shifted = "defghijklmnopqrstuvwxyzabc"
message = "attack at dawn"
secret = ""
for ch in message:
    i = plain.find(ch)
    if i == -1:
        secret += ch
    else:
        secret += shifted[i]
print(secret)
```

Символы, которых нет в таблице (пробелы), остаются как есть. В уроке 4.7 тот же шифр будет короче — через коды символов.

```quiz
? Что вернёт `"hello".find("l")`?
= 2
> Первое вхождение.

? Что вернёт `"hello".find("z")`?
+ -1
- None
- ValueError
> `find` при неудаче возвращает −1; ошибку даёт `index`.

? Чему равно `"aaaa".count("aa")`?
= 2
> Вхождения не перекрываются.

? Что напечатает `print("a-b-c".replace("-", "", 1))`?
= ab-c
> Заменено только первое вхождение.

? Почему поиск всех вхождений продолжают с `pos + 1`, а не с `pos`?
+ с `pos` найдётся то же вхождение, и цикл не кончится
- с `pos` будет IndexError
- разницы нет
```

## Практика

````task
id: py4-overlap-count
title: Вхождения с перекрытием
---
В первой строке ввода — текст, во второй — образец (непустой). Напечатайте, сколько раз образец встречается в тексте, **считая перекрывающиеся** вхождения (в `aaaa` образец `aa` встречается 3 раза), а на второй строке — индексы начала вхождений через пробел (или `none`).
---starter
text = input()
pattern = input()
---solution
text = input()
pattern = input()
count = 0
positions = ""
pos = text.find(pattern)
while pos != -1:
    count += 1
    positions += str(pos) + " "
    pos = text.find(pattern, pos + 1)
print(count)
if count == 0:
    print("none")
else:
    print(positions.rstrip())
---tests
stdin: aaaa\naa
stdout:
3
0 1 2
===
stdin: banana\nana
stdout:
2
1 3
===
stdin: hello\nxyz
stdout:
0
none
---rules
forbid /\.count\(/ count() skips overlapping matches; use find in a loop.
---hint
Ищите `find` с позиции `pos + 1` — так находятся и перекрывающиеся вхождения.
````

````task
id: py4-censor
title: Цензор
---
В первой строке ввода — текст, во второй — запрещённое слово. Замените каждое вхождение слова (с учётом регистра) на звёздочки той же длины и напечатайте текст. В последней строке напечатайте `replaced N` — сколько было замен.
---starter
text = input()
bad = input()
---solution
text = input()
bad = input()
n = text.count(bad)
print(text.replace(bad, "*" * len(bad)))
print("replaced", n)
---tests
stdin: this darn printer, darn it\ndarn
stdout:
this **** printer, **** it
replaced 2
===
stdin: all clean here\nbad
stdout:
all clean here
replaced 0
---hint
`count` скажет, сколько замен будет, а `replace` сделает их все; замена — строка звёздочек длины `len(bad)`.
````

````task
id: py4-between
title: Текст в скобках
---
В строке ввода — текст, в котором может быть фрагмент в квадратных скобках: `Price [EUR] per unit`. Напечатайте содержимое первых скобок. Если открывающей скобки нет или после неё нет закрывающей, напечатайте `no brackets`.
---starter
text = input()
---solution
text = input()
start = text.find("[")
if start == -1:
    print("no brackets")
else:
    end = text.find("]", start + 1)
    if end == -1:
        print("no brackets")
    else:
        print(text[start + 1:end])
---tests
stdin: Price [EUR] per unit
stdout:
EUR
===
stdin: a [b] c [d]
stdout:
b
===
stdin: no brackets here
stdout:
no brackets
===
stdin: broken [bracket
stdout:
no brackets
===
stdin: empty [] pair
stdout:

---hint
Закрывающую скобку ищите `find("]", start + 1)` — начиная после открывающей.
````
