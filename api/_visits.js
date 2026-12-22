// Ophir Residence weekly visits: checklist, photo storage, report email. Used by api/residence.js and api/admin.js.
import { db, esc, sendEmail, emailShell, SITE } from './_lib.js';

const env = (k) => (process.env[k] || '').trim();
export const BUCKET = 'visit-photos';

// What owners can ask for. Keys are stored; labels go in emails. Prices: house work at invoice + 10%,
// trip add-ons at the partner's price with no markup.
export const RES_REQUESTS = [
  ['ready', 'Home warmed up and ready', 'house'],
  ['plow', 'Driveway and walks plowed', 'house'],
  ['hottub', 'Hot tub hot', 'house'],
  ['groceries', 'Groceries stocked', 'house'],
  ['firewood', 'Firewood stacked', 'house'],
  ['flowers', 'Fresh flowers', 'house'],
  ['midclean', 'A clean partway through the stay', 'house'],
  ['ski', 'Ski or snowboard rentals', 'trip'],
  ['bike', 'Bike rentals', 'trip'],
  ['ride', 'Airport ride', 'trip'],
  ['dinner', 'Dinner reservations', 'trip'],
  ['chef', 'A private chef night', 'trip'],
  ['activity', 'Guides, lessons, tee times or tours', 'trip'],
];


export const CHECK_INSIDE = [
  ['heat', 'Heat on and holding at the setting'], ['water_heater', 'Water heater, pan and fittings'], ['sinks', 'Under every sink and toilet'],
  ['drains', 'Drains run, traps refilled'], ['fridge', 'Fridge and freezer cold'], ['detectors', 'Smoke and CO detectors'],
  ['pests', 'No pests, odors or new marks'], ['lights', 'Lights and timers working'],
];
export const CHECK_OUTSIDE = [
  ['doors', 'Doors, locks and windows'], ['roof', 'Roof line, gutters and ice from the ground'], ['decks', 'Decks and entries cleared of snow'],
  ['gas', 'Gas meter and vents clear'], ['driveway', 'Driveway plowed and passable'], ['packages', 'Mail and packages brought in'],
];
export const PHOTO_SLOTS = [['thermostat', 'Thermostat'], ['meter', 'Water meter'], ['heater', 'Water heater'], ['sinks', 'Under sinks'], ['driveway', 'Driveway'], ['hottub', 'Hot tub']];
export const REQUIRED_PHOTOS = ['thermostat', 'meter', 'heater', 'sinks', 'driveway'];
const LABEL = Object.fromEntries([...CHECK_INSIDE, ...CHECK_OUTSIDE, ...PHOTO_SLOTS]);
const REQ_LABEL = Object.fromEntries(RES_REQUESTS.map(([k, l]) => [k, l]));

// The owner's next stay from their calendar, for the report. Only what they asked for and whether Casey confirmed it.
export async function nextStay(homeId) {
  const today = new Date().toLocaleDateString('en-CA', { timeZone: 'America/Denver' });
  const [s] = await db.select('res_stays', `home_id=eq.${homeId}&status=neq.cancelled&depart=gte.${today}&order=arrive.asc&limit=1`).catch(() => []);
  if (!s) return null;
  const r = s.requests || {};
  return { arrive: s.arrive, depart: s.depart, arrive_time: s.arrive_time || '', confirmed: s.status === 'confirmed',
    items: (r.items || []).filter((k) => REQ_LABEL[k]).map((k) => ({ label: REQ_LABEL[k], detail: (r.details || {})[k] || '' })) };
}
const dayName = (d) => new Date(`${d}T12:00:00Z`).toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' });

function storeHeaders(extra = {}) {
  const key = env('SUPABASE_SECRET_KEY');
  const h = { apikey: key, ...extra };
  if (!key.startsWith('sb_')) h.Authorization = `Bearer ${key}`;
  return h;
}
const storeBase = () => `${env('SUPABASE_URL').replace(/\/$/, '')}/storage/v1`;

export async function putPhoto(path, b64) {
  const buf = Buffer.from(String(b64).replace(/^data:image\/\w+;base64,/, ''), 'base64');
  if (buf.length < 1000 || buf.length > 4_000_000) throw new Error('Photo is too small or too large');
  const r = await fetch(`${storeBase()}/object/${BUCKET}/${path}`, { method: 'POST', headers: storeHeaders({ 'Content-Type': 'image/jpeg', 'x-upsert': 'true' }), body: buf });
  if (!r.ok) throw new Error(`Photo upload failed (${r.status}): ${(await r.text()).slice(0, 160)}`);
  return path;
}

