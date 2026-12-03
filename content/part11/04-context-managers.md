---
id: context-managers
title: Менеджеры контекста
summary: Протокол with — __enter__ и __exit__; что получает __exit__ при исключении и как его подавить; свой менеджер-класс; contextlib.contextmanager — менеджер из генератора с yield и try/finally; suppress, redirect_stdout; несколько менеджеров в одном with.
---

## Как устроен with

`with` (урок 9.1) гарантирует, что ресурс будет освобождён. Работает он с любым объектом, у которого есть два метода — **протокол менеджера контекста**:

- `__enter__()` вызывается при входе в блок; то, что он вернёт, связывается с именем после `as`;
- `__exit__(тип, значение, traceback)` вызывается при выходе — **всегда**, даже если в блоке было исключение.

```python
class Section:
    def __init__(self, title):
        self.title = title

    def __enter__(self):
        print(f"== {self.title} ==")
        return self

    def __exit__(self, exc_type, exc, tb):
        print(f"== end of {self.title} ==")
        return False


with Section("intro") as s:
    print("inside", s.title)
print("after")
```

Схема — [with](#/flow/with).

## __exit__ и исключения

Если в блоке случилось исключение, `__exit__` получает его тип, само исключение и traceback (иначе — три `None`). Если `__exit__` вернёт **истину**, исключение будет **подавлено**; если ложь — полетит дальше:

```python
class Guard:
    def __init__(self, *ignore):
        self.ignore = ignore

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is None:
            print("no error")
            return False
        print("caught", exc_type.__name__, "-", exc)
        return issubclass(exc_type, self.ignore)


with Guard(ZeroDivisionError):
    print(10 / 2)
with Guard(ZeroDivisionError):
    print(1 / 0)
print("still running")
try:
    with Guard(ZeroDivisionError):
        int("x")
except ValueError:
    print("ValueError went on")
```

Подавлять исключения стоит осторожно — только те, что действительно ожидаются.

## Менеджер-класс для ресурса

Типичный менеджер что-то «занимает» в `__enter__` и «отдаёт» в `__exit__`: открывает и закрывает, меняет настройку и возвращает её, засекает время. Например, временная смена рабочих настроек:

```python
class Settings:
    def __init__(self):
        self.values = {"precision": 2, "verbose": False}

    def override(self, **changes):
        return _Override(self, changes)


class _Override:
    def __init__(self, settings, changes):
        self.settings = settings
        self.changes = changes

    def __enter__(self):
        self.saved = dict(self.settings.values)
        self.settings.values.update(self.changes)
        return self.settings

    def __exit__(self, exc_type, exc, tb):
        self.settings.values = self.saved
        return False


cfg = Settings()
with cfg.override(precision=5, verbose=True) as s:
    print("inside:", s.values)
print("outside:", cfg.values)
```

## contextmanager

Писать класс с двумя методами долго. Декоратор `contextlib.contextmanager` (урок 11.3) превращает в менеджер **генератор** (урок 11.2): код до `yield` — это `__enter__`, значение `yield` — то, что получит `as`, код после — `__exit__`. Чтобы «после» выполнилось и при исключении, его ставят в `finally`:

```python
from contextlib import contextmanager


@contextmanager
def tag(name):
    print(f"<{name}>")
    try:
        yield name
    finally:
        print(f"</{name}>")


with tag("html"):
    with tag("body") as t:
        print("  content of", t)
```

Замер времени — частый пример (время меняется от запуска к запуску, поэтому `nondet`):

```python nondet
import time
from contextlib import contextmanager


@contextmanager
def timer(label):
    start = time.perf_counter()
    try:
        yield
    finally:
        print(f"{label}: {time.perf_counter() - start:.4f} s")


with timer("sum of squares"):
    total = sum(i * i for i in range(1_000_000))
print(total)
```

## Готовые менеджеры

В `contextlib` есть несколько полезных менеджеров. `suppress` подавляет указанные исключения — короче, чем `try`/`except`/`pass`; `redirect_stdout` временно направляет вывод `print` в другой поток, например в строку:

```python
import io
from contextlib import suppress, redirect_stdout

with suppress(FileNotFoundError):
    open("no-such-file.txt", encoding="utf-8")
print("missing file ignored")

buffer = io.StringIO()
with redirect_stdout(buffer):
    print("captured line 1")
    print("captured line 2")
print("captured:", buffer.getvalue().splitlines())
```

`io.StringIO` — «файл в памяти»: в него можно писать и читать как из файла.

## Несколько менеджеров

В одном `with` можно открыть несколько менеджеров через запятую (урок 9.2); если их много, их берут в скобки, по одному на строку:

```python
from contextlib import contextmanager


@contextmanager
def step(n):
    print("enter", n)
    try:
        yield n
    finally:
        print("exit", n)


with (
    step(1) as a,
    step(2) as b,
):
    print("working with", a, b)
```

Выход идёт в обратном порядке: последний открытый закрывается первым — как стек (урок A 3.1).

```quiz
? Когда вызывается `__exit__`?
+ при выходе из блока with — всегда, даже при исключении
- только если не было исключения
- только при исключении

? Что будет, если `__exit__` вернёт True при исключении в блоке?
+ исключение будет подавлено
- исключение полетит дальше
- программа остановится

? Что в генераторе с `@contextmanager` соответствует `__enter__`?
+ код до yield
- код после yield
- значение yield

? В каком порядке закрываются менеджеры в `with a, b:`?
+ сначала b, потом a
- сначала a, потом b
- одновременно
```

## Практика

````task
id: py11-indent
title: Отступы вложенности
---
Напишите менеджер контекста `Indent` (классом), который увеличивает отступ печати: внутри `with Indent():` функция `say(text)` печатает текст с отступом в 2 пробела на каждый уровень вложенности; при выходе отступ уменьшается — даже если внутри было исключение. Уровень храните в атрибуте класса `Indent.level`.
---starter
class Indent:
    level = 0


def say(text):
    print("  " * Indent.level + text)


say("start")
with Indent():
    say("level 1")
    with Indent():
        say("level 2")
    say("back to 1")
try:
    with Indent():
        say("about to fail")
        raise RuntimeError("oops")
except RuntimeError:
    say("caught at level 0")
---solution
class Indent:
    level = 0

    def __enter__(self):
        Indent.level += 1
        return self

    def __exit__(self, exc_type, exc, tb):
        Indent.level -= 1
        return False


def say(text):
    print("  " * Indent.level + text)


say("start")
with Indent():
    say("level 1")
    with Indent():
        say("level 2")
    say("back to 1")
try:
    with Indent():
        say("about to fail")
        raise RuntimeError("oops")
except RuntimeError:
    say("caught at level 0")
---tests
stdout:
start
  level 1
    level 2
  back to 1
  about to fail
caught at level 0
---rules
require /def __exit__/ Implement the context manager protocol.
---hint
`__exit__` вызывается и при исключении, поэтому уменьшение уровня в нём выполнится всегда. Верните `False`, чтобы исключение не было подавлено.
````

````task
id: py11-transaction
title: Транзакция
---
Напишите менеджер `transaction(data)` через `@contextmanager`: внутри блока словарь `data` можно менять; если блок завершился исключением, словарь возвращается к состоянию до входа (содержимое восстанавливается в **тот же** объект), исключение печатается как `rollback: сообщение` и подавляется; если всё хорошо — печатается `commit`.
---starter
from contextlib import contextmanager


@contextmanager
def transaction(data):
    pass


account = {"ann": 100, "ben": 50}
with transaction(account):
    account["ann"] -= 30
    account["ben"] += 30
print(account)
with transaction(account):
    account["ann"] -= 500
    if account["ann"] < 0:
        raise ValueError("ann would be negative")
    account["ben"] += 500
print(account)
---solution
from contextlib import contextmanager


@contextmanager
def transaction(data):
    saved = dict(data)
    try:
        yield data
    except Exception as e:
        data.clear()
        data.update(saved)
        print("rollback:", e)
    else:
        print("commit")


account = {"ann": 100, "ben": 50}
with transaction(account):
    account["ann"] -= 30
    account["ben"] += 30
print(account)
with transaction(account):
    account["ann"] -= 500
    if account["ann"] < 0:
        raise ValueError("ann would be negative")
    account["ben"] += 500
print(account)
---tests
stdout:
commit
{'ann': 70, 'ben': 80}
rollback: ann would be negative
{'ann': 70, 'ben': 80}
---rules
require /@contextmanager/ Write the manager with contextlib.contextmanager.
---hint
Исключение из блока `with` «выпадает» в генераторе в точке `yield`: оберните `yield` в `try`/`except`. Если исключение перехвачено и не брошено снова, оно подавлено.
````
