// Ski gear intake. POST from /gear -> saved to Supabase "gear_requests" (if the table exists), emailed to Casey, and confirmed to the guest.
import { db, json, readBody, sendEmail, emailShell, esc } from './_lib.js';

const clip = (v, n) => String(v ?? '').trim().slice(0, n);

export default async function handler(req, res) {
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed' });
  try {
    const b = readBody(req);
    if (b.website) return json(res, 200, { ok: true }); // honeypot
    const row = {
      name: clip(b.name, 120), email: clip(b.email, 160).toLowerCase(), phone: clip(b.phone, 40),
      dates: clip(b.dates, 120), address: clip(b.address, 240), arrival: clip(b.arrival, 120), ski_days: clip(b.ski_days, 120), notes: clip(b.notes, 2000),
      skiers: (Array.isArray(b.skiers) ? b.skiers : []).slice(0, 15).map((s) => ({
        name: clip(s.name, 80), age: clip(s.age, 10), gear: clip(s.gear, 40), height: clip(s.height, 30), weight: clip(s.weight, 20),
        shoe: clip(s.shoe, 30), level: clip(s.level, 20), helmet: !!s.helmet, poles: !!s.poles,
      })),
    };
    if (!row.name || !row.dates || !row.address || !row.skiers.length || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(row.email)) return json(res, 400, { error: 'Missing details' });
    let saved = true;
    try { await db.insert('gear_requests', [row]); } catch (e) { saved = false; console.error('gear save', e.message); }

    const th = (t) => `<th style="text-align:left;padding:6px 10px 6px 0;font-family:Arial,sans-serif;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#6F685F;border-bottom:1px solid #E7E1D6">${t}</th>`;
    const td = (t) => `<td style="padding:6px 10px 6px 0;font-size:14px;border-bottom:1px solid #F0EBE3">${esc(t || '—')}</td>`;
    const table = `<table style="border-collapse:collapse;width:100%"><tr>${['Name', 'Age', 'Rents', 'Height', 'Lb', 'Shoe', 'Level', 'Helmet', 'Poles'].map(th).join('')}</tr>${row.skiers.map((s) => `<tr>${[s.name, s.age, s.gear, s.height, s.weight, s.shoe, s.level, s.helmet ? 'Yes' : 'No', s.poles ? 'Yes' : 'No'].map(td).join('')}</tr>`).join('')}</table>`;
    const kv = [['Dates', row.dates], ['Staying at', row.address], ['Arrival', row.arrival], ['Ski days', row.ski_days], ['Email', row.email], ['Mobile', row.phone], ['Notes', row.notes]];
    const kvHtml = `<table style="font-size:15px;border-collapse:collapse;margin:0 0 18px">${kv.map(([k, v]) => `<tr><td style="padding:4px 14px 4px 0;color:#6F685F;vertical-align:top">${k}</td><td style="padding:4px 0">${esc(v || '—')}</td></tr>`).join('')}</table>`;

    await sendEmail({
      to: process.env.OWNER_INBOX, replyTo: row.email,
      subject: `Gear sizes: ${row.name}, ${row.skiers.length} skier${row.skiers.length === 1 ? '' : 's'}, ${row.dates}`,
      html: emailShell(`<p><strong>${esc(row.name)}</strong> sent sizes for ski gear delivery.</p>${kvHtml}${table}<p style="color:#6F685F;font-size:13px;margin-top:18px">Reply to this email to answer them directly. Next: send the sizes to the shop, then confirm the price and delivery window.${saved ? '' : ' (Not saved to Supabase: run supabase/gear.sql.)'}</p>`),
    });
    const first = row.name.split(/\s+/)[0];
    await sendEmail({
      to: row.email, replyTo: process.env.OWNER_INBOX,
      subject: `We have your sizes for ${row.dates}`,
      html: emailShell(`<p style="margin:0 0 16px">Hi ${esc(first)},</p><p style="margin:0 0 16px">Thank you. We have sizes for all ${row.skiers.length} of you. I'm passing them to the shop now and will email you within a day with the price and your delivery window.</p>${table}<p style="margin:18px 0 16px">If anything here needs fixing, just reply to this email.</p><p style="margin:0">Casey Roberts<br>Ophir Stays · 970-779-8992</p>`),
    }).catch((e) => console.error('gear confirm', e.message));
    return json(res, 200, { ok: true });
  } catch (e) {
    console.error('gear', e);
    return json(res, 500, { error: 'Could not send' });
  }
}
