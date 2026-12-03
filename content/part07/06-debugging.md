---
id: debugging
title: Отладка
summary: Синтаксические ошибки, исключения и логические ошибки; как читать traceback снизу вверх и по цепочке вызовов; отладочная печать с {x=}; assert для предположений; logging вместо print — уровни и формат; отладчик pdb и breakpoint(); приёмы поиска — минимальный пример, деление пополам, объяснить вслух.
---

## Три вида ошибок

| Вид | Когда видна | Пример |
|---|---|---|
| синтаксическая | до запуска: программа не стартует | забыто `:` после `if` |
| исключение | во время работы: traceback | `int("abc")`, `[][0]` |
| логическая | никогда сама: программа работает, но ответ неверный | `range(1, n)` вместо `range(1, n + 1)` |

С первыми двумя помогает сообщение Python (урок 1.4). Логические ошибки — самые трудные: их находят тестами (урок 6.7) и отладкой.

## Traceback по цепочке

Traceback читают **снизу вверх**: внизу — тип и сообщение, над ним — строка, где случилась ошибка, ещё выше — кто вызвал эту функцию, и так до самой программы. Ошибка часто не там, где она проявилась, а там, где в функцию передали плохие данные — выше по цепочке:

```python error="ZeroDivisionError"
def average(values):
    return sum(values) / len(values)


def report(groups):
    for name, values in groups.items():
        print(name, average(values))


report({"a": [1, 2, 3], "b": []})
```

Внизу — деление на ноль в `average`, над ним — вызов из `report` для группы, а сама причина — пустой список `"b"` в данных программы.

## Отладочная печать

Самый простой инструмент — временно печатать значения. Запись `{x=}` в f-строке (урок 2.5) печатает и имя, и значение:

```python
def digits_sum(n):
    total = 0
    while n > 0:
        total += n % 10
        n //= 10
        print(f"  {n=} {total=}")
    return total


print(digits_sum(905))
```

Отладочную печать убирают, когда ошибка найдена.

## assert для предположений

`assert` (урок 6.7) проверяет то, что **должно** быть правдой, если программа написана верно. Если предположение нарушено, программа останавливается **сразу** — близко к причине, а не через десять функций:

```python error="AssertionError"
def apply_discount(price, percent):
    assert 0 <= percent <= 100, f"bad percent: {percent}"
    result = price * (1 - percent / 100)
    assert result <= price
    return result


print(apply_discount(200, 15))
print(apply_discount(200, 150))
```

`assert` — проверка для программиста, а не для пользователя: Python, запущенный с ключом `-O`, их выключает. Неверный ввод пользователя проверяют `if` и `raise` (урок 7.3).

## logging

Модуль `logging` — «отладочная печать», которую не нужно удалять. Сообщения имеют **уровни** — `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`, — и одной настройкой можно показать только важные:

```python
import logging
import sys

logging.basicConfig(stream=sys.stdout, level=logging.DEBUG, format="%(levelname)s: %(message)s", force=True)


def divide(a, b):
    logging.debug("divide(%s, %s)", a, b)
    if b == 0:
        logging.error("division by zero, returning None")
        return None
    return a / b


divide(6, 3)
divide(1, 0)
logging.getLogger().setLevel(logging.WARNING)
divide(6, 3)
logging.warning("only warnings and errors are shown now")
```

После `setLevel(logging.WARNING)` отладочные сообщения пропали, а код остался прежним. По умолчанию `logging` пишет в поток ошибок и может добавлять время — `stream=sys.stdout` и `format=` здесь заданы, чтобы вывод был виден и одинаков при каждом запуске. `force=True` заменяет прежнюю настройку: без него повторный `basicConfig` в той же программе (или в браузерном учебнике, где модули остаются загруженными между запусками) ничего не делает.

## Отладчик

Отладчик останавливает программу на нужной строке и позволяет смотреть переменные и идти по шагам. Встроенный — `pdb`, вызывается функцией `breakpoint()`:

```python norun
def digits_sum(n):
    total = 0
    while n > 0:
        breakpoint()          # the program stops here and waits for commands
        total += n % 10
        n //= 10
    return total
```

Команды: `p total` — напечатать значение, `n` — следующая строка, `s` — войти в функцию, `c` — продолжить до следующей остановки, `q` — выйти. В редакторах (VS Code, PyCharm, Thonny) то же делается мышью: точка остановки — щелчок у номера строки. `pdb` в браузерном учебнике не работает: он ждёт команд с клавиатуры, а `input()` здесь читает только поле stdin.

Зато у каждого примера и задачи учебника есть кнопка **⏯ Step** — пошаговый просмотр. Программа выполняется один раз под наблюдением (функция `sys.settrace` вызывается перед каждой строкой), а потом её можно листать вперёд и назад ползунком или стрелками: подсвечена строка, которая выполнится следующей, справа — переменные (изменившиеся выделены) и стек вызовов, внизу — вывод к этому моменту. Нажмите Step у примера ниже и посмотрите, как меняются `n` и `total`:

