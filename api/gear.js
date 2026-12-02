// Ski concierge intake at /gear. Durango Ski & Patio techs deliver and fit gear at the house; the guest pays the shop's
// price through Ophir in one payment, and Ophir pays the shop's invoice. GET ?t=<token> prefills from a gear trip created
// in admin. POST saves the sizes: with a token, onto that trip (party, answers, tasks for the calendar); without one,
// to "gear_requests" if it exists. Either way Casey gets the sizes and the estimate by email and the guest gets a copy.
import { db, json, readBody, sendEmail, emailShell, esc, mtISO, SITE, SKI_SHOP, skiEstimate } from './_lib.js';
import { SKI_WAIVER, waiverReady, loadSki, renters, allSigned, skiUpdate } from './_ski.js';

const today = () => new Date().toLocaleDateString('en-CA', { timeZone: 'America/Denver' });
const daysUntil = (date) => Math.round((new Date(`${date}T12:00:00Z`) - new Date(`${today()}T12:00:00Z`)) / 864e5);
const addDays = (date, n) => { const d = new Date(`${date}T12:00:00Z`); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
export const POLICY = 'Cancel or change up to 48 hours before delivery at no charge. After that, the shop charges a $100 fee.';
const okToken = (t) => /^[a-f0-9]{24,64}$/.test(String(t || ''));
const okDate = (d) => /^\d{4}-\d{2}-\d{2}$/.test(String(d || ''));
const WINDOWS = { morning: 'Morning, 9 to noon', afternoon: 'Afternoon, noon to 4', evening: 'Evening, 4 to 7' };
const WINDOW_START = { morning: '09:00', afternoon: '12:00', evening: '16:00' };
const usd = (c) => '$' + (c / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const cm = (h) => { const s = String(h).toLowerCase(); let m = s.match(/(\d)\s*(?:ft|'|′|feet)\s*(\d{1,2})?/); if (m) return Math.round((+m[1] * 12 + (+m[2] || 0)) * 2.54);
  m = s.match(/(\d{3})\s*cm/); if (m) return +m[1]; m = s.match(/^(\d)\s*[.,]\s*(\d{1,2})$/); if (m) return Math.round((+m[1] * 12 + +m[2]) * 2.54); return null; };
const kg = (w) => { const n = parseFloat(w); return Number.isFinite(n) && n > 20 && n < 500 ? Math.round(n / 2.205) : null; };
const ageGroup = (a) => { const n = parseInt(a, 10); return !Number.isFinite(n) ? 'adult' : n < 13 ? 'child' : n < 18 ? 'teen' : 'adult'; };
const clip = (v, n) => String(v ?? '').trim().slice(0, n);
// Cancellable online until 48 hours before delivery (delivery date at the start of its window).
const canCancel = (trip, gear) => {
  const date = (gear && gear.delivery_date) || trip.check_in;
  const start = new Date(mtISO(date, WINDOW_START[(gear && gear.window)] || '09:00'));
  return trip.status !== 'cancelled' && start - Date.now() >= 48 * 36e5;
};
export function estimateHtml(est, total = 'Estimated total') {
  const rows = est.lines.map((l) => `<tr><td style="padding:6px 12px 6px 0;font-size:14px;border-bottom:1px solid #F0EBE3">${esc(l.label)}</td><td style="padding:6px 0;font-size:14px;text-align:right;border-bottom:1px solid #F0EBE3;white-space:nowrap">${usd(l.cents)}</td></tr>`).join('');
  return `<table style="border-collapse:collapse;width:100%;margin:0 0 6px">${rows}<tr><td style="padding:8px 12px 0 0;font-size:14px">Subtotal</td><td style="padding:8px 0 0;text-align:right;font-size:14px">${usd(est.subtotal)}</td></tr><tr><td style="padding:4px 12px 0 0;font-size:14px">Sales tax, ${(SKI_SHOP.taxRate * 100).toFixed(1)}%</td><td style="padding:4px 0 0;text-align:right;font-size:14px">${usd(est.tax)}</td></tr><tr><td style="padding:8px 12px 0 0;font-weight:bold">${total}</td><td style="padding:8px 0 0;text-align:right;font-weight:bold">${usd(est.total)}</td></tr></table>`;
}

export default async function handler(req, res) {
  if (req.method === 'GET') {
    if (!okToken(req.query.t)) return json(res, 400, { error: 'Invalid link' });
    try {
      const trip = await db.one('trips', `access_token=eq.${req.query.t}&external_id=like.GEAR-*`);
      if (!trip) return json(res, 404, { error: 'Not found' });
      const { gear, when, waivers } = await loadSki(trip.id);
      return json(res, 200, { name: trip.guest_name, email: trip.guest_email, phone: trip.guest_phone, check_in: trip.check_in, check_out: trip.check_out, skiers: trip.adults || 1, status: trip.status,
        can_cancel: canCancel(trip, gear), mode: gear?.mode || null, when,
        renters: renters(gear).map((r) => ({ ...r, signed: (waivers.find((w) => w.renter_index === r.idx) || {}).signer_name || null })),
        waiver: waiverReady() ? { title: SKI_WAIVER.title, text: SKI_WAIVER.text, version: SKI_WAIVER.version } : null,
        charges: (await db.select('charges', `trip_id=eq.${trip.id}&status=neq.void&order=created_at.asc`)).map((c) => ({ key: `charge_${c.id}`, title: c.title, note: c.note, cents: c.amount_cents, status: c.status })) });
    } catch (e) { console.error('gear get', e); return json(res, 500, { error: 'Unavailable' }); }
  }
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed' });
  try {
    const b = readBody(req);
    if (b.website) return json(res, 200, { ok: true }); // honeypot
    if (b.action === 'waiver') {
      if (!okToken(b.t)) return json(res, 400, { error: 'Invalid link' });
      if (!waiverReady()) return json(res, 409, { error: 'The waiver is not ready yet. Casey will email you when it is.' });
      const trip = await db.one('trips', `access_token=eq.${b.t}&external_id=like.GEAR-*`);
      if (!trip || trip.status === 'cancelled') return json(res, 404, { error: 'Not found' });
      const { gear } = await loadSki(trip.id);
      const r = renters(gear).find((x) => x.idx === parseInt(b.idx, 10));
      if (!r) return json(res, 400, { error: 'Renter not found' });
      const signer = clip(b.signer, 120);
      const sig = String(b.signature || '');
      if (!signer || signer.length < 3) return json(res, 400, { error: 'Type your full legal name.' });
      if (!b.agree) return json(res, 400, { error: 'Check the box to agree to the waiver.' });
      if (!/^data:image\/png;base64,[A-Za-z0-9+/=]+$/.test(sig) || sig.length > 120000 || sig.length < 400) return json(res, 400, { error: 'Please sign in the box.' });
      const after = new Date(`${addDays(trip.check_out, 1)}T23:59:00-07:00`).toISOString();
      await db.upsert('waivers', [{ trip_id: trip.id, renter_index: r.idx, renter_name: r.name, signer_name: signer, is_guardian: r.minor, signature_png: sig, waiver_version: SKI_WAIVER.version,
        ip: String(req.headers['x-forwarded-for'] || '').split(',')[0].trim().slice(0, 60), user_agent: String(req.headers['user-agent'] || '').slice(0, 300), signed_at: new Date().toISOString(), delete_after: after }], 'trip_id,renter_index');
      const { gear: g2, waivers } = await loadSki(trip.id);
      if (allSigned(g2, waivers)) { try { await skiUpdate(trip, 'signed'); } catch (e) { console.error('waivers to shop', e.message); } }
      return json(res, 200, { ok: true, all: allSigned(g2, waivers) });
    }
    if (b.action === 'cancel') {
      if (!okToken(b.t)) return json(res, 400, { error: 'Invalid link' });
      const trip = await db.one('trips', `access_token=eq.${b.t}&external_id=like.GEAR-*`);
      if (!trip) return json(res, 404, { error: 'Not found' });
      if (trip.status === 'cancelled') return json(res, 200, { ok: true, already: true });
      const ans = await db.one('trip_answers', `trip_id=eq.${trip.id}`).catch(() => null);
      if (!canCancel(trip, ans?.raw?.gear)) return json(res, 409, { error: 'Your delivery is less than 48 hours away, so please text Casey at 970-779-8992 and he will sort it out with you and the shop.' });
      await db.update('trips', `id=eq.${trip.id}`, { status: 'cancelled' });
      await db.update('tasks', `trip_id=eq.${trip.id}&status=eq.open`, { status: 'cancelled' });
      await db.insert('tasks', [{ trip_id: trip.id, title: `Cancelled: tell ${SKI_SHOP.name} and refund anything ${trip.guest_name} paid`, assignee: 'Casey', due_at: new Date(Date.now() + 4 * 36e5).toISOString(), created_by: 'gear', approved: true }]);
      const first = String(trip.guest_name).split(/\s+/)[0];
      await sendEmail({ to: process.env.OWNER_INBOX, replyTo: trip.guest_email || undefined, subject: `Ski concierge cancelled: ${trip.guest_name}, ${trip.check_in}`,
        html: emailShell(`<p><strong>${esc(trip.guest_name)}</strong> cancelled their ski concierge for ${esc(trip.check_in)} to ${esc(trip.check_out)}, more than 48 hours before delivery, so there is no shop fee.</p><p>Tell ${SKI_SHOP.name} today, and refund anything they paid in Stripe. A task is on your list.</p>`) });
      if (trip.guest_email) await sendEmail({ to: trip.guest_email, replyTo: process.env.OWNER_INBOX, subject: 'Your ski concierge is cancelled',
        html: emailShell(`<p style="margin:0 0 16px">Hi ${esc(first)},</p><p style="margin:0 0 16px">Your ski delivery is cancelled. Anything you've paid will be refunded in full, and you'll see it within 5 to 10 business days.</p><p style="margin:0 0 16px">If your plans change again, just reply and we'll set it back up.</p><p style="margin:0">Casey Roberts<br>Ophir Stays · 970-779-8992</p>`) });
      return json(res, 200, { ok: true });
    }

    const row = {
      name: clip(b.name, 120), email: clip(b.email, 160).toLowerCase(), phone: clip(b.phone, 40),
      dates: clip(b.dates, 120), address: clip(b.address, 240),
      mode: b.mode === 'pickup' ? 'pickup' : 'delivery',
      delivery_date: okDate(b.delivery_date) ? b.delivery_date : '', window: WINDOWS[b.window] ? b.window : 'afternoon',
      days: Math.max(1, Math.min(30, parseInt(b.days, 10) || 1)), return_window: b.return_window === 'evening' ? 'evening' : 'morning', notes: clip(b.notes, 2000),
      skiers: (Array.isArray(b.skiers) ? b.skiers : []).slice(0, 15).map((s) => ({
        name: clip(s.name, 80), age: clip(s.age, 10), pkg: SKI_SHOP.rates[s.pkg] ? s.pkg : 'basic', height: clip(s.height, 30), weight: clip(s.weight, 20),
        shoe: clip(s.shoe, 30), level: clip(s.level, 20), helmet: !!s.helmet,
      })),
    };
    const pickup = row.mode === 'pickup';
    if (pickup) { row.address = row.address || 'Picking up at the shop'; }
    const RET = { evening: 'the evening before checkout, 4 to 7', morning: 'checkout morning, 8 to 10' };
    row.return_txt = pickup ? '' : RET[row.return_window];
    if (!row.name || !row.address || !row.delivery_date || !row.skiers.length || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(row.email)) return json(res, 400, { error: 'Missing details' });
    row.estimate = skiEstimate(row.skiers, row.days, row.mode);
    const dayTxt = new Date(row.delivery_date + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' });
    const when = pickup ? `${dayTxt}, pickup at the shop` : `${dayTxt}, ${WINDOWS[row.window].toLowerCase()}`;
    const rush = daysUntil(row.delivery_date) < SKI_SHOP.noticeDays;
    let saved = true, trip = null;
    if (okToken(b.t)) {
      try { trip = await db.one('trips', `access_token=eq.${b.t}&external_id=like.GEAR-*`); } catch (e) { console.error('gear trip', e.message); }
    }
    if (trip) {
      try {
        await db.remove('party_members', `trip_id=eq.${trip.id}`);
        await db.insert('party_members', row.skiers.map((k) => ({ trip_id: trip.id, name: k.name || 'Skier', age_group: ageGroup(k.age), height_cm: cm(k.height), weight_kg: kg(k.weight), boot_size: k.shoe || null, ski_level: k.level || null,
          notes: [SKI_SHOP.rates[k.pkg].label, k.age ? `age ${k.age}` : '', `height ${k.height}`, k.helmet ? 'helmet' : 'no helmet'].filter(Boolean).join(' · ') })));
        await db.upsert('trip_answers', [{ trip_id: trip.id, arrival_time: when, notes: [pickup ? `In-store pickup at ${SKI_SHOP.name}, code ${SKI_SHOP.code}` : `Staying at: ${row.address}`, pickup ? `Pickup: ${when}` : `Delivery and fitting: ${when}`, `Rental days: ${row.days}`, row.return_txt ? `Gear pickup: ${row.return_txt}` : '', row.notes].filter(Boolean).join('\n'), raw: { gear: row }, updated_at: new Date().toISOString() }], 'trip_id');
        await db.update('trips', `id=eq.${trip.id}`, { guest_phone: row.phone || trip.guest_phone, adults: row.skiers.length, status: 'planning' });
        for (const k of (await db.select('tasks', `trip_id=eq.${trip.id}&status=eq.open&select=id,title`)).filter((x) => x.title.startsWith('Waiting on gear sizes'))) await db.update('tasks', `id=eq.${k.id}`, { status: 'done' });
        await db.update('tasks', `trip_id=eq.${trip.id}&status=eq.open&created_by=eq.gear`, { status: 'cancelled' }).catch(() => {}); // a resubmission replaces earlier gear tasks
        const n = row.skiers.length, tomorrow = addDays(today(), 1);
        const listBy = [addDays(row.delivery_date, -SKI_SHOP.noticeDays), tomorrow].sort()[1]; // 3 days before delivery, or tomorrow if that has passed
        await db.insert('tasks', [
          { trip_id: trip.id, title: `Confirm ${trip.guest_name}'s ski concierge: send the price and pay link (admin)`, assignee: 'Casey', due_at: mtISO(today() < tomorrow ? tomorrow : today(), '10:00'), created_by: 'gear', approved: true },
          { trip_id: trip.id, title: `Check ${SKI_SHOP.name} has ${trip.guest_name}'s paid booking and waivers (sent automatically)${rush ? ': less than 3 days notice, call the shop' : ''}`, assignee: 'Casey', due_at: mtISO(listBy, '10:00'), created_by: 'gear', approved: true },
          ...(pickup ? [
            { trip_id: trip.id, title: `${trip.guest_name} picks up ${n} rental${n === 1 ? '' : 's'} at ${SKI_SHOP.name} (code ${SKI_SHOP.code})`, assignee: 'Ski shop', due_at: mtISO(row.delivery_date, '09:00'), created_by: 'gear', approved: true },
            { trip_id: trip.id, title: `${trip.guest_name} returns rental gear to ${SKI_SHOP.name}`, assignee: 'Ski shop', due_at: mtISO(trip.check_out, '16:00'), created_by: 'gear', approved: true },
          ] : [
            { trip_id: trip.id, title: `${SKI_SHOP.name} delivers and fits ${n} skier${n === 1 ? '' : 's'} for ${trip.guest_name} at ${row.address}`.slice(0, 240), assignee: 'Ski shop', due_at: mtISO(row.delivery_date, WINDOW_START[row.window]), created_by: 'gear', approved: true },
            { trip_id: trip.id, title: `${SKI_SHOP.name} picks up ${trip.guest_name}'s gear, ${row.return_txt} (guest hands it over)`, assignee: 'Ski shop', due_at: row.return_window === 'evening' ? mtISO(addDays(trip.check_out, -1), '16:00') : mtISO(trip.check_out, '08:00'), created_by: 'gear', approved: true },
          ]),
          { trip_id: trip.id, title: `Pay ${SKI_SHOP.name}'s invoice for ${trip.guest_name}`, assignee: 'Casey', due_at: mtISO(addDays(trip.check_out, 10), '10:00'), created_by: 'gear', approved: true },
        ]);
      } catch (e) { saved = false; console.error('gear trip save', e.message); }
    } else {
      try { await db.insert('gear_requests', [{ name: row.name, email: row.email, phone: row.phone, dates: row.dates, address: row.address, arrival: when, ski_days: String(row.days), notes: [row.return_txt ? `Gear pickup: ${row.return_txt}` : '', row.notes].filter(Boolean).join('\n'), skiers: row.skiers }]); } catch (e) { saved = false; console.error('gear save', e.message); }
    }

    const th = (t) => `<th style="text-align:left;padding:6px 10px 6px 0;font-family:Arial,sans-serif;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#6F685F;border-bottom:1px solid #E7E1D6">${t}</th>`;
    const td = (t) => `<td style="padding:6px 10px 6px 0;font-size:14px;border-bottom:1px solid #F0EBE3">${esc(t || '—')}</td>`;
    const table = `<table style="border-collapse:collapse;width:100%"><tr>${['Name', 'Age', 'Rents', 'Height', 'Lb', 'Shoe', 'Ability', 'Helmet'].map(th).join('')}</tr>${row.skiers.map((s) => `<tr>${[s.name, s.age, SKI_SHOP.rates[s.pkg].label, s.height, s.weight, s.shoe, s.level, s.helmet ? 'Yes' : 'No'].map(td).join('')}</tr>`).join('')}</table>`;
    const kv = [['Dates', row.dates], ['How', pickup ? `In-store pickup, 10% off with code ${SKI_SHOP.code}` : 'Delivered and fitted at the house'], ['Staying at', row.address], [pickup ? 'Pickup' : 'Delivery and fitting', when], ['Rental days', String(row.days)], ['Gear pickup', row.return_txt], ['Email', row.email], ['Mobile', row.phone], ['Notes', row.notes]];
    const kvHtml = `<table style="font-size:15px;border-collapse:collapse;margin:0 0 18px">${kv.map(([k, v]) => `<tr><td style="padding:4px 14px 4px 0;color:#6F685F;vertical-align:top">${k}</td><td style="padding:4px 0">${esc(v || '—')}</td></tr>`).join('')}</table>`;

    await sendEmail({
      to: process.env.OWNER_INBOX, replyTo: row.email,
      subject: `${pickup ? 'Ski pickup' : 'Ski concierge'}: ${row.name}, ${row.skiers.length} skier${row.skiers.length === 1 ? '' : 's'}, ${when}`,
      html: emailShell(`<p><strong>${esc(row.name)}</strong> sent sizes for ${pickup ? 'an in-store ski pickup' : 'the ski concierge'}.${rush ? ' <strong>Delivery is less than 3 days out. Call the shop.</strong>' : ''}</p>${kvHtml}${table}<p style="margin:18px 0 6px;font-weight:bold">Estimate at shop prices</p>${estimateHtml(row.estimate)}<p style="color:#6F685F;font-size:13px;margin-top:18px">Next: confirm in admin to send the price and pay link. Once they pay and sign, the booking list and waivers go to ${SKI_SHOP.name} automatically.${trip ? (saved ? ' Added to the trip in admin and to your calendar.' : ' (Could not update the trip in admin. Check the Vercel logs.)') : (saved ? '' : ' (Not saved to Supabase: run supabase/gear.sql.)')}</p>`),
    });
    const first = row.name.split(/\s+/)[0];
    await sendEmail({
      to: row.email, replyTo: process.env.OWNER_INBOX,
      subject: `We have your sizes for ${row.dates || when}`,
      html: emailShell(`<p style="margin:0 0 16px">Hi ${esc(first)},</p><p style="margin:0 0 16px">Thank you. We have sizes for all ${row.skiers.length} of you, ${pickup ? `with pickup at ${SKI_SHOP.name}, ${SKI_SHOP.address}, on ${esc(dayTxt)}` : `with delivery and fitting ${esc(when)}`}. I'll confirm the price and send one link to pay within a day.</p>${table}<p style="margin:18px 0 6px;font-weight:bold">Your estimate</p>${estimateHtml(row.estimate)}<p style="margin:0 0 16px;font-size:14px;color:#6F685F">These are the shop's own prices, with no markup.</p><p style="margin:0 0 16px">If anything here needs fixing, just reply to this email.</p><p style="margin:0 0 16px;font-size:14px;color:#6F685F">${POLICY}${trip ? ` <a href="${SITE}/gear?t=${trip.access_token}#cancel" style="color:#B4572B">Manage your order</a>.` : ''}</p><p style="margin:0">Casey Roberts<br>Ophir Stays · 970-779-8992</p>`),
    }).catch((e) => console.error('gear confirm', e.message));
    return json(res, 200, { ok: true });
  } catch (e) {
    console.error('gear', e);
    return json(res, 500, { error: 'Could not send' });
  }
}
