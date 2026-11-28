"""Рисует тестовые изображения для уроков OpenCV и сохраняет их в web/data (PNG).

Запуск (нужен Python с numpy и opencv — эталон ветки AI):
    py -3.14 tools/make_data.py

Картинки рисуются программно с фиксированным зерном случайных чисел, поэтому каждый запуск даёт
те же пиксели. Создаются:
    shapes.png    — 640 × 427: 9 цветных фигур (круги, прямоугольники, треугольники) на сером фоне
                    с неровным освещением и лёгким шумом: пороги, морфология, контуры, подсчёт;
    document.png  — 640 × 427: лист с «строками текста», снятый под углом, на тёмном столе,
                    с тенью от края к краю: адаптивный порог и перспективное преобразование;
    card.png      — 240 × 180: вырезка из china.png («открытка»), образец для поиска ключевыми точками;
    scene.png     — 640 × 427: flower.png, на который «положена» открытка под углом (известная
                    гомография CARD_CORNERS), с тенью и шумом: ORB, сопоставление, гомография;
    icons.png     — 640 × 427: сетка значков-букв (несколько видов, повторяются) на светлом фоне
                    с шумом: поиск по шаблону и подсчёт совпадений;
    faces.png     — 640 × 427: нарисованные лица разного размера, «лицо» без глаз и повёрнутое лицо:
                    детектор Хаара (что он находит и что — нет).
Описание и лицензии — в web/data/README.md: shapes, document, icons и faces нарисованы для учебника
(свободно); card и scene — производные от china.png и flower.png (CC BY 2.0, авторы там же).

Новые рисунки добавлять в конец main() со своим зерном случайных чисел: тогда уже нарисованные файлы
не меняются (от них зависят ответы задач).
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


# Углы открытки на scene.png (по часовой стрелке от левого верхнего): с ними урок сверяет найденную
# гомографию.
CARD_CORNERS = [[330, 95], [560, 140], [535, 335], [300, 300]]


def make_card():
    """Открытка: вырезка 240 × 180 из china.png (крыша дворца — много мелких деталей для ключевых точек).
    Читает web/data/china.png, поэтому вызывается после того, как он уже есть. Возвращает BGR uint8."""
    china = cv2.imread(str(OUT / "china.png"))
    return china[90:270, 200:440].copy()


def make_scene(card, rng):
    """Сцена: flower.png и на нём открытка, перспективно наклонённая в CARD_CORNERS, чуть затенённая
    и с шумом — как фото открытки на столе. Возвращает BGR uint8."""
    flower = cv2.imread(str(OUT / "flower.png"))
    h, w = card.shape[:2]
    src = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
    M = cv2.getPerspectiveTransform(src, np.float32(CARD_CORNERS))
    warped = cv2.warpPerspective(card, M, (W, H))
    mask = cv2.warpPerspective(np.full((h, w), 255, np.uint8), M, (W, H))
    scene = np.where(mask[:, :, None] > 127, warped, flower).astype(np.float64)
    scene *= lighting(1.0, 0.8)[:, :, None]
    scene += rng.normal(0, 3, scene.shape)
    return np.clip(scene, 0, 255).astype(np.uint8)


# Значки на icons.png: буквы шрифта Hershey; сетка 8 × 5 клеток по 80 × 85 пикселей.
ICON_LETTERS = "AXOKV"


def make_icons(rng):
    """Сетка значков: в каждой клетке — одна из букв ICON_LETTERS (случайно, с зерном), часть клеток пустая.
    Печатает, сколько вышло каждой буквы (для сверки с уроком). Возвращает BGR uint8."""
    img = np.full((H, W), 235, np.uint8)
    counts = {}
    for row in range(5):
        for col in range(8):
            k = int(rng.integers(0, len(ICON_LETTERS) + 1))
            if k == len(ICON_LETTERS):
                continue                                     # an empty cell
            letter = ICON_LETTERS[k]
            counts[letter] = counts.get(letter, 0) + 1
            x, y = 15 + col * 80, 70 + row * 85
            cv2.putText(img, letter, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 2, 40, 4, cv2.LINE_AA)
    print("icons:", dict(sorted(counts.items())))
    noisy = img.astype(np.float64) + rng.normal(0, 6, img.shape)
    gray = np.clip(noisy, 0, 255).astype(np.uint8)
    return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)


def draw_face(h, w, eyes=True):
    """Схематичное лицо h × w в оттенках серого: овал, брови, глаза, светлая спинка носа, рот;
    размыто, чтобы переходы были плавными, как на фото. eyes=False — без бровей и глаз."""
    img = np.full((h, w), 215, np.uint8)
    cv2.ellipse(img, (w // 2, h // 2), (w // 2 - 6, h // 2 - 4), 0, 0, 360, 170, -1)
    if eyes:
        for side in (-1, 1):
            cx = w // 2 + side * int(w * 0.2)
            cv2.ellipse(img, (cx, int(h * 0.36)), (int(w * 0.12), max(2, h // 40)), 0, 180, 360, 60, max(2, h // 50))
            cv2.ellipse(img, (cx, int(h * 0.43)), (int(w * 0.09), int(h * 0.04)), 0, 0, 360, 50, -1)
    cv2.line(img, (w // 2, int(h * 0.45)), (w // 2, int(h * 0.62)), 200, max(2, w // 27))
    cv2.ellipse(img, (w // 2, int(h * 0.75)), (int(w * 0.17), int(h * 0.04)), 0, 0, 360, 90, -1)
    return cv2.GaussianBlur(img, (0, 0), max(1.0, h / 70))


# Лица на faces.png: (x, y, высота, ширина, есть ли глаза, угол поворота в градусах).
FACES = [(30, 60, 200, 160, True, 0), (230, 40, 130, 104, True, 0), (250, 240, 150, 120, False, 0),
         (430, 50, 110, 90, True, 0), (420, 220, 170, 140, True, 90)]


def make_faces(rng):
    """Нарисованные лица на светлом фоне: три обычных разного размера, одно без глаз, одно повёрнутое
    на 90°. Возвращает BGR uint8 (лица — тёплого оттенка)."""
    gray = np.full((H, W), 215, np.uint8)
    for x, y, h, w, eyes, angle in FACES:
        face = draw_face(h, w, eyes)
        if angle == 90:
            face = cv2.rotate(face, cv2.ROTATE_90_CLOCKWISE)
        fh, fw = face.shape
        gray[y:y + fh, x:x + fw] = face
    noisy = np.clip(gray.astype(np.float64) + rng.normal(0, 3, gray.shape), 0, 255)
    g = noisy.astype(np.uint8)
    return np.dstack([(g * 0.9).astype(np.uint8), (g * 0.95).astype(np.uint8), g])   # B, G, R: warm


def main():
    rng = np.random.default_rng(2026)
    OUT.mkdir(exist_ok=True)
    for name, image in (("shapes.png", make_shapes(rng)), ("document.png", make_document(rng))):
        cv2.imwrite(str(OUT / name), cv2.cvtColor(image, cv2.COLOR_RGB2BGR))
        print(name, image.shape, int(image.sum()))
    # часть 5 — рисунки в BGR, у каждого своё зерно: первые два файла от них не меняются
    card = make_card()
    for name, image in (("card.png", card), ("scene.png", make_scene(card, np.random.default_rng(2027))),
                        ("icons.png", make_icons(np.random.default_rng(2028))),
                        ("faces.png", make_faces(np.random.default_rng(2029)))):
        cv2.imwrite(str(OUT / name), image)
        print(name, image.shape, int(image.sum()))


if __name__ == "__main__":
    main()
