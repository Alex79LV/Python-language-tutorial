---
id: regex
title: Регулярные выражения
summary: Шаблон текста; re.search, re.fullmatch, re.findall; классы символов \d \w \s и [...]; квантификаторы * + ? {n,m}; якоря ^ $ и \b; сырые строки для шаблонов; жадность и ленивое .*?; флаги IGNORECASE и MULTILINE; когда хватает методов строк.
---

## Шаблон вместо точного текста

Методы строк (урок 4.4) ищут **точный** текст. А как найти «любое число», «слово с заглавной буквы» или «адрес почты»? Для этого есть **регулярные выражения** — язык шаблонов текста, модуль `re`:

```python
import re

text = "Order 4521 shipped on 2026-12-03, total 89.90 EUR"
print(re.search(r"\d+", text))
print(re.search(r"\d+", text).group())
print(re.findall(r"\d+", text))
print(re.search(r"\d{4}-\d{2}-\d{2}", text).group())
```

- `re.search(шаблон, текст)` — первое место, где шаблон подходит, как объект `Match` (или `None`); `.group()` — найденный текст.
- `re.findall` — список всех совпадений.
- `\d` — любая цифра, `+` — «один или больше раз», `{4}` — «ровно 4 раза».

Шаблоны пишут в **сырых строках** `r"..."` (урок 4.6): обратная косая черта в них — часть шаблона, а не escape-последовательность Python.

## Символы и классы

| Запись | Что подходит |
|---|---|
| `.` | любой символ, кроме перевода строки |
| `\d` | цифра |
| `\w` | буква, цифра или `_` (в том числе кириллица) |
| `\s` | пробельный символ |
| `\D`, `\W`, `\S` | всё, кроме цифр / букв / пробелов |
| `[aeiou]` | один из перечисленных |
| `[a-z0-9]` | символ из диапазонов |
| `[^0-9]` | любой, кроме перечисленных |
| `\.` | сама точка (особые символы экранируют) |

```python
import re

print(re.findall(r"[aeiou]", "regular expression"))
print(re.findall(r"\w+", "Hello, мир! It's 2026."))
print(re.findall(r"[A-Z]\w*", "Ann met Ben in Riga"))
print(re.findall(r"\d+\.\d+", "pi 3.14, e 2.718, n 42"))
```

## Сколько раз

| Квантификатор | Повторений |
|---|---|
| `*` | 0 и больше |
| `+` | 1 и больше |
| `?` | 0 или 1 (необязательный) |
| `{3}` | ровно 3 |
| `{2,4}` | от 2 до 4 |

```python
import re

for s in ["color", "colour", "colouur"]:
    print(s, bool(re.fullmatch(r"colou?r", s)))
for code in ["LV-1050", "LV-105", "lv-1050", "LV-10500"]:
    print(code, bool(re.fullmatch(r"LV-\d{4}", code)))
```

`re.fullmatch` требует, чтобы шаблону подходила **вся** строка — так проверяют формат ввода. `re.search` нашёл бы шаблон и внутри более длинной строки.

## Якоря

Якоря отмечают **место**, а не символ: `^` — начало строки, `$` — конец, `\b` — граница слова:

```python
import re

text = "cat catalog concat cat."
print(re.findall(r"cat", text))
print(re.findall(r"\bcat\b", text))
print(re.findall(r"^\w+", text), re.findall(r"\w+\.$", text))
```

`\bcat\b` находит только отдельное слово `cat`, а не часть `catalog`.

## Жадность

Квантификаторы **жадные**: берут как можно больше. Это частая неожиданность при поиске «от и до»:

```python
import re

html = "<b>bold</b> and <i>italic</i>"
print(re.findall(r"<.+>", html))
print(re.findall(r"<.+?>", html))
print(re.findall(r"<[^>]+>", html))
```

`.+` захватил всё от первого `<` до последнего `>`. Знак `?` после квантификатора делает его **ленивым** — минимальным. Ещё надёжнее — класс «всё, кроме `>`».

## Флаги

Флаги меняют поведение шаблона: `re.IGNORECASE` — без учёта регистра, `re.MULTILINE` — `^` и `$` работают для каждой строки текста:

```python
import re

log = """INFO start
error disk full
Error network down
INFO stop"""
print(re.findall(r"^error.*$", log, re.MULTILINE))
print(re.findall(r"^error.*$", log, re.MULTILINE | re.IGNORECASE))
print(len(re.findall(r"^\w+", log, re.M)))
```

## Когда хватает строк

