---
id: alg-strings
title: Поиск подстроки — КМП и Рабин — Карп
summary: Наивный поиск и его худший случай O(n·m); встроенные in, find и count и чем count отличается от поиска всех вхождений; префикс-функция — самая длинная грань; алгоритм Кнута — Морриса — Пратта за O(n + m); период строки; скользящий хеш Рабина — Карпа и проверка совпадений.
---

## Наивный поиск

Найти все места, где строка-образец `p` длины `m` входит в текст `s` длины `n`, проще всего так: приложить образец к каждой позиции и сравнивать буквы до первого несовпадения. В худшем случае это `n · m` сравнений — например, когда текст из одних `a`, а образец `aaa…ab`: в каждой позиции почти весь образец совпадает, и только последняя буква «ломает» совпадение.

```python
def naive(s, p):
    found, steps = [], 0
    for i in range(len(s) - len(p) + 1):
        k = 0
        while k < len(p):
            steps += 1
            if s[i + k] != p[k]:
                break
            k += 1
        if k == len(p):
            found.append(i)
    return found, steps


print(naive("abracadabra", "abra"))
text = "a" * 1000
pattern = "a" * 99 + "b"
print(len(naive(text, pattern)[0]), "matches,", naive(text, pattern)[1], "comparisons")
```

В обычной работе так никто не пишет: `p in s`, `s.find(p)` и `s.count(p)` встроены в Python и быстры. Но у них свои правила. `count` считает **непересекающиеся** вхождения, а `find` находит только первое:

```python
s = "aaaa"
print(s.count("aa"), s.find("aa"), s.find("aa", 1))
print([i for i in range(len(s)) if s.startswith("aa", i)])
```

Все вхождения с пересечениями — три, с позиций 0, 1 и 2. Перебор со `startswith` их находит, но в худшем случае снова стоит `O(n · m)`. Алгоритм Кнута — Морриса — Пратта (КМП) находит все вхождения за `O(n + m)`, а его префикс-функция сама по себе отвечает на вопросы о строке, которых встроенные методы не знают, — например, о периоде.

## Префикс-функция

**Грань** строки — её префикс, который одновременно является суффиксом, но не совпадает со всей строкой. У `abacaba` грани `a` и `aba`. **Префикс-функция** `pi[i]` — длина самой длинной грани префикса `s[:i + 1]`.

Её считают за один проход. Если известно `pi[i − 1] = k`, то для `s[:i + 1]` пробуют продлить грань длины `k` буквой `s[i]`. Если `s[k] == s[i]`, новая грань — `k + 1`. Если нет, пробуют следующую по длине грань — а это `pi[k − 1]`: грань грани тоже грань. Так, пока `k` не станет 0:

```python
def prefix_function(s):
    pi = [0] * len(s)
    k = 0                                  # length of the current border
    for i in range(1, len(s)):
        while k > 0 and s[k] != s[i]:
            k = pi[k - 1]                  # fall back to the next shorter border
        if s[k] == s[i]:
            k += 1
        pi[i] = k
    return pi


for word in ["abacaba", "aabaaab", "abcd", "aaaa"]:
    print(f"{word:8}", prefix_function(word))
```

Почему это `O(n)`, хотя внутри `while`? `k` растёт не больше чем на 1 за шаг внешнего цикла, а каждый шаг `while` его уменьшает — значит, всего шагов `while` не больше `n`.

## Алгоритм КМП

КМП ведёт текст слева направо и помнит `k` — сколько букв образца сейчас совпало. При несовпадении образец не прикладывают заново с нуля: совпавшая часть `p[:k]` известна, и самое длинное возможное продолжение — её грань `pi[k − 1]`. Текст при этом никогда не перечитывается назад:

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


def kmp_search(s, p):
    """Start positions of all occurrences of p in s, overlapping ones too."""
    pi = prefix_function(p)
    found, steps = [], 0
    k = 0
    for i, ch in enumerate(s):
        while k > 0 and p[k] != ch:
            k = pi[k - 1]
            steps += 1
        steps += 1
        if p[k] == ch:
            k += 1
        if k == len(p):                    # a whole match ends at i
            found.append(i - len(p) + 1)
            k = pi[k - 1]                  # keep going: matches may overlap
    return found, steps


