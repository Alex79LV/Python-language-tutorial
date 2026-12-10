---
id: alg-palindromes
title: Палиндромы и алгоритм Манакера
summary: Проверка палиндрома срезом; расширение от центра — самый длинный палиндром за O(n²); алгоритм Манакера за O(n) — разделители между буквами и зеркальная подсказка; число палиндромов-подстрок; кратчайший палиндром дописыванием в начало через префикс-функцию.
---

## Палиндром и его центр

**Палиндром** читается одинаково слева направо и справа налево: `level`, `abba`. Проверить строку целиком просто — сравнить её с перевёрнутой срезом `s[::-1]`. Интереснее найти **самую длинную подстроку**-палиндром или сосчитать все такие подстроки.
У каждого палиндрома есть **центр**: буква (у нечётной длины, `level`) или промежуток между буквами (у чётной, `abba`). В строке длины `n` всего `2n − 1` центров. От каждого можно **расширяться**, пока буквы по краям совпадают, — это `O(n²)` в худшем случае, например на строке из одинаковых букв:

```python
def longest_expand(s):
    best, steps = (0, 0), 0                # (length, start) of the best palindrome
    for c in range(2 * len(s) - 1):
        l, r = c // 2, (c + 1) // 2        # even c: a letter, odd c: a gap
        while l >= 0 and r < len(s) and s[l] == s[r]:
            steps += 1
            l, r = l - 1, r + 1
        length = r - l - 1
        if length > best[0]:
            best = (length, l + 1)
    return s[best[1]:best[1] + best[0]], steps


for word in ["level", "abba", "racecar", "banana", "abc"]:
    print(f"{word:8} {word == word[::-1]!s:5} longest {longest_expand(word)[0]!r}")
print("2000 x 'a':", longest_expand("a" * 2000)[1], "steps")
```

Строгое `>` оставляет самый **левый** из палиндромов одинаковой длины: у `abc` это `a`.

## Алгоритм Манакера

Манакер избавляется от двух неудобств. Первое — два вида центров: между буквами вставляют разделитель `#`, и у строки `t = #a#b#b#a#` все палиндромы нечётные, с центром в символе. Палиндром в `t` с радиусом `p` (столько символов с каждой стороны от центра) соответствует палиндрому длины `p` в исходной строке.

Второе — повторные сравнения. Алгоритм помнит палиндром, который дотянулся **дальше всех вправо**: центр `center` и правый край `right`. Если новая позиция `i` лежит внутри него, у неё есть **зеркальная** позиция `2·center − i` слева, радиус которой уже известен. Внутри большого палиндрома картина слева и справа одинакова, поэтому радиус в `i` не меньше `min(right − i, p[зеркала])` — с этого и начинают расширение. Каждое успешное сравнение сдвигает `right` вправо, а `right` не больше длины `t`, поэтому всего сравнений `O(n)`:

```python
def manacher(s):
    """p[i]: radius of the longest palindrome of t = '#a#b#...#' centred at t[i]."""
    t = "#" + "#".join(s) + "#"
    p = [0] * len(t)
    center = right = 0                     # the palindrome that reaches furthest right
    steps = 0
    for i in range(len(t)):
        if i < right:
            p[i] = min(right - i, p[2 * center - i])   # the mirror gives a head start
        while i - p[i] - 1 >= 0 and i + p[i] + 1 < len(t) and t[i - p[i] - 1] == t[i + p[i] + 1]:
            p[i] += 1
            steps += 1
        if i + p[i] > right:
            center, right = i, i + p[i]
    return p, steps


def longest(s):
    p, _ = manacher(s)
    length, i = max((p[i], -i) for i in range(len(p)))   # -i: the leftmost wins a tie
    start = (-i - length) // 2
    return s[start:start + length]


print(manacher("abba")[0])
for word in ["level", "abba", "banana", "abc", "forgeeksskeegfor", ""]:
    print(repr(word), "->", repr(longest(word)))
print("2000 x 'a':", manacher("a" * 2000)[1], "steps")
```

