---
id: unittest
title: Тесты на unittest
summary: Класс-набор тестов TestCase; методы test_…; assertEqual, assertTrue, assertIn, assertAlmostEqual, assertRaises; setUp для общих данных; запуск и итог — сколько тестов, ошибок, провалов; subTest для серии входов; что тестировать — обычные, граничные и ошибочные случаи; разработка через тесты.
---

## TestCase

`unittest` — библиотека тестов в стиле «набор тестов — класс». Тесты пишут в классе-наследнике `unittest.TestCase` (урок 10.3); каждый метод, имя которого начинается с `test`, — отдельный тест. Проверки делают методами `assert…`: при несовпадении тест считается проваленным, а остальные всё равно выполняются.

```python
import unittest


def word_count(text):
    return len(text.split())


class TestWordCount(unittest.TestCase):
    def test_simple(self):
        self.assertEqual(word_count("one two three"), 3)

    def test_extra_spaces(self):
        self.assertEqual(word_count("  one   two  "), 2)

    def test_empty(self):
        self.assertEqual(word_count(""), 0)


suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestWordCount)
result = unittest.TextTestRunner(verbosity=0, stream=open("test.log", "w", encoding="utf-8")).run(suite)
print("ran", result.testsRun, "failures", len(result.failures), "errors", len(result.errors))
print("ok" if result.wasSuccessful() else "FAILED")
```

Обычно тесты лежат в отдельном файле `test_….py` и запускаются командой `python -m unittest`; она находит все тесты и печатает итог вроде `Ran 3 tests in 0.001s` и `OK`. Здесь мы запускаем их прямо из программы, а отчёт с временем выполнения (меняется от запуска к запуску) пишем в файл.

## Проверки

| Метод | Проверяет |
|---|---|
| `assertEqual(a, b)` | `a == b` |
| `assertNotEqual(a, b)` | `a != b` |
| `assertTrue(x)`, `assertFalse(x)` | истинность `x` |
| `assertIn(a, b)` | `a in b` |
| `assertIsNone(x)` | `x is None` |
| `assertAlmostEqual(a, b, places=7)` | дробные равны до `places` знаков |
| `assertRaises(Error)` | блок `with` вызывает исключение |

`assertAlmostEqual` нужен для дробных чисел: `0.1 + 0.2 == 0.3` ложно (урок 2.2).

## Провал и его сообщение

Когда проверка не прошла, отчёт сообщает, что ожидалось и что получено. Посмотрим на сообщение проваленного теста:

```python
import unittest


def average(values):
    return sum(values) / len(values)


class TestAverage(unittest.TestCase):
    def test_ints(self):
        self.assertEqual(average([1, 2, 3, 4]), 2.5)

    def test_floats(self):
        self.assertAlmostEqual(average([0.1, 0.2]), 0.15)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            average([])


suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestAverage)
result = unittest.TextTestRunner(stream=open("test.log", "w", encoding="utf-8")).run(suite)
print("ran", result.testsRun, "failures", len(result.failures), "errors", len(result.errors))
for test, report in result.failures + result.errors:
    print(test.id().split(".")[-1], "->", report.strip().splitlines()[-1])
```

Тест `test_empty_raises` ждал `ValueError`, а пустой список дал `ZeroDivisionError`. Это **ошибка** (*error*) — неожиданное исключение, а не провал проверки (*failure*). Тест показал, что функцию стоит исправить: для пустого списка явно вызывать `ValueError` с понятным сообщением (урок 7.3).

## setUp и subTest

`setUp` выполняется перед **каждым** тестом — там готовят общие данные, и каждый тест получает их свежими. `subTest` проверяет серию входов в одном тесте и сообщает о каждом неудачном входе отдельно:

```python
import unittest


class Cart:
    def __init__(self):
        self.items = {}

    def add(self, name, qty=1):
        if qty <= 0:
            raise ValueError("qty must be positive")
        self.items[name] = self.items.get(name, 0) + qty

    def total_items(self):
        return sum(self.items.values())


class TestCart(unittest.TestCase):
    def setUp(self):
        self.cart = Cart()
        self.cart.add("apple", 2)

    def test_add_new(self):
        self.cart.add("pear")
        self.assertEqual(self.cart.total_items(), 3)
        self.assertIn("pear", self.cart.items)

    def test_add_existing(self):
        self.cart.add("apple", 3)
        self.assertEqual(self.cart.items["apple"], 5)

    def test_bad_qty(self):
        for qty in [0, -1, -100]:
            with self.subTest(qty=qty):
                with self.assertRaises(ValueError):
                    self.cart.add("apple", qty)


suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestCart)
result = unittest.TextTestRunner(stream=open("test.log", "w", encoding="utf-8")).run(suite)
print("ran", result.testsRun, "ok" if result.wasSuccessful() else "FAILED")
```

