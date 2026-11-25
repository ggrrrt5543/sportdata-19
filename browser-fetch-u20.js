/* ============================================================
   SPORTDATA-19 (хоккей). Третья волна: три дивизиона U20.

   Агент назвал общий день 2026-01-24 (UTC): по календарю базы на него
   есть по три матча каждого из турниров 11675, 11676, 31814.
   Проверяем, появятся ли они в выдаче SofaScore.

   КУДА: https://www.sofascore.com/ -> F12 -> Console -> вставить -> Enter.
   ============================================================ */
(async () => {
  const SPORT = 'ice-hockey';
  const DATES = ['2026-01-24'];
  const PAUSE = 2000;
  const MAX_PAGE = 4;

  // какие id ждём увидеть
  const WANTED = {
    11675: 'U20 World Championship, Div II, Group B',
    11676: 'U20 World Championship, Div III',
    31814: 'U20 World Championship, Division III, Group B',
  };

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

  const seen = {};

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
        const id = String(u.id);
        if (WANTED[id]) {
          seen[id] = { name: u.name, priority: t.priority, date };
          console.log(`%cНАЙДЕН: id=${id} «${u.name}» номер=${t.priority}`, 'color:#0a0;font-weight:bold');
        }
      }

      if (!data.hasNextPage || positives === 0) break;
      await sleep(PAUSE);
    }
    await sleep(PAUSE);
  }

  const found = Object.keys(seen).length;
  console.log('----');
  console.log(`Найдено из трёх ожидаемых: ${found} из 3`);
  if (found < 3) {
    const missing = Object.keys(WANTED).filter((id) => !seen[id]);
    console.log(`Не появились: ${missing.join(', ')} - их по правилу в priority = 0`);
  }
  window.__sportdata19u20 = seen;
})();
