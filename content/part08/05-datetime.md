---
id: datetime
title: Даты и время
summary: date, time, datetime и timedelta; разница дат и сдвиг на дни; день недели; форматирование strftime и f-строкой; разбор строки strptime и fromisoformat; ISO 8601; текущее время — today и now (меняется от запуска к запуску); календарь — модуль calendar.
---

## Типы дат

Модуль `datetime` описывает даты и время несколькими типами:

| Тип | Что хранит | Пример |
|---|---|---|
| `date` | дату | `date(2026, 12, 3)` |
| `time` | время суток | `time(14, 30)` |
| `datetime` | дату и время | `datetime(2026, 12, 3, 14, 30)` |
| `timedelta` | промежуток времени | `timedelta(days=7)` |

```python
from datetime import date, datetime, time

d = date(2026, 12, 3)
print(d, d.year, d.month, d.day)
print(d.weekday(), d.isoweekday())
moment = datetime(2026, 12, 3, 14, 30, 5)
print(moment)
print(moment.date(), moment.time())
print(time(9, 5))
```

`weekday()` даёт номер дня недели с понедельника = 0, `isoweekday()` — с понедельника = 1. Несуществующая дата — ошибка:

```python error="ValueError"
from datetime import date

date(2026, 2, 30)
```

## Арифметика дат

Разность двух дат — `timedelta`; дата плюс `timedelta` — новая дата. Переход через конец месяца и високосный год Python учитывает сам:

```python
from datetime import date, timedelta

start = date(2026, 12, 3)
new_year = date(2027, 1, 1)
left = new_year - start
print(left, left.days)
print(start + timedelta(days=30))
print(date(2028, 2, 28) + timedelta(days=1))
print(start - timedelta(weeks=1))
```

С `datetime` то же, но с часами и минутами; `total_seconds()` переводит промежуток в секунды:

```python
from datetime import datetime

shift_start = datetime(2026, 12, 3, 22, 0)
shift_end = datetime(2026, 12, 4, 6, 30)
duration = shift_end - shift_start
print(duration, duration.total_seconds() / 3600, "hours")
```

## Форматирование

`strftime` превращает дату в строку по шаблону; те же коды работают в f-строке после двоеточия:

| Код | Значение | Пример |
|---|---|---|
| `%Y` | год | 2026 |
| `%m` | месяц, две цифры | 12 |
| `%d` | день, две цифры | 03 |
| `%H:%M:%S` | часы, минуты, секунды | 14:30:05 |
| `%A`, `%a` | день недели | Thursday, Thu |
| `%B`, `%b` | месяц | December, Dec |
| `%j` | день года | 337 |

```python
from datetime import datetime

moment = datetime(2026, 12, 3, 14, 30, 5)
print(moment.strftime("%d.%m.%Y %H:%M"))
print(moment.strftime("%A, %d %B %Y"))
print(f"{moment:%Y-%m-%d}, day {moment:%j} of the year")
print(moment.isoformat())
```

Названия дней и месяцев — английские: они зависят от настроек языка системы, а учебник выполняет программы с настройками по умолчанию.

Формат **ISO 8601** (`2026-12-03T14:30:05`) — международный стандарт: его выдаёт `isoformat()`, и строки в нём сортируются так же, как даты.

## Разбор строк

`strptime(строка, шаблон)` — обратная операция: разбирает строку по шаблону. Для ISO-строк есть короче — `fromisoformat`:

```python
from datetime import date, datetime

d = datetime.strptime("03.12.2026 09:15", "%d.%m.%Y %H:%M")
print(d, type(d).__name__)
print(date.fromisoformat("2026-12-31"))
print(datetime.fromisoformat("2026-12-03T14:30"))
```

Строка, не подходящая к шаблону, даёт `ValueError` — её обрабатывают как любой неверный ввод (урок 7.1).

## Текущие дата и время

`date.today()` и `datetime.now()` возвращают текущий момент — при каждом запуске разный, поэтому пример помечен как недетерминированный:

