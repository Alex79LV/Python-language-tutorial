"""Рисует тестовые изображения для уроков OpenCV и сохраняет их в web/data (PNG).

Запуск (нужен Python с numpy и opencv — эталон ветки AI):
    py -3.14 tools/make_data.py

Картинки рисуются программно с фиксированным зерном случайных чисел, поэтому каждый запуск даёт
те же пиксели. Создаются:
    shapes.png    — 640 × 427: 9 цветных фигур (круги, прямоугольники, треугольники) на сером фоне
                    с неровным освещением и лёгким шумом: пороги, морфология, контуры, подсчёт;
    document.png  — 640 × 427: лист с «строками текста», снятый под углом, на тёмном столе,
                    с тенью от края к краю: адаптивный порог и перспективное преобразование.
Описание и «лицензия» (нарисовано для учебника, свободно) — в web/data/README.md.
"""
from pathlib import Path

import cv2
import numpy as np

OUT = Path(__file__).resolve().parent.parent / "web" / "data"
W, H = 640, 427


def lighting(gradient_from, gradient_to):
    """Плавная «засветка» слева направо и сверху вниз: множитель яркости от gradient_from до gradient_to."""
    x = np.linspace(gradient_from, gradient_to, W)[None, :]
    y = np.linspace(1.0, 0.85, H)[:, None]
    return x * y


def make_shapes(rng):
    """Фигуры на фоне. Возвращает изображение RGB uint8; описание фигур печатается для проверки."""
    img = np.full((H, W, 3), 170, np.uint8)
    # (тип, центр/углы, цвет RGB) — цвета насыщенные, чтобы их можно было выделять и по HSV
    shapes = [
        ("circle", (90, 90), 48, (220, 40, 40)),
        ("circle", (330, 300), 60, (40, 90, 220)),
        ("circle", (560, 80), 35, (240, 200, 30)),
        ("rect", (210, 40), (310, 150), (40, 170, 70)),
        ("rect", (440, 180), (600, 260), (220, 40, 40)),
        ("rect", (40, 300), (120, 390), (240, 200, 30)),
        ("tri", [(150, 250), (250, 250), (200, 170)], None, (40, 90, 220)),
        ("tri", [(470, 400), (610, 400), (540, 290)], None, (40, 170, 70)),
        ("tri", [(380, 40), (460, 40), (420, 130)], None, (150, 60, 200)),
    ]
    for kind, a, b, color in shapes:
        bgr = color[::-1]
        if kind == "circle":
            cv2.circle(img, a, b, bgr, -1, cv2.LINE_AA)
        elif kind == "rect":
            cv2.rectangle(img, a, b, bgr, -1)
        else:
            cv2.fillPoly(img, [np.array(a, np.int32)], bgr, cv2.LINE_AA)
    lit = img.astype(np.float64) * lighting(1.05, 0.7)[:, :, None]
    lit += rng.normal(0, 4, lit.shape)
    return cv2.cvtColor(np.clip(lit, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)


def make_document(rng):
    """Лист бумаги под углом с «текстом» на тёмном столе и тенью. Возвращает RGB uint8."""
    page = np.full((300, 220), 235, np.uint8)               # a flat page, 220 x 300
    for row in range(30, 280, 18):                           # lines of "text": short dark bars
        x = 18
        while x < 200:
            word = int(rng.integers(12, 40))
            cv2.rectangle(page, (x, row), (min(x + word, 202), row + 7), 40, -1)
            x += word + int(rng.integers(6, 12))
    # the page corners seen by the camera: a perspective-skewed quadrilateral
    src = np.float32([[0, 0], [219, 0], [219, 299], [0, 299]])
    dst = np.float32([[205, 45], [440, 75], [470, 390], [160, 360]])
    M = cv2.getPerspectiveTransform(src, dst)
    table = np.full((H, W), 70, np.uint8)
    warped = cv2.warpPerspective(page, M, (W, H), borderValue=0)
    mask = cv2.warpPerspective(np.full_like(page, 255), M, (W, H), borderValue=0)
    gray = np.where(mask > 127, warped, table).astype(np.float64)
    gray *= lighting(1.0, 0.35)                               # a deep shadow towards the right side
    gray += rng.normal(0, 3, gray.shape)
    gray = np.clip(gray, 0, 255).astype(np.uint8)
    return np.dstack([gray, gray, (gray * 0.97).astype(np.uint8)])   # a slightly warm "photo"


def main():
    rng = np.random.default_rng(2026)
    OUT.mkdir(exist_ok=True)
    for name, image in (("shapes.png", make_shapes(rng)), ("document.png", make_document(rng))):
        cv2.imwrite(str(OUT / name), cv2.cvtColor(image, cv2.COLOR_RGB2BGR))
        print(name, image.shape, int(image.sum()))


if __name__ == "__main__":
    main()