export async function signPhotos(paths, seconds = 60 * 60 * 24 * 7) {
  if (!paths.length) return {};
  const r = await fetch(`${storeBase()}/object/sign/${BUCKET}`, { method: 'POST', headers: storeHeaders({ 'Content-Type': 'application/json' }), body: JSON.stringify({ expiresIn: seconds, paths }) });
  if (!r.ok) return {};
  const out = {};
  for (const x of await r.json()) if (x.signedURL) out[x.path] = `${storeBase()}${x.signedURL}`;
  return out;
}

export function problems(v) {
  return Object.entries(v.items || {}).filter(([, x]) => x && x.s === 'problem').map(([k, x]) => ({ k, label: LABEL[k] || k, note: x.note || '' }));
}
export function verdict(v) {
  const p = problems(v).length, a = (v.asks || []).length;
  if (!p && !a) return ['All well.', 'Heat holding, water dry, nothing changed since last week.'];
  if (!p) return ['All well.', `One ${a > 1 ? 'or two small items need' : 'small item needs'} your OK below.`];
  return ['Needs attention.', `We found ${p === 1 ? 'one thing' : `${p} things`} to look at. Details and what we suggest are below.`];
}
const fmtDate = (iso) => new Date(iso).toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'America/Denver' });
const fmtTime = (iso) => new Date(iso).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: 'America/Denver' });

export function reportLink(home, v) { return `${SITE}/visit?t=${home.token}&v=${v.id}`; }

