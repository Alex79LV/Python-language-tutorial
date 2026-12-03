---
id: alg-cp-numbers
title: Числа и биты
summary: НОД алгоритмом Евклида, math.gcd и math.lcm; быстрое возведение в степень и pow(a, b, m); ответ по модулю 10⁹ + 7, обратный элемент pow(a, -1, m); решето Эратосфена и разложение на множители до √n с math.isqrt; math.comb и треугольник Паскаля по модулю; подмножества как битовые маски, операции &, |, ^, <<, int.bit_count; перебор масок.
---

## НОД и НОК

**Наибольший общий делитель** считают алгоритмом Евклида: `gcd(a, b) = gcd(b, a % b)`, а `gcd(a, 0) = a`. Остаток уменьшается быстро — шагов `O(log min(a, b))`. В Python есть готовые `math.gcd` и `math.lcm` (Python 3.9) — оба принимают сколько угодно чисел:

```python
import math


def gcd(a, b):
    while b:
        a, b = b, a % b
    return a


print(gcd(84, 36), math.gcd(84, 36), math.gcd(12, 18, 27))
print(math.lcm(4, 6), math.lcm(4, 6, 10))
# buses every 12, 18 and 30 minutes: when do all three leave together again?
print(math.lcm(12, 18, 30), "minutes")
```

Через НОД сокращают дроби и находят наименьшее общее кратное: `lcm(a, b) = a // gcd(a, b) * b`.

## Быстрое возведение в степень

`a ** n` перемножением `n` раз — `O(n)`. Но `a¹⁰⁰ = (a⁵⁰)²`, `a⁵⁰ = (a²⁵)²`, `a²⁵ = a · a²⁴`… — каждый шаг делит показатель пополам, и умножений нужно `O(log n)`. В цикле это проход по битам показателя:

```python
def power(a, n, m):
    """a ** n % m with O(log n) multiplications."""
    result = 1
    a %= m
    while n:
        if n & 1:                   # the lowest bit of n is 1: this power of a is in the product
            result = result * a % m
        a = a * a % m               # a, a^2, a^4, a^8, ...
        n >>= 1
    return result


MOD = 10**9 + 7
print(power(2, 10, 1000), power(3, 200, 50))
print(power(2, 10**18, MOD), pow(2, 10**18, MOD))
```

Встроенная `pow(a, n, m)` делает то же самое. Остаток берут после **каждого** умножения: целые в Python не переполняются, но число `2^(10¹⁸)` не поместится ни в какую память.

Поэтому в задачах, где ответ огромен («число способов…»), просят напечатать его **по модулю** `10⁹ + 7` — простого числа. Складывать, вычитать и умножать можно, беря остаток на каждом шаге. Делить так нельзя — вместо деления на `b` умножают на **обратный** элемент: `pow(b, -1, m)` (Python 3.8) находит `x` с `b · x % m == 1`:

```python
MOD = 10**9 + 7
inv3 = pow(3, -1, MOD)
print(inv3, 3 * inv3 % MOD)
print(12 * inv3 % MOD)                         # 12 / 3 modulo MOD

a, b = 6 * 10**17 + 6, 6                       # a is divisible by b
print(a // b % MOD)                            # the true answer
print(a % MOD * pow(b, -1, MOD) % MOD)         # the same: multiply by the inverse
print(a % MOD // b % MOD)                      # wrong: // after % breaks the answer
```

Когда числа хранятся только по модулю, `//` даёт неверный ответ, а умножение на обратный элемент — верный (если `a` делится на `b` нацело). Обратный элемент по простому модулю есть у всех чисел, кроме кратных модулю.

## Простые числа

Проверка `n` на простоту перебором делителей до `√n` — `O(√n)`; `math.isqrt(n)` даёт целый корень без ошибок `float`. Тот же перебор раскладывает число на множители:

