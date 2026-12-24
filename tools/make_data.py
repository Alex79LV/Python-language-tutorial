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
                    детектор Хаара (что он находит и что — нет);
    calib.png     — 1920 × 960: шесть снимков шахматной доски виртуальной камерой с дисторсией
                    (сетка 3 × 2 по 640 × 480): калибровка камеры;
    part.png      — 640 × 480: пластина 50 × 30 мм с отверстиями Ø10,0 и Ø6,2 и четыре метки ArUco,
                    та же камера: метки и измерение в миллиметрах;
    plates.png    — 600 × 400: шесть фланцев (сетка 3 × 2): эталон, годный и четыре с дефектами.
Описание и лицензии — в web/data/README.md: shapes, document, icons, faces, calib, part и plates нарисованы для учебника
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


# ---------------------------------------------------------------- часть 19 «Промышленное зрение»
# Виртуальная камера, которой «сняты» calib.png и part.png: уроки находят её параметры калибровкой
# и сверяют размеры детали с истинными, поэтому камера у обоих снимков одна и та же.
CAM_SIZE = (640, 480)                                        # ширина и высота кадра, пикселей
CAM_K = np.array([[800.0, 0, 326.0], [0, 800.0, 235.0], [0, 0, 1]])   # фокусное расстояние и центр, пикселей
CAM_DIST = np.array([-0.30, 0.10, 0, 0, 0])                  # бочкообразная дисторсия: k1, k2 (p1, p2, k3 — нули)
SQUARE = 10.0                                                # клетка калибровочной доски, мм


def shoot(plane, rvec, tvec, rng, noise=1.0, fine=4):
    """«Снимает» плоский рисунок виртуальной камерой. Возвращает серый снимок uint8 (480 × 640).

    plane(X, Y) — яркость 0…255 в точках плоскости (мм); rvec, tvec — поза плоскости относительно камеры
    (как в cv2.projectPoints: X_камеры = R·X + t, мм). Для каждого пикселя луч обратно пускается до
    плоскости; fine × fine лучей на пиксель усредняются — края получаются плавными, как у матрицы камеры.
    """
    w, h = CAM_SIZE
    step = (np.arange(fine) + 0.5) / fine - 0.5              # смещения лучей внутри пикселя
    u = (np.arange(w)[:, None] + step).ravel()
    v = (np.arange(h)[:, None] + step).ravel()
    uu, vv = np.meshgrid(u, v)
    points = np.stack([uu.ravel(), vv.ravel()], axis=1)[:, None, :]
    rays = cv2.undistortPointsIter(points, CAM_K, CAM_DIST, None, None,
                                   (cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, 40, 1e-9))[:, 0, :]
    R, t = cv2.Rodrigues(np.float64(rvec))[0], np.float64(tvec)
    H_plane = np.linalg.inv(np.column_stack([R[:, 0], R[:, 1], t]))      # луч -> точка плоскости Z = 0
    q = np.column_stack([rays, np.ones(len(rays))]) @ H_plane.T
    gray = plane(q[:, 0] / q[:, 2], q[:, 1] / q[:, 2]).reshape(h, fine, w, fine).mean(axis=(1, 3))
    return np.clip(gray + rng.normal(0, noise, gray.shape), 0, 255).round().astype(np.uint8)


def board_plane(X, Y):
    """Шахматная доска 10 × 7 клеток (9 × 6 внутренних углов); угол (0, 0) — первый внутренний."""
    inside = (X > -SQUARE) & (X < 9 * SQUARE) & (Y > -SQUARE) & (Y < 6 * SQUARE)
    dark = (np.floor(X / SQUARE) + np.floor(Y / SQUARE)) % 2 == 0
    return np.where(inside & dark, 35.0, 215.0)


# Шесть поз доски: повороты вокруг осей (рад) и сдвиг (мм) — доска наклонена в разные стороны
# и побывала в разных местах кадра, иначе калибровка неточна.
BOARD_POSES = [((0.0, 0.0, 0.0), (-41, -24, 150)), ((0.45, 0.0, 0.05), (-45, -25, 165)),
               ((-0.4, 0.1, -0.05), (-35, -28, 170)), ((0.05, 0.45, 0.1), (-38, -30, 165)),
               ((-0.1, -0.45, 0.0), (-45, -22, 170)), ((0.3, -0.3, 0.3), (-28, -38, 185))]


def make_calib(rng):
    """Шесть снимков калибровочной доски одной картинкой: 3 в ряд, 2 ряда, каждый 640 × 480."""
    views = [shoot(board_plane, r, t, rng) for r, t in BOARD_POSES]
    return np.vstack([np.hstack(views[:3]), np.hstack(views[3:])])