```python nondet
from datetime import date, datetime

today = date.today()
print(today, today.strftime("%A"))
print(datetime.now().strftime("%H:%M:%S"))
print("days until 2030:", (date(2030, 1, 1) - today).days)
```

Часовые пояса (модуль `zoneinfo`) в этом курсе не разбираем: время здесь «наивное» — без пояса.

## calendar

Модуль `calendar` знает о високосных годах и умеет печатать месяц:

```python
import calendar

print(calendar.isleap(2028), calendar.monthrange(2026, 2))
print(calendar.month(2026, 12))
```

`monthrange` возвращает день недели первого числа и число дней в месяце.

```quiz
? Что даёт разность двух дат?
+ timedelta
- int — число дней
- date

? Что напечатает `print(date(2026, 3, 1) - date(2026, 2, 1))`?
= 28 days, 0:00:00

? Какой номер у понедельника в `weekday()`?
= 0

? Почему пример с `date.today()` помечен `nondet`?
+ его вывод меняется от запуска к запуску
- он работает только в браузере
- он медленный
```

## Практика

````task
id: py8-age-days
title: Возраст в днях
---
В строке ввода — дата рождения и «сегодняшняя» дата в формате `ДД.ММ.ГГГГ` через пробел. Напечатайте полный возраст в годах (день рождения в этом году уже был или нет), число прожитых дней и день недели, на который пришлось рождение (по-английски, `%A`).
---starter
from datetime import datetime

born_text, today_text = input().split()
---solution
from datetime import datetime

born_text, today_text = input().split()
born = datetime.strptime(born_text, "%d.%m.%Y").date()
today = datetime.strptime(today_text, "%d.%m.%Y").date()
years = today.year - born.year
if (today.month, today.day) < (born.month, born.day):
    years -= 1
print("years:", years)
print("days:", (today - born).days)
print("born on a", born.strftime("%A"))
---tests
stdin: 29.02.2000 03.12.2026
stdout:
years: 26
days: 9774
born on a Tuesday
===
stdin: 04.12.1990 03.12.2026
stdout:
years: 35
days: 13148
born on a Tuesday
===
stdin: 03.12.2026 03.12.2026
stdout:
years: 0
days: 0
born on a Thursday
---hint
Сравнение кортежей `(месяц, день)` (урок 5.7) отвечает, был ли уже день рождения в этом году.
````

````task
id: py8-deadlines
title: Сроки задач
---
В первой строке — «сегодня» в ISO (`2026-12-03`), во второй — число задач `n`, дальше `n` строк `дата задача`. Напечатайте задачи по возрастанию срока: `просрочено на N дн.` пишется как `OVERDUE N days`, срок сегодня — `TODAY`, иначе — `in N days`; формат строки: `ДД.ММ (Ddd) задача: статус`, где `Ddd` — сокращённый день недели.
---starter
from datetime import date

today = date.fromisoformat(input())
n = int(input())
---solution
from datetime import date

today = date.fromisoformat(input())
n = int(input())
tasks = []
for _ in range(n):
    day_text, name = input().split(maxsplit=1)
    tasks.append((date.fromisoformat(day_text), name))
for day, name in sorted(tasks):
    delta = (day - today).days
    if delta < 0:
        status = f"OVERDUE {-delta} days"
    elif delta == 0:
        status = "TODAY"
    else:
        status = f"in {delta} days"
    print(f"{day:%d.%m (%a)} {name}: {status}")
---tests
stdin: 2026-12-03\n4\n2026-12-24 buy gifts\n2026-11-30 pay rent\n2026-12-03 call Ann\n2027-01-10 renew passport
stdout:
30.11 (Mon) pay rent: OVERDUE 3 days
03.12 (Thu) call Ann: TODAY
24.12 (Thu) buy gifts: in 21 days
10.01 (Sun) renew passport: in 38 days
---hint
`input().split(maxsplit=1)` отделяет дату от названия, даже если в названии есть пробелы. Пары `(дата, имя)` сортируются по дате.
````
