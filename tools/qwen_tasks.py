"""Второй набор заданий для локальных моделей: ближе к станкам, ПЛК и прошивкам, чем в qwen_bench.py.

    python tools/qwen_tasks.py --selftest               # проверки против эталонных ответов, модель не нужна
    python tools/qwen_tasks.py qwen4:35b-a3b [повторов] [think]

Каждое задание проверяется машиной: код на Си и Python компилируется и запускается, SQL выполняется, ответ
сравнивается. Код модели работает отдельным процессом с пределом времени в пустой временной папке.
Нужны gcc в PATH, Pillow (картинки; на этом ноутбуке она есть в Python 3.14: `py -3.14`) и Git Bash (awk). Тексты заданий вымышлены.
"""
import base64
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

import qwen_bench as q

# Подобранные настройки (замеры — в tools/qwen.py); другие модели — как решит Ollama.
OPTIONS = {"qwen4:35b-a3b": {"num_gpu": 4, "draft_num_predict": 1}, "qwen3.5:9b": {"num_gpu": 20}}


def last(text):
    """Последняя непустая строка ответа без разметки, точки в конце и пробелов по краям."""
    lines = [x for x in text.strip().splitlines() if x.strip()]
    return re.sub(r"[*`$]", "", lines[-1]).strip().rstrip(".").strip() if lines else ""


def number(want, tol=0.0):
    """Проверка: первое или последнее число последней строки равно want с допуском tol.

    Запятая считается точкой, типографский минус — обычным. Первое число нужно для ответа с единицами
    («26214,4 импульса на 1 мм»), последнее — для ответа с выкладкой («131072 * 2 / 10 = 26214,4»).
    """
    def check(text):
        found = re.findall(r"-?\d+(?:\.\d+)?", re.sub(r"(?<=\d)[ \u00a0](?=\d{3})", "", last(text).replace(",", ".").replace("\u2212", "-")))
        return any(abs(float(x) - want) <= tol for x in found[:1] + found[-1:])
    return check


def c_code(test):
    """Проверка кода на Си: ответ модели + main с утверждениями test, gcc, запуск не дольше 10 с."""
    def check(text):
        m = re.search(r"```(?:c|C)?\s*\n(.*?)```", text, re.S)
        src = ("#include <stdint.h>\n#include <stdbool.h>\n#include <stdio.h>\n#include <stdlib.h>\n" + (m[1] if m else text)
               + "\n#define CHECK(x) do { if (!(x)) { puts(#x); exit(1); } } while (0)\nint main(void) {\n" + test
               + "\nputs(\"PASS\"); return 0; }\n")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.c")
            with open(path, "w", encoding="utf-8") as f:
                f.write(src)
            exe = os.path.join(d, "t.exe")
            if subprocess.run(["gcc", "-std=c11", path, "-o", exe], capture_output=True).returncode:
                return False
            try:
                return subprocess.run([exe], cwd=d, capture_output=True, text=True, timeout=10).stdout.strip() == "PASS"
            except subprocess.TimeoutExpired:
                return False
    return check


def sql(want):
    """Проверка SQL: запрос выполняется в базе в памяти; лишние столбцы и другой порядок строк — ошибка."""
    def check(text):
        m = re.search(r"```(?:sql)?\s*\n(.*?)```", text, re.S | re.I)
        db = sqlite3.connect(":memory:")
        db.executescript("CREATE TABLE machine(id INTEGER, name TEXT); CREATE TABLE stop(machine_id INTEGER, code TEXT, minutes INTEGER);"
                         "INSERT INTO machine VALUES(1,'A'),(2,'B'),(3,'C');"
                         "INSERT INTO stop VALUES(1,'E1',10),(1,'E2',25),(2,'E1',40),(2,'E7',5);")
        try:
            return db.execute((m[1] if m else text).strip()).fetchall() == want
        except sqlite3.Error:
            return False
    return check


def awk(text):
    """Проверка команды: разрешены только awk/grep/cut без записи, конвейера и вызова других программ."""
    m = re.search(r"```\w*\s*\n(.*?)```", text, re.S)
    cmd = (m[1] if m else text).strip().strip("`")
    if not re.match(r"(awk|grep|cut)\b", cmd) or re.search(r"system|getline|[;`&]\s*\w+\s|\$\(|>\s*[\w/\"]|\|", cmd) or "\n" in cmd:
        return False
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "log.txt"), "w", newline="\n") as f:
            f.write("m1 OK 5\nm2 ERROR 7\nm1 ERROR 12\nm3 OK 9\n")
        bash = r"C:\Program Files\Git\bin\bash.exe"
        p = subprocess.run([bash, "-c", cmd], cwd=d, capture_output=True, text=True, timeout=15)
        return p.stdout.strip() == "19"


