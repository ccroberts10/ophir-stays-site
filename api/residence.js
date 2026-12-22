// Ophir Residence.
// POST (public form, no action): emails Casey the inquiry and thanks the requester. Nothing is stored.
// GET ?t=TOKEN: a member's private calendar (home + stays).
// POST { action: 'stay', t, ... }: member adds a stay; Casey and the owner get an email.
// POST { action: 'cancel', t, id }: member cancels a stay; Casey gets an email.
import { db, json, readBody, esc, sendEmail, emailShell, SITE } from './_lib.js';

// What owners can ask for. Keys are stored; labels go in emails. Prices: house work at invoice + 15%,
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
const REQ_KEYS = new Map(RES_REQUESTS.map(([k, l]) => [k, l]));
const DETAIL_KEYS = { groceries: 'Grocery list', ski: 'Skiers, sizes and days', bike: 'Riders and days', ride: 'Flight and pickup', dinner: 'Nights and places', chef: 'Night and party', activity: 'What and when' };
const isDate = (x) => /^\d{4}-\d{2}-\d{2}$/.test(String(x || ''));
const nice = (x) => new Date(`${x}T12:00:00Z`).toLocaleDateString('en-US', { weekday: 'short', month: 'long', day: 'numeric', timeZone: 'UTC' });
const today = () => new Date().toLocaleDateString('en-CA', { timeZone: 'America/Denver' });
const tableRows = (rows) => rows.filter(([, v]) => v).map(([k, v]) => `<tr><td style="padding:5px 14px 5px 0;color:#6F685F;vertical-align:top;white-space:nowrap">${esc(k)}</td><td style="padding:5px 0">${esc(v).replace(/\n/g, '<br>')}</td></tr>`).join('');

export function stayRows(st) {
  const r = st.requests || {};
  const asks = (r.items || []).filter((k) => REQ_KEYS.has(k)).map((k) => [REQ_KEYS.get(k), (r.details || {})[k] || 'Yes']);
  return [['Arriving', `${nice(st.arrive)}${st.arrive_time ? `, ${st.arrive_time}` : ''}`], ['Leaving', nice(st.depart)], ['Getting here', st.travel], ['Who', st.guests], ...asks, ['Notes', st.notes]];
}

async function homeFor(t) {
  if (!/^[a-f0-9]{20,64}$/.test(String(t || ''))) return null;
  return db.one('res_homes', `token=eq.${t}&active=eq.true`).catch(() => null);
}

async function calendar(req, res) {
  const home = await homeFor(req.query?.t);
  if (!home) return json(res, 404, { error: 'This link is not active. Text Casey at 970-779-8992.' });
  const since = new Date(Date.now() - 60 * 864e5).toISOString().slice(0, 10);
  const stays = await db.select('res_stays', `home_id=eq.${home.id}&status=neq.cancelled&depart=gte.${since}&order=arrive.asc&limit=60`);
  return json(res, 200, { home: { name: home.name, owners: home.owners, plan: home.plan }, contact: { name: home.owners || '', email: String(home.email || '').split(',')[0].trim() }, stays: stays.map((s) => ({ id: s.id, arrive: s.arrive, depart: s.depart, arrive_time: s.arrive_time, travel: s.travel, guests: s.guests, requests: s.requests, notes: s.notes, status: s.status })) });
}

async function addStay(b, res) {
  const home = await homeFor(b.t);
  if (!home) return json(res, 404, { error: 'This link is not active. Text Casey at 970-779-8992.' });
  if (!isDate(b.arrive) || !isDate(b.depart) || b.depart < b.arrive) return json(res, 400, { error: 'Please pick the day you arrive and the day you leave.' });
  if (b.arrive < today()) return json(res, 400, { error: 'That arrival date has passed.' });
  const items = [...new Set((Array.isArray(b.items) ? b.items : []).filter((k) => REQ_KEYS.has(k)))];
  const details = {};
  for (const k of Object.keys(DETAIL_KEYS)) if (items.includes(k) && b.details?.[k]) details[k] = clip(b.details[k], 1500);
  const row = { home_id: home.id, arrive: b.arrive, depart: b.depart, arrive_time: clip(b.arrive_time, 80), travel: clip(b.travel, 300), guests: clip(b.guests, 300), requests: { items, details }, notes: clip(b.notes, 2000) };
  const [st] = await db.insert('res_stays', [row]);
  const days = Math.round((new Date(`${b.arrive}T12:00:00Z`) - new Date(`${today()}T12:00:00Z`)) / 864e5);
  const rows = tableRows(stayRows(st));
  const soon = days <= 3 ? `<p style="color:#A8532A"><b>Short notice: arriving in ${days <= 0 ? 'less than a day' : days === 1 ? 'one day' : `${days} days`}.</b></p>` : '';
  try {
    await sendEmail({ to: env('OWNER_INBOX'), replyTo: home.email?.split(',')[0]?.trim() || undefined, subject: `Owner stay: ${home.name}, ${nice(b.arrive)} to ${nice(b.depart)}`,
      html: emailShell(`<p style="font-size:15px;margin:0 0 6px"><b>${esc(home.name)}</b> · ${esc(home.address || '')}</p>${soon}<table style="font-size:14px">${rows}</table><p style="margin-top:16px"><a href="${SITE}/admin">Open admin</a></p>`) });
  } catch (err) { console.error('res stay notify', err.message); }
  if (home.email) {
    try {
      const to = home.email.split(',').map((x) => x.trim()).filter(Boolean);
      await sendEmail({ to, replyTo: env('OWNER_INBOX'), subject: `Got it: ${nice(b.arrive)} to ${nice(b.depart)}`,
        html: emailShell(`<p>${esc(home.owners || 'Hello')},</p><p>Thank you. Here's what I have for your stay. I'll confirm everything within a day${days <= 3 ? ', and since it\'s soon I\'ll call or text today' : ''}.</p><table style="font-size:14px">${rows}</table><p>To change anything, reply here or update it on <a href="${SITE}/my-home?t=${home.token}">your calendar</a>.</p><p>Casey Roberts<br>Ophir Residence · 970-779-8992</p>`) });
    } catch (err) { console.error('res stay ack', err.message); }
  }
  return json(res, 200, { ok: true, id: st.id });
}

