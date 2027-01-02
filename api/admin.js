// Admin API for Casey. Every call needs header x-admin-key = ADMIN_PASSWORD.
// POST { action: 'list' | 'detail' | 'approve' | 'replan' | 'simulate' | 'task' | 'resend_welcome' | 'send_upgrade' | 'preview_upgrade', ... }
import { db, json, readBody, isAdmin, loadTrip, createTrip, planTrip, approveTrip, sendWelcome, sendUpgradeOffer, upgradeEmailHtml, menuFor, paidAddons, sendEmail, emailShell, esc, SITE, MANUAL_SECTIONS, cleanManual, mtISO, calendarToken, SKI_SHOP, skiEstimate, aiJSON } from './_lib.js';
import { POLICY as GEAR_POLICY, estimateHtml } from './gear.js';
import { computeEstimate, AREAS, FEATURES } from './_model.js';
import { notifyShop } from './_ski.js';
import { stayRows, ASK_CATS, ASK_URG, ASK_STATUS } from './residence.js';
import { sendReport, verdict } from './_visits.js';
import { listDispatch, saveVendor, postJob, setJob } from './_dispatch.js';

const money = (n) => '$' + Math.round(n).toLocaleString('en-US');

const addDays = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return d.toISOString().slice(0, 10); };
const SAMPLE_NAMES = ['Taylor Brooks', 'Morgan Hale', 'Jordan Pierce', 'Avery Collins', 'Riley Dawson'];

