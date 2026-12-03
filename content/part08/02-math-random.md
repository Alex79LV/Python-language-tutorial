---
id: math-random
title: math и random
summary: Модуль math — корни, степени, округление вниз и вверх, тригонометрия, isclose, gcd, comb, factorial; random — случайные числа с seed для воспроизводимости; randint, random, uniform, choice, choices, sample, shuffle; моделирование бросков; секреты — модуль secrets.
---

## math

Модуль `math` — математические функции для вещественных и целых чисел:

```python
import math

print(math.sqrt(2), math.isqrt(17))
print(math.floor(3.7), math.ceil(3.2), math.trunc(-3.7))
print(math.pi, math.e)
print(math.hypot(3, 4), math.dist((1, 1), (4, 5)))
print(math.log(math.e), math.log10(1000), math.log2(1024))
```

`isqrt` — целая часть корня для целых чисел, без потерь точности даже для огромных. `floor` округляет вниз, `ceil` — вверх, `trunc` — к нулю (для отрицательных разница видна).

Углы в тригонометрии — в **радианах**; `radians` и `degrees` переводят:

```python
import math

angle = math.radians(30)
print(round(math.sin(angle), 6), round(math.cos(math.radians(60)), 6))
print(math.degrees(math.atan2(1, 1)))
```

## Сравнение дробных

Из-за неточности `float` (урок 2.2) сравнивать дробные числа через `==` опасно. `math.isclose` сравнивает с допуском:

```python
import math

print(0.1 + 0.2 == 0.3)
print(math.isclose(0.1 + 0.2, 0.3))
print(math.isclose(1000.0, 1000.1, rel_tol=1e-3))
```

## Целочисленные функции

```python
import math

print(math.gcd(84, 36), math.lcm(4, 6))
print(math.factorial(10))
print(math.comb(5, 2), math.perm(5, 2))
print(math.prod([1, 2, 3, 4]))
```

`comb(n, k)` — число способов выбрать `k` предметов из `n` без учёта порядка, `perm(n, k)` — с учётом порядка.

## random и seed

Модуль `random` даёт **псевдослучайные** числа: их вычисляет формула из начального числа — **зерна**. По умолчанию зерно берётся из времени, и каждый запуск разный. `random.seed(число)` задаёт зерно — тогда последовательность одна и та же при каждом запуске. Так делают в тестах и в этом учебнике, чтобы вывод можно было проверить:

```python
import random

random.seed(42)
print(random.randint(1, 6), random.randint(1, 6), random.randint(1, 6))
random.seed(42)
print(random.randint(1, 6), random.randint(1, 6), random.randint(1, 6))
```

После повторного `seed(42)` числа повторились.

| Функция | Что даёт |
|---|---|
| `randint(a, b)` | целое от `a` до `b` **включительно** |
| `randrange(a, b)` | целое от `a` до `b − 1` (как `range`) |
| `random()` | дробное от 0 (включительно) до 1 |
| `uniform(a, b)` | дробное между `a` и `b` |
| `choice(seq)` | случайный элемент |
| `choices(seq, k=n)` | `n` элементов с возвращением (повторы возможны) |
| `sample(seq, n)` | `n` разных элементов |
| `shuffle(list)` | перемешать список на месте |

```python
import random

random.seed(7)
colors = ["red", "green", "blue", "yellow"]
print(random.choice(colors))
print(random.choices(colors, k=5))
print(random.sample(colors, 2))
deck = list(range(1, 11))
random.shuffle(deck)
print(deck)
print(round(random.random(), 4), round(random.uniform(10, 20), 2))
```

## Моделирование

Случайные числа позволяют **оценить** вероятность опытом: бросить кубики много раз и посчитать долю нужных исходов.

```python
import random

random.seed(2026)
trials = 100_000
sevens = 0
for _ in range(trials):
    if random.randint(1, 6) + random.randint(1, 6) == 7:
        sevens += 1
print(f"P(sum = 7) ≈ {sevens / trials:.3f}, exact {6 / 36:.3f}")
```

