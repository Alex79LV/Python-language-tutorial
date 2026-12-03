---
id: functional-style
title: Функциональный стиль
summary: Чистые функции и неизменяемые данные; преобразования вместо изменений на месте; цепочки map, filter, sorted, zip; operator.itemgetter и attrgetter; моржовый оператор := в условиях и включениях; когда функциональный стиль помогает, а когда цикл понятнее.
---

## Идея

**Функциональный стиль** — писать программу как цепочку **преобразований** данных, а не как последовательность изменений переменных. Его основа — то, что уже знакомо:

- **чистые функции** (урок 6.7): результат зависит только от аргументов, снаружи ничего не меняется;
- **неизменяемые данные**: кортежи, строки, `frozen` dataclass (урок 10.5) — вместо изменения строят новое значение;
- **функции как значения** (урок 6.5): `map`, `filter`, `sorted(key=...)`, декораторы.

Сравним два способа посчитать сумму квадратов чётных чисел:

```python
numbers = [3, 8, 1, 6, 7, 4]

total = 0
for n in numbers:
    if n % 2 == 0:
        total += n * n
print(total)

print(sum(n * n for n in numbers if n % 2 == 0))
print(sum(map(lambda n: n * n, filter(lambda n: n % 2 == 0, numbers))))
```

Второй вариант читается как определение: «сумма квадратов чётных». Третий — то же через `map`/`filter`; в Python генераторное выражение обычно понятнее.

## Не менять, а строить новое

Функция, которая меняет переданный список, может удивить вызывающего (урок 6.2). Функциональный вариант возвращает **новое** значение:

```python
def add_tax_in_place(prices, rate):
    for i in range(len(prices)):
        prices[i] = round(prices[i] * (1 + rate), 2)


def with_tax(prices, rate):
    return [round(p * (1 + rate), 2) for p in prices]


base = [10.0, 25.5, 4.2]
taxed = with_tax(base, 0.21)
print(base, taxed)
add_tax_in_place(base, 0.21)
print(base)
```

После `with_tax` исходный список цел, и его можно использовать дальше; после `add_tax_in_place` исходных цен больше нет.

## Цепочки преобразований

Обработка данных — цепочка шагов: отобрать, преобразовать, упорядочить, сгруппировать. `operator.itemgetter` и `attrgetter` — готовые функции-ключи вместо `lambda`:

```python
from operator import itemgetter, attrgetter
from collections import namedtuple

Order = namedtuple("Order", "id customer amount status")
orders = [
    Order(1, "ann", 120.0, "paid"),
    Order(2, "ben", 35.5, "cancelled"),
    Order(3, "ann", 60.0, "paid"),
    Order(4, "cid", 250.0, "paid"),
    Order(5, "ben", 80.0, "paid"),
]

paid = [o for o in orders if o.status == "paid"]
biggest = sorted(paid, key=attrgetter("amount"), reverse=True)[:2]
print([o.id for o in biggest])

totals = {}
for o in paid:
    totals[o.customer] = totals.get(o.customer, 0) + o.amount
print(sorted(totals.items(), key=itemgetter(1), reverse=True))
print(max(paid, key=attrgetter("amount")).customer)
```

`attrgetter("amount")` — то же, что `lambda o: o.amount`; `itemgetter(1)` — `lambda t: t[1]`.

## Моржовый оператор

`:=` — **присваивающее выражение** («моржовый оператор», по форме глаз и бивней): присваивает значение и тут же возвращает его. Это убирает повтор, когда значение нужно и проверить, и использовать:

```python stdin="5\n12\n-3\n\n8"
values = []
while (line := input()) != "":
    values.append(int(line))
print(values)
```

Без `:=` пришлось бы читать строку дважды: до цикла и в конце тела (урок 3.3). Во включениях `:=` позволяет не вычислять функцию дважды — в условии и в результате:

