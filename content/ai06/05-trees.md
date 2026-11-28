---
id: ai-trees
title: Деревья решений и случайный лес
summary: Дерево — цепочка вопросов «признак ≤ порог?»; неоднородность Джини и выбор вопроса; глубина дерева; важность признаков; лес из многих деревьев.
---

## Дерево вопросов

**Дерево решений** задаёт вопросы вида «признак ≤ порог?» и по ответу идёт налево или направо, пока не дойдёт до **листа** с ответом. Его можно прочитать как обычный `if`/`else` — модель, понятная человеку.

```python
from sklearn.datasets import load_iris
from sklearn.tree import DecisionTreeClassifier, export_text

iris = load_iris()
tree = DecisionTreeClassifier(max_depth=2, random_state=0).fit(iris.data, iris.target)
print(export_text(tree, feature_names=iris.feature_names))
print("accuracy on the training data:", round(tree.score(iris.data, iris.target), 3))
```

Два вопроса — и 96 % цветков классифицированы: первый вопрос отделяет *setosa* (ширина лепестка ≤ 0,8 см), второй делит остальные по той же ширине лепестка.

## Как выбирается вопрос

Хороший вопрос делит объекты на **однородные** группы — в каждой почти один класс. Однородность меряют **неоднородностью Джини**: `G = 1 − Σ pₖ²`, где `pₖ` — доли классов в группе. Чистая группа — `G = 0`; два класса пополам — `0,5`.

Дерево перебирает все признаки и все пороги между соседними значениями и выбирает вопрос, после которого **средневзвешенная** неоднородность двух групп меньше всего. Потом то же самое — в каждой группе отдельно. Посчитаем Джини для двух вопросов: по длине лепестка (он так же хорош, как вопрос дерева по ширине, — оба отделяют всех *setosa*) и по длине чашелистика:

```python
import numpy as np
from sklearn.datasets import load_iris


def gini(labels):
    p = np.bincount(labels, minlength=3) / len(labels)
    return 1 - float((p ** 2).sum())


X, y = load_iris(return_X_y=True)
print("all flowers:", round(gini(y), 3))
for feature, threshold in ((2, 2.45), (0, 5.5)):           # petal length <= 2.45, sepal length <= 5.5
    left, right = y[X[:, feature] <= threshold], y[X[:, feature] > threshold]
    weighted = (len(left) * gini(left) + len(right) * gini(right)) / len(y)
    print(f"feature {feature} <= {threshold}: left {np.bincount(left, minlength=3).tolist()}"
          f" right {np.bincount(right, minlength=3).tolist()}  weighted gini {weighted:.3f}")
```

Вопрос по лепестку снижает неоднородность с 0,667 до 0,333, вопрос по чашелистику — только до 0,449. Дерево выбирает вопрос с наименьшей неоднородностью; если лучших несколько (как здесь длина и ширина лепестка), берёт один из них.

## Глубина и переобучение

Дерево без ограничений задаёт вопросы, пока каждый лист не станет чистым — и **запоминает** обучающую выборку, вместе с её случайностями. Сравним точность на обучающей и тестовой выборках при разной глубине:

```python
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
for depth in (1, 2, 3, 5, None):
    tree = DecisionTreeClassifier(max_depth=depth, random_state=0).fit(X_train, y_train)
    print(f"max_depth {str(depth):4}: train {tree.score(X_train, y_train):.3f}"
          f"  test {tree.score(X_test, y_test):.3f}  leaves {tree.get_n_leaves()}")
```

С глубины 5 дерево безошибочно на обучающей выборке, а на тестовой стало хуже, чем при глубине 3. Это **переобучение** — главная опасность машинного обучения, о ней урок 6.6. У деревьев его сдерживают `max_depth`, `min_samples_leaf` (не меньше стольких объектов в листе) и подобные параметры.

## Случайный лес

Одно глубокое дерево неустойчиво: немного другие данные — совсем другое дерево. **Случайный лес** (*random forest*) обучает сотню деревьев, каждое — на случайной выборке с повторениями из обучающих данных и со случайным подмножеством признаков в каждом вопросе, и решает голосованием. Ошибки отдельных деревьев случайны и при голосовании гасят друг друга:

```python
import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

data = load_breast_cancer()
X_train, X_test, y_train, y_test = train_test_split(data.data, data.target, random_state=0, stratify=data.target)
forest = RandomForestClassifier(n_estimators=100, random_state=0).fit(X_train, y_train)
print("forest, test accuracy:", round(forest.score(X_test, y_test), 3))
for i in np.argsort(-forest.feature_importances_)[:3]:
    print(f"  {data.feature_names[i]:22} importance {forest.feature_importances_[i]:.3f}")
```

