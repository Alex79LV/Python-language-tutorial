---
id: threads-queue
title: Потоки и очередь
summary: Почему программа замирает, пока ждёт прибор; Thread, start и join; Event — попросить поток остановиться; Queue — безопасная передача данных; общая переменная и Lock; ошибка внутри потока; когда потоки не ускоряют.
---

## Программа ждёт

Прибор отвечает полсекунды — и всё это время программа стоит: не рисует экран, не слышит кнопку «Стоп», не опрашивает второй прибор. Но процессор при этом свободен, программа просто **ждёт**.

**Поток** (thread) — ещё одна линия выполнения внутри той же программы. Пока один поток ждёт, работает другой. `target` — функция, `args` — её аргументы:

```python local
import threading
import time


def poll(name, answers):
    time.sleep(0.2)                       # the device is thinking
    answers[name] = "ok"


started = time.perf_counter()
answers = {}
threads = [threading.Thread(target=poll, args=(name, answers)) for name in ("press", "oven", "pump")]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()
elapsed = time.perf_counter() - started
print(sorted(answers), "all at once:", elapsed < 0.5)
```

- `start()` запускает функцию в новом потоке и сразу возвращается.
- `join()` ждёт, пока поток закончит.
- Три ожидания по 0,2 с прошли одновременно, а не одно за другим.

Пишут `target=poll`, а не `target=poll()`: со скобками функция выполнится сразу, в главном потоке.

> [!NOTE]
> Браузерный Python потоки не запускает: примеры урока требуют `python server.py`.

## Остановить поток: Event

Снаружи поток «убить» нельзя, его **просят** закончить. Для этого есть `Event` — флажок, который видят все потоки: `set()` поднимает его, `is_set()` проверяет.

```python local
import threading

stop = threading.Event()
count = 0


def worker():
    global count
    while not stop.is_set():
        count += 1                        # one poll of the device
        stop.wait(0.02)                   # a pause that ends at once after set()


thread = threading.Thread(target=worker)
thread.start()
threading.Event().wait(0.2)               # the main thread does its own work
stop.set()
thread.join()
print("polled more than twice:", count > 2, " alive:", thread.is_alive())
```

`stop.wait(0.02)` лучше, чем `time.sleep(0.02)`: при паузе в минуту `sleep` продержал бы программу всю минуту, а `wait` проснётся сразу после `set()`.

Поток с `daemon=True` не держит программу: она завершится, не дожидаясь его. Но он обрывается на полуслове — файл или база могут остаться недописанными. Для опроса с записью берите обычный поток и `Event`.

## Передать данные: Queue

Самый надёжный способ связать потоки — **очередь** `queue.Queue`: один поток кладёт (`put`), другой забирает (`get`). Она сама следит, чтобы потоки не мешали друг другу, а `get` ждёт, пока что-нибудь появится.

```python local
import queue
import threading


def reader(values, output):
    for value in values:
        output.put(value)
    output.put(None)                      # the end of the data


box = queue.Queue()
thread = threading.Thread(target=reader, args=([181, 184, 203, 190], box))
thread.start()

while (value := box.get()) is not None:
    print(value, "ALARM" if value > 200 else "")
thread.join()
```

`None` в конце — условный знак «данных больше не будет»: без него последний `get` ждал бы вечно.

Если ждать нельзя — например, надо перерисовывать экран, — забирают то, что есть: `box.get(timeout=0.1)` или `box.get_nowait()`. Когда очередь пуста, они выбрасывают `queue.Empty`:

```python local
import queue

box = queue.Queue()
box.put("start")
for _ in range(2):
    try:
        print("got", box.get(timeout=0.05))
    except queue.Empty:
        print("nothing yet, the screen can be redrawn")
```

> [!TIP]
> Хорошее правило: **у каждого ресурса один хозяин**. С портом работает только поток опроса, с базой и экраном — только главный, а между ними очередь. Соединение `sqlite3` по умолчанию и само не позволит пользоваться собой из чужого потока.

## Общая переменная и Lock

Действие `total = total + 1` — это три шага: прочитать, прибавить, записать. Если между ними вмешается другой поток, его изменение пропадёт. Растянем шаги паузой, чтобы это увидеть:

```python local nondet
import threading
import time


def add_one(data, lock):
    with lock:
        value = data["total"]
        time.sleep(0.01)                  # another thread may run here
        data["total"] = value + 1


class NoLock:
    def __enter__(self):
        return self

    def __exit__(self, *details):
        return False


for lock in (NoLock(), threading.Lock()):
    data = {"total": 0}
    threads = [threading.Thread(target=add_one, args=(data, lock)) for _ in range(5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    print(type(lock).__name__, data["total"])
```

Без замка пять потоков обычно насчитывают 1: каждый успел прочитать ноль. `Lock` пускает внутрь `with` по одному, и ответ всегда 5. В настоящей программе пауза между шагами крошечная, поэтому ошибка появляется раз в неделю — и найти её очень трудно. Очередь избавляет от большинства таких мест.

## Ошибка внутри потока

Исключение в потоке **не останавливает программу**: его текст печатается, поток тихо исчезает, а остальные работают дальше. Экран показывает старые числа — и никто не знает, что опроса давно нет. Поэтому ошибку ловят в самом потоке и передают в очередь как сообщение:

```python local
import queue
import threading


def reader(source, output):
    try:
        for text in source:
            output.put(("value", float(text)))
    except Exception as error:
        output.put(("error", f"{type(error).__name__}: {error}"))
    finally:
        output.put(("end", None))


box = queue.Queue()
threading.Thread(target=reader, args=(["20.5", "2O.7", "21.0"], box)).start()
while True:
    kind, content = box.get()
    print(kind, content)
    if kind == "end":
        break
```

