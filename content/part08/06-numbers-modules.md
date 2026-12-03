---
id: numbers-modules
title: decimal, fractions, statistics
summary: Деньги без ошибок float — Decimal из строки, quantize и банковское округление; точные дроби Fraction; модуль statistics — mean, median, mode, stdev, quantiles; как выбрать тип числа.
---

## Деньги и Decimal

`float` хранит числа в двоичном виде, и десятичные дроби вроде 0,1 в нём неточны (урок 2.2). Для денег это недопустимо: копейки «теряются» и «появляются».

```python
print(0.1 + 0.2)
print(1.10 * 3)
print(0.1 * 3 == 0.3)
```

Модуль `decimal` хранит **десятичные** числа точно. Создавать `Decimal` нужно **из строки**: из `float` в него попадёт уже неточное значение.

```python
from decimal import Decimal

print(Decimal("0.1") + Decimal("0.2"))
print(Decimal("1.10") * 3)
print(Decimal(0.1))
print(Decimal("0.1") * 3 == Decimal("0.3"))
```

Округление до копеек — метод `quantize` с образцом нужной точности. Режим округления выбирают явно: `ROUND_HALF_UP` — «школьное» (5 вверх), `ROUND_HALF_EVEN` — к чётному, как у `round` (урок 2.2):

```python
from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_EVEN

cent = Decimal("0.01")
price = Decimal("2.665")
print(price.quantize(cent, rounding=ROUND_HALF_UP))
print(price.quantize(cent, rounding=ROUND_HALF_EVEN))
print(round(2.675, 2), Decimal("2.675").quantize(cent, rounding=ROUND_HALF_UP))
```

2,665 «школьное» округление поднимает до 2,67, а округление к чётному оставляет 2,66 (6 — чётная). В последней строке `round(2.675, 2)` даёт 2.67, хотя ждали 2.68: в `float` число 2,675 на самом деле чуть меньше. `Decimal` знает точное значение.

## Точные дроби

`fractions.Fraction` хранит дробь как пару «числитель/знаменатель» и сокращает её. Результаты точные — без округления:

```python
from fractions import Fraction

a = Fraction(1, 3)
b = Fraction(1, 6)
print(a + b, a * b, a / b)
print(Fraction(6, 8), Fraction("0.75"), Fraction(3))
total = sum(Fraction(1, n) for n in range(1, 6))
print(total, float(total))
```

`Fraction` подходит для точной арифметики в задачах (вероятности, пропорции), но работает медленнее `float`.

## statistics

Модуль `statistics` — основные характеристики набора данных:

```python
import statistics as st

scores = [72, 85, 90, 66, 85, 78, 95, 85]
print(st.mean(scores), st.median(scores), st.mode(scores))
print(round(st.stdev(scores), 2), round(st.pstdev(scores), 2))
print(st.quantiles(scores, n=4))
print(st.multimode([1, 1, 2, 2, 3]))
```

- `mean` — среднее, `median` — середина отсортированного ряда (меньше зависит от выбросов);
- `mode` — самое частое значение, `multimode` — все самые частые;
- `stdev` — стандартное отклонение выборки, `pstdev` — генеральной совокупности;
- `quantiles(n=4)` — квартили: границы, делящие данные на четыре равные части.

Медиана устойчива к выбросам, среднее — нет:

```python
import statistics as st

salaries = [2100, 2300, 2400, 2500, 2600]
print(st.mean(salaries), st.median(salaries))
salaries.append(25000)
print(round(st.mean(salaries)), st.median(salaries))
```

Одна огромная зарплата увеличила среднее больше чем в два с половиной раза, а медиана сдвинулась на 50.

## Какой тип числа выбрать

| Задача | Тип |
|---|---|
| счёт, индексы, целые количества | `int` |
| измерения, физика, графика, статистика | `float` |
| деньги, бухгалтерия | `Decimal` |
| точные дроби в математике | `Fraction` |

```quiz
? Почему `Decimal` создают из строки, а не из `float`?
+ float уже неточен, и неточность попадёт в Decimal
- из float нельзя создать Decimal
- так быстрее

? Что напечатает `print(Fraction(2, 4))`?
= 1/2

? Чему равна медиана `[1, 2, 100]`?
= 2

? Какой тип подходит для денежных расчётов?
+ Decimal
- float
- Fraction
```

## Практика

````task
id: py8-receipt
title: Чек без ошибок округления
---
В первой строке — число позиций `n`, дальше `n` строк `товар цена количество` (цена — десятичная строка вроде `1.99`). Напечатайте чек: строки `товар x количество = сумма`, затем `subtotal`, `VAT 21%` (налог, округлённый до цента по правилу `ROUND_HALF_UP`) и `total`. Все суммы — `Decimal` с двумя знаками.
---starter
from decimal import Decimal, ROUND_HALF_UP

n = int(input())
---solution
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")
n = int(input())
subtotal = Decimal("0")
for _ in range(n):
    name, price, qty = input().split()
    line = Decimal(price) * int(qty)
    subtotal += line
    print(f"{name} x {qty} = {line}")
vat = (subtotal * Decimal("0.21")).quantize(CENT, rounding=ROUND_HALF_UP)
print("subtotal", subtotal)
print("VAT 21%", vat)
print("total", subtotal + vat)
---tests
stdin: 3\ncoffee 2.45 3\nbagel 1.99 2\nwater 0.89 1
stdout:
coffee x 3 = 7.35
bagel x 2 = 3.98
water x 1 = 0.89
subtotal 12.22
VAT 21% 2.57
total 14.79
===
stdin: 1\npen 0.10 3
stdout:
pen x 3 = 0.30
subtotal 0.30
VAT 21% 0.06
total 0.36
---rules
require /Decimal\(/ Use Decimal for money.
forbid /float\(/ Do not convert prices to float.
---hint
`Decimal("2.45") * 3` — точно `7.35`. Округляйте только налог: `quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`.
````

````task
id: py8-grades-report
title: Отчёт по оценкам
---
В строке ввода — оценки через пробел (целые). Напечатайте среднее (2 знака), медиану, моду (если самых частых несколько — все через запятую по возрастанию) и стандартное отклонение выборки (2 знака; для одной оценки — `n/a`).
---starter
import statistics as st

scores = [int(s) for s in input().split()]
---solution
import statistics as st

scores = [int(s) for s in input().split()]
print(f"mean {st.mean(scores):.2f}")
print("median", st.median(scores))
print("mode", ", ".join(str(m) for m in sorted(st.multimode(scores))))
print("stdev", f"{st.stdev(scores):.2f}" if len(scores) > 1 else "n/a")
---tests
stdin: 72 85 90 66 85 78 95 85
stdout:
mean 82.00
median 85.0
mode 85
stdev 9.50
===
stdin: 5 3 5 3 4
stdout:
mean 4.00
median 4
mode 3, 5
stdev 1.00
===
stdin: 7
stdout:
mean 7.00
median 7
mode 7
stdev n/a
---hint
`stdev` требует хотя бы двух значений — для одной оценки проверьте длину заранее.
````