Чем больше испытаний, тем ближе оценка к точному значению 1/6.

## secrets

`random` годится для игр и моделей, но не для паролей и кодов: по нескольким числам можно восстановить зерно. Для безопасности есть модуль `secrets`. Его результат каждый раз разный, поэтому пример помечен как недетерминированный:

```python nondet
import secrets
import string

alphabet = string.ascii_letters + string.digits
password = "".join(secrets.choice(alphabet) for _ in range(12))
print(password, len(password))
print(secrets.token_hex(8))
```

```quiz
? Что вернёт `math.floor(-2.5)`?
= -3
> Округление вниз: −3 меньше −2,5.

? Какие числа может вернуть `random.randint(1, 3)`?
+ 1, 2 и 3
- 1 и 2
- 0, 1, 2

? Зачем `random.seed(42)`?
+ чтобы последовательность случайных чисел повторялась при каждом запуске
- чтобы числа были «случайнее»
- чтобы получить число 42

? Чем `sample(seq, 3)` отличается от `choices(seq, k=3)`?
+ sample берёт разные элементы, choices может повторять
- ничем
- choices работает только со строками
```

## Практика

````task
id: py8-dice-stats
title: Частоты бросков
---
В строке ввода — зерно и число бросков `n`. Задайте `random.seed(зерно)`, бросьте кубик `n` раз (`randint(1, 6)`) и напечатайте для каждой грани строку `грань: количество доля`, где доля — с тремя знаками, а в конце — `mean X` (среднее значение броска, два знака).
---starter
import random

seed, n = [int(s) for s in input().split()]
---solution
import random

seed, n = [int(s) for s in input().split()]
random.seed(seed)
counts = [0] * 7
total = 0
for _ in range(n):
    roll = random.randint(1, 6)
    counts[roll] += 1
    total += roll
for face in range(1, 7):
    print(f"{face}: {counts[face]} {counts[face] / n:.3f}")
print(f"mean {total / n:.2f}")
---tests
stdin: 1 600
stdout:
1: 104 0.173
2: 102 0.170
3: 103 0.172
4: 94 0.157
5: 113 0.188
6: 84 0.140
mean 3.44
===
stdin: 99 10
stdout:
1: 1 0.100
2: 5 0.500
3: 1 0.100
4: 2 0.200
5: 1 0.100
6: 0 0.000
mean 2.70
---rules
require /seed\(/ Seed the generator so the result can be checked.
---hint
Список `[0] * 7` с индексами 1–6 удобно хранит счётчики граней (индекс 0 не используется).
````

````task
id: py8-hypotenuse-table
title: Прямоугольные треугольники
---
В строке ввода — число `n`. Найдите все прямоугольные треугольники с целыми сторонами `a ≤ b < c ≤ n` и напечатайте их по строкам `a b c` в порядке возрастания `c`, затем `a`. Проверку «гипотенуза целая» делайте через `math.isqrt`, а не через `sqrt` с дробными числами. В конце — `count K`.
---starter
import math

n = int(input())
---solution
import math

n = int(input())
found = []
for a in range(1, n + 1):
    for b in range(a, n + 1):
        s = a * a + b * b
        c = math.isqrt(s)
        if c * c == s and c <= n:
            found.append((c, a, b))
for c, a, b in sorted(found):
    print(a, b, c)
print("count", len(found))
---tests
stdin: 20
stdout:
3 4 5
6 8 10
5 12 13
9 12 15
8 15 17
12 16 20
count 6
===
stdin: 4
stdout:
count 0
---rules
require /isqrt/ Use math.isqrt for an exact integer check.
---hint
`c = math.isqrt(a*a + b*b)` — целая часть корня; если `c * c` равно сумме квадратов, корень целый.
````
