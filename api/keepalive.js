// Daily cron (vercel.json, 8:17am Mountain in winter): keeps Supabase awake, sends due upgrade offers, emails Casey the day's agenda, emails the driver their delivery and pickup runs, thanks guests the day after checkout, and deletes signed ski waivers the day after checkout.
import { db, json, runUpgradeOffers, sendDailyAgenda, sendDriverRuns, sendThankYous } from './_lib.js';
import { purgeWaivers } from './_ski.js';

export default async function handler(req, res) {
  try {
    const rows = await db.select('homes', 'select=id&limit=1');
    let upgrades = 0;
    try { upgrades = await runUpgradeOffers(); } catch (e) { console.error('upgrade offers', e); }
    let agenda = null;
    try { agenda = await sendDailyAgenda(); } catch (e) { console.error('agenda', e); }
    let driver = null;
    try { driver = await sendDriverRuns(); } catch (e) { console.error('driver runs', e); }
    let thanks = 0;
    try { thanks = await sendThankYous(); } catch (e) { console.error('thank yous', e); }
    const waivers = await purgeWaivers();
    return json(res, 200, { ok: true, rows: rows ? rows.length : 0, upgrades, agenda, driver, thanks, waivers, at: new Date().toISOString() });
  } catch (e) {
    return json(res, 500, { ok: false, error: String(e.message || e).slice(0, 200) });
  }
}