export default async function handler(req, res) {
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed' });
  if (!isAdmin(req)) return json(res, 401, { error: 'Wrong password' });
  const b = readBody(req);
  try {
    switch (b.action) {
      case 'dispatch_list': { try { return json(res, 200, await listDispatch()); } catch (e) { return json(res, 200, { missing: true }); } }
      case 'vendor_save': return json(res, 200, { ok: true, vendor: await saveVendor(b) });
      case 'job_post': return json(res, 200, { ok: true, ...(await postJob(b)) });
      case 'job_set': return json(res, 200, await setJob(b));
      case 'res_list': {
        const since = new Date(Date.now() - 30 * 864e5).toISOString().slice(0, 10);
        const [homes, stays, checkers, visits] = await Promise.all([db.select('res_homes', 'order=created_at.asc'), db.select('res_stays', `status=neq.cancelled&depart=gte.${since}&order=arrive.asc&limit=200`),
          db.select('res_checkers', 'order=created_at.asc').catch(() => []), db.select('res_visits', 'order=started_at.desc&limit=40').catch(() => [])]);
        const H = Object.fromEntries(homes.map((h) => [h.id, h]));
        const asks = await db.select('res_asks', 'status=in.(new,on_it)&order=created_at.asc&limit=100').catch(() => null);
        return json(res, 200, { asks: asks === null ? null : asks.map((x) => ({ ...x, home: H[x.home_id]?.name || '', cat: ASK_CATS[x.category] || 'Something else', urg: ASK_URG[x.urgency] || '' })), homes: homes.map((h) => ({ ...h, link: `${SITE}/my-home?t=${h.token}` })), stays: stays.map((st) => ({ ...st, rows: stayRows(st) })),
          checkers: checkers.map((c) => ({ id: c.id, name: c.name, phone: c.phone, active: c.active, link: `${SITE}/check?k=${c.token}` })),
          visits: visits.map((v) => ({ id: v.id, home: H[v.home_id]?.name || '', status: v.status, started_at: v.started_at, finished_at: v.finished_at, verdict: verdict(v)[0], asks: (v.asks || []).length, photos: (v.photos || []).length, checker: (checkers.find((c) => c.id === v.checker_id) || {}).name || '', link: H[v.home_id] ? `${SITE}/visit?t=${H[v.home_id].token}&v=${v.id}` : '' })) });
      }
      case 'res_home_save': {
        const c = (x, n) => String(x ?? '').trim().slice(0, n);
        const row = { name: c(b.name, 120), address: c(b.address, 200), owners: c(b.owners, 120), email: c(b.email, 300), phone: c(b.phone, 40), plan: ['watch', 'rental'].includes(b.plan) ? b.plan : 'residence', notes: c(b.notes, 2000), access_notes: c(b.access_notes, 1000), auto_send: b.auto_send === true || b.auto_send === 'on' };
        if (!row.name) return json(res, 400, { error: 'Give the home a name' });
        const [h] = b.id ? await db.update('res_homes', `id=eq.${b.id}`, row) : await db.insert('res_homes', [row]);
        return json(res, 200, { home: h, link: `${SITE}/my-home?t=${h.token}` });
      }
      case 'res_checker_save': {
        const name = String(b.name || '').trim().slice(0, 80);
        if (!name) return json(res, 400, { error: 'Give the checker a name' });
        const [c] = await db.insert('res_checkers', [{ name, phone: String(b.phone || '').trim().slice(0, 30) }]);
        return json(res, 200, { link: `${SITE}/check?k=${c.token}` });
      }
      case 'res_visit_send': {
        const v = await db.one('res_visits', `id=eq.${b.id}`);
        if (v.status === 'open') return json(res, 400, { error: 'This visit is not finished yet' });
        const to = await sendReport(v);
        return json(res, 200, { to });
      }
      case 'res_ask_status': {
        const x = await db.one('res_asks', `id=eq.${String(b.id || '').replace(/[^0-9a-f-]/g, '')}`);
        const status = ASK_STATUS[b.status] ? b.status : 'on_it';
        const reply = String(b.reply || '').trim().slice(0, 1500);
        await db.update('res_asks', `id=eq.${x.id}`, { status, reply: reply || x.reply, updated_at: new Date().toISOString() });
        const h = await db.one('res_homes', `id=eq.${x.home_id}`);
        const to = String(h.email || '').split(',').map((e) => e.trim()).filter(Boolean);
        if (to.length && b.email !== false) {
          const head = status === 'done' ? 'Done.' : status === 'declined' ? 'About your request' : "I'm on it.";
          await sendEmail({ to, replyTo: process.env.OWNER_INBOX, subject: status === 'done' ? 'Done' : status === 'declined' ? 'About your request' : 'On it',
            html: emailShell(`<p>${esc(h.owners || 'Hello')},</p><p>${head}${reply ? ' ' + esc(reply).replace(/\n/g, '<br>') : ''}</p><p style="color:#6F685F">Your request: ${esc(x.what).replace(/\n/g, '<br>')}</p><p>Casey</p><p style="font-size:13px"><a href="${SITE}/my-home?t=${h.token}">Your home page</a></p>`) });
        }
        return json(res, 200, { ok: true });
      }
      case 'res_stay_status': {
        const st = await db.one('res_stays', `id=eq.${b.id}`);
        const status = ['new', 'confirmed', 'cancelled'].includes(b.status) ? b.status : 'new';
        await db.update('res_stays', `id=eq.${st.id}`, { status });
        if (status === 'confirmed' && b.email !== false) {
          const h = await db.one('res_homes', `id=eq.${st.home_id}`);
          const to = String(h.email || '').split(',').map((x) => x.trim()).filter(Boolean);
          if (to.length) {
            const rows = stayRows(st).filter(([, v]) => v).map(([k, v]) => `<tr><td style="padding:5px 14px 5px 0;color:#6F685F;vertical-align:top;white-space:nowrap">${esc(k)}</td><td style="padding:5px 0">${esc(v).replace(/\n/g, '<br>')}</td></tr>`).join('');
            const note = String(b.note || '').trim().slice(0, 1500);
            await sendEmail({ to, replyTo: process.env.OWNER_INBOX, subject: 'Your stay is set', html: emailShell(`<p>${esc(h.owners || 'Hello')},</p><p>You're all set. Everything below is booked and the house will be ready when you get here.</p>${note ? `<p>${esc(note).replace(/\n/g, '<br>')}</p>` : ''}<table style="font-size:14px">${rows}</table><p>Safe travels.</p><p>Casey Roberts<br>Ophir Residence · 970-779-8992</p>`) });
          }
        }
        return json(res, 200, { ok: true });
      }
      case 'list': {
        const trips = await db.select('trips', 'select=id,guest_name,guest_email,check_in,check_out,adults,children,package,status,source,external_id,created_at,homes(name)&order=check_in.asc&limit=200');
        const tasks = await db.select('tasks', 'select=id,trip_id,title,assignee,due_at,status,approved&status=eq.open&order=due_at.asc&limit=300');
        // $10 per completed stay, by the guest's chosen cause (unchosen counts toward Durango Trails).
        const today = new Date().toLocaleDateString('en-CA', { timeZone: 'America/Denver' });
        let causes = [];
        try { causes = await db.select('trips', `select=cause&status=neq.cancelled&check_out=lte.${today}`); } catch (e) { causes = []; }
        const give = { trails: 0, adaptive: 0, housing: 0 };
        causes.forEach((t) => { give[t.cause && give[t.cause] !== undefined ? t.cause : 'trails'] += 10; });
        return json(res, 200, { trips, tasks, give });
      }
      case 'detail': {
        const t = await loadTrip(`id=eq.${b.id}`);
        if (!t) return json(res, 404, { error: 'Not found' });
        const messages = await db.select('messages', `trip_id=eq.${b.id}&order=created_at.desc&limit=20`);
        const payments = await db.select('payments', `trip_id=eq.${b.id}&order=created_at.desc`);
        const charges = await db.select('charges', `trip_id=eq.${b.id}&order=created_at.desc`);
        return json(res, 200, { ...t, messages, payments, charges, link: `/trip/${t.trip.access_token}` });
      }
      case 'approve': await approveTrip(b.id); return json(res, 200, { ok: true });
      case 'replan': return json(res, 200, { ok: true, ...(await planTrip(b.id)) });
      case 'resend_welcome': { const t = await loadTrip(`id=eq.${b.id}`); await sendWelcome(t.trip, t.home); return json(res, 200, { ok: true }); }
      case 'send_upgrade': { const t = await loadTrip(`id=eq.${b.id}`); return json(res, 200, await sendUpgradeOffer(t.trip, t.home)); }
      case 'preview_upgrade': { const t = await loadTrip(`id=eq.${b.id}`); return json(res, 200, { html: upgradeEmailHtml(t.trip, t.home, menuFor(t.trip, await paidAddons(t.trip.id), t.home)) }); }
      case 'task': {
        const patch = {};
        if (b.status) patch.status = b.status;
        if (b.assignee) patch.assignee = String(b.assignee).slice(0, 60);
        await db.update('tasks', `id=eq.${b.id}`, patch);
        return json(res, 200, { ok: true });
      }
      case 'simulate': {
        const name = SAMPLE_NAMES[Math.floor(Math.random() * SAMPLE_NAMES.length)];
        const start = Number.isFinite(+b.days_out) ? +b.days_out : 10;
        const trip = await createTrip({
          source: 'simulated', external_id: `SIM-${Date.now()}`, guest_name: name,
          guest_email: b.email || process.env.OWNER_INBOX, check_in: addDays(start), check_out: addDays(start + 4),
          adults: 2, children: 2, package: ['stay', 'arranged', 'basecamp', 'private'].includes(b.package) ? b.package : 'arranged',
        });
        return json(res, 200, { ok: true, id: trip.id, link: `/trip/${trip.access_token}` });
      }
      case 'gear_invite': {
        const name = String(b.name || '').trim().slice(0, 120), email = String(b.email || '').trim().toLowerCase().slice(0, 160);
        const ci = String(b.check_in || ''), co = String(b.check_out || ''), skiers = Math.min(Math.max(parseInt(b.skiers, 10) || 1, 1), 15);
        if (!name || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return json(res, 400, { error: 'Add a name and a valid email' });
        if (!/^\d{4}-\d{2}-\d{2}$/.test(ci) || !/^\d{4}-\d{2}-\d{2}$/.test(co) || co <= ci) return json(res, 400, { error: 'Add arrival and departure dates' });
        const [trip] = await db.insert('trips', [{ home_id: null, source: 'direct', external_id: `GEAR-${Date.now().toString(36)}`, guest_name: name, guest_email: email,
          guest_phone: String(b.phone || '').trim().slice(0, 40) || null, check_in: ci, check_out: co, adults: skiers, children: 0, package: 'stay', status: 'booked' }]);
        const inTwo = new Date(Date.now() + 2 * 864e5).toLocaleDateString('en-CA', { timeZone: 'America/Denver' });
        await db.insert('tasks', [{ trip_id: trip.id, title: `Waiting on gear sizes from ${name}`, assignee: 'Casey', due_at: mtISO(inTwo, '12:00'), created_by: 'gear', approved: true }]);
        const nice = (x) => new Date(`${x}T12:00:00Z`).toLocaleDateString('en-US', { month: 'long', day: 'numeric', timeZone: 'UTC' });
        const dates = `${nice(ci)} to ${nice(co)}`;
        const link = `${SITE}/gear?t=${trip.access_token}`;
        const first = name.split(/\s+/)[0];
        const btn = `<table role="presentation" cellpadding="0" cellspacing="0" border="0" align="center" style="margin:28px auto"><tr><td align="center" bgcolor="#B4572B" style="background:#B4572B"><a href="${link}" style="display:block;padding:15px 24px;font-family:Arial,sans-serif;font-size:12px;line-height:16px;letter-spacing:.14em;text-transform:uppercase;color:#ffffff;text-decoration:none;text-align:center">Ski delivery</a></td></tr></table>`;
        const X = {
          airport: ['Airport ride', 'A local driver meets your flight in Durango, loads the skis, and stops for groceries on the way.', '/airport'],
          local: ['Rides around the area', 'A driver to Purgatory for the day, Silverton, Ouray, or dinner in town.', '/airport'],
          bikes: ['Bikes', 'Mountain, gravel and town bikes delivered and fitted where you stay.', '/bikes'],
          fishing: ['Fly fishing', 'A local guide for a half or full day on the Animas or the San Juan.', '/fishing'],
        };
        const ex = (Array.isArray(b.extras) ? b.extras : []).filter((k) => X[k]);
        const extrasHtml = ex.length ? `<p style="margin:0 0 8px"><strong>Anything else for the trip?</strong></p><ul style="margin:0 0 16px;padding-left:18px">${ex.map((k) => `<li style="margin:0 0 6px"><a href="${SITE}${X[k][2]}" style="color:#B4572B">${X[k][0]}</a>: ${X[k][1]}</li>`).join('')}</ul>` : '';
        const html = emailShell(`<p style="margin:0 0 16px">Hi ${esc(first)},</p>
<p style="margin:0 0 16px">Thank you for reaching out to Ophir Stays. For ${esc(dates)}, ski techs from ${SKI_SHOP.name}, our rental partner, will bring your skis, boots and helmets to where you're staying and fit everyone on site, with boots a size up and down to try. They pick it all up after you leave.</p>
<p style="margin:0 0 16px">Tap Ski delivery below to add each skier's height, weight, shoe size and ability, and pick a delivery time. It takes about three minutes, and you'll see your estimate as you go.</p>${btn}
<p style="margin:0 0 16px">Once I have them, I'll confirm the price and your delivery time by email, and you pay once, through us. Nothing is charged until you say yes.</p>
<p style="margin:0 0 16px"><strong>Lessons.</strong> On the same form, tick "Wants a lesson" for anyone who'd like one, and I'll book them with Purgatory's ski school and send you the times.</p>${extrasHtml}
<p style="margin:0">Casey Roberts<br>Ophir Stays · 970-779-8992</p>`);
        const subject = `Your ski gear for ${dates}`;
        await sendEmail({ to: email, subject, html, replyTo: process.env.OWNER_INBOX });
        await db.insert('messages', [{ trip_id: trip.id, channel: 'email', direction: 'outbound', subject, body: 'Gear intake invite with sizing link', status: 'sent', sent_at: new Date().toISOString() }]);
        return json(res, 200, { ok: true, id: trip.id, link });
      }
      case 'gear_confirm': {
        const t = await loadTrip(`id=eq.${b.id}`);
        if (!t || !String(t.trip.external_id || '').startsWith('GEAR-')) return json(res, 404, { error: 'Not a gear trip' });
        const g = t.answers?.raw?.gear;
        if (g && g.kind && g.kind !== 'ski') return json(res, 400, { error: 'For bikes, fishing and airport rides, use Add charge on this trip to send the price and pay link.' });
        if (!g || !Array.isArray(g.skiers) || !g.skiers.length || !g.delivery_date) return json(res, 400, { error: 'No sizes yet. The guest needs to fill in the ski form first.' });
        const pickup = g.mode === 'pickup';
        const TITLE = pickup ? 'Ski rentals, in-store pickup' : 'Ski concierge and rentals';
        const est = skiEstimate(g.skiers, g.days, g.mode);
        const taxPct = Math.max(0, Math.min(20, b.tax_pct === '' || b.tax_pct == null ? SKI_SHOP.taxRate * 100 : (parseFloat(b.tax_pct) || 0)));
        const tax = Math.round(est.subtotal * taxPct / 100);
        const override = Math.round(parseFloat(String(b.total || '').replace(/[$,]/g, '')) * 100);
        const total = Number.isFinite(override) && override > 0 ? override : est.subtotal + tax;
        const when = String(t.answers?.arrival_time || g.delivery_date);
        const existing = (await db.select('charges', `trip_id=eq.${t.trip.id}&status=neq.void`)).filter((x) => /^Ski (concierge|rentals)/.test(x.title));
        if (existing.some((x) => x.status === 'paid')) return json(res, 409, { error: 'Already paid.' });
        for (const x of existing) await db.update('charges', `id=eq.${x.id}`, { status: 'void' });
        const [c] = await db.insert('charges', [{ trip_id: t.trip.id, title: TITLE, note: `${SKI_SHOP.name} · ${pickup ? '' : 'delivery and fitting '}${when} · ${est.days} rental day${est.days === 1 ? '' : 's'} · ${g.skiers.length} skier${g.skiers.length === 1 ? '' : 's'}`, amount_cents: total }]);
        for (const k of (await db.select('tasks', `trip_id=eq.${t.trip.id}&status=eq.open&select=id,title`)).filter((x) => x.title.startsWith('Confirm ') || x.title.startsWith('Waiting on gear sizes'))) await db.update('tasks', `id=eq.${k.id}`, { status: 'done' });
        await db.update('trips', `id=eq.${t.trip.id}`, { status: 'approved' });
        const link = `${SITE}/gear?t=${t.trip.access_token}#pay`;
        const first = String(t.trip.guest_name).split(/\s+/)[0];
        const usd = (x) => '$' + (x / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        const btn = `<table role="presentation" cellpadding="0" cellspacing="0" border="0" align="center" style="margin:28px auto"><tr><td align="center" bgcolor="#B4572B" style="background:#B4572B"><a href="${link}" style="display:block;padding:15px 24px;font-family:Arial,sans-serif;font-size:12px;line-height:16px;letter-spacing:.14em;text-transform:uppercase;color:#ffffff;text-decoration:none;text-align:center">Confirm and pay ${usd(total)}</a></td></tr></table>`;
        const totals = `<table style="border-collapse:collapse;width:100%;margin:0 0 6px">${taxPct ? `<tr><td style="padding:4px 12px 4px 0;font-size:14px">Sales tax, ${taxPct}%</td><td style="padding:4px 0;text-align:right;font-size:14px">${usd(tax)}</td></tr>` : ''}<tr><td style="padding:8px 12px 0 0;font-weight:bold;font-size:16px">Total</td><td style="padding:8px 0 0;text-align:right;font-weight:bold;font-size:16px">${usd(total)}</td></tr></table>`;
        const html = emailShell(`<p style="margin:0 0 16px">Hi ${esc(first)},</p>
<p style="margin:0 0 16px">${pickup ? `You're all set. Your gear will be ready at ${SKI_SHOP.name}, ${SKI_SHOP.address}, on ${esc(when.replace(/, pickup at the shop$/, ''))}. The shop is open ${SKI_SHOP.hours}. Everyone renting should come along so the shop can fit boots. Just give your name at the counter; your rentals are paid and 10% off with code ${SKI_SHOP.code}. Return everything to the shop by ${esc(new Date(t.trip.check_out + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' }))}.` : `You're all set. Ski techs from ${SKI_SHOP.name} will bring your gear to ${esc(g.address)} on ${esc(when)} and fit everyone on site, with boots a size up and down to try. Someone 13 or older from your group needs to be there, and it takes about 10 minutes a person. They pick everything up after you leave.`}</p>
${est.lines.map((l) => `<div style="display:flex;justify-content:space-between;font-size:14px;padding:5px 0;border-bottom:1px solid #F0EBE3"><span>${esc(l.label)}</span><span>${usd(l.cents)}</span></div>`).join('')}<table style="border-collapse:collapse;width:100%;margin:8px 0 6px"><tr><td style="padding:4px 12px 4px 0;font-size:14px">Subtotal</td><td style="padding:4px 0;text-align:right;font-size:14px">${usd(est.subtotal)}</td></tr></table>${totals}
<p style="margin:0 0 16px;font-size:14px;color:#6F685F">These are the shop's own prices, with no markup. You pay once, through us.</p>${btn}
<p style="margin:0 0 16px">Before ${pickup ? 'pickup' : 'delivery'}, everyone renting (a parent, for kids under 18) signs the shop's rental waiver. It takes a minute each on your ski page: <a href="${SITE}/gear?t=${t.trip.access_token}#waiver" style="color:#B4572B">sign the waivers</a>.</p>
<p style="margin:0 0 16px;font-size:14px;color:#6F685F">Your card is saved securely with Stripe and only used if rental gear is lost or damaged. ${GEAR_POLICY}</p>
<p style="margin:0">Casey Roberts<br>Ophir Stays · 970-779-8992</p>`);
        const sid = t.trip.guest_email ? await sendEmail({ to: t.trip.guest_email, subject: pickup ? 'Your ski rentals are set' : 'Your ski concierge is set', html, replyTo: process.env.OWNER_INBOX }) : null;
        await db.insert('messages', [{ trip_id: t.trip.id, channel: 'email', direction: 'outbound', subject: pickup ? 'Your ski rentals are set' : 'Your ski concierge is set', status: sid ? 'sent' : 'not sent (no guest email)', body: `To ${t.trip.guest_name} (${t.trip.guest_email || 'no email'}). Pay link for ${usd(total)}. Receipt ${sid || 'none'}. Confirmed: ${when}. ${usd(total)} requested (${usd(est.subtotal)} + ${taxPct}% tax${Number.isFinite(override) && override > 0 ? ', total set by hand' : ''}).`, sent_at: new Date().toISOString() }]);
        return json(res, 200, { ok: true, charge: c, total });
      }
      case 'shop_notify': {
        const t = await loadTrip(`id=eq.${b.id}`);
        if (!t || !String(t.trip.external_id || '').startsWith('GEAR-')) return json(res, 404, { error: 'Not a gear trip' });
        const r = await notifyShop(t.trip, ['request', 'paid', 'waivers'].includes(b.reason) ? b.reason : 'request');
        if (r.skipped) return json(res, 400, { error: 'No ski sizes on this trip yet.' });
        return json(res, 200, { ok: true, to: SKI_SHOP.email });
      }
      case 'gear_estimate': {
        const t = await loadTrip(`id=eq.${b.id}`);
        const g = t?.answers?.raw?.gear;
        if (!g || !Array.isArray(g.skiers) || !g.skiers.length) return json(res, 200, { estimate: null });
        return json(res, 200, { estimate: skiEstimate(g.skiers, g.days, g.mode), mode: g.mode || 'delivery', when: t.answers.arrival_time, address: g.address, return_txt: g.return_txt || '', days: g.days, skiers: g.skiers.map((k) => ({ name: k.name, days: k.days || null })) });
      }
      case 'gear_days': {
        // Fix rental days per skier without the guest re-entering everyone's sizes.
        const t = await loadTrip(`id=eq.${b.id}`);
        const raw = t?.answers?.raw || {}; const g = raw.gear;
        if (!g || !Array.isArray(g.skiers)) return json(res, 404, { error: 'No sizes on this trip.' });
        const per = (Array.isArray(b.days) ? b.days : []).map((v) => Math.max(1, Math.min(30, parseInt(v, 10) || 1)));
        if (per.length !== g.skiers.length) return json(res, 400, { error: 'One value per skier, please.' });
        const group = Math.max(...per);
        g.skiers = g.skiers.map((k, i) => ({ ...k, days: per[i] === group ? null : per[i] })); g.days = group;
        await db.update('trip_answers', `trip_id=eq.${t.trip.id}`, { raw: { ...raw, gear: g } });
        return json(res, 200, { ok: true, estimate: skiEstimate(g.skiers, g.days, g.mode) });
      }
      case 'subscribers': {
        const rows = await db.select('subscribers', 'select=email,list,source,unsubscribed,created_at&order=created_at.desc&limit=2000').catch(() => []);
        return json(res, 200, { rows });
      }
      case 'trips_delete': {
        // Permanently removes trips and everything tied to them (tasks, party, answers, itinerary, messages, charges, payments cascade).
        const ids = (Array.isArray(b.ids) ? b.ids : []).filter((x) => /^[0-9a-f-]{36}$/i.test(x)).slice(0, 200);
        if (!ids.length) return json(res, 400, { error: 'Nothing selected' });
        const inList = `(${ids.join(',')})`;
        const paid = [
          ...(await db.select('payments', `select=trip_id,amount_cents&status=eq.paid&trip_id=in.${inList}`)),
          ...(await db.select('charges', `select=trip_id,amount_cents&status=eq.paid&trip_id=in.${inList}`).catch(() => [])),
        ];
        if (paid.length && !b.force) {
          const total = paid.reduce((n, p) => n + (p.amount_cents || 0), 0);
          return json(res, 200, { ok: false, paid: paid.length, total_cents: total });
        }
        await db.remove('trips', `id=in.${inList}`);
        return json(res, 200, { ok: true, deleted: ids.length });
      }
      case 'calendar_link': return json(res, 200, { url: `${SITE.replace(/^https?:/, 'webcal:')}/api/calendar?k=${await calendarToken()}`, https: `${SITE}/api/calendar?k=${await calendarToken()}` });
      case 'charge_create': {
        const t = await loadTrip(`id=eq.${b.id}`);
        if (!t) return json(res, 404, { error: 'Not found' });
        const title = String(b.title || '').trim().slice(0, 80);
        const cents = Math.round(parseFloat(String(b.amount || '').replace(/[$,]/g, '')) * 100);
        if (!title || !(cents >= 100 && cents <= 2000000)) return json(res, 400, { error: 'Add an item name and an amount between $1 and $20,000.' });
        const [c] = await db.insert('charges', [{ trip_id: t.trip.id, title, note: String(b.note || '').trim().slice(0, 300) || null, amount_cents: cents }]);
        if (t.trip.guest_email && b.notify !== false) {
          const link = String(t.trip.external_id || '').startsWith('GEAR-') ? `${SITE}/gear?t=${t.trip.access_token}#pay` : `${SITE}/trip/${t.trip.access_token}`;
          await sendEmail({ to: t.trip.guest_email, subject: `For your Durango trip: ${title}`,
            html: emailShell(`<p>Hi ${esc(String(t.trip.guest_name).split(/\s+/)[0])},</p><p>${esc(title)} is arranged and held for you${c.note ? `: ${esc(c.note)}` : '.'}</p><p><strong>$${(cents / 100).toFixed(2)}</strong>. Confirm it on your trip page and it's done.</p><p><a href="${link}">Open your trip</a></p>`) });
        }
        return json(res, 200, { ok: true, charge: c });
      }
      case 'charge_void': await db.update('charges', `id=eq.${b.charge_id}&status=eq.open`, { status: 'void' }); return json(res, 200, { ok: true });
      case 'homes': return json(res, 200, { homes: await db.select('homes', 'order=name'), sections: MANUAL_SECTIONS });
      case 'home_walkthrough': {
        const text = String(b.text || '').slice(0, 30000);
        if (text.trim().length < 40) return json(res, 400, { error: 'Paste the walkthrough transcript first.' });
        const secs = MANUAL_SECTIONS.map((x) => `- ${x.key}: ${x.label} (${x.hint})`).join('\n');
        const r = await aiJSON(
          'You turn a vacation-rental owner or manager\'s spoken walkthrough of a house into a clear house guide for guests. Plain, warm, specific. Keep every concrete detail (locations, codes, steps, times). Never invent anything not in the walkthrough or the current guide. No exclamation marks.',
          `Guide sections:\n${secs}\n\nCurrent guide (keep what's there, merge new details in, fix contradictions in favor of the walkthrough):\n${JSON.stringify(b.current || {})}\n\nCurrent private notes:\n${String(b.notes || '').slice(0, 3000)}\n\nWalkthrough transcript:\n${text}\n\nReturn JSON: {"manual": {section_key: "guest-facing text, short sentences or short lines, where things are and how to use them"}, "private_notes": "anything useful for answering guest questions that shouldn't be its own section (owner closets, where extra supplies are, quirks), merged with the current private notes", "wifi_name": "", "wifi_password": "", "door_code": "", "missing": ["sections or safety items the walkthrough didn't cover, e.g. main water shutoff, breaker panel"]}. Use only the section keys listed. Leave a field empty if not mentioned.`, 5000);
        return json(res, 200, { manual: cleanManual(r.manual), private_notes: String(r.private_notes || '').slice(0, 4000), wifi_name: String(r.wifi_name || '').slice(0, 60), wifi_password: String(r.wifi_password || '').slice(0, 60), door_code: String(r.door_code || '').slice(0, 40), missing: (Array.isArray(r.missing) ? r.missing : []).slice(0, 12).map(String) });
      }
      case 'home_save': {
        const h = b.home || {};
        const name = String(h.name || '').trim().slice(0, 80);
        if (!name) return json(res, 400, { error: 'Name required' });
        const int = (v) => (v === '' || v == null || !Number.isFinite(+v) ? null : Math.round(+v));
        const row = { name, slug: (String(h.slug || '').trim() || name).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60),
          area: (h.area || '').slice(0, 60) || null, address: (h.address || '').slice(0, 160) || null,
          beds: int(h.beds), baths: h.baths === '' || h.baths == null || !Number.isFinite(+h.baths) ? null : +h.baths, sleeps: int(h.sleeps),
          door_code: (h.door_code || '').slice(0, 40) || null, wifi_name: (h.wifi_name || '').slice(0, 60) || null, wifi_password: (h.wifi_password || '').slice(0, 60) || null,
          hostaway_listing_id: (String(h.hostaway_listing_id || '').trim()).slice(0, 40) || null, house_notes: (h.house_notes || '').slice(0, 2000) || null,
          manual: cleanManual(h.manual) };
        const out = h.id ? await db.update('homes', `id=eq.${h.id}`, row) : await db.insert('homes', [row]);
        return json(res, 200, { ok: true, home: out[0] });
      }
      case 'restaurants': return json(res, 200, { restaurants: await db.select('restaurants', 'order=active.desc,name') });
      case 'restaurant_save': {
        const r = b.restaurant || {};
        const row = { name: String(r.name || '').trim().slice(0, 80), cuisine: (r.cuisine || '').slice(0, 60) || null, vibe: (r.vibe || '').slice(0, 80) || null,
          price: [1, 2, 3, 4].includes(+r.price) ? +r.price : null, kid_friendly: !!r.kid_friendly, book_via: (r.book_via || '').slice(0, 40) || null,
          phone: (r.phone || '').slice(0, 30) || null, booking_url: (r.booking_url || '').slice(0, 300) || null, first_round: !!r.first_round,
          notes: (r.notes || '').slice(0, 300) || null, active: r.active !== false };
        if (!row.name) return json(res, 400, { error: 'Name required' });
        const out = r.id ? await db.update('restaurants', `id=eq.${r.id}`, row) : await db.insert('restaurants', [row]);
        return json(res, 200, { ok: true, restaurant: out[0] });
      }
      case 'estimates': return json(res, 200, { estimates: await db.select('estimates', 'select=id,token,created_at,status,requester_role,requester_name,brokerage,owner_name,address,bedrooms,area,sent_at,model->rent,model->keep&order=created_at.desc&limit=200'), areas: AREAS, features: Object.fromEntries(Object.entries(FEATURES).map(([k, v]) => [k, v.label])) });
      case 'estimate_get': return json(res, 200, { estimate: await db.one('estimates', `id=eq.${b.id}`) });
      case 'estimate_save': {
        const e = await db.one('estimates', `id=eq.${b.id}`);
        if (!e) return json(res, 404, { error: 'Not found' });
        const p = b.patch || {};
        const next = { ...e };
        if (p.adr_adjust != null) next.adr_adjust = Math.min(1.6, Math.max(0.5, Number(p.adr_adjust) || 1));
        if (p.occ_adjust != null) next.occ_adjust = Math.min(1.6, Math.max(0.5, Number(p.occ_adjust) || 1));
        if (p.bedrooms != null) next.bedrooms = Math.max(1, Math.min(10, parseInt(p.bedrooms, 10) || e.bedrooms));
        if (p.area && AREAS[p.area]) next.area = p.area;
        if (p.home_type) next.home_type = String(p.home_type).slice(0, 20);
        if (Array.isArray(p.features)) next.features = p.features.filter((f) => FEATURES[f]);
        if (p.personal_note != null) next.personal_note = String(p.personal_note).slice(0, 1500);
        if (p.owner_name != null) next.owner_name = String(p.owner_name).slice(0, 120);
        if (p.address) next.address = String(p.address).slice(0, 200);
        next.model = computeEstimate(next);
        const [row] = await db.update('estimates', `id=eq.${e.id}`, { adr_adjust: next.adr_adjust, occ_adjust: next.occ_adjust, bedrooms: next.bedrooms, area: next.area, home_type: next.home_type,
          features: next.features, personal_note: next.personal_note, owner_name: next.owner_name, address: next.address, model: next.model });
        return json(res, 200, { estimate: row });
      }
      case 'estimate_send': {
        const e = await db.one('estimates', `id=eq.${b.id}`);
        if (!e) return json(res, 404, { error: 'Not found' });
        const m = e.model, link = `${SITE}/report/${e.token}`, first = String(e.requester_name || '').split(/\s+/)[0] || 'Hello';
        const note = e.personal_note ? String(e.personal_note).split(/\n{2,}/).map((x) => `<p>${esc(x).replace(/\n/g, '<br>')}</p>`).join('') : '';
        const forWho = e.requester_role === 'agent' && e.owner_name ? `your client ${esc(e.owner_name)}'s home at ` : e.requester_role === 'buyer' ? 'the home you\'re looking at, ' : '';
        await sendEmail({ to: e.requester_email, replyTo: process.env.OWNER_INBOX, subject: `Your Ophir earnings estimate: ${e.address}`,
          html: emailShell(`<p>${esc(first)},</p><p>Here is the earnings estimate for ${forWho}${esc(e.address)}.</p>${note}
            <table style="width:100%;border-top:2px solid #2A2826;margin:18px 0;font-family:Arial,sans-serif"><tr>
            <td style="padding:12px 12px 0 0"><div style="font-size:11px;letter-spacing:2px;color:#6F685F">EXPECTED RENT</div><div style="font-size:30px;font-family:Georgia,serif">${money(m.rent)}</div><div style="font-size:12px;color:#6F685F">${money(m.range[0])} to ${money(m.range[1])}</div></td>
            <td style="padding:12px 0 0 12px;border-left:1px solid #E7E1D6"><div style="font-size:11px;letter-spacing:2px;color:#6F685F">THE OWNER KEEPS</div><div style="font-size:30px;font-family:Georgia,serif">${money(m.keep)}</div><div style="font-size:12px;color:#6F685F">after every fee and cost</div></td></tr></table>
            <table role="presentation" cellpadding="0" cellspacing="0" border="0" align="center" style="margin:28px auto"><tr><td align="center" bgcolor="#B4572B" style="background:#B4572B"><a href="${link}" style="display:block;padding:15px 24px;font-family:Arial,sans-serif;font-size:12px;line-height:16px;letter-spacing:.14em;text-transform:uppercase;color:#ffffff;text-decoration:none;text-align:center">Open the full report</a></td></tr></table>
            <p style="font-size:14px;color:#6F685F">The report has the month-by-month numbers, comparable homes and our terms, and saves as a PDF from the Download button.</p>
            <p>Casey Roberts<br>Ophir Stays · 970-779-8992</p>`) });
        const [row] = await db.update('estimates', `id=eq.${e.id}`, { status: 'sent', sent_at: new Date().toISOString() });
        return json(res, 200, { estimate: row });
      }
      case 'estimate_status': {
        if (!['new', 'sent', 'signed', 'closed'].includes(b.status)) return json(res, 400, { error: 'Bad status' });
        const [row] = await db.update('estimates', `id=eq.${b.id}`, { status: b.status });
        return json(res, 200, { estimate: row });
      }
      default: return json(res, 400, { error: 'Unknown action' });
    }
  } catch (e) {
    console.error('admin api', e);
    return json(res, 500, { error: e.message });
  }
}
