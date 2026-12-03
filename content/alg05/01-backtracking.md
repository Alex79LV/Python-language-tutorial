---
id: alg-backtracking
title: Перебор с возвратом
summary: Полный перебор как дерево решений; рекурсивный перебор подмножеств и перестановок; общая схема «выбрать — продолжить — отменить»; отсечение заведомо плохих ветвей; задача о сумме подмножества; восемь ферзей; сколько это стоит — 2ⁿ и n!; itertools против своей рекурсии.
---

## Дерево решений

Многие задачи решаются **перебором**: перепробовать все варианты и выбрать подходящий. Варианты удобно представлять **деревом решений**: каждый уровень — очередное решение («брать ли этот предмет», «какую букву поставить следующей»), лист — полностью построенный вариант.

```text
                    {}                  брать 1?
             /             \
          {1}               {}          брать 2?
        /     \           /     \
    {1,2}     {1}       {2}      {}     брать 3?
    /   \    /   \     /   \    /  \
{1,2,3}{1,2}{1,3}{1}{2,3} {2} {3}  {}   ← 2³ = 8 листьев
```

Обходит это дерево рекурсия (урок 6.6): функция принимает решение на текущем уровне и вызывает себя для следующего.

## Подмножества

Для каждого элемента — два решения: взять или не взять:

```python
def subsets(items):
    result = []

    def go(i, chosen):
        if i == len(items):                  # a leaf: every element decided
            result.append(chosen[:])
            return
        chosen.append(items[i])              # choose
        go(i + 1, chosen)                    # explore
        chosen.pop()                         # un-choose
        go(i + 1, chosen)

    go(0, [])
    return result


print(subsets([1, 2, 3]))
print(len(subsets(list(range(10)))))
```

Это и есть **перебор с возвратом** (*backtracking*): **выбрать** — **продолжить** рекурсией — **отменить** выбор и попробовать другой. Один список `chosen` меняется на ходу; в ответ кладём его **копию** `chosen[:]` — иначе все ответы оказались бы одним и тем же списком (урок 5.2).

## Перестановки

Для перестановок на каждом шаге выбирают, какой ещё не использованный элемент поставить следующим:

```python
def permutations(items):
    result = []
    used = [False] * len(items)

    def go(current):
        if len(current) == len(items):
            result.append("".join(current))
            return
        for i, x in enumerate(items):
            if not used[i]:
                used[i] = True
                current.append(x)
                go(current)
                current.pop()
                used[i] = False

    go([])
    return result


print(permutations("abc"))
print(len(permutations("abcdefg")))
```

`itertools.permutations` и `combinations` (урок 8.4) делают то же быстрее. Своя рекурсия нужна, когда перебор надо **обрывать** — об этом дальше.

## Отсечение

Полный перебор растёт очень быстро: подмножеств `2ⁿ` (для 30 элементов — миллиард), перестановок `n!`. Спасает **отсечение**: если частичный вариант уже не может привести к ответу, всё его поддерево не просматривают.

Задача о **сумме подмножества**: какие числа из набора дают ровно `target`? Если числа положительны и отсортированы, то, как только сумма превысила цель, дальше идти бессмысленно:

```python
def subset_sums(numbers, target):
    numbers = sorted(numbers)
    result = []
    calls = 0

    def go(start, chosen, total):
        nonlocal calls
        calls += 1
        if total == target:
            result.append(chosen[:])
            return
        for i in range(start, len(numbers)):
            if total + numbers[i] > target:
                break                        # prune: the rest are even bigger
            if i > start and numbers[i] == numbers[i - 1]:
                continue                     # skip equal numbers to avoid duplicate answers
            chosen.append(numbers[i])
            go(i + 1, chosen, total + numbers[i])
            chosen.pop()

    go(0, [], 0)
    return result, calls


answers, calls = subset_sums([10, 1, 2, 7, 6, 1, 5], 8)
print(answers)
print("calls:", calls, "of", 2 ** 7, "subsets")
```

Вызовов меньше, чем подмножеств: ветви с перебором суммы обрываются сразу.

## Восемь ферзей

Классика: расставить на доске `n × n` `n` ферзей так, чтобы никакие два не били друг друга. В каждой строке ровно один ферзь — значит, перебираем столбец для строки за строкой и сразу отбрасываем столбцы и диагонали, которые уже бьются:

```python
def queens(n):
    solutions = []
    cols, diag1, diag2 = set(), set(), set()
    placement = []

    def go(row):
        if row == n:
            solutions.append(placement[:])
            return
        for c in range(n):
            if c in cols or row - c in diag1 or row + c in diag2:
                continue                     # this square is attacked
            cols.add(c); diag1.add(row - c); diag2.add(row + c)
            placement.append(c)
            go(row + 1)
            placement.pop()
            cols.remove(c); diag1.remove(row - c); diag2.remove(row + c)

    go(0)
    return solutions


for n in [4, 6, 8]:
    print(n, "queens:", len(queens(n)), "solutions")
first = queens(8)[0]
for c in first:
    print(" ".join("Q" if i == c else "." for i in range(8)))
```

