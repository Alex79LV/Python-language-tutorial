---
id: str-unicode
title: Unicode и коды символов
summary: Строка — последовательность кодовых точек Unicode; ord и chr; диапазоны букв и шифр Цезаря через коды; \u и \N в записи строк; символы вне латиницы и эмодзи; одна буква — разные записи, unicodedata.normalize; encode и UTF-8 — длина в байтах; upper меняет длину.
---

## Код каждого символа

Каждый символ строки — это **кодовая точка** Unicode: номер в общей таблице символов всех письменностей. `ord` даёт номер символа, `chr` — символ по номеру:

```python
print(ord("A"), ord("a"), ord("0"), ord(" "))
print(chr(65), chr(97), chr(8364))
print(ord("Ж"), ord("ā"), ord("€"))
```

Первые 128 номеров совпадают со старой таблицей ASCII: латинские буквы, цифры, знаки препинания. Именно по этим номерам сравниваются строки (урок 4.1): `"Z" < "a"`, потому что 90 < 97.

## Буквы подряд

Латинские буквы `a`–`z` идут в таблице подряд, поэтому номер буквы в алфавите — разность кодов:

```python
for ch in "python":
    print(ch, ord(ch) - ord("a"))
```

На этом построен шифр Цезаря: номер буквы сдвигают на `k` по кругу (остаток от деления на 26) и превращают обратно в символ.

```python
message = "Attack at Dawn"
k = 3
secret = ""
for ch in message:
    if "a" <= ch <= "z":
        secret += chr((ord(ch) - ord("a") + k) % 26 + ord("a"))
    elif "A" <= ch <= "Z":
        secret += chr((ord(ch) - ord("A") + k) % 26 + ord("A"))
    else:
        secret += ch
print(secret)
```

Проверка `"a" <= ch <= "z"` — цепочка сравнений (урок 3.1) по кодам символов. Метод `isalpha()` здесь не годится: он вернёт `True` и для `ж`, и для `ā`, а их сдвигать по латинскому алфавиту нельзя.

## Символ по номеру в записи строки

В строке символ можно задать его номером: `\u` и четыре шестнадцатеричные цифры, `\U` и восемь — или по официальному имени, `\N{…}`:

```python
print("é", "€", "\U0001F600")
print("\N{GREEK SMALL LETTER PI}", "\N{EURO SIGN}")
print(hex(ord("€")))
```

`hex` показывает номер в шестнадцатеричной записи — так коды пишут в таблицах Unicode (`U+20AC`).

## Длина — в символах

`len` считает кодовые точки, а не буквы на экране и не байты. Обычно это одно и то же — даже для кириллицы и эмодзи:

```python
for s in ["cat", "кот", "日本", "😀"]:
    print(repr(s), len(s))
```

Но в Unicode одну и ту же букву иногда можно записать двумя способами: готовым символом `é` или буквой `e` плюс отдельный знак ударения. На экране они одинаковы, а для Python — разные строки:

```python
composed = "café"
decomposed = "café"
print(composed, decomposed)
print(len(composed), len(decomposed))
print(composed == decomposed)
```

Перед сравнением такие строки приводят к одной форме функцией `normalize` из модуля `unicodedata`; форма `"NFC"` собирает буквы со знаками в готовые символы:

```python
import unicodedata

composed = "café"
decomposed = "café"
a = unicodedata.normalize("NFC", composed)
b = unicodedata.normalize("NFC", decomposed)
print(a == b, len(a), len(b))
print(unicodedata.name("é"))
```

## Байты и UTF-8

В файл или по сети строка уходит **байтами**. Способ превратить кодовые точки в байты — *кодировка*; самая распространённая — UTF-8. `encode` переводит строку в байты, `decode` — обратно:

```python
for s in ["cat", "кот", "€", "😀"]:
    data = s.encode("utf-8")
    print(repr(s), len(s), "chars,", len(data), "bytes")
print("кот".encode("utf-8"))
print(b"\xd0\xba\xd0\xbe\xd1\x82".decode("utf-8"))
```

