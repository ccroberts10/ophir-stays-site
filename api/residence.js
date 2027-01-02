// Ophir Residence.
// POST (public form, no action): emails Casey the inquiry and thanks the requester. Nothing is stored.
// GET ?t=TOKEN: a member's private calendar (home + stays).
// POST { action: 'stay', t, ... }: member adds a stay; Casey and the owner get an email.
// POST { action: 'cancel', t, id }: member cancels a stay; Casey gets an email.
import { db, json, readBody, esc, sendEmail, emailShell, SITE } from './_lib.js';
import { CHECK_INSIDE, CHECK_OUTSIDE, PHOTO_SLOTS, REQUIRED_PHOTOS, RES_REQUESTS, putPhoto, signPhotos, problems, verdict, sendReport, nextStay } from './_visits.js';
import { weatherFor, snapshot } from './_weather.js';
import { viewJob, claimJob, finishJob } from './_dispatch.js';
export { RES_REQUESTS };

export const ASK_CATS = { house: 'The house', car: 'The car', around: 'Getting around', outdoors: 'Fishing, rides, skiing, golf', table: 'A table or a chef', errand: 'An errand', other: 'Something else' };
export const ASK_URG = { today: 'Today', week: 'This week', whenever: 'Whenever' };
export const ASK_STATUS = { new: 'Received', on_it: 'On it', done: 'Done', declined: 'Not something we can do' };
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

// ---------- Weekly visits (checker page /check?k=TOKEN, owner report /visit?t=HOME&v=VISIT) ----------
async function checkerFor(k) {
  if (!/^[a-f0-9]{20,64}$/.test(String(k || ''))) return null;
  return db.one('res_checkers', `token=eq.${k}&active=eq.true`).catch(() => null);
}
const geo = (g) => (g && isFinite(g.lat) && isFinite(g.lng) ? { lat: +(+g.lat).toFixed(5), lng: +(+g.lng).toFixed(5), acc: Math.round(+g.acc || 0) } : null);
const clean = (o, keys, n) => Object.fromEntries(keys.filter((k) => o && o[k] != null && String(o[k]).trim() !== '').map((k) => [k, clip(o[k], n)]));

async function checkerHome(req, res) {
  const c = await checkerFor(req.query.k);
  if (!c) return json(res, 404, { error: 'This checker link is not active. Text Casey.' });
  if (req.query.wx) {
    const h = await db.one('res_homes', `id=eq.${String(req.query.wx).replace(/[^0-9a-f-]/g, '')}`).catch(() => null);
    return json(res, 200, { weather: h ? await weatherFor(h) : null, next: h ? await nextStay(h.id) : null });
  }
  const [homes, open] = await Promise.all([db.select('res_homes', 'active=eq.true&plan=neq.rental&order=name.asc'), db.select('res_visits', `checker_id=eq.${c.id}&status=eq.open&order=started_at.desc&limit=5`)]);
  const last = await db.select('res_visits', `status=neq.open&order=started_at.desc&limit=300&select=home_id,started_at`);
  const lastBy = {}; for (const v of last) if (!lastBy[v.home_id]) lastBy[v.home_id] = v.started_at;
  return json(res, 200, { checker: { name: c.name },
    homes: homes.map((h) => ({ id: h.id, name: h.name, address: h.address, access_notes: h.access_notes || '', notes: h.notes || '', last: lastBy[h.id] || null })),
    open: open.map((v) => ({ id: v.id, home_id: v.home_id, started_at: v.started_at, photos: v.photos, readings: v.readings, items: v.items, notes: v.notes, asks: v.asks })),
    inside: CHECK_INSIDE, outside: CHECK_OUTSIDE, slots: PHOTO_SLOTS, required: REQUIRED_PHOTOS });
}

