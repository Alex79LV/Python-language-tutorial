---
id: doctest
title: Тесты в документации — doctest
summary: Зачем автоматические тесты; примеры в docstring в виде сеанса >>>; doctest.testmod проверяет их; что видно при ошибке; ожидаемое исключение в примере; ограничения doctest — порядок множеств, длинный вывод, дробные числа.
---

## Зачем тесты

Проверять программу руками — долго и ненадёжно: после каждой правки пришлось бы вручную повторять все проверки. **Автоматический тест** — код, который вызывает функцию с известными входами и сравнивает результат с ожидаемым. Тесты запускают после каждого изменения: если что-то сломалось, это видно сразу. Мы уже делали простейшие тесты на `assert` (урок 6.7). В стандартной библиотеке есть два инструмента посерьёзнее: `doctest` (этот урок) и `unittest` (урок 12.3).

## Пример в документации

`doctest` ищет в docstring строки, похожие на сеанс интерактивного Python: после `>>>` — вызов, на следующей строке — что он должен напечатать. Это одновременно документация («как пользоваться») и тест:

```python
def slugify(title):
    """Make a URL-friendly slug from a title.

    >>> slugify("Hello World")
    'hello-world'
    >>> slugify("  Python 3.14: What's New!  ")
    'python-314-whats-new'
    >>> slugify("")
    ''
    """
    words = "".join(ch if ch.isalnum() or ch == " " else "" for ch in title.lower()).split()
    return "-".join(words)


import doctest
result = doctest.testmod()
print(result)
```

`doctest.testmod()` проверяет все docstring модуля и возвращает итог: `attempted` — сколько примеров проверено, `failed` — сколько не совпало. Если всё хорошо, он ничего не печатает. Ожидаемый результат пишут так, как его показал бы интерактивный Python: строки — в кавычках (это `repr`, урок 4.6).

## Когда тест не прошёл

Испортим функцию — забудем перевести в нижний регистр — и посмотрим, что скажет `doctest`:

```python
def slugify(title):
    """
    >>> slugify("Hello World")
    'hello-world'
    >>> slugify("a b")
    'a-b'
    """
    return "-".join(title.split())


import doctest
result = doctest.testmod()
print(result)
```

Для каждого несовпадения видно: строку примера, что ожидалось (`Expected`) и что получилось (`Got`). Второй пример прошёл — значит, ошибка именно в регистре.

## Исключения в примерах

Если пример должен вызвать исключение, пишут начало traceback и последнюю строку — середину `doctest` пропускает:

```python
def average(values):
    """Return the mean of a non-empty list.

    >>> average([1, 2, 3, 4])
    2.5
    >>> average([])
    Traceback (most recent call last):
    ...
    ValueError: empty list
    """
    if not values:
        raise ValueError("empty list")
    return sum(values) / len(values)


import doctest
print(doctest.testmod())
```

## Ограничения

`doctest` сравнивает **текст** вывода посимвольно. Поэтому:

- вывод, который меняется от запуска к запуску (порядок `set` строк, адреса объектов, время), в doctest не годится — печатайте `sorted(...)`;
- дробные числа сравниваются как текст: `0.1 + 0.2` напечатается `0.30000000000000004` — округляйте в примере (`round(x, 2)`);
- большие проверки с подготовкой данных неудобны — для них `unittest`.

Хорошее правило: в docstring — 2–4 коротких примера, показывающих, как пользоваться функцией; подробные проверки граничных случаев — в отдельных тестах.

```quiz
? Что делает `doctest.testmod()`, если все примеры прошли?
+ ничего не печатает и возвращает итог с failed=0
- печатает OK для каждого примера
- выбрасывает исключение

? Как в doctest записать ожидаемый результат-строку?
+ в кавычках, как его показал бы интерактивный Python: 'abc'
- без кавычек: abc
- print('abc')

? Почему doctest плохо подходит для печати множества строк?
+ порядок элементов set строк меняется от запуска к запуску, а doctest сравнивает текст
- doctest не умеет печатать множества
- множества нельзя возвращать из функций
```

## Практика

````task
id: py12-doctest-roman
title: Римские числа с примерами
---
Напишите функцию `to_roman(n)` для чисел 1–3999 с docstring, в котором не меньше четырёх примеров doctest (включая 4, 9, 1994 и 3999) и пример, что 0 вызывает `ValueError: out of range`. Программа запускает `doctest.testmod()` и печатает результат и несколько значений.
---starter
import doctest


def to_roman(n):
    pass


print(doctest.testmod())
print([to_roman(n) for n in (1, 14, 40, 90, 444, 2026)])
---solution
import doctest


def to_roman(n):
    """Convert an integer 1..3999 to a Roman numeral.

    >>> to_roman(4)
    'IV'
    >>> to_roman(9)
    'IX'
    >>> to_roman(1994)
    'MCMXCIV'
    >>> to_roman(3999)
    'MMMCMXCIX'
    >>> to_roman(0)
    Traceback (most recent call last):
    ...
    ValueError: out of range
    """
    if not 1 <= n <= 3999:
        raise ValueError("out of range")
    table = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
             (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    result = ""
    for value, letters in table:
        while n >= value:
            result += letters
            n -= value
    return result


print(doctest.testmod())
print([to_roman(n) for n in (1, 14, 40, 90, 444, 2026)])
---tests
stdout:
TestResults(failed=0, attempted=5)
['I', 'XIV', 'XL', 'XC', 'CDXLIV', 'MMXXVI']
---hint
Таблица «значение → буквы», где уже учтены пары вычитания (900 = CM, 4 = IV), позволяет жадно вычитать самое большое значение (часть 5 «Алгоритмов» — жадные алгоритмы).
````
