// Daily cron (vercel.json, 8:17am Mountain in winter): keeps Supabase awake, sends due upgrade offers, and emails Casey the day's agenda.
import { db, json, runUpgradeOffers, sendDailyAgenda } from './_lib.js';

export default async function handler(req, res) {
  try {
    const rows = await db.select('homes', 'select=id&limit=1');
    let upgrades = 0;
    try { upgrades = await runUpgradeOffers(); } catch (e) { console.error('upgrade offers', e); }
    let agenda = null;
    try { agenda = await sendDailyAgenda(); } catch (e) { console.error('agenda', e); }
    return json(res, 200, { ok: true, rows: rows ? rows.length : 0, upgrades, agenda, at: new Date().toISOString() });
  } catch (e) {
    return json(res, 500, { ok: false, error: String(e.message || e).slice(0, 200) });
  }
}
