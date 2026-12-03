---
id: decorators
title: Декораторы
summary: Функция, которая принимает функцию и возвращает новую; обёртка с *args и **kwargs; запись @decorator; functools.wraps сохраняет имя и docstring; декоратор с параметрами — три уровня функций; несколько декораторов; готовые — functools.cache, property, dataclass; декоратор-счётчик и проверка аргументов.
---

## Функция, которая меняет функцию

Функции — значения (урок 6.5): их передают как аргументы и возвращают из других функций. **Декоратор** — функция, которая принимает функцию и возвращает новую, «обёрнутую»: она делает что-то до и после вызова исходной.

```python
def shout(func):
    def wrapper(*args, **kwargs):
        result = func(*args, **kwargs)
        return result.upper() + "!"
    return wrapper


def greet(name):
    return f"hello, {name}"


loud_greet = shout(greet)
print(greet("Ann"))
print(loud_greet("Ann"))
```

`wrapper` принимает любые аргументы (`*args, **kwargs`, урок 6.3) и передаёт их дальше — поэтому декоратор подходит к любой функции. А `func` она помнит как замыкание (урок 6.4).

## Запись @

Обычно обёрнутую функцию сохраняют под **тем же** именем. Для этого есть короткая запись — `@декоратор` над `def`:

```python
def shout(func):
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs).upper() + "!"
    return wrapper


@shout
def greet(name):
    return f"hello, {name}"


print(greet("Ben"))
```

`@shout` над `def greet` — то же, что `greet = shout(greet)` сразу после определения.

## functools.wraps

У обёртки своё имя и своя документация — исходные «теряются», а это мешает отладке и `help`. Декоратор `functools.wraps` копирует их с исходной функции на обёртку:

```python
import functools


def plain(func):
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper


def careful(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper


@plain
def area(w, h):
    """Area of a rectangle."""
    return w * h


@careful
def volume(w, h, d):
    """Volume of a box."""
    return w * h * d


print(area.__name__, area.__doc__)
print(volume.__name__, volume.__doc__)
```

Правило: в каждом декораторе — `@functools.wraps(func)` над обёрткой.

## Полезные декораторы

Подсчёт вызовов — атрибут у самой обёртки:

```python
import functools


def count_calls(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        wrapper.calls += 1
        return func(*args, **kwargs)
    wrapper.calls = 0
    return wrapper


@count_calls
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


print(fib(15), fib.calls)
```

Рекурсивные вызовы `fib` внутри тоже идут через обёртку — поэтому их 1973. Кэширование (`functools.cache`) убирает повторы: каждый `n` вычисляется один раз.

```python
import functools


@functools.cache
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


print(fib(15), fib(100))
print(fib.cache_info())
```

Так работает мемоизация из урока 10.6 — готовая и одной строкой. Подробнее — динамическое программирование в части 5 «Алгоритмов».

Логирование вызовов:

```python
import functools


def trace(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        shown = ", ".join([repr(a) for a in args] + [f"{k}={v!r}" for k, v in kwargs.items()])
        result = func(*args, **kwargs)
        print(f"{func.__name__}({shown}) -> {result!r}")
        return result
    return wrapper


@trace
def add(a, b=0):
    return a + b


add(2, 3)
add(5, b=10)
```

## Декоратор с параметрами

Чтобы передать декоратору настройки — `@repeat(3)`, — нужен ещё один уровень: функция с параметрами **возвращает** декоратор:

```python
import functools


def repeat(times):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return [func(*args, **kwargs) for _ in range(times)]
        return wrapper
    return decorator


@repeat(3)
def roll():
    return "*"


print(roll())
```

`@repeat(3)` сначала вызывает `repeat(3)` — получается декоратор, — и уже им оборачивается `roll`.

Проверка аргументов — частое применение:

```python
import functools


def positive(*names):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(**kwargs):
            for name in names:
                if kwargs.get(name, 1) <= 0:
                    raise ValueError(f"{func.__name__}: {name} must be positive")
            return func(**kwargs)
        return wrapper
    return decorator


@positive("width", "height")
def area(*, width, height):
    return width * height


print(area(width=3, height=4))
try:
    area(width=3, height=0)
except ValueError as e:
    print("error:", e)
```

## Несколько декораторов

Декораторы применяются **снизу вверх**: ближайший к `def` — первым.

```python
import functools


def tag(name):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return f"<{name}>{func(*args, **kwargs)}</{name}>"
        return wrapper
    return decorator


@tag("b")
@tag("i")
def text(s):
    return s


print(text("hi"))
```

