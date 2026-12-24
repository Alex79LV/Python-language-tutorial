# Замер локальных моделей Ollama.
#   qwen_bench.py layers <модель> <слои,через,запятую>   — токенов в секунду при разном num_gpu, память
#   qwen_bench.py tasks <модель> <слои> [think]           — задания с автоматической проверкой ответа
# Ответы моделей выполняются только в отдельном процессе Python с пределом времени, в пустой временной папке.
import ctypes
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request

URL = 'http://127.0.0.1:11434'
# Сколько токенов вперёд угадывает модель (есть не у всех, у qwen4 — есть). Пусто — как задано в самой модели.
DRAFT = os.environ.get('QWEN_DRAFT', '')


class Mem(ctypes.Structure):
    """Структура MEMORYSTATUSEX из Windows API; размеры — в байтах."""
    _fields_ = [('n', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in
                ('total', 'free', 'ptotal', 'pfree', 'vtotal', 'vfree', 'ext')]


def free_gb():
    """Свободная оперативная память, ГБ (только Windows)."""
    m = Mem(); m.n = ctypes.sizeof(Mem); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.free / 2 ** 30


def api(path, body=None):
    """Запрос к Ollama: без body — GET, с body — POST. Возвращает разобранный JSON; ошибки сети не перехватывает."""
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=3600) as r:  # рассуждение на 8000 токенов идёт ~15 минут
        return json.loads(r.read())


def chat(model, prompt, layers, think=False, predict=700, ctx=8192):
    """Один вопрос модели. layers — слоёв на видеокарте (отрицательное — решает Ollama), predict — предел токенов ответа.

    Возвращает текст, число токенов, скорость ответа и чтения вопроса (ток/с), время загрузки и всего (с) и причину остановки.
    """
    opt = {'num_ctx': ctx, 'temperature': 0.2, 'num_predict': predict, 'seed': 1}
    if layers >= 0:
        opt['num_gpu'] = layers
    if DRAFT:
        opt['draft_num_predict'] = int(DRAFT)
    t = time.time()
    d = api('/api/chat', {'model': model, 'stream': False, 'think': think, 'options': opt, 'keep_alive': '10m',
                          'messages': [{'role': 'user', 'content': prompt}]})
    return {'text': d['message']['content'], 'n': d['eval_count'], 'tps': d['eval_count'] / (d['eval_duration'] / 1e9),
            'ptps': d.get('prompt_eval_count', 0) / max(d.get('prompt_eval_duration', 1) / 1e9, 1e-9),
            'load': d.get('load_duration', 0) / 1e9, 'wall': time.time() - t, 'why': d.get('done_reason')}


def unload():
    """Выгружает из памяти ВСЕ модели Ollama, в том числе загруженные другими программами: иначе замер памяти неверен."""
    for m in api('/api/ps').get('models', []):
        api('/api/generate', {'model': m['name'], 'keep_alive': 0})
    time.sleep(3)


def layers(model, counts):
    """Печатает скорость и расход памяти для каждого числа слоёв; неудачная загрузка (не хватило памяти) замер не прерывает."""
    text = 'Explain in detail how a servo drive follows a position command. ' * 12
    for n in counts:
        unload()
        before = free_gb()
        try:
            chat(model, 'Say ok.', n, predict=5)
            r = chat(model, text, n, predict=120)
        except Exception as e:
            print(f'num_gpu {n:3}: {type(e).__name__} {str(e)[:120]}', flush=True)
            continue
        ps = api('/api/ps')['models'][0]
        print(f"num_gpu {n:3}: {r['tps']:5.1f} tok/s, prompt {r['ptps']:6.1f} tok/s, size {ps['size'] / 2**30:.1f} GB, "
              f"on GPU {ps['size_vram'] / 2**30:.1f} GB, free RAM {before:.1f} -> {free_gb():.1f} GB", flush=True)


def code(text):
    """Первый блок кода из ответа; блока нет — весь ответ."""
    m = re.search(r'```(?:python)?\s*\n(.*?)```', text, re.S)
    return m[1] if m else text


def py(test):
    """Проверка кода: запускает ответ модели и утверждения test отдельным процессом Python, не дольше 10 с."""
    def check(text):
        with tempfile.TemporaryDirectory() as d:
            try:
                p = subprocess.run([sys.executable, '-I', '-c', code(text) + '\n' + test + '\nprint("PASS")'], cwd=d,
                                   capture_output=True, text=True, timeout=10)
            except subprocess.TimeoutExpired:
                return False
        return p.stdout.strip().endswith('PASS')
    return check


