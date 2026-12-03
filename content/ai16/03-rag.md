---
id: ai-rag
title: Поиск и генерация — RAG
summary: Модель не знает ваших документов и последних событий; RAG — найти нужные куски и положить их в промпт; нарезка документов на куски с перекрытием; поиск TF-IDF и плотными векторами; проверка поиска — доля вопросов, где нужный кусок в первых k; сборка промпта с источниками и бюджетом; простой «читатель» без нейросети; когда RAG не помогает.
---

## Зачем искать

Языковая модель знает только то, что было в её обучающих данных, — и то неточно. Она не знает ваших документов, внутренних правил фирмы, вчерашних новостей. Дообучать её на каждом изменении долго и дорого. Решение проще: **найти** нужные куски текста и **положить их в промпт** вместе с вопросом, как в уроке AI 16.2 («ответь только по тексту ниже»). Это называют **RAG** (*retrieval-augmented generation* — генерация, дополненная поиском):

1. заранее нарезать документы на куски и построить по ним индекс поиска;
2. на вопрос — найти несколько самых подходящих кусков;
3. собрать промпт: инструкция + найденные куски + вопрос;
4. отдать модели и показать ответ со ссылками на источники.

Шаги 1–3 — обычное программирование, и почти всё уже знакомо по уроку AI 13.3.

## Нарезка на куски

Целые документы в промпт не кладут: длинные, и поиск по ним грубый. Режут на куски по нескольку предложений, часто с **перекрытием** — чтобы мысль на границе кусков не потерялась:

```python
import re

with open("tales.txt", encoding="utf-8") as f:
    blocks = f.read().strip().split("\n\n")
titles, fables = blocks[0::2], blocks[1::2]


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def make_chunks(size=3, overlap=1):
    chunks = []
    for title, fable in zip(titles, fables):
        sent = sentences(fable)
        step = size - overlap
        for start in range(0, max(len(sent) - overlap, 1), step):
            chunks.append((title, " ".join(sent[start:start + size])))
    return chunks


chunks = make_chunks()
print(len(chunks), "chunks from", len(fables), "fables")
for title, text in chunks[:3]:
    print(f"[{title}] {text}")
```

`(?<=[.!?])` — «перед этим местом стоит точка, восклицательный или вопросительный знак» («проверка назад» регулярных выражений — она проверяет символ перед местом разреза, не забирая его себе): режем после конца предложения, не теряя сам знак. Третий кусок начинается с последнего предложения второго — это и есть перекрытие.

## Поиск и его проверка

Поиск — TF-IDF и косинус (урок AI 13.3). Но как узнать, хорошо ли он работает? Нужен **набор вопросов**, для которых известно, где ответ, и метрика: доля вопросов, у которых нужный документ среди первых `k` найденных (*hit rate at k*):

```python
import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

with open("tales.txt", encoding="utf-8") as f:
    blocks = f.read().strip().split("\n\n")
titles, fables = blocks[0::2], blocks[1::2]
chunks = []
for title, fable in zip(titles, fables):
    sent = [s for s in re.split(r"(?<=[.!?])\s+", fable) if s]
    for start in range(0, max(len(sent) - 1, 1), 2):
        chunks.append((title, " ".join(sent[start:start + 3])))

tv = TfidfVectorizer(stop_words="english")
M = tv.fit_transform([text for _, text in chunks])


def retrieve(question, k=3):
    scores = (M @ tv.transform([question]).T).toarray().ravel()
    order = sorted(range(len(chunks)), key=lambda i: (-round(float(scores[i]), 9), i))
    return [(chunks[i][0], round(float(scores[i]), 3)) for i in order[:k] if scores[i] > 0]


questions = [
    ("What did the crow drop into the jug?", "THE CROW AND THE JUG"),
    ("Why did the farmer kill the goose?", "THE GOOSE THAT LAID THE GOLDEN EGGS"),
    ("Who won the race?", "THE TORTOISE AND THE HARE"),
    ("What did the bear whisper?", "THE TWO FRIENDS AND THE BEAR"),
    ("Why did the people stop coming to help?", "THE BOY WHO CRIED WOLF"),
    ("What did the ant do all summer?", "THE ANT AND THE GRASSHOPPER"),
]
for k in (1, 3):
    hits = sum(any(t == want for t, _ in retrieve(q, k)) for q, want in questions)
    print(f"hit rate at {k}: {hits}/{len(questions)}")
for q, want in questions:
    print(q, "->", retrieve(q, 2))
```