```python
def digits_sum(n):
    total = 0
    while n > 0:
        total += n % 10
        n //= 10
    return total


print(digits_sum(2024))
```

Записывается не больше 1000 шагов: бесконечный цикл отладчик остановит.

## Как искать ошибку

1. **Воспроизвести**: найти вход, на котором ошибка случается каждый раз.
2. **Сократить**: убрать всё, без чего ошибка остаётся, — до минимального примера. Часто на этом шаге причина становится видна.
3. **Делить пополам**: поставить проверку (печать, `assert`) в середину пути данных — ошибка до этого места или после? Так за несколько шагов находят место в длинной программе.
4. **Объяснить вслух** — коллеге или игрушечной утке (*rubber duck debugging*): проговаривая каждую строку, замечаешь, что она делает не то, что ты думал.
5. **Проверить предположения**: «эта переменная точно список?», «этот цикл точно выполняется?» — напечатать и убедиться.

```quiz
? Как читать traceback?
+ снизу вверх: тип и сообщение, место ошибки, затем кто вызвал
- сверху вниз
- только последнюю строку

? Что напечатает `x = 5; print(f"{x=}")`?
= x=5

? Чем logging лучше отладочного print?
+ сообщения имеют уровни, их можно включать и выключать настройкой, не трогая код
- он быстрее
- он не печатает ничего

? Для чего не годится `assert`?
+ для проверки ввода пользователя: его можно выключить ключом -O
- для проверки предположений программиста
- для коротких тестов функций
```

## Практика

````task
id: py7-find-bug
title: Найдите ошибку
---
Функция `second_largest(values)` должна возвращать второе по величине **различное** значение списка (для `[5, 9, 9, 1]` — 5), а если различных значений меньше двух — `None`. В ней логическая ошибка. Найдите её (отладочной печатью или в уме) и исправьте; проверки `assert` в конце должны пройти.
---starter
def second_largest(values):
    first = second = None
    for v in values:
        if first is None or v > first:
            first = v
        elif second is None or v > second:
            second = v
    return second


assert second_largest([5, 9, 9, 1]) == 5
assert second_largest([1, 2, 3]) == 2
assert second_largest([3, 2, 1]) == 2
assert second_largest([7, 7]) is None
assert second_largest([4]) is None
print("all checks passed")
---solution
def second_largest(values):
    first = second = None
    for v in values:
        if first is None or v > first:
            second = first
            first = v
        elif v != first and (second is None or v > second):
            second = v
    return second


assert second_largest([5, 9, 9, 1]) == 5
assert second_largest([1, 2, 3]) == 2
assert second_largest([3, 2, 1]) == 2
assert second_largest([7, 7]) is None
assert second_largest([4]) is None
print("all checks passed")
---tests
stdout:
all checks passed
---hint
Ошибок две. Когда находится новый максимум, старый максимум должен стать вторым. И значение, равное максимуму, не должно попадать во «второе».
````

````task
id: py7-log-levels
title: Журнал обработки
---
Настройте `logging` так, чтобы сообщения шли в `sys.stdout` в формате `УРОВЕНЬ: текст`, уровень — `INFO`. Функция `process(orders)` для каждого заказа `(id, количество)` пишет `logging.info("order ID: N items")`, для количества 0 — `logging.warning("order ID is empty")`, для отрицательного — `logging.error("order ID has negative quantity")` и пропускает его; `logging.debug` с подробностями не должен появиться. В конце — `logging.info("total: N")` по корректным заказам.
---starter
import logging
import sys


def process(orders):
    pass


process([("A1", 3), ("A2", 0), ("A3", -2), ("A4", 5)])
---solution
import logging
import sys

logging.basicConfig(stream=sys.stdout, level=logging.INFO, format="%(levelname)s: %(message)s", force=True)


def process(orders):
    total = 0
    for order_id, qty in orders:
        logging.debug("checking %s", order_id)
        if qty < 0:
            logging.error("order %s has negative quantity", order_id)
            continue
        if qty == 0:
            logging.warning("order %s is empty", order_id)
        else:
            logging.info("order %s: %d items", order_id, qty)
        total += qty
    logging.info("total: %d", total)


process([("A1", 3), ("A2", 0), ("A3", -2), ("A4", 5)])
---tests
stdout:
INFO: order A1: 3 items
WARNING: order A2 is empty
ERROR: order A3 has negative quantity
INFO: order A4: 5 items
INFO: total: 8
---rules
require /basicConfig/ Configure logging with basicConfig.
forbid /print\(/ Use logging instead of print.
---hint
`logging.basicConfig(stream=sys.stdout, level=logging.INFO, format="%(levelname)s: %(message)s", force=True)` — один раз в начале программы.
````
