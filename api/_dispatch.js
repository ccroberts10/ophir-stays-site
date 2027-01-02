// Vendor dispatch: Casey posts a job, every active vendor in that trade gets a claim link, the first to claim gets it.
import crypto from 'node:crypto';
import { db, esc, sendEmail, emailShell, SITE } from './_lib.js';

export const TRADES = { handyman: 'Handyman', snow: 'Snow and roof', plow: 'Plowing', cleaning: 'Cleaning', hottub: 'Hot tub', hvac: 'Heating and AC', plumbing: 'Plumbing', electrical: 'Electrical', photo: 'Photography', chef: 'Private chef', driver: 'Driver', guide: 'Guide', car: 'Car care', other: 'Other' };
export const FALLBACK_HOURS = 4;
const tok = () => crypto.randomBytes(18).toString('base64url');
const clip = (s, n) => String(s ?? '').trim().slice(0, n);
const inbox = () => (process.env.OWNER_INBOX || '').trim();
const uuid = (s) => String(s || '').replace(/[^0-9a-f-]/gi, '');
const br = (s) => esc(s).replace(/\n/g, '<br>');
const jobUrl = (j, v) => `${SITE}/job?j=${j.token}&v=${v.token}`;

export function publicJob(j, vendor) {
  const mine = vendor && j.vendor_id === vendor.id;
  return { trade: TRADES[j.trade] || 'Job', kind: j.kind, title: j.title, details: j.details, area: j.area, window: j.window_text, pay: j.pay_text,
    status: j.status, mine, address: mine ? j.address : null, access: mine ? j.access_note : null, done_note: mine ? j.done_note : null };
}

export async function saveVendor(b) {
  const trades = (Array.isArray(b.trades) ? b.trades : []).filter((t) => TRADES[t]);
  const row = { name: clip(b.name, 120), company: clip(b.company, 120) || null, email: clip(b.email, 200).toLowerCase(), phone: clip(b.phone, 40) || null, trades, active: b.active !== false, insured: !!b.insured, notes: clip(b.notes, 1000) || null };
  if (!row.name || !row.email.includes('@')) throw new Error('A vendor needs a name and an email.');
  if (b.id) { const [v] = await db.update('vendors', `id=eq.${uuid(b.id)}`, row); return v; }
  const [v] = await db.insert('vendors', [{ ...row, token: tok() }]); return v;
}

export async function postJob(b) {
  if (!TRADES[b.trade]) throw new Error('Pick a trade.');
  const row = { trade: b.trade, kind: b.kind === 'quote' ? 'quote' : 'fixed', title: clip(b.title, 160), details: clip(b.details, 3000) || null, area: clip(b.area, 120) || null,
    window_text: clip(b.window, 200) || null, pay_text: clip(b.pay, 120) || null, address: clip(b.address, 300) || null, access_note: clip(b.access, 500) || null,
    home_id: b.home_id ? uuid(b.home_id) : null, ask_id: b.ask_id ? uuid(b.ask_id) : null, token: tok() };
  if (!row.title) throw new Error('Give the job a short title.');
  if (row.kind === 'fixed' && !row.pay_text) throw new Error('Fixed-price jobs need the pay.');
  const [j] = await db.insert('jobs', [row]);
  const sent = await alertVendors(j);
  return { job: j, sent };
}

export async function alertVendors(j) {
  const vendors = (await db.select('vendors', `active=eq.true&trades=cs.{${j.trade}}`)).filter((v) => v.email);
  const head = `${TRADES[j.trade]}${j.area ? ', ' + j.area : ''}${j.window_text ? ', ' + j.window_text : ''}`;
  for (const v of vendors) {
    try {
      await sendEmail({ to: v.email, replyTo: inbox(), subject: `New job: ${j.title}${j.pay_text && j.kind === 'fixed' ? ' · ' + j.pay_text : ''}`,
        html: emailShell(`<p>Hi ${esc(v.name.split(' ')[0])},</p><p><b>${esc(j.title)}</b><br>${esc(head)}</p>${j.details ? `<p>${br(j.details)}</p>` : ''}<p>${j.kind === 'quote' ? 'Claim it to quote. Send your price after you look.' : `Pays <b>${esc(j.pay_text)}</b>.`} First to claim gets it.</p><p><a href="${jobUrl(j, v)}" style="display:inline-block;background:#2A2826;color:#F8F1E6;padding:12px 22px;text-decoration:none;letter-spacing:.14em;font-size:13px">CLAIM THIS JOB</a></p><p style="color:#6F685F;font-size:13px">The address and access details appear once you claim. Casey Roberts, Ophir Stays, 970-779-8992</p>`) });
    } catch (e) { console.error('job alert', v.email, e.message); }
  }
  await db.update('jobs', `id=eq.${j.id}`, { alerted_at: new Date().toISOString() });
  return vendors.length;
}

async function load(jt, vt) {
  const j = await db.one('jobs', `token=eq.${encodeURIComponent(String(jt || ''))}`);
  const v = vt ? await db.one('vendors', `token=eq.${encodeURIComponent(String(vt))}&active=eq.true`) : null;
  return { j, v };
}