```python
import math

numbers = [4, 7, 16, 20, 25, 30]
roots = [r for n in numbers if (r := math.isqrt(n)) ** 2 == n]
print(roots)

data = {"a": "12", "b": "x", "c": "7"}
if (count := sum(v.isdigit() for v in data.values())) >= 2:
    print("enough numeric values:", count)
```

`:=` помогает, когда без него код повторяется; если строка с ним читается трудно, лучше обычное присваивание отдельной строкой.

## Когда какой стиль

- **Функциональный** — для преобразований данных: отобрать, посчитать, упорядочить; для кода, который легко тестировать.
- **Цикл** — когда шагов много, есть `break`, печать по ходу, сложные условия; когда включение не помещается в строку.
- **Классы** (часть 10) — когда у данных есть состояние и правила, которые надо охранять.

Python не заставляет выбирать: хорошая программа смешивает стили там, где каждый понятнее.

```quiz
? Что делает `(n := len(data)) > 10`?
+ присваивает n длину и сравнивает её с 10
- сравнивает n с 10
- ошибка: так писать нельзя

? Что вернёт `itemgetter(0)(("a", 1))`?
= a

? Какая функция чистая?
+ возвращает новый список, не меняя переданный
- меняет переданный список
- печатает результат и возвращает None

? Чем `sum(x * x for x in data if x > 0)` лучше `sum(map(lambda x: x * x, filter(lambda x: x > 0, data)))`?
+ читается проще, результат тот же
- работает в другой версии Python
- первое быстрее в 10 раз
```

## Практика

````task
id: py11-word-pipeline
title: Отчёт по тексту без изменений
---
Напишите чистую функцию `top_words(text, n, stop)`: слова текста в нижнем регистре без знаков `.,!?;:` по краям, без стоп-слов из множества `stop`, — `n` самых частых в виде списка пар `(слово, количество)` по убыванию количества, при равенстве — по алфавиту. Функция не должна менять свои аргументы; используйте включения и `sorted` с ключом, без явных циклов `for` вне включений.
---starter
from collections import Counter


def top_words(text, n, stop):
    pass


text = "The cat and the hat. The cat sat! A hat, a cat; the end."
stop = {"the", "a", "and"}
print(top_words(text, 3, stop))
print(top_words("Go, go, GO!", 5, set()))
print(sorted(stop))
---solution
from collections import Counter


def top_words(text, n, stop):
    words = [w.strip(".,!?;:").lower() for w in text.split()]
    counts = Counter(w for w in words if w and w not in stop)
    return sorted(counts.items(), key=lambda p: (-p[1], p[0]))[:n]


text = "The cat and the hat. The cat sat! A hat, a cat; the end."
stop = {"the", "a", "and"}
print(top_words(text, 3, stop))
print(top_words("Go, go, GO!", 5, set()))
print(sorted(stop))
---tests
stdout:
[('cat', 3), ('hat', 2), ('end', 1)]
[('go', 3)]
['a', 'and', 'the']
---hint
Ключ `(-количество, слово)` сортирует по убыванию количества, а при равенстве — по алфавиту.
````

````task
id: py11-walrus-input
title: Чтение до пустой строки
---
Читайте строки ввода, пока не встретится пустая; в каждой — число. С помощью `:=` в условии цикла соберите числа и напечатайте их количество, сумму и числа больше среднего (через пробел) — для последнего используйте включение.
---starter
numbers = []
---solution
numbers = []
while (line := input().strip()) != "":
    numbers.append(float(line))
avg = sum(numbers) / len(numbers)
print(len(numbers), sum(numbers))
print(" ".join(str(x) for x in numbers if x > avg))
---tests
stdin: 4\n8\n15\n16\n23\n42\n\n99
stdout:
6 108.0
23.0 42.0
===
stdin: 7\n\n
stdout:
1 7.0
---rules
require /:=/ Use the walrus operator in the loop condition.
---hint
`while (line := input().strip()) != "":` читает строку, сохраняет её в `line` и сразу проверяет.
````
