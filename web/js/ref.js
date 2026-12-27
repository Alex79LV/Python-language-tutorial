/* Справочник (ветки python: NumPy, OpenCV; ml: scikit-learn, PyTorch; linux) — отдельная страница учебника:
     #/ref, #/ref/ml, #/ref/linux  оглавление ветки: разделы по группам и поиск;
     #/ref/<section>         статьи одного раздела (например, #/ref/np-create);
     #/ref/<section>/<entry> тот же раздел, прокрученный к статье (например, #/ref/np-create/arange).
   Данные пишет build.py из content/ref/*.md в window.COURSE_DATA.ref:
     [{id, title, branch, group, track, summary, intro: [блоки], entries: [{id, names, brief, blocks}]}].
   Блоки те же, что в уроках: примеры выполняются в Pyodide или локальным Python (Widgets.Playground).
   Страница перенесена из учебника Си (c-tutorial/web/js/ref.js). Наружу выдаётся объект window.Ref;
   маршрут и контекст ctx (md, mdInline, lessons, lessonNumber, runFor) задаёт app.js. */
'use strict';
(function () {
  const esc = (s) => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const REF = (window.COURSE_DATA && window.COURSE_DATA.ref) || [];
  const LESSONS = (window.COURSE_DATA && window.COURSE_DATA.lessons) || {};

  /* Ветки справочника — вкладки над страницей. id совпадает с полем branch раздела и служит адресом
     оглавления (#/ref/linux); about — строка под заголовком, hint — примеры в поле поиска. */
  const BRANCHES = [
    { id: 'python', title: 'NumPy · OpenCV', hint: 'argsort, findContours, сортировка…',
      about: 'NumPy и OpenCV по темам. Примеры можно менять и запускать. Поиск — по имени (<code>argsort</code>), по теме (<code>контуры</code>) или по действию (<code>сортировка</code>).' },
    { id: 'ml', title: 'scikit-learn · PyTorch', hint: 'train_test_split, cross_entropy, переобучение…',
      about: 'Машинное обучение по темам. Примеры scikit-learn выполняются в браузере, PyTorch — только локальным Python (<code>python server.py</code>). Поиск — по имени (<code>DataLoader</code>) или по делу (<code>порог</code>, <code>выбросы</code>).' },
    { id: 'linux', title: 'Linux', hint: 'grep, journalctl, права, порт…',
      about: 'Команды, службы, сеть, скрипты и порты. Вывод под командами — настоящий, записан в Ubuntu 24.04; в браузере команды не выполняются. Поиск — по команде (<code>rsync</code>) или по делу (<code>права</code>, <code>последовательный порт</code>).' },
  ];

  /* ------------------------------------------------------------ поисковый индекс
     Строится один раз при загрузке. На каждую статью — имена (в нижнем регистре), назначение,
     имя раздела и весь текст статьи без разметки. Текст нужен для поиска по-русски:
     «сортировка» находит np.sort, хотя в имени этого слова нет. */
  const plain = (blocks) => blocks.map(b => b.type === 'md' ? b.text : b.type === 'code' ? b.code : '').join('\n')
    .replace(/[`*_#>|[\]()]/g, ' ').toLowerCase();
  const INDEX = [];
  for (const h of REF) {
    for (const e of h.entries) {
      INDEX.push({
        h, e,
        names: e.names.map(n => n.toLowerCase()),
        head: (h.title + ' ' + h.id).toLowerCase(),
        brief: e.brief.toLowerCase(),
        text: plain(e.blocks),
      });
    }
  }

  /* Оценивает, насколько статья x подходит к запросу. Запрос делится на слова; каждое слово обязано
     найтись хотя бы где-то, иначе 0. Вес: имя целиком 100, начало имени 60, часть имени 30,
     назначение 15, раздел 10, текст статьи 3. Возвращает сумму весов по словам. */
  /* Грубая основа русского слова: без последних трёх букв, но не короче четырёх.
     «сортировка» -> «сортиро», и находится «отсортированном»; латиница не меняется,
     потому что имена функций нужно искать точно. */
  const stem = (w) => /[а-яё]/.test(w) && w.length > 5 ? w.slice(0, Math.max(4, w.length - 3)) : w;

  function score(x, words) {
    let total = 0;
    for (const w of words) {
      let best = 0;
      for (const n of x.names) {
        // np.argsort ищут и как «argsort»: последняя часть имени равноправна полному имени
        const tail = n.slice(n.lastIndexOf('.') + 1);
        if (n === w || tail === w) best = Math.max(best, 100);
        else if (n.startsWith(w) || tail.startsWith(w)) best = Math.max(best, 60);
        else if (n.includes(w)) best = Math.max(best, 30);
      }
      const s = stem(w);
      if (!best && x.brief.includes(s)) best = 15;
      if (!best && x.head.includes(w)) best = 10;
      if (!best && x.text.includes(s)) best = 3;
      if (!best) return 0;
      total += best;
    }
    return total;
  }

  /* Ищет статьи по запросу q (любой регистр, слова через пробел; скобки после имени
     не мешают). Возвращает до limit записей индекса, лучшие первыми; статьи ветки branch — раньше остальных. */
  function search(q, limit = 60, branch = '') {
    const words = q.toLowerCase().replace(/[<>()]/g, ' ').split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    return INDEX.map(x => ({ x, s: score(x, words) })).filter(r => r.s > 0)
      .sort((a, b) => (b.x.h.branch === branch) - (a.x.h.branch === branch) || b.s - a.s || a.x.e.names[0].localeCompare(b.x.e.names[0])).slice(0, limit).map(r => r.x);
  }

  /* ------------------------------------------------------------ имя -> статья
     Для ссылок из уроков: полное имя (np.zeros, cv2.threshold, nn.Linear) -> адрес статьи. Имена scikit-learn
     пишут без модуля, поэтому берутся только узнаваемые: с двумя заглавными (KFold, PCA) или с подчёркиванием
     (train_test_split). Короткие имена (a.reshape, просто reshape, clone) не связываются: в тексте урока
     так может называться что угодно. */
  const DOTTED = /^(np|cv2|torch|torchvision|nn|F|v2|joblib)\.[\w.]+$/;
  const PLAIN = /^([A-Z]\w*[A-Z]\w*|[a-z]+(_[a-z0-9]+)+)$/;
  const linkable = (h, n) => DOTTED.test(n) || (h.branch === 'ml' && PLAIN.test(n));
  const BY_NAME = new Map();
  for (const h of REF) {
    for (const e of h.entries) {
      for (const n of e.names) if (linkable(h, n)) BY_NAME.set(n, `#/ref/${h.id}/${e.id}`);
    }
  }

  /* Команды Linux связываются между собой только внутри статей этой ветки (см. linkify): в уроках о Python
     слова sort или file — не команды. */
  const BY_COMMAND = new Map();
  for (const h of REF) if (h.branch === 'linux') {
    for (const e of h.entries) for (const n of e.names) if (/^[a-z][\w.-]+$/.test(n)) BY_COMMAND.set(n, `#/ref/${h.id}/${e.id}`);
  }

  /* Где имя встречается в уроках: сначала уроки, где оно стоит в тексте (`np.pad` или `np.pad(...)`),
     затем — где только в коде примеров; имя без точки (KFold) в коде считается, только если оно импортировано:
     в уроках бывают свои функции с тем же именем. h — раздел статьи, names — её имена. Возвращает до 8 id уроков. Результат запоминается. */
  const usedCache = new Map();
  function lessonsUsing(h, names) {
    const key = names.join(',');
    if (usedCache.has(key)) return usedCache.get(key);
    const usable = names.filter(n => linkable(h, n));
    const full = usable.map(n => n.replace(/\./g, '\\.'));
    const found = [];
    if (full.length) {
      const inText = new RegExp('`(' + full.join('|') + ')[`(]'), inCode = new RegExp(usable.map(n =>
        n.includes('.') ? '\\b' + n.replace(/\./g, '\\.') + '\\b(?!\\.)' : 'import [^\\n]*\\b' + n + '\\b').join('|'));
      for (const [type, field, re] of [['md', 'text', inText], ['code', 'code', inCode]]) {
        for (const id in LESSONS) {
          if (found.length >= 8) break;
          if (!found.includes(id) && LESSONS[id].blocks.some(b => b.type === type && re.test(b[field]))) found.push(id);
        }
      }
    }
    usedCache.set(key, found);
    return found;
  }

  /* ------------------------------------------------------------ разметка */
  const groups = (branch) => [...new Set(REF.filter(h => h.branch === branch).map(h => h.group))];

  // Список разделов слева; у текущего раздела раскрыты его статьи.
  function navHtml(branch, cur, curEntry) {
    return groups(branch).map(g => `<div class="ref-group">${esc(g)}</div>` + REF.filter(h => h.branch === branch && h.group === g).map(h => {
      const open = cur && h.id === cur.id;
      return `<a href="#/ref/${h.id}" class="ref-h ${open ? 'active' : ''}">${esc(h.title)}</a>` + (open
        ? `<div class="ref-entries">${h.entries.map(e => `<a href="#/ref/${h.id}/${e.id}" data-entry="${e.id}" class="${e.id === curEntry ? 'active' : ''}">${esc(e.names[0])}</a>`).join('')}</div>`
        : '');
    }).join('')).join('');
  }

  // Строка результата поиска: имена, раздел и назначение.
  function hitHtml(x) {
    return `<a class="ref-hit" href="#/ref/${x.h.id}/${x.e.id}"><span class="ref-hit-names">${x.e.names.map(n => `<code>${esc(n)}</code>`).join(' ')}</span>
      <span class="ref-hit-head">${esc(x.h.title)}</span><span class="ref-hit-brief">${esc(x.e.brief)}</span></a>`;
  }

  /* Оформляет блоки ```console внутри root: строки «$ …» (и продолжение «> …») — команды, остальное — вывод.
     Кнопка Copy кладёт в буфер обмена только команды, без приглашения и вывода. */
  function renderConsoles(root) {
    root.querySelectorAll('pre > code.language-console').forEach(code => {
      let inCommand = false;
      const commands = [];
      code.innerHTML = code.textContent.replace(/\n$/, '').split('\n').map(line => {
        inCommand = line.startsWith('$ ') || (inCommand && line.startsWith('> '));
        if (!inCommand) return `<span class="con-out">${esc(line)}</span>`;
        commands.push(line.slice(2));
        return `<span class="con-prompt">${esc(line.slice(0, 2))}</span><span class="con-cmd">${esc(line.slice(2))}</span>`;
      }).join('\n');
      const pre = code.parentElement;
      pre.classList.add('console');
      const b = document.createElement('button');
      b.className = 'con-copy';
      b.textContent = 'Copy';
      b.title = 'Copy the commands without the output';
      b.addEventListener('click', () => navigator.clipboard.writeText(commands.join('\n') + '\n')
        .then(() => { b.textContent = 'Copied'; }, () => { b.textContent = 'No access'; })
        .then(() => setTimeout(() => { b.textContent = 'Copy'; }, 1500)));
      pre.appendChild(b);
    });
  }

  /* Рисует блоки статьи в элемент parent: текст через ctx.md, примеры — Widgets.Playground.
     run — настройки запуска раздела курса {python, timeout} (ctx.runFor). */
  function renderBlocks(parent, blocks, ctx, run) {
    for (const b of blocks) {
      if (b.type === 'md') {
        const d = document.createElement('div');
        d.className = 'md';
        d.innerHTML = ctx.md(b.text);
        renderConsoles(d);
        parent.appendChild(d);
      } else if (b.type === 'code') {
        if (b.run) new Widgets.Playground(parent, Object.assign({ code: b.code, stdin: b.stdin, args: b.args, localOnly: b.localOnly }, run));
        else Widgets.listing(parent, b.code);
      } else if (b.type === 'quiz') {
        Widgets.renderQuiz(parent, b, 'ref.' + Math.random().toString(36).slice(2), { block: ctx.md, inline: ctx.mdInline },
          { setQuiz() {}, data: { quizzes: {} } });
      }
    }
  }

  /* Обработчик поля поиска: при непустом запросе показывает результаты вместо содержимого страницы,
     Enter открывает первый результат, Esc очищает поле. Запрос живёт в sessionStorage,
     чтобы при переходе к статье и обратно он не терялся. */
  const QKEY = 'pytut.refq';
  function wireSearch(main, branch) {
    const input = main.querySelector('.ref-search');
    const results = main.querySelector('.ref-results');
    const body = main.querySelector('.ref-body');
    const update = () => {
      const q = input.value.trim();
      try { sessionStorage.setItem(QKEY, q); } catch (e) {}
      if (!q) { results.hidden = true; body.hidden = false; return; }
      const hits = search(q, 60, branch);
      results.innerHTML = `<div class="ref-count">${hits.length ? `${hits.length} ${hits.length === 60 ? '+ ' : ''}found` : 'Nothing found'} · Esc to clear</div>` +
        hits.map(hitHtml).join('');
      results.hidden = false;
      body.hidden = true;
    };
    input.addEventListener('input', update);
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        const first = results.querySelector('.ref-hit');
        if (first) location.hash = first.getAttribute('href');
      } else if (e.key === 'Escape') { input.value = ''; update(); }
    });
    // Переход по результату: поле очищается, чтобы открылась сама статья.
    results.addEventListener('click', (e) => {
      if (e.target.closest('.ref-hit')) { input.value = ''; try { sessionStorage.removeItem(QKEY); } catch (err) {} }
    });
    return { input, update };
  }

  /* ------------------------------------------------------------ страница
     Рисует справочник в main. hid — id раздела, ветки или пусто (оглавление ветки python), eid — id статьи или пусто.
     Неизвестный hid показывает оглавление. Побочные эффекты: document.title, прокрутка к статье. */
  function render(main, hid, eid, ctx) {
    const cur = REF.find(h => h.id === hid) || null;
    const branch = BRANCHES.find(b => b.id === (cur ? cur.branch : hid)) || BRANCHES[0];
    const own = REF.filter(h => h.branch === branch.id);
    document.title = cur ? `${cur.title} · Library · Python Tutorial` : 'Library reference · Python Tutorial';
    const total = own.reduce((n, h) => n + h.entries.length, 0);
    main.innerHTML = `<div class="map-page ref-page">
      <div class="map-head"><div><h1>Library reference</h1>
        <div class="ref-tabs">${BRANCHES.map(b => `<a href="#/ref/${b.id}" class="${b === branch ? 'active' : ''}">${esc(b.title)}</a>`).join('')}</div>
        <p class="map-sub">${branch.about} Разделов — ${own.length}, статей — ${total}.</p></div></div>
      <div class="ref-layout">
        <nav class="ref-nav flow-list" aria-label="Sections">${navHtml(branch.id, cur, eid)}</nav>
        <section class="ref-main">
          <input class="ref-search" type="search" placeholder="Search: ${branch.hint}  ( / )" aria-label="Search the library reference" autocomplete="off">
          <div class="ref-results" hidden></div>
          <div class="ref-body"></div>
        </section>
      </div></div>`;
    const body = main.querySelector('.ref-body');
    if (!cur) {
      // Оглавление: карточки разделов с их статьями.
      body.innerHTML = groups(branch.id).map(g => `<h2 class="ref-gtitle">${esc(g)}</h2><div class="ref-cards">` +
        own.filter(h => h.group === g).map(h => `<div class="ref-card"><a class="ref-card-title" href="#/ref/${h.id}">${esc(h.title)}</a>
          <p>${ctx.mdInline(h.summary)}</p><div class="ref-card-names">${h.entries.map(e =>
            `<a href="#/ref/${h.id}/${e.id}" title="${esc(e.brief)}">${esc(e.names[0])}</a>`).join('')}</div></div>`).join('') + '</div>').join('');
    } else {
      const head = document.createElement('div');
      head.innerHTML = `<h1 class="ref-title">${esc(cur.title)}</h1>${cur.summary ? `<p class="summary">${ctx.mdInline(cur.summary)}</p>` : ''}
        <div class="ref-toc">${cur.entries.map(e => `<a href="#/ref/${cur.id}/${e.id}">${esc(e.names.join(', '))}</a>`).join('')}</div>`;
      body.appendChild(head);
      const run = ctx.runFor(cur.track);
      renderBlocks(body, cur.intro, ctx, run);
      for (const e of cur.entries) {
        const art = document.createElement('article');
        art.className = 'ref-entry';
        art.id = 'ref-' + e.id;
        art.innerHTML = `<h2><span class="ref-names">${e.names.map(n => `<code>${esc(n)}</code>`).join('<span class="ref-sep">, </span>')}</span>
          ${e.brief ? `<span class="ref-brief">${esc(e.brief)}</span>` : ''}<a class="ref-anchor" href="#/ref/${cur.id}/${e.id}" title="Link to this entry">#</a></h2>`;
        // Статья вставляется в страницу до отрисовки блоков: CodeMirror измеряет себя при создании,
        // и в отсоединённом элементе редактор остался бы пустым.
        body.appendChild(art);
        renderBlocks(art, e.blocks, ctx, run);
        const used = lessonsUsing(cur, e.names);
        if (used.length) {
          const foot = document.createElement('div');
          foot.className = 'ref-used';
          foot.innerHTML = '<b>In the course:</b> ' + used.map(id =>
            `<a href="#/l/${encodeURIComponent(id)}">${esc(ctx.lessonNumber(id))} ${esc(ctx.lessons[id].title)}</a>`).join('');
          art.appendChild(foot);
        }
      }
      linkify(body, cur.branch === 'linux' ? BY_COMMAND : BY_NAME);          // `np.where` в тексте статьи о масках ведёт к статье о np.where
    }
    const s = wireSearch(main, branch.id);
    // Запрос восстанавливается только в оглавлении (возврат «назад» к результатам). Переход к разделу
    // или статье означает, что нужная статья найдена: запрос забывается, иначе он закрыл бы её.
    try {
      if (cur) sessionStorage.removeItem(QKEY);
      else { const q = sessionStorage.getItem(QKEY); if (q) { s.input.value = q; s.update(); } }
    } catch (e) {}
    if (!cur && !s.input.value) s.input.focus({ preventScroll: true });
    // Прокрутка к статье и короткая подсветка, чтобы было видно, куда привела ссылка.
    const target = eid && main.querySelector('#ref-' + CSS.escape(eid));
    if (target) {
      requestAnimationFrame(() => target.scrollIntoView({ block: 'start' }));
      target.classList.add('flash');
      setTimeout(() => target.classList.remove('flash'), 1600);
    } else window.scrollTo(0, 0);
  }

  /* Клавиша «/» на странице справочника переводит курсор в поле поиска (если фокус не в поле ввода
     или редакторе кода). */
  document.addEventListener('keydown', (e) => {
    if (e.key !== '/' || !document.querySelector('.ref-search')) return;
    const t = e.target;
    if (t.closest && (t.closest('input, textarea, .CodeMirror, [contenteditable]'))) return;
    e.preventDefault();
    document.querySelector('.ref-search').focus();
  });

  /* Превращает в ссылки на справочник элементы <code> внутри root, текст которых — точное имя
     из справочника, со скобками или без (np.pad, np.std(x, ddof=1)). Код внутри <pre>, ссылок и заголовков не трогается.
     names — таблица имён: BY_NAME (np, cv2, torch, scikit-learn) или BY_COMMAND (команды Linux, только в статьях о Linux).
     Вызывается из app.js после отрисовки урока. */
  function linkify(root, names = BY_NAME) {
    root.querySelectorAll('.md code').forEach(c => {
      if (c.closest('pre, a, h1, h2, h3, h4')) return;
      const name = c.textContent.replace(/\([^]*\)$/, '');
      const href = names.get(name);
      // Ссылка статьи на саму себя не нужна.
      const art = c.closest('.ref-entry');
      if (!href || (art && href.endsWith('/' + art.id.slice(4)))) return;
      const a = document.createElement('a');
      a.href = href;
      a.className = 'ref-link';
      a.title = 'Library reference: ' + name;
      c.replaceWith(a);
      a.appendChild(c);
    });
  }

  window.Ref = { render, search, linkify, count: () => REF.length };
})();
