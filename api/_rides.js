// Ride sheet for the transport partner, sent when a guest pays for a ride: the full trip details and the cost breakdown
// (fare, Ophir's referral, net to the partner, driver gratuity). Until RIDE_PARTNER_EMAIL is set in Vercel (after RAD
// signs), the sheet goes only to Casey, marked as a preview.
import { db, sendEmail, emailShell, esc, RIDE } from './_lib.js';

const usd = (c) => '$' + (c / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const nice = (x) => x ? new Date(`${x}T12:00:00Z`).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' }) : '';
const clock = (t) => { if (!t) return ''; const [h, m] = t.split(':').map(Number); return `${(h % 12) || 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'am' : 'pm'}`; };

// stage 'request': sent the moment the guest books, so RAD can hold the ride and confirm the fare.
// stage 'paid': sent when the guest pays, with the cost breakdown. stage 'cancelled': sent when the guest cancels.
export async function sendRideSheet(trip, charge, fareCents, tipCents, stage = 'paid', gear = null) {
  const ans = gear ? null : await db.one('trip_answers', `trip_id=eq.${trip.id}`).catch(() => null);
  const g = gear || ans?.raw?.gear || {};
  const local = g.ride_type === 'local';
  const port = RIDE.airports?.[g.airport] || '';
  const dest = local ? (g.dest === 'other' ? g.dest_other : RIDE.dests?.[g.dest]) : '';
  const group = `${g.passengers || '?'} passenger${g.passengers === 1 ? '' : 's'}${g.bags != null && !local ? `, ${g.bags} suitcase${g.bags === 1 ? '' : 's'}` : ''}${g.ski_bags ? `, ${g.ski_bags} ski or board bag${g.ski_bags === 1 ? '' : 's'}` : ''}${g.car_seats ? `, ${g.car_seats} car seat${g.car_seats === 1 ? '' : 's'}` : ''}`;
  const rows = local ? [
    ['Ride', `${g.address} to ${dest}`], ['Pickup', `${nice(g.delivery_date)}, ${clock(g.arr_time)}`], ['Return', g.ret ? `Same day, ${clock(g.back_time)}` : 'One way'],
  ] : [
    ['Pickup', `${port}, ${nice(g.delivery_date)}, lands ${clock(g.arr_time)}${g.arr_flight ? ` on ${g.arr_flight}` : ''}`], ['Drop at', g.address],
    ['Return', g.ret ? `${nice(g.dep_date)}, flight ${clock(g.dep_time)}${g.dep_flight ? ` (${g.dep_flight})` : ''}. Pick up at ${g.address}` : 'One way'],
    ...(g.groceries ? [['Stop', 'Grocery stop on the way in']] : []),
  ];
  rows.push(['Group', group], ['Guest', `${trip.guest_name}${trip.guest_phone ? `, ${trip.guest_phone}` : ''}`]);
  if (g.notes) rows.push(['Notes', g.notes]);
  fareCents = fareCents || 0; tipCents = tipCents || 0;
  const ref = Math.round(fareCents * (RIDE.commission ?? 0.15));
  const money = [['Fare (paid by guest)', usd(fareCents)], [`Ophir referral, ${Math.round((RIDE.commission ?? 0.15) * 100)}% of fare`, `−${usd(ref)}`], ['Net fare to RAD', usd(fareCents - ref)],
    ['Driver gratuity (100% to driver)', usd(tipCents)], ['Total Ophir pays RAD for this ride', usd(fareCents - ref + tipCents)]];
  const td = (rs, boldLast) => `<table style="font-size:15px;border-collapse:collapse;width:100%;margin:0 0 20px">${rs.map(([k, v], i) => `<tr><td style="padding:6px 14px 6px 0;color:#6F685F;vertical-align:top;border-bottom:1px solid #F0EBE3">${esc(k)}</td><td style="padding:6px 0;border-bottom:1px solid #F0EBE3;text-align:${boldLast ? 'right' : 'left'};${boldLast && i === rs.length - 1 ? 'font-weight:bold' : ''}">${esc(v)}</td></tr>`).join('')}</table>`;
  const to = (process.env.RIDE_PARTNER_EMAIL || '').trim();
  const inbox = (process.env.OWNER_INBOX || '').trim();
  const when = local ? `${nice(g.delivery_date)} ${clock(g.arr_time)}` : `${nice(g.delivery_date)} ${clock(g.arr_time)}`;
  const tag = { request: 'New ride request', paid: 'Confirmed and prepaid', cancelled: 'CANCELLED' }[stage];
  const subject = `${to ? '' : '[Preview, not sent to RAD] '}${tag}: ${trip.guest_name}, party of ${g.passengers || '?'}, ${when}`;
  const intro = {
    request: '<p style="margin:0 0 16px"><b>New ride request.</b> Please put it on the schedule and reply to Casey with the fare and vehicle. The guest pays Ophir once the fare is confirmed, and we send a confirmation when it is paid.</p>',
    paid: '<p style="margin:0 0 16px"><b>Confirmed and prepaid.</b> The guest has paid. The breakdown below is what Ophir pays RAD for this ride on your monthly invoice.</p>',
    cancelled: '<p style="margin:0 0 16px;color:#9B2C2C"><b>This ride is cancelled.</b> Please take it off the schedule. Nothing is owed for it.</p>',
  }[stage];
  const html = emailShell(`<p style="font-family:Arial,sans-serif;font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:#B4572B;margin:0 0 6px">Ride sheet · ${esc(RIDE.partner)}</p>
<p style="font-size:20px;margin:0 0 16px">${esc(trip.guest_name)}, party of ${esc(String(g.passengers || '?'))}</p>
${intro}
${td(rows)}
${stage === 'paid' ? `<p style="font-weight:bold;margin:0 0 6px">Payment: prepaid through Ophir</p>
${td(money, true)}
<p style="margin:0 0 12px;font-size:14px;color:#6F685F">${esc(charge.title)}${charge.note ? ` · ${esc(charge.note)}` : ''}. Nothing to collect from the guest. This ride is paid on your monthly invoice.</p>` : stage === 'request' ? '<p style="margin:0 0 12px;font-size:14px;color:#6F685F">Nothing to collect from the guest. All rides are prepaid through Ophir and paid on your monthly invoice, less our 15% referral. Tips go 100% to the driver.</p>' : ''}
<p style="margin:0;font-size:14px;color:#6F685F">Flight changes and guest questions: Casey Roberts, 970-779-8992.</p>`);
  await sendEmail({ to: to ? [to, ...(inbox ? [inbox] : [])] : inbox, replyTo: inbox || undefined, subject, html });
  return { sent: !!to };
}

// Daily: rides must be paid before pickup. For any ride trip with an unpaid charge and pickup within 3 days, remind the
// guest (once a day) and tell Casey; inside 24 hours, flag it to Casey as urgent so he can call the guest and RAD.
export async function remindUnpaidRides() {
  const { SITE } = await import('./_lib.js');
  const open = await db.select('charges', 'status=eq.open&select=id,trip_id,title,amount_cents');
  let n = 0;
  for (const c of open) {
    const trip = await db.one('trips', `id=eq.${c.trip_id}&external_id=like.GEAR-R*`);
    if (!trip || trip.status === 'cancelled') continue;
    const ans = await db.one('trip_answers', `trip_id=eq.${trip.id}`).catch(() => null);
    const g = ans?.raw?.gear; if (!g?.delivery_date) continue;
    const hrs = (new Date(`${g.delivery_date}T${g.arr_time || '09:00'}:00-07:00`) - Date.now()) / 36e5;
    if (hrs < 0 || hrs > 72) continue;
    const link = `${SITE}/airport?t=${trip.access_token}#pay`;
    if (trip.guest_email && hrs > 24) await sendEmail({ to: trip.guest_email, replyTo: (process.env.OWNER_INBOX || '').trim() || undefined, subject: 'Please pay for your ride to hold your driver',
      html: emailShell(`<p style="margin:0 0 16px">Hi ${esc(String(trip.guest_name).split(/\s+/)[0])},</p><p style="margin:0 0 16px">Your ride is coming up, and it needs to be paid before pickup to hold your driver: ${esc(c.title)}, ${usd(c.amount_cents)}.</p><p style="margin:0 0 16px"><a href="${link}" style="color:#B4572B">Pay for your ride</a></p><p style="margin:0">Casey Roberts<br>Ophir Stays · 970-779-8992</p>`) });
    const inbox = (process.env.OWNER_INBOX || '').trim();
    if (inbox) await sendEmail({ to: inbox, subject: `${hrs <= 24 ? 'URGENT: ' : ''}Unpaid ride in ${Math.round(hrs)} hours: ${trip.guest_name}`,
      html: emailShell(`<p>${esc(trip.guest_name)} has not paid for ${esc(c.title)} (${usd(c.amount_cents)}), and pickup is in about ${Math.round(hrs)} hours.${hrs <= 24 ? ' Call the guest, and tell RAD whether the ride is on.' : ' The guest was sent a reminder today.'}</p><p><a href="${link}">Their payment page</a></p>`) });
    n++;
  }
  return n;
}
