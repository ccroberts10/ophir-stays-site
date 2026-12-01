// Private calendar feed for Casey: every trip and every open task, with alerts. Subscribe once in Apple or Google Calendar.
// GET /api/calendar?k=<token>. The token comes from the admin page and changes if ADMIN_PASSWORD changes.
import { db, calendarToken, isGearTrip, SITE } from './_lib.js';

const pad = (n) => String(n).padStart(2, '0');
const utc = (d) => { const x = new Date(d); return `${x.getUTCFullYear()}${pad(x.getUTCMonth() + 1)}${pad(x.getUTCDate())}T${pad(x.getUTCHours())}${pad(x.getUTCMinutes())}00Z`; };
const day = (s) => String(s).replace(/-/g, '');
const txt = (s) => String(s ?? '').replace(/\\/g, '\\\\').replace(/\n/g, '\\n').replace(/([,;])/g, '\\$1');
const fold = (line) => { const out = []; let s = line; while (s.length > 74) { out.push(s.slice(0, 74)); s = ' ' + s.slice(74); } out.push(s); return out.join('\r\n'); };
const alarm = (trigger, what) => ['BEGIN:VALARM', 'ACTION:DISPLAY', `DESCRIPTION:${txt(what)}`, `TRIGGER:${trigger}`, 'END:VALARM'];

export default async function handler(req, res) {
  if (String(req.query.k || '') !== await calendarToken()) { res.status(404).send('Not found'); return; }
  try {
    const since = new Date(Date.now() - 30 * 864e5).toLocaleDateString('en-CA', { timeZone: 'America/Denver' });
    const [trips, tasks, homes] = await Promise.all([
      db.select('trips', `status=neq.cancelled&check_out=gte.${since}&order=check_in.asc&limit=500`),
      db.select('tasks', `status=eq.open&due_at=not.is.null&order=due_at.asc&limit=500`),
      db.select('homes', 'select=id,name'),
    ]);
    const homeName = Object.fromEntries(homes.map((h) => [h.id, h.name]));
    const tripById = Object.fromEntries(trips.map((t) => [t.id, t]));
    const now = utc(Date.now());
    const L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Ophir Stays//Admin//EN', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH', 'X-WR-CALNAME:Ophir Stays', 'X-WR-TIMEZONE:America/Denver', 'REFRESH-INTERVAL;VALUE=DURATION:PT1H', 'X-PUBLISHED-TTL:PT1H'];
    for (const t of trips) {
      const what = isGearTrip(t) ? 'Gear delivery' : (homeName[t.home_id] || 'Stay');
      const party = (t.adults || 0) + (t.children || 0);
      L.push('BEGIN:VEVENT', `UID:trip-${t.id}@ophirstays.com`, `DTSTAMP:${now}`, `DTSTART;VALUE=DATE:${day(t.check_in)}`, `DTEND;VALUE=DATE:${day(t.check_out)}`,
        `SUMMARY:${txt(`${t.guest_name} · ${what}`)}`,
        `DESCRIPTION:${txt(`${party} guests · ${t.package} · ${t.status}${t.guest_phone ? `\nPhone: ${t.guest_phone}` : ''}${t.guest_email ? `\nEmail: ${t.guest_email}` : ''}\n${SITE}/admin`)}`,
        'TRANSP:TRANSPARENT', 'END:VEVENT');
    }
    for (const k of tasks) {
      const t = tripById[k.trip_id];
      const start = new Date(k.due_at), end = new Date(start.getTime() + 30 * 6e4);
      L.push('BEGIN:VEVENT', `UID:task-${k.id}@ophirstays.com`, `DTSTAMP:${now}`, `DTSTART:${utc(start)}`, `DTEND:${utc(end)}`,
        `SUMMARY:${txt(k.title)}`, `DESCRIPTION:${txt(`${k.assignee || 'Casey'}${t ? ` · ${t.guest_name}` : ''}\n${SITE}/admin`)}`,
        ...alarm('-PT1H', k.title), ...alarm('-P1D', `Tomorrow: ${k.title}`), 'END:VEVENT');
    }
    L.push('END:VCALENDAR');
    res.setHeader('Content-Type', 'text/calendar; charset=utf-8');
    res.setHeader('Cache-Control', 'no-store');
    res.status(200).send(L.map(fold).join('\r\n'));
  } catch (e) {
    console.error('calendar', e);
    res.status(500).send('Calendar unavailable');
  }
}