```python
import math


def factorize(n):
    factors = []
    d = 2
    while d * d <= n:
        while n % d == 0:
            factors.append(d)
            n //= d
        d += 1
    if n > 1:
        factors.append(n)              # what is left is prime
    return factors


print(factorize(360), factorize(97), factorize(2**10 * 3**5))
print(math.isqrt(10**30), math.isqrt(99))
```

Если простых нужно **много** (все до 10⁶), каждое проверять отдельно долго. **Решето Эратосфена**: выписать числа, и для каждого ещё не вычеркнутого `p` вычеркнуть его кратные, начиная с `p²` (меньшие кратные уже вычеркнуты меньшими делителями). Время `O(n log log n)` — почти линейное:

```python
import math


def sieve(n):
    is_prime = [True] * (n + 1)
    is_prime[0] = is_prime[1] = False
    for p in range(2, math.isqrt(n) + 1):
        if is_prime[p]:
            is_prime[p * p::p] = [False] * len(range(p * p, n + 1, p))   # slice assignment: fast
    return is_prime


flags = sieve(100)
primes = [i for i, ok in enumerate(flags) if ok]
print(len(primes), primes[:10], primes[-3:])
print(sum(sieve(10**6)))
```

Присваивание срезу вычёркивает все кратные одной операцией — так быстрее, чем цикл по ним в Python.

## Сочетания

Число способов выбрать `k` предметов из `n` — `math.comb(n, k)` (Python 3.8). Если ответ нужен по модулю, а вопросов много, строят **треугольник Паскаля** — `C(n, k) = C(n−1, k−1) + C(n−1, k)` — это ДП (урок A 5.2) только со сложением:

```python
import math

MOD = 10**9 + 7
print(math.comb(5, 2), math.comb(52, 5), math.comb(10, 0), math.comb(3, 5))

N = 500
C = [[0] * (N + 1) for _ in range(N + 1)]
for n in range(N + 1):
    C[n][0] = 1
    for k in range(1, n + 1):
        C[n][k] = (C[n - 1][k - 1] + C[n - 1][k]) % MOD
print(C[500][250], math.comb(500, 250) % MOD)
```

## Подмножества как биты

Подмножество из `n ≤ 20` предметов удобно хранить одним целым числом — **маской**: бит `i` равен 1, если предмет `i` взят. Операции над множествами становятся битовыми:

- пустое множество — `0`, один предмет `{i}` — `1 << i`, все `n` предметов — `(1 << n) - 1`;
- входит ли `i` в `A` — `A >> i & 1`;
- объединение и пересечение — `A | B` и `A & B`;
- добавить и убрать `i` — `A | 1 << i` и `A & ~(1 << i)`;
- размер — `A.bit_count()` (Python 3.10).

Все подмножества — это все числа от `0` до `2ⁿ − 1`, перебор — один цикл `range(1 << n)`:

```python
items = ["tent", "stove", "rope", "lamp"]
weight = [5, 2, 1, 3]
value = [8, 5, 2, 6]
LIMIT = 7

best = (0, 0)
for mask in range(1 << len(items)):
    w = sum(weight[i] for i in range(len(items)) if mask >> i & 1)
    v = sum(value[i] for i in range(len(items)) if mask >> i & 1)
    if w <= LIMIT and v > best[0]:
        best = (v, mask)
v, mask = best
print(v, f"{mask:04b}", [items[i] for i in range(len(items)) if mask >> i & 1])
print((0b1011).bit_count(), 0b1011 | 0b0100, 0b1011 & 0b0110, 0b1011 ^ 0b1111)
```

Это тот же рюкзак, что и в уроке A 5.3, но полным перебором — `O(2ⁿ · n)`, годится для `n ≤ 20`. Маски бывают и **состоянием ДП**: «множество уже посещённых городов» в задаче коммивояжёра даёт `O(2ⁿ · n²)` вместо `O(n!)`.