Пара «вид сообщения, содержимое» — обычный приём: по одной очереди идут и данные, и ошибки, и конец.

## Когда потоки не помогут

Потоки выручают, когда программа **ждёт**: прибор, сеть, диск. Долгое **вычисление** в обычной сборке Python они не ускорят: байт-код выполняет один поток за раз (это правило называют GIL). Для вычислений берут несколько процессов (`concurrent.futures.ProcessPoolExecutor`) или numpy. Есть и особая сборка Python без GIL (free-threaded), но ставят её отдельно.

```quiz
? Что делает `thread.join()`?
+ ждёт, пока поток закончит
- запускает поток
- останавливает поток

? Как правильно попросить поток остановиться?
+ поднять Event, который поток проверяет в цикле
- вызвать thread.stop()
- удалить переменную thread

? Почему `stop.wait(60)` лучше, чем `time.sleep(60)`?
+ проснётся сразу после stop.set()
- точнее отмеряет время
- не занимает память

? Что будет с программой, если в потоке случилось непойманное исключение?
+ поток закончится, остальная программа продолжит работу
- вся программа остановится
- поток начнётся заново

? Ускорят ли потоки подсчёт простых чисел в обычном Python?
+ нет
- да, во столько раз, сколько потоков
```

## Практика

````task
id: py13-poll-many
title: Опрос линии
local: yes
---
В файле `line.py` — функция `ask(name)`: она отвечает 0,3 секунды и возвращает число, а для неисправного прибора выбрасывает `TimeoutError`. Приборов восемь, поэтому по очереди опрос занял бы больше двух секунд.

Имена приборов — на входе через пробел. Опросите **все одновременно**, по потоку на прибор, и напечатайте результаты в порядке ввода: `имя: число` или `имя: no answer`. Последней строкой — `fast`, если всё заняло меньше 1,5 с, иначе `slow`.
---file line.py
import time


def ask(name):
    time.sleep(0.3)
    if name.startswith("x"):
        raise TimeoutError("no answer")
    return sum(name.encode()) % 100
---starter
import threading
import time

from line import ask

started = time.perf_counter()
names = input().split()

print("fast" if time.perf_counter() - started < 1.5 else "slow")
---solution
import threading
import time

from line import ask

started = time.perf_counter()
names = input().split()
answers = {}


def poll(name):
    try:
        answers[name] = ask(name)
    except TimeoutError:
        answers[name] = "no answer"


threads = [threading.Thread(target=poll, args=(name,)) for name in names]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()
for name in names:
    print(f"{name}: {answers[name]}")
print("fast" if time.perf_counter() - started < 1.5 else "slow")
---tests
stdin: press oven pump x1 fan belt x2 saw
stdout:
press: 57
oven: 40
pump: 50
x1: no answer
fan: 9
belt: 23
x2: no answer
saw: 31
fast
===
stdin: x9
stdout:
x9: no answer
fast
===
stdin: a b c d e f g h
stdout:
a: 97
b: 98
c: 99
d: 0
e: 1
f: 2
g: 3
h: 4
fast
---hint
Функция потока ловит `TimeoutError` сама и кладёт ответ в словарь `answers[name]`.
---hint
Сначала запустите все потоки одним циклом, и только потом другим циклом вызовите `join()`.
````

````task
id: py13-alarm-queue
title: Хозяин очереди
local: yes
---
Два потока-датчика одновременно кладут показания в общую очередь. Допишите `sensor` и главный цикл:

- `sensor(name, values, box)` кладёт кортежи `(name, value)`, а в конце — `(name, None)`;
- главный поток забирает сообщения, пока **оба** датчика не закончат, и копит для каждого число показаний, наибольшее и число превышений порога.

Порядок сообщений от разных потоков случаен, поэтому печатайте итог только в конце, по именам в алфавитном порядке: `имя: count=N max=M over=K`.

Ввод: порог, затем две строки `имя число число …`.
---starter
import queue
import threading


def sensor(name, values, box):
    pass


limit = int(input())
box = queue.Queue()
---solution
import queue
import threading


def sensor(name, values, box):
    for value in values:
        box.put((name, value))
    box.put((name, None))


limit = int(input())
box = queue.Queue()
received = {}
threads = []
for _ in range(2):
    name, *numbers = input().split()
    received[name] = []
    threads.append(threading.Thread(target=sensor, args=(name, [int(n) for n in numbers], box)))
for thread in threads:
    thread.start()

working = len(threads)
while working:
    name, value = box.get()
    if value is None:
        working -= 1
    else:
        received[name].append(value)
for thread in threads:
    thread.join()

for name, values in sorted(received.items()):
    over = sum(value > limit for value in values)
    print(f"{name}: count={len(values)} max={max(values)} over={over}")
---tests
stdin: 200\noven 181 184 203 190 215\ndryer 60 201\n
stdout:
dryer: count=2 max=201 over=1
oven: count=5 max=215 over=2
===
stdin: 0\nb 0\na -5 0 5\n
stdout:
a: count=3 max=5 over=1
b: count=1 max=0 over=0
---rules
require /\.get\(/ Забирайте сообщения из очереди методом get.
require /Thread\(/ Датчики должны работать в потоках.
---hint
Счётчик работающих датчиков уменьшается на каждом `None`; цикл идёт, пока он не ноль.
---hint
Ноль — тоже показание: проверяйте `value is None`, а не `not value`.
````
