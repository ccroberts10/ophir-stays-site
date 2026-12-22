// Weather for Residence homes from the National Weather Service (api.weather.gov, free, no key).
// Location: the checker's GPS from the latest visit, else the Census geocoder on the address, else town.
import { db } from './_lib.js';

const UA = { 'User-Agent': 'OphirStays/1.0 (casey@ophirstays.com)', Accept: 'application/geo+json' };
const DEFAULT = { lat: 37.2753, lng: -107.8801 };            // Durango
const AREAS = [[/glacier|tamarron/i, { lat: 37.4115, lng: -107.8167 }], [/purgatory|durango mountain|columbine|cascade/i, { lat: 37.6303, lng: -107.8142 }],
  [/vallecito/i, { lat: 37.3786, lng: -107.5808 }], [/edgemont/i, { lat: 37.3240, lng: -107.8460 }], [/dalton/i, { lat: 37.3830, lng: -107.8380 }], [/sky ?ridge/i, { lat: 37.3550, lng: -107.8930 }]];
const cache = new Map();
const get = async (url) => { const r = await fetch(url, { headers: UA }); if (!r.ok) throw new Error(`NWS ${r.status}`); return r.json(); };

export async function homeLocation(home) {
  if (cache.has('loc:' + home.id)) return cache.get('loc:' + home.id);
  let loc = null;
  try {
    const [v] = await db.select('res_visits', `home_id=eq.${home.id}&start_geo=not.is.null&order=started_at.desc&limit=1&select=start_geo`);
    if (v?.start_geo?.lat && (v.start_geo.acc || 0) < 200) loc = { lat: v.start_geo.lat, lng: v.start_geo.lng };
  } catch (_) {}
  if (!loc && home.address) {
    try {
      const q = encodeURIComponent(/co\b|colorado/i.test(home.address) ? home.address : `${home.address}, Durango, CO`);
      const j = await (await fetch(`https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?address=${q}&benchmark=Public_AR_Current&format=json`)).json();
      const m = j?.result?.addressMatches?.[0]?.coordinates;
      if (m) loc = { lat: +m.y.toFixed(4), lng: +m.x.toFixed(4) };
    } catch (_) {}
  }
  if (!loc) loc = (AREAS.find(([re]) => re.test(`${home.address} ${home.name}`)) || [0, DEFAULT])[1];
  cache.set('loc:' + home.id, loc);
  return loc;
}

const snowOf = (t) => { const m = String(t).match(/snow accumulation of (?:around |less than )?(\d+)(?: to (\d+))? inch/i); return m ? +(m[2] || m[1]) : (/less than (?:one|half an) inch/i.test(t) ? 0.5 : 0); };
const windOf = (s) => Math.max(0, ...String(s || '').match(/\d+/g)?.map(Number) || [0]);

// 7 days: { days:[{date,name,hi,lo,short,pop,snow,gust}], alerts:[{event,headline,severity,onset,ends}], flags:[text] }
export async function forecastAt({ lat, lng }) {
  const key = `${lat.toFixed(2)},${lng.toFixed(2)}`;
  const hit = cache.get(key); if (hit && Date.now() - hit.t < 30 * 60e3) return hit.v;
  const pt = await get(`https://api.weather.gov/points/${lat.toFixed(4)},${lng.toFixed(4)}`);
  const [fc, al] = await Promise.all([get(pt.properties.forecast), get(`https://api.weather.gov/alerts/active?point=${lat.toFixed(4)},${lng.toFixed(4)}`).catch(() => ({ features: [] }))]);
  const byDate = new Map();
  for (const p of fc.properties.periods || []) {
    const date = p.startTime.slice(0, 10);
    const d = byDate.get(date) || { date, name: p.isDaytime ? p.name : null, hi: null, lo: null, short: null, pop: 0, snow: 0, gust: 0 };
    if (p.isDaytime) { d.hi = p.temperature; d.short = p.shortForecast; d.name = p.name; } else { d.lo = p.temperature; if (!d.short) d.short = p.shortForecast; }
    d.pop = Math.max(d.pop, p.probabilityOfPrecipitation?.value || 0);
    d.snow += snowOf(p.detailedForecast);
    d.gust = Math.max(d.gust, windOf(p.windSpeed), +(String(p.detailedForecast).match(/gusts as high as (\d+)/i)?.[1] || 0));
    byDate.set(date, d);
  }
  const days = [...byDate.values()].slice(0, 7);
  // overnight low that belongs to a date is the night starting that date; fine for a weekly view
  const alerts = (al.features || []).map((f) => f.properties).filter((a) => a.status !== 'Test').map((a) => ({ event: a.event, headline: a.headline, severity: a.severity, onset: a.onset || a.effective, ends: a.ends || a.expires }));
  const flags = [];
  for (const a of alerts) flags.push(a.event);
  const snow = days.reduce((s, d) => s + d.snow, 0);
  if (snow >= 6) flags.push(`About ${Math.round(snow)} inches of snow this week`);
  const cold = days.filter((d) => d.lo != null && d.lo <= 0);
  if (cold.length) flags.push(`Below zero ${cold.length === 1 ? 'one night' : `${cold.length} nights`}, as low as ${Math.min(...cold.map((d) => d.lo))}°F`);
  const wind = days.filter((d) => d.gust >= 45);
  if (wind.length) flags.push(`Wind gusts to ${Math.max(...wind.map((d) => d.gust))} mph`);
  const v = { days, alerts, flags: [...new Set(flags)], at: new Date().toISOString() };
  cache.set(key, { t: Date.now(), v });
  return v;
}