Все шесть вопросов нашлись, но посмотрите на вопрос про людей: правильная басня обогнала чужую всего на 0,016 и нашлась только по слову `help`, а «перестали приходить» в тексте звучит как «nobody came». То же с медведем: слова «шептал» в басне нет, выручило слово `bear`. Поиск по словам не знает синонимов, и на вопросах, заданных своими словами, он ошибается. Поэтому в настоящих системах ищут ещё и **плотными векторами** (урок AI 13.5): отдельная модель-кодировщик (урок AI 15.5) превращает каждый кусок и вопрос в вектор смысла, и близки оказываются фразы с похожим смыслом, а не только с общими словами. Часто совмещают оба поиска.

## Сборка промпта

Найденные куски кладут в промпт с **номерами источников**, чтобы модель могла на них ссылаться, а человек — проверить. Промпт ограничен по длине (*контекст*, урок AI 15.1), поэтому куски добавляют, пока помещаются в бюджет:

```python
def build_prompt(question, found, budget_words=80):
    parts = ["Answer the question using only the sources below. Cite sources like [1].",
             "If the sources do not contain the answer, say: I do not know.", ""]
    used = 0
    for n, (title, text) in enumerate(found, 1):
        words = len(text.split())
        if used + words > budget_words:
            break
        parts.append(f"[{n}] ({title}) {text}")
        used += words
    parts += ["", f"Question: {question}", "Answer:"]
    return "\n".join(parts)


found = [("THE CROW AND THE JUG", "She tried to push the jug over, but it was too heavy. Then she had an idea. "
          "She picked up a small stone and dropped it into the jug."),
         ("THE FOX AND THE CROW", "A crow found a piece of cheese and flew up into a tall tree."),
         ("THE CROW AND THE JUG", "She dropped another stone, and another, and another. "
          "With every stone the water rose a little higher.")]
print(build_prompt("What did the crow drop into the jug?", found, budget_words=45))
```

Третий кусок в бюджет 45 слов не поместился. Чем лучше поиск, тем меньше места уходит на ненужное.

## Читатель без нейросети

Последний шаг — «прочитать» найденное и ответить — делает языковая модель. Но идею можно показать и без неё: выбрать из найденных кусков **предложение**, которое больше всего пересекается с вопросом по словам. Это очень грубый «читатель», зато его ответ всегда дословно взят из источника — выдумать он ничего не может:

```python
import re

STOP = {"the", "a", "an", "did", "what", "why", "who", "to", "of", "and", "in", "into", "do", "was", "is"}


def words(text):
    return {w for w in re.findall(r"[a-z']+", text.lower()) if w not in STOP}


def read(question, found):
    q = words(question)
    best, best_score = None, 0
    for n, (title, text) in enumerate(found, 1):
        for sentence in re.split(r"(?<=[.!?])\s+", text):
            score = len(q & words(sentence))
            if score > best_score:
                best, best_score = f"{sentence} [{n}]", score
    return best or "I do not know."


found = [("THE CROW AND THE JUG", "Then she had an idea. She picked up a small stone and dropped it into the jug."),
         ("THE FOX AND THE CROW", "A crow found a piece of cheese and flew up into a tall tree.")]
print(read("What did the crow drop into the jug?", found))
print(read("What colour was the jug?", found))
print(read("Who invented the telephone?", found))
```

Второй ответ показывает слабость: на вопрос о цвете «читатель» нашёл предложение со словом `jug`, хотя ответа в нём нет. Языковая модель в уроке AI 16.2 с этим справилась — сказала «не знаю». А вот выдумать ответ модель может, а наш «читатель» — нет. У каждого подхода свои ошибки, поэтому ответы RAG показывают со ссылками на источники.

```quiz
? Зачем RAG кладёт найденные куски в промпт?
+ чтобы модель отвечала по нужным документам, которых не было в её обучении
- чтобы дообучить модель на этих кусках
- чтобы промпт был длиннее

? Зачем куски нарезают с перекрытием?
+ чтобы мысль на границе двух кусков не потерялась
- чтобы кусков было меньше
- чтобы поиск работал быстрее

? Что показывает доля попаданий в первые k (hit rate at k)?
+ у какой доли проверочных вопросов нужный документ оказался среди первых k найденных
- сколько слов вопроса есть в документе
- насколько быстро работает поиск

? Почему поиск по словам может не найти ответ?
+ вопрос задан другими словами, чем текст, а синонимов он не знает
- TF-IDF не работает с вопросами
- в тексте слишком много стоп-слов
```

## Практика