UTF-8 тратит на латиницу 1 байт, на кириллицу — 2, на `€` — 3, на эмодзи — 4. Поэтому число символов и число байтов — разные вещи. Подробнее о кодировках файлов — в [уроке 9.3](#/l/encodings).

## Регистр может менять длину

`upper` и `lower` работают со всеми языками, но не всегда символ в символ: немецкая `ß` заглавными — две буквы `SS`.

```python
print("кот".upper(), "ÅSA".lower())
word = "straße"
print(word.upper(), len(word), len(word.upper()))
```

Поэтому длину и индексы строки считают **после** смены регистра, а не до.

```quiz
? Что напечатает `print(ord("b") - ord("a"))`?
= 1

? Что вернёт `chr(ord("A") + 2)`?
= C

? Сколько символов в строке `"кот"`?
= 3
> `len` считает символы, а не байты.

? Сколько байтов в `"кот".encode("utf-8")`?
= 6
> Кириллица в UTF-8 занимает 2 байта на букву.

? Почему `"café" == "café"` даёт `False`?
+ это разные последовательности кодовых точек, хотя на экране одинаковы
- одна из строк ошибочна
- сравнение строк учитывает шрифт
```

## Практика

````task
id: py4-caesar
title: Шифр Цезаря
---
В первой строке ввода — сдвиг `k` (целое, может быть отрицательным или больше 26), во второй — текст. Сдвиньте латинские буквы на `k` по кругу, сохраняя регистр; остальные символы оставьте как есть. Отрицательный сдвиг расшифровывает.
---starter
k = int(input())
text = input()
---solution
k = int(input())
text = input()
result = ""
for ch in text:
    if "a" <= ch <= "z":
        result += chr((ord(ch) - ord("a") + k) % 26 + ord("a"))
    elif "A" <= ch <= "Z":
        result += chr((ord(ch) - ord("A") + k) % 26 + ord("A"))
    else:
        result += ch
print(result)
---tests
stdin: 3\nHello, World!
stdout:
Khoor, Zruog!
===
stdin: -3\nKhoor, Zruog!
stdout:
Hello, World!
===
stdin: 29\nxyz
stdout:
abc
===
stdin: 1\nПривет, Zz
stdout:
Привет, Aa
---rules
require /ord/ Use ord() and chr().
---hint
Номер буквы в алфавите — `ord(ch) - ord("a")`; после сдвига возьмите остаток `% 26` и прибавьте `ord("a")` обратно.
````

````task
id: py4-digits-sum
title: Цифры через коды
---
В строке ввода — текст. Найдите в нём все цифры `0`–`9` и напечатайте их сумму, **не используя** `int()`: значение цифры — разность кодов `ord(ch) - ord("0")`. Если цифр нет, сумма 0.
---starter
text = input()
---solution
text = input()
total = 0
for ch in text:
    if "0" <= ch <= "9":
        total += ord(ch) - ord("0")
print(total)
---tests
stdin: a1b2c3
stdout:
6
===
stdin: Room 404, floor 9
stdout:
17
===
stdin: no digits
stdout:
0
---rules
forbid /\bint\(/ Compute digit values with ord(), without int().
---hint
Цифры идут в таблице подряд: код `"7"` на 7 больше кода `"0"`.
````

````task
id: py4-utf8-bytes
title: Символы и байты
---
В строке ввода — текст. Напечатайте три числа через пробел: число символов, число байтов в UTF-8 и число символов, которые в UTF-8 занимают больше одного байта (то есть с кодом 128 и больше).
---starter
text = input()
---solution
text = input()
wide = 0
for ch in text:
    if ord(ch) >= 128:
        wide += 1
print(len(text), len(text.encode("utf-8")), wide)
---tests
stdin: hello
stdout:
5 5 0
===
stdin: Привет!
stdout:
7 13 6
===
stdin: 5 € 😀
stdout:
5 10 2
---hint
`len(text.encode("utf-8"))` — длина в байтах; символ ASCII — код меньше 128.
````
