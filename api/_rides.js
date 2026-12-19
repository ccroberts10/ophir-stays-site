// Ride sheet for the transport partner, sent when a guest pays for a ride: the full trip details and the cost breakdown
// (fare, Ophir's referral, net to the partner, driver gratuity). Until RIDE_PARTNER_EMAIL is set in Vercel (after RAD
// signs), the sheet goes only to Casey, marked as a preview.
import { db, sendEmail, emailShell, esc, RIDE } from './_lib.js';

const usd = (c) => '$' + (c / 100).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const nice = (x) => x ? new Date(`${x}T12:00:00Z`).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' }) : '';
const clock = (t) => { if (!t) return ''; const [h, m] = t.split(':').map(Number); return `${(h % 12) || 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'am' : 'pm'}`; };

export async function sendRideSheet(trip, charge, fareCents, tipCents) {
  const ans = await db.one('trip_answers', `trip_id=eq.${trip.id}`).catch(() => null);
  const g = ans?.raw?.gear || {};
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
  const ref = Math.round(fareCents * (RIDE.commission ?? 0.15));
  const money = [['Fare (paid by guest)', usd(fareCents)], [`Ophir referral, ${Math.round((RIDE.commission ?? 0.15) * 100)}% of fare`, `−${usd(ref)}`], ['Net fare to RAD', usd(fareCents - ref)],
    ['Driver gratuity (100% to driver)', usd(tipCents)], ['Total Ophir pays RAD for this ride', usd(fareCents - ref + tipCents)]];
  const td = (rs, boldLast) => `<table style="font-size:15px;border-collapse:collapse;width:100%;margin:0 0 20px">${rs.map(([k, v], i) => `<tr><td style="padding:6px 14px 6px 0;color:#6F685F;vertical-align:top;border-bottom:1px solid #F0EBE3">${esc(k)}</td><td style="padding:6px 0;border-bottom:1px solid #F0EBE3;text-align:${boldLast ? 'right' : 'left'};${boldLast && i === rs.length - 1 ? 'font-weight:bold' : ''}">${esc(v)}</td></tr>`).join('')}</table>`;
  const to = (process.env.RIDE_PARTNER_EMAIL || '').trim();
  const inbox = (process.env.OWNER_INBOX || '').trim();
  const when = local ? `${nice(g.delivery_date)} ${clock(g.arr_time)}` : `${nice(g.delivery_date)} ${clock(g.arr_time)}`;
  const subject = `${to ? '' : '[Preview, not sent to RAD] '}Ride sheet: ${trip.guest_name}, party of ${g.passengers || '?'}, ${when}`;
  const html = emailShell(`<p style="font-family:Arial,sans-serif;font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:#B4572B;margin:0 0 6px">Ride sheet · ${esc(RIDE.partner)}</p>
<p style="font-size:20px;margin:0 0 16px">${esc(trip.guest_name)}, party of ${esc(String(g.passengers || '?'))}</p>
${td(rows)}
<p style="font-weight:bold;margin:0 0 6px">Payment: prepaid through Ophir</p>
${td(money, true)}
<p style="margin:0 0 12px;font-size:14px;color:#6F685F">${esc(charge.title)}${charge.note ? ` · ${esc(charge.note)}` : ''}. Nothing to collect from the guest. This ride is paid on your monthly invoice.</p>
<p style="margin:0;font-size:14px;color:#6F685F">Flight changes and guest questions: Casey Roberts, 970-779-8992.</p>`);
  await sendEmail({ to: to ? [to, ...(inbox ? [inbox] : [])] : inbox, replyTo: inbox || undefined, subject, html });
  return { sent: !!to };
}