Сначала `@tag("i")`, потом `@tag("b")`: внешний тег — `b`.

Мы уже встречали декораторы из стандартной библиотеки: `@property`, `@classmethod`, `@staticmethod` (урок 10.4), `@dataclass` (урок 10.5), `@total_ordering` (урок 10.2), `@abstractmethod` (урок 10.3).

```quiz
? Что делает `@deco` над `def f(): ...`?
+ f = deco(f)
- вызывает deco при каждом вызове f напрямую, без обёртки
- f = deco

? Зачем `functools.wraps`?
+ сохранить имя и docstring исходной функции у обёртки
- ускорить функцию
- передать аргументы

? Сколько уровней функций у декоратора с параметрами `@repeat(3)`?
= 3

? В каком порядке применяются декораторы над одной функцией?
+ снизу вверх: ближайший к def — первым
- сверху вниз
- одновременно
```

## Практика

````task
id: py11-retry
title: Повтор при ошибке
---
Напишите декоратор с параметрами `retry(times, exceptions)`: обёрнутая функция вызывается до `times` раз, пока не завершится без исключения из кортежа `exceptions`; перед каждой новой попыткой печатается `retry N after ИмяОшибки`. Если все попытки неудачны, последнее исключение летит дальше. Используйте `functools.wraps`.
---starter
import functools


def retry(times, exceptions):
    pass


attempts = iter([ValueError, KeyError, None, TypeError])


@retry(3, (ValueError, KeyError))
def flaky():
    """Fails a few times, then succeeds."""
    error = next(attempts)
    if error:
        raise error("boom")
    return "ok"


print(flaky())
print(flaky.__name__, flaky.__doc__)
try:
    flaky()
except TypeError as e:
    print("gave up:", type(e).__name__)
---solution
import functools


def retry(times, exceptions):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    if attempt == times:
                        raise
                    print(f"retry {attempt} after {type(e).__name__}")
        return wrapper
    return decorator


attempts = iter([ValueError, KeyError, None, TypeError])


@retry(3, (ValueError, KeyError))
def flaky():
    """Fails a few times, then succeeds."""
    error = next(attempts)
    if error:
        raise error("boom")
    return "ok"


print(flaky())
print(flaky.__name__, flaky.__doc__)
try:
    flaky()
except TypeError as e:
    print("gave up:", type(e).__name__)
---tests
stdout:
retry 1 after ValueError
retry 2 after KeyError
ok
flaky Fails a few times, then succeeds.
gave up: TypeError
---rules
require /functools\.wraps/ Keep the function name with functools.wraps.
---hint
`except exceptions as e:` принимает кортеж типов. `TypeError` не входит в список — он пролетит сразу, без повторов.
````

````task
id: py11-validate-types
title: Проверка типов по аннотациям
---
Напишите декоратор `check_types`: перед вызовом он сверяет позиционные аргументы с аннотациями параметров функции (`func.__annotations__`, по порядку параметров `func.__code__.co_varnames`) и при несовпадении вызывает `TypeError("NAME must be TYPE, got TYPE")` (имена типов — `__name__`). Параметры без аннотации не проверяются.
---starter
import functools


def check_types(func):
    pass


@check_types
def repeat(text: str, times: int, sep=" "):
    return sep.join([text] * times)


print(repeat("ab", 3))
print(repeat("x", 2, "-"))
for args in [("ab", "3"), (5, 2)]:
    try:
        repeat(*args)
    except TypeError as e:
        print("error:", e)
---solution
import functools


def check_types(func):
    names = func.__code__.co_varnames[:func.__code__.co_argcount]
    hints = func.__annotations__

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        for name, value in zip(names, args):
            expected = hints.get(name)
            if expected is not None and not isinstance(value, expected):
                raise TypeError(f"{name} must be {expected.__name__}, got {type(value).__name__}")
        return func(*args, **kwargs)
    return wrapper


@check_types
def repeat(text: str, times: int, sep=" "):
    return sep.join([text] * times)


print(repeat("ab", 3))
print(repeat("x", 2, "-"))
for args in [("ab", "3"), (5, 2)]:
    try:
        repeat(*args)
    except TypeError as e:
        print("error:", e)
---tests
stdout:
ab ab ab
x-x
error: times must be int, got str
error: text must be str, got int
---hint
`zip(names, args)` сопоставит имена параметров с позиционными аргументами. Аннотации (урок 6.7) лежат в словаре `__annotations__`.
````
