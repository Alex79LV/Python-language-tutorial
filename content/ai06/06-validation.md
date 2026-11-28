---
id: ai-validation
title: Переобучение и кросс-валидация
summary: Недообучение и переобучение на примере полиномов; почему гиперпараметры нельзя подбирать по тесту; k-кратная кросс-валидация; конвейер против утечки данных; GridSearchCV.
---

## Слишком просто и слишком сложно

Возьмём точки на кривой с шумом и подберём к ним многочлены разной степени. Многочлен — та же линейная регрессия, только признаки — `x, x², x³, …` (их строит `PolynomialFeatures`):

```python
import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures

rng = np.random.default_rng(3)
x = np.sort(rng.uniform(0, 1, 30))
y = np.sin(2 * np.pi * x) + rng.normal(0, 0.25, 30)
x_new = np.sort(rng.uniform(0, 1, 200))                  # new points from the same curve
y_new = np.sin(2 * np.pi * x_new) + rng.normal(0, 0.25, 200)

plot_x = np.linspace(0, 1, 300)
fig, axes = plt.subplots(1, 3, figsize=(13, 3.4), sharey=True)
for ax, degree in zip(axes, (1, 4, 15)):
    model = make_pipeline(PolynomialFeatures(degree), LinearRegression()).fit(x[:, None], y)
    train_err = np.mean((model.predict(x[:, None]) - y) ** 2)
    new_err = np.mean((model.predict(x_new[:, None]) - y_new) ** 2)
    print(f"degree {degree:2}: error on training points {train_err:.3f}, on new points {new_err:.3f}")
    ax.scatter(x, y, s=15, color="black")
    ax.plot(plot_x, model.predict(plot_x[:, None]), color="tab:red")
    ax.set_ylim(-2, 2)
    ax.set_title(f"degree {degree}")
plt.show()
```

- **Степень 1** — **недообучение**: прямая не может повторить волну, ошибка велика везде.
- **Степень 4** — хорошо: кривая повторяет закономерность, но не шум.
- **Степень 15** — **переобучение**: кривая проходит почти через каждую точку, ошибка на обучающих точках мала, а на новых — огромна. Модель выучила шум.

Сложную модель выдаёт разрыв между ошибкой на обучении и на новых данных. Простую — то, что обе ошибки велики.

## Нельзя подбирать по тесту

Чтобы выбрать степень, глубину дерева или `k`, хочется взять значение с лучшим результатом на тестовой выборке. Но тогда тест перестаёт быть честным экзаменом: мы подогнали под него выбор, и итоговая оценка получится завышенной. Гиперпараметры подбирают на **отдельной** части обучающих данных, а тест не трогают до самого конца.

## k-кратная кросс-валидация

Отрезать от обучающих данных ещё кусок жалко: данных и так мало, а оценка по одному маленькому куску неустойчива. **Кросс-валидация** использует все данные по очереди:

1. разделить обучающую выборку на `k` частей (*folds*), обычно 5;
2. `k` раз: обучить модель на `k − 1` частях, проверить на оставшейся;
3. усреднить `k` оценок.

Каждый объект ровно один раз побывал в проверке. Разброс оценок по частям показывает, насколько им можно верить.

```python
from sklearn.datasets import load_wine
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_wine(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)

for k in (1, 5, 15, 45):
    model = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=k))
    scores = cross_val_score(model, X_train, y_train, cv=5)
    print(f"k = {k:2}: folds {scores.round(2)}  mean {scores.mean():.3f}")
```

Тестовая выборка здесь не участвует вовсе. Обратите внимание: масштабирование — **внутри** конвейера. Если отмасштабировать все обучающие данные заранее, среднее и разброс «подсмотрят» в проверочную часть каждого шага — это **утечка данных**, и оценка снова завышена. Конвейер обучает `StandardScaler` заново на каждых `k − 1` частях.

## GridSearchCV: перебор с кросс-валидацией

`GridSearchCV` перебирает все сочетания гиперпараметров, оценивает каждое кросс-валидацией и в конце переобучает лучшую модель на всей обучающей выборке. Имя параметра внутри конвейера — `имяшага__параметр`:

```python
from sklearn.datasets import load_wine
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

X, y = load_wine(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
pipe = make_pipeline(StandardScaler(), KNeighborsClassifier())
grid = GridSearchCV(pipe, {"kneighborsclassifier__n_neighbors": [1, 3, 5, 9, 15, 25],
                           "kneighborsclassifier__weights": ["uniform", "distance"]}, cv=5)
grid.fit(X_train, y_train)
print("best parameters:", grid.best_params_)
print("cross-validation score:", round(grid.best_score_, 3))
print("test score (once, at the very end):", round(grid.score(X_test, y_test), 3))
```

