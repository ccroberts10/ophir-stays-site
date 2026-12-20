// Ski concierge intake at /gear. Durango Ski & Patio techs deliver and fit gear at the house; the guest pays the shop's
// price through Ophir in one payment, and Ophir pays the shop's invoice. GET ?t=<token> prefills from a gear trip created
// in admin. POST saves the sizes: with a token, onto that trip (party, answers, tasks for the calendar); without one,
// to "gear_requests" if it exists. Either way Casey gets the sizes and the estimate by email and the guest gets a copy.
import { db, json, readBody, sendEmail, emailShell, esc, mtISO, SITE, SKI_SHOP, skiEstimate, BIKE, bikeDelivery, FISH, RIDE, rideQuote } from './_lib.js';
import { sendRideSheet } from './_rides.js';
import { SKI_WAIVER, waiverReady, loadSki, renters, allSigned, skiUpdate, notifyShop } from './_ski.js';

const today = () => new Date().toLocaleDateString('en-CA', { timeZone: 'America/Denver' });
const daysUntil = (date) => Math.round((new Date(`${date}T12:00:00Z`) - new Date(`${today()}T12:00:00Z`)) / 864e5);
const addDays = (date, n) => { const d = new Date(`${date}T12:00:00Z`); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
export const POLICY = 'Cancel or change up to 48 hours before delivery at no charge. After that, the shop charges a $100 fee. Ophir Stays arranges your rental and collects payment on behalf of Durango Ski & Patio; your rental agreement and waiver are with the shop.';
const okToken = (t) => /^[a-f0-9]{24,64}$/.test(String(t || ''));
const okDate = (d) => /^\d{4}-\d{2}-\d{2}$/.test(String(d || ''));
const WINDOWS = { morning: 'Morning, 9 to noon', afternoon: 'Afternoon, noon to 4', evening: 'Evening, 4 to 7' };
const WINDOW_START = { morning: '09:00', afternoon: '12:00', evening: '16:00' };
// Ski deliveries: Sam prefers mornings or late afternoons. 'afternoon' remains only for orders placed before Dec 2026.
const SKI_WIN = { morning: 'Morning, 9 to noon', afternoon: 'Afternoon, noon to 4', evening: 'Late afternoon, 3 to 6' };
const SKI_WIN_START = { morning: '09:00', afternoon: '12:00', evening: '15:00' };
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
    if (req.query.ride_fares) return json(res, 200, { vehicles: RIDE.vehicles, hourly: RIDE.hourly, airportFare: RIDE.airportFare, dayHours: RIDE.dayHours, townRide: RIDE.townRide, minHours: RIDE.minHours });
    if (!okToken(req.query.t)) return json(res, 400, { error: 'Invalid link' });
    try {
      const trip = await db.one('trips', `access_token=eq.${req.query.t}&external_id=like.GEAR-*`);
      if (!trip) return json(res, 404, { error: 'Not found' });
      const { gear, when, waivers } = await loadSki(trip.id);
      return json(res, 200, { kind: gear?.kind || (gear ? 'ski' : (String(trip.external_id).startsWith('GEAR-B') ? 'bike' : String(trip.external_id).startsWith('GEAR-F') ? 'fish' : String(trip.external_id).startsWith('GEAR-R') ? 'ride' : 'ski')), name: trip.guest_name, email: trip.guest_email, phone: trip.guest_phone, check_in: trip.check_in, check_out: trip.check_out, skiers: trip.adults || 1, status: trip.status,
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
      await db.insert('tasks', [{ trip_id: trip.id, title: `Cancelled: tell ${ans?.raw?.gear?.kind === 'bike' ? 'the bike shop' : ans?.raw?.gear?.kind === 'fish' ? FISH.guide : ans?.raw?.gear?.kind === 'ride' ? RIDE.partner : SKI_SHOP.name} and refund anything ${trip.guest_name} paid`, assignee: 'Casey', due_at: new Date(Date.now() + 4 * 36e5).toISOString(), created_by: 'gear', approved: true }]);
      const first = String(trip.guest_name).split(/\s+/)[0];
      const kind = ans?.raw?.gear?.kind || 'ski';
      if (kind === 'ride') { try { await sendRideSheet(trip, null, 0, 0, 'cancelled', ans?.raw?.gear); } catch (e) { console.error('ride cancel to partner', e.message); } }
      const what = kind === 'bike' ? 'bike delivery' : kind === 'fish' ? 'fishing trip' : kind === 'ride' ? 'airport ride' : 'ski concierge';
      const partner = kind === 'bike' ? 'the bike shop' : kind === 'fish' ? FISH.guide : kind === 'ride' ? RIDE.partner : SKI_SHOP.name;
      await sendEmail({ to: process.env.OWNER_INBOX, replyTo: trip.guest_email || undefined, subject: `${what[0].toUpperCase() + what.slice(1)} cancelled: ${trip.guest_name}, ${trip.check_in}`,
        html: emailShell(`<p><strong>${esc(trip.guest_name)}</strong> cancelled their ${what} for ${esc(trip.check_in)} to ${esc(trip.check_out)}, more than 48 hours ahead.</p><p>Tell ${esc(partner)} today, and refund anything they paid in Stripe. A task is on your list.</p>`) });
      if (trip.guest_email) await sendEmail({ to: trip.guest_email, replyTo: process.env.OWNER_INBOX, subject: `Your ${what} is cancelled`,
        html: emailShell(`<p style="margin:0 0 16px">Hi ${esc(first)},</p><p style="margin:0 0 16px">Your ${what} is cancelled. Anything you've paid will be refunded in full, and you'll see it within 5 to 10 business days.</p><p style="margin:0 0 16px">If your plans change again, just reply and we'll set it back up.</p><p style="margin:0">Casey Roberts<br>Ophir Stays · 970-779-8992</p>`) });
      return json(res, 200, { ok: true });
    }

    if (b.kind === 'bike' || b.kind === 'fish') return outdoorOrder(req, res, b);
    if (b.kind === 'ride') return rideOrder(req, res, b);

    const row = {
      name: clip(b.name, 120), email: clip(b.email, 160).toLowerCase(), phone: clip(b.phone, 40),
      dates: clip(b.dates, 120), address: clip(b.address, 240),
      mode: b.mode === 'pickup' ? 'pickup' : 'delivery',
      delivery_date: okDate(b.delivery_date) ? b.delivery_date : '', window: SKI_WIN[b.window] ? b.window : 'morning',
      days: Math.max(1, Math.min(30, parseInt(b.days, 10) || 1)), return_window: b.return_window === 'evening' ? 'evening' : 'morning', notes: clip(b.notes, 2000), lesson_notes: clip(b.lesson_notes, 400),
      train: !!b.train || okDate(b.train_date), train_date: okDate(b.train_date) ? b.train_date : '', plans: clip(b.plans, 400),
      skiers: (Array.isArray(b.skiers) ? b.skiers : []).slice(0, 15).map((s) => ({
        name: clip(s.name, 80), age: clip(s.age, 10), pkg: SKI_SHOP.rates[s.pkg] ? s.pkg : 'basic', height: clip(s.height, 30), weight: clip(s.weight, 20),
        shoe: clip(s.shoe, 30), level: clip(s.level, 20), helmet: !!s.helmet, lesson: !!s.lesson, days: parseInt(s.days, 10) > 0 ? Math.min(30, parseInt(s.days, 10)) : null,
      })),
    };
    const pickup = row.mode === 'pickup';
    if (pickup) { row.address = row.address || 'Not given'; }
    const RET = { evening: 'the evening before checkout, 4 to 7', morning: 'checkout morning, 8 to 10' };
    row.return_txt = pickup ? '' : RET[row.return_window];
    if (!row.name || !row.address || !row.delivery_date || !row.skiers.length || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(row.email)) return json(res, 400, { error: 'Missing details' });
    row.estimate = skiEstimate(row.skiers, row.days, row.mode);
    const learners = row.skiers.filter((k) => k.lesson);
    const lessonTxt = learners.length ? `Lessons at Purgatory for ${learners.map((k) => `${k.name || 'skier'}${k.age ? ` (${k.age}, ${k.level || 'level?'})` : ''}`).join(', ')}${row.lesson_notes ? `. ${row.lesson_notes}` : ''}` : '';
    const dayTxt = new Date(row.delivery_date + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' });
    const when = pickup ? `${dayTxt}, pickup at the shop` : `${dayTxt}, ${SKI_WIN[row.window].toLowerCase()}`;
    const rush = daysUntil(row.delivery_date) < SKI_SHOP.noticeDays;
    // The rest of the trip: fit gear around the train and other plans.
    const fmtDay = (d) => new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' });
    const winterTrain = row.train_date && [11, 12, 1, 2, 3, 4].includes(+row.train_date.slice(5, 7));
    const trainTxt = row.train ? `Durango & Silverton train${row.train_date ? ` on ${fmtDay(row.train_date)}${winterTrain ? ' (winter train, back at the depot about 2:30 pm)' : ''}` : ', day not given'}` : '';
    let timing = '';
    if (row.train_date && row.train_date === row.delivery_date) {
      if (pickup) timing = winterTrain ? `The train is back at the depot about 2:30 and the shop is open until 6, so pick up on your way after the train.` : `The shop is open until 6, so pick up after the train.`;
      else if (row.window === 'morning') timing = `Heads up: your delivery is the same morning as the train. We'll move the fitting to late afternoon unless you tell us otherwise.`;
    }
    row.plans_txt = [trainTxt, row.plans ? `Other plans: ${row.plans}` : '', timing ? `Timing: ${timing}` : ''].filter(Boolean).join('\n');
    let saved = true, trip = null;
    if (okToken(b.t)) {
      try { trip = await db.one('trips', `access_token=eq.${b.t}&external_id=like.GEAR-*`); } catch (e) { console.error('gear trip', e.message); }
    }
    if (trip) {
      try {
        await db.remove('party_members', `trip_id=eq.${trip.id}`);
        await db.insert('party_members', row.skiers.map((k) => ({ trip_id: trip.id, name: k.name || 'Skier', age_group: ageGroup(k.age), height_cm: cm(k.height), weight_kg: kg(k.weight), boot_size: k.shoe || null, ski_level: k.level || null,
          notes: [SKI_SHOP.rates[k.pkg].label, k.age ? `age ${k.age}` : '', `height ${k.height}`, k.helmet ? 'helmet' : 'no helmet'].filter(Boolean).join(' · ') })));
        await db.upsert('trip_answers', [{ trip_id: trip.id, arrival_time: when, notes: [pickup ? `In-store pickup at ${SKI_SHOP.name}, code ${SKI_SHOP.code}` : `Staying at: ${row.address}`, pickup ? `Pickup: ${when}` : `Delivery and fitting: ${when}`, `Rental days: ${row.days}`, row.return_txt ? `Gear pickup: ${row.return_txt}` : '', lessonTxt, row.plans_txt, row.notes].filter(Boolean).join('\n'), raw: { gear: row }, updated_at: new Date().toISOString() }], 'trip_id');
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
            { trip_id: trip.id, title: `${SKI_SHOP.name} delivers and fits ${n} skier${n === 1 ? '' : 's'} for ${trip.guest_name} at ${row.address}`.slice(0, 240), assignee: 'Ski shop', due_at: mtISO(row.delivery_date, SKI_WIN_START[row.window]), created_by: 'gear', approved: true },
            { trip_id: trip.id, title: `${SKI_SHOP.name} picks up ${trip.guest_name}'s gear, ${row.return_txt} (guest hands it over)`, assignee: 'Ski shop', due_at: row.return_window === 'evening' ? mtISO(addDays(trip.check_out, -1), '16:00') : mtISO(trip.check_out, '08:00'), created_by: 'gear', approved: true },
          ]),
          ...(learners.length ? [{ trip_id: trip.id, title: `Book Purgatory ski school for ${trip.guest_name}: ${lessonTxt}`.slice(0, 240), assignee: 'Casey', due_at: mtISO(tomorrow, '09:00'), created_by: 'gear', approved: true }] : []),
          { trip_id: trip.id, title: `Pay ${SKI_SHOP.name}'s invoice for ${trip.guest_name}`, assignee: 'Casey', due_at: mtISO(addDays(trip.check_out, 10), '10:00'), created_by: 'gear', approved: true },
        ]);
      } catch (e) { saved = false; console.error('gear trip save', e.message); }
      // The shop hears about every booking the moment it comes in, so it can hold the gear.
      if (saved) await notifyShop({ ...trip, guest_phone: row.phone || trip.guest_phone }, 'request').catch((e) => console.error('shop request', e.message));
    } else {
      try { await db.insert('gear_requests', [{ name: row.name, email: row.email, phone: row.phone, dates: row.dates, address: row.address, arrival: when, ski_days: String(row.days), notes: [row.return_txt ? `Gear pickup: ${row.return_txt}` : '', row.notes].filter(Boolean).join('\n'), skiers: row.skiers }]); } catch (e) { saved = false; console.error('gear save', e.message); }
    }

    const th = (t) => `<th style="text-align:left;padding:6px 10px 6px 0;font-family:Arial,sans-serif;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#6F685F;border-bottom:1px solid #E7E1D6">${t}</th>`;
    const td = (t) => `<td style="padding:6px 10px 6px 0;font-size:14px;border-bottom:1px solid #F0EBE3">${esc(t || '—')}</td>`;
    const table = `<table style="border-collapse:collapse;width:100%"><tr>${['Name', 'Age', 'Rents', 'Days', 'Height', 'Lb', 'Shoe', 'Ability', 'Helmet', 'Lesson'].map(th).join('')}</tr>${row.skiers.map((s) => `<tr>${[s.name, s.age, SKI_SHOP.rates[s.pkg].label, String(Math.min(row.days, s.days || row.days)), s.height, s.weight, s.shoe, s.level, s.helmet ? 'Yes' : 'No', s.lesson ? 'Yes' : 'No'].map(td).join('')}</tr>`).join('')}</table>${lessonTxt ? `<p style="margin:14px 0 0;font-size:14px"><strong>Lessons:</strong> ${esc(lessonTxt)}. We'll book these with Purgatory's ski school and send the times.</p>` : ''}`;
    const kv = [['Dates', row.dates], ['How', pickup ? `In-store pickup, 10% off with code ${SKI_SHOP.code}` : 'Delivered and fitted at the house'], ['Staying at', row.address], [pickup ? 'Pickup' : 'Delivery and fitting', when], ['Rental days', String(row.days)], ['Gear pickup', row.return_txt], ['Rest of the trip', row.plans_txt], ['Email', row.email], ['Mobile', row.phone], ['Notes', row.notes]];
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
      html: emailShell(`<p style="margin:0 0 16px">Hi ${esc(first)},</p><p style="margin:0 0 16px">Thank you. We have sizes for ${row.skiers.length === 1 ? 'your skier' : `all ${row.skiers.length} of you`}, ${pickup ? `with pickup at ${SKI_SHOP.name}, ${SKI_SHOP.address}, on ${esc(dayTxt)}. The shop is open ${SKI_SHOP.hours}${timing && pickup ? `. ${esc(timing.replace(/\.$/, ''))}` : ''}` : `with delivery and fitting ${esc(when)}`}. I'll confirm the price and send one link to pay within a day.</p>${table}<p style="margin:18px 0 6px;font-weight:bold">Your estimate</p>${estimateHtml(row.estimate)}<p style="margin:0 0 16px;font-size:14px;color:#6F685F">These are the shop's own prices, with no markup.</p><p style="margin:0 0 16px">If anything here needs fixing, just reply to this email.</p><p style="margin:0 0 16px;font-size:14px;color:#6F685F">${POLICY}${trip ? ` <a href="${SITE}/gear?t=${trip.access_token}#cancel" style="color:#B4572B">Manage your order</a>.` : ''}</p><p style="margin:0">Casey Roberts<br>Ophir Stays · 970-779-8992</p>`),
    }).catch((e) => console.error('gear confirm', e.message));
    return json(res, 200, { ok: true });
  } catch (e) {
    console.error('gear', e);
    return json(res, 500, { error: 'Could not send' });
  }
}