`feature_importances_` — насколько в среднем каждый признак уменьшал неоднородность: видно, на какие признаки модель опирается. Деревьям не нужна стандартизация: вопрос «≤ порог?» не зависит от масштаба признака. Леса и их родственники (градиентный бустинг) — до сих пор лучший выбор для **табличных** данных; нейросети сильнее на снимках, звуке и тексте.

```quiz
? Чему равна неоднородность Джини чистой группы (все объекты одного класса)?
= 0
> 1 − 1² = 0.

? Как дерево выбирает вопрос в узле?
+ перебирает признаки и пороги и берёт тот, после которого средневзвешенная неоднородность групп меньше
- берёт признаки по порядку
- выбирает случайный признак
> Это «жадный» выбор: лучший вопрос сейчас, без заглядывания вперёд.

? Что обычно происходит с деревом без ограничения глубины?
+ оно безошибочно на обучающей выборке и хуже на тестовой — переобучается
- оно не может обучиться
- оно всегда лучше на тесте
> Каждый лист чистый, но часть вопросов подстроена под случайности выборки.

? Нужно ли стандартизировать признаки для дерева решений?
- да, иначе дерево не обучится
+ нет: сравнение «признак ≤ порог» не зависит от масштаба
> Масштаб важен для моделей, которые считают расстояния и взвешенные суммы.
```

## Практика

````task
id: ai-ex-6-gini
title: Лучший порог
---
Найдите лучший вопрос «x ≤ порог» по одному признаку, как это делает дерево. В первой строке ввода — значения признака, во второй — метки классов (целые от 0). Пороги-кандидаты — середины между соседними **разными** значениями отсортированного признака. Для каждого порога напечатайте `t gini` — средневзвешенную неоднородность Джини двух групп (порог и значение — с 3 знаками), а последней строкой — `best t` (наименьшая неоднородность, при равенстве — меньший порог).
---starter
import numpy as np

x = np.array(input().split(), dtype=np.float64)
y = np.array(input().split(), dtype=np.int64)
---solution
import numpy as np

x = np.array(input().split(), dtype=np.float64)
y = np.array(input().split(), dtype=np.int64)
classes = int(y.max()) + 1


def gini(labels):
    p = np.bincount(labels, minlength=classes) / len(labels)
    return 1 - float((p ** 2).sum())


values = np.unique(x)
best = None
for t in (values[:-1] + values[1:]) / 2:
    left, right = y[x <= t], y[x > t]
    g = (len(left) * gini(left) + len(right) * gini(right)) / len(y)
    print(round(float(t), 3), round(g, 3))
    if best is None or g < best[1]:
        best = (float(t), g)
print("best", round(best[0], 3))
---tests
stdin: 1 2 3 4 5 6\n0 0 0 1 1 1
stdout:
1.5 0.4
2.5 0.25
3.5 0.0
4.5 0.25
5.5 0.4
best 3.5
===
stdin: 2.5 1 4 3 3 5\n0 0 1 1 0 1
stdout:
1.75 0.4
2.75 0.25
3.5 0.25
4.5 0.4
best 2.75
---hint
`np.unique` сортирует и убирает повторы; середины соседних — `(v[:-1] + v[1:]) / 2`.
````

````task
id: ai-ex-6-tree-leaf
title: Ограничить листья
---
Разделите `breast_cancer` как в уроке: `train_test_split(X, y, random_state=0, stratify=y)`. В строке ввода — значения `min_samples_leaf` через пробел. Для каждого обучите `DecisionTreeClassifier(min_samples_leaf=m, random_state=0)` и напечатайте `m train test leaves depth` — точности с 3 знаками, число листьев (`get_n_leaves()`) и глубину (`get_depth()`).
---starter
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
values = [int(v) for v in input().split()]
---solution
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
values = [int(v) for v in input().split()]
for m in values:
    tree = DecisionTreeClassifier(min_samples_leaf=m, random_state=0).fit(X_train, y_train)
    print(m, round(tree.score(X_train, y_train), 3), round(tree.score(X_test, y_test), 3),
          tree.get_n_leaves(), tree.get_depth())
---tests
stdin: 1 5 20 60
stdout:
1 1.0 0.902 18 5
5 0.977 0.923 12 5
20 0.93 0.881 6 3
60 0.93 0.888 4 2
===
stdin: 10
stdout:
10 0.955 0.916 8 4
---hint
Чем больше объектов обязано быть в листе, тем меньше листьев и тем проще дерево.
````
