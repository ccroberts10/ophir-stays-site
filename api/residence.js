// Ophir Residence inquiries (private home care for homes that are not rented).
// POST (public form): emails Casey the inquiry and thanks the requester. Nothing is stored.
import { json, readBody, esc, sendEmail, emailShell } from './_lib.js';

const clip = (s, n) => String(s ?? '').trim().slice(0, n);
const env = (k) => (process.env[k] || '').trim();
const PLANS = { watch: 'Watch ($395 a month)', residence: 'Residence ($895 a month)' };

export default async function handler(req, res) {
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed' });
  let b;
  try { b = readBody(req); } catch (_) { return json(res, 400, { error: 'Invalid request' }); }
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
