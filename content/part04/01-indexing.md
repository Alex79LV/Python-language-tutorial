---
id: str-index
title: Строка — последовательность символов
summary: len и индексы с нуля, отрицательные индексы, IndexError; перебор по индексу; строки неизменяемы; склейка и повторение; in и not in; сравнение строк по кодам символов.
---

## Индексы

Строка — это **последовательность** символов, у каждого есть номер — *индекс*. Счёт идёт **с нуля**. Символ достают квадратными скобками:

```python
word = "Python"
print(word[0])
print(word[1])
print(word[5])
print(len(word))
```

`len` возвращает длину строки — число символов. У строки из 6 символов индексы от 0 до 5: последний индекс на единицу меньше длины.

| `P` | `y` | `t` | `h` | `o` | `n` |
|---|---|---|---|---|---|
| 0 | 1 | 2 | 3 | 4 | 5 |
| −6 | −5 | −4 | −3 | −2 | −1 |

**Отрицательные индексы** считают с конца: `word[-1]` — последний символ, `word[-2]` — предпоследний. Это короче, чем `word[len(word) - 1]`:

```python
word = "Python"
print(word[-1], word[-2], word[-6])
print(word[len(word) - 1])
```

Индекс за пределами строки — ошибка `IndexError`. Самая частая причина — индекс, равный длине:

```python error="IndexError"
word = "Python"
print(word[len(word)])
```

## Перебор с индексом

Цикл `for letter in word` (урок 3.4) даёт символы, но не их номера. Если номер нужен, перебирают индексы через `range(len(...))`:

```python
word = "level"
for i in range(len(word)):
    print(i, word[i])
```

Так можно сравнить символ с соседом или с символом «в зеркале». Проверка палиндрома — строка читается одинаково в обе стороны:

```python
word = "racecar"
is_palindrome = True
for i in range(len(word) // 2):
    if word[i] != word[-1 - i]:
        is_palindrome = False
        break
print(word, "palindrome:", is_palindrome)
```

Символу с индексом `i` в зеркале соответствует `-1 - i`: для `i = 0` это `-1`, последний символ. Хватает половины строки — дальше пары повторяются.

## Строки неизменяемы

Строку нельзя изменить «на месте»: присваивание символу — ошибка.

```python error="TypeError"
name = "Jhon"
name[1] = "o"
```

Вместо этого строят **новую** строку и связывают с ней ту же переменную. Склейка — оператор `+`, повторение — `*`:

```python
name = "Jhon"
name = name[0] + "oh" + name[3]
print(name)
print("-" * 10)
print("ab" * 3)
```

Новую строку часто собирают в цикле: начинают с пустой `""` и добавляют по символу.

```python
text = "hello"
result = ""
for ch in text:
    result = ch + result
print(result)
```

Каждый символ ставится **перед** уже собранным — так строка переворачивается. В следующем уроке это же сделает срез `text[::-1]`.

## in и not in

`in` проверяет, есть ли в строке подстрока — не только один символ:

```python
email = "anna@example.com"
print("@" in email)
print("example" in email)
print(" " not in email)
print("Anna" in email)
```

Последняя проверка — `False`: сравнение учитывает регистр, `"A"` и `"a"` — разные символы.

## Сравнение строк

Строки сравниваются **посимвольно**, как слова в словаре: первые несовпадающие символы решают дело. Символы сравниваются по своим кодам (урок 4.7): все заглавные латинские буквы идут раньше строчных, цифры — раньше букв.

```python
print("apple" < "banana")
print("apple" < "apricot")
print("Zebra" < "apple")
print("app" < "apple")
print("10" < "9")
```

Ловушки: `"Zebra" < "apple"` — `True`, потому что `Z` (код 90) меньше `a` (код 97); `"10" < "9"` — тоже `True`, потому что `"1"` меньше `"9"`, а длина не важна. Числа, прочитанные `input()`, перед сравнением переводят в `int` (урок 2.3). Короткая строка, которая является началом длинной, меньше её: `"app" < "apple"`.

```quiz
? Что напечатает `print("Python"[-2])`?
= o
> −1 — последний символ `n`, −2 — предпоследний.

? Какие индексы есть у строки `"abc"`?
+ 0, 1, 2 и −1, −2, −3
- 1, 2, 3
- 0, 1, 2, 3
> Индекс 3 равен длине — это уже `IndexError`.

? Что будет при `s = "cat"; s[0] = "b"`?
+ TypeError: строки неизменяемы
- s станет "bat"
- IndexError
> Нужно построить новую строку: `s = "b" + s[1:]` (срезы — в следующем уроке).

? Чему равно `"10" < "9"`?
+ True
- False
> Строки сравниваются посимвольно: `"1"` меньше `"9"`.
```

## Практика

````task
id: py4-count-vowels
title: Гласные и согласные
---
В строке ввода — одно слово из латинских букв (возможно, с заглавными). Напечатайте `vowels N consonants M`: сколько в нём гласных (`a e i o u`, регистр не важен) и сколько остальных букв.
---starter
word = input()
---solution
word = input()
vowels = 0
consonants = 0
for ch in word:
    if ch in "aeiouAEIOU":
        vowels += 1
    else:
        consonants += 1
print("vowels", vowels, "consonants", consonants)
---tests
stdin: Programming
stdout:
vowels 3 consonants 8
===
stdin: AEIOU
stdout:
vowels 5 consonants 0
===
stdin: rhythm
stdout:
vowels 0 consonants 6
---hint
`ch in "aeiouAEIOU"` — проверка, что символ входит в строку гласных.
````

````task
id: py4-palindrome
title: Палиндром
---
В строке ввода — слово. Напечатайте `yes`, если оно читается одинаково слева направо и справа налево, иначе — `no`. Регистр учитывается: `Anna` — не палиндром. Переворачивать строку целиком не нужно — сравнивайте символы по индексам.
---starter
word = input()
---solution
word = input()
answer = "yes"
for i in range(len(word) // 2):
    if word[i] != word[-1 - i]:
        answer = "no"
        break
print(answer)
---tests
stdin: racecar
stdout:
yes
===
stdin: abba
stdout:
yes
===
stdin: Anna
stdout:
no
===
stdin: x
stdout:
yes
---rules
forbid /::-1/ Compare characters by index instead of reversing the string.
---hint
Символу `word[i]` в зеркале соответствует `word[-1 - i]`.
````

````task
id: py4-first-diff
title: Первое расхождение
---
В двух строках ввода — два слова. Напечатайте индекс первого символа, в котором они различаются, и сами символы: `index 2: t != p`. Если одно слово — начало другого (или они совпадают), напечатайте `prefix` или `equal`.
---starter
a = input()
b = input()
---solution
a = input()
b = input()
n = len(a)
if len(b) < n:
    n = len(b)
found = False
for i in range(n):
    if a[i] != b[i]:
        print(f"index {i}: {a[i]} != {b[i]}")
        found = True
        break
if not found:
    if len(a) == len(b):
        print("equal")
    else:
        print("prefix")
---tests
stdin: kitten\nkitchen
stdout:
index 3: t != c
===
stdin: apple\napp
stdout:
prefix
===
stdin: same\nsame
stdout:
equal
===
stdin: cat\ndog
stdout:
index 0: c != d
---hint
Сравнивать можно только до длины более короткого слова — иначе `IndexError`.
````
