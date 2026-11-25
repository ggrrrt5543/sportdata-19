/* ============================================================
   SPORTDATA-19 (хоккей). Первая волна: скачать JSON SofaScore.

   КУДА: открой https://www.sofascore.com/ , дождись полной загрузки,
         F12 -> вкладка Console (Консоль). Если консоль просит
         "Don't paste code" - набери руками: allow pasting  (Enter).

   ЧТО ДЕЛАТЬ: вставь весь этот файл в консоль, нажми Enter. Дальше само:
         каждые 2 секунды запрос, файлы падают в папку загрузок браузера
         с именами ice-hockey-ГГГГ-ММ-ДД-page-N.json

   Браузер один раз спросит "Разрешить скачивание нескольких файлов?" -
         нажми Разрешить.

   Если в середине будет 403/429/503 - скрипт сам остановится и скажет,
         с какой даты продолжать. Не жми F5: просто вернись позже,
         впиши пройденные даты в SKIP и запусти снова.
   ============================================================ */
(async () => {
  const SPORT = 'ice-hockey';

  const PAUSE = 2000;                 // пауза между запросами, мс
  const MAX_PAGE = 6;                 // максимум страниц на одну дату
  const BREAK_EVERY = 40;             // после стольких файлов - длинный перерыв
  const BREAK_MS = 10 * 60 * 1000;    // длинный перерыв, 10 минут
  const MAX_FILES = 400;              // общий предохранитель

  const SKIP = [];                    // уже скачанные даты: ['2025-12-06', ...]
  const ONLY = [];                    // если заполнить - качать только эти даты
  const START_FROM = '';              // например '2026-09-02' - начать с этой даты

  // --- окно дат: декабрь 2025 .. ноябрь 2026 ------------------------------
  const pad = (n) => String(n).padStart(2, '0');
  const iso = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const firstDow = (y, m, dow) => {
    const d = new Date(y, m - 1, 1);
    while (d.getDay() !== dow) d.setDate(d.getDate() + 1);
    return d;
  };

  const allDates = [];
  let y = 2025, m = 12;
  for (let i = 0; i < 12; i++) {
    for (const dow of [6, 0, 2, 3]) allDates.push(iso(firstDow(y, m, dow))); // сб, вс, вт, ср
    if ([6, 7, 8].includes(m)) {
      const third = firstDow(y, m, 6);
      third.setDate(third.getDate() + 14);
      allDates.push(iso(third));
    }
    m += 1;
    if (m > 12) { m = 1; y += 1; }
  }
  const dates = [...new Set(allDates)].sort();

  const todo = dates
    .filter((d) => (ONLY.length ? ONLY.includes(d) : true))
    .filter((d) => !SKIP.includes(d))
    .filter((d) => (START_FROM ? d >= START_FROM : true));

  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  function save(name, text) {
    const blob = new Blob([text], { type: 'application/json' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = name;
    link.style.display = 'none';
    document.body.appendChild(link);
    link.click();
    setTimeout(() => { URL.revokeObjectURL(link.href); link.remove(); }, 4000);
  }

  console.log(`%cSPORTDATA-19: дат всего ${dates.length}, к обходу ${todo.length}`, 'font-weight:bold');
  if (todo.length === 0) { console.log('Нечего качать: все даты в SKIP.'); return; }

  let saved = 0;
  let sinceBreak = 0;
  let stopReason = '';
  const failed = [];

  outer:
  for (const date of todo) {
    let page = 1;
    let positives = 0;

    while (page <= MAX_PAGE) {
      if (saved >= MAX_FILES) { stopReason = `достигнут предохранитель MAX_FILES=${MAX_FILES}`; break outer; }

      const url = `/api/v1/sport/${SPORT}/scheduled-tournaments/${date}/page/${page}`;
      let response;
      try {
        response = await fetch(url, {
          credentials: 'include',
          headers: { accept: 'application/json, text/plain, */*' },
        });
      } catch (error) {
        console.warn(`${date} page/${page}: сеть - ${error}`);
        failed.push([date, page, 'network']);
        break;
      }

      if ([403, 429, 503].includes(response.status)) {
        stopReason = `${response.status} на ${date} page/${page}`;
        failed.push([date, page, response.status]);
        break outer;
      }
      if (!response.ok) {
        console.warn(`${date} page/${page}: HTTP ${response.status}`);
        failed.push([date, page, response.status]);
        break;
      }

      const text = await response.text();
      let data;
      try { data = JSON.parse(text); }
      catch {
        console.warn(`${date} page/${page}: ответ не JSON`);
        failed.push([date, page, 'not-json']);
        break;
      }

      const rows = Array.isArray(data.scheduled) ? data.scheduled : [];
      positives = rows.filter((item) => {
        const tournament = item.tournament || {};
        return Number(tournament.priority || 0) > 0;
      }).length;

      save(`${SPORT}-${date}-page-${page}.json`, text);
      saved += 1;
      sinceBreak += 1;
      console.log(`${saved}. ${date} page/${page} - лиг ${rows.length}, с номером>0 ${positives}, hasNextPage=${!!data.hasNextPage}`);

      if (!data.hasNextPage || positives === 0) break;

      page += 1;
      await sleep(PAUSE);
    }

    await sleep(PAUSE);

    if (sinceBreak >= BREAK_EVERY) {
      sinceBreak = 0;
      console.log('%cПерерыв 10 минут (лимит запросов)...', 'color:#c00');
      await sleep(BREAK_MS);
    }
  }

  console.log('%c---- ИТОГО ----', 'font-weight:bold');
  console.log(`Сохранено файлов: ${saved}`);
  if (stopReason) {
    console.log(`%cОСТАНОВЛЕНО: ${stopReason}`, 'color:#c00;font-weight:bold');
    console.log('Скопируй пройденные даты в SKIP (массив выше) и запусти скрипт снова позже.');
  }
  if (failed.length) console.table(failed);
  window.__sportdata19 = { saved, stopReason, failed, datesLeft: todo.length };
})();
