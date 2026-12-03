---
id: try-except
title: Перехват исключений
summary: Исключение прерывает программу, а try/except перехватывает его; конкретный тип исключения; несколько except и кортеж типов; объект исключения через as; иерархия — ArithmeticError, LookupError, Exception; голый except и почему его избегают; проверка ввода в цикле через try.
---

## Ошибка не обязательно конец

В уроке 1.4 ошибка во время работы — **исключение** — останавливала программу и печатала traceback. Но многие ошибки ожидаемы: пользователь ввёл буквы вместо числа, файла нет, делитель ноль. Их можно **перехватить** и обработать:

```python stdin="abc"
text = input()
try:
    number = int(text)
    print("square:", number ** 2)
except ValueError:
    print("Not an integer:", text)
print("the program goes on")
```

- В блоке `try` — код, в котором может случиться исключение.
- Если оно случилось, остаток `try` **пропускается**, и выполняется блок `except` с подходящим типом.
- Если исключения не было, `except` пропускается.
- В обоих случаях программа продолжается после всей конструкции.

## Ловите конкретное

В `except` указывают **тип** исключения — тот, что стоит в последней строке traceback. Перехватывается только он; другие ошибки проходят дальше, как прежде:

```python error="ZeroDivisionError"
values = ["10", "0"]
try:
    result = int(values[0]) / int(values[1])
except ValueError:
    print("bad number")
```

Это правильно: `except ValueError` обещает обработать только «плохое число», а деление на ноль — другая проблема, о которой программа должна узнать.

## Несколько except

Для разных ошибок — разные блоки. Проверяются они по порядку; выполняется первый подходящий. Несколько типов с одинаковой обработкой перечисляют кортежем:

```python
def safe_ratio(a_text, b_text):
    try:
        return int(a_text) / int(b_text)
    except ValueError:
        return "not a number"
    except ZeroDivisionError:
        return "division by zero"


for a, b in [("6", "3"), ("6", "x"), ("6", "0")]:
    print(a, b, "->", safe_ratio(a, b))

data = {"a": [1, 2]}
for key, index in [("a", 1), ("b", 0), ("a", 5)]:
    try:
        print(data[key][index])
    except (KeyError, IndexError):
        print("no such item:", key, index)
```

## Объект исключения

`except Тип as e` связывает имя `e` с самим исключением. Его можно напечатать — получится сообщение, а `type(e).__name__` даст имя типа:

```python
for text in ["42", "4.2", ""]:
    try:
        print(int(text))
    except ValueError as e:
        print("error:", e)
```

## Иерархия исключений

Исключения образуют иерархию: например, `ZeroDivisionError` — частный случай `ArithmeticError`, а `KeyError` и `IndexError` — частные случаи `LookupError`. `except` по общему типу ловит и все частные:

```python
for key in ["x", 5]:
    try:
        if key == "x":
            {}["x"]
        else:
            [][5]
    except LookupError as e:
        print(type(e).__name__, "is a LookupError")
print(issubclass(ZeroDivisionError, ArithmeticError), issubclass(KeyError, LookupError))
```

Почти все исключения — потомки `Exception`. Поэтому `except Exception` ловит почти всё — и опечатку в имени переменной тоже. Пишите его только там, где действительно нужно «что бы ни случилось, продолжить» (например, в цикле обработки множества файлов), и обязательно сообщайте об ошибке.

Ещё хуже **голый** `except:` без типа: он ловит вообще всё, даже `KeyboardInterrupt` (Ctrl+C), и программу становится невозможно остановить. Не пишите его.

## Проверка ввода

В уроке 4.3 мы проверяли ввод `isdigit()` и не могли принять отрицательные и дробные числа. С `try` проверка простая и точная: пусть `float` сам решит, число ли это.

```python stdin="ten\n-\n-12.5"
while True:
    text = input()
    try:
        value = float(text)
        break
    except ValueError:
        print("Not a number:", repr(text))
print("Got", value)
```

Этот приём называют **EAFP** — «легче попросить прощения, чем разрешения» (*easier to ask forgiveness than permission*): не проверять всё заранее, а попробовать и обработать неудачу. В Python он принят чаще, чем предварительные проверки.

```quiz
? Что выполнится, если в `try` исключения не было?
+ весь try, затем код после конструкции; except пропускается
- try и except
- только except

? Перехватит ли `except ValueError` деление на ноль?
+ нет
- да
> Деление на ноль — ZeroDivisionError.

? Какой `except` поймает и `KeyError`, и `IndexError`?
+ except LookupError
- except KeyError
- except ArithmeticError

? Почему голый `except:` плох?
+ ловит всё, включая Ctrl+C и опечатки, и скрывает ошибки
- он медленный
- так нельзя писать
```

## Практика

````task
id: py7-sum-valid
title: Сумма того, что удалось прочитать
---
В строке ввода — значения через пробел; среди них есть не числа. Сложите все, что удаётся превратить в `float`, и напечатайте сумму с двумя знаками, а на второй строке — `skipped:` и пропущенные значения через пробел (или `skipped: none`).
---starter
parts = input().split()
---solution
parts = input().split()
total = 0.0
skipped = []
for p in parts:
    try:
        total += float(p)
    except ValueError:
        skipped.append(p)
print(f"{total:.2f}")
print("skipped:", " ".join(skipped) if skipped else "none")
---tests
stdin: 10 abc 2.5 -3 1e2 x7
stdout:
109.50
skipped: abc x7
===
stdin: 1 2 3
stdout:
6.00
skipped: none
===
stdin: only words here
stdout:
0.00
skipped: only words here
---rules
require /except ValueError/ Catch ValueError specifically.
forbid /isdigit|isnumeric|isdecimal/ Let float() decide what a number is.
---hint
`float` понимает и `-3`, и `2.5`, и `1e2` — проверять вручную не нужно.
````

````task
id: py7-safe-get
title: Безопасный доступ
---
Напишите функцию `get_path(data, *keys, default=None)`: она идёт по вложенным словарям и спискам по ключам/индексам и возвращает найденное значение, а если на каком-то шаге ключа или индекса нет (или значение не поддерживает `[]`), — `default`.
---starter
def get_path(data, *keys, default=None):
    pass


config = {"server": {"ports": [8080, 8443], "host": "localhost"}, "debug": True}
print(get_path(config, "server", "host"))
print(get_path(config, "server", "ports", 1))
print(get_path(config, "server", "ports", 5))
print(get_path(config, "client", "host", default="n/a"))
print(get_path(config, "debug", "level", default=0))
print(get_path(config))
---solution
def get_path(data, *keys, default=None):
    current = data
    for key in keys:
        try:
            current = current[key]
        except (KeyError, IndexError, TypeError):
            return default
    return current


config = {"server": {"ports": [8080, 8443], "host": "localhost"}, "debug": True}
print(get_path(config, "server", "host"))
print(get_path(config, "server", "ports", 1))
print(get_path(config, "server", "ports", 5))
print(get_path(config, "client", "host", default="n/a"))
print(get_path(config, "debug", "level", default=0))
print(get_path(config))
---tests
stdout:
localhost
8443
None
n/a
0
{'server': {'ports': [8080, 8443], 'host': 'localhost'}, 'debug': True}
---hint
`True["level"]` вызывает `TypeError` («объект не поддерживает индексацию»): поймайте его вместе с `KeyError` и `IndexError` кортежем.
````
