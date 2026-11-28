---
id: ai-linreg
title: Линейная регрессия
summary: Предсказание числа взвешенной суммой признаков; LinearRegression, коэффициенты и сдвиг; ошибки MAE и MSE, коэффициент детерминации R².
---

## Прямая по точкам — снова

В уроке 2.5 мы подбирали прямую по точкам градиентным спуском. Это и есть **линейная регрессия** — модель, которая предсказывает число взвешенной суммой признаков:

`ŷ = w1·x1 + w2·x2 + … + wd·xd + b`

Веса `w` и сдвиг `b` подбираются так, чтобы сумма квадратов ошибок на обучающей выборке была наименьшей. У этой задачи есть точное решение (метод наименьших квадратов), и `LinearRegression` находит его сразу, без спуска.

```python
import numpy as np
from sklearn.linear_model import LinearRegression

rng = np.random.default_rng(1)
area = rng.uniform(30, 120, size=40)                          # flat area, m²
price = 2.5 * area + 40 + rng.normal(0, 15, size=40)          # price, thousands: a line plus noise
X = area.reshape(-1, 1)                                       # scikit-learn wants a 2D table of features

model = LinearRegression().fit(X, price)
print("weight:", round(float(model.coef_[0]), 3), " intercept:", round(float(model.intercept_), 2))
print("prediction for 50 and 100 m²:", model.predict([[50], [100]]).round(1))
```

Данные мы сгенерировали сами по правилу «2,5 за квадратный метр плюс 40» и добавили шум. Модель восстановила правило приблизительно: шум мешает узнать его точно. Обратите внимание на `X.reshape(-1, 1)`: признаки в scikit-learn — всегда **таблица** `(объекты, признаки)`, даже если признак один.

## Насколько хороши предсказания

| Мера | Формула | Смысл |
|---|---|---|
| **MAE** | среднее `|y − ŷ|` | средняя ошибка в единицах ответа |
| **MSE** | среднее `(y − ŷ)²` | больше наказывает крупные ошибки |
| **RMSE** | `√MSE` | MSE в единицах ответа |
| **R²** | `1 − MSE / дисперсия y` | доля разброса ответа, которую объяснила модель |

**R²** удобен тем, что не зависит от единиц: 1 — идеальные предсказания, 0 — модель не лучше константы «среднее значение», меньше 0 — хуже константы. `model.score` у регрессии возвращает именно R².

```python
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

rng = np.random.default_rng(1)
area = rng.uniform(30, 120, size=40)
price = 2.5 * area + 40 + rng.normal(0, 15, size=40)
model = LinearRegression().fit(area.reshape(-1, 1), price)
predicted = model.predict(area.reshape(-1, 1))

print("MAE :", round(mean_absolute_error(price, predicted), 2))
print("RMSE:", round(float(np.sqrt(mean_squared_error(price, predicted))), 2))
print("R²  :", round(r2_score(price, predicted), 3))
mean_only = np.full_like(price, price.mean())
print("R² of 'always the mean':", round(r2_score(price, mean_only), 3))
```

Ошибка в среднем около 9–11 тысяч — того же порядка, что и шум, который мы добавили (разброс 15 тысяч): лучше модель и не может, остальное — случайность.

## Много признаков

Набор `diabetes` — 442 пациента, 10 признаков (возраст, индекс массы тела, давление, анализы крови; уже отмасштабированы), ответ — насколько болезнь продвинулась за год. Каждому признаку — свой вес:

```python
import numpy as np
from sklearn.datasets import load_diabetes
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

data = load_diabetes()
X_train, X_test, y_train, y_test = train_test_split(data.data, data.target, random_state=0)
model = LinearRegression().fit(X_train, y_train)
print("R² on test:", round(model.score(X_test, y_test), 3))

order = np.argsort(-np.abs(model.coef_))
for i in order[:4]:
    print(f"{data.feature_names[i]:4} weight {model.coef_[i]:8.1f}")

bmi = data.feature_names.index("bmi")
alone = LinearRegression().fit(X_train[:, [bmi]], y_train)
print("bmi alone, R² on test:", round(alone.score(X_test[:, [bmi]], y_test), 3))
```