Тест `test_add_existing` видит в корзине ровно 2 яблока, хотя `test_add_new` до него менял корзину: `setUp` создаёт новую для каждого теста. Тесты не должны зависеть друг от друга и от порядка запуска.

## Что тестировать

- **обычные случаи** — то, ради чего функция написана;
- **граничные** — пустой список, ноль, одна позиция, самое большое значение;
- **ошибочные** — неверный ввод вызывает нужное исключение.

**Разработка через тесты** (TDD) переворачивает порядок: сначала тест на новую возможность (он падает — «красный»), потом минимальный код, чтобы тест прошёл («зелёный»), потом улучшение кода при работающих тестах. Тесты дают смелость менять код: если что-то сломалось, они скажут.

```quiz
? Какие методы TestCase считаются тестами?
+ имена которых начинаются с test
- все методы класса
- помеченные @test

? Когда выполняется `setUp`?
+ перед каждым тестом
- один раз перед всеми тестами
- после каждого теста

? Чем error отличается от failure в отчёте unittest?
+ failure — не прошла проверка assert…, error — неожиданное исключение в тесте
- ничем
- error — синтаксическая ошибка

? Как проверить, что код вызывает ValueError?
+ with self.assertRaises(ValueError): ...
- self.assertEqual(code(), ValueError)
- self.assertTrue(ValueError)
```

## Практика

````task
id: py12-test-stack
title: Тесты для стека
---
Класс `Stack` (урок 10.1) уже написан, но в нём есть ошибка. Напишите набор тестов `TestStack` (не меньше четырёх тестов: пустой стек, push и pop в порядке LIFO, peek не снимает элемент, pop из пустого — `IndexError`), запустите их и напечатайте итог. Затем найдите ошибку по отчёту, исправьте класс — итог должен стать `ran N, ok`.
---starter
import unittest


class Stack:
    def __init__(self):
        self.items = []

    def push(self, x):
        self.items.append(x)

    def pop(self):
        if not self.items:
            raise IndexError("pop from empty stack")
        return self.items.pop(0)

    def peek(self):
        return self.items[-1] if self.items else None

    def is_empty(self):
        return not self.items


class TestStack(unittest.TestCase):
    pass


suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestStack)
result = unittest.TextTestRunner(stream=open("test.log", "w", encoding="utf-8")).run(suite)
print(f"ran {result.testsRun}, {'ok' if result.wasSuccessful() else 'FAILED'}")
---solution
import unittest


class Stack:
    def __init__(self):
        self.items = []

    def push(self, x):
        self.items.append(x)

    def pop(self):
        if not self.items:
            raise IndexError("pop from empty stack")
        return self.items.pop()

    def peek(self):
        return self.items[-1] if self.items else None

    def is_empty(self):
        return not self.items


class TestStack(unittest.TestCase):
    def setUp(self):
        self.s = Stack()

    def test_empty(self):
        self.assertTrue(self.s.is_empty())
        self.assertIsNone(self.s.peek())

    def test_lifo(self):
        for x in [1, 2, 3]:
            self.s.push(x)
        self.assertEqual([self.s.pop(), self.s.pop(), self.s.pop()], [3, 2, 1])

    def test_peek_keeps(self):
        self.s.push("a")
        self.assertEqual(self.s.peek(), "a")
        self.assertFalse(self.s.is_empty())

    def test_pop_empty(self):
        with self.assertRaises(IndexError):
            self.s.pop()


suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestStack)
result = unittest.TextTestRunner(stream=open("test.log", "w", encoding="utf-8")).run(suite)
print(f"ran {result.testsRun}, {'ok' if result.wasSuccessful() else 'FAILED'}")
---tests
stdout:
ran 4, ok
---rules
require /def test_\w+\(self\)/ Write test methods.
forbid /pop\(0\)/ The stack must take items from the end.
---hint
Ошибка — в `pop`: `pop(0)` снимает элемент с начала списка, то есть работает как очередь. Тест на порядок LIFO её поймает.
````