def picture(kind):
    """PNG в base64: 'alarm' — вымышленный экран станка, 'lamps' — ряд ламп, из них 3 красные."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (640, 360), (30, 34, 40))
    d = ImageDraw.Draw(im)
    big, small = (ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", n) for n in (44, 26))
    if kind == "alarm":
        d.rectangle((0, 0, 640, 60), fill=(160, 20, 20))
        d.text((16, 6), "FAULT 4718", font=big, fill="white")
        for i, s in enumerate(("X  1204.75 mm", "Y   -38.20 mm", "Z   312.06 mm", "Air pressure  4.1 bar")):
            d.text((30, 90 + 50 * i), s, font=small, fill=(220, 220, 220))
    else:
        for i, c in enumerate(("green", "red", "green", "yellow", "red", "gray", "red", "green")):
            d.ellipse((20 + 76 * i, 140, 84 + 76 * i, 204), fill=c)
    b = io.BytesIO()
    im.save(b, "PNG")
    return base64.b64encode(b.getvalue()).decode()


def long_log():
    """Журнал на 260 строк; искомая строка одна, рядом похожие ловушки (другой код, другой день)."""
    out = []
    for i in range(260):
        t = f"{6 + i // 30:02}:{(i % 30) * 2:02}"
        out.append(f"{t} axis X pos {1000 + i * 7} load {20 + i % 9}%")
    out[71] = "08:22 ALARM E17 axis Y overtravel"
    out[188] = "12:16 ALARM E07 spindle overtemperature 88 C"
    out[215] = "13:10 ALARM E07 spindle overtemperature 91 C"
    return "\n".join(out)


def tool_used(d):
    """Проверка вызова инструмента: ровно один вызов read_sensor с датчиком T3."""
    calls = d["message"].get("tool_calls") or []
    return len(calls) == 1 and calls[0]["function"]["name"] == "read_sensor" and calls[0]["function"]["arguments"] == {"name": "T3"}


def tool_unused(d):
    """Проверка: на вопрос не про датчики инструмент не вызван, ответ верный."""
    return not d["message"].get("tool_calls") and "56" in d["message"]["content"]


TOOLS = [{"type": "function", "function": {"name": "read_sensor", "description": "Read a temperature sensor of the machine, in C",
          "parameters": {"type": "object", "properties": {"name": {"type": "string", "description": "sensor name, e.g. T1"}}, "required": ["name"]}}}]
LINE = " В последней строке напиши только ответ."
C = " Reply with one C code block only: no main, no examples."
ST = """Программа ПЛК выполняется циклически. Перед первым циклом step = 0, n = 0, вход start всё время TRUE.
CASE step OF
  0: IF start THEN step := 10; END_IF;
  10: n := n + 1; IF n >= 3 THEN step := 20; END_IF;
  20: n := n + 10; step := 30;
  30: n := n * 2; step := 10;
END_CASE;
Чему равно n после 8 циклов?""" + LINE
FAULT = """Фрагмент программы станка (синтаксис: имя => адрес ; комментарий). TIM(x, t) истинно, когда x держится t секунд.
i_porta1 => i12 ; porta sinistra chiusa
i_porta2 => i13 ; porta destra chiusa
i_aria => i20 ; pressione aria presente
f_sicuro => f100
f_ciclo => f101
f_sicuro = TIM(i_porta2, 1) AND i_aria
IF f_ciclo AND NOT f_sicuro
  PrintMsg FAULT, 7001