````task
id: ai-ex-16-chunks
title: Куски с перекрытием
---
Напишите `chunk_words(text, size, overlap)` — нарезать текст на куски по `size` слов (слова — `text.split()`), каждый следующий кусок начинается на `size − overlap` слов дальше; последний кусок может быть короче, но в нём должно быть хотя бы одно новое слово (кусок, целиком лежащий в предыдущем, не нужен). Если `overlap >= size` — `ValueError` с сообщением `overlap must be smaller than size`. Пустой текст — пустой список.
---starter
def chunk_words(text, size, overlap):
    pass


text = "one two three four five six seven eight nine ten"
for size, overlap in ((4, 1), (5, 2), (3, 0), (10, 3), (20, 5)):
    print(size, overlap, chunk_words(text, size, overlap))
print(chunk_words("", 3, 1))
try:
    chunk_words(text, 3, 3)
except ValueError as e:
    print("ValueError:", e)
---solution
def chunk_words(text, size, overlap):
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    words = text.split()
    step = size - overlap
    chunks = []
    start = 0
    while start < len(words):
        chunks.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            break
        start += step
    return chunks


text = "one two three four five six seven eight nine ten"
for size, overlap in ((4, 1), (5, 2), (3, 0), (10, 3), (20, 5)):
    print(size, overlap, chunk_words(text, size, overlap))
print(chunk_words("", 3, 1))
try:
    chunk_words(text, 3, 3)
except ValueError as e:
    print("ValueError:", e)
---tests
stdout:
4 1 ['one two three four', 'four five six seven', 'seven eight nine ten']
5 2 ['one two three four five', 'four five six seven eight', 'seven eight nine ten']
3 0 ['one two three', 'four five six', 'seven eight nine', 'ten']
10 3 ['one two three four five six seven eight nine ten']
20 5 ['one two three four five six seven eight nine ten']
[]
ValueError: overlap must be smaller than size
---hint
Шагайте на `size − overlap` слов. Остановитесь, как только кусок дотянулся до конца текста (`start + size >= len(words)`), — иначе следующий кусок целиком повторит хвост предыдущего.
````

````task
id: ai-ex-16-hit-rate
title: Оценка поиска
---
Напишите `hit_rate(results, wanted, k)` — доля вопросов, у которых нужный документ есть среди первых `k` результатов, и `mrr(results, wanted)` — средний обратный ранг (*mean reciprocal rank*): для каждого вопроса `1 / (позиция нужного документа, считая с 1)` или 0, если его нет; среднее по вопросам. Результаты всех трёх функций округлите до 3 знаков. Сравните два поисковика на одних и тех же вопросах.
---starter
def hit_rate(results, wanted, k):
    pass


def mrr(results, wanted):
    pass


wanted = ["jug", "goose", "race", "bear"]
search_a = [["jug", "crow", "fox"], ["eggs", "goose", "farm"], ["hare", "fox", "race"], ["wolf", "boy", "sheep"]]
search_b = [["crow", "jug", "fox"], ["goose", "eggs", "farm"], ["race", "hare", "fox"], ["bear", "wolf", "boy"]]
for name, res in (("A", search_a), ("B", search_b)):
    print(name, hit_rate(res, wanted, 1), hit_rate(res, wanted, 3), mrr(res, wanted))
print(hit_rate([], [], 3), mrr([], []))
---solution
def hit_rate(results, wanted, k):
    if not wanted:
        return 0.0
    hits = sum(1 for found, want in zip(results, wanted) if want in found[:k])
    return round(hits / len(wanted), 3)


def mrr(results, wanted):
    if not wanted:
        return 0.0
    total = 0.0
    for found, want in zip(results, wanted):
        if want in found:
            total += 1 / (found.index(want) + 1)
    return round(total / len(wanted), 3)


wanted = ["jug", "goose", "race", "bear"]
search_a = [["jug", "crow", "fox"], ["eggs", "goose", "farm"], ["hare", "fox", "race"], ["wolf", "boy", "sheep"]]
search_b = [["crow", "jug", "fox"], ["goose", "eggs", "farm"], ["race", "hare", "fox"], ["bear", "wolf", "boy"]]
for name, res in (("A", search_a), ("B", search_b)):
    print(name, hit_rate(res, wanted, 1), hit_rate(res, wanted, 3), mrr(res, wanted))
print(hit_rate([], [], 3), mrr([], []))
---tests
stdout:
A 0.25 0.75 0.458
B 0.75 1.0 0.875
0.0 0.0
---hint
Позиция с 1 — это `found.index(want) + 1`. Для пустого набора вопросов верните 0.0, чтобы не делить на ноль.
````