print(kmp_search("abracadabra", "abra"))
print(kmp_search("aaaa", "aa"))
text = "a" * 1000
print(len(kmp_search(text, "a" * 99 + "b")[0]), "matches,", kmp_search(text, "a" * 99 + "b")[1], "comparisons")
print(kmp_search("GATTACAGATTAGATTACA", "GATTA"))
```

На тексте из тысячи `a` наивный поиск сделал почти сто тысяч сравнений, КМП — меньше двух тысяч: каждая буква текста сравнивается `O(1)` раз в среднем по всему проходу.

## Период строки

Префикс-функция отвечает и на вопрос «из какого кусочка повторением склеена строка». Если самая длинная грань всей строки — `pi[-1]`, то `p = n − pi[-1]` — наименьший **период**: `s[i] == s[i + p]` для всех `i`. Строка состоит из целых копий куска длины `p`, когда `n` делится на `p`:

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


for s in ["abcabcabc", "abcabca", "zzzz", "abcd"]:
    n = len(s)
    period = n - prefix_function(s)[-1]
    whole = n % period == 0
    print(f"{s:10} period {period}  {'repeats ' + s[:period] if whole else 'not whole copies'}")
```

`abcabca` имеет период 3 (каждая буква повторяет букву на 3 левее), но это не целое число копий `abc` — последняя копия обрезана.

## Рабин — Карп: сравнение по хешу

Другой подход — сравнивать не строки, а числа. **Хеш** куска текста — число, вычисленное по его буквам; если хеши разные, куски точно разные. Полиномиальный хеш строки `c₀c₁…c_{m−1}` — это `c₀·Bᵐ⁻¹ + c₁·Bᵐ⁻² + … + c_{m−1}` по модулю `M`, где буквы заменены кодами `ord`.

Главное — **скользящий** пересчёт: при сдвиге окна на одну букву вправо хеш нового окна получается из старого за `O(1)` — вычесть вклад ушедшей буквы, умножить на `B`, прибавить новую. Встроенный `hash()` для этого не годится: он не умеет «сдвигаться», а для строк ещё и меняется от запуска к запуску.

Разные строки могут дать **одинаковый** хеш — коллизия. Поэтому при совпадении хешей строки сравнивают по-настоящему. Чтобы увидеть коллизии, возьмём нарочно маленький модуль:

```python
def rabin_karp(s, p, base=256, mod=1_000_000_007):
    n, m = len(s), len(p)
    if m > n:
        return [], 0
    high = pow(base, m - 1, mod)           # weight of the letter that leaves the window
    hp = hw = 0
    for k in range(m):
        hp = (hp * base + ord(p[k])) % mod
        hw = (hw * base + ord(s[k])) % mod
    found, false_hits = [], 0
    for i in range(n - m + 1):
        if hw == hp:
            if s[i:i + m] == p:            # equal hashes: check the letters
                found.append(i)
            else:
                false_hits += 1
        if i + m < n:                      # slide: drop s[i], add s[i + m]
            hw = ((hw - ord(s[i]) * high) * base + ord(s[i + m])) % mod
    return found, false_hits


text = "the cat sat on the mat with the hat " * 20
print(rabin_karp("abracadabra", "abra"))
print(rabin_karp(text, "the")[0][:6], "...", len(rabin_karp(text, "the")[0]), "matches")
print("mod 1e9+7: false hits", rabin_karp(text, "the")[1])
print("mod 31:    false hits", rabin_karp(text, "the", mod=31)[1])
```

С модулем 31 хеш принимает всего 31 значение, и ложных совпадений много; с модулем около 10⁹ на таком тексте их нет. Python сам следит, чтобы `%` с отрицательным числом давал неотрицательный остаток, — в Си или Java после вычитания пришлось бы прибавлять `mod`.

Рабин — Карп работает в среднем за `O(n + m)`, а сильнее всего — когда образцов **много одинаковой длины**: хеши всех образцов кладут в множество и за один проход по тексту проверяют каждое окно.

