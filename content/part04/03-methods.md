---
id: str-methods
title: Методы строк
summary: Что такое метод; регистр — upper, lower, title, capitalize, swapcase, casefold; методы возвращают новую строку; strip, lstrip, rstrip, removeprefix, removesuffix; startswith и endswith; проверки isdigit, isalpha, isalnum, isspace, isupper; выравнивание center, ljust, rjust, zfill.
---

## Метод — функция строки

У строки есть свои функции — **методы**. Их вызывают через точку после строки: `строка.метод(аргументы)`. Метод работает с той строкой, у которой его вызвали:

```python
name = "ada lovelace"
print(name.upper())
print(name.title())
print(name.capitalize())
print("Hello".swapcase())
print("MiXeD".lower())
```

| Метод | Что делает |
|---|---|
| `upper()` | все буквы заглавные |
| `lower()` | все буквы строчные |
| `title()` | каждое слово с заглавной |
| `capitalize()` | первая буква заглавная, остальные строчные |
| `swapcase()` | регистр каждой буквы наоборот |

## Метод не меняет строку

Строки неизменяемы (урок 4.1), поэтому методы **возвращают новую строку**, а исходная остаётся прежней. Частая ошибка — вызвать метод и не сохранить результат:

```python
city = "riga"
city.upper()
print(city)
city = city.upper()
print(city)
```

Первый вызов создал строку `"RIGA"` и тут же её потерял. Чтобы изменение осталось, результат присваивают переменной.

## Сравнение без учёта регистра

Пользователь может ввести `Yes`, `YES` или `yes`. Чтобы сравнить, не глядя на регистр, обе стороны приводят к одному регистру:

```python stdin="YeS"
answer = input()
if answer.lower() == "yes":
    print("Confirmed")
else:
    print("Cancelled")
```

Для текстов на разных языках надёжнее `casefold()` — «сильный» `lower()`. Немецкая `ß` в нижнем регистре остаётся `ß`, а `casefold()` превращает её в `ss`:

```python
print("Straße".lower(), "Straße".casefold())
print("STRASSE".lower() == "Straße".lower())
print("STRASSE".casefold() == "Straße".casefold())
```

## Лишние пробелы

`strip()` убирает пробельные символы (пробелы, табуляции, переводы строки) в начале и в конце, `lstrip()` — только слева, `rstrip()` — только справа. Пробелы внутри строки остаются:

```python
raw = "   John  Smith   "
print("[" + raw.strip() + "]")
print("[" + raw.lstrip() + "]")
print("[" + raw.rstrip() + "]")
```

С аргументом `strip` убирает перечисленные **символы** (не подстроку!) с обоих концов:

```python
print("xxhixx".strip("x"))
print("www.example.com".strip("w.moc"))
```

Во втором примере с концов срезаются любые из символов `w`, `.`, `m`, `o`, `c`, пока не встретится другой символ. Чтобы убрать именно приставку или окончание целиком, есть `removeprefix` и `removesuffix`:

```python
url = "https://python.org"
print(url.removeprefix("https://"))
print("report.txt".removesuffix(".txt"))
print("report.txt".removesuffix(".csv"))
```

Если приставки нет, строка возвращается без изменений.

## Начало и конец

`startswith` и `endswith` проверяют начало и конец строки и возвращают `True` или `False`:

```python
filename = "photo.PNG"
print(filename.startswith("photo"))
print(filename.endswith(".png"))
print(filename.lower().endswith(".png"))
```

Вызовы можно соединять в цепочку: `filename.lower()` вернул новую строку, и у неё сразу вызван `endswith`.

## Проверки символов

Методы `is…` отвечают на вопрос «из чего состоит строка» и возвращают `True`, только если строка не пустая и **все** её символы подходят:

```python
print("2026".isdigit(), "-5".isdigit(), "3.14".isdigit())
print("Python".isalpha(), "Python3".isalpha())
print("Python3".isalnum(), "   ".isspace())
print("ABC".isupper(), "abc".islower())
print("".isdigit())
```

`"-5".isdigit()` — `False`: минус не цифра. Поэтому `isdigit()` годится для проверки «введено натуральное число или ноль», но не для отрицательных и дробных чисел (их проверку покажем в части 7 через исключения).

```python stdin="abc\n-3\n42"
text = input()
while not text.isdigit():
    print("Not a number:", text)
    text = input()
print("Got", int(text))
```

## Выравнивание