// ---------- Bikes and fishing ----------
// Same shape as the ski flow: the guest sends details, Casey gets the order and tasks, confirms the price in admin
// (Add charge), and the guest pays on their gear page. Orders without a link create their own GEAR-B / GEAR-F trip.
async function outdoorOrder(req, res, b) {
  const bike = b.kind === 'bike';
  const ci = okDate(b.check_in) ? b.check_in : '', co = okDate(b.check_out) ? b.check_out : '';
  const row = {
    kind: bike ? 'bike' : 'fish',
    name: clip(b.name, 120), email: clip(b.email, 160).toLowerCase(), phone: clip(b.phone, 40), address: clip(b.address, 240), notes: clip(b.notes, 2000),
    delivery_date: okDate(b.delivery_date) ? b.delivery_date : '', window: WINDOWS[b.window] ? b.window : 'afternoon',
  };
  if (bike) {
    row.days = Math.max(1, Math.min(30, parseInt(b.days, 10) || 1));
    row.return_window = b.return_window === 'evening' ? 'evening' : 'morning';
    row.riders = (Array.isArray(b.riders) ? b.riders : []).slice(0, 15).map((r) => ({
      name: clip(r.name, 80), age: clip(r.age, 10), type: BIKE.types[r.type] ? r.type : 'trail', height: clip(r.height, 30), inseam: clip(r.inseam, 20),
      weight: clip(r.weight, 20), level: clip(r.level, 20), pedals: ['flat', 'clip'].includes(r.pedals) ? r.pedals : 'flat', helmet: !!r.helmet }));
    if (!row.riders.length) return json(res, 400, { error: 'Add at least one rider' });
  } else {
    row.trip = FISH.trips[b.trip] ? b.trip : 'lake';
    row.length = FISH.lengths[b.length] ? b.length : 'half';
    row.second_date = okDate(b.second_date) ? b.second_date : '';
    row.licenses = !!b.licenses; row.gear = !!b.gear;
    row.boat = FISH.boats[b.boat] ? b.boat : 'none';
    row.anglers = (Array.isArray(b.anglers) ? b.anglers : []).slice(0, 12).map((a) => ({ name: clip(a.name, 80), age: clip(a.age, 10), level: clip(a.level, 20) }));
    if (!row.anglers.length) return json(res, 400, { error: 'Add at least one angler' });
    row.window = b.window === 'afternoon' ? 'afternoon' : 'morning';
  }
  if (!row.name || !row.delivery_date || !ci || !co || co <= ci || (bike && !row.address) || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(row.email)) return json(res, 400, { error: 'Missing details' });
  const nice = (x) => new Date(`${x}T12:00:00Z`).toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' });
  const short = (x) => new Date(`${x}T12:00:00Z`).toLocaleDateString('en-US', { month: 'long', day: 'numeric', timeZone: 'UTC' });
  const dates = `${short(ci)} to ${short(co)}`;
  const n = bike ? row.riders.length : row.anglers.length;
  const when = bike ? `${nice(row.delivery_date)}, ${WINDOWS[row.window].toLowerCase()}` : `${nice(row.delivery_date)}, ${row.window === 'afternoon' ? 'afternoon' : 'morning'}${row.second_date ? ` and ${nice(row.second_date)}` : ''}`;
  const RET = { evening: 'the evening before checkout, 4 to 7', morning: 'checkout morning, 8 to 10' };
  if (bike) { row.return_txt = RET[row.return_window]; row.fee = bikeDelivery(n); }
  const town = bike && row.riders.every((r) => r.type === 'town');
  const shop = bike ? (town ? BIKE.shops.town : row.riders.some((r) => r.type === 'town') ? `${BIKE.shops.mtb}, and ${BIKE.shops.town} for town e-bikes` : BIKE.shops.mtb) : FISH.guide;
  let trip = null, saved = true;
  try {
    if (okToken(b.t)) trip = await db.one('trips', `access_token=eq.${b.t}&external_id=like.GEAR-*`);
    if (!trip) [trip] = await db.insert('trips', [{ home_id: null, source: 'direct', external_id: `GEAR-${bike ? 'B' : 'F'}${Date.now().toString(36)}`, guest_name: row.name, guest_email: row.email,
      guest_phone: row.phone || null, check_in: ci, check_out: co, adults: n, children: 0, package: 'stay', status: 'planning' }]);
    else await db.update('trips', `id=eq.${trip.id}`, { guest_phone: row.phone || trip.guest_phone, adults: n, status: 'planning' });
    await db.remove('party_members', `trip_id=eq.${trip.id}`);
    await db.insert('party_members', bike
      ? row.riders.map((r) => ({ trip_id: trip.id, name: r.name || 'Rider', age_group: ageGroup(r.age), height_cm: cm(r.height), weight_kg: kg(r.weight), bike_level: r.level || null,
        notes: [BIKE.types[r.type], r.age ? `age ${r.age}` : '', `height ${r.height}`, r.inseam ? `inseam ${r.inseam}` : '', `${r.pedals} pedals`, r.helmet ? 'helmet' : 'no helmet'].filter(Boolean).join(' · ') }))
      : row.anglers.map((a) => ({ trip_id: trip.id, name: a.name || 'Angler', age_group: ageGroup(a.age), notes: ['fishing', a.age ? `age ${a.age}` : '', a.level].filter(Boolean).join(' · ') })));
    const notes = bike
      ? [`Bikes delivered to: ${row.address}`, `Delivery: ${when}`, `Rental days: ${row.days}`, `Bike pickup: ${row.return_txt}`, `Shop: ${shop}`, row.notes]
      : [FISH.trips[row.trip], FISH.lengths[row.length], `Date: ${when}`, row.address ? `Staying at: ${row.address}` : '', row.licenses ? 'Ophir buys the fishing licenses' : 'Guests buy their own licenses', row.gear ? 'Needs rods and waders' : '', row.boat !== 'none' ? `Boat: ${FISH.boats[row.boat]}` : '', row.notes];
    await db.upsert('trip_answers', [{ trip_id: trip.id, arrival_time: when, notes: notes.filter(Boolean).join('\n'), raw: { gear: row }, updated_at: new Date().toISOString() }], 'trip_id');
    await db.update('tasks', `trip_id=eq.${trip.id}&status=eq.open&created_by=eq.gear`, { status: 'cancelled' }).catch(() => {});
    const tomorrow = addDays(today(), 1);
    const T = (title, assignee, due) => ({ trip_id: trip.id, title: title.slice(0, 240), assignee, due_at: due, created_by: 'gear', approved: true });
    const tasks = bike ? [
      T(`Confirm ${row.name}'s bikes with ${shop}, then add the charge in admin (delivery ${(row.fee / 100).toFixed(0)} + rentals)`, 'Casey', mtISO(tomorrow, '10:00')),
      T(`Pick up ${n} bike${n === 1 ? '' : 's'} for ${row.name}, fitted to their sizes`, 'Bike shop', mtISO(row.delivery_date, '08:30')),
      T(`Deliver ${n} bike${n === 1 ? '' : 's'} to ${row.name} at ${row.address}`, 'Casey', mtISO(row.delivery_date, WINDOW_START[row.window])),
      T(`Collect ${row.name}'s bikes, ${row.return_txt}, and return them to the shop`, 'Casey', row.return_window === 'evening' ? mtISO(addDays(co, -1), '16:00') : mtISO(co, '08:00')),
      T(`Pay the bike shop's invoice for ${row.name}`, 'Casey', mtISO(addDays(co, 10), '10:00')),
    ] : [
      T(`Book ${FISH.guide}: ${FISH.trips[row.trip].toLowerCase()}, ${FISH.lengths[row.length].toLowerCase()}, ${n} angler${n === 1 ? '' : 's'}, ${when}. Then add the charge in admin`, 'Casey', mtISO(tomorrow, '10:00')),
      ...(row.licenses ? [T(`Buy Colorado fishing licenses for ${row.name}'s group (${n}, check ages; under 16 fish free)`, 'Casey', mtISO([addDays(row.delivery_date, -2), tomorrow].sort()[1], '10:00'))] : []),
      ...(row.boat !== 'none' ? [T(`Reserve ${FISH.boats[row.boat].toLowerCase()} at Vallecito Marina for ${row.name}, ${when}`, 'Casey', mtISO([addDays(row.delivery_date, -3), tomorrow].sort()[1], '10:00'))] : []),
      T(`${FISH.guide} guides ${row.name}'s group`, FISH.guide, mtISO(row.delivery_date, row.window === 'afternoon' ? '13:00' : '07:00')),
      T(`Pay ${FISH.guide}'s invoice for ${row.name}`, 'Casey', mtISO(addDays(row.delivery_date, 10), '10:00')),
    ];
    await db.insert('tasks', tasks);
  } catch (e) { saved = false; console.error('outdoor save', e.message); }

  const th = (t) => `<th style="text-align:left;padding:6px 10px 6px 0;font-family:Arial,sans-serif;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#6F685F;border-bottom:1px solid #E7E1D6">${t}</th>`;
  const td = (t) => `<td style="padding:6px 10px 6px 0;font-size:14px;border-bottom:1px solid #F0EBE3">${esc(t || '—')}</td>`;
  const table = bike
    ? `<table style="border-collapse:collapse;width:100%"><tr>${['Name', 'Age', 'Bike', 'Height', 'Inseam', 'Lb', 'Level', 'Pedals', 'Helmet'].map(th).join('')}</tr>${row.riders.map((r) => `<tr>${[r.name, r.age, BIKE.types[r.type], r.height, r.inseam, r.weight, r.level, r.pedals, r.helmet ? 'Yes' : 'No'].map(td).join('')}</tr>`).join('')}</table>`
    : `<table style="border-collapse:collapse;width:100%"><tr>${['Name', 'Age', 'Experience'].map(th).join('')}</tr>${row.anglers.map((a) => `<tr>${[a.name, a.age, a.level].map(td).join('')}</tr>`).join('')}</table>`;
  const kv = bike
    ? [['Trip dates', dates], ['Delivered to', row.address], ['Delivery', when], ['Rental days', String(row.days)], ['Bike pickup', row.return_txt], ['Delivery fee', `$${(row.fee / 100).toFixed(0)}`], ['Shop', shop], ['Email', row.email], ['Mobile', row.phone], ['Notes', row.notes]]
    : [['Trip dates', dates], ['Trip', FISH.trips[row.trip]], ['Length', FISH.lengths[row.length]], ['When', when], ['Staying at', row.address], ['Licenses', row.licenses ? 'Ophir buys them' : 'Guests buy their own'], ['Rods and waders', row.gear ? 'Needed' : 'Bringing their own'], ['Boat', FISH.boats[row.boat]], ['Email', row.email], ['Mobile', row.phone], ['Notes', row.notes]];
  const kvHtml = `<table style="font-size:15px;border-collapse:collapse;margin:0 0 18px">${kv.map(([k, v]) => `<tr><td style="padding:4px 14px 4px 0;color:#6F685F;vertical-align:top">${k}</td><td style="padding:4px 0">${esc(v || '—')}</td></tr>`).join('')}</table>`;
  const label = bike ? 'Bike delivery' : 'Fishing trip';
  await sendEmail({ to: process.env.OWNER_INBOX, replyTo: row.email, subject: `${label}: ${row.name}, ${n} ${bike ? 'rider' : 'angler'}${n === 1 ? '' : 's'}, ${when}`,
    html: emailShell(`<p><strong>${esc(row.name)}</strong> sent a ${label.toLowerCase()} request.${daysUntil(row.delivery_date) < (bike ? BIKE.noticeDays : FISH.noticeDays) ? ' <strong>Short notice. Call today.</strong>' : ''}</p>${kvHtml}${table}<p style="color:#6F685F;font-size:13px;margin-top:18px">Next: confirm with ${esc(shop)}, then use Add charge on the trip in admin to send the price and pay link.${saved ? ' Added to admin and your calendar.' : ' (Could not save the trip. Check the Vercel logs.)'}</p>`) });
  const first = row.name.split(/\s+/)[0];
  const body = bike
    ? `<p style="margin:0 0 16px">Thank you. We have sizes for all ${n} of you. Your bikes are fitted at our partner shop and delivered to ${esc(row.address)} on ${esc(when)}, and we pick them up ${esc(row.return_txt)}.</p>${table}<p style="margin:18px 0 16px">Delivery is $${(row.fee / 100).toFixed(0)}${n > BIKE.included ? ` ($95 for the first four bikes and $20 for each after)` : ''}, plus the shop's own rental prices, with no markup. I'll confirm the bikes and the total and send one link to pay within a day.</p>`
    : `<p style="margin:0 0 16px">Thank you. Here's what we have: ${esc(FISH.trips[row.trip].toLowerCase())}, ${esc(FISH.lengths[row.length].toLowerCase())}, on ${esc(when)}, for ${n} angler${n === 1 ? '' : 's'}.</p>${table}<p style="margin:18px 0 16px">I'll confirm the day with our guide${row.boat !== 'none' ? ` and reserve your ${esc(FISH.boats[row.boat].toLowerCase())}` : ''}${row.licenses ? ', handle your fishing licenses' : ''}, then send the total and one link to pay within a day. Guide rates are the guide's own, with no markup.</p>`;
  await sendEmail({ to: row.email, replyTo: process.env.OWNER_INBOX, subject: bike ? `We have your bike sizes for ${dates}` : `Your fishing trip, ${dates}`,
    html: emailShell(`<p style="margin:0 0 16px">Hi ${esc(first)},</p>${body}<p style="margin:0 0 16px">If anything needs fixing, just reply to this email.</p><p style="margin:0 0 16px;font-size:14px;color:#6F685F">Cancel or change up to 48 hours before at no charge.${trip ? ` <a href="${SITE}/${bike ? 'bikes' : 'fishing'}?t=${trip.access_token}#cancel" style="color:#B4572B">Manage your order</a>.` : ''}</p><p style="margin:0">Casey Roberts<br>Ophir Stays · 970-779-8992</p>`) }).catch((e) => console.error('outdoor confirm', e.message));
  return json(res, 200, { ok: true, t: trip?.access_token || null });
}