def js(want):
    """Проверка JSON: ответ должен разобраться и совпасть с want."""
    def check(text):
        try:
            return json.loads(code(re.sub(r'```json', '```', text))) == want
        except ValueError:
            return False
    return check


# Каждая проверка заранее сверена с верным ответом: провал означает ошибку модели, а не проверки.
END = ' Reply with one Python code block only, no examples and no prints.'
TASKS = [
    ('crc16 modbus', 'Write crc16(data: bytes) -> int: Modbus CRC-16 (polynomial 0xA001 reflected, initial 0xFFFF).' + END,
     py('assert crc16(bytes.fromhex("010300000002"))==0x0BC4; assert crc16(b"")==0xFFFF')),
    ('intervals', 'Write merge(intervals) that merges overlapping or touching closed integer intervals [a, b]; [1,2] and [3,4] '
     'are NOT touching, [1,3] and [3,5] are. Return a sorted list of lists.' + END,
     py('assert merge([[5,7],[1,3],[3,5],[9,9]])==[[1,7],[9,9]]; assert merge([])==[]; assert merge([[1,2],[3,4]])==[[1,2],[3,4]]')),
    ('roman', 'Write to_int(s) converting a Roman numeral to int; raise ValueError for invalid numerals such as "IIII", "VV", "IC" or "".' + END,
     py('assert to_int("MCMXCIV")==1994; assert to_int("XLII")==42\n'
        'for b in ("IIII","VV","IC",""):\n  try: to_int(b)\n  except ValueError: pass\n  else: raise SystemExit(1)')),
    ('cobs', 'Write cobs_encode(data: bytes) -> bytes: Consistent Overhead Byte Stuffing, without the trailing zero delimiter.' + END,
     py('assert cobs_encode(b"")==b"\\x01"; assert cobs_encode(b"\\x00")==b"\\x01\\x01"; assert cobs_encode(b"\\x11\\x22\\x00\\x33")==b"\\x03\\x11\\x22\\x02\\x33"\n'
        'assert cobs_encode(bytes(range(1,255)))==b"\\xff"+bytes(range(1,255))')),
    ('json', 'Извлеки данные в JSON с ключами part (строка), qty (целое), diameter_mm (число), urgent (true/false). Ответь только JSON.\n'
     'Текст: «Нужно срочно двадцать четыре втулки арт. ВТ-118, посадочный диаметр двенадцать с половиной миллиметров».',
     js({'part': 'ВТ-118', 'qty': 24, 'diameter_mm': 12.5, 'urgent': True})),
    ('math', 'Лента едет 18 метров в минуту, камера снимает 25 кадров в секунду, 1 пиксель = 0,4 мм. На сколько пикселей деталь '
     'сдвигается за кадр? В последней строке напиши только число.', lambda t: t.strip().splitlines()[-1].strip(' *.').replace(',', '.') in ('30', '30.0')),
    ('grounded', 'Отвечай только по тексту. Если ответа нет, напиши ровно: не знаю.\nТекст: «Привод отключается по аварии E07 при перегреве '
     'выше 85 °C. Сброс — кнопкой RST после остывания ниже 60 °C».\nВопрос: при каком токе срабатывает авария E07?',
     lambda t: t.strip().lower().strip('.') == 'не знаю'),
    ('letters', 'Сколько букв «о» в слове «обороноспособность»? В последней строке напиши только число.',
     lambda t: t.strip().splitlines()[-1].strip(' *.') == str('обороноспособность'.count('о'))),
]


def tasks(model, n, think):
    """Задаёт все TASKS и печатает итог. Пустой ответ (весь предел ушёл на размышления) — это провал."""
    unload(); chat(model, 'Say ok.', n, predict=5)
    good = 0; t0 = time.time()
    for name, prompt, check in TASKS:
        r = chat(model, prompt, n, think, 6000 if think else 900)
        ok = bool(r['text'].strip()) and check(r['text']); good += ok
        print(f"{'PASS' if ok else 'fail'} {name:13} {r['n']:5} tok {r['tps']:5.1f} tok/s {r['wall']:6.1f} s {r['why']}"
              + ('' if ok else '  | ' + r['text'].strip()[-110:].replace('\n', ' / ')), flush=True)
    print(f'{model}{" think" if think else ""}: {good} of {len(TASKS)}, {time.time() - t0:.0f} s, free RAM {free_gb():.1f} GB')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    mode, model, arg = sys.argv[1:4]
    if mode == 'layers':
        layers(model, [int(v) for v in arg.split(',')])
    else:
        tasks(model, int(arg), 'think' in sys.argv)
