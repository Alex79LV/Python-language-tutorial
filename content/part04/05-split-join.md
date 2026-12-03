---
id: str-split-join
title: split и join
summary: split() по пробелам и split(sep) по разделителю — разница на пустых полях; maxsplit; результат — список, его перебор, len и индекс; join — обратная операция, только для строк; partition; splitlines; сборка строки через join вместо += .
---

## split: строка на части

`split()` без аргументов делит строку по **любым** пробельным символам и выбрасывает пустые куски — лишние пробелы не мешают:

```python
line = "  red   green blue  "
parts = line.split()
print(parts)
print(len(parts))
print(parts[0], parts[-1])
for word in parts:
    print(word.upper())
```

Результат — **список** строк (квадратные скобки при печати). Списки подробно разобраны в [уроке 5.1](#/l/lists), а пока хватит трёх приёмов, знакомых по строкам: `len`, индекс и перебор в `for`. В уроке 2.3 мы распаковывали результат сразу в переменные: `a, b = input().split()`.

## split(sep): по разделителю

С аргументом `split` делит строку **ровно** по указанному разделителю. Пустые куски тогда сохраняются — между двумя запятыми подряд стоит пустое поле:

```python
row = "Anna,25,,Riga"
print(row.split(","))
print("a, b, c".split(","))
print("a, b, c".split(", "))
print("2026-12-03".split("-"))
```

Разделитель — целая строка, а не набор символов: `split(", ")` режет по «запятая + пробел». Во втором примере пробелы остались в начале кусков — их снимает `strip()`.

Второй аргумент `maxsplit` ограничивает число разрезов; остаток строки идёт последним куском:

```python
command = "say Hello, how are you?"
print(command.split(" ", 1))
cmd, rest = command.split(" ", 1)
print(cmd, "->", rest)
```

## Суммы по строке

Частая задача: в строке несколько чисел, нужно их сложить. Каждый кусок — строка, её переводят в число:

```python stdin="12 7 -3 40"
total = 0
count = 0
for part in input().split():
    total += int(part)
    count += 1
print("count:", count, "sum:", total)
```

## join: части в строку

`join` — обратная операция: склеивает куски в одну строку, вставляя между ними строку-разделитель. Вызывают его **у разделителя**:

```python
words = "to be or not to be".split()
print(" ".join(words))
print("-".join(words))
print("".join(words))
print(", ".join("abc"))
```

`join` принимает любую последовательность строк — и список, и саму строку (`", ".join("abc")` перебирает её символы). Склеивает он **только строки**: числа сначала переводят в `str`.

```python error="TypeError"
print("+".join([1, 2, 3]))
```

Сообщение `sequence item 0: expected str instance, int found` говорит: нулевой элемент — число, а нужна строка.

## partition

`partition(sep)` делит строку по **первому** разделителю на три части: до него, сам разделитель и после. Если разделителя нет — вся строка, пустая и пустая:

```python
key, sep, value = "name=Ada Lovelace".partition("=")
print(key, "|", value)
key, sep, value = "no equals here".partition("=")
print(repr(key), repr(sep), repr(value))
```

По `sep` видно, нашёлся ли разделитель: пустая строка — нет. Для строк вида «ключ = значение» это удобнее, чем `split`, который в значении с `=` порежет лишнее.

## splitlines

`splitlines()` делит текст на строки по переводам строки:

```python
text = "first line\nsecond line\n\nfourth line"
lines = text.splitlines()
print(len(lines))
for i in range(len(lines)):
    print(i + 1, repr(lines[i]))
```

Пустая строка между двумя `\n` сохраняется — это третья строка текста.

## Сборка строки

Строку можно собирать `+=` в цикле, а можно складывать куски в список и склеить один раз через `join` — в больших программах так быстрее (каждый `+=` создаёт новую строку целиком). Пока списки не пройдены, `+=` вполне подходит; следите только за лишним разделителем в конце:

```python
result = ""
for word in "one two three".split():
    result += word.capitalize() + ", "
print(result)
print(result[:-2])
print(", ".join("one two three".title().split()))
```

`join` ставит разделитель только **между** кусками, поэтому лишней запятой в конце не бывает.

```quiz
? Сколько элементов в `"a,,b".split(",")`?
= 3
> Между запятыми — пустая строка.

? Сколько элементов в `"  a   b  ".split()`?
= 2
> Без аргумента пустые куски выбрасываются.

? Что напечатает `print("-".join("abc"))`?
= a-b-c

? Что будет при `"".join([1, 2])`?
+ TypeError: склеиваются только строки
- "12"
- "3"

? Что вернёт `"a=b=c".partition("=")`?
+ ('a', '=', 'b=c')
- ('a', 'b', 'c')
- ('a=b', '=', 'c')
> partition режет по первому разделителю.
```

## Практика

````task
id: py4-acronym
title: Аббревиатура
---
В строке ввода — название из нескольких слов (возможно, с лишними пробелами). Напечатайте аббревиатуру из первых букв слов заглавными: `portable network graphics` → `PNG`.
---starter
title = input()
---solution
title = input()
result = ""
for word in title.split():
    result += word[0].upper()
print(result)
---tests
stdin: portable network graphics
stdout:
PNG
===
stdin:   as   soon as  possible
stdout:
ASAP
===
stdin: Python
stdout:
P
---hint
`split()` без аргумента пропустит лишние пробелы; у каждого слова нужен символ `word[0]`.
````

````task
id: py4-csv-row
title: Строка таблицы
---
В строке ввода — запись через точку с запятой: имя, город и три оценки, например `Anna;Riga;8;9;10`. Вокруг полей могут быть пробелы. Напечатайте `Anna (Riga): 27, average 9.00`.
---starter
row = input()
---solution
row = input()
fields = row.split(";")
name = fields[0].strip()
city = fields[1].strip()
total = 0
for i in range(2, 5):
    total += int(fields[i])
print(f"{name} ({city}): {total}, average {total / 3:.2f}")
---tests
stdin: Anna;Riga;8;9;10
stdout:
Anna (Riga): 27, average 9.00
===
stdin:  Ben ; Tartu ; 7 ; 7 ; 8
stdout:
Ben (Tartu): 22, average 7.33
---hint
`split(";")` даст пять кусков; `int()` сам пропускает пробелы вокруг числа, а имя и город нужно очистить `strip()`.
````

````task
id: py4-reverse-words
title: Слова задом наперёд
---
В строке ввода — предложение. Напечатайте слова в обратном порядке через один пробел: `the quick brown fox` → `fox brown quick the`.
---starter
sentence = input()
---solution
sentence = input()
words = sentence.split()
print(" ".join(words[::-1]))
---tests
stdin: the quick brown fox
stdout:
fox brown quick the
===
stdin: hello
stdout:
hello
===
stdin:   spaces   everywhere  
stdout:
everywhere spaces
---hint
Срез `[::-1]` работает и для списка, который вернул `split()`; потом — `join`.
````