Порядок работы над любой задачей машинного обучения: отложить тест → выбрать модели и гиперпараметры кросс-валидацией на обучающей выборке → один раз проверить лучшую на тесте. Тем же путём пойдём в следующих частях — с нейросетями.

```quiz
? Как узнать переобучение?
+ ошибка на обучающих данных мала, а на новых — намного больше
- обе ошибки велики
- обе ошибки малы
> Обе ошибки велики — это недообучение.

? Почему нельзя выбирать гиперпараметры по тестовой выборке?
+ тест перестанет быть честной проверкой, и оценка получится завышенной
- тест слишком мал
- scikit-learn это запрещает
> Выбор подгоняется под конкретный тест.

? Сколько раз обучается модель при 5-кратной кросс-валидации?
= 5
> Каждый раз — на 4 частях, проверка — на пятой.

? Зачем масштабирование ставят внутрь конвейера при кросс-валидации?
+ чтобы среднее и разброс считались только по обучающим частям, без утечки из проверочной
- так быстрее
- иначе `cross_val_score` не работает
> Утечка данных завышает оценку так же, как подбор по тесту.
```

## Практика

````task
id: ai-ex-6-folds
title: Части для кросс-валидации
---
Разделите номера объектов `0 … n − 1` на `k` частей **без перемешивания**, как это делает `KFold`: первые `n mod k` частей на один объект больше остальных. В строке ввода — `n k`. Для каждого шага напечатайте `fold i: test a..b train T`, где `a..b` — номера проверочной части (первый и последний), `T` — сколько объектов в обучении. Последней строкой — `same as KFold: True` (или `False`), сравнив ваши части с `sklearn.model_selection.KFold(k).split`.
---starter
import numpy as np
from sklearn.model_selection import KFold

n, k = map(int, input().split())
---solution
import numpy as np
from sklearn.model_selection import KFold

n, k = map(int, input().split())
sizes = [n // k + (1 if i < n % k else 0) for i in range(k)]
mine = []
start = 0
for i, size in enumerate(sizes):
    test = list(range(start, start + size))
    mine.append(test)
    print(f"fold {i}: test {test[0]}..{test[-1]} train {n - size}")
    start += size
theirs = [test.tolist() for _, test in KFold(k).split(np.zeros((n, 1)))]
print("same as KFold:", mine == theirs)
---tests
stdin: 10 3
stdout:
fold 0: test 0..3 train 6
fold 1: test 4..6 train 7
fold 2: test 7..9 train 7
same as KFold: True
===
stdin: 12 4
stdout:
fold 0: test 0..2 train 9
fold 1: test 3..5 train 9
fold 2: test 6..8 train 9
fold 3: test 9..11 train 9
same as KFold: True
---hint
Размер части `i`: `n // k`, и ещё 1, если `i < n % k`.
````

````task
id: ai-ex-6-cv-depth
title: Глубину — кросс-валидацией
---
Разделите `breast_cancer` как в уроках: `train_test_split(X, y, random_state=0, stratify=y)`. В строке ввода — глубины через пробел. Для каждой глубины оцените `DecisionTreeClassifier(max_depth=d, random_state=0)` 5-кратной кросс-валидацией **на обучающей выборке** и напечатайте `d mean` (среднее, 3 знака). Затем выберите глубину с наибольшим средним (при равенстве — меньшую), обучите на всей обучающей выборке и напечатайте `best d test A` — точность на тесте, 3 знака.
---starter
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.tree import DecisionTreeClassifier

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
depths = [int(v) for v in input().split()]
---solution
from sklearn.datasets import load_breast_cancer
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.tree import DecisionTreeClassifier

X, y = load_breast_cancer(return_X_y=True)
X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0, stratify=y)
depths = [int(v) for v in input().split()]
best = None
for d in depths:
    mean = cross_val_score(DecisionTreeClassifier(max_depth=d, random_state=0), X_train, y_train, cv=5).mean()
    print(d, round(float(mean), 3))
    if best is None or mean > best[1]:
        best = (d, mean)
tree = DecisionTreeClassifier(max_depth=best[0], random_state=0).fit(X_train, y_train)
print("best", best[0], "test", round(tree.score(X_test, y_test), 3))
---tests
stdin: 1 2 3 4 6 10
stdout:
1 0.897
2 0.927
3 0.925
4 0.923
6 0.925
10 0.925
best 2 test 0.888
===
stdin: 2 3
stdout:
2 0.927
3 0.925
best 2 test 0.888
---hint
`cross_val_score(model, X_train, y_train, cv=5)` возвращает 5 оценок; `.mean()` — среднее.
````