Регулярные выражения мощные, но читаются трудно. Если задачу решают методы строк — `in`, `startswith`, `split`, `replace`, `isdigit` (уроки 4.3–4.5), — лучше они. Регулярные выражения нужны, когда шаблон действительно **переменный**: «цифры, потом дефис, потом ещё цифры». И для разбора сложных форматов (HTML, JSON) есть специальные модули — регулярные выражения там ненадёжны.

```quiz
? Что найдёт `re.findall(r"\d+", "a1b22c333")`?
+ ['1', '22', '333']
- ['1', '2', '2', '3', '3', '3']
- 6

? Чем `re.fullmatch` отличается от `re.search`?
+ fullmatch требует совпадения всей строки, search ищет где угодно
- ничем
- fullmatch находит все совпадения

? Что означает `?` в `colou?r`?
+ символ u необязателен
- любой символ
- ленивый поиск

? Почему `<.+>` в «<b>x</b>» захватывает всё?
+ квантификатор + жадный и берёт как можно больше
- точка не подходит к >
- так работает findall
```

## Практика

````task
id: py12-validate
title: Проверка форматов
---
Напишите функции `is_plate(s)` — номер машины вида `AB-1234` (две заглавные латинские буквы, дефис, 4 цифры), `is_time(s)` — время `ЧЧ:ММ` в 24-часовом формате (00:00–23:59) и `is_hex_color(s)` — цвет `#` и 3 или 6 шестнадцатеричных цифр (регистр любой). Используйте `re.fullmatch`.
---starter
import re


def is_plate(s):
    pass


def is_time(s):
    pass


def is_hex_color(s):
    pass


for f, samples in [(is_plate, ["AB-1234", "ab-1234", "AB-123", "ABC-1234"]),
                   (is_time, ["00:00", "09:30", "23:59", "24:00", "7:15", "12:60"]),
                   (is_hex_color, ["#fff", "#A1B2C3", "#abcd", "fff", "#12345g"])]:
    print(f.__name__, [s for s in samples if f(s)])
---solution
import re


def is_plate(s):
    return re.fullmatch(r"[A-Z]{2}-\d{4}", s) is not None


def is_time(s):
    return re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", s) is not None


def is_hex_color(s):
    return re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", s) is not None


for f, samples in [(is_plate, ["AB-1234", "ab-1234", "AB-123", "ABC-1234"]),
                   (is_time, ["00:00", "09:30", "23:59", "24:00", "7:15", "12:60"]),
                   (is_hex_color, ["#fff", "#A1B2C3", "#abcd", "fff", "#12345g"])]:
    print(f.__name__, [s for s in samples if f(s)])
---tests
stdout:
is_plate ['AB-1234']
is_time ['00:00', '09:30', '23:59']
is_hex_color ['#fff', '#A1B2C3']
---rules
require /fullmatch/ Check the whole string with re.fullmatch.
---hint
Часы 00–23 — это «0 или 1 и любая цифра» или «2 и цифра от 0 до 3»: `([01]\d|2[0-3])`. Вертикальная черта — «или», скобки ограничивают её действие.
````

````task
id: py12-extract
title: Вытащить данные из текста
---
Из текста письма достаньте все суммы в евро (числа вида `12`, `12.5` или `1,250.00` перед словом `EUR` или знаком `€` после числа через пробел или без) и все даты в формате `ДД.ММ.ГГГГ`. Напечатайте суммы как числа с двумя знаками и их сумму, затем даты в формате ISO `ГГГГ-ММ-ДД`.
---starter
import re

text = """Invoice from 03.12.2026: hosting 1,250.00 EUR, domain 12 EUR,
support 89.9€ (paid 15.11.2026). Next payment due 01.01.2027: 1,250.00 EUR."""
---solution
import re

text = """Invoice from 03.12.2026: hosting 1,250.00 EUR, domain 12 EUR,
support 89.9€ (paid 15.11.2026). Next payment due 01.01.2027: 1,250.00 EUR."""
amounts = [float(m.replace(",", "")) for m in re.findall(r"(\d[\d,]*(?:\.\d+)?)\s?(?:EUR|€)", text)]
print([f"{a:.2f}" for a in amounts])
print(f"total {sum(amounts):.2f}")
dates = re.findall(r"\b(\d{2})\.(\d{2})\.(\d{4})\b", text)
print([f"{y}-{m}-{d}" for d, m, y in dates])
---tests
stdout:
['1250.00', '12.00', '89.90', '1250.00']
total 2601.90
['2026-12-03', '2026-11-15', '2027-01-01']
---rules
require /re\.findall/ Extract the values with re.findall.
---hint
Если в шаблоне есть группы в скобках, `findall` возвращает только их содержимое (урок 12.5): `(\d{2})\.(\d{2})\.(\d{4})` даёт кортежи (день, месяц, год). Группа `(?:...)` объединяет без захвата.
````
