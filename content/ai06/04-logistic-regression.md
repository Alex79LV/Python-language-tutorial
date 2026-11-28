---
id: ai-logreg
title: Логистическая регрессия и метрики классификации
summary: Взвешенная сумма через сигмоиду даёт вероятность; predict_proba и порог; матрица ошибок, точность и полнота, F1; почему accuracy бывает обманчивой.
---

## От суммы к вероятности

Линейная модель даёт любое число, а для классификации нужна **вероятность** класса — от 0 до 1. **Логистическая регрессия** пропускает взвешенную сумму через **сигмоиду** (урок 2.6):

`p = σ(w·x + b) = 1 / (1 + e^−(w·x + b))`

Большая положительная сумма — вероятность близка к 1, большая отрицательная — к 0, ноль — ровно 0,5. Веса подбираются так, чтобы на обучающей выборке была мала **кросс-энтропия** — та самая мера из урока 2.6. Несмотря на слово «регрессия» в названии, это модель **классификации**; по сути — один нейрон (урок 2.2).

```python
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_breast_cancer(return_X_y=True)          # 0 = malignant, 1 = benign
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
model = make_pipeline(StandardScaler(), LogisticRegression()).fit(X_train, y_train)

print("accuracy:", round(model.score(X_test, y_test), 3))
proba = model.predict_proba(X_test[:5])             # columns: P(class 0), P(class 1)
for p, predicted, true in zip(proba.round(3), model.predict(X_test[:5]), y_test[:5]):
    print(f"P(malignant) = {p[0]:.3f}  P(benign) = {p[1]:.3f}  -> {predicted}, true {true}")
```

`predict` выбирает класс с большей вероятностью, то есть сравнивает вероятность с **порогом 0,5**. Признаки стандартизированы: так обучение сходится быстро и без предупреждений.

## Матрица ошибок

Одной доли правильных ответов мало. Для двух классов — «положительный» (то, что ищем) и «отрицательный» — ошибки бывают двух родов, и стоят они по-разному:

| | предсказано «да» | предсказано «нет» |
|---|---|---|
| **на самом деле «да»** | TP — верно найдено | FN — пропущено |
| **на самом деле «нет»** | FP — ложная тревога | TN — верно отвергнуто |

- **Точность** (*precision*) `TP / (TP + FP)` — какая доля тревог настоящая.
- **Полнота** (*recall*) `TP / (TP + FN)` — какую долю настоящих случаев нашли.
- **F1** — среднее гармоническое точности и полноты: высокое, только если высоки обе.

Пропустить злокачественную опухоль (FN) гораздо хуже, чем отправить здорового на лишнее обследование (FP). Сделаем «положительным» классом злокачественную опухоль (0) и посмотрим на ошибки:

```python
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_score, recall_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
model = make_pipeline(StandardScaler(), LogisticRegression()).fit(X_train, y_train)

malignant = (y_test == 0)                                    # the class we are looking for
p_malignant = model.predict_proba(X_test)[:, 0]
for threshold in (0.5, 0.2):
    alarm = p_malignant >= threshold
    tn, fp, fn, tp = confusion_matrix(malignant, alarm).ravel()
    print(f"threshold {threshold}: TP {tp}  FN {fn}  FP {fp}  TN {tn}")
    print(f"  precision {precision_score(malignant, alarm):.3f}  recall {recall_score(malignant, alarm):.3f}"
          f"  F1 {f1_score(malignant, alarm):.3f}")
```

Снизив порог тревоги с 0,5 до 0,2, мы пропускаем меньше опухолей (полнота растёт), но и ложных тревог становится больше (точность падает). Порог — это не свойство модели, а **решение** под задачу: что дороже — пропуск или лишняя тревога.

## Когда accuracy обманывает

Если положительных случаев 1 %, модель «всегда нет» получает accuracy 99 % и полноту 0. Поэтому для редких классов (болезни, мошенничество, брак) смотрят на точность и полноту, а не на долю правильных ответов.

