// Ski concierge with Durango Ski & Patio: the shop's waiver, signed online per renter, and the emails that tell the shop
// a booking is paid (payment verification) and its waivers are signed. Ophir keeps signed waivers only until the day
// after checkout; the shop gets its own copy as an attachment and keeps it under its own policy.
import { db, sendEmail, emailShell, esc, SKI_SHOP, skiEstimate } from './_lib.js';

// Paste Durango Ski & Patio's waiver text here when Sam sends it, and bump the version. Until text is set, the guest page
// says the waiver is coming and nothing can be signed.
export const SKI_WAIVER = {
  version: '2026-12',
  title: 'Durango Ski and Patio Rental Waiver Form: Release of Liability and Assumption of Risk',
  text: `I have received the equipment listed on this agreement and have been instructed on its use. I verify that the personal information (height, weight, age, skier classification) on this ticket is correct. I acknowledge that DURANGO SKI & PATIO has set the DIN settings according to manufacturer recommendations based on the personal information provided. If at any time I feel the equipment is not functioning properly, I will stop using it and return it for inspection, repair, or adjustments.

I understand and agree that skiing, snowboarding, and other winter sports are HAZARDOUS activities, that INJURIES from various causes are an INHERENT RISK of participating in these activities, and that injuries to any or all parts of my body are a COMMON AND ORDINARY OCCURRENCE during these activities. I freely accept and ASSUME ALL RISKS OF INJURY OR DEATH that may occur while using this equipment.

ALPINE SYSTEMS: I have confirmed that the visual release indicators on the alpine ski bindings are the same as those designated on this ticket. I understand that alpine ski/boot/binding systems CANNOT RELEASE OR RETAIN in all situations where release or retention may prevent injury and that they THEREFORE CANNOT GUARANTEE MY SAFETY.

SNOWBOARDS: I understand that the binding systems on snowboards are NOT INTENDED TO RELEASE in a fall or upon impact.

PROTECTION: I agree that I will wear a helmet at all times while using any and all winter equipment from DURANGO SKI AND PATIO and I understand that by failing to do so can increase the likelihood of serious injury or death, and that I relieve or absolve DURANGO SKI AND PATIO from any liability associated from not wearing a helmet.

To the fullest extent allowed by law, I agree to RELEASE FROM LIABILITY and to INDEMNIFY AND HOLD HARMLESS Ultimate Mountain Living, LLC, DBA – Durango Ski & Patio, all other manufacturers and distributors of the equipment provided to me under this agreement, any involved winter sport area, shop or service technician, and their owners, agents, employer and employees for any injuries, damages or death related to the use of this equipment. I FUTHER AGREE NOT TO MAKE A CLAIM OR SUE FOR INJURIES OR DAMAGES RELATING TO THE USE OF THIS EQUIPMENT, whether such a claim is based on NEGLIGENCE, breach of warranty, product defect or any other theory. I accept this equipment AS IS with no warranties, express or implied, except the manufacturer's written limited warranty if any.

BY SIGNING BELOW, I AFFIRM THAT I HAVE, (1)-FULLY READ THE WAIVER OF LIABILITY, AND (2)- FULLY UNDERSTAND ALL RIGHTS BEING GIVEN UP, AND (3) I AM SIGNING BY MY OWN FREE WILL AND CHOICE.`,
};
export const waiverReady = () => !!(SKI_WAIVER.version && SKI_WAIVER.text.trim());