```quiz
? Почему алгоритм Евклида быстрый?
+ остатки быстро уменьшаются: шагов порядка логарифма от меньшего числа
- он перебирает только простые делители
- он использует таблицу простых чисел

? Сколько умножений нужно, чтобы возвести в степень 10¹⁸ быстрым возведением?
+ около сотни — не больше двух на каждый из 60 битов показателя
- 10¹⁸
- около миллиона

? Почему в решете вычёркивание начинают с p²?
+ меньшие кратные p уже вычеркнуты меньшими простыми делителями
- p² — наименьшее простое после p
- иначе вычеркнется само p и p + 1

? Как проверить, что предмет i входит в подмножество с маской A?
+ A >> i & 1
- A & i
- A | 1 << i
```

## Практика

````task
id: alg-ex-7-prime-queries
title: Сколько простых
---
Первая строка — число вопросов `q`, вторая — `q` чисел `x` (`0 ≤ x ≤ 100 000`). Для каждого `x` нужно количество простых чисел, не больших `x`; ответы — одной строкой через пробел. Постройте решето **один раз** до наибольшего `x`, а потом префиксные суммы (урок A 7.2) — чтобы каждый ответ брался готовым.
---starter
import sys
import math


def sieve(n):
    pass


def main():
    data = sys.stdin.read().split()
    # your code here


main()
---solution
import sys
import math
from itertools import accumulate


def sieve(n):
    is_prime = [True] * (n + 1)
    is_prime[0] = False
    if n >= 1:
        is_prime[1] = False
    for p in range(2, math.isqrt(n) + 1):
        if is_prime[p]:
            is_prime[p * p::p] = [False] * len(range(p * p, n + 1, p))
    return is_prime


def main():
    data = list(map(int, sys.stdin.read().split()))
    xs = data[1:1 + data[0]]
    count = list(accumulate(map(int, sieve(max(xs)))))   # count[x] = primes <= x
    print(*(count[x] for x in xs))


main()
---tests
stdin: 5\n10 2 1 100 30
stdout:
4 1 0 25 10
===
stdin: 3\n0 0 1
stdout:
0 0 0
===
stdin: 4\n100000 99991 99990 2
stdout:
9592 9592 9591 1
---hint
`accumulate(map(int, flags))` даёт число простых среди `0..x`. Без `int` первый элемент останется `False`, и для `x = 0` напечатается `False` вместо `0`. Осторожно и с самим решетом при `x = 0`: в списке длины 1 нет элемента `[1]`.
````

````task
id: alg-ex-7-power
title: Своя степень по модулю
---
Напишите `power(a, n, m)` — `a ** n % m` быстрым возведением в степень, без `**` и встроенной `pow`. Затем `count_strings(length, letters)` — сколько разных строк длины `length` из `letters` букв, по модулю `10**9 + 7` (это `letters ** length`). Учтите `m = 1` (любое число по модулю 1 — это 0) и `n = 0`.
---starter
MOD = 10**9 + 7


def power(a, n, m):
    pass


def count_strings(length, letters):
    pass


print(power(2, 10, 1000), power(7, 0, 13), power(5, 3, 1), power(0, 0, 7))
print(power(3, 10**18, MOD))
print(count_strings(3, 2), count_strings(10, 26), count_strings(10**12, 33))
---solution
MOD = 10**9 + 7


def power(a, n, m):
    result = 1 % m
    a %= m
    while n:
        if n & 1:
            result = result * a % m
        a = a * a % m
        n >>= 1
    return result


def count_strings(length, letters):
    return power(letters, length, MOD)


print(power(2, 10, 1000), power(7, 0, 13), power(5, 3, 1), power(0, 0, 7))
print(power(3, 10**18, MOD))
print(count_strings(3, 2), count_strings(10, 26), count_strings(10**12, 33))
---tests
stdout:
24 1 0 1
246336683
8 94665207 9553931
---rules
forbid /\bpow\(/ Write fast exponentiation yourself, without pow().
forbid /\*\*\s*[a-z(]/ Do not use ** with a variable exponent.
---hint
Начните с `result = 1 % m` — так при `m = 1` и `n = 0` получится 0. В цикле: если младший бит `n` равен 1, умножить `result` на `a`; затем `a = a * a % m` и `n >>= 1`.
````
