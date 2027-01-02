// Daily cron (vercel.json, 8:17am Mountain in winter): keeps Supabase awake, sends due upgrade offers, emails Casey the day's agenda, emails the driver their delivery and pickup runs, thanks guests the day after checkout, and deletes signed ski waivers the day after checkout, reminds guests with unpaid rides in the next 3 days, and sends Casey a weather watch when a storm, hard freeze or big wind is coming at a Residence home.
import { db, json, esc, sendEmail, emailShell, SITE, runUpgradeOffers, runArrivalDetails, sendDailyAgenda, sendDriverRuns, sendThankYous } from './_lib.js';
import { runWeatherWatch } from './_weather.js';
import { purgeWaivers } from './_ski.js';
import { remindUnpaidRides } from './_rides.js';
import { unclaimedDigest } from './_dispatch.js';

export default async function handler(req, res) {
  try {
    const rows = await db.select('homes', 'select=id&limit=1');
    let upgrades = 0, arrivals = 0;
    try { upgrades = await runUpgradeOffers(); } catch (e) { console.error('upgrade offers', e); }
    try { arrivals = await runArrivalDetails(); } catch (e) { console.error('arrival details', e); }
    let agenda = null;
    try { agenda = await sendDailyAgenda(); } catch (e) { console.error('agenda', e); }
    let driver = null;
    try { driver = await sendDriverRuns(); } catch (e) { console.error('driver runs', e); }
    let thanks = 0;
    try { thanks = await sendThankYous(); } catch (e) { console.error('thank yous', e); }
    let rides = 0;
    try { rides = await remindUnpaidRides(); } catch (e) { console.error('unpaid rides', e); }
    let weather = 0;
    try { weather = await runWeatherWatch({ sendEmail, emailShell, esc, inbox: process.env.OWNER_INBOX, site: SITE }); } catch (e) { console.error('weather watch', e); }
    let unclaimed = 0;
    try { unclaimed = await unclaimedDigest(); } catch (e) { console.error('unclaimed jobs', e); }
    const waivers = await purgeWaivers();
    return json(res, 200, { ok: true, rows: rows ? rows.length : 0, upgrades, arrivals, agenda, driver, thanks, rides, weather, unclaimed, waivers, at: new Date().toISOString() });
  } catch (e) {
    return json(res, 500, { ok: false, error: String(e.message || e).slice(0, 200) });
  }
}
