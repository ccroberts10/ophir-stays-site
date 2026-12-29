// Shared server helpers for the Ophir Stays app. Files starting with "_" are not exposed as routes.
// Env: SUPABASE_URL, SUPABASE_SECRET_KEY, ANTHROPIC_API_KEY, RESEND_API_KEY, OWNER_INBOX, FROM_ADDRESS,
//      ADMIN_PASSWORD, SITE_URL (optional, default https://ophirstays.com), ANTHROPIC_MODEL (optional)

export const SITE = (process.env.SITE_URL || 'https://ophirstays.com').replace(/\/$/, '');
const env = (k) => (process.env[k] || '').trim();

export function json(res, code, body) { res.status(code).setHeader('Cache-Control', 'no-store'); return res.json(body); }
export function readBody(req) { return typeof req.body === 'string' ? JSON.parse(req.body || '{}') : (req.body || {}); }
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

// ---------- Supabase (PostgREST) ----------
function dbHeaders(extra = {}) {
  const key = env('SUPABASE_SECRET_KEY');
  const h = { apikey: key, 'Content-Type': 'application/json', ...extra };
  if (!key.startsWith('sb_')) h.Authorization = `Bearer ${key}`; // legacy service_role JWT
  return h;
}
async function rest(path, opts = {}) {
  const base = env('SUPABASE_URL').replace(/\/$/, '');
  if (!base || !env('SUPABASE_SECRET_KEY')) throw new Error('Supabase not configured');
  const r = await fetch(`${base}/rest/v1/${path}`, { ...opts, headers: dbHeaders(opts.headers) });
  const text = await r.text();
  if (!r.ok) throw new Error(`DB ${r.status}: ${text.slice(0, 300)}`);
  return text ? JSON.parse(text) : null;
}
export const db = {
  select: (table, query = '') => rest(`${table}?${query}`),
  one: async (table, query) => (await rest(`${table}?${query}&limit=1`))[0] || null,
  insert: (table, rows) => rest(table, { method: 'POST', headers: { Prefer: 'return=representation' }, body: JSON.stringify(rows) }),
  upsert: (table, rows, onConflict) => rest(`${table}${onConflict ? `?on_conflict=${onConflict}` : ''}`, {
    method: 'POST', headers: { Prefer: 'return=representation,resolution=merge-duplicates' }, body: JSON.stringify(rows) }),
  update: (table, query, patch) => rest(`${table}?${query}`, { method: 'PATCH', headers: { Prefer: 'return=representation' }, body: JSON.stringify(patch) }),
  remove: (table, query) => rest(`${table}?${query}`, { method: 'DELETE' }),
};

// ---------- Anthropic ----------
export async function ai(system, user, maxTokens = 4000) {
  const key = env('ANTHROPIC_API_KEY');
  if (!key) throw new Error('Anthropic not configured');
  const r = await fetch('https://api.anthropic.com/v1/messages', {
    method: 'POST',
    headers: { 'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json' },
    body: JSON.stringify({ model: env('ANTHROPIC_MODEL') || 'claude-sonnet-5-5', max_tokens: maxTokens, system, messages: [{ role: 'user', content: user }] }),
  });
  const data = await r.json();
  if (!r.ok) throw new Error(`AI ${r.status}: ${JSON.stringify(data).slice(0, 300)}`);
  return (data.content || []).filter((b) => b.type === 'text').map((b) => b.text).join('');
}
// Structured output: offer a "respond" tool (the model may not allow forcing it), parse tool input or JSON text,
// and retry once with a plain-JSON instruction if neither comes back.
async function callForJSON(system, user, maxTokens, withTool) {
  const key = env('ANTHROPIC_API_KEY');
  if (!key) throw new Error('Anthropic not configured');
  const body = {
    model: env('ANTHROPIC_MODEL') || 'claude-sonnet-5-5', max_tokens: Math.max(maxTokens, 8000), system,
    messages: [{ role: 'user', content: user + (withTool
      ? '\n\nGive your answer by calling the respond tool with the JSON fields described above.'
      : '\n\nReply with only the JSON object described above. No other text.') }],
  };
  if (withTool) body.tools = [{ name: 'respond', description: 'Return the answer as structured fields.', input_schema: { type: 'object', additionalProperties: true } }];
  const r = await fetch('https://api.anthropic.com/v1/messages', {
    method: 'POST', headers: { 'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json' }, body: JSON.stringify(body),
  });
  const data = await r.json();
  if (!r.ok) throw new Error(`AI ${r.status}: ${JSON.stringify(data).slice(0, 300)}`);
  const tool = (data.content || []).find((b) => b.type === 'tool_use');
  if (tool && tool.input && Object.keys(tool.input).length) return tool.input;
  const text = (data.content || []).filter((b) => b.type === 'text').map((b) => b.text).join('');
  const s = text.indexOf('{'), e = text.lastIndexOf('}');
  if (s >= 0 && e > s) { try { return JSON.parse(text.slice(s, e + 1)); } catch (_) { /* fall through */ } }
  console.error('AI no JSON', data.stop_reason, JSON.stringify(data.content).slice(0, 800));
  return { __fail: data.stop_reason || 'unknown' };
}
export async function aiJSON(system, user, maxTokens = 4000) {
  let out = await callForJSON(system, user, maxTokens, true);
  if (out.__fail) out = await callForJSON(system, user, maxTokens, false);
  if (out.__fail) throw new Error(`AI returned no JSON (stop: ${out.__fail})`);
  return out;
}