// ---------- Airport rides ----------
// The partner meets the flight and drives the group to the home, and back for the return flight if asked. Casey confirms
// the fare with the partner, then uses Add charge in admin; the guest pays on /airport. Orders create a GEAR-R trip.
const okTime = (t) => /^\d{2}:\d{2}$/.test(String(t || ''));
// RAD takes no online bookings for pickups inside 12 hours: those are a phone call.
const tooSoon = (date, time) => new Date(mtISO(date, time)).getTime() - Date.now() < RIDE.minHours * 3600e3;
const soonMsg = () => `Rides within ${RIDE.minHours} hours are booked by phone so we can confirm a driver right away. Please call ${RIDE.phone}.`;
async function rideOrder(req, res, b) {
  if (b.ride_type === 'local') return localRide(req, res, b);
  const ci = okDate(b.check_in) ? b.check_in : '', co = okDate(b.check_out) ? b.check_out : '';
  const int = (v, lo, hi, d) => Math.max(lo, Math.min(hi, parseInt(v, 10) || d));
  const row = {
    kind: 'ride', name: clip(b.name, 120), email: clip(b.email, 160).toLowerCase(), phone: clip(b.phone, 40), address: clip(b.address, 240), notes: clip(b.notes, 2000),
    airport: RIDE.airports[b.airport] ? b.airport : 'dro', zone: RIDE.zones[b.zone] ? b.zone : 'other',
    delivery_date: okDate(b.delivery_date) ? b.delivery_date : '', arr_time: okTime(b.arr_time) ? b.arr_time : '', arr_flight: clip(b.arr_flight, 40),
    ret: !!b.ret, dep_date: okDate(b.dep_date) ? b.dep_date : '', dep_time: okTime(b.dep_time) ? b.dep_time : '', dep_flight: clip(b.dep_flight, 40),
    passengers: int(b.passengers, 1, 30, 2), bags: int(b.bags, 0, 60, 2), ski_bags: int(b.ski_bags, 0, 30, 0), car_seats: int(b.car_seats, 0, 10, 0), groceries: !!b.groceries,
  };
  if (!row.name || !row.address || !row.delivery_date || !row.arr_time || !ci || !co || co <= ci || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(row.email)
    || (row.ret && (!row.dep_date || !row.dep_time))) return json(res, 400, { error: 'Missing details' });
  if (tooSoon(row.delivery_date, row.arr_time)) return json(res, 400, { error: soonMsg() });
  const q0 = rideQuote(row);
  const nice = (x) => new Date(`${x}T12:00:00Z`).toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' });
  const short = (x) => new Date(`${x}T12:00:00Z`).toLocaleDateString('en-US', { month: 'long', day: 'numeric', timeZone: 'UTC' });
  const clock = (t) => { const [h, m] = t.split(':').map(Number); return `${(h % 12) || 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'am' : 'pm'}`; };
  const dates = `${short(ci)} to ${short(co)}`;
  const port = RIDE.airports[row.airport];
  const arr = `${nice(row.delivery_date)}, lands ${clock(row.arr_time)}${row.arr_flight ? ` on ${row.arr_flight}` : ''}`;
  const dep = row.ret ? `${nice(row.dep_date)}, flight ${clock(row.dep_time)}${row.dep_flight ? ` (${row.dep_flight})` : ''}` : '';
  const load = `${row.passengers} passenger${row.passengers === 1 ? '' : 's'}, ${row.bags} bag${row.bags === 1 ? '' : 's'}${row.ski_bags ? `, ${row.ski_bags} ski or board bag${row.ski_bags === 1 ? '' : 's'}` : ''}${row.car_seats ? `, ${row.car_seats} car seat${row.car_seats === 1 ? '' : 's'}` : ''}`;
  let trip = null, saved = true;
  try {
    if (okToken(b.t)) trip = await db.one('trips', `access_token=eq.${b.t}&external_id=like.GEAR-*`);
    if (!trip) [trip] = await db.insert('trips', [{ home_id: null, source: 'direct', external_id: `GEAR-R${Date.now().toString(36)}`, guest_name: row.name, guest_email: row.email,
      guest_phone: row.phone || null, check_in: ci, check_out: co, adults: row.passengers, children: 0, package: 'stay', status: 'planning' }]);
    else await db.update('trips', `id=eq.${trip.id}`, { guest_phone: row.phone || trip.guest_phone, status: 'planning' });
    const notes = [`Airport: ${port}`, `Arrival: ${arr}`, `Drop at: ${row.address}`, row.ret ? `Return: ${dep}` : 'One way, no return ride', load, row.groceries ? 'Grocery stop on the way in' : '', row.notes];
    await db.upsert('trip_answers', [{ trip_id: trip.id, arrival_time: arr, notes: notes.filter(Boolean).join('\n'), raw: { gear: row }, updated_at: new Date().toISOString() }], 'trip_id');
    await db.update('tasks', `trip_id=eq.${trip.id}&status=eq.open&created_by=eq.gear`, { status: 'cancelled' }).catch(() => {});
    const tomorrow = addDays(today(), 1);
    const T = (title, assignee, due) => ({ trip_id: trip.id, title: title.slice(0, 240), assignee, due_at: due, created_by: 'gear', approved: true });
    const [dh, dm] = (row.dep_time || '12:00').split(':').map(Number);
    const leave = `${String(Math.max(0, dh - (row.airport === 'dro' ? 2 : 5))).padStart(2, '0')}:${String(dm).padStart(2, '0')}`;
    await db.insert('tasks', [
      T(q0 ? `Check ${RIDE.partner} has ${row.name}'s ride on the schedule once paid (${port}, ${arr})` : `Book ${RIDE.partner} for ${row.name}: ${port}, ${arr}, to ${row.address}. ${load}. Then add the charge in admin`, 'Casey', mtISO(tomorrow, '10:00')),
      T(`Check ${row.name}'s flight${row.arr_flight ? ` ${row.arr_flight}` : ''} is on time and text them the driver's name`, 'Casey', mtISO(row.delivery_date, '08:00')),
      T(`Meet ${row.name}'s flight at ${port}, ${clock(row.arr_time)}${row.groceries ? ', grocery stop on the way' : ''}`, 'Transport partner', mtISO(row.delivery_date, row.arr_time)),
      ...(row.ret ? [T(`Pick up ${row.name} at ${row.address} for their ${clock(row.dep_time)} flight from ${port} (confirm the time with them the day before)`, 'Transport partner', mtISO(row.dep_date, leave))] : []),
      T(`Pay the transport invoice for ${row.name} (net of our commission)`, 'Casey', mtISO(addDays(row.ret ? row.dep_date : row.delivery_date, 10), '10:00')),
    ]);
  } catch (e) { saved = false; console.error('ride save', e.message); }

  const kv = [['Trip dates', dates], ['Airport', port], ['Arrival', arr], ['Drop at', row.address], ['Return', row.ret ? dep : 'One way'], ['Group', load], ['Grocery stop', row.groceries ? 'Yes' : 'No'], ['Email', row.email], ['Mobile', row.phone], ['Notes', row.notes]];
  const kvHtml = `<table style="font-size:15px;border-collapse:collapse;margin:0 0 18px">${kv.map(([k, v]) => `<tr><td style="padding:4px 14px 4px 0;color:#6F685F;vertical-align:top">${k}</td><td style="padding:4px 0">${esc(v || '—')}</td></tr>`).join('')}</table>`;
  await sendEmail({ to: process.env.OWNER_INBOX, replyTo: row.email, subject: `Airport ride: ${row.name}, ${row.passengers} passenger${row.passengers === 1 ? '' : 's'}, ${short(row.delivery_date)}`,
    html: emailShell(`<p><strong>${esc(row.name)}</strong> sent an airport ride request.${daysUntil(row.delivery_date) < RIDE.noticeDays ? ' <strong>Short notice. Call today.</strong>' : ''}</p>${kvHtml}<p style="color:#6F685F;font-size:13px;margin-top:18px">${q0 ? `Fare ${usd(q0.cents)} (${esc(q0.label)}) quoted automatically. ${esc(RIDE.partner)} gets the ride sheet the moment the guest pays.` : `Next: confirm with ${esc(RIDE.partner)}, then use Add charge on the trip in admin to send the fare and pay link.`}${saved ? ' Added to admin and your calendar.' : ' (Could not save the trip. Check the Vercel logs.)'}</p>`) });
  const first = row.name.split(/\s+/)[0];
  await sendEmail({ to: row.email, replyTo: process.env.OWNER_INBOX, subject: `Your airport ride, ${short(row.delivery_date)}`,
    html: emailShell(`<p style="margin:0 0 16px">Hi ${esc(first)},</p><p style="margin:0 0 16px">Thank you. A driver will meet your flight at ${esc(port)} on ${esc(arr)} and take you to ${esc(row.address)}${row.groceries ? ', with a stop for groceries on the way' : ''}.${row.ret ? ` We'll pick you up again for your flight on ${esc(dep)}.` : ''}</p>${kvHtml}<p style="margin:0 0 16px">${q0 ? `Your fare is ${usd(q0.cents)} (${esc(q0.label)}). Your driver is booked the moment it's paid. If checkout didn't finish, <a href="${SITE}/airport?t=${trip?.access_token || ''}#pay" style="color:#B4572B">pay here</a>.` : `I'll confirm the ride and the fare and send one link to pay within a day.`} Fares are our transport partner's own, with no markup. The day you fly in, I'll text you your driver's name.</p><p style="margin:0 0 16px">If anything needs fixing, just reply to this email.</p><p style="margin:0 0 16px;font-size:14px;color:#6F685F">Cancel or change up to 48 hours before at no charge.${trip ? ` <a href="${SITE}/airport?t=${trip.access_token}#cancel" style="color:#B4572B">Manage your ride</a>.` : ''}</p><p style="margin:0">Casey Roberts<br>Ophir Stays · 970-779-8992</p>`) }).catch((e) => console.error('ride confirm', e.message));
  // Live fare: create the charge now and send the guest straight to pay. RAD gets the ride sheet the moment it's paid.
  // No fare yet (a rate not set, another airport, 'somewhere else'): RAD gets the request now and Casey confirms the fare.
  let pay = null;
  const q = rideQuote(row);
  if (trip && q) {
    try {
      for (const x of await db.select('charges', `trip_id=eq.${trip.id}&status=eq.open`)) await db.update('charges', `id=eq.${x.id}`, { status: 'void' });
      const [c] = await db.insert('charges', [{ trip_id: trip.id, title: q.label, note: `${RIDE.partner} · ${row.passengers} passenger${row.passengers === 1 ? '' : 's'}`, amount_cents: q.cents }]);
      pay = { key: `charge_${c.id}`, cents: q.cents, label: q.label };
    } catch (e) { console.error('ride charge', e.message); }
  }
  if (trip && !pay) { try { await sendRideSheet(trip, null, 0, 0, 'request', row); } catch (e) { console.error('ride request to partner', e.message); } }
  return json(res, 200, { ok: true, saved, t: trip?.access_token, pay });
}

