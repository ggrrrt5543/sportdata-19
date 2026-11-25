/* ============================================================
   SPORTDATA-19 (хоккей). Проверка мужского ЧМ.

   Зачем: в выгрузке базы строки «World Championship» (мужчины, топ-дивизион)
   нет вообще, а в нашей сетке дат его не было (майские даты 02/03/05/06,
   а турнир идёт в середине мая). Эти запросы покажут, есть ли он в SofaScore,
   под каким названием и с каким номером - это аргумент для добавления строки в базу.

   КУДА: https://www.sofascore.com/ -> F12 -> Console -> вставить -> Enter.
   ============================================================ */
(async () => {
  const SPORT = 'ice-hockey';

  // середины мая 2026 - окно чемпионата мира
  const DATES = ['2026-05-16', '2026-05-20', '2026-05-24'];

  const PAUSE = 2000;
  const MAX_PAGE = 5;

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

  const found = [];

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

      for (const item of rows) {
        const t = item.tournament || {};
        const u = t.uniqueTournament || {};
        const name = (u.name || '').toLowerCase();
        if (name.includes('world') || name.includes('championship') || name.includes('iihf')) {
          const line = `${date}: id=${u.id} «${u.name}» номер=${t.priority} [${(t.category || {}).name}]`;
          console.log('%c' + line, 'color:#0a0;font-weight:bold');
          found.push(line);
        }
      }

      if (!data.hasNextPage || positives === 0) break;
      await sleep(PAUSE);
    }
    await sleep(PAUSE);
  }

  console.log('----');
  console.log(`Строк с World/Championship/IIHF: ${found.length}`);
  window.__sportdata19wc = found;
})();
