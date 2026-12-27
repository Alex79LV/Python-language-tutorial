---
id: sk-metrics
title: Метрики
branch: ml
group: scikit-learn
track: ai
summary: Точность, матрица ошибок, полнота и точность по классу, кривые и площадь под ними, ошибки регрессии.
---

Порядок аргументов всегда один: сначала **правда**, потом ответ модели — `metric(y_true, y_pred)`. Перепутав их, вы поменяете местами точность и полноту и не увидите ошибки. Считают метрику на данных, которых модель не видела.

## accuracy_score, balanced_accuracy_score — доля верных {#accuracy}

```python norun
accuracy_score(y_true, y_pred, normalize=True)
balanced_accuracy_score(y_true, y_pred)
```

При редком классе обычная точность обманывает: «всегда ноль» получает 95 %, если единиц 5 %. `balanced_accuracy_score` — средняя полнота по классам; у такого ответа она 0,5.

```python
import numpy as np
from sklearn.metrics import accuracy_score, balanced_accuracy_score

y_true = np.array([0] * 95 + [1] * 5)
y_pred = np.zeros(100, dtype=int)                  # the model never raises an alarm
print(accuracy_score(y_true, y_pred), balanced_accuracy_score(y_true, y_pred))
```

## confusion_matrix — кто с кем перепутан {#confusion}

```python norun
confusion_matrix(y_true, y_pred, labels=None, normalize=None)
```

Строка — **правда**, столбец — ответ. Для двух классов `.ravel()` даёт `tn, fp, fn, tp`. `normalize="true"` делит строки на их сумму: на диагонали окажется полнота каждого класса. Порядок классов задаёт `labels`.

```python
from sklearn.metrics import confusion_matrix

y_true = [0, 0, 0, 0, 1, 1, 1]
y_pred = [0, 0, 0, 1, 1, 1, 0]
print(confusion_matrix(y_true, y_pred))
tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel().tolist()
print(f"false alarms {fp}, missed {fn}")
print(confusion_matrix(["cat", "dog"], ["dog", "dog"], labels=["dog", "cat"]))
```

## precision_score, recall_score, f1_score, fbeta_score — точность и полнота {#precision}

```python norun
precision_score(y_true, y_pred, pos_label=1, average="binary", zero_division="warn")
fbeta_score(y_true, y_pred, beta=2)
```

- **precision** — какая доля тревог верна: `tp / (tp + fp)`;
- **recall** — какую долю настоящих случаев нашли: `tp / (tp + fn)`;
- **F1** — их среднее гармоническое; `fbeta_score` с `beta=2` ценит полноту выше.

Классов больше двух — нужен `average`: `"macro"` (все классы равны), `"weighted"` (по числу объектов) или `None` (по числу на класс). Без него будет `ValueError`.

```python
from sklearn.metrics import f1_score, fbeta_score, precision_score, recall_score

y_true = [1, 1, 1, 1, 0, 0, 0, 0, 0, 0]
y_pred = [1, 1, 0, 0, 1, 0, 0, 0, 0, 0]
print(f"precision {precision_score(y_true, y_pred):.2f}  recall {recall_score(y_true, y_pred):.2f}")
print(f"F1 {f1_score(y_true, y_pred):.2f}  F2 {fbeta_score(y_true, y_pred, beta=2):.2f}")
print(recall_score([0, 1, 2, 2], [0, 2, 2, 2], average=None))
```

## classification_report — всё сразу таблицей {#report}

```python norun
classification_report(y_true, y_pred, target_names=None, digits=2, output_dict=False)
```

`support` — сколько объектов класса на самом деле. При десятке объектов в классе вторая цифра после запятой ничего не значит. Для дальнейших расчётов — `output_dict=True`.

```python
from sklearn.metrics import classification_report

y_true = [0, 0, 0, 0, 1, 1, 1, 2, 2, 2]
y_pred = [0, 0, 0, 1, 1, 1, 0, 2, 2, 2]
print(classification_report(y_true, y_pred, target_names=["good", "scratch", "dent"]))
```