const fmt = (d) => new Date(`${d}T12:00:00Z`).toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' });
const usd = (c) => '$' + (c / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export async function loadSki(tripId) {
  const ans = await db.one('trip_answers', `trip_id=eq.${tripId}`).catch(() => null);
  const gear = ans?.raw?.gear || null;
  let waivers = [];
  try { waivers = await db.select('waivers', `trip_id=eq.${tripId}&order=renter_index.asc`); } catch (e) { waivers = []; }
  return { gear, when: ans?.arrival_time || '', waivers };
}
export const renters = (gear) => (gear?.skiers || []).map((s, i) => ({ idx: i, name: s.name || `Skier ${i + 1}`, age: s.age || '', minor: (parseInt(s.age, 10) || 99) < 18 }));
export const allSigned = (gear, waivers) => { const r = renters(gear); return r.length > 0 && r.every((x) => waivers.some((w) => w.renter_index === x.idx)); };

function waiverDoc(trip, gear, waivers) {
  const sigs = waivers.map((w) => `<div style="border-top:1px solid #ccc;padding:14px 0"><p style="margin:0 0 4px"><b>Renter:</b> ${esc(w.renter_name)}${w.is_guardian ? ` (minor). <b>Signed by parent or guardian:</b> ${esc(w.signer_name)}` : `. <b>Signed by:</b> ${esc(w.signer_name)}`}</p>
    <p style="margin:0 0 8px;color:#555;font-size:13px">Signed ${esc(new Date(w.signed_at).toLocaleString('en-US', { timeZone: 'America/Denver' }))} MT · waiver version ${esc(w.waiver_version)} · IP ${esc(w.ip || '—')}</p>
    ${w.signature_png ? `<img src="${w.signature_png}" alt="Signature of ${esc(w.signer_name)}" style="height:80px;border-bottom:1px solid #333">` : ''}</div>`).join('');
  return `<!doctype html><html><head><meta charset="utf-8"><title>${esc(SKI_WAIVER.title)}: ${esc(trip.guest_name)}</title></head><body style="font-family:Georgia,serif;max-width:760px;margin:30px auto;padding:0 20px;line-height:1.5">
<h1 style="font-size:22px">${esc(SKI_WAIVER.title)}</h1><p>Booking: ${esc(trip.guest_name)} · ${esc(fmt(trip.check_in))} to ${esc(fmt(trip.check_out))} · booked through Ophir Stays</p>
<div style="white-space:pre-wrap;border:1px solid #ddd;padding:16px;font-size:14px">${esc(SKI_WAIVER.text)}</div><h2 style="font-size:18px;margin-top:28px">Signatures</h2>${sigs}</body></html>`;
}

// Email the shop. reason 'request': guest just booked, payment pending, hold the gear. 'paid': payment verified. 'waivers': all waivers signed (attached).
export async function notifyShop(trip, reason) {
  const { gear, when, waivers } = await loadSki(trip.id);
  if (!gear || !SKI_SHOP.email) return { skipped: true };
  const pickup = gear.mode === 'pickup';
  const est = skiEstimate(gear.skiers, gear.days, gear.mode);
  const paid = (await db.select('charges', `trip_id=eq.${trip.id}&status=eq.paid`)).filter((c) => /^Ski /.test(c.title));
  const signed = allSigned(gear, waivers);
  const th = (t) => `<th style="text-align:left;padding:6px 10px 6px 0;font-family:Arial,sans-serif;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#6F685F;border-bottom:1px solid #E7E1D6">${t}</th>`;
  const td = (t) => `<td style="padding:6px 10px 6px 0;font-size:14px;border-bottom:1px solid #F0EBE3">${esc(t || '—')}</td>`;
  const table = `<table style="border-collapse:collapse;width:100%"><tr>${['Name', 'Age', 'Package', 'Height', 'Lb', 'Shoe', 'Ability', 'Helmet', 'Waiver'].map(th).join('')}</tr>${gear.skiers.map((s, i) => `<tr>${[s.name, s.age, (SKI_SHOP.rates[s.pkg] || SKI_SHOP.rates.basic).label, s.height, s.weight, s.shoe, s.level, s.helmet ? 'Yes' : 'No', waivers.some((w) => w.renter_index === i) ? 'Signed' : 'Not yet'].map(td).join('')}</tr>`).join('')}</table>`;
  const kv = [['Guest', trip.guest_name], ['Mobile', trip.guest_phone], [pickup ? 'Picks up at the shop' : 'Delivery and fitting', when], ...(pickup ? [] : [['Address', gear.address]]), ['Rental days', String(est.days)], ...(pickup && gear.address && gear.address !== 'Not given' && gear.address !== 'Picking up at the shop' ? [['Staying at', gear.address]] : []), ['Return', pickup ? `Guest returns gear to the shop by ${fmt(trip.check_out)}` : `Pick up from the guest ${gear.return_txt || 'on checkout morning, 8 to 10'} (${fmt(trip.check_out)})`], ['Notes', gear.notes]];
  const kvHtml = `<table style="font-size:15px;border-collapse:collapse;margin:0 0 18px">${kv.map(([k, v]) => `<tr><td style="padding:4px 14px 4px 0;color:#6F685F;vertical-align:top">${k}</td><td style="padding:4px 0">${esc(v || '—')}</td></tr>`).join('')}</table>`;
  const head = reason === 'request'
    ? `<p><b>New booking, payment pending.</b> ${esc(trip.guest_name)} just booked ${gear.skiers.length} rental${gear.skiers.length === 1 ? '' : 's'} through Ophir Stays. Please hold this gear. You'll get a second email when they've paid${pickup ? `, and they'll use code ${SKI_SHOP.code} for 10% off rentals` : ''}.</p>`
    : reason === 'waivers'
    ? `<p><b>All ${gear.skiers.length} rental waivers are signed</b> for ${esc(trip.guest_name)}'s booking. The signed waivers are attached for your records.</p>`
    : `<p><b>Payment verified.</b> ${esc(trip.guest_name)} has paid Ophir Stays in full for this booking${paid.length ? ` (${usd(paid.reduce((n, c) => n + c.amount_cents, 0))} including tax)` : ''}. Ophir will pay your invoice within 10 days of the end of the rental.${pickup ? ` This is an in-store pickup with code ${SKI_SHOP.code}, 10% off rentals.` : ''}</p>`;
  const html = emailShell(`<p>Hi Sam,</p>${head}${kvHtml}${table}
<p style="margin:16px 0 0">Waivers: ${reason === 'request' ? 'everyone signs online after they pay. You\'ll get the signed waivers by email before pickup.' : signed ? 'all signed' + (reason === 'waivers' ? ', attached.' : '. They follow in a separate email.') : `${waivers.length} of ${gear.skiers.length} signed so far. You'll get them as soon as everyone has signed. Please don't release gear to anyone without a signed waiver.`}</p>
<p style="margin:16px 0 0">Questions? Reply here or call Casey at 970-779-8992.</p><p style="margin:16px 0 0">Casey Roberts<br>Ophir Stays</p>`);
  const attachments = reason === 'waivers' && signed
    ? [{ filename: `waivers-${String(trip.guest_name).toLowerCase().replace(/[^a-z0-9]+/g, '-')}-${trip.check_in}.html`, content: Buffer.from(waiverDoc(trip, gear, waivers)).toString('base64') }] : undefined;
  const subject = reason === 'request' ? `New Ophir booking: ${trip.guest_name}, ${gear.skiers.length} renter${gear.skiers.length === 1 ? '' : 's'}, ${when}` : reason === 'waivers' ? `Waivers signed: ${trip.guest_name}, ${when}` : `Ophir booking, paid: ${trip.guest_name}, ${gear.skiers.length} renter${gear.skiers.length === 1 ? '' : 's'}, ${when}`;
  const sid = await sendEmail({ to: SKI_SHOP.email, subject, html, attachments, replyTo: process.env.OWNER_INBOX });
  // Receipt on the trip, so the admin page shows exactly what went to the shop and when.
  const what = reason === 'request' ? 'New booking, payment pending: hold the gear' : reason === 'waivers' ? 'Signed waivers attached' : 'Paid booking confirmed';
  await db.insert('messages', [{ trip_id: trip.id, channel: 'email', direction: 'outbound', subject, body: `To ${SKI_SHOP.name} (${SKI_SHOP.email}). ${what}. Receipt ${sid}.`, status: 'sent', sent_at: new Date().toISOString() }]).catch((e) => console.error('shop receipt', e.message));
  await db.insert('messages', [{ trip_id: trip.id, channel: 'email', direction: 'outbound', subject: `To ${SKI_SHOP.name}: ${subject}`, body: reason, status: 'sent', sent_at: new Date().toISOString() }]).catch(() => {});
  return { sent: true };
}

// Daily: delete Ophir's copy of signed waivers once the rental is over (the day after checkout).
export async function purgeWaivers() {
  try { await db.remove('waivers', `delete_after=lt.${new Date().toISOString()}`); return { ok: true }; }
  catch (e) { return { skipped: String(e.message || e).slice(0, 80) }; }
}

// After a payment or a signature: verified booking to the shop on payment; waivers once everyone has signed and it's paid.
export async function skiUpdate(trip, event) {
  const paid = (await db.select('charges', `trip_id=eq.${trip.id}&status=eq.paid`)).some((c) => /^Ski (concierge|rentals)/.test(c.title));
  if (!paid) return { waiting: 'payment' };
  if (event === 'paid') await notifyShop(trip, 'paid');
  const { gear, waivers } = await loadSki(trip.id);
  if (allSigned(gear, waivers)) await notifyShop(trip, 'waivers');
  return { ok: true };
}