```quiz
? Что делает сигмоида в логистической регрессии?
+ превращает взвешенную сумму в вероятность от 0 до 1
- выбирает признаки
- нормирует данные
> σ(0) = 0,5; большие суммы — к 1, отрицательные — к 0.

? Как называется доля найденных настоящих случаев, TP / (TP + FN)?
+ полнота (recall)
- точность (precision)
- accuracy
> Полнота отвечает на вопрос «сколько нашли из того, что было».

? Что произойдёт, если снизить порог вероятности для тревоги?
+ полнота вырастет, точность обычно упадёт
- обе вырастут
- ничего не изменится
> Тревог больше: найдено больше настоящих, но и ложных больше.

? У класса 1 % объектов. Модель всегда отвечает «нет». Какая у неё полнота?
= 0
> Она не нашла ни одного настоящего случая, хотя accuracy 99 %.
```

## Практика

````task
id: ai-ex-6-confusion
title: Матрица ошибок вручную
---
В первой строке ввода — настоящие метки (0 или 1), во второй — предсказанные. Положительный класс — 1. Посчитайте сами `TP FP FN TN`, точность, полноту и F1 (`2·P·R / (P + R)`). Напечатайте `TP FP FN TN` одной строкой (через пробел), затем `precision P`, `recall R`, `F1 F` (3 знака). Если знаменатель равен нулю, значение считайте 0.
---starter
import numpy as np

true = np.array(input().split(), dtype=np.int64)
pred = np.array(input().split(), dtype=np.int64)
---solution
import numpy as np

true = np.array(input().split(), dtype=np.int64)
pred = np.array(input().split(), dtype=np.int64)
tp = int(((true == 1) & (pred == 1)).sum())
fp = int(((true == 0) & (pred == 1)).sum())
fn = int(((true == 1) & (pred == 0)).sum())
tn = int(((true == 0) & (pred == 0)).sum())
precision = tp / (tp + fp) if tp + fp else 0.0
recall = tp / (tp + fn) if tp + fn else 0.0
f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
print(tp, fp, fn, tn)
print("precision", round(precision, 3))
print("recall", round(recall, 3))
print("F1", round(f1, 3))
---tests
stdin: 1 1 1 0 0 0 1 0\n1 0 1 0 1 0 1 0
stdout:
3 1 1 3
precision 0.75
recall 0.75
F1 0.75
===
stdin: 0 0 0 1\n0 0 0 0
stdout:
0 0 1 3
precision 0.0
recall 0.0
F1 0.0
---rules
forbid /sklearn/ Compute it yourself, without scikit-learn.
---hint
Маски `(true == 1) & (pred == 1)` и т. п.; `.sum()` считает `True`.
````

````task
id: ai-ex-6-threshold
title: Подобрать порог
---
Обучите модель, как в уроке (`breast_cancer`, `train_test_split(X, y, random_state=0, stratify=y)`, конвейер `StandardScaler` + `LogisticRegression()`), и найдите вероятность злокачественной опухоли `P(class 0)` для тестовой выборки. В строке ввода — требуемая полнота `r` (доля злокачественных, которые нужно найти). Перебирайте пороги `0.50, 0.49, …, 0.01` (шаг 0,01, `round(…, 2)`) и найдите **наибольший** порог, при котором полнота не меньше `r`. Напечатайте `threshold T recall R precision P` (3 знака у R и P) или `not reached`.
---starter
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
need = float(input())
---solution
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
need = float(input())
model = make_pipeline(StandardScaler(), LogisticRegression()).fit(X_train, y_train)
p = model.predict_proba(X_test)[:, 0]
malignant = y_test == 0
for step in range(50, 0, -1):
    t = round(step / 100, 2)
    alarm = p >= t
    tp = int((alarm & malignant).sum())
    recall = tp / int(malignant.sum())
    if recall >= need:
        precision = tp / int(alarm.sum())
        print("threshold", t, "recall", round(recall, 3), "precision", round(precision, 3))
        break
else:
    print("not reached")
---tests
stdin: 0.96
stdout:
threshold 0.47 recall 0.962 precision 0.944
===
stdin: 1.0
stdout:
threshold 0.09 recall 1.0 precision 0.828
---hint
Чем ниже порог, тем больше тревог и выше полнота: идите от 0,50 вниз и остановитесь на первом подходящем.
````
