// Ski gear intake at /gear. GET ?t=<token> prefills from a gear trip created in admin. POST saves the sizes:
// with a token, onto that trip (party, answers, tasks for the calendar); without one, to "gear_requests" if it exists.
// Either way Casey gets the sizes by email and the guest gets a confirmation.
import { db, json, readBody, sendEmail, emailShell, esc, mtISO, SITE } from './_lib.js';

export const CANCEL_DAYS = 14;
export const DELIVERY_FEE = 95; // dollars per group, delivery and pickup, paid to Ophir
const daysUntil = (date) => Math.round((new Date(`${date}T12:00:00Z`) - new Date(`${new Date().toLocaleDateString('en-CA', { timeZone: 'America/Denver' })}T12:00:00Z`)) / 864e5);
const POLICY = `Cancel up to ${CANCEL_DAYS} days before you arrive for a full refund.`;
const okToken = (t) => /^[a-f0-9]{24,64}$/.test(String(t || ''));
const cm = (h) => { const s = String(h).toLowerCase(); let m = s.match(/(\d)\s*(?:ft|'|′|feet)\s*(\d{1,2})?/); if (m) return Math.round((+m[1] * 12 + (+m[2] || 0)) * 2.54);
  m = s.match(/(\d{3})\s*cm/); if (m) return +m[1]; m = s.match(/^(\d)\s*[.,]\s*(\d{1,2})$/); if (m) return Math.round((+m[1] * 12 + +m[2]) * 2.54); return null; };
const kg = (w) => { const n = parseFloat(w); return Number.isFinite(n) && n > 20 && n < 500 ? Math.round(n / 2.205) : null; };
const ageGroup = (a) => { const n = parseInt(a, 10); return !Number.isFinite(n) ? 'adult' : n < 13 ? 'child' : n < 18 ? 'teen' : 'adult'; };

const clip = (v, n) => String(v ?? '').trim().slice(0, n);

export default async function handler(req, res) {
  if (req.method === 'GET') {
    if (!okToken(req.query.t)) return json(res, 400, { error: 'Invalid link' });
    try {
      const trip = await db.one('trips', `access_token=eq.${req.query.t}&external_id=like.GEAR-*`);
      if (!trip) return json(res, 404, { error: 'Not found' });
      return json(res, 200, { name: trip.guest_name, email: trip.guest_email, phone: trip.guest_phone, check_in: trip.check_in, check_out: trip.check_out, skiers: trip.adults || 1, status: trip.status, can_cancel: trip.status !== 'cancelled' && daysUntil(trip.check_in) >= CANCEL_DAYS,
        charges: (await db.select('charges', `trip_id=eq.${trip.id}&status=neq.void&order=created_at.asc`)).map((c) => ({ key: `charge_${c.id}`, title: c.title, note: c.note, cents: c.amount_cents, status: c.status })) });
    } catch (e) { console.error('gear get', e); return json(res, 500, { error: 'Unavailable' }); }
  }
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed' });
  try {
    const b = readBody(req);
    if (b.website) return json(res, 200, { ok: true }); // honeypot
    if (b.action === 'cancel') {
      if (!okToken(b.t)) return json(res, 400, { error: 'Invalid link' });
      const trip = await db.one('trips', `access_token=eq.${b.t}&external_id=like.GEAR-*`);
      if (!trip) return json(res, 404, { error: 'Not found' });
      if (trip.status === 'cancelled') return json(res, 200, { ok: true, already: true });
      if (daysUntil(trip.check_in) < CANCEL_DAYS) return json(res, 409, { error: `Your arrival is less than ${CANCEL_DAYS} days away, so please text Casey at 970-779-8992 or reply to his email and he'll sort it out with you.` });
      await db.update('trips', `id=eq.${trip.id}`, { status: 'cancelled' });
      await db.update('tasks', `trip_id=eq.${trip.id}&status=eq.open`, { status: 'cancelled' });
      await db.insert('tasks', [{ trip_id: trip.id, title: `Cancelled: tell the shop and refund anything ${trip.guest_name} paid`, assignee: 'Casey', due_at: new Date(Date.now() + 4 * 36e5).toISOString(), created_by: 'gear', approved: true }]);
      const first = String(trip.guest_name).split(/\s+/)[0];
      await sendEmail({ to: process.env.OWNER_INBOX, replyTo: trip.guest_email || undefined, subject: `Gear order cancelled: ${trip.guest_name}, ${trip.check_in}`,
        html: emailShell(`<p><strong>${esc(trip.guest_name)}</strong> cancelled their gear delivery for ${esc(trip.check_in)} to ${esc(trip.check_out)}, ${daysUntil(trip.check_in)} days before arrival. That's inside the full-refund window.</p><p>Tell the shop, and refund anything they paid in full. The trip is marked cancelled in admin.</p>`) });
      if (trip.guest_email) await sendEmail({ to: trip.guest_email, replyTo: process.env.OWNER_INBOX, subject: 'Your gear order is cancelled',
        html: emailShell(`<p style="margin:0 0 16px">Hi ${esc(first)},</p><p style="margin:0 0 16px">Your ski gear delivery is cancelled. Anything you've paid will be refunded in full, and you'll see it within 5 to 10 business days.</p><p style="margin:0 0 16px">If your plans change again, just reply to this email and we'll set it back up.</p><p style="margin:0">Casey Roberts<br>Ophir Stays · 970-779-8992</p>`) }).catch((e) => console.error('cancel confirm', e.message));
      return json(res, 200, { ok: true });
    }
    const row = {
      name: clip(b.name, 120), email: clip(b.email, 160).toLowerCase(), phone: clip(b.phone, 40),
      dates: clip(b.dates, 120), address: clip(b.address, 240), dropoff: b.dropoff === 'leave' ? 'leave' : 'meet', arrival: clip(b.arrival, 120), ski_days: clip(b.ski_days, 120), notes: clip(b.notes, 2000),
      skiers: (Array.isArray(b.skiers) ? b.skiers : []).slice(0, 15).map((s) => ({
        name: clip(s.name, 80), age: clip(s.age, 10), gear: clip(s.gear, 40), height: clip(s.height, 30), weight: clip(s.weight, 20),
        shoe: clip(s.shoe, 30), level: clip(s.level, 20), helmet: !!s.helmet, poles: !!s.poles,
      })),
    };
    if (!row.name || !row.dates || !row.address || !row.skiers.length || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(row.email)) return json(res, 400, { error: 'Missing details' });
    let saved = true, trip = null;
    if (okToken(b.t)) {
      try { trip = await db.one('trips', `access_token=eq.${b.t}&external_id=like.GEAR-*`); } catch (e) { console.error('gear trip', e.message); }
    }
    if (trip) {
      try {
        await db.remove('party_members', `trip_id=eq.${trip.id}`);
        await db.insert('party_members', row.skiers.map((k) => ({ trip_id: trip.id, name: k.name || 'Skier', age_group: ageGroup(k.age), height_cm: cm(k.height), weight_kg: kg(k.weight), boot_size: k.shoe || null, ski_level: k.level || null,
          notes: [k.gear, k.age ? `age ${k.age}` : '', `height ${k.height}`, k.helmet ? 'helmet' : 'no helmet', k.poles ? 'poles' : 'no poles'].filter(Boolean).join(' · ') })));
        await db.upsert('trip_answers', [{ trip_id: trip.id, arrival_time: row.arrival || null, notes: [`Staying at: ${row.address}`, row.dropoff === 'leave' ? 'Delivery: leave in garage or locked space' : 'Delivery: someone will be there', row.ski_days ? `Ski days: ${row.ski_days}` : '', row.notes].filter(Boolean).join('\n'), raw: { gear: row }, updated_at: new Date().toISOString() }], 'trip_id');
        await db.update('trips', `id=eq.${trip.id}`, { guest_phone: row.phone || trip.guest_phone, adults: row.skiers.length, status: 'planning' });
        const waiting = (await db.select('tasks', `trip_id=eq.${trip.id}&status=eq.open&select=id,title`)).filter((k) => k.title.startsWith('Waiting on gear sizes'));
        for (const k of waiting) await db.update('tasks', `id=eq.${k.id}`, { status: 'done' });
        await db.update('tasks', `trip_id=eq.${trip.id}&status=eq.open&created_by=eq.gear`, { status: 'cancelled' }).catch(() => {}); // a resubmission replaces earlier gear tasks
        const tomorrow = new Date(Date.now() + 864e5).toLocaleDateString('en-CA', { timeZone: 'America/Denver' });
        const n = row.skiers.length;
        await db.insert('tasks', [
          { trip_id: trip.id, title: `Send ${trip.guest_name}'s gear sizes to the shop and confirm price`, assignee: 'Casey', due_at: mtISO(tomorrow, '10:00'), created_by: 'gear', approved: true },
          { trip_id: trip.id, title: `Grab gear at the shop and deliver: ${n} skier${n === 1 ? '' : 's'} for ${trip.guest_name} at ${row.address}${row.dropoff === 'leave' ? ' (leave in garage, code in notes)' : ' (text guest, hand off at door)'}`.slice(0, 240), assignee: 'Driver', due_at: mtISO(trip.check_in, '15:00'), created_by: 'gear', approved: true },
          { trip_id: trip.id, title: `Pick up ${trip.guest_name}'s rental gear and return it to the shop`, assignee: 'Driver', due_at: mtISO(trip.check_out, '10:00'), created_by: 'gear', approved: true },
        ]);
      } catch (e) { saved = false; console.error('gear trip save', e.message); }
    } else {
      try { await db.insert('gear_requests', [row]); } catch (e) { saved = false; console.error('gear save', e.message); }
    }

    const th = (t) => `<th style="text-align:left;padding:6px 10px 6px 0;font-family:Arial,sans-serif;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#6F685F;border-bottom:1px solid #E7E1D6">${t}</th>`;
    const td = (t) => `<td style="padding:6px 10px 6px 0;font-size:14px;border-bottom:1px solid #F0EBE3">${esc(t || '—')}</td>`;
    const table = `<table style="border-collapse:collapse;width:100%"><tr>${['Name', 'Age', 'Rents', 'Height', 'Lb', 'Shoe', 'Level', 'Helmet', 'Poles'].map(th).join('')}</tr>${row.skiers.map((s) => `<tr>${[s.name, s.age, s.gear, s.height, s.weight, s.shoe, s.level, s.helmet ? 'Yes' : 'No', s.poles ? 'Yes' : 'No'].map(td).join('')}</tr>`).join('')}</table>`;
    const kv = [['Dates', row.dates], ['Staying at', row.address], ['Delivery', row.dropoff === 'leave' ? 'Leave in garage or locked space (see notes)' : 'Someone will be there'], ['Arrival', row.arrival], ['Ski days', row.ski_days], ['Email', row.email], ['Mobile', row.phone], ['Notes', row.notes]];
    const kvHtml = `<table style="font-size:15px;border-collapse:collapse;margin:0 0 18px">${kv.map(([k, v]) => `<tr><td style="padding:4px 14px 4px 0;color:#6F685F;vertical-align:top">${k}</td><td style="padding:4px 0">${esc(v || '—')}</td></tr>`).join('')}</table>`;

    await sendEmail({
      to: process.env.OWNER_INBOX, replyTo: row.email,
      subject: `Gear sizes: ${row.name}, ${row.skiers.length} skier${row.skiers.length === 1 ? '' : 's'}, ${row.dates}`,
      html: emailShell(`<p><strong>${esc(row.name)}</strong> sent sizes for ski gear delivery.</p>${kvHtml}${table}<p style="color:#6F685F;font-size:13px;margin-top:18px">Reply to this email to answer them directly. Next: send the sizes to the shop, then confirm the price and delivery window.${trip ? (saved ? ' Added to the trip in admin and to your calendar.' : ' (Could not update the trip in admin. Check the Vercel logs.)') : (saved ? '' : ' (Not saved to Supabase: run supabase/gear.sql.)')}</p>`),
    });
    const first = row.name.split(/\s+/)[0];
    await sendEmail({
      to: row.email, replyTo: process.env.OWNER_INBOX,
      subject: `We have your sizes for ${row.dates}`,
      html: emailShell(`<p style="margin:0 0 16px">Hi ${esc(first)},</p><p style="margin:0 0 16px">Thank you. We have sizes for all ${row.skiers.length} of you. I'm passing them to the shop now and will email you within a day with the price and your delivery window.</p>${table}<p style="margin:18px 0 16px">If anything here needs fixing, just reply to this email.</p><p style="margin:0 0 16px;font-size:14px;color:#6F685F">${POLICY}${trip ? ` <a href="${SITE}/gear?t=${trip.access_token}#cancel" style="color:#B4572B">Manage or cancel your order</a>.` : ''}</p><p style="margin:0">Casey Roberts<br>Ophir Stays · 970-779-8992</p>`),
    }).catch((e) => console.error('gear confirm', e.message));
    return json(res, 200, { ok: true });
  } catch (e) {
    console.error('gear', e);
    return json(res, 500, { error: 'Could not send' });
  }
}