# Деталь на part.png (мм): пластина с двумя отверстиями и четыре метки ArUco 8 × 8 мм с номерами 0…3.
MARKER = 8.0
MARKER_AT = [(0, 0), (72, 0), (72, 47), (0, 47)]              # левый верхний угол каждой метки
PLATE = (15.0, 12.5, 50.0, 30.0)                              # x, y, ширина, высота
HOLES = [(30.0, 27.5, 10.0), (52.0, 27.5, 6.2)]               # x, y, диаметр (второе по чертежу 6.0)


def part_plane(X, Y):
    """Приспособление: светлая подложка, метки по углам, тёмная пластина с отверстиями."""
    gray = np.full(X.shape, 205.0)
    x, y, w, h = PLATE
    gray[(X >= x) & (X <= x + w) & (Y >= y) & (Y <= y + h)] = 60.0
    for hx, hy, d in HOLES:
        gray[(X - hx) ** 2 + (Y - hy) ** 2 <= (d / 2) ** 2] = 205.0
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    for number, (mx, my) in enumerate(MARKER_AT):
        cells = cv2.aruco.generateImageMarker(dictionary, number, 6)     # 6 × 6 клеток вместе с рамкой
        i, j = np.floor((Y - my) / MARKER * 6).astype(int), np.floor((X - mx) / MARKER * 6).astype(int)
        inside = (i >= 0) & (i < 6) & (j >= 0) & (j < 6)
        gray[inside] = np.where(cells[i[inside], j[inside]] > 0, 205.0, 25.0)
    return gray


def make_part(rng):
    """Снимок детали с метками: камера слегка наклонена, поэтому прямоугольник виден трапецией."""
    return shoot(part_plane, (0.16, -0.12, 0.06), (-41, -28, 122), rng)


# Детали на plates.png: сдвиг (пикселей) и вид дефекта; первая — эталон.
PLATE_TILE = 200
PLATES = [((0, 0), None), ((3, -2), None), ((-4, 3), "scratch"), ((2, 4), "missing hole"),
          ((-3, -3), "stain"), ((4, 2), "chip")]


def make_plates(rng):
    """Шесть фланцев сеткой 3 × 2, клетка 200 × 200: эталон, годная деталь и четыре с дефектами."""
    tiles = []
    for (dx, dy), defect in PLATES:
        big = 4                                              # рисуем вчетверо крупнее и уменьшаем: плавные края
        img = np.full((PLATE_TILE * big, PLATE_TILE * big), 45, np.uint8)
        c = (PLATE_TILE // 2 + dx) * big, (PLATE_TILE // 2 + dy) * big
        cv2.circle(img, c, 72 * big, 165, -1)
        cv2.circle(img, c, 22 * big, 45, -1)
        for k in range(6):
            a = np.pi / 3 * k
            if defect == "missing hole" and k == 4:
                continue
            cv2.circle(img, (int(c[0] + 50 * big * np.cos(a)), int(c[1] + 50 * big * np.sin(a))), 7 * big, 45, -1)
        if defect == "scratch":
            cv2.line(img, (c[0] - 34 * big, c[1] - 52 * big), (c[0] + 12 * big, c[1] - 34 * big), 215, big * 3 // 2)
        elif defect == "stain":
            cv2.ellipse(img, (c[0] - 34 * big, c[1] + 8 * big), (9 * big, 6 * big), 20, 0, 360, 128, -1)
        elif defect == "chip":
            cv2.circle(img, (c[0] + 70 * big, c[1] - 14 * big), 8 * big, 45, -1)
        small = cv2.resize(img, (PLATE_TILE, PLATE_TILE), interpolation=cv2.INTER_AREA).astype(np.float64)
        light = np.linspace(1.03, 0.97, PLATE_TILE)[None, :]  # свет почти ровный
        tiles.append(np.clip(small * light + rng.normal(0, 3, small.shape), 0, 255).round().astype(np.uint8))
    return np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:])])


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
    # часть 19 — серые снимки виртуальной камеры (calib и part) и детали для поиска дефектов
    for name, image in (("calib.png", make_calib(np.random.default_rng(2030))),
                        ("part.png", make_part(np.random.default_rng(2031))),
                        ("plates.png", make_plates(np.random.default_rng(2032)))):
        cv2.imwrite(str(OUT / name), image)
        print(name, image.shape, int(image.sum()))


if __name__ == "__main__":
    main()
