// Email list signup. POST { email, list: 'guest' | 'owner', source } -> saved in Supabase table "subscribers".
// Casey gets a short email for each new signup; the full list is in admin (Email list).
import { db, json, readBody, sendEmail, emailShell, esc } from './_lib.js';

export default async function handler(req, res) {
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed' });
  try {
    const b = readBody(req);
    if (b.website) return json(res, 200, { ok: true }); // honeypot
    // Bots post straight to the API or submit within a second of the page loading. Real forms send the time on page (ms).
    const el = Number(b.el);
    if (!Number.isFinite(el) || el < 2500) return json(res, 200, { ok: true });
    const email = String(b.email || '').trim().toLowerCase().slice(0, 160);
    // Throwaway domains and random-string addresses used by signup bots.
    if (/@(educolm\.us|[a-z0-9-]+\.(xyz|top|click|monster|cfd|sbs))$/.test(email)) return json(res, 200, { ok: true });
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return json(res, 400, { error: 'Invalid email' });
    const list = b.list === 'owner' ? 'owner' : 'guest';
    const source = String(b.source || 'site').slice(0, 120);
    let isNew = true;
    try { isNew = !(await db.one('subscribers', `email=eq.${encodeURIComponent(email)}&list=eq.${list}`)); } catch (e) { /* treat as new */ }
    await db.upsert('subscribers', [{ email, list, source, unsubscribed: false }], 'email,list');
    if (isNew && process.env.OWNER_INBOX) {
      await sendEmail({ to: process.env.OWNER_INBOX, replyTo: email, subject: `New ${list === 'owner' ? 'owner' : 'guest'} signup: ${email}`,
        html: emailShell(`<p><strong>${esc(email)}</strong> joined the ${list === 'owner' ? 'owner list (statement checklist)' : 'guest list (first pick of 2027 dates)'}.</p><p style="color:#6F685F;font-size:14px">From: ${esc(source)}. The full list is in admin, under Email list.</p>`) }).catch((e) => console.error('signup notify', e.message));
    }
    return json(res, 200, { ok: true });
  } catch (e) {
    console.error('subscribe', e);
    return json(res, 500, { error: 'Could not subscribe' });
  }
}