У клеток одной диагонали «\» одинакова разность `row − c`, у клеток диагонали «/» — сумма `row + c`; множества (урок 5.5) проверяют занятость за `O(1)`. Без отсечения пришлось бы проверить `8⁸ ≈ 16,7` миллиона расстановок.

```quiz
? Сколько подмножеств у множества из n элементов?
+ 2ⁿ
- n!
- n²

? Зачем в перестановках после рекурсивного вызова `current.pop()` и `used[i] = False`?
+ отменить выбор, чтобы попробовать следующий вариант
- освободить память
- чтобы рекурсия закончилась

? Что такое отсечение в переборе?
+ пропуск поддерева, которое заведомо не даст ответа
- сокращение списка элементов
- ограничение глубины рекурсии

? Почему в ответ кладут `chosen[:]`, а не `chosen`?
+ chosen меняется дальше; без копии все ответы были бы одним списком
- так быстрее
- chosen — кортеж
```

## Практика

````task
id: alg-ex-5-parens
title: Правильные скобки
---
Напишите генератор `brackets(n)`: все правильные скобочные последовательности из `n` пар `()` в лексикографическом порядке (`(` раньше `)`). Используйте перебор с отсечением: открывающую можно поставить, пока их меньше `n`; закрывающую — пока закрывающих меньше открывающих.
---starter
def brackets(n):
    pass


print(list(brackets(3)))
print(len(list(brackets(6))), len(list(brackets(10))))
print(list(brackets(0)))
---solution
def brackets(n):
    def go(text, opened, closed):
        if len(text) == 2 * n:
            yield text
            return
        if opened < n:
            yield from go(text + "(", opened + 1, closed)
        if closed < opened:
            yield from go(text + ")", opened, closed + 1)

    yield from go("", 0, 0)


print(list(brackets(3)))
print(len(list(brackets(6))), len(list(brackets(10))))
print(list(brackets(0)))
---tests
stdout:
['((()))', '(()())', '(())()', '()(())', '()()()']
132 16796
['']
---hint
Сначала пробуйте `(`, потом `)` — тогда последовательности получатся в лексикографическом порядке. Отсечение не даёт построить ни одной неправильной.
````

````task
id: alg-ex-5-sudoku
title: Мини-судоку
---
Решите судоку 4 × 4 (цифры 1–4; в каждой строке, столбце и квадрате 2 × 2 — все разные). Поле — список строк, `.` — пустая клетка. Перебор с возвратом: найти первую пустую клетку, попробовать подходящие цифры по возрастанию, при тупике — вернуться. Напечатайте решение или `no solution` и число попыток поставить цифру.
---starter
def solve(grid):
    pass


for puzzle in [["1...", "..3.", ".4..", "...2"], ["12..", "..12", "....", "...."], ["11..", "....", "....", "...."]]:
    result, tries = solve(puzzle)
    print("\n".join(result) if result else "no solution", "| tries:", tries)
---solution
def solve(grid):
    cells = [list(row) for row in grid]
    tries = 0

    def ok(r, c, d):
        if d in cells[r] or any(cells[i][c] == d for i in range(4)):
            return False
        br, bc = r - r % 2, c - c % 2
        return all(cells[br + i][bc + j] != d for i in range(2) for j in range(2))

    def go():
        nonlocal tries
        for r in range(4):
            for c in range(4):
                if cells[r][c] == ".":
                    for d in "1234":
                        if ok(r, c, d):
                            tries += 1
                            cells[r][c] = d
                            if go():
                                return True
                            cells[r][c] = "."
                    return False
        return True

    valid = all(ok_start(cells, r, c) for r in range(4) for c in range(4) if cells[r][c] != ".")
    if valid and go():
        return ["".join(row) for row in cells], tries
    return None, tries


def ok_start(cells, r, c):
    d = cells[r][c]
    cells[r][c] = "."
    row_ok = d not in cells[r] and all(cells[i][c] != d for i in range(4))
    br, bc = r - r % 2, c - c % 2
    box_ok = all(cells[br + i][bc + j] != d for i in range(2) for j in range(2))
    cells[r][c] = d
    return row_ok and box_ok


for puzzle in [["1...", "..3.", ".4..", "...2"], ["12..", "..12", "....", "...."], ["11..", "....", "....", "...."]]:
    result, tries = solve(puzzle)
    print("\n".join(result) if result else "no solution", "| tries:", tries)
---tests
stdout:
1324
4231
2413
3142 | tries: 15
1234
3412
2143
4321 | tries: 12
no solution | tries: 0
---hint
Функция `go()` возвращает `True`, когда поле заполнено. Если для пустой клетки не подошла ни одна цифра — `return False`, и предыдущий уровень попробует свою следующую цифру. Начальное поле тоже надо проверить: в третьем примере две единицы в строке.
````
