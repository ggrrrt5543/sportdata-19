/* ============================================================
   SPORTDATA-19 (хоккей). Проверка мужского олимпийского турнира.

   Зачем: в наборе 51 даты Олимпиада (мужчины) не попала - февральские
   даты были 01/03/04/07, а турнир идёт с ~11 февраля. В базе есть
   подсказка: source_tournaments «Olympic Games» c ID 272 (не подтверждено).
   Эти 3 запроса покажут, есть ли такой турнир в SofaScore и какой у него номер.

   КУДА: https://www.sofascore.com/ -> F12 -> Console -> вставить -> Enter.
   Папка: «Загрузки», имена ice-hockey-<дата>-page-1.json
   ============================================================ */
(async () => {
  const SPORT = 'ice-hockey';

  // три дня внутри олимпийского турнира (Милан, февраль 2026)
  const DATES = ['2026-02-12', '2026-02-16', '2026-02-20'];

  const PAUSE = 2000;
  const MAX_PAGE = 4;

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

  for (const date of DATES) {
    for (let page = 1; page <= MAX_PAGE; page += 1) {
      const url = `/api/v1/sport/${SPORT}/scheduled-tournaments/${date}/page/${page}`;
      let response;
      try {
        response = await fetch(url, {
          credentials: 'include',
          headers: { accept: 'application/json, text/plain, */*' },
        });
      } catch (error) {
        console.warn(`${date} page/${page}: сеть - ${error}`);
        break;
      }
      if (!response.ok) {
        console.warn(`${date} page/${page}: HTTP ${response.status}`);
        break;
      }
      const text = await response.text();
      let data;
      try { data = JSON.parse(text); } catch { console.warn(`${date}: не JSON`); break; }

      const rows = Array.isArray(data.scheduled) ? data.scheduled : [];
      save(`${SPORT}-${date}-page-${page}.json`, text);

      const positives = rows.filter((item) => Number((item.tournament || {}).priority || 0) > 0).length;
      console.log(`${date} page/${page}: лиг ${rows.length}, с номером>0 ${positives}, hasNextPage=${!!data.hasNextPage}`);

      // ищем именно олимпийские турниры
      for (const item of rows) {
        const t = item.tournament || {};
        const u = t.uniqueTournament || {};
        const name = (u.name || '').toLowerCase();
        if (name.includes('olympic')) {
          console.log(`%cОЛИМПИАДА: id=${u.id} «${u.name}» номер=${t.priority}`, 'color:#0a0;font-weight:bold');
        }
      }

      if (!data.hasNextPage || positives === 0) break;
      await sleep(PAUSE);
    }
    await sleep(PAUSE);
  }
  console.log('Готово. Скажи ассистенту «олимпиада скачана» - он пересоберёт таблицу.');
})();
