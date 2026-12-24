/* Оболочка сайта: оглавление, страницы уроков, прогресс (localStorage), тема, выбор движка.

   Адреса: #/ — главная, #/l/<id урока> — урок, #/flow/<id> — блок-схемы, #/deps/<id> — граф понятий,
   #/ref/<раздел>/<статья> — справочник (web/js/ref.js). Данные курса — window.COURSE_DATA из web/content.js
   (его пишет build.py). */
'use strict';
(function () {
  const esc = Widgets.esc;
  const DATA = window.COURSE_DATA;
  const main = document.getElementById('main');
  const sidebar = document.getElementById('sidebar');

  /* ------------------------------------------------------------ прогресс */
  const PKEY = 'pytut.progress';
  const progress = {
    data: { lessons: {}, tasks: {}, quizzes: {} },
    load() {
      try { Object.assign(this.data, JSON.parse(localStorage.getItem(PKEY) || '{}')); } catch (e) {}
      for (const k of ['lessons', 'tasks', 'quizzes']) this.data[k] = this.data[k] || {};
    },
    save() { try { localStorage.setItem(PKEY, JSON.stringify(this.data)); } catch (e) {} },
    lesson(id) { return this.data.lessons[id] || {}; },
    visit(id) { const l = this.data.lessons[id] || (this.data.lessons[id] = {}); l.visited = Date.now(); this.data.last = id; this.save(); },
    setDone(id, v) { const l = this.data.lessons[id] || (this.data.lessons[id] = {}); l.done = v; this.save(); renderSidebar(); },
    isSolved(tid) { return !!(this.data.tasks[tid] && this.data.tasks[tid].solved); },
    /* Задача решена; урок считается пройденным, когда решены все его задачи. */
    setSolved(tid, lessonId) {
      this.data.tasks[tid] = { solved: Date.now() };
      const tasks = DATA.lessons[lessonId].blocks.filter(b => b.type === 'task');
      if (tasks.every(t => this.isSolved(t.id))) this.setDone(lessonId, true);
      this.save();
      renderSidebar();
    },
    setQuiz(key, ok) { this.data.quizzes[key] = ok; this.save(); },
  };
  progress.load();

  /* ------------------------------------------------------------ разметка */
  marked.setOptions({ gfm: true, breaks: false });
  // Выноски GitHub: > [!NOTE], > [!TIP], > [!WARNING].
  const CALLOUTS = { NOTE: ['note', 'Note'], TIP: ['tip', 'Tip'], WARNING: ['warning', 'Warning'] };
  const md = {
    block(text) {
      const html = marked.parse(text);
      return html.replace(/<blockquote>\s*<p>\[!(\w+)\]\s*/g, (m, kind) => {
        const c = CALLOUTS[kind.toUpperCase()];
        return c ? `<blockquote class="callout ${c[0]}"><div class="callout-title">${c[1]}</div><p>` : m;
      }).replace(/<blockquote class="callout ([a-z]+)">([\s\S]*?)<\/blockquote>/g, '<div class="callout $1">$2</div>');
    },
    inline(text) { return marked.parseInline(text || ''); },
  };

  /* ------------------------------------------------------------ оглавление */
  const order = [];          // все уроки по порядку: {id, track, part}
  for (const track of DATA.course.tracks)
    for (const part of track.parts)
      for (const id of part.lessons) order.push({ id, track, part });
  const lessonNumber = (id) => {
    const o = order.find(x => x.id === id);
    if (!o) return '';
    return `${o.track.prefix || ''}${o.track.parts.indexOf(o.part) + 1}.${o.part.lessons.indexOf(id) + 1}`;
  };
  function currentLesson() {
    const m = /^#\/l\/(.+)$/.exec(location.hash);
    return m ? decodeURIComponent(m[1]) : null;
  }

  /* Вкладки разделов (Основной курс, AI): оглавление показывает один раздел — раздел текущего урока
     или выбранный щелчком по вкладке (запоминается в localStorage). */
  const TRACK_KEY = 'pytut.track';
  let shownTrack = null;
  try { shownTrack = localStorage.getItem(TRACK_KEY); } catch (e) {}
  const trackOf = (id) => { const o = order.find(x => x.id === id); return o ? o.track : null; };
  function sidebarTrack() {
    const cur = currentLesson();
    return (cur && trackOf(cur)) || DATA.course.tracks.find(t => t.id === shownTrack) || DATA.course.tracks[0];
  }

  function renderSidebar() {
    const cur = currentLesson();
    const shown = sidebarTrack();
    let html = DATA.course.tracks.length > 1 ? `<div class="track-tabs" role="tablist">${DATA.course.tracks.map(t =>
      `<button class="track-tab" role="tab" data-track="${esc(t.id)}" aria-selected="${t === shown}" title="${esc(t.title)}">${esc(t.tab || t.title)}</button>`).join('')}</div>` : '';
    for (const track of [shown]) {
      const ids = track.parts.flatMap(p => p.lessons);
      const done = ids.filter(id => progress.lesson(id).done).length;
      html += `<div class="track"><div class="track-head"><div class="track-title">${esc(track.title)}</div>
        <div class="progress" title="${done} of ${ids.length} lessons complete"><span style="width:${ids.length ? 100 * done / ids.length : 0}%"></span></div></div>`;
      for (const part of track.parts) {
        html += `<div class="part-title">${esc(part.title)}</div>`;
        if (!part.lessons.length) html += '<div class="part-empty">coming soon</div>';
        for (const id of part.lessons) {
          const p = progress.lesson(id);
          html += `<a class="lesson-link ${id === cur ? 'active' : ''}" href="#/l/${encodeURIComponent(id)}">
            <span class="dot ${p.done ? 'done' : p.visited ? 'visited' : ''}"></span>
            <span class="num">${lessonNumber(id)}</span><span>${esc(DATA.lessons[id].title)}</span></a>`;
        }
      }
      html += '</div>';
    }
    sidebar.innerHTML = html;
  }
  sidebar.addEventListener('click', (e) => {
    const b = e.target.closest('.track-tab');
    if (!b) return;
    shownTrack = b.dataset.track;
    try { localStorage.setItem(TRACK_KEY, shownTrack); } catch (err) {}
    // На странице урока вкладка другого раздела открывает его оглавление (главную страницу).
    if (currentLesson() && trackOf(currentLesson()).id !== shownTrack) location.hash = '#/';
    else renderSidebar();
  });

  /* ------------------------------------------------------------ страницы */
  function renderHome() {
    document.title = 'Python Interactive Tutorial';
    const c = DATA.course;
    const last = progress.data.last && DATA.lessons[progress.data.last] ? progress.data.last : null;
    const first = order.length ? order[0].id : null;
    let html = `<div class="content"><div class="hero">
      <h1>${esc(c.title)}</h1><p>${esc(c.subtitle || '')}</p>
      ${first ? `<a class="btn primary" href="#/l/${encodeURIComponent(last || first)}">${last ? 'Continue: ' + esc(DATA.lessons[last].title) : 'Start learning'} →</a>` : ''}
      </div>
      <div class="features">
        <div class="feature"><b>Run code right here</b>Every example is editable. Press Run or Ctrl+Enter. Python ${esc(c.pythonVersion)} runs in your browser (Pyodide).</div>
        <div class="feature"><b>Exercises with checking</b>Your program is tested on several inputs automatically.</div>
        <div class="feature"><b>Reference Python</b>${Engine.state.server ? 'Local Python ' + esc(Engine.state.server.python) + ' is available: switch the engine in the top bar.' : 'Start <code>python server.py</code> to also run code with the local Python.'}</div>
      </div>`;
    for (const track of c.tracks) {
      html += `<h2>${esc(track.title)}</h2>${track.description ? `<p>${esc(track.description)}</p>` : ''}<div class="cards">`;
      for (const part of track.parts) {
        const ids = part.lessons;
        const done = ids.filter(id => progress.lesson(id).done).length;
        const href = ids.length ? `#/l/${encodeURIComponent(ids[0])}` : null;
        html += `<${href ? `a href="${href}"` : 'div'} class="card${href ? '' : ' soon'}"><h3>${esc(part.title)}</h3>
          <p>${esc(part.description || '')}</p>
          <p class="meta">${ids.length ? `${ids.length} lessons · ${done} done` : 'coming soon'}</p></${href ? 'a' : 'div'}>`;
      }
      html += '</div>';
    }
    main.innerHTML = html + '</div>';
  }

  function renderLesson(id) {
    const lesson = DATA.lessons[id];
    if (!lesson) { main.innerHTML = '<div class="content"><h1>Not found</h1><p><a href="#/">Back to contents</a></p></div>'; return; }
    progress.visit(id);
    document.title = `${lesson.title} · Python Tutorial`;
    const idx = order.findIndex(o => o.id === id);
    const o = order[idx];
    // Настройки запуска раздела из course.json: локальный Python ("3.14" у раздела AI — пакеты тех же
    // версий, что в Pyodide) и таймаут в секундах (обучение сетей дольше обычных примеров).
    const trackRun = { python: o.track.python || '', timeout: o.track.timeout || 0 };
    // Листание «назад/вперёд» не выходит за пределы раздела.
    const same = (x) => x && x.track === o.track ? x : null;
    const prev = same(order[idx - 1]), next = same(order[idx + 1]);
    main.innerHTML = '';
    const wrap = document.createElement('article');
    wrap.className = 'content lesson';
    wrap.innerHTML = `<div class="lesson-kicker">${esc(o.part.title)} · Lesson ${lessonNumber(id)}</div>
      <h1>${esc(lesson.title)}</h1>${lesson.summary ? `<p class="summary">${esc(lesson.summary)}</p>` : ''}`;
    main.appendChild(wrap);
    let qn = 0;
    const lessonFiles = {};      // файлы урока (```file), правки ученика видят все примеры
    const getFiles = () => Object.assign({}, lessonFiles);
    for (const b of lesson.blocks) {
      if (b.type === 'md') {
        const d = document.createElement('div');
        d.className = 'md';
        d.innerHTML = md.block(b.text);
        wrap.appendChild(d);
      } else if (b.type === 'code') {
        if (b.run) new Widgets.Playground(wrap, Object.assign({ code: b.code, stdin: b.stdin, args: b.args, getFiles,
          localOnly: b.localOnly }, trackRun));
        else Widgets.listing(wrap, b.code);
      } else if (b.type === 'file') {
        lessonFiles[b.name] = b.content;
        wrap.appendChild(Widgets.fileCard(b.name, b.content, (text) => { lessonFiles[b.name] = text; }));
      } else if (b.type === 'quiz') {
        Widgets.renderQuiz(wrap, b, `${id}.q${qn++}`, md, progress);
      } else if (b.type === 'task') {
        Widgets.renderTask(wrap, b, id, md, progress, getFiles, trackRun);
      }
    }
    Ref.linkify(wrap);          // np.zeros, cv2.threshold в тексте урока становятся ссылками на справочник
    const done = progress.lesson(id).done;
    const foot = document.createElement('div');
    foot.className = 'lesson-footer';
    foot.innerHTML = `<p><button class="btn ${done ? '' : 'primary'}" id="doneBtn">${done ? '✓ Lesson complete' : 'Mark lesson as complete'}</button></p>
      <nav class="pager">
        ${prev ? `<a class="prev" href="#/l/${encodeURIComponent(prev.id)}"><small>← Previous</small>${esc(DATA.lessons[prev.id].title)}</a>` : '<span></span>'}
        ${next ? `<a class="next" href="#/l/${encodeURIComponent(next.id)}"><small>Next →</small>${esc(DATA.lessons[next.id].title)}</a>` : ''}
      </nav>`;
    wrap.appendChild(foot);
    foot.querySelector('#doneBtn').addEventListener('click', (e) => {
      const v = !progress.lesson(id).done;
      progress.setDone(id, v);
      e.target.textContent = v ? '✓ Lesson complete' : 'Mark lesson as complete';
      e.target.classList.toggle('primary', !v);
    });
  }

  /* Карты языка: #/flow/<id> — блок-схемы, #/deps/<id> — граф понятий (web/js/maps.js); #/ref — справочник.
     Эти страницы занимают всё окно, без оглавления курса (класс map-view у body).
     Возвращает true, если адрес — такая страница и она нарисована. */
  const mapCtx = {
    lessons: DATA.lessons, lessonNumber,
    md: (t) => md.block(t), mdInline: (t) => md.inline(t),
    // Настройки запуска примеров справочника — те же, что у раздела курса (см. trackRun в renderLesson).
    runFor: (trackId) => {
      const t = DATA.course.tracks.find(x => x.id === trackId) || {};
      return { python: t.python || '', timeout: t.timeout || 0 };
    },
  };
  function routeMap() {
    const m = /^#\/(flow|deps|ref)(?:\/([\w-]+))?(?:\/([\w-]+))?/.exec(location.hash);
    document.body.classList.toggle('map-view', !!m);
    document.querySelectorAll('.topnav a').forEach(a => a.classList.toggle('active', !!m && a.dataset.view === m[1]));
    if (!m) return false;
    if (m[1] === 'ref') { Ref.render(main, m[2], m[3], mapCtx); return true; }   // прокручивает сам
    if (m[1] === 'flow') Maps.renderFlow(main, m[2], mapCtx);
    else Maps.renderDeps(main, m[2], mapCtx);
    window.scrollTo(0, 0);
    return true;
  }

  function route() {
    document.body.classList.remove('nav-open');
    if (routeMap()) return;
    const id = currentLesson();
    if (id) renderLesson(id); else renderHome();
    renderSidebar();
    window.scrollTo(0, 0);
    main.focus({ preventScroll: true });
    const active = sidebar.querySelector('.lesson-link.active');
    if (active) active.scrollIntoView({ block: 'nearest' });
  }

  /* ------------------------------------------------------------ шапка */
  const THEME_KEY = 'pytut.theme';
  function applyTheme(t) {
    if (t) document.documentElement.setAttribute('data-theme', t);
    else document.documentElement.removeAttribute('data-theme');
  }
  try { applyTheme(localStorage.getItem(THEME_KEY)); } catch (e) {}
  document.getElementById('themeBtn').addEventListener('click', () => {
    const cur = document.documentElement.getAttribute('data-theme') ||
      (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    const t = cur === 'dark' ? 'light' : 'dark';
    applyTheme(t);
    try { localStorage.setItem(THEME_KEY, t); } catch (e) {}
  });
  document.getElementById('menuBtn').addEventListener('click', () => document.body.classList.toggle('nav-open'));
  document.getElementById('scrim').addEventListener('click', () => document.body.classList.remove('nav-open'));
  window.addEventListener('hashchange', route);
  // Окно, открытое кнопкой «New window» на карте (имя cmap-…): без лишнего в шапке.
  if (/^cmap-/.test(window.name)) document.body.classList.add('solo');

  /* Переключатель движка в шапке: Pyodide (браузер) или локальный Python (если запущен server.py). */
  const pill = document.getElementById('enginePill');
  function renderPill(s) {
    const local = Engine.current() === 'local';
    const py = s.pyodide === 'ready' ? 'Pyodide · Python ' + s.pyodideVersion
      : s.pyodide === 'loading' ? 'Pyodide · loading…' : s.pyodide === 'failed' ? 'Pyodide · failed' : 'Pyodide';
    pill.textContent = local ? 'Local Python ' + s.server.python : py;
    pill.classList.toggle('local', local);
    pill.disabled = !s.server;
    pill.title = s.server ? 'Click to switch: Pyodide in the browser / reference Python ' + s.server.python + ' on this computer'
      : (s.pyodide === 'failed' ? s.pyodideError : 'Code runs in the browser (Pyodide). Start python server.py to also use the local Python.');
  }
  Engine.onChange(renderPill);
  pill.addEventListener('click', () => {
    if (!Engine.state.server) return;
    Engine.setCurrent(Engine.current() === 'local' ? 'pyodide' : 'local');
  });

  Engine.detectServer().then(() => {
    route();
    Engine.preload();          // Pyodide грузится в фоне, пока ученик читает урок
  });
})();