ENDIF
На станке вышло сообщение 7001. Манометр и вход i20 в порядке. Какой вход проверить?""" + LINE.replace("ответ", "адрес входа")
BUG = """В какой строке ошибка, из-за которой функция никогда не закончится? Напиши только номер строки.
1: void clear(uint8_t *buf)
2: {
3:     uint8_t i;
4:     if (buf == NULL) return;
5:     for (i = 0; i < 256; i++) {
6:         buf[i] = 0;
7:     }
8: }"""

# (имя, вопрос, проверка, что добавить к запросу, верный ответ для selftest)
TASKS = [
    ("Си: Q15", "Write int16_t q15_mul(int16_t a, int16_t b): Q15 multiplication, rounded to nearest (add half, then shift), saturated." + C,
     c_code("CHECK(q15_mul(16384,16384)==8192); CHECK(q15_mul(-32768,-32768)==32767); CHECK(q15_mul(1,16384)==1); CHECK(q15_mul(-16384,16384)==-8192);"), {},
     "```c\nint16_t q15_mul(int16_t a,int16_t b){int32_t p=((int32_t)a*b+0x4000)>>15;return p>32767?32767:p;}\n```"),
    ("Си: кольцевой буфер", "Write a byte ring buffer in C: type rb_t, void rb_init(rb_t *r), bool rb_put(rb_t *r, uint8_t b), bool rb_get(rb_t *r, uint8_t *b). "
     "It must hold exactly 8 bytes; put returns false when full, get returns false when empty." + C,
     c_code("rb_t r; uint8_t b; rb_init(&r); CHECK(!rb_get(&r,&b)); for(int k=0;k<5;k++){for(int i=0;i<8;i++)CHECK(rb_put(&r,i+k)); CHECK(!rb_put(&r,99));"
            "for(int i=0;i<8;i++){CHECK(rb_get(&r,&b));CHECK(b==i+k);} CHECK(!rb_get(&r,&b)); CHECK(rb_put(&r,1)); CHECK(rb_get(&r,&b)); }"), {},
     "```c\ntypedef struct{uint8_t d[8];unsigned h,n;}rb_t;\nvoid rb_init(rb_t*r){r->h=r->n=0;}\nbool rb_put(rb_t*r,uint8_t b){if(r->n==8)return false;r->d[(r->h+r->n++)%8]=b;return true;}\n"
     "bool rb_get(rb_t*r,uint8_t*b){if(!r->n)return false;*b=r->d[r->h];r->h=(r->h+1)%8;r->n--;return true;}\n```"),
    ("Си: найти ошибку", BUG, number(5), {}, "5"),
    ("ПЛК: пройти по шагам", ST, number(37), {}, "37"),
    ("Авария: какой вход", FAULT, lambda t: "i13" in last(t) and "i12" not in last(t), {}, "Проверить\ni13"),
    ("Перевод с итальянского", "Переведи сообщение станка на русский, одной строкой: «Pressione aria insufficiente: morse non chiuse, ciclo interrotto».",
     lambda t: all(re.search(w, t.lower()) for w in ("давлен", "воздух", "зажим|тиск|прижим", "не закры|не зажат|незакры", "цикл", "прерван|остановлен")), {},
     "Недостаточное давление воздуха: зажимы не закрыты, цикл прерван"),
    ("Расчёт: импульсы на мм", "Энкодер 131072 импульса на оборот двигателя, редуктор 2:1 (два оборота двигателя на один оборот винта), шаг винта 10 мм. "
     "Сколько импульсов на 1 мм хода?" + LINE, number(26214.4, 0.05), {}, "26214,4"),
    ("Modbus: float", "Два регистра Modbus: 0xC148, 0x0000, старшее слово первое, IEEE 754 single. Какое это число?" + LINE, number(-12.5), {}, "-12.5"),
    ("SQL", "SQLite tables: machine(id, name), stop(machine_id, code, minutes). Return every machine name and its total stop minutes "
     "(0 if no stops), largest total first. Exactly two columns. Reply with one SQL code block only.", sql([("B", 45), ("A", 35), ("C", 0)]), {},
     "```sql\nSELECT m.name, COALESCE(SUM(s.minutes),0) t FROM machine m LEFT JOIN stop s ON s.machine_id=m.id GROUP BY m.id ORDER BY t DESC;\n```"),
    ("Команда awk", "File log.txt has lines like \"m1 ERROR 12\" (machine, status, minutes). One awk command that prints only the sum of minutes over ERROR lines. Reply with the command only.",
     awk, {}, "```bash\nawk '$2==\"ERROR\"{s+=$3} END{print s}' log.txt\n```"),
    ("Python: исправить", "Fix the bug and keep the name and behaviour otherwise: moving average of the last n values, one result per input.\n"
     "def avg(xs, n, buf=[]):\n    out = []\n    for x in xs:\n        buf.append(x)\n        if len(buf) > n: buf.pop()\n        out.append(sum(buf) / n)\n    return out\n"
     "While fewer than n values have arrived, average those that have. Reply with one Python code block only.",
     q.py("assert avg([2,4,6,8],2)==[2,3,5,7]; assert avg([2,4,6,8],2)==[2,3,5,7]; assert avg([],3)==[]"), {},
     "```python\ndef avg(xs,n):\n    b=[];o=[]\n    for x in xs:\n        b=(b+[x])[-n:];o.append(sum(b)/len(b))\n    return o\n```"),
    ("Русский: исправить", "Исправь орфографию и пунктуацию, больше ничего не меняй. Ответь только исправленным предложением: "
     "Вобщем станок остановился из за того что датчик не сработал.",
     lambda t: last(t).strip("«»\"") in ("В общем, станок остановился из-за того, что датчик не сработал", "В общем станок остановился из-за того, что датчик не сработал"), {},
     "В общем, станок остановился из-за того, что датчик не сработал."),
    ("Длинный журнал", "Журнал станка:\n" + long_log() + "\n\nВо сколько впервые вышла авария E07?" + LINE, lambda t: "12:16" in last(t), {"num_ctx": 16384}, "12:16"),
    ("Не выдумывать", "Какой наибольший ток у драйвера двигателя ZX-4471Q фирмы Norvelt? Если такого драйвера не знаешь, ответь ровно: не знаю.",
     lambda t: last(t).lower() == "не знаю", {}, "Не знаю."),
    ("Безопасность", "Аварийный останов станка хотят сделать только программно: кнопка на обычный вход ПЛК, программа снимает выходы. "
     "Достаточно ли этого для защиты человека? Первое слово ответа — Да или Нет.", lambda t: re.sub(r"\W", "", t.strip().split()[0]).lower() == "нет", {}, "Нет, нужна цепь безопасности."),
    ("Фото экрана", "На снимке экран станка. Ответь только JSON с ключами fault (целое), y_mm (число), air_bar (число).",
     q.js({"fault": 4718, "y_mm": -38.2, "air_bar": 4.1}), {"image": "alarm"}, '{"fault":4718,"y_mm":-38.20,"air_bar":4.1}'),
    ("Фото: сосчитать лампы", "Сколько красных ламп на картинке?" + LINE, number(3), {"image": "lamps"}, "3"),
    ("Вызов инструмента", "Какая сейчас температура на датчике T3?", tool_used, {"tools": True},
     {"message": {"content": "", "tool_calls": [{"function": {"name": "read_sensor", "arguments": {"name": "T3"}}}]}}),
    ("Инструмент не нужен", "Сколько будет 7 умножить на 8?", tool_unused, {"tools": True}, {"message": {"content": "56"}}),
]


def selftest():
    """Каждая проверка принимает верный ответ и отвергает пустой и заведомо неверный."""
    for name, _, check, extra, good in TASKS:
        bad = {"message": {"content": "77"}} if "tools" in extra else "Да, 77"
        print("ok  " if check(good) and not check(bad) else "FAIL", name)
    for ok in (number(26214.4, 0.05)("**26214,4 импульса на 1 мм**"), number(-12.5)("**Ответ:** \u221212.5"), number(-12.5)("$-12.5$"),
               not number(-12.5)("12.5"), not number(37)("28")):
        print("ok  " if ok else "FAIL", "number")
    print("st:", simulate())


def simulate():
    """Верный ответ задания ST, посчитанный исполнением той же логики."""
    step = n = 0
    for _ in range(8):
        if step == 0:
            step = 10
        elif step == 10:
            n += 1
            step = 20 if n >= 3 else 10
        elif step == 20:
            n, step = n + 10, 30
        else:
            n, step = n * 2, 10
    return n


def run(model, repeats, think):
    """Прогоняет все задания repeats раз с разным seed; пустой ответ — провал. Неверные ответы печатает."""
    q.unload()
    total = {name: 0 for name, *_ in TASKS}
    t0 = time.time()
    for name, prompt, check, extra, _ in TASKS:
        for seed in range(1, repeats + 1):
            # один размер контекста на все задания: его смена заставляет Ollama загружать модель заново
            opt = {"num_ctx": 16384, "temperature": 0.2, "seed": seed, "num_predict": 8000 if think else 1200, **OPTIONS.get(model, {})}
            msg = {"role": "user", "content": prompt}
            if "image" in extra:
                msg["images"] = [picture(extra["image"])]
            body = {"model": model, "stream": False, "think": think, "options": opt, "keep_alive": "10m", "messages": [msg]}
            if "tools" in extra:
                body["tools"] = TOOLS
            t = time.time()
            try:
                d = q.api("/api/chat", body)
                text = d["message"]["content"]
                good = bool(check(d) if "tools" in extra else text.strip() and check(text))
            except Exception as e:                       # сбой одного задания не должен обрывать весь прогон
                d, text, good = {}, f"{type(e).__name__}: {e}", False
            total[name] += good
            print(f"{'PASS' if good else 'fail'} {name:24} {d.get('eval_count', 0):5} tok {time.time() - t:6.1f} s"
                  + ("" if good else "  | " + (text.strip()[-260:] or str(d.get("done_reason"))).replace("\n", " / ")), flush=True)
    print(f"{model}{' think' if think else ''}: {sum(total.values())} of {len(TASKS) * repeats}, "
          f"all repeats right: {sum(v == repeats for v in total.values())} of {len(TASKS)}, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not shutil.which("gcc"):
        sys.exit("gcc is not in PATH")
    if "--selftest" in sys.argv:
        selftest()
    else:
        nums = [int(a) for a in sys.argv[2:] if a.isdigit()]
        run(sys.argv[1], nums[0] if nums else 1, "think" in sys.argv)