## roc_curve, roc_auc_score — все пороги сразу {#roc}

```python norun
fpr, tpr, thresholds = roc_curve(y_true, y_score)
roc_auc_score(y_true, y_score, multi_class="raise")
```

Второй аргумент — **оценка** (`predict_proba(X)[:, 1]` или `decision_function`), а не готовый ответ 0/1. Площадь — вероятность того, что случайный положительный объект получил оценку выше случайного отрицательного: 0,5 — монетка, 1 — безошибочный порядок. Первый порог в массиве — бесконечность (ни одной тревоги). Больше двух классов — `multi_class="ovr"`.

```python
from sklearn.metrics import roc_auc_score, roc_curve

y_true = [0, 0, 1, 0, 1, 1]
score = [0.1, 0.3, 0.35, 0.4, 0.8, 0.9]
print("AUC:", round(roc_auc_score(y_true, score), 3))
print("AUC of 0/1 answers:", round(roc_auc_score(y_true, [s >= 0.5 for s in score]), 3))
fpr, tpr, thresholds = roc_curve(y_true, score)
for f, t, limit in zip(fpr, tpr, thresholds):
    print(f"threshold {limit:4.2f}: found {t:.2f}, false alarms {f:.2f}")
```

## precision_recall_curve, average_precision_score — редкий класс {#prcurve}

```python norun
precision, recall, thresholds = precision_recall_curve(y_true, y_score)
average_precision_score(y_true, y_score)
```

Когда положительных мало, ROC выглядит хорошо почти всегда; эта кривая честнее. Точка отсчёта — не 0,5, а **доля положительных**. Порогов на один меньше, чем точек кривой.

```python
import numpy as np
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score

rng = np.random.default_rng(0)
y_true = np.array([0] * 990 + [1] * 10)
score = np.concatenate([rng.normal(0, 1, 990), rng.normal(2, 1, 10)])
print(f"ROC AUC {roc_auc_score(y_true, score):.2f}, average precision {average_precision_score(y_true, score):.2f}")
precision, recall, thresholds = precision_recall_curve(y_true, score)
print(len(precision), len(thresholds))
ok = recall[:-1] >= 0.8                              # the highest threshold that still finds 80 %
print("threshold:", thresholds[ok].max().round(2), " precision there:", precision[:-1][ok][-1].round(2))
```

## mean_absolute_error, root_mean_squared_error, mean_squared_error — ошибка числа {#mae}

```python norun
mean_absolute_error(y_true, y_pred)
root_mean_squared_error(y_true, y_pred)
```

Обе — в единицах ответа. MAE — средний промах; RMSE сильнее наказывает за крупный. Если RMSE много больше MAE, есть редкие большие ошибки. `mean_squared_error` — в квадрате единиц; параметра `squared` у неё больше нет. `median_absolute_error` выбросы не замечает.

```python
from sklearn.metrics import mean_absolute_error, median_absolute_error, root_mean_squared_error

y_true = [10.0, 20.0, 30.0, 40.0]
for y_pred in ([11.0, 19.0, 31.0, 39.0], [10.0, 20.0, 30.0, 44.0]):
    print("MAE", mean_absolute_error(y_true, y_pred), " RMSE", root_mean_squared_error(y_true, y_pred),
          " median", median_absolute_error(y_true, y_pred))
```

## r2_score — доля объяснённого разброса {#r2}

```python norun
r2_score(y_true, y_pred)
```

1 — точно, 0 — не лучше среднего по проверочным данным, меньше нуля — хуже среднего. Это не процент верных ответов. Зависит от разброса данных: та же ошибка в миллиметрах на узком диапазоне даст низкий R².

```python
from sklearn.metrics import mean_absolute_error, r2_score

for name, y_true in (("wide", [0.0, 50.0, 100.0]), ("narrow", [49.0, 50.0, 51.0])):
    y_pred = [y_true[0] + 1, y_true[1] - 1, y_true[2] + 1]
    print(f"{name:6} MAE {mean_absolute_error(y_true, y_pred)}  R2 {r2_score(y_true, y_pred):.3f}")
```
