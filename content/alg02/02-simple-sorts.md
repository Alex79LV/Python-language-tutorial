---
id: alg-simple-sorts
title: Сортировка выбором и вставками
summary: Две простые сортировки за O(n²), подсчёт сравнений, лучший и худший случаи, устойчивость сортировки.
---

## Зачем сортировать самим

В Python есть `sorted` и `list.sort`, и в работе нужно пользоваться ими. Но простые сортировки — лучший материал, чтобы научиться видеть сложность, лучший и худший случаи, и понять, почему встроенная сортировка устроена иначе. Сортируем по возрастанию, **на месте** — меняя сам список.

## Сортировка выбором

Идея: найти наименьший элемент и поставить его первым; среди оставшихся найти наименьший и поставить вторым; и так далее.

```python
def selection_sort(a):
    comparisons = 0
    n = len(a)
    for i in range(n - 1):
        smallest = i
        for j in range(i + 1, n):          # find the minimum of a[i:]
            comparisons += 1
            if a[j] < a[smallest]:
                smallest = j
        a[i], a[smallest] = a[smallest], a[i]
        print(f"step {i + 1}: {a}")
    return comparisons

data = [29, 10, 14, 37, 13]
print("comparisons:", selection_sort(data))
```

Сравнений всегда `n(n − 1)/2` — `O(n²)`, даже если список уже упорядочен: выбор не замечает порядка.

## Сортировка вставками

Так сортируют карты в руке: берут следующую карту и вставляют на своё место среди уже упорядоченных, сдвигая бо́льшие вправо.

```python
def insertion_sort(a):
    comparisons = 0
    for i in range(1, len(a)):
        current = a[i]
        j = i - 1
        while j >= 0:
            comparisons += 1
            if a[j] <= current:
                break
            a[j + 1] = a[j]                # shift the bigger element right
            j -= 1
        a[j + 1] = current
    return comparisons

for data in ([29, 10, 14, 37, 13], [1, 2, 3, 4, 5, 6, 7, 8], [8, 7, 6, 5, 4, 3, 2, 1]):
    copy = data[:]                      # sort a copy, keep the original for printing
    count = insertion_sort(copy)
    print(data, "->", copy, "comparisons:", count)
```

У вставок есть **лучший случай**: уже упорядоченный список — `n − 1` сравнение, `O(n)`. Худший — обратный порядок: `n(n − 1)/2`, `O(n²)`. Почти упорядоченные данные вставки сортируют очень быстро, поэтому их используют внутри «больших» алгоритмов для коротких кусков.

## Устойчивость

Сортировка **устойчива**, если элементы с равными ключами сохраняют исходный порядок. Это важно, когда сортируют записи по одному полю: например, учеников по оценке — внутри одной оценки они должны остаться в прежнем (скажем, алфавитном) порядке.

```python
def insertion_sort_by(records, key):
    for i in range(1, len(records)):
        current = records[i]
        j = i - 1
        while j >= 0 and key(records[j]) > key(current):   # strict: equal keys stay in place
            records[j + 1] = records[j]
            j -= 1
        records[j + 1] = current

def selection_sort_by(records, key):
    for i in range(len(records) - 1):
        smallest = min(range(i, len(records)), key=lambda j: key(records[j]))
        records[i], records[smallest] = records[smallest], records[i]

students = [("Ann", 5), ("Bob", 4), ("Cid", 5), ("Dan", 4), ("Eve", 3)]
a, b = students[:], students[:]
insertion_sort_by(a, key=lambda s: s[1])
selection_sort_by(b, key=lambda s: s[1])
print("insertion:", a)
print("selection:", b)
```

Вставки сохранили порядок Ann → Cid и Bob → Dan, выбор — нет: обмен «через голову» переставил равные элементы. Встроенная `sorted` устойчива (урок 2.4).

```quiz
? Сколько сравнений делает сортировка выбором для списка из 10 элементов?
= 45
> n(n − 1)/2 = 10·9/2.

? Какой случай лучший для сортировки вставками?
+ список уже упорядочен
- список в обратном порядке
- все элементы различны
> Каждый новый элемент сразу оказывается на месте: одно сравнение.

? Что значит «сортировка устойчива»?
+ равные по ключу элементы сохраняют исходный порядок
- сортировка не падает с ошибкой
- сортировка всегда делает одинаковое число шагов
> Это важно при сортировке записей по одному из полей.

? Какая сложность у обеих простых сортировок в худшем случае?
= O(n^2)
= O(n²)
> Вложенные циклы по данным.
```

## Практика

````task
id: alg-ex-2-insertion-trace
title: Вставки по шагам
---
В строке ввода — целые числа. Отсортируйте их вставками и после вставки **каждого** элемента (начиная со второго) печатайте весь список через пробел. Если элементов меньше двух — напечатайте список один раз. Функции `sorted` и `sort` не используйте.
---starter
a = list(map(int, input().split()))
---solution
a = list(map(int, input().split()))
if len(a) < 2:
    print(*a)
for i in range(1, len(a)):
    current = a[i]
    j = i - 1
    while j >= 0 and a[j] > current:
        a[j + 1] = a[j]
        j -= 1
    a[j + 1] = current
    print(*a)
---tests
stdin: 5 2 4 6 1 3
stdout:
2 5 4 6 1 3
2 4 5 6 1 3
2 4 5 6 1 3
1 2 4 5 6 3
1 2 3 4 5 6
===
stdin: 1 2 3
stdout:
1 2 3
1 2 3
===
stdin: 7
stdout:
7
---rules
forbid /\bsorted\b|\.sort\b/ Implement insertion sort yourself.
---hint
Внешний цикл по `i` от 1; внутренний сдвигает вправо элементы, бо́льшие `a[i]`. После внутреннего цикла — `print(*a)`.
````

````task
id: alg-ex-2-inversions
title: Сколько обменов нужно
---
**Инверсия** — пара позиций `i < j`, где `a[i] > a[j]`. Число инверсий — ровно столько обменов соседних элементов нужно, чтобы упорядочить список (так работает «пузырёк»), и столько же сдвигов делает сортировка вставками. Посчитайте инверсии в списке из строки ввода. Достаточно решения за `O(n²)`.
---starter
a = list(map(int, input().split()))
---solution
a = list(map(int, input().split()))
count = 0
for i in range(len(a)):
    for j in range(i + 1, len(a)):
        if a[i] > a[j]:
            count += 1
print(count)
---tests
stdin: 2 4 1 3 5
stdout:
3
===
stdin: 1 2 3 4
stdout:
0
===
stdin: 5 4 3 2 1
stdout:
10
===
stdin: 3 3 1
stdout:
2
---hint
Перебор всех пар `i < j`, как в задаче «Пары с суммой».
````