export async function viewJob(q) {
  const { j, v } = await load(q.j, q.v);
  if (!j || !v) return { status: 404, body: { error: 'This job link is not active. Text Casey at 970-779-8992.' } };
  if (!v.trades.includes(j.trade)) return { status: 403, body: { error: 'This job is for another trade.' } };
  return { status: 200, body: { job: publicJob(j, v), vendor: v.name } };
}

export async function claimJob(b) {
  const { j, v } = await load(b.j, b.v);
  if (!j || !v || !v.trades.includes(j.trade)) return { status: 404, body: { error: 'This job link is not active.' } };
  if (j.status !== 'open') return { status: 409, body: { error: j.vendor_id === v.id ? 'You already have this job.' : 'Someone already claimed this one. Thanks for jumping on it.', job: publicJob(j, v) } };
  const now = new Date().toISOString();
  const rows = await db.update('jobs', `id=eq.${j.id}&status=eq.open`, { status: 'claimed', vendor_id: v.id, claimed_at: now });
  if (!rows.length) return { status: 409, body: { error: 'Someone already claimed this one. Thanks for jumping on it.' } };
  const claimed = rows[0];
  await sendEmail({ to: inbox(), subject: `Claimed: ${j.title} by ${v.company || v.name}`, html: emailShell(`<p><b>${esc(v.company || v.name)}</b> (${esc(v.name)}${v.phone ? ', ' + esc(v.phone) : ''}) claimed <b>${esc(j.title)}</b>.</p><p>${esc(j.window_text || '')}</p>`) }).catch(() => {});
  if (j.ask_id) {
    try { await db.update('res_asks', `id=eq.${j.ask_id}&status=eq.new`, { status: 'on_it', reply: `Scheduled with ${v.company || v.name}${j.window_text ? ', ' + j.window_text : ''}.`, updated_at: now }); } catch (_) {}
  }
  return { status: 200, body: { ok: true, job: publicJob(claimed, v) } };
}

export async function finishJob(b) {
  const { j, v } = await load(b.j, b.v);
  if (!j || !v || j.vendor_id !== v.id) return { status: 404, body: { error: 'This job link is not active.' } };
  if (j.status === 'done') return { status: 200, body: { ok: true, job: publicJob(j, v) } };
  const note = clip(b.note, 2000);
  const [d] = await db.update('jobs', `id=eq.${j.id}`, { status: 'done', done_at: new Date().toISOString(), done_note: note || null });
  await sendEmail({ to: inbox(), subject: `Done: ${j.title}`, html: emailShell(`<p><b>${esc(v.company || v.name)}</b> marked <b>${esc(j.title)}</b> done.</p>${note ? `<p>${br(note)}</p>` : ''}<p>Photos come by text for now. Approve it in <a href="${SITE}/admin">admin</a>, then tell the owner.</p>`) }).catch(() => {});
  return { status: 200, body: { ok: true, job: publicJob(d, v) } };
}

export async function listDispatch() {
  const [vendors, jobs] = await Promise.all([db.select('vendors', 'order=created_at.asc'), db.select('jobs', 'order=created_at.desc&limit=60')]);
  const V = Object.fromEntries(vendors.map((v) => [v.id, v]));
  const late = Date.now() - FALLBACK_HOURS * 36e5;
  return { trades: TRADES, vendors: vendors.map((v) => ({ ...v, link_note: `${v.trades.length} trade${v.trades.length === 1 ? '' : 's'}` })),
    jobs: jobs.map((j) => ({ ...j, vendor: j.vendor_id ? (V[j.vendor_id]?.company || V[j.vendor_id]?.name || '') : '', late: j.status === 'open' && new Date(j.created_at).getTime() < late })) };
}

export async function setJob(b) {
  const j = await db.one('jobs', `id=eq.${uuid(b.id)}`);
  if (!j) throw new Error('Job not found.');
  if (b.op === 'cancel') await db.update('jobs', `id=eq.${j.id}`, { status: 'canceled' });
  else if (b.op === 'reopen') { await db.update('jobs', `id=eq.${j.id}`, { status: 'open', vendor_id: null, claimed_at: null }); if (b.noshow && j.vendor_id) { const v = await db.one('vendors', `id=eq.${j.vendor_id}`); if (v) await db.update('vendors', `id=eq.${v.id}`, { no_shows: (v.no_shows || 0) + 1, active: (v.no_shows || 0) + 1 < 2 }); } await alertVendors({ ...j, status: 'open' }); }
  else if (b.op === 'resend') await alertVendors(j);
  return { ok: true };
}

// Daily: remind Casey of jobs nobody has claimed within FALLBACK_HOURS.
export async function unclaimedDigest() {
  const cutoff = new Date(Date.now() - FALLBACK_HOURS * 36e5).toISOString();
  const open = await db.select('jobs', `status=eq.open&created_at=lt.${cutoff}&order=created_at.asc`).catch(() => []);
  if (!open.length) return 0;
  await sendEmail({ to: inbox(), subject: `${open.length} job${open.length > 1 ? 's' : ''} still unclaimed`, html: emailShell(`<p>No vendor has claimed these yet. Place them by phone, or resend from admin.</p><ul>${open.map((j) => `<li><b>${esc(j.title)}</b> · ${esc(TRADES[j.trade] || '')}${j.window_text ? ' · ' + esc(j.window_text) : ''}</li>`).join('')}</ul><p><a href="${SITE}/admin">Open admin</a></p>`) });
  return open.length;
}
