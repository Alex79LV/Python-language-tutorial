/* Web Worker с Pyodide: выполняет программы учеников в браузере.

   Почему отдельный поток: программа на Python выполняется синхронно, и бесконечный цикл
   в основном потоке подвесил бы страницу. Воркер можно просто уничтожить (worker.terminate())
   по таймауту — это делает web/js/engine.js и создаёт новый воркер.

   Протокол сообщений:
     воркер → страница: {type: 'ready', version}            Pyodide загружен, version — sys.version;
                        {type: 'failed', error}             Pyodide не загрузился;
                        {type: 'started', id}               пакеты из import подгружены, программа начала работу
                                                            (с этого момента страница отсчитывает таймаут);
                        {type: 'result', id, result}        ответ на запуск (формат как у /api/run).
     страница → воркер: {type: 'run', id, code, stdin, args, files}.

   Программу выполняет тот же web/py/runner.py, что и сервер (эталонный CPython),
   поэтому имя файла, sys.argv, ввод и traceback совпадают.
   Это модульный воркер: new Worker('js/pyworker.js', {type: 'module'}). */

import { loadPyodide } from '../vendor/pyodide/pyodide.mjs';

/* Python-обвязка вокруг runner.run(): готовит папку программы в виртуальной ФС Pyodide,
   перехватывает вывод, собирает записанные программой файлы. Возвращает JSON-строку.
   Ограничение вывода — как у сервера (MAX_OUTPUT в server.py). */
const GLUE = String.raw`
import base64, io, json, os, shutil, sys

_WORK = '/home/pyodide/work'
_LIMIT = 64 * 1024
_IMAGE_LIMIT = 2 * 1024 * 1024
_IMAGE_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.bmp')
os.environ['MPLBACKEND'] = 'Agg'        # matplotlib без окна: рисунки сохраняет runner.py

class _Capture(io.StringIO):
    """Поток вывода программы с ограничением размера: лишнее отбрасывается, ставится пометка."""
    def __init__(self):
        super().__init__()
        self.size = 0
        self.cut = False
    def write(self, s):
        if self.size < _LIMIT:
            part = s[:_LIMIT - self.size]
            super().write(part)
            self.size += len(part)
            if len(part) < len(s):
                self.cut = True
        else:
            self.cut = True
        return len(s)
    def text(self):
        return self.getvalue() + ('\n…[output truncated]' if self.cut else '')

_DATA = '/home/pyodide/data'     # файлы web/data, скачанные воркером (см. ensureData в JS)

def pytut_run(code, stdin, args_json, files_json, data_json='[]'):
    """Выполняет одну программу; возвращает JSON {ok, stdout, stderr, exitCode, files}.

    data_json — имена файлов из web/data, которые упоминает программа: они уже лежат в _DATA
    и копируются в папку программы, как это делает server.py.
    """
    args, files = json.loads(args_json), json.loads(files_json)
    before = {name: str(text).encode('utf-8') for name, text in files.items()}
    # Каждая программа получает пустую папку — как временная папка у сервера.
    shutil.rmtree(_WORK, ignore_errors=True)
    os.makedirs(_WORK)
    os.chdir(_WORK)
    for name, text in files.items():
        with open(name, 'wb') as f:
            f.write(before[name])
    for name in json.loads(data_json):
        if name not in before:
            with open(os.path.join(_DATA, name), 'rb') as f:
                before[name] = f.read()
            with open(name, 'wb') as f:
                f.write(before[name])
    # main.py нужен на диске: из него traceback берёт строки кода (linecache), как у CPython.
    with open('main.py', 'w', encoding='utf-8', newline='\n') as f:
        f.write(code)
    # Модули, которые прошлая программа импортировала из своей папки, забываем.
    for mod_name, mod in list(sys.modules.items()):
        if str(getattr(mod, '__file__', '') or '').startswith(_WORK):
            del sys.modules[mod_name]
    if not sys.path or sys.path[0] != _WORK:
        sys.path.insert(0, _WORK)
    # Предупреждение печатается один раз на место в коде: модули запоминают это в __warningregistry__.
    # У сервера каждый запуск — новый процесс, поэтому и здесь забываем показанные предупреждения.
    for mod in list(sys.modules.values()):
        registry = getattr(mod, '__warningregistry__', None)
        if isinstance(registry, dict):
            registry.clear()
    saved_main, saved_out, saved_err = sys.modules.get('__main__'), sys.stdout, sys.stderr
    out, err = _Capture(), _Capture()
    sys.stdout, sys.stderr = out, err
    try:
        exit_code = run(code, stdin, args)
    finally:
        sys.stdout, sys.stderr = saved_out, saved_err
        if saved_main is not None:
            sys.modules['__main__'] = saved_main
    changed = {}
    for name in sorted(os.listdir(_WORK)):
        path = os.path.join(_WORK, name)
        if name == 'main.py' or not os.path.isfile(path) or len(changed) >= 20:
            continue
        with open(path, 'rb') as f:
            data = f.read()
        if name in before and data == before[name]:
            continue
        # Картинки (графики, обработанные изображения) — до 2 МБ, как MAX_OUT_IMAGE в server.py.
        limit = _IMAGE_LIMIT if name.lower().endswith(_IMAGE_EXT) else _LIMIT
        changed[name] = base64.b64encode(data[:limit]).decode('ascii')
    os.chdir('/home/pyodide')
    return json.dumps({'ok': True, 'stdout': out.text(), 'stderr': err.text(),
                       'exitCode': exit_code & 0xFF if exit_code >= 0 else 1, 'files': changed})
`;