// ---------- Email ----------
export async function sendEmail({ to, subject, html, replyTo, attachments }) {
  const key = env('RESEND_API_KEY');
  if (!key || !to) throw new Error('Email not configured');
  const send = (from) => fetch('https://api.resend.com/emails', {
    method: 'POST', headers: { Authorization: `Bearer ${key}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ from, to: Array.isArray(to) ? to : [to], subject, html, ...(replyTo ? { reply_to: replyTo } : {}), ...(attachments ? { attachments } : {}) }),
  });
  let r = await send(env('FROM_ADDRESS') || 'Ophir Stays <hello@ophirstays.com>');
  if (!r.ok) { console.error('Resend', r.status, await r.text()); r = await send('Ophir Stays <onboarding@resend.dev>'); }
  if (!r.ok) throw new Error(`Email ${r.status}: ${(await r.text()).slice(0, 200)}`);
  return (await r.json().catch(() => ({}))).id || 'sent';
}
export function emailShell(bodyHtml) {
  return `<div style="background:#FAF8F4;padding:32px 16px;font-family:Georgia,serif;color:#2A2826">
  <div style="max-width:560px;margin:0 auto;background:#fff;border:1px solid #E7E1D6;padding:36px 32px">
    <div style="text-align:center;letter-spacing:.5em;font-family:Arial,sans-serif;font-size:18px;font-weight:600">OPHIR</div>
    <div style="text-align:center;letter-spacing:.6em;font-family:Arial,sans-serif;font-size:10px;color:#B4572B;margin:6px 0 28px">STAYS</div>
    <div style="font-size:16px;line-height:1.65">${bodyHtml}</div>
    <div style="border-top:1px solid #E7E1D6;margin-top:28px;padding-top:16px;font-family:Arial,sans-serif;font-size:12px;color:#6F685F;text-align:center">Ophir Stays · Durango, Colorado · ophirstays.com</div>
  </div></div>`;
}
const button = (href, label) => `<table role="presentation" cellpadding="0" cellspacing="0" border="0" align="center" style="margin:28px auto"><tr><td align="center" bgcolor="#B4572B" style="background:#B4572B"><a href="${href}" style="display:block;padding:15px 24px;font-family:Arial,sans-serif;font-size:12px;line-height:16px;letter-spacing:.14em;text-transform:uppercase;color:#ffffff;text-decoration:none;text-align:center">${label}</a></td></tr></table>`;
const paras = (text) => String(text).split(/\n{2,}/).map((p) => `<p style="margin:0 0 16px">${esc(p).replace(/\n/g, '<br>')}</p>`).join('');

// ---------- Weather (Open-Meteo, free, no key) ----------
const DURANGO = { lat: 37.2753, lon: -107.8801 };
export async function forecast(startDate, endDate) {
  try {
    const url = `https://api.open-meteo.com/v1/forecast?latitude=${DURANGO.lat}&longitude=${DURANGO.lon}&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,snowfall_sum&temperature_unit=fahrenheit&precipitation_unit=inch&timezone=America%2FDenver&forecast_days=16`;
    const d = (await (await fetch(url)).json()).daily;
    if (!d) return [];
    return d.time.map((t, i) => ({ date: t, high: Math.round(d.temperature_2m_max[i]), low: Math.round(d.temperature_2m_min[i]),
      precip_chance: d.precipitation_probability_max[i], snow_in: d.snowfall_sum[i], code: d.weather_code[i] }))
      .filter((x) => x.date >= startDate && x.date <= endDate);
  } catch (e) { console.error('weather', e.message); return []; }
}

// ---------- Business knowledge given to the AI ----------
// Basecamp is hidden until BASECAMP_ON=1 is set in Vercel, and then only sold in homes marked basecamp_ready.
export const BASECAMP_ON = env('BASECAMP_ON') === '1';
export const ROUTE_LIBRARY = [{"name": "Meadow Loop", "area": "Horse Gulch", "difficulty": "Easy", "miles": 3.7, "climb": 626, "gpx": "https://ophirstays.com/assets/routes/meadow-loop.gpx", "page": "https://ophirstays.com/trails/meadow-loop"}, {"name": "Telegraph and Sidewinder", "area": "Horse Gulch", "difficulty": "Intermediate", "miles": 8.6, "climb": 1007, "gpx": "https://ophirstays.com/assets/routes/telegraph-sidewinder.gpx", "page": "https://ophirstays.com/trails/telegraph-sidewinder"}, {"name": "Raider Ridge", "area": "Horse Gulch", "difficulty": "Advanced", "miles": 8, "climb": 1364, "gpx": "https://ophirstays.com/assets/routes/raider-ridge.gpx", "page": "https://ophirstays.com/trails/raider-ridge"}, {"name": "Animas Mountain Loop", "area": "Animas Mountain", "difficulty": "Advanced", "miles": 5.9, "climb": 1473, "gpx": "https://ophirstays.com/assets/routes/animas-mountain-loop.gpx", "page": "https://ophirstays.com/trails/animas-mountain-loop"}, {"name": "Star Wars and 8 Bells", "area": "Overend Mountain Park", "difficulty": "Intermediate", "miles": 3.9, "climb": 675, "gpx": "https://ophirstays.com/assets/routes/star-wars-8-bells.gpx", "page": "https://ophirstays.com/trails/star-wars-8-bells"}, {"name": "Star Wars and Spirit", "area": "Overend Mountain Park", "difficulty": "Intermediate", "miles": 6.2, "climb": 966, "gpx": "https://ophirstays.com/assets/routes/star-wars-spirit.gpx", "page": "https://ophirstays.com/trails/star-wars-spirit"}, {"name": "Twin Buttes Loop", "area": "Twin Buttes", "difficulty": "Intermediate", "miles": 6.4, "climb": 815, "gpx": "https://ophirstays.com/assets/routes/twin-buttes-loop.gpx", "page": "https://ophirstays.com/trails/twin-buttes-loop"}, {"name": "Log Chutes", "area": "Junction Creek", "difficulty": "Intermediate", "miles": 5.9, "climb": 654, "gpx": "https://ophirstays.com/assets/routes/log-chutes.gpx", "page": "https://ophirstays.com/trails/log-chutes"}, {"name": "Carbon Junction and Skull Rock", "area": "Carbon Junction", "difficulty": "Advanced", "miles": 8.7, "climb": 1167, "gpx": "https://ophirstays.com/assets/routes/carbon-junction-skull-rock.gpx", "page": "https://ophirstays.com/trails/carbon-junction-skull-rock"}, {"name": "Sale Barn and Skull Rock", "area": "Durango Mesa", "difficulty": "Intermediate", "miles": 7.2, "climb": 848, "gpx": "https://ophirstays.com/assets/routes/sale-barn-skull-rock.gpx", "page": "https://ophirstays.com/trails/sale-barn-skull-rock"}];
export const HIGH_COUNTRY = [{"name": "Pass Creek to Coal Creek", "area": "Coal Bank Pass", "difficulty": "Advanced, high country", "miles": 7.8, "climb": 1714, "high": 11884, "route": "Loop: Pass Creek, Engineer Mountain Trail, Coal Creek, a short ride back up US 550", "shuttle": false, "season": "mid-July to early October, snow-free only", "gpx": "https://ophirstays.com/assets/routes/pass-creek-coal-creek.gpx"}, {"name": "Engineer Mountain Trail from Pass Creek", "area": "Coal Bank Pass", "difficulty": "Advanced, high country", "miles": 8.2, "climb": 1083, "high": 11731, "route": "Pass Creek up, Engineer Mountain Trail down to Cascade", "shuttle": true, "season": "mid-July to early October, snow-free only", "gpx": "https://ophirstays.com/assets/routes/pass-creek-engineer-cascade.gpx"}, {"name": "Little Molas to Engineer Mountain", "area": "Molas Pass", "difficulty": "Advanced, high country", "miles": 17.9, "climb": 2449, "high": 12190, "route": "Colorado Trail west from Little Molas, then the full Engineer Mountain Trail to Cascade", "shuttle": true, "season": "mid-July to early October, snow-free only", "gpx": "https://ophirstays.com/assets/routes/little-molas-engineer-cascade.gpx"}, {"name": "Colorado Trail: Little Molas to Hermosa", "area": "Molas Pass to Hermosa", "difficulty": "Advanced, high country", "miles": 52.7, "climb": 6675, "high": 12494, "route": "Colorado Trail over Rolling Mountain and Bolam Pass, down Corral Draw, out Hermosa Creek", "shuttle": true, "season": "mid-July to early October, snow-free only", "gpx": "https://ophirstays.com/assets/routes/little-molas-hermosa-corral-draw.gpx"}, {"name": "Engine Creek", "area": "Coal Bank Pass", "difficulty": "Advanced, high country", "miles": 13.2, "climb": 1649, "high": 11802, "route": "Pass Creek, Engineer Mountain Trail, Engine Creek, Cascade Creek to Cascade", "shuttle": true, "season": "mid-July to early October, snow-free only", "gpx": "https://ophirstays.com/assets/routes/engine-creek.gpx"}, {"name": "Deer Creek", "area": "Coal Bank Pass", "difficulty": "Advanced, high country", "miles": 8.6, "climb": 1558, "high": 11931, "route": "Pass Creek, Engineer Mountain Trail, Deer Creek down to US 550", "shuttle": true, "season": "mid-July to early October, snow-free only", "gpx": "https://ophirstays.com/assets/routes/deer-creek.gpx"}, {"name": "Blackhawk Pass Loop", "area": "Hermosa Park", "difficulty": "Advanced, high country", "miles": 25.7, "climb": 3901, "high": 11992, "route": "Hermosa Park Road up to Bolam Pass, Colorado Trail over Blackhawk Pass, Hotel Draw back down", "shuttle": false, "season": "mid-July to early October, snow-free only", "gpx": "https://ophirstays.com/assets/routes/blackhawk-loop.gpx"}];
export const PACKAGES = {
  stay: 'The Stay (included with every booking): inspected home, hotel-grade linens, a welcome kit (local coffee, Ophir lip balm and sticker, local chocolate, and a Casey\'s Durango card with a 10% return-guest code for ophirstays.com), house guide in the app, weather-aware ideas, a local host by text from 7am to 10pm, urgent issues any hour.',
  arranged: 'The Arranged Stay ($395 for up to 6 guests, $595 for 7 to 12): everything in The Stay, plus two Ophir tumblers to keep, a planning call, the ski concierge booked (Durango Ski & Patio techs deliver and fit gear at the house; their $150 trip charge and the rentals are billed at the shop\'s price), bikes fitted and delivered, lift tickets/guides/rafting/fly fishing booked, dinner reservations held, with one drink per guest on Ophir at one dinner per stay at a partner restaurant, an itinerary that moves with the weather. The package fee covers planning and booking only: ski and bike rentals, lift tickets, guides, rafting and fly fishing are paid separately at partner rates.',
  basecamp: 'Basecamp ($595 for up to 4 riders, plus $100 per rider after, up to 12; shipped bikes built, delivered and shipped home are $150 per bike, shipping at cost), for guests who come to ride and ski: everything in The Arranged Stay, plus a ride or ski plan matched to each rider with GPX files, Tailwind and recovery basics stocked for every rider, shuttles booked with licensed shuttle companies, guides booked with permitted guide services, spare tubes, sealant and plugs at no charge, rental bikes or skis delivered to the house, and if anyone gets hurt Ophir gets the bike or gear to the shop and rearranges the rest of the trip. Ophir never provides, arranges, advises on or drives anyone to medical care; in an emergency guests call 911.',
  private: 'The Private Stay ($1,950 up to 5 nights, $295 per extra night): everything in The Arranged Stay, plus groceries shopped and the fridge stocked, fire laid and wine chosen, one host assigned to the group for the whole stay, private chef/massage/sitter booked, airport transfer booked, mid-stay refresh. The package fee covers planning, booking and hosting only: groceries (at cost), the chef, therapist, sitter, driver and rentals are paid separately at their own rates.',
};
// What each package lets the team DO (used to guard AI tasks), and what can be offered.
export const INCLUDES = {
  stay: [],
  arranged: ['gear', 'bookings', 'dinners'],
  basecamp: ['gear', 'bookings', 'dinners', 'shuttles', 'fuel'],
  private: ['gear', 'bookings', 'dinners', 'groceries', 'arrival_setup', 'host', 'wellness'],
};
export const OFFERS = {
  arranged: { title: 'The Arranged Stay', price: '$395 (up to 6 guests), $595 for 7 to 12', cents: 39500, cents_large: 59500, blurb: 'We plan and book everything: gear sized and waiting, guides, tickets and tables.' },
  basecamp: { title: 'Basecamp', price: '$595 (up to 4 riders), +$100 per rider after', cents: 59500, per_extra: 10000, base_party: 4, blurb: 'For riders and skiers: routes planned, fuel stocked, shuttles booked, spares on the shelf.' },
  private: { title: 'The Private Stay', price: '$1,950 up to 5 nights', cents: 195000, blurb: 'Your own host. Groceries stocked, fire laid, chef or massage arranged.' },
  addon_fridge: { title: 'A stocked fridge', price: '$95 plus groceries', cents: 9500, blurb: 'Your grocery list, shopped the morning you arrive.', grants: 'groceries' },
  addon_arrival: { title: 'Arrival setup', price: '$95 plus wine at cost', cents: 9500, blurb: 'Fire laid, wine chosen, flowers on the table.', grants: 'arrival_setup' },
  addon_midclean: { title: 'Mid-stay clean', price: '$195', cents: 19500, blurb: 'Fresh linens and towels, a full clean and a restock, halfway through.' },
  addon_early: { title: 'Early check-in', price: '$95', cents: 9500, blurb: 'In the door by noon, when the calendar allows.' },
  addon_late: { title: 'Late checkout', price: '$95', cents: 9500, blurb: 'Stay until 1pm, when the calendar allows.' },
  addon_gear: { title: 'Ski concierge, fitted at the house', price: '$150 per delivery, plus rental', cents: 15000, blurb: 'Ski techs bring your gear and fit everyone at the door, then collect it from you at the end of your stay.', grants: 'gear' },
  addon_bikes: { title: 'Bikes, fitted and delivered', price: '$95 for up to 4 bikes, $20 each after, plus rental', cents: 9500, blurb: 'Fitted at our partner shop, delivered by us, picked up when you leave.', grants: 'gear' },
  massage: { title: 'In-home massage', price: 'Priced on request', blurb: 'A licensed therapist at the house, after a day outside.' },
  golf: { title: 'A round of golf', price: 'Priced on request', blurb: 'Tee time held, clubs and cart ready.' },
  guide: { title: 'A private guide', price: 'Priced on request', blurb: 'Fly fishing, a guided ride or a backcountry hike with a local.' },
};
export const TEAM = 'Team and partners (assign tasks to these names): "Casey" (owner/host, books everything), "CRC Janitorial" (cleaning and turnover), "James Hillyer" (maintenance/handyman), "Ski shop" (ski and boot rentals), "Bike shop" (bike rentals and delivery), "San Juan Angler" (fly fishing), "Grocery run" (shopping, done by Casey). "Shuttle partner" (licensed shuttle company: trailhead and point-to-point shuttles, bikes and skis carried), "Guide partner" (permitted guide service: guided rides and ski days), "Ride coordinator" (Basecamp backup: route briefings, bike builds and packing).';
export const DURANGO_NOTES = 'Durango, Colorado. Purgatory Resort is about 30 minutes north (ski/ride in winter, bike park and alpine coaster in summer). Downtown Main Avenue for dining. Animas River for rafting and fly fishing. Trails: Horse Gulch, Animas Mountain, Log Chutes, Colorado Trail at Junction Creek, Hermosa Creek. Hot springs north of town. Glacier Club and Dalton Ranch for golf. Afternoon thunderstorms are common in July and August, so plan rides and hikes in the morning.';

// ---------- Ski concierge: Durango Ski & Patio rates (cents). Guest pays the shop's price through Ophir; Ophir pays the shop's invoice. ----------
export const SKI_SHOP = {
  name: 'Durango Ski & Patio', address: '21516 Hwy 160, Durango', hours: '8 am to 6 pm every day', phone: '970-247-1461', email: (process.env.SHOP_EMAIL || 'sam@durangoskiandpatio.com').trim(),
  trip: 15000, perFit: 0, noticeDays: 3, cancelHours: 48, lateCancel: 10000, pickupDiscount: 0.10, code: 'OPHIR', taxRate: 0.094, // sales tax on the whole invoice
  // Per day, [adult 13+, kid 12 and under]. del = Sam's on-site delivery prices (Dec 2026 booking form); store = in-store prices
  // for shop pickups (10% off with OPHIR). Demo and performance snowboard store prices not confirmed: set to delivery price.
  rates: {
    basic: { label: 'Basic ski package', del: [4500, 2900], store: [3800, 2700] },
    performance: { label: 'Performance ski package', del: [5500, 2900], store: [4900, 3500] },
    demo: { label: 'Demo ski package', del: [6500, 2900], store: [6500, 2900] },
    snowboard: { label: 'Basic snowboard package', del: [4900, 3300], store: [4900, 3000] },
    snowboard_perf: { label: 'Performance snowboard package', del: [5500, 3300], store: [5500, 3000] },
  },
  helmet: 800,
};
// Bikes: Ophir delivers bikes fitted at a partner shop. Rentals are billed at the shop's price, confirmed by Casey.
export const BIKE = { delivery: 9500, perExtra: 2000, included: 4, noticeDays: 3,
  types: { trail: 'Mountain bike (trail)', emtb: 'E-mountain bike', gravel: 'Gravel bike', road: 'Road bike', town: 'Town e-bike', kids: 'Kids bike' },
  // Partners (not yet signed): match each order to a shop by the bikes in it.
  shops: { mtb: 'Mountain Bike Specialists or 2nd Ave Sports', town: 'Roll or Pedal the Peaks' } };
export const bikeDelivery = (n) => BIKE.delivery + Math.max(0, n - BIKE.included) * BIKE.perExtra;
// Fishing: San Juan Angler guides (for now). Guide rates, licenses and boats are billed at cost, confirmed by Casey.
export const FISH = { guide: 'San Juan Angler', noticeDays: 5,
  trips: { lake: 'Guided lake trip on Vallecito (pike and trout)', creek: 'Guided fly fishing on a creek or river', both: 'A lake day and a creek day' },
  lengths: { half: 'Half day, about 4 hours', full: 'Full day, about 8 hours' },
  boats: { none: 'No boat', pontoon: 'Pontoon boat', fishing: 'Fishing boat', paddle: 'Paddleboards or kayaks' } };
// Airport rides: a licensed local transport partner meets the flight. Fares are the partner's own, billed through Ophir and
// confirmed by Casey; the partner pays Ophir a referral commission on its side, so the guest's price has no markup.
// Rides inside 12 hours of pickup are phone-only (RAD's rule), so the guest calls and a person confirms the driver.
export const RIDE = { partner: 'RAD Transportation', // agreement pending; ride sheets go to RAD only once RIDE_PARTNER_EMAIL is set
   noticeDays: 2, minHours: 12, phone: '970-779-8992', commission: 0.15,
  dests: { purgatory: 'Purgatory Resort', silverton: 'Silverton', ouray: 'Ouray and the hot springs', telluride: 'Telluride', mesaverde: 'Mesa Verde', town: 'Downtown Durango (dinner, the train)', other: 'Somewhere else' },
  // ---- Fares (fill in from RAD's rate card; null = not set, and that booking falls back to Casey confirming the fare) ----
  zones: { town: 'Downtown Durango', north: 'North Durango and the Animas Valley', hermosa: 'Hermosa', purgatory: 'Purgatory and Durango Mountain', vallecito: 'Vallecito Lake', nighthorse: 'Lake Nighthorse and west of town', other: 'Somewhere else' },
  vehicles: { suv: { label: 'SUV', seats: 0 }, sprinter: { label: 'Sprinter van', seats: 0 } }, // seats 0 = not confirmed yet
  hourly: { suv: 12500, sprinter: 22500 }, // cents per hour, from RAD (Dec 2026 call)
  airportFare: { // cents, one way between DRO and the zone, per vehicle
    town: { suv: null, sprinter: null }, north: { suv: null, sprinter: null }, hermosa: { suv: null, sprinter: null },
    purgatory: { suv: null, sprinter: null }, vallecito: { suv: null, sprinter: null }, nighthorse: { suv: null, sprinter: null } },
  dayHours: { purgatory: null, silverton: null, ouray: null, telluride: null, mesaverde: null }, // hours billed for a round-trip day out
  townRide: null, // cents per one-way ride within town (RAD quoted $75; per ride or per hour to confirm)
  airports: { dro: 'Durango-La Plata County Airport (DRO)', mtj: 'Montrose Regional Airport (MTJ)', abq: 'Albuquerque Sunport (ABQ)', other: 'Another airport' } };
// Live ride fare from RAD's rates. Returns { cents, vehicle, label } or null when a rate isn't set (Casey confirms by hand).
export function rideQuote(g) {
  const n = Math.max(1, parseInt(g.passengers, 10) || 1);
  const veh = Object.entries(RIDE.vehicles).find(([, v]) => v.seats && n <= v.seats)?.[0];
  if (!veh) return null;
  const legs = g.ret ? 2 : 1;
  let cents = null, label = '';
  if (g.ride_type !== 'local') {
    if (g.airport !== 'dro') return null;
    const f = RIDE.airportFare[g.zone]?.[veh]; if (!f) return null;
    cents = f * legs; label = `Airport ride, ${g.ret ? 'round trip' : 'one way'}`;
  } else if (g.dest === 'town') {
    if (!RIDE.townRide) return null; cents = RIDE.townRide * legs; label = `Ride in town, ${g.ret ? 'there and back' : 'one way'}`;
  } else {
    const h = RIDE.dayHours[g.dest]; if (!h || !RIDE.hourly[veh]) return null;
    cents = Math.round(h * RIDE.hourly[veh]); label = `Day trip to ${RIDE.dests[g.dest]}, ${h} hours`;
  }
  return { cents, vehicle: veh, label: `${label} · ${RIDE.vehicles[veh].label}` };
}
// mode 'delivery' = shop techs deliver and fit at the house; 'pickup' = guest picks up at the shop, 10% off rentals (code OPHIR).
export function skiEstimate(skiers, days, mode = 'delivery') {
  const d = Math.max(1, Math.min(30, parseInt(days, 10) || 1));
  const pickup = mode === 'pickup';
  const lines = pickup ? [] : [{ label: 'Delivery, fitting and pickup (trip charge)', cents: SKI_SHOP.trip }];
  let rentals = 0;
  for (const s of skiers) {
    const r = SKI_SHOP.rates[s.pkg] || SKI_SHOP.rates.basic; const kid = (parseInt(s.age, 10) || 99) <= 12;
    const pr = pickup ? r.store : r.del; const per = pr[kid ? 1 : 0] + (s.helmet ? SKI_SHOP.helmet : 0);
    const sd = Math.max(1, Math.min(d, parseInt(s.days, 10) || d)); // a skier can rent fewer days than the group
    lines.push({ label: `${s.name || 'Skier'}: ${r.label.toLowerCase()}${s.helmet ? ', helmet' : ''}${kid ? ' (kid)' : ''}, ${sd} day${sd === 1 ? '' : 's'}`, cents: per * sd });
    rentals += per * sd;
  }
  if (pickup) lines.push({ label: `Ophir discount, 10% off rentals (code ${SKI_SHOP.code})`, cents: -Math.round(rentals * SKI_SHOP.pickupDiscount) });
  const subtotal = lines.reduce((n, l) => n + l.cents, 0), tax = Math.round(subtotal * SKI_SHOP.taxRate);
  return { days: d, mode: pickup ? 'pickup' : 'delivery', lines, subtotal, tax, total: subtotal + tax };
}

// ---------- Core flows ----------
const fmt = (d) => new Date(d + 'T12:00:00').toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' });
const firstName = (n) => String(n || '').trim().split(/\s+/)[0] || 'there';

export async function loadTrip(where) {
  const trip = await db.one('trips', where);
  if (!trip) return null;
  const [home, party, answers, itinerary, tasks] = await Promise.all([
    trip.home_id ? db.one('homes', `id=eq.${trip.home_id}`) : null,
    db.select('party_members', `trip_id=eq.${trip.id}&order=name`),
    db.one('trip_answers', `trip_id=eq.${trip.id}`),
    db.select('itinerary_items', `trip_id=eq.${trip.id}&order=day,position`),
    db.select('tasks', `trip_id=eq.${trip.id}&order=due_at`),
  ]);
  return { trip, home, party, answers, itinerary, tasks };
}

export async function createTrip(b) {
  if (b.external_id) {
    const existing = await db.one('trips', `source=eq.${encodeURIComponent(b.source || 'other')}&external_id=eq.${encodeURIComponent(b.external_id)}`);
    if (existing) return existing; // duplicate webhook: never welcome twice
  }
  const home = b.home_id ? await db.one('homes', `id=eq.${b.home_id}`)
    : (b.hostaway_listing_id ? await db.one('homes', `hostaway_listing_id=eq.${encodeURIComponent(b.hostaway_listing_id)}`) : null)
      || await db.one('homes', 'slug=eq.test-home');
  const [trip] = await db.upsert('trips', [{
    home_id: home?.id || null, source: b.source || 'other', external_id: b.external_id || null,
    guest_name: b.guest_name, guest_email: b.guest_email || null, guest_phone: b.guest_phone || null,
    check_in: b.check_in, check_out: b.check_out, adults: b.adults || 2, children: b.children || 0, package: b.package || 'stay',
  }], 'source,external_id');
  await sendWelcome(trip, home);
  return trip;
}

export async function sendWelcome(trip, home) {
  const link = `${SITE}/trip/${trip.access_token}`;
  const w = await aiJSON(
    `You are the concierge voice of Ophir Stays, a small, locally owned collection of vacation homes in Durango, Colorado. Voice: short, warm, certain. No exclamation marks. Never use the word "luxury". Sign as "Casey, Ophir Stays".`,
    `Write the welcome email for a new booking. Guest first name: ${firstName(trip.guest_name)}. Home: ${home?.name || 'your home'} (${home?.area || 'Durango'}). Dates: ${fmt(trip.check_in)} to ${fmt(trip.check_out)}. Party: ${trip.adults} adults, ${trip.children} children. Package: ${PACKAGES[trip.package]}
${OTA(trip) ? `They booked on ${trip.source === 'vrbo' ? 'Vrbo' : 'Airbnb'}. Mention, once and lightly, that we have an optional house guide and concierge app for the stay (a button is added for you; do not include the URL): the house guide, local picks, and help arranging extras if they want any. Make clear it's optional and that everything they need for the stay also comes through their ${trip.source === 'vrbo' ? 'Vrbo' : 'Airbnb'} messages. Do NOT mention prices, packages, booking, discounts, or ask for any contact information. 70 to 120 words.` : `The email must invite them to tell us about their trip at a private link (a button is added for you; do not include the URL). Explain in one sentence what we'll do with it (sizes for gear, groceries, the itinerary). 90 to 140 words.`}
JSON: {"subject": "...", "body": "plain text, paragraphs separated by blank lines"}`, 800);
  w.body = String(w.body || '').replace(/!+/g, '.'); w.subject = String(w.subject || 'Your Durango trip').replace(/!+/g, '');
  const html = emailShell(paras(w.body) + button(link, OTA(trip) ? 'Open your house guide' : 'Plan your trip'));
  if (trip.guest_email) await sendEmail({ to: trip.guest_email, subject: w.subject, html, replyTo: env('OWNER_INBOX') });
  await db.insert('messages', [{ trip_id: trip.id, channel: 'email', direction: 'outbound', subject: w.subject, body: w.body, status: trip.guest_email ? 'sent' : 'draft', sent_at: trip.guest_email ? new Date().toISOString() : null }]);
}

const WX = (c) => c == null ? '' : c === 0 ? 'Sunny' : c <= 2 ? 'Partly cloudy' : c === 3 ? 'Cloudy' : c <= 48 ? 'Fog' : c <= 57 ? 'Drizzle' : c <= 67 ? 'Rain' : c <= 77 ? 'Snow' : c <= 82 ? 'Showers' : c <= 86 ? 'Snow showers' : 'Thunderstorms';
const noBang = (t) => (t == null ? t : String(t).replace(/!+/g, '.').replace(/\.\.+/g, '.'));

export async function paidAddons(tripId) {
  const paid = await db.select('payments', `trip_id=eq.${tripId}&status=eq.paid`);
  return paid.map((p) => p.item);
}

export async function planTrip(tripId) {
  const t = await loadTrip(`id=eq.${tripId}`);
  if (!t) throw new Error('Trip not found');
  const { trip, home, party, answers } = t;
  const addons = await paidAddons(trip.id);
  const granted = new Set([...(INCLUDES[trip.package] || []), ...addons.map((k) => OFFERS[k]?.grants).filter(Boolean)]);
  const weather = await forecast(trip.check_in, trip.check_out);
  const restaurants = await db.select('restaurants', 'active=eq.true&order=name').catch(() => []);
  const dining = (answers && answers.raw && answers.raw.dining) || {};
  const offerKeys = Object.keys(OFFERS).filter((k) => !(k === 'arranged' && trip.package !== 'stay') && !(k === 'basecamp' && !(trip.package === 'stay' && basecampOk(home))) && !(k === 'private' && trip.package === 'private') && !addons.includes(k)
    && !(OFFERS[k].grants && granted.has(OFFERS[k].grants)));
  const plan = await aiJSON(
    `You are the head concierge of Ophir Stays in Durango, Colorado. You plan trips with local precision and create the behind-the-scenes task list for the team. ${DURANGO_NOTES} ${TEAM}
VOICE for anything the guest reads: short, warm, certain, understated. Never use exclamation marks. Never say "luxury". Never mention packages, prices, upgrades or what is "not included" inside the itinerary.
PACKAGE RULES (strict):
- What Ophir will actually do for this guest: ${[...granted].join(', ') || 'nothing beyond the home and local tips'}.
- Only promise or create tasks for those. "gear" = sizing and delivering skis/boots/bikes. "shuttles" = booking trailhead shuttles with the Shuttle partner. "fuel" = stocking Tailwind and recovery basics for every rider. "bookings" = guides, tickets, rafting, fishing, golf. "dinners" = holding tables and the first round. "groceries" = shopping and stocking the fridge. "arrival_setup" = fire, wine, flowers. "wellness" = massage, chef, sitter.
- Anything the guest would enjoy that is NOT in that list: do not promise it and create no task for it. Put it in the itinerary as a plain idea (e.g. "Ride Horse Gulch", "Dinner on Main Avenue"), and instead add a matching offer key to "offers".
- Allowed offer keys: ${offerKeys.join(', ') || 'none'}.${trip.package === 'basecamp' ? `
BASECAMP (this guest is here to ride and ski): build each riding day from the route library below, matched to each rider's bike_level and the forecast; put the route page link in the item details and say the GPX file is there. Ski days follow ski_level. Create tasks: "Stock Tailwind and recovery basics for N riders" (Casey, needs fuel, due the day before arrival); a shuttle task for any point-to-point ride (Shuttle partner, needs shuttles); a guide task only if the guest asked for a guide (Guide partner, needs bookings); and, if the guest is shipping bikes, "Receive and build N shipped bikes" (Casey, needs gear, due the day before arrival) and "Pack and ship N bikes home" (Casey, needs gear, due the last day). Never plan backcountry skiing except with the Guide partner, and never describe Ophir as guiding, driving or giving medical care.
Route library: ${JSON.stringify(ROUTE_LIBRARY)}\nHigh-country routes (Casey's San Juan rides): use only between mid-July and early October when the forecast is snow-free, only for riders whose bike_level is advanced or expert, never on a guest's first day at altitude, start by 7:30 AM and plan to be off the ridges by noon. For any route with shuttle true, create a Shuttle partner task with the start and finish trailheads. Put the GPX link in the item details. ${JSON.stringify(HIGH_COUNTRY)}` : ''}
Use the forecast when given: move outdoor plans away from storms, put riding in the morning in summer, flag powder days. If a resort or activity is closed for the season, plan around it and say why in the summary. Keep days relaxed, 2 to 4 items. Arrival day: settle in. Departure day: checkout by 10am. Task due times must be before they are needed, ISO 8601 with Denver offset. Every gear task lists each person's height, weight, boot size and level.
DINNERS: Choose restaurants ONLY from Casey's list below, matching the guest's cuisine, atmosphere, budget, kids and dietary needs; never invent a restaurant. Book only as many dinners as the guest asked for. Each dinner task must read like: "Book <Restaurant>, <Day Mon D> <time>, party of N (X children), <occasion>, <seating/atmosphere request>, <dietary needs>. Book via <method> <phone or url>." Do not ask the restaurant to arrange anything. If that restaurant has first_round true, ALSO create a separate task assigned to "Casey" with needs "dinners", due the day before arrival: "Pack first-round card: <Restaurant>, $<10 x adults, rounded up to 20 or 40> (<N> adults)". Add a ready_list line like "Your first round at <Restaurant>, on us. The card is on the counter." Restaurants without first_round get no card and no first-round promise. Use the restaurant name in the itinerary title (e.g. "Dinner at <Restaurant>"). If the list is empty, create one task "Choose and book dinner: <guest's preferences>" for Casey and keep the itinerary title generic.
Casey's restaurant list: ${JSON.stringify(restaurants.map(({ name, cuisine, vibe, price, kid_friendly, book_via, phone, booking_url, first_round, notes }) => ({ name, cuisine, vibe, price: price ? '$'.repeat(price) : null, kid_friendly, book_via, phone, booking_url, first_round, notes })))}`,
    `Trip: ${home?.name || 'Home'} (${home?.area || 'Durango'}, sleeps ${home?.sleeps || '?'}). ${trip.check_in} to ${trip.check_out}. Package: ${trip.package}. Paid add-ons: ${addons.join(', ') || 'none'}.
Party: ${JSON.stringify(party.map(({ name, age_group, height_cm, weight_kg, boot_size, ski_level, bike_level, notes }) => ({ name, age_group, height_cm, weight_kg, boot_size, ski_level, bike_level, notes })))}
Answers: ${JSON.stringify(answers ? { interests: answers.interests, pace: answers.pace, groceries: answers.groceries, dietary: answers.dietary, coffee: answers.coffee, arrival_time: answers.arrival_time, celebrations: answers.celebrations, notes: answers.notes } : {})}
Dining preferences: ${JSON.stringify(dining)}
Forecast (may be empty if dates are far out): ${JSON.stringify(weather)}
Return JSON: {"summary": "2-4 sentences for Casey: shape of the trip, anything to confirm, anything closed or risky",
"ready_list": ["what the guest will find waiting on arrival, ONLY things Ophir will do, e.g. 'Bikes fitted for John and Loic in the gear room'; 3 to 6 short lines"],
"days": [{"date": "YYYY-MM-DD", "items": [{"time": "9:00 AM", "title": "...", "details": "1-2 sentences for the guest", "kind": "ski|bike|dine|spa|golf|river|hike|rest|arrival|departure|town", "place": "short place name for a map search, or empty", "weather_note": ""}]}],
"tasks": [{"title": "...", "assignee": "one of the team names", "due_at": "ISO", "needs": "one of: gear, bookings, dinners, groceries, arrival_setup, wellness, shuttles, fuel, house"}],
"offers": [{"key": "one allowed offer key", "reason": "one short sentence tied to this guest, e.g. 'For your anniversary evening'"}]}`, 6000);

  // Guard: drop any task the package doesn't cover (house tasks like cleaning are always allowed).
  const tasks = (plan.tasks || []).filter((k) => !k.needs || k.needs === 'house' || granted.has(k.needs))
    .map((k) => ({ trip_id: trip.id, title: k.title, assignee: k.assignee || 'Casey', due_at: k.due_at || null, created_by: 'ai', approved: false }));
  const items = (plan.days || []).flatMap((d) => (d.items || []).map((it, i) => ({ trip_id: trip.id, day: d.date, start_time: it.time || null, title: noBang(it.title),
    details: noBang(it.details) || null, kind: it.kind || null, partner: it.place || null, weather_note: noBang(it.weather_note) || null, position: i })));
  const offers = (plan.offers || []).filter((o) => offerKeys.includes(o.key)).filter((o, i, a) => a.findIndex((x) => x.key === o.key) === i).slice(0, 4)
    .map((o) => ({ key: o.key, ...OFFERS[o.key], reason: noBang(o.reason || '') }));
  const ready = (plan.ready_list || []).map(noBang).slice(0, 6);
  const wx = weather.map((w) => ({ date: w.date, label: WX(w.code), high: w.high, low: w.low, precip: w.precip_chance, snow: w.snow_in }));

  await db.remove('itinerary_items', `trip_id=eq.${trip.id}`);
  await db.remove('tasks', `trip_id=eq.${trip.id}&created_by=eq.ai&approved=eq.false`);
  if (items.length) await db.insert('itinerary_items', items);
  if (tasks.length) await db.insert('tasks', tasks);
  await db.update('trips', `id=eq.${trip.id}`, { status: 'plan_ready', offers, ready_list: ready, weather: wx, plan_summary: plan.summary || null });
  await db.insert('messages', [{ trip_id: trip.id, channel: 'app', direction: 'outbound', subject: 'Plan summary', body: plan.summary || '', status: 'draft' }]);

  const inbox = env('OWNER_INBOX');
  if (inbox) await sendEmail({ to: inbox, subject: `Plan ready to approve: ${trip.guest_name}, ${trip.check_in}`,
    html: emailShell(`<p><strong>${esc(trip.guest_name)}</strong> · ${esc(home?.name || '')} · ${fmt(trip.check_in)} to ${fmt(trip.check_out)}</p>${paras(plan.summary || '')}<p>${items.length} itinerary items, ${tasks.length} team tasks and ${offers.length} offers are waiting for you.</p>${button(`${SITE}/admin`, 'Review and approve')}`) });
  return { items: items.length, tasks: tasks.length, offers: offers.length };
}

export async function approveTrip(tripId) {
  const t = await loadTrip(`id=eq.${tripId}`);
  if (!t) throw new Error('Trip not found');
  await db.update('trips', `id=eq.${tripId}`, { status: 'approved' });
  await db.update('tasks', `trip_id=eq.${tripId}&approved=eq.false`, { approved: true });
  const link = `${SITE}/trip/${t.trip.access_token}`;
  const body = `${firstName(t.trip.guest_name)},\n\nYour trip is planned. Every day is in your trip page, built around the forecast, and we'll move things if the weather does.\n\nEverything you asked for will be ready when you walk in. If anything changes, just reply to this email.\n\nCasey, Ophir Stays`;
  if (t.trip.guest_email) await sendEmail({ to: t.trip.guest_email, subject: 'Your Durango trip is ready', html: emailShell(paras(body) + button(link, 'See your trip')), replyTo: env('OWNER_INBOX') });
  await db.insert('messages', [{ trip_id: tripId, channel: 'email', direction: 'outbound', subject: 'Your Durango trip is ready', body, status: t.trip.guest_email ? 'sent' : 'draft', sent_at: new Date().toISOString() }]);
}

export function isAdmin(req) {
  const pw = env('ADMIN_PASSWORD');
  return pw && (req.headers['x-admin-key'] || '') === pw;
}

// ---------- Stripe ----------
export function partyOf(trip) { return (Number(trip.adults) || 0) + (Number(trip.children) || 0); }
export function basecampCents(trip) { const b = OFFERS.basecamp, extra = Math.max(0, Math.min(partyOf(trip), 12) - b.base_party); return b.cents + extra * b.per_extra; }
export function basecampOk(home) { return BASECAMP_ON && !!(home && home.basecamp_ready); }
export function arrangedCents(trip) { return partyOf(trip) > 6 ? OFFERS.arranged.cents_large : OFFERS.arranged.cents; }
export function nightsOf(trip) { return Math.round((new Date(trip.check_out) - new Date(trip.check_in)) / 864e5); }
// What the guest pays today for an item, given their current package.
export function priceFor(key, trip) {
  const o = OFFERS[key];
  if (!o || !o.cents) return null;
  if (key === 'arranged') return { cents: arrangedCents(trip), label: o.title };
  if (key === 'basecamp') return { cents: basecampCents(trip), label: o.title };
  if (key === 'addon_gear') return { cents: SKI_SHOP.trip, label: o.title };
  if (key === 'addon_bikes') return { cents: o.cents + Math.max(0, partyOf(trip) - 4) * 2000, label: o.title };
  if (key === 'private') {
    const extra = Math.max(0, nightsOf(trip) - 5) * 29500;
    const credit = trip.package === 'arranged' ? arrangedCents(trip) : trip.package === 'basecamp' ? basecampCents(trip) : 0;
    return { cents: o.cents + extra - credit, label: credit ? `The Private Stay (upgrade from ${trip.package === 'basecamp' ? 'Basecamp' : 'Arranged'})` : 'The Private Stay' };
  }
  return { cents: o.cents, label: o.title };
}
export async function stripe(path, params) {
  const key = env('STRIPE_SECRET_KEY');
  if (!key) throw new Error('Stripe not configured');
  const body = new URLSearchParams();
  const add = (k, v) => { if (v === undefined || v === null) return; if (typeof v === 'object') for (const [kk, vv] of Object.entries(v)) add(`${k}[${kk}]`, vv); else body.append(k, String(v)); };
  for (const [k, v] of Object.entries(params || {})) add(k, v);
  const r = await fetch(`https://api.stripe.com/v1/${path}`, { method: 'POST', headers: { Authorization: `Bearer ${key}`, 'Content-Type': 'application/x-www-form-urlencoded' }, body });
  const data = await r.json();
  if (!r.ok) throw new Error(`Stripe ${r.status}: ${data.error?.message || 'error'}`);
  return data;
}

// Airbnb requires hosts to disclose any financial benefit from businesses they recommend. Shown on every add-on surface.
export const DISCLOSURE = 'Ophir Stays is paid for its planning, and earns a referral fee from partners you book through us. Partner prices are never higher than booking with them directly.';
const OTA = (trip) => ['airbnb', 'vrbo'].includes(String(trip.source || '').toLowerCase());
export { OTA as isOTA };

// ---------- House manual (one per home; edited in admin, shown on the guest trip page, used by Ask Ophir) ----------
export const MANUAL_SECTIONS = [
  { key: 'arrival', label: 'Arrival and parking', hint: 'Directions from Hwy 550 or 160, driveway, where to park, winter road notes, how the lock works' },
  { key: 'heat', label: 'Heat and thermostat', hint: 'Thermostat location and settings, radiant floors, keep heat at or above 60 in winter' },
  { key: 'fireplace', label: 'Fireplace', hint: 'Gas or wood, how to turn it on and off, firewood location' },
  { key: 'hot_tub', label: 'Hot tub', hint: 'Cover, controls, jets, rules (no glass, kids supervised), what to do if it trips' },
  { key: 'kitchen', label: 'Kitchen and coffee', hint: 'Coffee maker, dishwasher pods, grill and propane, anything unusual' },
  { key: 'tv_wifi', label: 'TV and Wi-Fi', hint: 'Remotes, streaming logins, where the router is' },
  { key: 'laundry', label: 'Laundry', hint: 'Washer and dryer location, detergent' },
  { key: 'trash', label: 'Trash, recycling and bears', hint: 'Bear-proof cans, pickup day, never leave trash outside or in vehicles' },
  { key: 'rules', label: 'House rules', hint: 'Quiet hours, maximum guests, pets, no smoking, parking limits, HOA rules guests must follow' },
  { key: 'checkout', label: 'Checkout', hint: 'Checkout time and steps: dishes, towels, trash, thermostat, lock the door' },
  { key: 'shutoffs', label: 'Water, gas and power shutoffs', hint: 'Location of the main water shutoff, gas shutoff and breaker panel' },
  { key: 'emergency', label: 'Emergency and medical', hint: 'Nearest ER (Mercy Regional Medical Center, 1010 Three Springs Blvd), urgent care, 911 address to give' },
];
export function cleanManual(m) {
  const out = {};
  for (const { key } of MANUAL_SECTIONS) { const v = String((m || {})[key] || '').trim().slice(0, 2000); if (v) out[key] = v; }
  return out;
}
export function manualForGuest(m) {
  return MANUAL_SECTIONS.filter((x) => m && m[x.key]).map((x) => ({ label: x.label, text: m[x.key] }));
}

// ---------- Upgrade offer: packages and add-ons a guest can buy directly on /upgrade/<token> ----------
const MENU_ORDER = ['arranged', 'basecamp', 'private', 'addon_fridge', 'addon_arrival', 'addon_gear', 'addon_bikes', 'addon_midclean', 'addon_early', 'addon_late'];
const COVERED = { // what each package already includes, so we never sell it twice
  stay: [],
  arranged: ['arranged', 'basecamp', 'addon_gear', 'addon_bikes'],
  basecamp: ['arranged', 'basecamp', 'addon_gear', 'addon_bikes'],
  private: ['arranged', 'basecamp', 'private', 'addon_fridge', 'addon_arrival', 'addon_gear', 'addon_bikes', 'addon_midclean'],
};
export function menuFor(trip, paid = [], home = null) {
  const covered = COVERED[trip.package] || [];
  return MENU_ORDER.filter((k) => !covered.includes(k) && !paid.includes(k))
    .filter((k) => k !== 'addon_midclean' || nightsOf(trip) >= 4)
    .filter((k) => (k !== 'addon_gear' || winter(trip.check_in)) && (k !== 'addon_bikes' || !winter(trip.check_in))) // skis in winter, bikes the rest of the year
    .filter((k) => !(k === 'arranged' && (paid.includes('private') || paid.includes('basecamp'))))
    .filter((k) => k !== 'basecamp' || (basecampOk(home) && !paid.includes('arranged') && !paid.includes('private')))
    .map((k) => { const p = priceFor(k, trip); return { key: k, kind: k.startsWith('addon_') ? 'addon' : 'package', title: OFFERS[k].title, blurb: OFFERS[k].blurb, cents: p ? p.cents : null }; })
    .filter((m) => m.cents > 0);
}
const usd = (c) => '$' + (c / 100).toLocaleString('en-US', { maximumFractionDigits: 0 });
const winter = (d) => { const m = new Date(d + 'T12:00:00').getMonth(); return m >= 10 || m <= 3; };

export function upgradeEmailHtml(trip, home, menu) {
  const link = (k) => `${SITE}/upgrade/${trip.access_token}${k ? `?add=${k}` : ''}`;
  const first = esc(firstName(trip.guest_name));
  const snow = winter(trip.check_in);
  const serif = "font-family:Georgia,'Times New Roman',serif";
  const sans = 'font-family:Helvetica,Arial,sans-serif';
  const eyebrow = (t) => `<div style="${sans};font-size:11px;letter-spacing:.32em;text-transform:uppercase;color:#B4572B;margin:0 0 10px">${t}</div>`;
  const btn = (href, label, dark) => `<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:22px 0 0"><tr><td style="background:${dark ? '#2A2826' : '#B4572B'}"><a href="${href}" style="display:inline-block;padding:15px 30px;${sans};font-size:12px;letter-spacing:.24em;text-transform:uppercase;color:#FFFFFF;text-decoration:none">${label}</a></td></tr></table>`;
  const li = (items) => items.map((i) => `<tr><td valign="top" style="padding:0 12px 9px 0;color:#B4572B;${serif};font-size:15px">&mdash;</td><td style="padding:0 0 9px;${serif};font-size:16px;line-height:24px;color:#3A3632">${i}</td></tr>`).join('');
  const pkg = menu.filter((m) => m.kind === 'package');
  const adds = menu.filter((m) => m.kind === 'addon');
  const card = (m) => {
    const isPrivate = m.key === 'private';
    const isBase = m.key === 'basecamp';
    const img = isPrivate ? 'upgrade-private.jpg' : snow ? 'upgrade-ski.jpg' : 'upgrade-bike.jpg';
    const items = isBase
      ? ['Everything in the Arranged Stay, plus:', 'A ride or ski plan for each rider, with GPX files', 'Tailwind and recovery basics stocked for every rider', 'Shuttles, guides and lift tickets booked', 'Rental bikes or skis fitted and delivered; shipped bikes built and waiting at $150 each', 'Spares on the shelf, and if anyone gets hurt, we handle the bike and the rest of the trip']
      : isPrivate
      ? ['Everything in the Arranged Stay, plus:', 'One host assigned to your group for the whole stay', 'Groceries shopped and the fridge stocked to your list', 'Fire laid, wine chosen, music on when you walk in', 'Private chef, in-home massage or a sitter booked for you', 'Airport transfer booked, and a mid-stay refresh']
      : [snow ? 'Ski concierge booked: gear fitted at the house' : 'Bikes fitted to each rider and delivered to the house', snow ? 'Lift tickets, lessons and guides booked' : 'Guides, rafting and fly fishing booked', 'Dinner reservations held, and a drink per guest on us at one dinner', 'A planning call, then every day built around the forecast', 'Two Ophir tumblers to keep'];
    const unit = isPrivate ? (trip.package === 'arranged' || trip.package === 'basecamp' ? `upgrade, your ${trip.package === 'basecamp' ? 'Basecamp' : 'Arranged Stay'} credited` : `per stay${nightsOf(trip) > 5 ? `, ${nightsOf(trip)} nights` : ', up to five nights'}`) : `per stay, ${partyOf(trip)} guests`;
    const lead = isBase ? 'The Arranged Stay for bike and ski trips. Routes, shuttles, gear and fuel.' : isPrivate ? 'A host handles everything.' : 'We plan and book your trip.';
    return `<tr><td style="padding:0 0 28px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#FFFFFF;border:1px solid #E7E1D6">
      <tr><td><a href="${link(m.key)}"><img src="${SITE}/assets/email/${img}" width="560" alt="" style="display:block;width:100%;height:auto;border:0"></a></td></tr>
      <tr><td style="padding:30px 32px 32px">${eyebrow(isBase ? 'Basecamp' : isPrivate ? 'The Private Stay' : 'The Arranged Stay')}
        <div style="${serif};font-size:26px;line-height:32px;color:#2A2826;margin:0 0 6px">${lead}</div>
        <div style="margin:14px 0 18px"><span style="${serif};font-size:34px;color:#2A2826">${usd(m.cents)}</span> <span style="${sans};font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:#7A7268">&nbsp;${unit}</span></div>
        <table role="presentation" cellpadding="0" cellspacing="0" border="0">${li(items)}</table>
        ${btn(link(m.key), isBase ? 'Plan my trip' : isPrivate ? 'Reserve your host' : 'Arrange my trip', isPrivate)}
      </td></tr></table></td></tr>`;
  };
  const addCell = (m) => `<td width="50%" valign="top" style="padding:0 6px 12px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#FFFFFF;border:1px solid #E7E1D6"><tr><td style="padding:20px 20px 18px">
      <div style="${serif};font-size:18px;line-height:24px;color:#2A2826">${esc(m.title)}</div>
      <div style="${serif};font-size:14px;line-height:21px;color:#6F685F;margin:6px 0 12px">${esc(m.blurb)}</div>
      <div style="${sans};font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:#2A2826">${esc(OFFERS[m.key].price)}</div>
      <a href="${link(m.key)}" style="display:inline-block;margin-top:12px;${sans};font-size:11px;letter-spacing:.24em;text-transform:uppercase;color:#B4572B;text-decoration:none;border-bottom:1px solid #B4572B;padding-bottom:3px">Add to my stay</a>
    </td></tr></table></td>`;
  let addRows = '';
  for (let i = 0; i < adds.length; i += 2) addRows += `<tr>${addCell(adds[i])}${adds[i + 1] ? addCell(adds[i + 1]) : '<td width="50%"></td>'}</tr>`;
  const intro = trip.package === 'private'
    ? `Your Private Stay is set. A few last touches are below if you want them, all booked directly with us.`
    : `Your home is ready for you. If you would like us to take care of the rest of the trip, it is all below. Choose a package, add a single touch, or simply arrive. Everything is booked directly with us, and you can add to it any time before you arrive.`;
  return `<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><title>Your stay</title></head>
<body style="margin:0;padding:0;background:#F3EFE7">
<div style="display:none;max-height:0;overflow:hidden;color:#F3EFE7">Gear sized and waiting, tables held, a host on call. Add as much of the trip as you like.</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#F3EFE7"><tr><td align="center" style="padding:28px 12px 40px">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px">
  <tr><td align="center" style="padding:6px 0 26px"><img src="${SITE}/assets/email-mark.png" width="40" alt="Ophir Stays" style="display:block;border:0;margin:0 auto 12px">
    <div style="${sans};font-size:17px;font-weight:600;letter-spacing:.5em;color:#2A2826;padding-left:.5em">OPHIR</div>
    <div style="${sans};font-size:9px;font-weight:600;letter-spacing:.6em;color:#B4572B;margin-top:6px;padding-left:.6em">STAYS</div></td></tr>
  <tr><td><img src="${SITE}/assets/email/upgrade-hero.jpg" width="600" alt="A great room with the fire lit, ready for arrival" style="display:block;width:100%;height:auto;border:0"></td></tr>
  <tr><td style="background:#FFFFFF;padding:44px 40px 40px;border:1px solid #E7E1D6;border-top:0" align="center">
    ${eyebrow(`${esc(home?.name || 'Your stay')} &middot; ${esc(fmt(trip.check_in).replace(/^\w+, /, ''))} to ${esc(fmt(trip.check_out).replace(/^\w+, /, ''))}`)}
    <div style="${serif};font-size:34px;line-height:40px;color:#2A2826;margin:4px 0 18px">${first}, the trip is ours to handle.</div>
    <div style="width:44px;height:1px;background:#B4572B;margin:0 auto 22px;line-height:1px;font-size:1px">&nbsp;</div>
    <div style="${serif};font-size:17px;line-height:27px;color:#4A443E;text-align:left">${intro}</div>
  </td></tr>
  <tr><td style="padding:34px 0 6px" align="center">${eyebrow('Packages')}<div style="${serif};font-size:28px;color:#2A2826;margin:0 0 22px">Choose how much we handle.</div></td></tr>
  ${pkg.map(card).join('')}
  ${adds.length ? `<tr><td style="padding:12px 0 8px" align="center">${eyebrow('A la carte')}<div style="${serif};font-size:28px;color:#2A2826;margin:0 0 20px">Or add a single touch.</div></td></tr>
  <tr><td><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">${addRows}</table></td></tr>` : ''}
  <tr><td style="padding:24px 0 0"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#2A2826"><tr>
    <td width="96" valign="top" style="padding:28px 0 28px 28px"><img src="${SITE}/assets/email/casey-lake.jpg" width="68" height="68" alt="Casey Roberts" style="display:block;width:68px;height:68px;border-radius:34px;border:0;object-fit:cover"></td>
    <td valign="top" style="padding:28px 28px 28px 18px"><div style="${serif};font-size:16px;line-height:25px;color:#ECE4D3">I have lived in Durango for twenty-three years. Tell me what you love and I will build the days around it, the way I would for my own family.</div>
    <div style="${sans};font-size:11px;letter-spacing:.24em;text-transform:uppercase;color:#C99A7A;margin-top:14px">Casey Roberts &middot; Founder</div></td></tr></table></td></tr>
  <tr><td align="center" style="padding:26px 24px 0">${btn(link(''), 'See everything for my stay', true)}</td></tr>
  <tr><td align="center" style="padding:24px 30px 0;${sans};font-size:12px;line-height:19px;color:#7A7268">Each package is one fee per booking, for your whole group. The package fee pays for our planning and hosting. Rentals, guides, tickets and groceries are billed at the shop's price, with no markup. Cancel a package up to 14 days before arrival for a full refund. Early check-in and late checkout are confirmed within a day, or refunded in full.<br><br>Ophir Stays &middot; Durango, Colorado &middot; <a href="${SITE}" style="color:#7A7268">ophirstays.com</a> ${DISCLOSURE}</td></tr>
</table></td></tr></table></body></html>`;
}

export async function sendUpgradeOffer(trip, home) {
  if (!trip.guest_email || trip.status === 'cancelled') return { skipped: 'no email or cancelled' };
  const menu = menuFor(trip, await paidAddons(trip.id), home);
  if (!menu.length) return { skipped: 'nothing to offer' };
  const subject = trip.package === 'private' ? 'A few last touches for your stay' : `Your Durango trip, handled`;
  await sendEmail({ to: trip.guest_email, subject, html: upgradeEmailHtml(trip, home, menu), replyTo: env('OWNER_INBOX') });
  await db.insert('messages', [{ trip_id: trip.id, channel: 'email', direction: 'outbound', subject: 'Upgrade offer', body: `Sent: ${menu.map((m) => m.key).join(', ')}`, status: 'sent', sent_at: new Date().toISOString() }]);
  return { sent: menu.length };
}
// Daily: every trip booked at least ~20 hours ago, arriving 3 or more days out, that hasn't had the offer yet.
export async function runUpgradeOffers() {
  const cutoff = new Date(Date.now() - 20 * 36e5).toISOString();
  const soon = new Date(Date.now() + 3 * 864e5).toLocaleDateString('en-CA', { timeZone: 'America/Denver' });
  const trips = await db.select('trips', `status=neq.cancelled&created_at=lte.${cutoff}&check_in=gte.${soon}&guest_email=not.is.null&order=created_at.asc&limit=40`);
  let sent = 0;
  for (const trip of trips) {
    if (isGearTrip(trip)) continue; // gear-only guests aren't staying in an Ophir home
    if (OTA(trip)) continue; // Airbnb/Vrbo guests see offers inside the optional app, not in a sales message
    const done = await db.select('messages', `trip_id=eq.${trip.id}&subject=eq.Upgrade%20offer&select=id&limit=1`);
    if (done.length) continue;
    try { const home = trip.home_id ? await db.one('homes', `id=eq.${trip.home_id}`) : null; const r = await sendUpgradeOffer(trip, home); if (r.sent) sent++; }
    catch (e) { console.error('upgrade offer', trip.id, e.message); }
  }
  return sent;
}

// ---------- Post-stay thank-you ----------
// The day after checkout: a thank-you, a review request where they booked, and (for guests who did not book on
// Airbnb, whose rules forbid steering guests off-platform) an invitation to book direct next time at returning-guest pricing.
export async function sendThankYous() {
  const fmtD = (d) => d.toLocaleDateString('en-CA', { timeZone: 'America/Denver' });
  const yesterday = fmtD(new Date(Date.now() - 864e5)), weekAgo = fmtD(new Date(Date.now() - 7 * 864e5));
  const trips = await db.select('trips', `status=neq.cancelled&check_out=gte.${weekAgo}&check_out=lte.${yesterday}&guest_email=not.is.null&home_id=not.is.null&limit=40`);
  let sent = 0;
  for (const trip of trips) {
    if (isGearTrip(trip)) continue;
    const done = await db.select('messages', `trip_id=eq.${trip.id}&subject=eq.Thank%20you&select=id&limit=1`);
    if (done.length) continue;
    try {
      const home = await db.one('homes', `id=eq.${trip.home_id}`).catch(() => null);
      const first = String(trip.guest_name || '').split(/\s+/)[0] || 'there';
      const src = String(trip.source || '').toLowerCase();
      const where = src.includes('airbnb') ? 'on Airbnb' : src.includes('vrbo') ? 'on Vrbo' : '';
      const direct = src.includes('airbnb') ? '' : `<p style="margin:0 0 16px">When you come back, book with us directly at <a href="${SITE}/book-direct" style="color:#B4572B">ophirstays.com/book-direct</a>. Our direct price is always lower than the booking sites for the same home and dates, and as a returning guest you take another 10% off. Just reply to this email with your dates.</p>`;
      const review = where ? `<p style="margin:0 0 16px">If you have two minutes, a review ${where} helps more than you'd think. It's how the next family finds ${esc(home?.name || 'the home')}.</p>`
        : `<p style="margin:0 0 16px">If you have two minutes, just reply and tell us how it went. Good or bad, I read every one.</p>`;
      await sendEmail({ to: trip.guest_email, replyTo: process.env.OWNER_INBOX, subject: `Thank you for staying at ${home?.name || 'our home'}`,
        html: emailShell(`<p style="margin:0 0 16px">Hi ${esc(first)},</p><p style="margin:0 0 16px">Thank you for staying with us at ${esc(home?.name || 'the home')}. I hope Durango treated you well and that you got home safely.</p>${review}${direct}<p style="margin:0">Casey Roberts<br>Ophir Stays · 970-779-8992</p>`) });
      await db.insert('messages', [{ trip_id: trip.id, channel: 'email', direction: 'outbound', subject: 'Thank you', body: where || 'direct', status: 'sent', sent_at: new Date().toISOString() }]);
      sent++;
    } catch (e) { console.error('thank you', trip.id, e.message); }
  }
  return sent;
}

// ---------- Gear-only trips, calendar feed and daily agenda ----------
// A gear-only trip is a guest who isn't staying in an Ophir home but wants ski gear delivered. It lives in "trips"
// with no home and an external_id starting GEAR-, so it shows in admin, the calendar and the agenda, but never gets upgrade offers.
export const isGearTrip = (trip) => String(trip?.external_id || '').startsWith('GEAR-');

// ISO timestamp for a Durango wall-clock time on a date, with the right MST/MDT offset.
export function mtISO(date, hhmm = '09:00') {
  const probe = new Date(`${date}T12:00:00Z`);
  const off = new Intl.DateTimeFormat('en-US', { timeZone: 'America/Denver', timeZoneName: 'shortOffset' }).formatToParts(probe).find((p) => p.type === 'timeZoneName').value; // GMT-6
  const h = parseInt(off.replace('GMT', ''), 10) || -7;
  return `${date}T${hhmm}:00${h < 0 ? '-' : '+'}${String(Math.abs(h)).padStart(2, '0')}:00`;
}

export async function calendarToken() {
  const data = new TextEncoder().encode(`ophir-calendar:${env('ADMIN_PASSWORD')}`);
  const buf = await crypto.subtle.digest('SHA-256', data);
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('').slice(0, 32);
}

// Morning email to Casey: open tasks due today or tomorrow, plus arrivals and departures. Sent by the daily cron.
export async function sendDailyAgenda() {
  const fmtD = (d) => d.toLocaleDateString('en-CA', { timeZone: 'America/Denver' });
  const today = fmtD(new Date()), tomorrow = fmtD(new Date(Date.now() + 864e5));
  const end = mtISO(tomorrow, '23:59');
  const [tasks, arrivals, departures] = await Promise.all([
    db.select('tasks', `status=eq.open&due_at=lte.${encodeURIComponent(end)}&order=due_at.asc&limit=50`),
    db.select('trips', `status=neq.cancelled&check_in=gte.${today}&check_in=lte.${tomorrow}&order=check_in.asc`),
    db.select('trips', `status=neq.cancelled&check_out=gte.${today}&check_out=lte.${tomorrow}&order=check_out.asc`),
  ]);
  if (!tasks.length && !arrivals.length && !departures.length) return { skipped: true };
  const t = (iso) => new Date(iso).toLocaleString('en-US', { timeZone: 'America/Denver', weekday: 'short', hour: 'numeric', minute: '2-digit' });
  const li = (s) => `<li style="margin:0 0 8px">${s}</li>`;
  const sec = (h, items) => items.length ? `<p style="margin:18px 0 6px;font-family:Arial,sans-serif;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:#B4572B">${h}</p><ul style="padding-left:18px;margin:0">${items.join('')}</ul>` : '';
  const html = emailShell(`<p style="margin:0 0 6px">Good morning. Here's what's on for today and tomorrow.</p>`
    + sec('Due', tasks.map((k) => li(`${esc(k.title)} <span style="color:#6F685F">· ${t(k.due_at)}${new Date(k.due_at) < new Date() ? ' · overdue' : ''}</span>`)))
    + sec('Arriving', arrivals.map((x) => li(`${esc(x.guest_name)} <span style="color:#6F685F">· ${x.check_in}${isGearTrip(x) ? ' · gear delivery' : ''}</span>`)))
    + sec('Leaving', departures.map((x) => li(`${esc(x.guest_name)} <span style="color:#6F685F">· ${x.check_out}${isGearTrip(x) ? ' · gear pickup' : ''}</span>`)))
    + `<p style="margin:22px 0 0;font-size:14px"><a href="${SITE}/admin" style="color:#B4572B">Open admin</a></p>`);
  await sendEmail({ to: env('OWNER_INBOX'), subject: `Ophir today: ${tasks.length} due, ${arrivals.length} arriving`, html });
  return { sent: true };
}

// Morning email to the delivery driver (DRIVER_EMAIL env var): today's gear runs in full, tomorrow's as a heads-up.
export async function sendDriverRuns() {
  const to = process.env.DRIVER_EMAIL;
  if (!to) return { skipped: 'no DRIVER_EMAIL' };
  const fmtD = (d) => d.toLocaleDateString('en-CA', { timeZone: 'America/Denver' });
  const today = fmtD(new Date()), tomorrow = fmtD(new Date(Date.now() + 864e5));
  const tasks = await db.select('tasks', `assignee=eq.Driver&status=eq.open&due_at=lte.${encodeURIComponent(mtISO(tomorrow, '23:59'))}&order=due_at.asc&limit=40`);
  if (!tasks.length) return { skipped: 'no runs' };
  const ids = [...new Set(tasks.map((k) => k.trip_id).filter(Boolean))];
  const inList = `(${ids.join(',')})`;
  const [trips, answers, party, charges] = ids.length ? await Promise.all([
    db.select('trips', `id=in.${inList}&select=id,guest_name,guest_phone,status`),
    db.select('trip_answers', `trip_id=in.${inList}&select=trip_id,raw`),
    db.select('party_members', `trip_id=in.${inList}&select=trip_id,name,boot_size,notes`),
    db.select('charges', `trip_id=in.${inList}&status=neq.void&select=trip_id,note`).catch(() => []),
  ]) : [[], [], [], []];
  const by = (arr) => Object.fromEntries(arr.map((x) => [x.trip_id || x.id, x]));
  const T = by(trips), A = by(answers), C = by(charges);
  const sans = 'font-family:Arial,sans-serif';
  const card = (k) => {
    const tr = T[k.trip_id] || {}, g = (A[k.trip_id] || {}).raw?.gear || {};
    if (tr.status === 'cancelled') return '';
    const pickup = /^Pick up/.test(k.title);
    const when = new Date(k.due_at).toLocaleString('en-US', { timeZone: 'America/Denver', weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
    const win = ((C[k.trip_id] || {}).note || '').split('delivery ')[1];
    const ppl = party.filter((p) => p.trip_id === k.trip_id);
    const row = (l, v) => v ? `<tr><td style="${sans};font-size:12px;color:#6F685F;padding:3px 12px 3px 0;vertical-align:top;white-space:nowrap">${l}</td><td style="padding:3px 0;font-size:15px">${v}</td></tr>` : '';
    return `<div style="border:1px solid #E2DACB;padding:14px 16px;margin:0 0 14px">
<p style="margin:0 0 8px;${sans};font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:#B4572B">${pickup ? 'Pickup' : 'Delivery'} · ${esc(when)}</p>
<table role="presentation" cellpadding="0" cellspacing="0" border="0">
${row('Guest', esc(tr.guest_name || ''))}
${row('Phone', tr.guest_phone ? `<a href="tel:${esc(tr.guest_phone)}" style="color:#B4572B">${esc(tr.guest_phone)}</a>` : '')}
${row('Address', g.address ? `<a href="https://maps.apple.com/?q=${encodeURIComponent(g.address)}" style="color:#B4572B">${esc(g.address)}</a>` : '')}
${row('Window', !pickup && win ? esc(win) : '')}
${row('Handoff', g.dropoff === 'leave' ? 'Leave in garage or locked space. Code in notes.' : 'Text the guest 30 minutes out and hand off at the door.')}
${row('Notes', g.notes ? esc(g.notes) : '')}
${row(pickup ? 'Collect' : 'Gear', ppl.length ? ppl.map((p) => `${esc(p.name)}: ${esc(String(p.notes || '').split(' · ')[0])}${p.boot_size ? `, boot ${esc(p.boot_size)}` : ''}`).join('<br>') : '')}
</table>
${pickup ? `<p style="margin:10px 0 0;font-size:14px">Count every piece against the list before you leave, then return it all to the shop.</p>` : `<p style="margin:10px 0 0;font-size:14px">Check every piece against the list at the shop before you drive.</p>`}
</div>`;
  };
  const todays = tasks.filter((k) => fmtD(new Date(k.due_at)) <= today).map(card).filter(Boolean);
  const next = tasks.filter((k) => fmtD(new Date(k.due_at)) > today).map(card).filter(Boolean);
  if (!todays.length && !next.length) return { skipped: 'no runs' };
  const h = (x) => `<p style="margin:22px 0 10px;${sans};font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:#2A2826">${x}</p>`;
  const html = emailShell(`<p style="margin:0 0 6px">Good morning. Here are your Ophir gear runs.</p>`
    + (todays.length ? h('Today') + todays.join('') : `<p style="margin:12px 0 0">Nothing today.</p>`)
    + (next.length ? h('Tomorrow') + next.join('') : '')
    + `<p style="margin:18px 0 0;font-size:14px">Anything off, call or text Casey at 970-779-8992.</p>`);
  await sendEmail({ to, subject: `Ophir gear runs: ${todays.length} today${next.length ? `, ${next.length} tomorrow` : ''}`, html });
  return { sent: todays.length + next.length };
}

// ---------- Arrival details: door code, Wi-Fi and arrival notes the day before check-in ----------
// Sent to the guest's email on file. For Airbnb and Vrbo that is the platform's relay address, so it arrives in their
// platform messages and the app stays optional (Airbnb: nothing needed to get in may depend on a separate app).
export async function runArrivalDetails() {
  const tomorrow = new Date(Date.now() + 864e5).toLocaleDateString('en-CA', { timeZone: 'America/Denver' });
  const trips = await db.select('trips', `status=neq.cancelled&check_in=eq.${tomorrow}&guest_email=not.is.null&home_id=not.is.null&limit=40`);
  let sent = 0;
  for (const trip of trips) {
    if (isGearTrip(trip)) continue;
    const done = await db.select('messages', `trip_id=eq.${trip.id}&subject=eq.Arrival%20details&select=id&limit=1`);
    if (done.length) continue;
    const home = await db.one('homes', `id=eq.${trip.home_id}`).catch(() => null);
    if (!home || !home.door_code) { console.error('arrival details: no door code', trip.id); continue; }
    const m = home.manual || {};
    const rows = [['Address', home.address], ['Door code', home.door_code], ['Wi-Fi', home.wifi_name ? `${home.wifi_name}${home.wifi_password ? ` · password ${home.wifi_password}` : ''}` : ''], ['Getting there', m.arrival], ['Checkout', m.checkout]].filter(([, v]) => v);
    const body = `<p style="margin:0 0 16px">Hi ${esc(firstName(trip.guest_name))},</p><p style="margin:0 0 16px">Everything you need to get into ${esc(home.name || 'the house')} tomorrow.</p>`
      + `<table style="font-size:15px;border-collapse:collapse;margin:0 0 18px">${rows.map(([k, v]) => `<tr><td style="padding:6px 14px 6px 0;color:#6F685F;vertical-align:top;white-space:nowrap">${k}</td><td style="padding:6px 0">${esc(v).replace(/\n/g, '<br>')}</td></tr>`).join('')}</table>`
      + `<p style="margin:0 0 16px">If anything isn't right when you get there, reply here and I'll take care of it.</p><p style="margin:0">Casey<br>Ophir Stays</p>`;
    try {
      await sendEmail({ to: trip.guest_email, subject: `Arriving tomorrow: ${home.name || 'your stay'}`, html: emailShell(body), replyTo: env('OWNER_INBOX') });
      await db.insert('messages', [{ trip_id: trip.id, channel: 'email', direction: 'outbound', subject: 'Arrival details', body: `Door code, Wi-Fi and arrival notes sent to ${trip.guest_email}.`, status: 'sent', sent_at: new Date().toISOString() }]);
      sent++;
    } catch (e) { console.error('arrival details', trip.id, e.message); }
  }
  return sent;
}