async function cancelStay(b, res) {
  const home = await homeFor(b.t);
  if (!home || !/^[0-9a-f-]{36}$/.test(String(b.id || ''))) return json(res, 404, { error: 'Not found' });
  const st = await db.one('res_stays', `id=eq.${b.id}&home_id=eq.${home.id}`).catch(() => null);
  if (!st) return json(res, 404, { error: 'Not found' });
  await db.update('res_stays', `id=eq.${st.id}`, { status: 'cancelled' });
  try { await sendEmail({ to: env('OWNER_INBOX'), subject: `Cancelled: ${home.name}, ${nice(st.arrive)} to ${nice(st.depart)}`, html: emailShell(`<p><b>${esc(home.name)}</b> cancelled their stay, ${nice(st.arrive)} to ${nice(st.depart)}. Cancel anything already booked for it.</p>`) }); } catch (err) { console.error('res cancel', err.message); }
  return json(res, 200, { ok: true });
}

const clip = (s, n) => String(s ?? '').trim().slice(0, n);
const env = (k) => (process.env[k] || '').trim();
const PLANS = { watch: 'Watch ($395 a month)', residence: 'Residence ($895 a month)' };

export default async function handler(req, res) {
  if (req.method === 'GET') { try { return await calendar(req, res); } catch (err) { console.error('res cal', err.message); return json(res, 500, { error: 'Could not load your calendar' }); } }
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed' });
  let b;
  try { b = readBody(req); } catch (_) { return json(res, 400, { error: 'Invalid request' }); }
  if (b.action === 'stay' || b.action === 'cancel') {
    try { return await (b.action === 'stay' ? addStay(b, res) : cancelStay(b, res)); } catch (err) { console.error('res', b.action, err.message); return json(res, 500, { error: 'Something went wrong. Text Casey at 970-779-8992.' }); }
  }
  if (b.website) return json(res, 200, { ok: true }); // honeypot
  const d = {
    name: clip(b.name, 120), email: clip(b.email, 160).toLowerCase(), phone: clip(b.phone, 40), address: clip(b.address, 200),
    plan: PLANS[b.plan] || 'Not sure yet', visits: clip(b.visits, 60), current_care: clip(b.current_care, 60), source: clip(b.source, 120), notes: clip(b.notes, 2000),
  };
  if (!d.name || !d.address || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(d.email)) {
    return json(res, 400, { error: 'Please add your name, email and the home address or neighborhood.' });
  }
  const rows = [['From', d.name], ['Email', d.email], ['Phone', d.phone], ['Home', d.address], ['Interested in', d.plan], ['Here', d.visits],
    ['Looked after by', d.current_care], ['Heard about us', d.source], ['Notes', d.notes]]
    .map(([k, v]) => `<tr><td style="padding:5px 14px 5px 0;color:#6F685F;vertical-align:top">${k}</td><td style="padding:5px 0">${esc(v) || '—'}</td></tr>`).join('');
  try {
    await sendEmail({ to: env('OWNER_INBOX'), replyTo: d.email, subject: `Residence inquiry: ${d.address}`, html: emailShell(`<p style="font-size:15px;margin:0 0 12px"><b>Ophir Residence inquiry</b></p><table style="font-size:14px">${rows}</table>`) });
  } catch (err) { console.error('residence notify', err.message); return json(res, 502, { error: 'Could not send' }); }
  try {
    const first = d.name.split(/\s+/)[0];
    await sendEmail({ to: d.email, replyTo: env('OWNER_INBOX'), subject: 'Your note to Ophir Residence',
      html: emailShell(`<p>${esc(first)},</p><p>Thank you for your note about ${esc(d.address)}. I'll be in touch within a day to set up a walk-through, in person or on video, whichever is easier for you.</p><p>If there's anything about the home I should know first, just reply to this email.</p><p>Casey Roberts<br>Ophir Stays · 970-779-8992</p>`) });
  } catch (err) { console.error('residence ack', err.message); }
  return json(res, 200, { ok: true });
}
