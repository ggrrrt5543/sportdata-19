/* ============================================================
   SPORTDATA-19 (хоккей). ВТОРАЯ ВОЛНА: докачать пропущенные лиги.
   Нужна только если после склейки в not-seen.csv что-то осталось.

   КУДА: https://www.sofascore.com/ -> F12 -> Console -> вставить -> Enter.

   ЧТО ВПИСАТЬ: массив DATES - это даты матчей, которые назвал агент
   по not-seen.csv (по одной на лигу, повторы убрать). Формат 'ГГГГ-ММ-ДД'.
   ============================================================ */
(async () => {
  const SPORT = 'ice-hockey';

  // <<< ДАТЫ ВТОРОЙ ВОЛНЫ (ответ агента от 27.11.2026) >>>
  // 386   Continental Cup      -> 2026-01-14  (новая)
  // 29650 Hokiliiga (Эстония)  -> 2026-02-08  (новая)
  // 28886 IHL                  -> 2026-02-07  (уже скачана в первой волне, не повторяем)
  // 957   NHL Preseason        -> 2026-09-19  (новая)
  // 39090 Superpuchar Polski   -> 2026-11-24  (новая)
  const DATES = [
    '2026-01-14',
    '2026-02-08',
    '2026-09-19',
    '2026-11-24',
  ];

  const PAUSE = 2000;
  const MAX_PAGE = 6;
  const MAX_FILES = 200;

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

  const dates = [...new Set(DATES)].sort();
  if (dates.length === 0) {
    console.log('Список DATES пуст - впиши даты и запусти снова.');
    return;
  }

  console.log(`Вторая волна: дат ${dates.length}`);
  let saved = 0;
  let stopReason = '';
  const failed = [];

  outer:
  for (const date of dates) {
    let page = 1;
    while (page <= MAX_PAGE) {
      if (saved >= MAX_FILES) { stopReason = 'предохранитель MAX_FILES'; break outer; }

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
      try { data = JSON.parse(text); } catch {
        failed.push([date, page, 'not-json']);
        break;
      }

      const rows = Array.isArray(data.scheduled) ? data.scheduled : [];
      const positives = rows.filter((item) => Number((item.tournament || {}).priority || 0) > 0).length;

      save(`${SPORT}-${date}-page-${page}.json`, text);
      saved += 1;
      console.log(`${saved}. ${date} page/${page} - лиг ${rows.length}, с номером>0 ${positives}`);

      if (!data.hasNextPage || positives === 0) break;
      page += 1;
      await sleep(PAUSE);
    }
    await sleep(PAUSE);
  }

  console.log(`Готово. Сохранено файлов: ${saved}`);
  if (stopReason) console.log(`ОСТАНОВЛЕНО: ${stopReason} - повтори позже.`);
  if (failed.length) console.table(failed);
  window.__sportdata19wave2 = { saved, stopReason, failed };
})();
