---
id: iterators
title: Итераторы
summary: Что делает for на самом деле — iter и next, StopIteration; итерируемое и итератор — в чём разница; итератор одноразовый; свой итератор — __iter__ и __next__; итерируемый класс, который выдаёт новый итератор; ленивость: zip, map, enumerate, файлы.
---

## Что делает for

`for x in коллекция` работает с любым **итерируемым** объектом: списком, строкой, словарём, файлом, `range`. Внутри цикл делает две вещи:

1. просит у объекта **итератор** — функцией `iter(obj)`;
2. снова и снова вызывает `next(итератор)`, пока тот не сообщит исключением `StopIteration`, что значения кончились.

Это можно сделать и руками:

```python
colors = ["red", "green", "blue"]
it = iter(colors)
print(next(it))
print(next(it))
print(next(it))
try:
    next(it)
except StopIteration:
    print("no more items")
```

Тот же цикл без `for`:

```python
colors = ["red", "green", "blue"]
it = iter(colors)
while True:
    try:
        color = next(it)
    except StopIteration:
        break
    print(color.upper())
```

`next(it, значение)` со вторым аргументом не вызывает исключения, а возвращает это значение, когда элементы кончились:

```python
it = iter("ab")
print(next(it, None), next(it, None), next(it, None))
```

## Итерируемое и итератор

- **Итерируемое** (*iterable*) — то, по чему можно пройти: у него есть `__iter__`, который возвращает итератор. Список, строка, словарь.
- **Итератор** (*iterator*) — объект, который помнит текущее место и выдаёт следующее значение по `__next__`. Он **одноразовый**: пройденный итератор пуст.

По списку можно пройти сколько угодно раз — каждый `for` получает **новый** итератор. А итератор, пройденный однажды, второй раз ничего не даст:

```python
nums = [1, 2, 3]
print(sum(nums), sum(nums))
it = iter(nums)
print(sum(it), sum(it))
squares = map(lambda x: x * x, nums)
print(list(squares), list(squares))
```

`map`, `filter`, `zip`, `enumerate`, `reversed`, файловые объекты — итераторы. Если результат нужен дважды, его сохраняют в список.

## Свой итератор

Класс-итератор определяет два метода (урок 10.6 — протоколы): `__next__` возвращает следующее значение или вызывает `StopIteration`, а `__iter__` возвращает сам объект:

```python
class Countdown:
    def __init__(self, start):
        self.current = start

    def __iter__(self):
        return self

    def __next__(self):
        if self.current <= 0:
            raise StopIteration
        value = self.current
        self.current -= 1
        return value


for n in Countdown(3):
    print(n, end=" ")
print()
c = Countdown(4)
print(list(c), list(c))
```

`list(c)` второй раз пуст — итератор одноразовый.

## Итерируемый класс

Чтобы по объекту можно было проходить многократно, его делают **итерируемым**: `__iter__` каждый раз создаёт **новый** итератор. Удобнее всего — вернуть итератор готовой коллекции или генератор (урок 11.2):

```python
class Team:
    def __init__(self, name, members):
        self.name = name
        self.members = list(members)

    def __iter__(self):
        return iter(self.members)


team = Team("core", ["Ann", "Ben", "Cid"])
for person in team:
    print(person, end=" ")
print()
print(len(list(team)), sorted(team, reverse=True), "Ben" in team)
```

## Ленивость

Итератор не хранит все значения — он вычисляет следующее, когда его попросят. Поэтому итераторы бывают **бесконечными** (`itertools.count`, урок 8.4) и экономят память: `map` над миллионом чисел не создаёт миллионный список.

```python
import sys

numbers = range(1_000_000)
squares_list = [x * x for x in numbers]
squares_iter = map(lambda x: x * x, numbers)
print(sys.getsizeof(squares_list) > 1_000_000, sys.getsizeof(squares_iter) < 100)
print(next(squares_iter), next(squares_iter), next(squares_iter))
```

Цена ленивости — одноразовость и невозможность узнать длину или взять элемент по индексу без прохода.

```quiz
? Что вызывает `next(it)`, когда значения кончились?
+ исключение StopIteration
- возвращает None
- начинает сначала

? Что напечатает `it = iter([1, 2]); print(sum(it), sum(it))`?
= 3 0
> Итератор одноразовый.

? Какие два метода нужны классу-итератору?
+ __iter__ и __next__
- __init__ и __next__
- __len__ и __getitem__

? Почему по списку можно пройти дважды, а по `map(...)` — нет?
+ список каждый раз даёт новый итератор, а map сам является итератором
- map удаляет элементы
- список копируется
```

## Практика

````task
id: py11-cycle-iter
title: Итератор по кругу
---
Напишите класс-итератор `Take(items, n)`: он выдаёт элементы последовательности `items` по кругу, всего `n` значений, а потом останавливается. Не используйте `itertools`.
---starter
class Take:
    pass


print(list(Take("abc", 7)))
print(list(Take([1, 2], 0)))
t = Take(["x"], 2)
print(next(t), next(t), next(t, "end"))
---solution
class Take:
    def __init__(self, items, n):
        self.items = list(items)
        self.n = n
        self.i = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self.i >= self.n:
            raise StopIteration
        value = self.items[self.i % len(self.items)]
        self.i += 1
        return value


print(list(Take("abc", 7)))
print(list(Take([1, 2], 0)))
t = Take(["x"], 2)
print(next(t), next(t), next(t, "end"))
---tests
stdout:
['a', 'b', 'c', 'a', 'b', 'c', 'a']
[]
x x end
---rules
forbid /itertools/ Write the iterator yourself.
require /def __next__/ Implement __next__.
---hint
Индекс по кругу — остаток `i % len(items)`; после `n` значений — `raise StopIteration`.
````

````task
id: py11-range-class
title: Свой range
---
Напишите итерируемый класс `FloatRange(start, stop, step)` — как `range`, но с дробным шагом: значения `start, start + step, ...`, пока они меньше `stop` (при отрицательном шаге — больше). Каждое значение — `round(start + i * step, 10)`, чтобы не копилась ошибка. По одному объекту можно проходить несколько раз.
---starter
class FloatRange:
    pass


r = FloatRange(0, 1, 0.25)
print(list(r))
print(sum(r), len(list(r)))
print(list(FloatRange(1, 0, -0.3)))
print(list(FloatRange(0, 0.3, 0.1)))
---solution
class FloatRange:
    def __init__(self, start, stop, step):
        self.start, self.stop, self.step = start, stop, step

    def __iter__(self):
        i = 0
        while True:
            value = round(self.start + i * self.step, 10)
            if (self.step > 0 and value >= self.stop) or (self.step < 0 and value <= self.stop):
                return
            yield value
            i += 1


r = FloatRange(0, 1, 0.25)
print(list(r))
print(sum(r), len(list(r)))
print(list(FloatRange(1, 0, -0.3)))
print(list(FloatRange(0, 0.3, 0.1)))
---tests
stdout:
[0.0, 0.25, 0.5, 0.75]
1.5 4
[1.0, 0.7, 0.4, 0.1]
[0.0, 0.1, 0.2]
---hint
Если `__iter__` создаёт новый итератор при каждом вызове, по объекту можно пройти сколько угодно раз. Проще всего — сделать `__iter__` генератором с `yield` (урок 11.2) или вернуть итератор списка значений.
````
