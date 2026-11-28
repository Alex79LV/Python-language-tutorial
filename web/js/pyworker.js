/* Web Worker с Pyodide: выполняет программы учеников в браузере.

   Почему отдельный поток: программа на Python выполняется синхронно, и бесконечный цикл
   в основном потоке подвесил бы страницу. Воркер можно просто уничтожить (worker.terminate())
   по таймауту — это делает web/js/engine.js и создаёт новый воркер.

   Протокол сообщений:
     воркер → страница: {type: 'ready', version}            Pyodide загружен, version — sys.version;
                        {type: 'failed', error}             Pyodide не загрузился;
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

def pytut_run(code, stdin, args_json, files_json):
    """Выполняет одну программу; возвращает JSON {ok, stdout, stderr, exitCode, files}."""
    args, files = json.loads(args_json), json.loads(files_json)
    # Каждая программа получает пустую папку — как временная папка у сервера.
    shutil.rmtree(_WORK, ignore_errors=True)
    os.makedirs(_WORK)
    os.chdir(_WORK)
    for name, text in files.items():
        with open(name, 'wb') as f:
            f.write(str(text).encode('utf-8'))
    # main.py нужен на диске: из него traceback берёт строки кода (linecache), как у CPython.
    with open('main.py', 'w', encoding='utf-8', newline='\n') as f:
        f.write(code)
    # Модули, которые прошлая программа импортировала из своей папки, забываем.
    for mod_name, mod in list(sys.modules.items()):
        if str(getattr(mod, '__file__', '') or '').startswith(_WORK):
            del sys.modules[mod_name]
    if not sys.path or sys.path[0] != _WORK:
        sys.path.insert(0, _WORK)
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
        if name in files and data == str(files[name]).encode('utf-8'):
            continue
        changed[name] = base64.b64encode(data[:_LIMIT]).decode('ascii')
    os.chdir('/home/pyodide')
    return json.dumps({'ok': True, 'stdout': out.text(), 'stderr': err.text(),
                       'exitCode': exit_code & 0xFF if exit_code >= 0 else 1, 'files': changed})
`;

let runFn = null;          // Python-функция pytut_run после загрузки

const ready = (async () => {
  try {
    const py = await loadPyodide({ indexURL: new URL('../vendor/pyodide/', import.meta.url).href });
    const runner = await (await fetch(new URL('../py/runner.py', import.meta.url), { cache: 'no-store' })).text();
    // Запускатель и обвязка живут в своём словаре, а не в __main__ Pyodide.
    const ns = py.globals.get('dict')();
    py.runPython(runner + '\n' + GLUE, { globals: ns });
    runFn = ns.get('pytut_run');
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
  const t0 = performance.now();
  let result;
  try {
    result = JSON.parse(runFn(msg.code, msg.stdin || '', JSON.stringify(msg.args || []), JSON.stringify(msg.files || {})));
  } catch (err) {
    // Сюда попадают только сбои самой обвязки или Pyodide: ошибки программы runner печатает в stderr.
    result = { ok: false, stage: 'setup', error: 'Pyodide failure: ' + String(err && err.message || err) };
  }
  result.timeMs = Math.round(performance.now() - t0);
  postMessage({ type: 'result', id: msg.id, result });
};