async function checkAction(b, res) {
  const c = await checkerFor(b.k);
  if (!c) return json(res, 404, { error: 'This checker link is not active. Text Casey.' });
  if (b.action === 'check_start') {
    const home = await db.one('res_homes', `id=eq.${String(b.home_id || '').replace(/[^0-9a-f-]/g, '')}&active=eq.true`).catch(() => null);
    if (!home) return json(res, 404, { error: 'Home not found' });
    const [v] = await db.insert('res_visits', [{ home_id: home.id, checker_id: c.id, start_geo: geo(b.geo) }]);
    return json(res, 200, { id: v.id, started_at: v.started_at });
  }
  const v = await db.one('res_visits', `id=eq.${String(b.visit_id || '').replace(/[^0-9a-f-]/g, '')}&checker_id=eq.${c.id}`).catch(() => null);
  if (!v) return json(res, 404, { error: 'Visit not found' });
  if (v.status !== 'open') return json(res, 400, { error: 'This visit is already finished.' });
  if (b.action === 'check_photo') {
    const slot = PHOTO_SLOTS.some(([k]) => k === b.slot) ? b.slot : 'extra';
    const path = `${v.home_id}/${v.id}/${slot}-${Date.now()}.jpg`;
    await putPhoto(path, b.data);
    const photos = [...(v.photos || []).filter((p) => slot === 'extra' || p.slot !== slot), { slot, path, label: clip(b.label, 80) || null, at: new Date().toISOString() }];
    await db.update('res_visits', `id=eq.${v.id}`, { photos });
    return json(res, 200, { ok: true, slot, count: photos.length });
  }
  if (b.action === 'check_save' || b.action === 'check_finish') {
    const keys = [...CHECK_INSIDE, ...CHECK_OUTSIDE].map(([k]) => k);
    const items = {}; for (const k of keys) { const x = b.items?.[k]; if (x && ['ok', 'problem', 'na'].includes(x.s)) items[k] = { s: x.s, note: clip(x.note, 400) }; }
    const asks = (Array.isArray(b.asks) ? b.asks : []).filter((a) => a && String(a.text || '').trim()).slice(0, 8).map((a) => ({ text: clip(a.text, 300), cost: clip(String(a.cost || '').replace(/[^0-9.,]/g, ''), 12) }));
    const patch = { readings: clean(b.readings, ['inside', 'setpoint', 'outside', 'hottub', 'snow'], 12), items, notes: clip(b.notes, 3000), asks };
    if (b.action === 'check_save') { await db.update('res_visits', `id=eq.${v.id}`, patch); return json(res, 200, { ok: true }); }
    const have = new Set((v.photos || []).map((p) => p.slot));
    const missingPhotos = REQUIRED_PHOTOS.filter((k) => !have.has(k));
    const unchecked = keys.filter((k) => !items[k]);
    if (missingPhotos.length || unchecked.length) return json(res, 400, { error: `Still needed: ${[...missingPhotos.map((k) => PHOTO_SLOTS.find(([s]) => s === k)[1] + ' photo'), ...(unchecked.length ? [`${unchecked.length} checklist item${unchecked.length > 1 ? 's' : ''}`] : [])].join(', ')}.` });
    const home = await db.one('res_homes', `id=eq.${v.home_id}`);
    const wx = snapshot(await weatherFor(home));
    if (wx) patch.readings = { ...patch.readings, wx };
    const done = { ...v, ...patch, finished_at: new Date().toISOString(), end_geo: geo(b.geo), status: 'review' };
    await db.update('res_visits', `id=eq.${v.id}`, { ...patch, finished_at: done.finished_at, end_geo: done.end_geo, status: 'review' });
    const [head] = verdict(done);
    let sent = false;
    if (home.auto_send && head === 'All well.' && !(done.asks || []).length) { try { await sendReport(done); sent = true; } catch (err) { console.error('auto report', err.message); } }
    try {
      const mins = Math.round((new Date(done.finished_at) - new Date(v.started_at)) / 60000);
      const probs = problems(done).map((p) => `<li>${esc(p.label)}: ${esc(p.note)}</li>`).join('');
      await sendEmail({ to: env('OWNER_INBOX'), subject: `${sent ? 'Sent' : 'Review'}: ${home.name} visit, ${head.replace('.', '')}`,
        html: emailShell(`<p><b>${esc(home.name)}</b> · ${esc(c.name)} · ${mins} minutes</p><p>${esc(head)} ${probs ? `</p><ul>${probs}</ul><p>` : ''}${(done.asks || []).length ? `${done.asks.length} item(s) need the owner's OK.` : ''}</p><p>${sent ? 'The report went to the owners automatically.' : 'Review it and send it from admin.'}</p><p><a href="${SITE}/admin">Open admin</a> · <a href="${SITE}/visit?t=${home.token}&v=${v.id}">See the report</a></p>`) });
    } catch (err) { console.error('visit notify', err.message); }
    return json(res, 200, { ok: true, sent });
  }
  return json(res, 400, { error: 'Unknown action' });
}

async function visitReport(req, res) {
  const home = await homeFor(req.query.t);
  const vid = String(req.query.v || '').replace(/[^0-9a-f-]/g, '');
  if (!home || !vid) return json(res, 404, { error: 'Report not found' });
  const v = await db.one('res_visits', `id=eq.${vid}&home_id=eq.${home.id}&status=neq.open`).catch(() => null);
  if (!v) return json(res, 404, { error: 'Report not found' });
  const checker = v.checker_id ? await db.one('res_checkers', `id=eq.${v.checker_id}`).catch(() => null) : null;
  const urls = await signPhotos((v.photos || []).map((p) => p.path), 60 * 60 * 6);
  const next = await nextStay(home.id);
  return json(res, 200, { next, home: { name: home.name, address: home.address }, checker: checker?.name || null,
    visit: { started_at: v.started_at, finished_at: v.finished_at, readings: v.readings, items: v.items, notes: v.notes, asks: v.asks, verdict: verdict(v), photos: (v.photos || []).map((p) => ({ slot: p.slot, label: p.label, at: p.at, url: urls[p.path] || null })) },
    inside: CHECK_INSIDE, outside: CHECK_OUTSIDE, slots: PHOTO_SLOTS });
}

async function calendar(req, res) {
  const home = await homeFor(req.query?.t);
  if (!home) return json(res, 404, { error: 'This link is not active. Text Casey at 970-779-8992.' });
  const since = new Date(Date.now() - 60 * 864e5).toISOString().slice(0, 10);
  const stays = await db.select('res_stays', `home_id=eq.${home.id}&status=neq.cancelled&depart=gte.${since}&order=arrive.asc&limit=60`);
  const reports = await db.select('res_visits', `home_id=eq.${home.id}&status=eq.sent&order=started_at.desc&limit=12&select=id,started_at,items,asks`).catch(() => []);
  const weather = await weatherFor(home);
  const asks = await db.select('res_asks', `home_id=eq.${home.id}&order=created_at.desc&limit=20`).catch(() => []);
  return json(res, 200, { asks: asks.map((x) => ({ id: x.id, at: x.created_at, category: ASK_CATS[x.category] || 'Something else', what: x.what, when: x.when_text, urgency: x.urgency, status: x.status, label: ASK_STATUS[x.status] || 'Received', reply: x.reply })), weather, reports: reports.map((v) => ({ id: v.id, at: v.started_at, verdict: verdict(v)[0] })), home: { name: home.name, owners: home.owners, plan: home.plan }, contact: { name: home.owners || '', email: String(home.email || '').split(',')[0].trim() }, stays: stays.map((s) => ({ id: s.id, arrive: s.arrive, depart: s.depart, arrive_time: s.arrive_time, travel: s.travel, guests: s.guests, requests: s.requests, notes: s.notes, status: s.status })) });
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
  const rental = home.plan === 'rental', brand = rental ? 'Ophir Stays' : 'Ophir Residence';
  const hostaway = rental ? `<p style="color:#A8532A"><b>Rental home: make sure these dates are blocked in Hostaway.</b></p>` : '';
  const soon = days <= 3 ? `<p style="color:#A8532A"><b>Short notice: arriving in ${days <= 0 ? 'less than a day' : days === 1 ? 'one day' : `${days} days`}.</b></p>` : '';
  try {
    await sendEmail({ to: env('OWNER_INBOX'), replyTo: home.email?.split(',')[0]?.trim() || undefined, subject: `Owner stay: ${home.name}, ${nice(b.arrive)} to ${nice(b.depart)}`,
      html: emailShell(`<p style="font-size:15px;margin:0 0 6px"><b>${esc(home.name)}</b> · ${esc(home.address || '')}</p>${hostaway}${soon}<table style="font-size:14px">${rows}</table><p style="margin-top:16px"><a href="${SITE}/admin">Open admin</a></p>`) });
  } catch (err) { console.error('res stay notify', err.message); }
  if (home.email) {
    try {
      const to = home.email.split(',').map((x) => x.trim()).filter(Boolean);
      await sendEmail({ to, replyTo: env('OWNER_INBOX'), subject: `Got it: ${nice(b.arrive)} to ${nice(b.depart)}`,
        html: emailShell(`<p>${esc(home.owners || 'Hello')},</p><p>Thank you. Here's what I have for your stay. I'll confirm everything within a day${days <= 3 ? ', and since it\'s soon I\'ll call or text today' : ''}.</p><table style="font-size:14px">${rows}</table><p>To change anything, reply here or update it on <a href="${SITE}/my-home?t=${home.token}">your private page</a>.${rental ? ' If you haven\'t yet, block these dates in your owner portal so no guest can book them.' : ''}</p><p>Casey Roberts<br>${brand} · 970-779-8992</p>`) });
    } catch (err) { console.error('res stay ack', err.message); }
  }
  return json(res, 200, { ok: true, id: st.id });
}

async function addAsk(b, res) {
  const home = await homeFor(b.t);
  if (!home) return json(res, 404, { error: 'This link is not active. Text Casey at 970-779-8992.' });
  const what = clip(b.what, 2000);
  if (what.length < 3) return json(res, 400, { error: 'Tell us what you need.' });
  const category = ASK_CATS[b.category] ? b.category : 'other';
  const urgency = ASK_URG[b.urgency] ? b.urgency : 'week';
  const row = { home_id: home.id, category, what, when_text: clip(b.when, 200), urgency };
  let saved = null;
  try { [saved] = await db.insert('res_asks', [row]); } catch (err) { console.error('res ask save', err.message); }
  const urgent = urgency === 'today';
  const rows = [['Home', `${home.name}${home.address ? ' · ' + home.address : ''}`], ['From', home.owners || ''], ['About', ASK_CATS[category]], ['Needed', ASK_URG[urgency]], ['When', row.when_text], ['Request', what]]
    .filter(([, v]) => v).map(([k, v]) => `<tr><td style="padding:5px 14px 5px 0;color:#6F685F;vertical-align:top">${k}</td><td style="padding:5px 0">${esc(v).replace(/\n/g, '<br>')}</td></tr>`).join('');
  await sendEmail({ to: env('OWNER_INBOX'), replyTo: home.email?.split(',')[0]?.trim() || undefined, subject: `${urgent ? 'TODAY · ' : ''}Ask: ${home.name}, ${ASK_CATS[category].toLowerCase()}`,
    html: emailShell(`${urgent ? '<p style="color:#A8532A"><b>Needed today. Reply within 30 minutes.</b></p>' : ''}<table style="font-size:14px">${rows}</table><p style="margin-top:16px"><a href="${SITE}/admin">Open admin</a> to mark it On it or Done, with a note.</p>`) });
  if (home.email) {
    try {
      const to = home.email.split(',').map((x) => x.trim()).filter(Boolean);
      await sendEmail({ to, replyTo: env('OWNER_INBOX'), subject: 'Got it', html: emailShell(`<p>${esc(home.owners || 'Hello')},</p><p>I have your request${urgent ? ' and will be back to you shortly' : ' and will be back to you within the day'}, between 7am and 10pm. You can see where it stands on your home page.</p><p style="color:#6F685F">${esc(what).replace(/\n/g, '<br>')}</p><p>Casey</p>`) });
    } catch (err) { console.error('res ask ack', err.message); }
  }
  return json(res, 200, { ok: true, id: saved?.id || null });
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
const PLANS = { firstcheck: 'A free first check of the home', watch: 'Watch ($395 a month)', residence: 'Residence ($895 a month)', summer: 'Summer Watch ($295 a month, May to October)', newowner: 'New owner setup ($1,500)' };

export default async function handler(req, res) {
  if (req.method === 'GET') { try { if (req.query?.j) { const r = await viewJob(req.query); return json(res, r.status, r.body); } if (req.query?.k) return await checkerHome(req, res); if (req.query?.v) return await visitReport(req, res); return await calendar(req, res); } catch (err) { console.error('res cal', err.message); return json(res, 500, { error: 'Could not load your calendar' }); } }
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed' });
  let b;
  try { b = readBody(req); } catch (_) { return json(res, 400, { error: 'Invalid request' }); }
  if (String(b.action || '').startsWith('check_')) {
    try { return await checkAction(b, res); } catch (err) { console.error('res', b.action, err.message); return json(res, 500, { error: err.message.startsWith('Photo') ? err.message : 'Something went wrong. Try again, or text Casey.' }); }
  }
  if (b.action === 'job_claim' || b.action === 'job_done') {
    try { const r = b.action === 'job_claim' ? await claimJob(b) : await finishJob(b); return json(res, r.status, r.body); } catch (err) { console.error('job', err.message); return json(res, 500, { error: 'Something went wrong. Text Casey at 970-779-8992.' }); }
  }
  if (b.action === 'ask') {
    try { return await addAsk(b, res); } catch (err) { console.error('res ask', err.message); return json(res, 500, { error: 'Something went wrong. Text Casey at 970-779-8992.' }); }
  }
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