`center`, `ljust` и `rjust` дополняют строку до нужной ширины — пробелами или указанным символом. `zfill` дополняет нулями слева:

```python
print("[" + "menu".center(12) + "]")
print("[" + "menu".center(12, "*") + "]")
print("[" + "left".ljust(8) + "]")
print("[" + "right".rjust(8, ".") + "]")
print("42".zfill(5), "-42".zfill(5))
```

Если строка уже длиннее ширины, она возвращается целиком, без обрезки. То же умеют f-строки (урок 2.5): `f"{'menu':^12}"`.

```quiz
? Что напечатает `s = "hi"; s.upper(); print(s)`?
= hi
> Метод вернул новую строку, но её не сохранили.

? Чему равно `"  a b  ".strip()`?
+ "a b"
- "ab"
- "a b  "
> Пробелы внутри строки остаются.

? Что вернёт `"-7".isdigit()`?
+ False
- True
> Минус — не цифра.

? Что вернёт `"banana".strip("ab")`?
= n
> С концов срезаются любые из символов `a` и `b`, пока не встретится `n`.

? Какой метод уберёт ровно окончание `".txt"` и не тронет имя `"text.txt"`?
+ removesuffix(".txt")
- rstrip(".txt")
> `rstrip(".txt")` срезал бы символы `t`, `x`, `.` справа: получилось бы `"te"`.
```

## Практика

````task
id: py4-normalize-name
title: Аккуратное имя
---
В строке ввода — имя и фамилия, возможно с лишними пробелами по краям и в любом регистре: `   aDA   LoveLACE `. Между словами может быть несколько пробелов. Напечатайте `Ada Lovelace`: без пробелов по краям, слова через один пробел, каждое с заглавной.
---starter
raw = input()
---solution
raw = input()
first, last = raw.split()
print(first.capitalize() + " " + last.capitalize())
---tests
stdin:    aDA   LoveLACE 
stdout:
Ada Lovelace
===
stdin: alan turing
stdout:
Alan Turing
===
stdin: GRACE HOPPER
stdout:
Grace Hopper
---hint
`split()` без аргументов (урок 2.3) сам пропускает любые пробелы между словами и по краям.
````

````task
id: py4-password-check
title: Проверка пароля
---
В строке ввода — пароль. Он хороший, если в нём не меньше 8 символов, есть хотя бы одна цифра, одна заглавная и одна строчная буква. Напечатайте `strong` или перечислите, чего не хватает, — каждое на своей строке в таком порядке: `too short`, `no digit`, `no upper`, `no lower`.
---starter
password = input()
---solution
password = input()
has_digit = False
has_upper = False
has_lower = False
for ch in password:
    if ch.isdigit():
        has_digit = True
    elif ch.isupper():
        has_upper = True
    elif ch.islower():
        has_lower = True
ok = True
if len(password) < 8:
    print("too short")
    ok = False
if not has_digit:
    print("no digit")
    ok = False
if not has_upper:
    print("no upper")
    ok = False
if not has_lower:
    print("no lower")
    ok = False
if ok:
    print("strong")
---tests
stdin: Secret2026
stdout:
strong
===
stdin: abc
stdout:
too short
no digit
no upper
===
stdin: PASSWORD1
stdout:
no lower
===
stdin: 12345678
stdout:
no upper
no lower
---hint
Пройдите по символам и заведите три флага (урок 3.5); у каждого символа вызывайте `isdigit()`, `isupper()`, `islower()`.
````

````task
id: py4-price-table
title: Ценник
---
В трёх строках ввода — название товара, цена (дробное число) и количество. Напечатайте строку ровно из 30 символов: название слева, дополненное точками, а справа — сумма с двумя знаками после запятой, например `Coffee....................7.50`. Название не длиннее 15 символов.
---starter
name = input()
price = float(input())
qty = int(input())
---solution
name = input()
price = float(input())
qty = int(input())
total = f"{price * qty:.2f}"
print(name.ljust(30 - len(total), ".") + total)
---tests
stdin: Coffee\n2.5\n3
stdout:
Coffee....................7.50
===
stdin: Tea\n1.2\n10
stdout:
Tea......................12.00
===
stdin: Laptop\n1299.99\n1
stdout:
Laptop.................1299.99
---hint
Сначала сделайте строку суммы f-строкой (урок 2.5), потом дополните название точками до `30 - len(сумма)` методом `ljust`.
````