```quiz
? Сколько вхождений "aa" в "aaaa" вернёт "aaaa".count("aa")?
+ 2 — count считает непересекающиеся вхождения
- 3
- 1

? Что такое pi[i] — префикс-функция?
+ длина самой длинной грани s[:i + 1] — префикса, который также суффикс и не равен всей строке
- позиция первого вхождения буквы s[i]
- число вхождений s[i] в строку

? Что делает КМП при несовпадении буквы, если совпало k букв образца?
+ переходит к k = pi[k - 1] и сравнивает ту же букву текста снова, не возвращаясь по тексту
- сдвигает образец на одну позицию и сравнивает с начала
- начинает с k = 0 со следующей буквы

? Зачем Рабин — Карп сравнивает строки, если хеши совпали?
+ разные строки могут иметь одинаковый хеш (коллизия)
- чтобы пересчитать хеш
- сравнение нужно только для первой позиции
```

## Практика

````task
id: alg-ex-8-find-all
title: Все вхождения
---
Напишите `find_all(text, pattern)` — список позиций всех вхождений `pattern` в `text`, **включая пересекающиеся**, за `O(n + m)` алгоритмом КМП. Методы строк для поиска (`find`, `index`, `count`, `startswith`) и модуль `re` не используйте. Пустой образец в тестах не встречается.
---starter
def prefix_function(s):
    pi = [0] * len(s)
    # your code here
    return pi


def find_all(text, pattern):
    pass


print(find_all("abababa", "aba"))
print(find_all("mississippi", "issi"))
print(find_all("abc", "abcd"))
print(find_all("aaaaa", "a"))
print(find_all("xyz", "q"))
print(len(find_all("ab" * 5000, "abab")))
---solution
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


def find_all(text, pattern):
    pi = prefix_function(pattern)
    found = []
    k = 0
    for i, ch in enumerate(text):
        while k > 0 and pattern[k] != ch:
            k = pi[k - 1]
        if pattern[k] == ch:
            k += 1
        if k == len(pattern):
            found.append(i - len(pattern) + 1)
            k = pi[k - 1]
    return found


print(find_all("abababa", "aba"))
print(find_all("mississippi", "issi"))
print(find_all("abc", "abcd"))
print(find_all("aaaaa", "a"))
print(find_all("xyz", "q"))
print(len(find_all("ab" * 5000, "abab")))
---tests
stdout:
[0, 2, 4]
[1, 4]
[]
[0, 1, 2, 3, 4]
[]
4999
---rules
forbid /\.(find|index|count|startswith)\(/ Search with KMP, not with string methods.
forbid /\bre\./ Search with KMP, not with regular expressions.
---hint
Когда совпал весь образец (`k == len(pattern)`), запишите позицию `i − len(pattern) + 1` и продолжайте с `k = pi[k − 1]` — так находятся и пересекающиеся вхождения.
````

````task
id: alg-ex-8-period
title: Повторяющийся узор
---
Лента узора — строка. Напишите `unit(s)` — самый короткий кусок, повторением которого **целиком** склеена строка `s` (несколько полных копий подряд). Если такого куска короче самой строки нет, верните всю строку; для пустой строки верните `""`. Решите через префикс-функцию: наименьший период — `len(s) − pi[-1]`.
---starter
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


def unit(s):
    pass


for s in ["abcabcabc", "abab", "aaaaaa", "abcab", "x", "", "xyxyxyx", "abaaba"]:
    print(repr(s), "->", repr(unit(s)))
---solution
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


def unit(s):
    if not s:
        return ""
    period = len(s) - prefix_function(s)[-1]
    if len(s) % period == 0:
        return s[:period]
    return s


for s in ["abcabcabc", "abab", "aaaaaa", "abcab", "x", "", "xyxyxyx", "abaaba"]:
    print(repr(s), "->", repr(unit(s)))
---tests
stdout:
'abcabcabc' -> 'abc'
'abab' -> 'ab'
'aaaaaa' -> 'a'
'abcab' -> 'abcab'
'x' -> 'x'
'' -> ''
'xyxyxyx' -> 'xyxyxyx'
'abaaba' -> 'aba'
---hint
Период `p = len(s) − pi[-1]` — наименьший сдвиг, при котором строка совпадает сама с собой. Строка склеена из целых копий `s[:p]`, только если `len(s) % p == 0`; иначе ответ — вся строка (например, `abcab`: период 3, но 5 на 3 не делится).
````