`p` для `abba` — радиусы в строке `#a#b#b#a#`: в середине, на `#` между двумя `b`, радиус 4 — это весь `abba`. Палиндром с центром `t[i]` и радиусом `p` начинается в исходной строке с позиции `(i − p) // 2`.

На строке из двух тысяч `a` расширение от центров сделало два миллиона шагов, а Манакер — четыре тысячи.

## Сколько палиндромов

Палиндром с центром `t[i]` и радиусом `p[i]` содержит внутри себя палиндромы с тем же центром и меньшими радиусами. Из них настоящим подстрокам соответствуют `(p[i] + 1) // 2`: например, радиус 3 на букве даёт палиндромы длины 1 и 3. Сложив по всем центрам, получаем число палиндромов-подстрок (одинаковые подстроки в разных местах считаются отдельно) за `O(n)`. Сверим с перебором всех подстрок:

```python
import random


def manacher(s):
    t = "#" + "#".join(s) + "#"
    p = [0] * len(t)
    center = right = 0
    for i in range(len(t)):
        if i < right:
            p[i] = min(right - i, p[2 * center - i])
        while i - p[i] - 1 >= 0 and i + p[i] + 1 < len(t) and t[i - p[i] - 1] == t[i + p[i] + 1]:
            p[i] += 1
        if i + p[i] > right:
            center, right = i, i + p[i]
    return p


def count_palindromes(s):
    return sum((r + 1) // 2 for r in manacher(s))


def count_slow(s):
    return sum(1 for i in range(len(s)) for j in range(i + 1, len(s) + 1) if s[i:j] == s[i:j][::-1])


print(count_palindromes("aaa"), count_palindromes("abc"), count_palindromes("abba"))
random.seed(94)
for _ in range(500):
    s = "".join(random.choice("ab") for _ in range(random.randint(0, 12)))
    assert count_palindromes(s) == count_slow(s), s
print("500 random strings: same counts")
```

Алфавит из двух букв нарочно: на нём палиндромов много, и ошибки в границах проявляются чаще.

## Дописать до палиндрома

Последний приём связывает палиндромы с префикс-функцией (урок A 8.3). Какое наименьшее число букв нужно дописать **в начало** строки `s`, чтобы получился палиндром? Надо найти самый длинный префикс `s`, который сам палиндром, — остальное перевёрнутым дописать спереди.

Самый длинный префикс-палиндром — это самая длинная грань строки `s + "|" + s[::-1]`: префикс `s`, совпадающий с суффиксом перевёрнутой `s`, — палиндром. Разделитель `|` (которого нет в `s`) не даёт грани перейти через середину:

```python
def prefix_function(s):
    pi = [0] * len(s)
    k = 0
    for i in range(1, len(s)):
        while k > 0 and s[k] != s[i]:
            k = pi[k - 1]
        if s[k] == s[i]:
            k += 1
        pi[i] = k
    return pi


def shortest_palindrome(s):
    k = prefix_function(s + "|" + s[::-1])[-1]   # longest palindromic prefix
    return s[k:][::-1] + s


for s in ["abacd", "aacecaaa", "abcd", "level", ""]:
    print(repr(s), "->", repr(shortest_palindrome(s)))
```

У `aacecaaa` самый длинный префикс-палиндром — `aacecaa`, и дописать нужно всего одну `a`.

```quiz
? Сколько центров у палиндромов в строке длины n?
+ 2n − 1: n букв и n − 1 промежутков между ними
- n
- n²

? Зачем Манакер вставляет # между буквами?
+ чтобы у всех палиндромов был центр в символе и не различать чётную и нечётную длину
- чтобы строка стала палиндромом
- чтобы ускорить сравнение букв

? Откуда Манакер берёт начальный радиус для позиции i внутри дальнего палиндрома?
+ из радиуса зеркальной позиции 2·center − i, но не больше right − i
- всегда с нуля
- из радиуса предыдущей позиции i − 1

? Почему алгоритм Манакера работает за O(n)?
+ каждое успешное сравнение сдвигает правую границу right, а она не превосходит длины строки
- потому что каждый палиндром проверяется один раз
- потому что строка с # вдвое короче
```

## Практика

