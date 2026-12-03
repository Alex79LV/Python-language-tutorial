---
id: custom-exceptions
title: Свои исключения
summary: Свой тип исключения — класс-наследник Exception; зачем он нужен; иерархия своих ошибок с общим предком; исключение с данными — атрибуты и сообщение через super().__init__; add_note — заметка к исключению.
---

## Свой тип

Встроенных типов не всегда хватает: `ValueError` из функции перевода денег неотличим от `ValueError` из `int("abc")`. Свой тип исключения позволяет вызывающему перехватить **именно вашу** ошибку. Его объявляют одной строкой — классом, который наследует `Exception`:

```python
class InsufficientFunds(Exception):
    pass


def withdraw(balance, amount):
    if amount > balance:
        raise InsufficientFunds(f"need {amount}, have {balance}")
    return balance - amount


try:
    print(withdraw(100, 30))
    print(withdraw(100, 130))
except InsufficientFunds as e:
    print("declined:", e)
```

Классы подробно разобраны в части 10; здесь достаточно шаблона `class ИмяError(Родитель): pass`. Имя по соглашению оканчивается на `Error` (у `InsufficientFunds` — исключение из правила, так тоже пишут, если имя и так ясно).

## Иерархия своих ошибок

В программе или библиотеке обычно заводят **общий** тип ошибок и частные — его наследники. Тогда вызывающий может ловить и конкретную ошибку, и любую ошибку вашей программы сразу:

```python
class AppError(Exception):
    """Base class for all errors of this application."""


class ConfigError(AppError):
    pass


class NetworkError(AppError):
    pass


def start(step):
    if step == "config":
        raise ConfigError("missing 'port' in settings")
    if step == "network":
        raise NetworkError("host unreachable")
    return "started"


for step in ["ok", "config", "network"]:
    try:
        print(start(step))
    except ConfigError as e:
        print("fix the config file:", e)
    except AppError as e:
        print(f"app error ({type(e).__name__}):", e)
```

Строка документации может заменить `pass`: тело класса не пустое. Свой тип можно наследовать и от встроенного — `class AgeError(ValueError)` — тогда его поймает и старый код с `except ValueError`.

## Исключение с данными

В исключении можно хранить данные о проблеме — вызывающему не придётся разбирать текст сообщения. Для этого у класса пишут `__init__`: он сохраняет значения в атрибуты и передаёт готовое сообщение родителю через `super().__init__(...)`:

```python
class OutOfStock(Exception):
    def __init__(self, item, requested, available):
        self.item = item
        self.requested = requested
        self.available = available
        super().__init__(f"{item}: requested {requested}, only {available} left")


stock = {"pen": 3, "book": 0}


def order(item, qty):
    if stock.get(item, 0) < qty:
        raise OutOfStock(item, qty, stock.get(item, 0))
    stock[item] -= qty
    return f"ordered {qty} x {item}"


for item, qty in [("pen", 2), ("pen", 2), ("book", 1)]:
    try:
        print(order(item, qty))
    except OutOfStock as e:
        print("error:", e)
        print("  can offer", e.available, "of", e.item)
```

## Заметки к исключению

Иногда исключение пролетает через место, где известна полезная подробность (номер строки файла, имя записи). Метод `add_note` добавляет к исключению заметку — она печатается в traceback под сообщением:

```python error
rows = ["10", "20", "x30"]
for i, row in enumerate(rows, 1):
    try:
        value = int(row)
    except ValueError as e:
        e.add_note(f"while reading row {i} of the input")
        raise
```

```quiz
? От какого класса наследуют свои исключения?
+ Exception (или его потомка)
- object
- BaseException всегда

? Поймает ли `except AppError` исключение `ConfigError`, если `class ConfigError(AppError)`?
+ да
- нет

? Зачем хранить данные в атрибутах исключения?
+ вызывающий получает значения, не разбирая текст сообщения
- так быстрее
- иначе исключение не напечатается

? Что делает `e.add_note("...")`?
+ добавляет пояснение, которое покажется в traceback
- заменяет сообщение
- перехватывает исключение
```

## Практика

````task
id: py7-bank
title: Банковские ошибки
---
Опишите иерархию `BankError` → `AccountNotFound`, `InsufficientFunds`. Функция `transfer(accounts, src, dst, amount)` переводит деньги между счетами словаря; нет счёта — `AccountNotFound(name)` с сообщением `no account 'name'`; не хватает денег — `InsufficientFunds` с атрибутом `shortage` (сколько не хватает) и сообщением `short by N`; сумма не положительна — `ValueError`. Программа обрабатывает каждую ошибку.
---starter
class BankError(Exception):
    pass


def transfer(accounts, src, dst, amount):
    pass


accounts = {"ann": 100, "ben": 20}
for src, dst, amount in [("ann", "ben", 30), ("ben", "ann", 80), ("ann", "zoe", 5), ("ann", "ben", -1)]:
    try:
        transfer(accounts, src, dst, amount)
        print("ok", accounts)
    except InsufficientFunds as e:
        print("insufficient:", e, "| shortage", e.shortage)
    except BankError as e:
        print(f"{type(e).__name__}: {e}")
    except ValueError as e:
        print("bad amount:", e)
---solution
class BankError(Exception):
    pass


class AccountNotFound(BankError):
    def __init__(self, name):
        self.name = name
        super().__init__(f"no account {name!r}")


class InsufficientFunds(BankError):
    def __init__(self, shortage):
        self.shortage = shortage
        super().__init__(f"short by {shortage}")


def transfer(accounts, src, dst, amount):
    if amount <= 0:
        raise ValueError(f"amount must be positive, got {amount}")
    for name in (src, dst):
        if name not in accounts:
            raise AccountNotFound(name)
    if accounts[src] < amount:
        raise InsufficientFunds(amount - accounts[src])
    accounts[src] -= amount
    accounts[dst] += amount


accounts = {"ann": 100, "ben": 20}
for src, dst, amount in [("ann", "ben", 30), ("ben", "ann", 80), ("ann", "zoe", 5), ("ann", "ben", -1)]:
    try:
        transfer(accounts, src, dst, amount)
        print("ok", accounts)
    except InsufficientFunds as e:
        print("insufficient:", e, "| shortage", e.shortage)
    except BankError as e:
        print(f"{type(e).__name__}: {e}")
    except ValueError as e:
        print("bad amount:", e)
---tests
stdout:
ok {'ann': 70, 'ben': 50}
insufficient: short by 30 | shortage 30
AccountNotFound: no account 'zoe'
bad amount: amount must be positive, got -1
---rules
require /class AccountNotFound\(BankError\)/ AccountNotFound must inherit from BankError.
require /class InsufficientFunds\(BankError\)/ InsufficientFunds must inherit from BankError.
---hint
Сначала проверьте всё, и только потом меняйте балансы: перевод не должен выполниться наполовину.
````