// Local rides and day trips: town to Purgatory, Silverton, Ouray, Telluride, Mesa Verde or dinner downtown, with an optional
// ride back the same day. Same flow as airport rides: Casey confirms the fare with the partner, then Add charge.
async function localRide(req, res, b) {
  const ci = okDate(b.check_in) ? b.check_in : '', co = okDate(b.check_out) ? b.check_out : '';
  const row = {
    kind: 'ride', ride_type: 'local', name: clip(b.name, 120), email: clip(b.email, 160).toLowerCase(), phone: clip(b.phone, 40), address: clip(b.address, 240), notes: clip(b.notes, 2000),
    dest: RIDE.dests[b.dest] ? b.dest : 'other', dest_other: clip(b.dest_other, 160), zone: RIDE.zones[b.zone] ? b.zone : 'other',
    delivery_date: okDate(b.l_date) ? b.l_date : '', arr_time: okTime(b.l_time) ? b.l_time : '', ret: !!b.l_ret, back_time: okTime(b.l_back) ? b.l_back : '',
    passengers: Math.max(1, Math.min(30, parseInt(b.passengers, 10) || 2)), ski_bags: Math.max(0, Math.min(30, parseInt(b.ski_bags, 10) || 0)), car_seats: Math.max(0, Math.min(10, parseInt(b.car_seats, 10) || 0)),
  };
  if (!row.name || !row.address || !row.delivery_date || !row.arr_time || !ci || !co || co <= ci || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(row.email)
    || (row.dest === 'other' && !row.dest_other) || (row.ret && !row.back_time)) return json(res, 400, { error: 'Missing details' });
  if (tooSoon(row.delivery_date, row.arr_time)) return json(res, 400, { error: soonMsg() });
  const q0 = rideQuote(row);
  row.dep_date = row.ret ? row.delivery_date : '';
  const nice = (x) => new Date(`${x}T12:00:00Z`).toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' });
  const short = (x) => new Date(`${x}T12:00:00Z`).toLocaleDateString('en-US', { month: 'long', day: 'numeric', timeZone: 'UTC' });
  const clock = (t) => { const [h, m] = t.split(':').map(Number); return `${(h % 12) || 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'am' : 'pm'}`; };
  const dest = row.dest === 'other' ? row.dest_other : RIDE.dests[row.dest];
  const when = `${nice(row.delivery_date)}, pickup ${clock(row.arr_time)}`;
  const back = row.ret ? `ride back at ${clock(row.back_time)}` : 'one way';
  const load = `${row.passengers} passenger${row.passengers === 1 ? '' : 's'}${row.ski_bags ? `, ${row.ski_bags} pair${row.ski_bags === 1 ? '' : 's'} of skis or boards` : ''}${row.car_seats ? `, ${row.car_seats} car seat${row.car_seats === 1 ? '' : 's'}` : ''}`;
  let trip = null, saved = true;
  try {
    if (okToken(b.t)) trip = await db.one('trips', `access_token=eq.${b.t}&external_id=like.GEAR-*`);
    if (!trip) [trip] = await db.insert('trips', [{ home_id: null, source: 'direct', external_id: `GEAR-R${Date.now().toString(36)}`, guest_name: row.name, guest_email: row.email,
      guest_phone: row.phone || null, check_in: ci, check_out: co, adults: row.passengers, children: 0, package: 'stay', status: 'planning' }]);
    else await db.update('trips', `id=eq.${trip.id}`, { guest_phone: row.phone || trip.guest_phone, status: 'planning' });
    const notes = [`Ride to: ${dest}`, `Pickup at: ${row.address}`, `When: ${when}`, `Return: ${back}`, load, row.notes];
    await db.upsert('trip_answers', [{ trip_id: trip.id, arrival_time: when, notes: notes.filter(Boolean).join('\n'), raw: { gear: row }, updated_at: new Date().toISOString() }], 'trip_id');
    await db.update('tasks', `trip_id=eq.${trip.id}&status=eq.open&created_by=eq.gear`, { status: 'cancelled' }).catch(() => {});
    const tomorrow = addDays(today(), 1);
    const T = (title, assignee, due) => ({ trip_id: trip.id, title: title.slice(0, 240), assignee, due_at: due, created_by: 'gear', approved: true });
    await db.insert('tasks', [
      T(q0 ? `Check ${RIDE.partner} has ${row.name}'s ride to ${dest} on the schedule once paid (${when})` : `Book ${RIDE.partner} for ${row.name}: ${row.address} to ${dest}, ${when}, ${back}. ${load}. Then add the charge in admin`, 'Casey', mtISO(tomorrow, '10:00')),
      T(`Pick up ${row.name} at ${row.address} for ${dest}`, 'Transport partner', mtISO(row.delivery_date, row.arr_time)),
      ...(row.ret ? [T(`Bring ${row.name}'s group back from ${dest}`, 'Transport partner', mtISO(row.delivery_date, row.back_time))] : []),
      T(`Pay the transport invoice for ${row.name} (net of our commission)`, 'Casey', mtISO(addDays(row.delivery_date, 10), '10:00')),
    ]);
  } catch (e) { saved = false; console.error('local ride save', e.message); }
  const kv = [['Trip dates', `${short(ci)} to ${short(co)}`], ['Ride to', dest], ['Pickup at', row.address], ['When', when], ['Return', back], ['Group', load], ['Email', row.email], ['Mobile', row.phone], ['Notes', row.notes]];
  const kvHtml = `<table style="font-size:15px;border-collapse:collapse;margin:0 0 18px">${kv.map(([k, v]) => `<tr><td style="padding:4px 14px 4px 0;color:#6F685F;vertical-align:top">${k}</td><td style="padding:4px 0">${esc(v || '—')}</td></tr>`).join('')}</table>`;
  await sendEmail({ to: process.env.OWNER_INBOX, replyTo: row.email, subject: `Ride: ${row.name} to ${dest}, ${short(row.delivery_date)}`,
    html: emailShell(`<p><strong>${esc(row.name)}</strong> sent a ride request.${daysUntil(row.delivery_date) < RIDE.noticeDays ? ' <strong>Short notice. Call today.</strong>' : ''}</p>${kvHtml}<p style="color:#6F685F;font-size:13px;margin-top:18px">${q0 ? `Fare ${usd(q0.cents)} (${esc(q0.label)}) quoted automatically. ${esc(RIDE.partner)} gets the ride sheet the moment the guest pays.` : `Next: confirm with ${esc(RIDE.partner)}, then use Add charge on the trip in admin to send the fare and pay link.`}${saved ? ' Added to admin and your calendar.' : ' (Could not save the trip. Check the Vercel logs.)'}</p>`) });
  await sendEmail({ to: row.email, replyTo: process.env.OWNER_INBOX, subject: `Your ride to ${dest}, ${short(row.delivery_date)}`,
    html: emailShell(`<p style="margin:0 0 16px">Hi ${esc(row.name.split(/\s+/)[0])},</p><p style="margin:0 0 16px">Thank you. A driver will pick you up at ${esc(row.address)} on ${esc(when)} for ${esc(dest)}${row.ret ? `, and bring you back at ${esc(clock(row.back_time))}` : ''}.</p>${kvHtml}<p style="margin:0 0 16px">${q0 ? `Your fare is ${usd(q0.cents)} (${esc(q0.label)}). Your driver is booked the moment it's paid. If checkout didn't finish, <a href="${SITE}/airport?t=${trip?.access_token || ''}#pay" style="color:#B4572B">pay here</a>.` : `I'll confirm the ride and the fare and send one link to pay within a day.`} Fares are our transport partner's own, with no markup.</p><p style="margin:0 0 16px;font-size:14px;color:#6F685F">Cancel or change up to 48 hours before at no charge.${trip ? ` <a href="${SITE}/airport?t=${trip.access_token}#cancel" style="color:#B4572B">Manage your ride</a>.` : ''}</p><p style="margin:0">Casey Roberts<br>Ophir Stays · 970-779-8992</p>`) }).catch((e) => console.error('local ride confirm', e.message));
  // Live fare: create the charge now and send the guest straight to pay. RAD gets the ride sheet the moment it's paid.
  // No fare yet (a rate not set, another airport, 'somewhere else'): RAD gets the request now and Casey confirms the fare.
  let pay = null;
  const q = rideQuote(row);
  if (trip && q) {
    try {
      for (const x of await db.select('charges', `trip_id=eq.${trip.id}&status=eq.open`)) await db.update('charges', `id=eq.${x.id}`, { status: 'void' });
      const [c] = await db.insert('charges', [{ trip_id: trip.id, title: q.label, note: `${RIDE.partner} · ${row.passengers} passenger${row.passengers === 1 ? '' : 's'}`, amount_cents: q.cents }]);
      pay = { key: `charge_${c.id}`, cents: q.cents, label: q.label };
    } catch (e) { console.error('ride charge', e.message); }
  }
  if (trip && !pay) { try { await sendRideSheet(trip, null, 0, 0, 'request', row); } catch (e) { console.error('ride request to partner', e.message); } }
  return json(res, 200, { ok: true, saved, t: trip?.access_token, pay });
}