// Модуль в тексте программы → пакеты Pyodide, которые он импортирует сам и которых нет в import программы.
const HIDDEN_DEPS = [['sklearn', ['pillow']]];

let runFn = null;          // Python-функция pytut_run после загрузки
let py = null;             // сам Pyodide: нужен для подгрузки пакетов (numpy, cv2, sklearn…)
let dataNames = [];        // список файлов web/data (index.json пишет build.py)
const dataLoaded = new Set();   // какие из них уже скачаны в /home/pyodide/data

/* Скачивает файлы web/data, которые упоминает программа code, в файловую систему Pyodide
   (один раз за жизнь воркера) и возвращает их имена для pytut_run. */
async function ensureData(code) {
  const used = dataNames.filter(n => code.includes(n));
  for (const name of used) {
    if (dataLoaded.has(name)) continue;
    const r = await fetch(new URL('../data/' + name, import.meta.url));
    if (!r.ok) continue;
    py.FS.writeFile('/home/pyodide/data/' + name, new Uint8Array(await r.arrayBuffer()));
    dataLoaded.add(name);
  }
  return used.filter(n => dataLoaded.has(n));
}

const ready = (async () => {
  try {
    py = await loadPyodide({ indexURL: new URL('../vendor/pyodide/', import.meta.url).href });
    const runner = await (await fetch(new URL('../py/runner.py', import.meta.url), { cache: 'no-store' })).text();
    // Запускатель и обвязка живут в своём словаре, а не в __main__ Pyodide.
    const ns = py.globals.get('dict')();
    py.runPython(runner + '\n' + GLUE, { globals: ns });
    runFn = ns.get('pytut_run');
    py.FS.mkdirTree('/home/pyodide/data');
    try {
      const r = await fetch(new URL('../data/index.json', import.meta.url), { cache: 'no-store' });
      if (r.ok) dataNames = await r.json();
    } catch (err) { /* нет списка — программы работают без файлов данных */ }
    postMessage({ type: 'ready', version: py.runPython('import sys; sys.version.split()[0]') });
  } catch (e) {
    postMessage({ type: 'failed', error: String(e && e.message || e) });
  }
})();

onmessage = async (e) => {
  const msg = e.data;
  if (msg.type !== 'run') return;
  await ready;
  if (!runFn) {
    postMessage({ type: 'result', id: msg.id, result: { ok: false, stage: 'setup', error: 'Pyodide is not loaded.' } });
    return;
  }
  // Пакеты из import программы (numpy, cv2, sklearn, matplotlib…) подгружаются из web/vendor/pyodide
  // до запуска. Это может занять несколько секунд, поэтому таймаут страница отсчитывает только
  // после сообщения 'started'. Неизвестный пакет не ошибка здесь: программа получит
  // ModuleNotFoundError на своей строке import, как в CPython.
  try {
    await py.loadPackagesFromImports(msg.code, { messageCallback: () => {}, errorCallback: () => {} });
    // Скрытые зависимости: пакет импортирует их сам, внутри своих функций, поэтому по тексту программы
    // их не видно. sklearn.datasets.load_sample_image читает JPEG через Pillow.
    for (const [mod, extra] of HIDDEN_DEPS) {
      if (new RegExp('\\b' + mod + '\\b').test(msg.code)) await py.loadPackage(extra, { messageCallback: () => {}, errorCallback: () => {} });
    }
  } catch (err) { /* см. выше */ }
  let data = [];
  try { data = await ensureData(msg.code); } catch (err) { /* файл не скачался — программа получит FileNotFoundError */ }
  postMessage({ type: 'started', id: msg.id });
  const t0 = performance.now();
  let result;
  try {
    result = JSON.parse(runFn(msg.code, msg.stdin || '', JSON.stringify(msg.args || []), JSON.stringify(msg.files || {}),
      JSON.stringify(data)));
  } catch (err) {
    // Сюда попадают только сбои самой обвязки или Pyodide: ошибки программы runner печатает в stderr.
    result = { ok: false, stage: 'setup', error: 'Pyodide failure: ' + String(err && err.message || err) };
  }
  result.timeMs = Math.round(performance.now() - t0);
  postMessage({ type: 'result', id: msg.id, result });
};