R² около 0,36: модель объясняет лишь треть разброса. Это честный результат: по десяти числам болезнь не предсказать точно, и никакая модель не выжмет из данных того, чего в них нет. Веса больших признаков можно читать как «важность» — но только если признаки одного масштаба (здесь так и есть) и не дублируют друг друга: `s1` и `s2` — тесно связанные анализы крови (корреляция 0,9), у `s1` большой отрицательный вес, у `s2` — положительный, и они во многом гасят друг друга. Поэтому «`s1` вредит» читать нельзя.

```quiz
? Что предсказывает линейная регрессия?
+ число — взвешенную сумму признаков плюс сдвиг
- класс объекта
- вероятность
> ŷ = w·x + b.

? Почему признаки передают как `X.reshape(-1, 1)`, а не одномерным массивом?
+ scikit-learn ждёт таблицу (объекты × признаки), даже если признак один
- так быстрее
- чтобы перемешать данные
> Одна колонка — один признак.

? Что значит R² = 0?
+ модель не лучше константы «среднее значение ответа»
- модель идеальна
- модель всегда ошибается на 0
> R² = 1 − MSE модели / MSE константы-среднего.

? Какая мера сильнее наказывает отдельные крупные ошибки?
+ MSE
- MAE
> Квадрат ошибки 10 — это 100, а двух ошибок по 5 — всего 50.
```

## Практика

````task
id: ai-ex-6-metrics
title: Ошибки вручную
---
В первой строке ввода — настоящие ответы `y` через пробел, во второй — предсказания `ŷ`. Посчитайте сами, без `sklearn.metrics`: MAE, MSE, RMSE и R² (`1 − Σ(y − ŷ)² / Σ(y − ȳ)²`). Напечатайте по строке `name value`, значения — с 3 знаками.
---starter
import numpy as np

y = np.array(input().split(), dtype=np.float64)
pred = np.array(input().split(), dtype=np.float64)
---solution
import numpy as np

y = np.array(input().split(), dtype=np.float64)
pred = np.array(input().split(), dtype=np.float64)
err = y - pred
mse = float((err ** 2).mean())
print("MAE", round(float(np.abs(err).mean()), 3))
print("MSE", round(mse, 3))
print("RMSE", round(mse ** 0.5, 3))
print("R2", round(1 - float((err ** 2).sum() / ((y - y.mean()) ** 2).sum()), 3))
---tests
stdin: 3 5 7 9\n2.5 5 7.5 10
stdout:
MAE 0.5
MSE 0.375
RMSE 0.612
R2 0.925
===
stdin: 1 2 3\n2 2 2
stdout:
MAE 0.667
MSE 0.667
RMSE 0.816
R2 0.0
---rules
forbid /sklearn\.metrics/ Compute the metrics yourself.
---hint
Константа-среднее даёт R² = 0 — проверьте на втором тесте.
````

````task
id: ai-ex-6-best-feature
title: Самый полезный признак
---
Разделите `diabetes` как в уроке: `train_test_split(data.data, data.target, random_state=0)`. Для каждого признака из строки ввода (имена через пробел, как в `data.feature_names`) обучите `LinearRegression` только на нём и напечатайте `name R²` (R² на тестовой выборке, 3 знака; прибавьте `0.0`, чтобы не было `-0.0`). Последней строкой — `best name`, признак с наибольшим R².
---starter
from sklearn.datasets import load_diabetes
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

data = load_diabetes()
X_train, X_test, y_train, y_test = train_test_split(data.data, data.target, random_state=0)
names = input().split()
---solution
from sklearn.datasets import load_diabetes
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

data = load_diabetes()
X_train, X_test, y_train, y_test = train_test_split(data.data, data.target, random_state=0)
names = input().split()
best = None
for name in names:
    i = data.feature_names.index(name)
    model = LinearRegression().fit(X_train[:, [i]], y_train)
    r2 = model.score(X_test[:, [i]], y_test)
    print(name, round(r2, 3) + 0.0)
    if best is None or r2 > best[1]:
        best = (name, r2)
print("best", best[0])
---tests
stdin: age sex bmi bp s5
stdout:
age 0.036
sex 0.0
bmi 0.158
bp 0.138
s5 0.229
best s5
===
stdin: s3 s4 s6
stdout:
s3 0.064
s4 0.149
s6 0.144
best s4
---hint
Один столбец как таблица — `X[:, [i]]` (в квадратных скобках список), а не `X[:, i]`.
````
