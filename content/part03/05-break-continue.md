---
id: break-continue
title: break, continue и else у циклов
summary: Досрочный выход из цикла break; пропуск итерации continue; while True с break; флаг против break; else у цикла — «не нашли»; простые числа; break во вложенных циклах.
---

## break: выйти досрочно

`break` немедленно **заканчивает** цикл — оставшиеся итерации не выполняются, программа идёт к строке после цикла. Так поиск останавливается, как только нашёл:

```python
n = 91
for d in range(2, n):
    if n % d == 0:
        print("first divisor of", n, "is", d)
        break
print("search finished")
```

Без `break` цикл перебрал бы все 89 чисел; с ним — остановился на 7.

## continue: пропустить итерацию

`continue` пропускает **остаток** текущей итерации и переходит к следующей. Удобно, чтобы отсеять неподходящие значения в начале тела, а не вкладывать всё в `if`:

```python
for k in range(1, 16):
    if k % 3 == 0:
        continue              # skip multiples of 3
    print(k, end=" ")
print()
```

Обе команды показаны на блок-схеме [break and continue](#/flow/break-continue).

## while True и break

Иногда проще написать «повторять всегда» и выйти изнутри, когда пора. Так цикл с сигнальным значением (урок 3.3) читает число в **одном** месте:

```python stdin="12\n7\n30\n0"
total = 0
while True:
    value = int(input())
    if value == 0:
        break
    total += value
print("sum:", total)
```

`while True` без `break` внутри — бесконечный цикл; с `break` — обычный приём. Главное, чтобы выход был достижим.

## else у цикла

У `for` и `while` может быть блок `else`. Он выполняется, если цикл закончился **сам** — перебрал всё или условие стало ложным, — и **не** выполняется, если цикл прервал `break`. Читайте его как «не нашли»:

```python stdin="97"
n = int(input())
for d in range(2, n):
    if n % d == 0:
        print(n, "is not prime: divisible by", d)
        break
else:
    print(n, "is prime")
```

Если делитель нашёлся — `break`, и `else` пропускается. Если цикл дошёл до конца — делителей нет, число простое. Ход — на схеме [for-else: search](#/flow/for-else).

Без `else` то же делают **флагом** — переменной, которая запоминает, случилось ли событие:

```python stdin="97"
n = int(input())
found = False
for d in range(2, n):
    if n % d == 0:
        found = True
        break
if found:
    print(n, "is not prime")
else:
    print(n, "is prime")
```

Оба способа правильные. `else` у цикла короче, но многие программисты его не знают — флаг понятнее читателю. Выбирайте то, что яснее в конкретном месте.

Делители достаточно проверять до `√n`: если у `n` есть делитель больше корня, то есть и парный меньше. Для больших чисел это намного быстрее — об оценке скорости алгоритмов см. раздел «Алгоритмы».

## break во вложенных циклах

`break` выходит только из **того** цикла, в котором написан, — внешний продолжается:

```python
for row in range(1, 4):
    for col in range(1, 6):
        if col > row:
            break               # leaves only the inner loop
        print(col, end=" ")
    print()
```

Чтобы прервать оба цикла, обычно ставят флаг и проверяют его во внешнем цикле — или выносят циклы в функцию и выходят через `return` (часть 6).

```quiz
? Что делает `continue`?
+ пропускает остаток текущей итерации и переходит к следующей
- заканчивает цикл
- повторяет текущую итерацию
> Цикл продолжается.

? Когда выполняется `else` у цикла `for`?
+ когда цикл дошёл до конца без break
- когда цикл прервал break
- всегда после цикла
> «Не нашли».

? Что напечатает `for i in range(5):` / `if i == 3: break` / `print(i, end=" ")`?
= 0 1 2
> На i = 3 цикл прерывается до печати.

? Из какого цикла выходит break во вложенных циклах?
+ только из того, в котором он написан
- из всех циклов сразу
- из внешнего
> Внешний цикл продолжается.
```

## Практика

````task
id: py3-primes
title: Простые числа до n
---
В строке ввода — число `n` (от 2). Напечатайте все простые числа от 2 до `n` включительно через пробел, а на второй строке — `count K`. Проверяйте делители только до корня: пока `d * d <= k`.
---starter
n = int(input())
---solution
n = int(input())
count = 0
for k in range(2, n + 1):
    d = 2
    while d * d <= k:
        if k % d == 0:
            break
        d += 1
    else:
        print(k, end=" ")
        count += 1
print()
print("count", count)
---tests
stdin: 30
stdout:
2 3 5 7 11 13 17 19 23 29
count 10
===
stdin: 2
stdout:
2
count 1
===
stdin: 100
stdout:
2 3 5 7 11 13 17 19 23 29 31 37 41 43 47 53 59 61 67 71 73 79 83 89 97
count 25
---hint
Внутренний цикл `while d * d <= k` с `break` при найденном делителе и `else` — «делителей нет, число простое». Можно и флагом.
````

````task
id: py3-password
title: Три попытки
---
Правильный пароль — `python314`. Во вводе — попытки, по одной на строке (их может быть меньше трёх, если пароль угадан раньше). Программа даёт не больше трёх попыток: после неверной печатает `wrong, N left` (сколько осталось), после верной — `access granted` и заканчивает. Если все три неверны — `access denied`. Используйте `for` с `else`.
---starter
PASSWORD = "python314"
---solution
PASSWORD = "python314"
for attempt in range(3, 0, -1):
    if input() == PASSWORD:
        print("access granted")
        break
    print(f"wrong, {attempt - 1} left")
else:
    print("access denied")
---tests
stdin: python314
stdout:
access granted
===
stdin: python\npython314
stdout:
wrong, 2 left
access granted
===
stdin: a\nb\nc
stdout:
wrong, 2 left
wrong, 1 left
wrong, 0 left
access denied
---rules
require /else\s*:/ Use else with the loop.
---hint
`for attempt in range(3, 0, -1)` — 3, 2, 1: осталось попыток после этой — `attempt − 1`. При верном пароле — `break`, а `else` цикла сработает, только если `break` не было.
````

````task
id: py3-skip-odd
title: Сумма без лишних
---
Во вводе — целые числа по одному на строке, последнее — 0 (не считается). Посчитайте сумму только **положительных чётных** чисел, пропуская остальные с помощью `continue`. Напечатайте `sum S` и `skipped K` — сколько чисел пропущено.
---starter
total = 0
skipped = 0
---solution
total = 0
skipped = 0
while True:
    value = int(input())
    if value == 0:
        break
    if value < 0 or value % 2 != 0:
        skipped += 1
        continue
    total += value
print("sum", total)
print("skipped", skipped)
---tests
stdin: 4\n7\n-2\n10\n3\n0
stdout:
sum 14
skipped 3
===
stdin: 1\n3\n0
stdout:
sum 0
skipped 2
---rules
require /continue/ Use continue.
---hint
`while True` с `break` на нуле; неподходящие — `skipped += 1` и `continue`.
````