export function wxHtml(wx) {
  if (!wx || !wx.days?.length) return '';
  const flags = (wx.flags || []).map((f) => `<li>${esc(f)}</li>`).join('');
  const cells = wx.days.slice(0, 7).map((d) => `<td style="padding:6px 4px;text-align:center;border-top:1px solid #EEE8DF;font-family:Arial,sans-serif;font-size:12px;vertical-align:top"><b style="font-weight:600">${esc(new Date(`${d.date}T12:00:00Z`).toLocaleDateString('en-US', { weekday: 'short', timeZone: 'UTC' }))}</b><br>${d.hi ?? '–'}° / ${d.lo ?? '–'}°<br><span style="color:#6F685F">${esc(shortWx(d.short))}${d.snow ? `<br>${d.snow < 1 ? '<1' : Math.round(d.snow)}" snow` : ''}</span></td>`).join('');
  return `<p style="margin:18px 0 6px"><b>This week at the house</b></p>${flags ? `<ul style="margin:0 0 8px;padding-left:18px;color:#A8532A">${flags}</ul>` : ''}<table style="width:100%;border-collapse:collapse"><tr>${cells}</tr></table>`;
}
export const shortWx = (t) => String(t || '').replace(/Chance /g, '').replace(/ then .*/, '').replace(/Slight /g, '').slice(0, 22);
export function stayHtml(n, wx) {
  if (!n) return '';
  const day = (wx?.days || []).find((d) => d.date === n.arrive);
  const items = n.items.map((i) => `<li>${esc(i.label)}${i.detail ? `: <span style="color:#6F685F">${esc(i.detail)}</span>` : ''}</li>`).join('');
  return `<p style="margin:18px 0 6px"><b>Your next stay</b></p><p style="margin:0">Arriving ${esc(dayName(n.arrive))}${n.arrive_time ? `, ${esc(n.arrive_time)}` : ''}, leaving ${esc(dayName(n.depart))}. <span style="color:${n.confirmed ? '#3F5E3A' : '#A8532A'}">${n.confirmed ? 'Confirmed.' : 'Received. Casey will confirm.'}</span></p>${day ? `<p style="margin:4px 0 0;color:#6F685F">Forecast that day: ${day.hi ?? '–'}° / ${day.lo ?? '–'}°, ${esc(String(day.short || '').toLowerCase())}.</p>` : ''}${items ? `<ul style="margin:6px 0 0;padding-left:18px">${items}</ul>` : ''}`;
}

export async function reportEmail(home, v, checkerName) {
  const [head, line] = verdict(v);
  const r = v.readings || {};
  const kv = [['Inside', r.inside && `${r.inside}°F`], ['Set to', r.setpoint && `${r.setpoint}°F`], ['Outside', r.outside && `${r.outside}°F`], ['Hot tub', r.hottub && `${r.hottub}°F`], ['New snow', r.snow && `${r.snow} in`]].filter(([, x]) => x);
  const urls = await signPhotos((v.photos || []).map((p) => p.path), 60 * 60 * 24 * 365);
  const thumbs = (v.photos || []).slice(0, 3).map((p) => urls[p.path] ? `<td style="padding:3px;width:33%;vertical-align:top"><img src="${urls[p.path]}" width="160" style="width:100%;max-width:160px;height:auto;display:block;border:1px solid #E7E1D6"><div style="font-size:11px;color:#6F685F;font-family:Arial,sans-serif;margin-top:3px">${esc(LABEL[p.slot] || p.label || 'Photo')}</div></td>` : '').filter(Boolean);
  const rows = []; for (let i = 0; i < thumbs.length; i += 3) rows.push(`<tr>${thumbs.slice(i, i + 3).join('')}</tr>`);
  const probs = problems(v).map((p) => `<li><b>${esc(p.label)}:</b> ${esc(p.note)}</li>`).join('');
  const asks = (v.asks || []).map((a) => `<li>${esc(a.text)}${a.cost ? `, about $${esc(a.cost)}` : ''}</li>`).join('');
  const html = emailShell(`
    <p style="font-size:13px;color:#6F685F;margin:0 0 4px;font-family:Arial,sans-serif">${esc(fmtDate(v.finished_at || v.started_at))} · ${esc(fmtTime(v.started_at))} to ${esc(fmtTime(v.finished_at || v.started_at))}</p>
    <h2 style="font-weight:400;font-size:22px;margin:0 0 14px">${esc(home.name)}</h2>
    <div style="background:${head === 'All well.' ? '#EEF3EC' : '#FBF3EE'};border:1px solid ${head === 'All well.' ? '#CFDCCB' : '#E9D3C4'};padding:12px 14px;margin-bottom:14px"><b style="font-size:17px;color:${head === 'All well.' ? '#3F5E3A' : '#A8532A'}">${head}</b> <span style="font-size:14px">${esc(line)}</span></div>
    ${kv.length ? `<p style="font-size:14px;font-family:Arial,sans-serif">${kv.map(([k, x]) => `${k} <b>${esc(x)}</b>`).join(' &nbsp;·&nbsp; ')}</p>` : ''}
    ${rows.length ? `<table style="width:100%;border-collapse:collapse;margin:6px 0 10px">${rows.join('')}</table>` : ''}
    ${probs ? `<p style="margin:14px 0 4px"><b>What we found</b></p><ul style="margin:0;padding-left:18px">${probs}</ul>` : ''}
    ${v.notes ? `<p style="margin:14px 0 4px"><b>Notes</b></p><p style="margin:0">${esc(v.notes).replace(/\n/g, '<br>')}</p>` : ''}
    ${asks ? `<div style="border:1px solid #E9D3C4;background:#FBF3EE;padding:12px 14px;margin-top:14px"><b style="color:#A8532A">Needs your OK</b><ul style="margin:6px 0 0;padding-left:18px">${asks}</ul><p style="margin:8px 0 0;font-size:14px">Reply YES and we'll take care of it.</p></div>` : ''}
    ${wxHtml(v.readings?.wx)}
    ${stayHtml(await nextStay(home.id), v.readings?.wx)}
    <p style="margin-top:18px"><a href="${reportLink(home, v)}" style="color:#B4572B">See the full report and every photo</a></p>
    <p style="margin-top:14px">${esc(checkerName || 'Ophir Residence')}<br>Ophir Residence · 970-779-8992</p>`);
  return { subject: `${home.name}: ${head.replace('.', '')}, ${fmtDate(v.finished_at || v.started_at)}`, html };
}

export async function sendReport(v) {
  const home = await db.one('res_homes', `id=eq.${v.home_id}`);
  const checker = v.checker_id ? await db.one('res_checkers', `id=eq.${v.checker_id}`).catch(() => null) : null;
  const to = String(home.email || '').split(',').map((x) => x.trim()).filter(Boolean);
  if (!to.length) throw new Error('This home has no owner email');
  const { subject, html } = await reportEmail(home, v, checker?.name);
  await sendEmail({ to, replyTo: env('OWNER_INBOX'), subject, html });
  await db.update('res_visits', `id=eq.${v.id}`, { status: 'sent', sent_at: new Date().toISOString() });
  return to;
}
