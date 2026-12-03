---
id: try-else-finally
title: else и finally
summary: Полная форма try — except, else, finally; else выполняется, только если исключения не было; finally — всегда, даже при return и непойманном исключении; порядок выполнения; в try — только опасный код; return в finally заглушает исключение; LBYL и EAFP.
---

## Полная форма

```python norun
try:
    ...   # code that may fail
except SomeError:
    ...   # runs if SomeError happened in try
else:
    ...   # runs if nothing happened in try
finally:
    ...   # runs always, whatever happened
```

Схема — [try-except-else-finally](#/flow/finally); краткая форма — [try-except](#/flow/try).

## else

Блок `else` выполняется, только если в `try` **не было** исключения. Зачем он, если код можно дописать в конец `try`? Чтобы в `try` остался только код, ошибку которого мы ждём. Иначе `except` перехватит и ошибку из «благополучного» продолжения — а её мы не ждали и обработаем неправильно:

```python
def parse_and_invert(text):
    try:
        x = float(text)
    except ValueError:
        return "not a number"
    else:
        return 1 / x          # a ZeroDivisionError here is NOT a "not a number" case


print(parse_and_invert("4"))
print(parse_and_invert("four"))
try:
    parse_and_invert("0")
except ZeroDivisionError as e:
    print("caller sees:", e)
```

Деление на ноль не было замаскировано под «не число» — оно дошло до вызывающего.

## finally

Блок `finally` выполняется **всегда**: была ошибка или нет, перехвачена она или нет, даже если в `try` сработал `return`. В нём освобождают ресурсы: закрывают файлы и соединения, возвращают настройки.

```python
def divide(a, b):
    print(f"divide({a}, {b})")
    try:
        return a / b
    except ZeroDivisionError:
        print("  cannot divide by zero")
        return None
    finally:
        print("  finally runs")


print(divide(1, 4))
print(divide(1, 0))
```

Если исключение не перехвачено, `finally` всё равно выполнится, а исключение полетит дальше:

```python error="KeyError"
settings = {"mode": "fast"}
try:
    print("using", settings["speed"])
finally:
    print("cleanup done")
```

Для файлов вместо `try`/`finally` обычно пишут `with` (часть 9) — он делает то же короче.

## Порядок выполнения

```python
for text in ["8", "x"]:
    print("--- input", repr(text))
    try:
        print("try: start")
        n = int(text)
        print("try: converted", n)
    except ValueError:
        print("except: bad input")
    else:
        print("else: no error, n * 2 =", n * 2)
    finally:
        print("finally: always")
```

## Ловушка: return в finally

`return` внутри `finally` заменяет результат функции и **гасит** летящее исключение — ошибка пропадает бесследно. Python 3.14 даже предупреждает об этом (`SyntaxWarning`). В `finally` только убирают за собой, не возвращают значения.

```python norun
def risky():
    try:
        return 1 / 0
    finally:
        return "ok"     # the ZeroDivisionError silently disappears
```

## Проверить заранее или попробовать

Два стиля:

- **LBYL** (*look before you leap*, «смотри, прежде чем прыгать») — проверить все условия до действия: `if key in d:`;
- **EAFP** (урок 7.1) — попробовать и обработать исключение: `try: d[key]`.

```python
stock = {"apple": 3}

# LBYL
if "pear" in stock:
    print(stock["pear"])
else:
    print("LBYL: no pear")

# EAFP
try:
    print(stock["pear"])
except KeyError:
    print("EAFP: no pear")
```

Для словарей есть третий путь — `get` (урок 5.4). EAFP хорош, когда исключение — редкость или когда условие сложно проверить заранее (число ли строка, существует ли файл в момент открытия). LBYL — когда «плохой» случай обычен и проверка простая.

```quiz
? Когда выполняется `else` в try?
+ только если в try не было исключения
- если исключение было перехвачено
- всегда

? Выполнится ли `finally`, если в `try` сработал `return`?
+ да
- нет
- только если было исключение

? Почему не стоит писать весь код в `try`?
+ except может перехватить ошибку, которой не ждали, и обработать её неправильно
- try медленный
- так нельзя

? Что делает `return` внутри `finally`?
+ заменяет результат и гасит исключение — так писать не надо
- ничего особенного
- вызывает ошибку
```

## Практика

````task
id: py7-parse-config
title: Разбор настроек
---
Напишите функцию `parse_setting(line)` для строк вида `ключ=число`. Она возвращает кортеж `(ключ, число)` с целым числом; для строки без `=` — `("error", "no '='")`; для нечислового значения — `("error", "bad value")`. Используйте `try`/`except`/`else`: в `try` — только преобразование `int(...)`.
---starter
def parse_setting(line):
    pass


for line in ["width=640", "height = 480", "depth", "mode=fast", "x=-3"]:
    print(repr(line), parse_setting(line))
---solution
def parse_setting(line):
    key, sep, value = line.partition("=")
    if not sep:
        return "error", "no '='"
    try:
        number = int(value)
    except ValueError:
        return "error", "bad value"
    else:
        return key.strip(), number


for line in ["width=640", "height = 480", "depth", "mode=fast", "x=-3"]:
    print(repr(line), parse_setting(line))
---tests
stdout:
'width=640' ('width', 640)
'height = 480' ('height', 480)
'depth' ('error', "no '='")
'mode=fast' ('error', 'bad value')
'x=-3' ('x', -3)
---rules
require /else:/ Put the success path into the else block.
---hint
`partition("=")` (урок 4.5) возвращает пустой разделитель, если `=` нет. `int` сам пропускает пробелы вокруг числа.
````

````task
id: py7-trace-order
title: Протокол операций
---
Функция `process(items)` должна для каждого элемента напечатать `start X`, затем либо `ok X -> результат` (результат — `100 // int(X)`), либо `fail X: ИмяИсключения`, и в любом случае `end X`. Перехватывайте `ValueError` и `ZeroDivisionError`. В конце функция возвращает число успешных элементов.
---starter
def process(items):
    pass


print("done:", process(["5", "0", "abc", "-20"]))
---solution
def process(items):
    good = 0
    for x in items:
        print("start", x)
        try:
            result = 100 // int(x)
        except (ValueError, ZeroDivisionError) as e:
            print(f"fail {x}: {type(e).__name__}")
        else:
            print(f"ok {x} -> {result}")
            good += 1
        finally:
            print("end", x)
    return good


print("done:", process(["5", "0", "abc", "-20"]))
---tests
stdout:
start 5
ok 5 -> 20
end 5
start 0
fail 0: ZeroDivisionError
end 0
start abc
fail abc: ValueError
end abc
start -20
ok -20 -> -5
end -20
done: 2
---rules
require /finally/ Print the end line in a finally block.
---hint
Имя типа исключения — `type(e).__name__`.
````