````task
id: alg-ex-9-longest-pal
title: Самый длинный палиндром
---
Напишите `longest_palindrome(s)` — самую длинную подстроку-палиндром строки `s` за `O(n)` алгоритмом Манакера; из нескольких одинаковой длины — самую левую; для пустой строки — `""`. Перевёрнутые срезы `[::-1]` и функцию `reversed` не используйте.
---starter
def longest_palindrome(s):
    pass


for s in ["babad", "cbbd", "a", "", "abacdfgdcaba", "xyzzyxabcba"]:
    print(repr(s), "->", repr(longest_palindrome(s)))
s = "ab" * 3000 + "c" + "ba" * 3000
print(len(longest_palindrome(s)))
---solution
def longest_palindrome(s):
    t = "#" + "#".join(s) + "#"
    p = [0] * len(t)
    center = right = 0
    for i in range(len(t)):
        if i < right:
            p[i] = min(right - i, p[2 * center - i])
        while i - p[i] - 1 >= 0 and i + p[i] + 1 < len(t) and t[i - p[i] - 1] == t[i + p[i] + 1]:
            p[i] += 1
        if i + p[i] > right:
            center, right = i, i + p[i]
    length, i = max((p[i], -i) for i in range(len(p)))
    start = (-i - length) // 2
    return s[start:start + length]


for s in ["babad", "cbbd", "a", "", "abacdfgdcaba", "xyzzyxabcba"]:
    print(repr(s), "->", repr(longest_palindrome(s)))
s = "ab" * 3000 + "c" + "ba" * 3000
print(len(longest_palindrome(s)))
---tests
stdout:
'babad' -> 'bab'
'cbbd' -> 'bb'
'a' -> 'a'
'' -> ''
'abacdfgdcaba' -> 'aba'
'xyzzyxabcba' -> 'xyzzyx'
12001
---rules
forbid /\[::-1\]/ Use Manacher's radii, not reversed slices.
forbid /\breversed\(/ Use Manacher's radii, not reversed().
---hint
Постройте `t = "#" + "#".join(s) + "#"` и радиусы `p`. Лучший центр — `max((p[i], -i) ...)`: при равной длине выигрывает меньший `i`. Начало в `s` — `(i − p[i]) // 2`, длина — `p[i]`.
````

````task
id: alg-ex-9-count-pal
title: Сколько палиндромов
---
Напишите `count_palindromes(s)` — число подстрок `s`, которые являются палиндромами (одинаковые подстроки в разных местах считаются отдельно), за `O(n)` алгоритмом Манакера: по каждому центру `(p[i] + 1) // 2` палиндромов.
---starter
def count_palindromes(s):
    pass


for s in ["abc", "aaa", "abba", "", "racecar", "abacaba"]:
    print(repr(s), count_palindromes(s))
print(count_palindromes("a" * 3000))
print(count_palindromes("ab" * 2000))
---solution
def count_palindromes(s):
    t = "#" + "#".join(s) + "#"
    p = [0] * len(t)
    center = right = 0
    for i in range(len(t)):
        if i < right:
            p[i] = min(right - i, p[2 * center - i])
        while i - p[i] - 1 >= 0 and i + p[i] + 1 < len(t) and t[i - p[i] - 1] == t[i + p[i] + 1]:
            p[i] += 1
        if i + p[i] > right:
            center, right = i, i + p[i]
    return sum((r + 1) // 2 for r in p)


for s in ["abc", "aaa", "abba", "", "racecar", "abacaba"]:
    print(repr(s), count_palindromes(s))
print(count_palindromes("a" * 3000))
print(count_palindromes("ab" * 2000))
---tests
stdout:
'abc' 3
'aaa' 6
'abba' 6
'' 0
'racecar' 10
'abacaba' 12
4501500
4002000
---hint
Радиус `p[i]` в строке с `#` равен длине палиндрома в `s`. Внутри него с тем же центром лежат палиндромы длины `p[i]`, `p[i] − 2`, … — всего `(p[i] + 1) // 2` настоящих подстрок (у `#`-центров длины чётные, у буквенных — нечётные).
````
