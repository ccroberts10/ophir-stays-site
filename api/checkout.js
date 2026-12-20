// POST /api/checkout?t=<token> { key } -> Stripe Checkout URL for a fixed-price offer on this trip.
import { db, json, readBody, OFFERS, priceFor, stripe, SITE, menuFor, paidAddons, DISCLOSURE } from './_lib.js';

export default async function handler(req, res) {
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed' });
  const token = String(req.query.t || '');
  if (!/^[a-f0-9]{24,64}$/.test(token)) return json(res, 400, { error: 'Invalid link' });
  try {
    const trip = await db.one('trips', `access_token=eq.${token}`);
    if (!trip || trip.status === 'cancelled') return json(res, 404, { error: 'Trip not found' });
    const key = String(readBody(req).key || '');
    let price, blurb, saveCard = false, tip = 0;
    const isRide = String(trip.external_id || '').startsWith('GEAR-R');
    const cm = key.match(/^charge_([0-9a-f-]{36})$/);
    if (cm) {
      const c = await db.one('charges', `id=eq.${cm[1]}&trip_id=eq.${trip.id}`);
      if (!c || c.status === 'void') return json(res, 400, { error: 'This item is no longer available.' });
      if (c.status === 'paid') return json(res, 409, { error: 'Already paid. Thank you.' });
      price = { cents: c.amount_cents, label: c.title }; blurb = c.note || 'Arranged by Ophir Stays for your trip.';
      saveCard = /^(Ski (concierge|rentals)|Bike)/.test(c.title); // card kept on file for lost or damaged rental gear
      // Rides: optional driver gratuity, passed 100% to the driver (no Ophir commission on it).
      const pct = parseInt(readBody(req).tip_pct, 10);
      if (isRide && [15, 18, 20].includes(pct)) tip = Math.round(c.amount_cents * pct / 100);
    } else {
      const home = trip.home_id ? await db.one('homes', `id=eq.${trip.home_id}`) : null;
      const onMenu = menuFor(trip, await paidAddons(trip.id), home).some((m) => m.key === key);
      if (!onMenu && !(trip.offers || []).some((o) => o.key === key)) return json(res, 400, { error: 'This addition is not available for your trip.' });
      price = priceFor(key, trip);
      if (!price || price.cents <= 0) return json(res, 400, { error: 'This addition is priced on request.' });
      blurb = OFFERS[key].blurb;
    }
    const already = await db.select('payments', `trip_id=eq.${trip.id}&item=eq.${key}&status=eq.paid`);
    if (already.length) return json(res, 409, { error: 'Already added to your trip.' });

    const d = (x, y) => new Date(x + 'T12:00:00').toLocaleDateString('en-US', y ? { month: 'short', day: 'numeric', year: 'numeric' } : { month: 'short', day: 'numeric' });
    const dates = `${d(trip.check_in)} to ${d(trip.check_out, 1)}`;
    const session = await stripe('checkout/sessions', {
      mode: 'payment',
      success_url: String(trip.external_id || '').startsWith('GEAR-') ? `${SITE}/gear?t=${token}&paid=1` : `${SITE}/trip/${token}?paid=${encodeURIComponent(key)}`,
      cancel_url: String(trip.external_id || '').startsWith('GEAR-') ? `${SITE}/gear?t=${token}` : `${SITE}/trip/${token}`,
      customer_email: trip.guest_email || undefined,
      'line_items[0][quantity]': 1,
      'line_items[0][price_data][currency]': 'usd',
      'line_items[0][price_data][unit_amount]': price.cents,
      'line_items[0][price_data][product_data][name]': `${price.label} · Ophir Stays`,
      'line_items[0][price_data][product_data][description]': `${blurb} Your stay: ${dates}.`,
      ...(tip ? { 'line_items[1][quantity]': 1, 'line_items[1][price_data][currency]': 'usd', 'line_items[1][price_data][unit_amount]': tip, 'line_items[1][price_data][product_data][name]': 'Driver gratuity', 'line_items[1][price_data][product_data][description]': 'Goes 100% to your driver.' } : {}),
      metadata: { trip_id: trip.id, item: key, tip_cents: String(tip) },
      payment_intent_data: { metadata: { trip_id: trip.id, item: key }, statement_descriptor_suffix: 'OPHIR STAYS', ...(saveCard ? { setup_future_usage: 'off_session' } : {}) },
      custom_text: { submit: { message: (saveCard ? 'Your card is saved with Stripe and only charged if rental gear is lost or damaged, as described in your confirmation email. ' : '') + DISCLOSURE } },
      ...(saveCard ? { customer_creation: 'always' } : {}),
    });
    await db.insert('payments', [{ trip_id: trip.id, item: key, amount_cents: price.cents + tip, stripe_session_id: session.id, status: 'pending' }]);
    return json(res, 200, { url: session.url });
  } catch (e) {
    console.error('checkout', e);
    return json(res, 500, { error: 'Payment could not start. Please try again, or reply to our email.' });
  }
}