export async function weatherFor(home) {
  try { return await forecastAt(await homeLocation(home)); } catch (err) { console.error('weather', home.name, err.message); return null; }
}

// Compact copy stored with a finished visit, so an old report shows the forecast from that week.
export const snapshot = (w) => (w ? { days: w.days.map(({ date, name, hi, lo, short, snow }) => ({ date, name, hi, lo, short, snow })), alerts: w.alerts.map(({ event, onset, ends }) => ({ event, onset, ends })), flags: w.flags } : null);

// Daily from the cron: if a storm, hard freeze or big wind is coming in the next 3 days at any Residence home,
// email Casey one note listing the homes, so post-storm checks and arrival prep get planned. Quiet otherwise.
export async function runWeatherWatch({ sendEmail, emailShell, esc, inbox, site }) {
  const homes = await db.select('res_homes', 'active=eq.true&order=name.asc').catch(() => []);
  if (!homes.length) return 0;
  const today = new Date().toLocaleDateString('en-CA', { timeZone: 'America/Denver' });
  const soon = new Date(Date.now() + 3 * 864e5).toISOString().slice(0, 10);
  const stays = await db.select('res_stays', `status=neq.cancelled&arrive=gte.${today}&arrive=lte.${new Date(Date.now() + 7 * 864e5).toISOString().slice(0, 10)}`).catch(() => []);
  const groups = new Map(); const arrivals = [];
  for (const h of homes) {
    const w = await weatherFor(h); if (!w) continue;
    const near = w.days.filter((d) => d.date <= soon);
    const notes = [...w.alerts.map((a) => `${a.event}${a.ends ? ` until ${new Date(a.ends).toLocaleString('en-US', { weekday: 'short', hour: 'numeric', timeZone: 'America/Denver' })}` : ''}`)];
    const snow = near.reduce((s, d) => s + d.snow, 0); if (snow >= 6) notes.push(`About ${Math.round(snow)}" of snow in the next 3 days`);
    const cold = near.filter((d) => d.lo != null && d.lo <= 0); if (cold.length) notes.push(`Low of ${Math.min(...cold.map((d) => d.lo))}°F`);
    const gust = Math.max(0, ...near.map((d) => d.gust)); if (gust >= 45) notes.push(`Gusts to ${gust} mph`);
    for (const st of stays.filter((x) => x.home_id === h.id)) {
      const d = w.days.find((x) => x.date === st.arrive);
      if (d && (d.snow >= 3 || (d.lo != null && d.lo <= 0) || /snow|storm/i.test(d.short || ''))) arrivals.push(`${h.name}: owners arrive ${d.name || st.arrive}, forecast ${d.hi ?? '–'}°/${d.lo ?? '–'}°, ${String(d.short || '').toLowerCase()}${d.snow ? `, about ${Math.round(d.snow)}" snow` : ''}`);
    }
    if (!notes.length) continue;
    const k = notes.join(' · ');
    groups.set(k, [...(groups.get(k) || []), h.name]);
  }
  if (!groups.size && !arrivals.length) return 0;
  const body = [...groups].map(([k, names]) => `<p style="margin:0 0 4px"><b>${esc(k)}</b></p><p style="margin:0 0 14px;color:#6F685F">${names.map(esc).join(', ')}</p>`).join('')
    + (arrivals.length ? `<p style="margin:14px 0 4px"><b>Arrivals in bad weather</b></p><ul style="margin:0;padding-left:18px">${arrivals.map((a) => `<li>${esc(a)}</li>`).join('')}</ul>` : '');
  await sendEmail({ to: inbox, subject: `Weather watch: ${[...groups.keys()][0] || 'arrivals in bad weather'}`.slice(0, 120),
    html: emailShell(`<p>From the National Weather Service for your Residence homes. Plan storm checks and arrival prep.</p>${body}<p><a href="${site}/admin">Open admin</a></p>`) });
  return groups.size + arrivals.length;
}
