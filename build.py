"""Builds the static pages from shared partials. Run: python3 build.py
Photos live in assets/photos/. Replace any placeholder by saving your photo over it with the same file name."""
import os

SUMMIT_PATH = 'M200 88 C213 140 225 198 248 246 C260 270 284 284 312 276 C292 300 250 304 226 290 C213 282 205 268 200 250 C195 268 187 282 174 290 C150 304 108 300 88 276 C116 284 140 270 152 246 C175 198 187 140 200 88 Z'
SEAL_FONT = "'Holtwood One SC',Georgia,serif"

DEFS = f'''<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<symbol id="seal" viewBox="0 0 400 400">
  <path id="arcTop" d="M64 200 A136 136 0 0 1 336 200" fill="none"/>
  <path id="arcBot" d="M42 200 A158 158 0 0 0 358 200" fill="none"/>
  <circle cx="200" cy="200" r="182" fill="none" stroke="#2A2826" stroke-width="2"/>
  <circle cx="200" cy="200" r="118" fill="#B4572B"/>
  <text font-family="{SEAL_FONT}" font-size="14" letter-spacing="2" fill="#2A2826"><textPath href="#arcTop" startOffset="50%" text-anchor="middle">DURANGO · COLORADO</textPath></text>
  <text font-family="{SEAL_FONT}" font-size="14" letter-spacing="2" fill="#2A2826"><textPath href="#arcBot" startOffset="50%" text-anchor="middle">SAN JUAN MOUNTAINS</textPath></text>
  <path d="M38 192 H50 L45 200 L50 208 H38 L43 200 Z" fill="#2A2826" transform="rotate(90 44 200)"/>
  <path d="M350 192 H362 L357 200 L362 208 H350 L355 200 Z" fill="#2A2826" transform="rotate(90 356 200)"/>
  <path d="M186 140 H214 L204 150 L214 160 H186 L196 150 Z" fill="#ECE4D3"/>
  <text x="200" y="214" font-family="{SEAL_FONT}" font-size="30" letter-spacing="1" text-anchor="middle" fill="#ECE4D3">OPHIR</text>
  <path d="M186 240 H214 L204 250 L214 260 H186 L196 250 Z" fill="#ECE4D3"/>
</symbol>
<symbol id="summit" viewBox="40 40 320 320"><circle cx="200" cy="200" r="150" fill="#2A2826"/><path d="{SUMMIT_PATH}" fill="#ECE4D3"/></symbol>
</defs></svg>'''

NAV = [('/', 'Home', 'welcome', 'home'),
       ('/homes', 'The Collection', 'our homes', 'homes'),
       ('/stay', 'Your Stay', 'packages & details', 'stay'),
       ('/basecamp', 'Basecamp', 'bike & ski trips', 'basecamp'),
       ('/owners', 'Owners', 'apply & estimate', 'owners'),
       ('/residence', 'Residence', 'home care', 'residence'),
       ('/journal', 'Journal', 'stories & guides', 'journal'),
       ('/about', 'About', 'who we are', 'about')]

import json as _json, re as _re, html as _html, hashlib as _hashlib, datetime as _dt
SITE = 'https://ophirstays.com'
ORG_ID, PERSON_ID, WEBSITE_ID = SITE + '/#org', SITE + '/#casey', SITE + '/#website'
PHONE = '+1-970-779-8992'
# Profiles that are also Ophir Stays. They tie this site to those profiles for Google and AI engines. Add the Google Business Profile URL.
SAME_AS = ['https://www.instagram.com/ophirstays']
ORG = {"@type": ["ProfessionalService", "LodgingBusiness"], "@id": ORG_ID, "name": "Ophir Stays",
  "description": "Locally owned vacation rental management and trip planning for a private collection of no more than 25 homes in Durango, Colorado.",
  "slogan": "Durango homes, run by someone who lives here.",
  "url": SITE, "logo": SITE + "/assets/email-mark.png", "image": SITE + "/assets/og.jpg",
  "email": "casey@ophirstays.com", "telephone": PHONE, "foundingDate": "2026", "founder": {"@id": PERSON_ID},
  "address": {"@type": "PostalAddress", "addressLocality": "Durango", "addressRegion": "CO", "postalCode": "81301", "addressCountry": "US"},
  "geo": {"@type": "GeoCoordinates", "latitude": 37.2753, "longitude": -107.8801},
  "areaServed": [{"@type": "City", "name": "Durango, Colorado"}, {"@type": "Place", "name": "Animas Valley, Colorado"}, {"@type": "Place", "name": "Hermosa, Colorado"}, {"@type": "Place", "name": "Purgatory, Colorado"}, {"@type": "Place", "name": "Cascade Village, Colorado"}, {"@type": "Place", "name": "Vallecito Lake, Colorado"}, {"@type": "AdministrativeArea", "name": "La Plata County, Colorado"}],
  "knowsAbout": ["vacation rental management", "short-term rental management", "Durango short-term rental rules", "Durango trip planning", "mountain biking in Durango", "skiing at Purgatory Resort"]}
if SAME_AS: ORG["sameAs"] = SAME_AS
def _offer(name, desc, url, price=None):
    o = {"@type": "Offer", "url": SITE + url, "itemOffered": {"@type": "Service", "name": name, "description": desc, "provider": {"@id": ORG_ID}}}
    if price is not None: o.update({"price": str(price), "priceCurrency": "USD"})
    return o
OFFERS = {"@type": "OfferCatalog", "name": "Ophir Stays services", "itemListElement": [
  _offer("Durango vacation rental management", "Full-service management for no more than 25 homes: pricing, guests, cleaning, photography, a local host for every guest and a monthly owner report. 22% founding rate for the first ten homes, 25% after, with a first-year take-home guarantee and thirty days' notice to leave.", "/owners"),
  _offer("Free vacation rental earnings estimate", "A three-page report within 24 hours: expected rent month by month, what the owner keeps after every cost, and comparable homes.", "/estimate", 0),
  _offer("The Arranged Stay", "Trip planning for a stay of up to six guests: gear sized and waiting, lift tickets, guides and dinner reservations booked.", "/stay", 395),
  _offer("The Private Stay", "A dedicated host for a stay of up to five nights: groceries stocked, arrival setup, chef, massage and transfers booked.", "/stay", 1950),
  _offer("Basecamp", "For bike and ski trips in a Basecamp Ready home: every day routed, shuttles booked, fuel stocked and spares on the shelf, for up to four riders. Shipped bikes built and waiting are $150 per bike.", "/basecamp", 595)]}
PERSON = {"@type": "Person", "@id": PERSON_ID, "name": "Casey Roberts", "jobTitle": "Founder", "url": SITE + "/about", "worksFor": {"@id": ORG_ID},
  "homeLocation": {"@type": "City", "name": "Durango, Colorado"}, "alumniOf": {"@type": "CollegeOrUniversity", "name": "Fort Lewis College"},
  "knowsAbout": ["Durango, Colorado", "vacation rental management", "mountain biking in the San Juan Mountains", "skiing at Purgatory Resort"]}
WEBSITE = {"@type": "WebSite", "@id": WEBSITE_ID, "url": SITE, "name": "Ophir Stays", "publisher": {"@id": ORG_ID}, "inLanguage": "en-US"}
PAGE_TYPE = {'/about': 'AboutPage', '/journal': 'CollectionPage', '/trails': 'CollectionPage', '/homes': 'CollectionPage', '/estimate': 'ContactPage'}

def site_ld(title, desc, path):
    """Every page carries the same business, founder and website nodes, so search and AI engines read one entity."""
    org = dict(ORG, hasOfferCatalog=OFFERS) if path == '/' else ORG
    wp = {"@type": PAGE_TYPE.get(path, 'WebPage'), "@id": SITE + path + '#webpage', "url": SITE + path, "name": _html.unescape(title), "description": _html.unescape(desc), "isPartOf": {"@id": WEBSITE_ID}, "about": {"@id": ORG_ID}, "inLanguage": "en-US"}
    if path == '/about': wp["mainEntity"] = {"@id": PERSON_ID}
    return '<script type="application/ld+json">' + _json.dumps({"@context": "https://schema.org", "@graph": [org, PERSON, WEBSITE, wp]}) + '</script>\n'

def _link_entities(html):
    """Point every mention of the business or founder in page-level schema at the shared nodes."""
    kinds = {'Organization', 'LocalBusiness', 'ProfessionalService', 'LodgingBusiness'}
    def fix(n):
        if isinstance(n, dict):
            t = n.get('@type'); ts = set(t if isinstance(t, list) else [t])
            if '@id' not in n:
                if 'Person' in ts and n.get('name') == 'Casey Roberts': n['@id'] = PERSON_ID
                elif n.get('name') == 'Ophir Stays' and ts & kinds: n['@id'] = ORG_ID
            for v in n.values(): fix(v)
        elif isinstance(n, list):
            for v in n: fix(v)
    def sub(m):
        d = _json.loads(m.group(1)); fix(d)
        return '<script type="application/ld+json">' + _json.dumps(d) + '</script>'
    return _re.sub(r'<script type="application/ld\+json">(.*?)</script>', sub, html, flags=_re.S)

def _plain(x):
    x = _re.sub(r'\s*<a [^>]*>[^<]*</a>\.\s*$', '', x)  # a closing "read more" link is for the page, not the answer
    return _html.unescape(_re.sub('<[^>]+>', '', x)).strip()
def faq_html(faq): return ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)
def faq_ld(faq): return {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": _plain(q), "acceptedAnswer": {"@type": "Answer", "text": _plain(a)}} for q, a in faq]}
def fit_title(t):
    """Keep search titles from being cut off: drop the brand suffix when a title runs long."""
    for suf in (' · The Journal', ' · Ophir Stays'):
        if len(_html.unescape(t)) > 65: t = t.replace(suf, '')
    return t

POST_LD = {p: '<script type="application/ld+json">' + _json.dumps({'@context':'https://schema.org','@type':'BlogPosting','headline':h,'image':f'https://ophirstays.com/assets/photos/{img}.jpg','datePublished':'2026-10-15','dateModified':'2026-10-17','author':{'@type':'Person','name':'Casey Roberts','url':'https://ophirstays.com/about'},'publisher':{'@type':'Organization','name':'Ophir Stays','logo':{'@type':'ImageObject','url':'https://ophirstays.com/assets/email-mark.png'}},'mainEntityOfPage':'https://ophirstays.com'+p}) + '</script>' for p,(h,img) in {'/journal/durango-rides': ('Five rides that show you Durango', 'rides'), '/journal/durango-home-earnings': ('What a Durango vacation home earns, and what decides it', 'journal-3'), '/journal/where-to-eat-durango': ('Where to eat in Durango, from a local', 'hero-coffee'), '/journal/durango-short-term-rental-rules': ('Can you rent your Durango home short-term? The rules, city and county', 'ophir')}.items()}

TRAIL_LD = '<script type="application/ld+json">' + _json.dumps({'@context': 'https://schema.org', '@graph': [{'@type': 'Map', '@id': 'https://ophirstays.com/trail-map#map', 'name': 'Ride Durango: Durango mountain bike trail map', 'mapType': 'https://schema.org/VenueMap', 'url': 'https://ophirstays.com/trail-map', 'image': 'https://ophirstays.com/assets/ophir-durango-trail-map.jpg', 'description': 'Free printable map of the mountain bike trail systems around Durango, Colorado, with trailheads, summits and contours.', 'about': {'@type': 'Place', 'name': 'Durango, Colorado', 'geo': {'@type': 'GeoCoordinates', 'latitude': 37.2753, 'longitude': -107.8801}}, 'spatialCoverage': {'@type': 'Place', 'name': 'Durango, Colorado'}, 'author': {'@type': 'Person', 'name': 'Casey Roberts', 'url': 'https://ophirstays.com/about'}, 'publisher': {'@type': 'Organization', 'name': 'Ophir Stays', 'url': 'https://ophirstays.com'}, 'datePublished': '2026-10-17', 'isAccessibleForFree': True, 'encoding': [{'@type': 'MediaObject', 'contentUrl': 'https://ophirstays.com/assets/ophir-durango-trail-map.pdf', 'encodingFormat': 'application/pdf'}, {'@type': 'MediaObject', 'contentUrl': 'https://ophirstays.com/assets/ophir-durango-trail-map.jpg', 'encodingFormat': 'image/jpeg'}]}, {'@type': 'ImageObject', 'contentUrl': 'https://ophirstays.com/assets/ophir-durango-trail-map.jpg', 'name': 'Durango mountain bike trail map', 'creator': {'@type': 'Organization', 'name': 'Ophir Stays'}, 'creditText': 'Ophir Stays. Trail data © OpenStreetMap contributors.', 'copyrightNotice': 'Ophir Stays', 'acquireLicensePage': 'https://ophirstays.com/trail-map#license', 'license': 'https://ophirstays.com/trail-map#license'}, {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Ophir Stays', 'item': 'https://ophirstays.com/'}, {'@type': 'ListItem', 'position': 2, 'name': 'Journal', 'item': 'https://ophirstays.com/journal'}, {'@type': 'ListItem', 'position': 3, 'name': 'Durango trail map', 'item': 'https://ophirstays.com/trail-map'}]}]}) + '</script>'

ROUTES = _json.load(open('data/routes.json'))
RBY = {r['slug']: r for r in ROUTES}
def profile_line(r, w=600, h=130):
    p = r['profile']; n = len(p)
    sm = [sum(p[max(0, i-2):i+3]) / len(p[max(0, i-2):i+3]) for i in range(n)]
    lo, hi = min(sm), max(sm); rng = max(hi - lo, 1)
    band = h * min(1.0, max(0.38, rng / 1500))
    X = lambda i: 4 + (w - 8) * i / (n - 1)
    Y = lambda e: h - 6 - band * (e - lo) / rng
    return 'M' + 'L'.join(f'{X(i):.1f} {Y(e):.1f}' for i, e in enumerate(sm))

def ptile(r, big=False, link=True):
    tag = 'a' if link else 'div'
    href = f' href="/trails/{r["slug"]}"' if link else ''
    w, h = (1000, 170) if big else (600, 130)
    return (f'<{tag} class="ptile{" ptile-big" if big else ""}"{href}>'
            f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true"><path d="{profile_line(r, w, h)}" fill="none" stroke="#ECE4D3" stroke-width="{3 if big else 2.4}" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>'
            f'<div class="pt-head"><b>{r["name"]}</b><span>{r["miles"]} mi</span></div>'
            f'<div class="pt-row"><span>Elevation</span><span>↑ {r["climb"]:,} ft &nbsp;↓ {r["descent"]:,} ft</span></div>'
            f'<div class="pt-row"><span>Difficulty</span><span>{r["difficulty"]}</span></div>'
            f'<div class="pt-row"><span>Area</span><span>{r["area"]}</span></div></{tag}>')


def head(title, desc, path, image='/assets/og.jpg'):
    title = fit_title(title)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://ophirstays.com{path}">
{site_ld(title, desc, path)}{POST_LD.get(path, "")}{TRAIL_LD if path == "/trail-map" else ""}
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="https://ophirstays.com{image}">
<meta property="og:type" content="{"article" if path.startswith("/journal/") else "website"}">
<meta property="og:url" content="https://ophirstays.com{path}">
<meta property="og:site_name" content="Ophir Stays">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#FFFFFF">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;1,500&family=Holtwood+One+SC&family=Jost:wght@400;500;600&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/styles.css">
<script>window.va=window.va||function(){{(window.vaq=window.vaq||[]).push(arguments)}};</script>
<script defer src="/_vercel/insights/script.js"></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{DEFS}'''

def masthead(current):
    items = ''.join(
        f'<li><a href="{h}"{" aria-current=\"page\"" if k == current else ""}><b>{t}</b></a></li>'
        for h, t, s, k in NAV)
    return f'''<header class="masthead">
  <div class="wrap mh">
    <a class="logo" href="/" aria-label="Ophir Stays, home">
      <svg aria-hidden="true"><use href="#summit"/></svg>
      <span class="word">OPHIR</span>
      <span class="sub">STAYS</span>
    </a>
    <button class="menu-btn" aria-expanded="false" aria-controls="navlist">MENU</button>
    <nav class="mainnav" aria-label="Main"><ul id="navlist">{items}</ul></nav>
  </div>
</header>'''

FOOT = '''<footer class="site-foot">
  <div class="wrap">
    <svg role="img" aria-label="Ophir Stays seal"><use href="#seal"/></svg>
    <p style="margin:0;color:var(--muted)">A private collection of mountain homes in Durango, Colorado. Locally owned.</p>
    <form class="nl" id="nl-form" novalidate>
      <p class="nl-title">Durango, four times a year.</p>
      <p class="nl-sub">A short note each season: what's running, what's open, one great dinner. For owners, a quarterly letter from Casey.</p>
      <div class="nl-row">
        <label class="sr" for="nl-email">Email</label><input id="nl-email" name="email" type="email" autocomplete="email" placeholder="Your email" required>
        <label class="sr" for="nl-list">I am</label><select id="nl-list" name="list"><option value="guest">A traveler</option><option value="owner">A homeowner</option></select>
        <button class="btn" type="submit">Subscribe</button>
      </div>
      <div class="hp" aria-hidden="true"><input name="website" tabindex="-1" autocomplete="off"></div>
      <p class="nl-status" role="status" aria-live="polite"></p>
    </form>
    <nav class="foot-links" aria-label="Footer"><a href="/stay">Your Stay</a><a href="/book-direct">Book Direct</a><a href="/groups">Groups</a><a href="/weddings">Weddings</a><a href="/basecamp">Basecamp</a><a href="/owners">Owners</a><a href="/buying">Buying a Rental</a><a href="/residence">Residence</a><a href="/durango-home-watch">Home Watch</a><a href="/concierge">Concierge</a><a href="/journal">Journal</a><a href="/trails">Bike Routes</a><a href="/trail-map">Trail Map</a><a href="/about">About</a><a href="mailto:casey@ophirstays.com">casey@ophirstays.com</a><a href="https://www.instagram.com/ophirstays" rel="me noopener">Instagram</a></nav>
    <div class="foot-base"><span>© 2026 Ophir Stays</span><span>Durango, Colorado · <a href="tel:+19707798992">970-779-8992</a></span><span>First homes open this winter</span></div>
  </div>
</footer>
<script>
(function(){var b=document.querySelector('.menu-btn'),l=document.getElementById('navlist');b.addEventListener('click',function(){var o=l.classList.toggle('open');b.setAttribute('aria-expanded',o)});
var io='IntersectionObserver' in window?new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{threshold:.1}):null;
document.querySelectorAll('.reveal').forEach(function(el){io?io.observe(el):el.classList.add('in')});})();
(function(){var f=document.getElementById('nl-form');if(!f)return;var st=f.querySelector('.nl-status');
f.addEventListener('submit',async function(e){e.preventDefault();
if(!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(f.email.value)){st.textContent='Please check your email address.';return}
var b=f.querySelector('button');b.disabled=true;
try{var r=await fetch('/api/subscribe',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.assign(Object.fromEntries(new FormData(f)),{el:Math.round(performance.now())}))});if(!r.ok)throw 0;
st.textContent='Thank you. The next note arrives with the season.';f.email.value='';}catch(_){st.textContent='Something went wrong. Please email hello@ophirstays.com.';}
b.disabled=false;});})();
</script>'''

# Email list band added to content pages, so every page that draws search traffic can collect an email.
OWNER_SU_PATHS = ('/journal/switch-rental-managers-durango', '/journal/durango-short-term-rental-rules', '/journal/la-plata-county-short-term-rental-permit', '/journal/durango-home-earnings', '/areas/')
GUEST_SU_PATHS = ('/book-direct', '/groups', '/weddings', '/vallecito-lake-cabin-rentals', '/durango-fall-and-spring', '/durango-spring-mountain-biking', '/trail', '/journal/where-to-eat-durango', '/journal/durango-rides', '/stay', '/basecamp', '/homes', '/journal')
def su_band(path):
    if 'class="su' in path or path.startswith('/journal/durango-second-home-winter-checklist'): return ''
    owner = path.startswith(OWNER_SU_PATHS)
    if not owner and not path.startswith(GUEST_SU_PATHS): return ''
    if owner:
        eb, h, p_, btn, lst, src = 'For owners', "Seven things to check on your manager's statement", 'A one-page checklist from a local manager. Free, and useful even if you never call us.', 'Send me the checklist', 'owner', 'checklist'
    else:
        eb, h, p_, btn, lst, src = 'Coming to Durango?', 'Get first pick of dates in 2027.', 'Our homes open to guests in 2027. Join the list and hear first, plus a local\'s notes on where to ride, ski and eat. A few emails a year.', 'Join the list', 'guest', 'guest-2027'
    fid = 'su-' + lst
    return f'''
  <section class="tint su-band"><div class="wrap narrow"><form class="su" data-list="{lst}" data-source="{src}:{path}" novalidate>
    <p class="eyebrow">{eb}</p><h2 class="display" style="font-size:clamp(28px,3.4vw,40px)">{h}</h2><p>{p_}</p>
    <div class="nl-row"><label class="sr" for="{fid}">Email</label><input id="{fid}" name="email" type="email" autocomplete="email" placeholder="Your email" required><button class="btn btn-rust" type="submit">{btn}</button></div>
    <div class="hp" aria-hidden="true"><input name="website" tabindex="-1" autocomplete="off"></div><p class="nl-status" role="status" aria-live="polite"></p></form></div></section>'''

def page(title, desc, path, current, body, extra_js='', image='/assets/og.jpg'):
    band = '' if 'class="su' in body else su_band(path)
    if band and "fetch('/api/subscribe'" not in extra_js: extra_js += SIGNUP_JS
    return _link_entities(head(title, desc, path, image) + masthead(current) + '\n<main id="main">\n' + body + band + '\n</main>\n' + FOOT + extra_js + '\n</body>\n</html>\n')

def lib_card(name, alt):
    return f'<div class="ph"><img src="/assets/photos/library/{name}.jpg" alt="{alt}" loading="lazy"></div>'

def photo(name, alt, cls='photo'):
    return f'<div class="{cls}"><img src="/assets/photos/{name}.jpg" alt="{alt}" loading="lazy"></div>'


# ---------------- THE COLLECTION (homes) ----------------
# Add a home: copy a block, set sample=False, and save 5 photos as assets/photos/homes/<slug>-1.jpg ... -5.jpg
# (1 = hero exterior or view, 2 = great room, 3 = kitchen, 4 = primary bedroom, 5 = hot tub / deck / view).
# SHOW_SAMPLES must be False before launch so no sample home is ever published.
SHOW_SAMPLES = False
BASECAMP_ON = False  # flip to True (with BASECAMP_ON=1 in Vercel) to show Basecamp Ready badges; mark homes with 'basecamp': True
HOMES = [
    dict(slug='sample-cliff-house', sample=True, name='The Cliff House', area='Glacier Club', beds=5, baths=5.5, sleeps=12,
         line='Stone, glass and a fairway view, twenty minutes from town.',
         features=['Hot tub on a deck facing the cliffs', 'Wood-burning stone fireplace', 'Gear room with boot dryers and bike storage',
                   'Chef\'s kitchen with a six-burner range', 'Golf cart for the course'],
         trip='Tee times held, a morning ride in Haflin Canyon, dinner on Main Avenue with the first round on the house.'),
]
LIVE_HOMES = [h for h in HOMES if SHOW_SAMPLES or not h['sample']]

def hphoto(slug, n, alt, cls='photo'):
    return f'<div class="{cls}"><img src="/assets/photos/homes/{slug}-{n}.jpg" alt="{alt}" loading="lazy"></div>'

def home_card(h):
    tag = '<span class="sample-tag" style="margin:14px 0 0">SAMPLE</span>' if h['sample'] else ''
    return f'''<a class="card reveal" href="/homes/{h['slug']}">{hphoto(h['slug'], 1, h['name'] + ', ' + h['area'], 'ph')}{tag}
        <p class="post-meta">{h['area']} · {h['beds']} bedrooms · sleeps {h['sleeps']}</p><h3><span class="ital">{h['name']}</span></h3><p>{h['line']}</p></a>'''

FOUNDING = '''<div class="band two reveal">
        <div><p class="eyebrow">Founding homes</p><h2 class="display">The first homes join the Collection in 2027.</h2>
        <p>Twenty-five places, chosen one at a time. Own a home in Durango that meets the standard?</p></div>
        <a class="btn btn-rust" href="/owners#estimate">Apply</a></div>'''

def collection_grid():
    return f'<div class="grid3">{"".join(home_card(h) for h in LIVE_HOMES)}</div>' if LIVE_HOMES else FOUNDING

# ---------------- HOME ----------------
# PHOTOS TO REPLACE (flagged Nov 2026):
#   hero-ski.jpg  - hazy, flat snow shot. Replace with a crisp bluebird Purgatory or backcountry photo, landscape, 2400px+.
#   hero-golf.jpg, golf.jpg - weak golf shots. Replace before golf goes back on any page.
# The homepage hero uses library/engineer-climb.jpg until a sharp winter photo is in.
HERO_IMG = '/assets/photos/hero-spa.jpg'
HERO_IMG_WIDE = HERO_IMG
HERO_ALT = 'Steam rising from a cedar hot tub on a deck above a forested Durango valley at sunrise'

EXPS = [('ski', 'Ski Purgatory', '/purgatory-vacation-rentals', 'Twenty-five miles up the valley. Where to stay for a Purgatory ski trip, and when to book.'),
        ('bike', 'Ride from town', '/trails', 'Ten mountain bike routes, easy to advanced, each with a map, elevation profile and free GPX.'),
        ('coffee', 'Eat on Main', '/journal/where-to-eat-durango', 'Where we actually eat in Durango, from coffee to a late table downtown.')]
exps = ''.join(f'''<a class="card reveal" href="{u}">
        {photo(n, t + ' in Durango', 'ph')}
        <h3><span class="ital">{t}</span></h3><p>{d}</p><span class="link">Read more</span></a>''' for n, t, u, d in EXPS)

CHECKLIST = [('What the fee is charged on.', 'Nightly rent only, or cleaning and other guest fees too?'),
             ('Cleaning.', 'What the guest pays, what the cleaner is paid, and who keeps the difference.'),
             ('Maintenance.', 'Any markup on repairs, and any call-out fee for small jobs.'),
             ('Pass-through charges.', 'Linens, supplies, card processing and booking-site fees: which ones land on you?'),
             ('Your calendar.', 'Nights rented, nights you used, and nights that were blocked without a reason.'),
             ('Event pricing.', 'Compare the rate on Snowdown or Iron Horse weekend with an ordinary weekend. If they match, money was left behind.'),
             ('Your contract.', 'The notice period, any exit fee, and who owns the listing and its reviews if you leave.')]

HOME_FAQ = [
  ('What is Ophir Stays?', 'Ophir Stays is a locally owned vacation rental management company in Durango, Colorado, founded by Casey Roberts, who has lived here since 2003. It manages a private collection capped at twenty-five homes and plans each guest\'s trip. <a href="/about">About Ophir</a>.'),
  ('How much does Ophir Stays charge to manage a Durango vacation rental?', 'The management fee is 22% for the first ten founding homes, locked for as long as the owner stays, and 25% after that. It is charged on rent after the booking sites\' commissions, which guests pay, so owners keep 78% at the founding rate. It covers pricing, guests, cleaning, photography, a local host for every guest and a monthly report. It costs $0 to join, and either side can leave with thirty days\' notice. <a href="/owners">See what owners get</a>.'),
  ('What is the first-year guarantee?', 'If an owner takes home less in the first twelve months with Ophir than in the twelve months before, Ophir refunds the difference, up to the full management fee it earned that year. Homes need at least twelve months of rental history to qualify. <a href="/owners#guarantee">How the guarantee works</a>.'),
  ('Where does Ophir Stays manage homes?', 'In Durango, the <a href="/areas/animas-valley">Animas Valley</a>, <a href="/areas/hermosa">Hermosa</a> and the <a href="/areas/purgatory">Purgatory</a> area, including <a href="/areas/cascade">Cascade Village</a>, wherever nightly rentals are allowed. Every home is within 45 minutes of town or Purgatory.'),
  ('How is Ophir different from a large vacation rental manager?', 'Ophir is one local manager with no more than twenty-five homes. Owners and guests text Casey directly from 7am to 10pm, repairs are billed at cost with no markup, there is no long contract, and every guest stay comes with trip planning.'),
  ('What could my Durango home earn as a vacation rental?', 'Ask for a free estimate. Within 24 hours you get a three-page report with expected rent month by month, what you keep after every cost, and comparable homes. Casey checks every number himself. <a href="/estimate">Request an estimate</a>, or read <a href="/journal/durango-home-earnings">what a Durango vacation home earns</a>.'),
  ('Can I book a stay with Ophir Stays?', 'Our first homes open this winter. Join the guest list below for first pick of dates, or see <a href="/stay">how a stay works</a> and <a href="/basecamp">Ophir Basecamp</a> for bike and ski trips.')]
POST_LD['/'] = '<script type="application/ld+json">' + _json.dumps({"@context": "https://schema.org", **faq_ld(HOME_FAQ)}) + '</script>'

# ---------------- YOUR STAY (packages) ----------------
# One ladder, four rungs, same order everywhere. Every name appears with its plain line.
MONEY = "The package fee pays for our planning and hosting. Rentals, guides, tickets and groceries are billed at the shop's price, with no markup."
PER_STAY = 'One fee per booking, for your whole group.'
CANCEL = 'Upgrade any time before you arrive. Cancel a package up to 14 days before arrival for a full refund.'
LADDER = [
  dict(key='stay', name='The Stay', line='The home, ready, with a local host on text.', price='Included', unit='with every booking',
       who='Guests who know Durango and want a great home.'),
  dict(key='arranged', name='The Arranged Stay', line='We plan and book your trip.', price='$395', unit='up to 6 guests · $595 for 7 to 12',
       who='Families and friends who want the trip planned.'),
  dict(key='basecamp', name='Basecamp', line='Every day planned, fuel stocked, spares on the shelf. Your own bikes built and waiting, $150 each.', price='$595', unit='up to 4 riders · +$100 each after, up to 12',
       who='Groups coming to ride or ski hard. In Basecamp Ready homes, from summer 2027.', link=('/basecamp', 'About Basecamp')),
  dict(key='private', name='The Private Stay', line='A host handles everything.', price='$1,950', unit='5 nights · $295 each extra',
       who='Anyone who wants to do nothing but enjoy it.'),
]
def rung_html(r, i, who=True, here=False):
    ln = f'<a class="link rung-more" href="{r["link"][0]}">{r["link"][1]}</a>' if r.get('link') else ''
    if r['key'] == 'stay': ln += '<a class="btn rung-cta" href="/homes">See the homes</a>'
    elif here: ln += f'<button type="button" class="btn btn-rust rung-cta add" data-add="{r["key"]}"><span class="a1">Add to my trip</span><span class="a2">Added</span></button>'
    else: ln += f'<a class="btn btn-rust rung-cta" href="/stay?add={r["key"]}#packages">Add to my trip</a>'
    return f'''<div class="rung reveal{' rung-feature' if r['key']=='arranged' else ''}"><p class="rung-n">{i}</p><h3>{r['name']}</h3><div class="rung-price"><b>{r['price']}</b><span>{r['unit']}</span></div>
        <p class="rung-line">{r['line']}</p>{f'<p class="rung-for"><span>For</span> {r["who"]}</p>' if who else ''}{ln}</div>'''
def ladder_html(who=True, here=False):
    return '<div class="ladder">' + ''.join(rung_html(r, i + 1, who, here) for i, r in enumerate(LADDER)) + '</div>'
HOWTO = [
  ('Pick what you want', 'Tap Add to my trip on a package or anything on the menu. Your trip builds at the bottom of the screen.'),
  ('Send it to us', 'Casey replies within a day with your plan, the partner prices and one link to pay.'),
  ('Arrive', 'Gear in the gear room, tables held, a host on text. Change anything until the day you arrive.'),
]
def howto_html():
    steps = ''.join(f'<li><h3>{h}</h3><p>{t}</p></li>' for h, t in HOWTO)
    return f'''<div class="howto reveal" id="add"><p class="eyebrow center">How it works</p><h2 class="display center">Three steps. No calls required.</h2>
      <ol class="steps steps3">{steps}</ol>
      <p class="howto-note">Already booked? Add anything from the link in your booking email, or text us at <a href="sms:+19707798992">970-779-8992</a>.</p></div>'''
# rows: (label, [stay, arranged, basecamp, private]); a str row is a group heading
LADDER_ROWS = [
  'Every stay',
  ('Home inspected before every arrival', '1111'),
  ('Hotel-grade linens, robes and toiletries, and a welcome kit', '1111'),
  ('Door code and house guide in the app', '1111'),
  ('A local host by text, 7am to 10pm, reply within 30 minutes', '1111'),
  'Trip planning',
  ('A planning call before you arrive', '0111'),
  ('Ski concierge or bike delivery booked (shop fees and rental extra)', '0111'),
  ('Lift tickets, lessons, guides, rafting and fly fishing booked', '0111'),
  ('Dinner reservations held, and a drink per guest on us at one dinner', '0111'),
  ('Your itinerary in the app, moved when the weather moves', '0111'),
  ('Two Ophir tumblers to keep', '0111'),
  'Bike and ski trips',
  ('A Basecamp Ready home: bike storage, wash station, gear room and gear kit', '0010'),
  ('Ride and ski routes matched to each rider, with GPX files', '0010'),
  ('Trailhead shuttles booked (fare extra)', '0010'),
  ('Tailwind and recovery fuel stocked for every rider', '0010'),
  ('Spares on the shelf: tubes, sealant, plugs, lube, shock pump', '0010'),
  'A private host',
  ('One host assigned to your group for the whole stay', '0001'),
  ('Fridge stocked to your list (groceries at cost)', '0001'),
  ('Fire laid, wine chosen, music on when you walk in', '0001'),
  ('Private chef, massage, sitter or airport transfer booked', '0001'),
  ('Mid-stay refresh: linens, towels, restock', '0001'),
]
_SHORT = ['Stay', 'Arranged', 'Basecamp', 'Private']
def ladder_table():
    head = ''.join(f'<th scope="col"{" class=\"us\"" if r["key"]=="arranged" else ""}><span class="lg">{r["name"]}</span><span class="sm">{_SHORT[i]}</span></th>' for i, r in enumerate(LADDER))
    body = ''
    for row in LADDER_ROWS:
        if isinstance(row, str):
            body += f'<tr class="grp"><th scope="colgroup" colspan="5">{row}</th></tr>'
        else:
            label, marks = row
            cells = ''.join(f'<td{" class=\"us\"" if i==1 else ""}>' + ('<span class="yes" role="img" aria-label="Included"></span>' if m=='1' else '<span class="no" role="img" aria-label="Not included"></span>') + '</td>' for i, m in enumerate(marks))
            body += f'<tr><th scope="row">{label}</th>{cells}</tr>'
    prices = ''.join(f'<td{" class=\"us\"" if i==1 else ""}><b>{r["price"]}</b>{"<small>$595 for 7+</small>" if r["key"]=="arranged" else "<small>+$100 per rider after 4</small>" if r["key"]=="basecamp" else "<small>up to 5 nights</small>" if r["key"]=="private" else ""}</td>' for i, r in enumerate(LADDER))
    body += f'<tr class="price-row"><th scope="row">Price, per stay</th>{prices}</tr>'
    return f'<div class="ladder-wrap reveal"><table class="ladder-table"><caption class="sr">What each package includes</caption><thead><tr><th scope="col"><span class="sr">Feature</span></th>{head}</tr></thead><tbody>{body}</tbody></table></div>'

# ---- Add to your trip: one menu of experiences, a trip list, one request ----
MENU = [
  dict(key='skis', title='Ski concierge, fitted at the house', line='Ski techs fit everyone at the door, boots a size up and down to try. Or pick up at the shop for 10% off.', price='$150 per delivery + rental', cents=15000, season='winter'),
  dict(key='backcountry', title='A guided backcountry ski day', line='San Juan powder with a certified, permitted guide.', price='Priced on request', cents=0, season='winter'),
  dict(key='bikes', title='Bikes, fitted and delivered', line='Fitted at our partner shop and delivered to the house.', price='$95 for up to 4 + rental', cents=9500, season='summer'),
  dict(key='guide', title='A guided high-country ride', line='San Juan singletrack with a local guide, shuttle booked.', price='Priced on request', cents=0, season='summer'),
  dict(key='fishing', title='Fly fishing the Animas', line='A half or full day on the river with a local guide.', price='Priced on request', cents=0, season='summer'),
  dict(key='golf', title='A round of golf', line='Tee time held, clubs and cart ready.', price='Priced on request', cents=0, season='summer'),
  dict(key='fridge', title='Fridge stocked', line='Your grocery list, shopped the morning you arrive.', price='$95 + groceries', cents=9500, season='all'),
  dict(key='arrival', title='Arrival setup', line='Fire laid, wine chosen, flowers on the table.', price='$95 + wine', cents=9500, season='all'),
  dict(key='massage', title='In-home massage', line='A licensed therapist at the house after a day outside.', price='Priced on request', cents=0, season='all'),
]
SMALL = [dict(key='midclean', title='Mid-stay clean', price='$195', cents=19500), dict(key='early', title='Early check-in', price='$95', cents=9500), dict(key='late', title='Late checkout', price='$95', cents=9500)]
PKG_CENTS = {'arranged': 39500, 'basecamp': 59500, 'private': 195000}
def menu_html(here=True):
    def card(m):
        btn = (f'<button class="add" type="button" data-add="{m["key"]}" data-title="{m["title"]}" data-cents="{m["cents"]}" data-price="{m["price"]}"><span class="a1">Add to my trip</span><span class="a2">Added</span></button>' if here
               else f'<a class="add" href="/stay?add={m["key"]}#menu"><span class="a1">Add to my trip</span></a>')
        return f'''<article class="xp" data-season="{m['season']}"><div class="xp-img"><img src="/assets/photos/menu/{m['key']}.jpg" alt="" loading="lazy" width="720" height="540"></div>
          <div class="xp-in"><h3>{m['title']}</h3><p>{m['line']}</p><div class="xp-foot"><span class="xp-price">{m['price']}</span>{btn}</div></div></article>'''
    small = ''.join(f'<div class="sm-item"><b>{m["title"]}</b><span>{m["price"]}</span>' + (f'<button class="add add-sm" type="button" data-add="{m["key"]}" data-title="{m["title"]}" data-cents="{m["cents"]}" data-price="{m["price"]}"><span class="a1">Add</span><span class="a2">Added</span></button>' if here else '') + '</div>' for m in SMALL)
    tabs = '<div class="season-tabs" role="tablist" aria-label="Season"><button role="tab" aria-selected="true" data-season="all">Everything</button><button role="tab" aria-selected="false" data-season="winter">Winter</button><button role="tab" aria-selected="false" data-season="summer">Summer</button></div>' if here else ''
    return f'''{tabs}<div class="xp-grid">{''.join(card(m) for m in MENU)}</div>{f'<div class="sm-row">{small}</div>' if here else ''}'''

REQUEST_HTML = '''
  <section class="tint" id="request">
    <div class="wrap split top">
      <div class="reveal">
        <p class="eyebrow">Your trip</p>
        <h2 class="display">Send us your list.</h2>
        <p class="lead">Casey replies within a day with your plan, the partner prices and one link to pay. Nothing is charged until you say yes.</p>
        <div class="triplist" id="triplist"><p class="empty">Nothing added yet. Tap <b>Add to my trip</b> on anything above.</p></div>
        <p class="fine">Prices for skis, bikes, guides and groceries are the shop's own, with no markup. Ophir Stays is paid for its planning, and earns a referral fee from partners you book through us. Partner prices are never higher than booking with them directly.</p>
      </div>
      <div class="reveal" id="rq-box">
        <form class="form" id="rq-form" novalidate>
          <div class="field"><label for="r-name">Your name</label><input id="r-name" name="name" autocomplete="name" required></div>
          <div class="field"><label for="r-email">Email</label><input id="r-email" name="email" type="email" autocomplete="email" required></div>
          <div class="field"><label for="r-phone">Phone</label><input id="r-phone" name="phone" type="tel" autocomplete="tel"></div>
          <div class="field"><label for="r-size">Group size</label><select id="r-size" name="group_size"><option>1 to 2</option><option selected>3 to 6</option><option>7 to 12</option><option>13 or more</option></select></div>
          <div class="field full"><label for="r-where">Where you're staying</label><select id="r-where" name="where"><option value="ophir_new">An Ophir home (I'd like to book one)</option><option value="ophir_booked">An Ophir home I've already booked</option><option value="elsewhere">Somewhere else in Durango</option></select><span class="hint" id="r-where-hint" hidden>Packages come with an Ophir home. Single add-ons like ski delivery work wherever you stay.</span></div>
          <div class="field full"><label for="r-dates">Dates</label><input id="r-dates" name="dates" placeholder="Arrival and departure, or a month and how many nights" required></div>
          <div class="field full"><label for="r-notes">Anything else</label><textarea id="r-notes" name="notes" placeholder="Kids, dietary needs, the ride or run you have in mind"></textarea></div>
          <div class="hp" aria-hidden="true"><input name="website" tabindex="-1" autocomplete="off"></div>
          <div class="field full"><button class="btn btn-rust" type="submit">Send my trip</button><p class="form-status" role="status" aria-live="polite"></p></div>
        </form>
        <div class="thanks" tabindex="-1"><h3>Thank you.</h3><p style="color:var(--muted);margin-top:8px">Your trip is with Casey. Expect your plan and prices within a day.</p></div>
      </div>
    </div>
  </section>
  <div class="tripbar" id="tripbar" hidden><div class="wrap tb-in"><span class="tb-count" id="tb-count"></span><span class="tb-sum" id="tb-sum"></span><a class="btn btn-rust" href="#request">Review my trip</a></div></div>'''

TRIP_JS = r'''
<script>
(function(){
  var KEY='ophir-trip',list=[];
  try{list=JSON.parse(localStorage.getItem(KEY)||'[]')||[]}catch(e){list=[]}
  var PK={arranged:['The Arranged Stay',39500,'$395, $595 for 7 to 12'],basecamp:['Basecamp',59500,'$595 up to 4 riders, +$100 each after'],private:['The Private Stay',195000,'$1,950']};
  function save(){try{localStorage.setItem(KEY,JSON.stringify(list))}catch(e){}}
  function has(k){return list.some(function(i){return i.key===k})}
  function usd(c){return '$'+(c/100).toLocaleString('en-US')}
  function add(i){if(PK[i.key])list=list.filter(function(x){return !PK[x.key]});if(!has(i.key))list.push(i);save();render()}
  function remove(k){list=list.filter(function(i){return i.key!==k});save();render()}
  function fromBtn(b){var k=b.dataset.add;if(PK[k])return{key:k,title:PK[k][0],cents:PK[k][1],price:PK[k][2]};return{key:k,title:b.dataset.title,cents:+b.dataset.cents||0,price:b.dataset.price}}
  function render(){
    document.querySelectorAll('[data-add]').forEach(function(b){var on=has(b.dataset.add);b.classList.toggle('on',on);b.setAttribute('aria-pressed',on)});
    var tl=document.getElementById('triplist'),bar=document.getElementById('tripbar');
    var sum=list.reduce(function(n,i){return n+(i.cents||0)},0),extra=list.some(function(i){return !i.cents||/\+/.test(i.price)});
    if(tl)tl.innerHTML=list.length?'<ul>'+list.map(function(i){return '<li><span><b>'+i.title+'</b><small>'+i.price+'</small></span><button type="button" data-rm="'+i.key+'" aria-label="Remove '+i.title+'">Remove</button></li>'}).join('')+'</ul><p class="tl-sum">'+(sum?'From '+usd(sum):'Priced for you')+(extra&&sum?' plus partner prices':'')+'</p>':'<p class="empty">Nothing added yet. Tap <b>Add to my trip</b> on anything above.</p>';
    if(bar){bar.hidden=!list.length;document.getElementById('tb-count').textContent=list.length+(list.length===1?' thing':' things')+' in your trip';document.getElementById('tb-sum').textContent=sum?'From '+usd(sum)+(extra?' + partner prices':''):'Priced for you'}
    var w=document.getElementById('r-where');if(w)document.getElementById('r-where-hint').hidden=!(w.value==='elsewhere'&&list.some(function(i){return PK[i.key]}));
  }
  document.addEventListener('click',function(e){var b=e.target.closest('[data-add]');if(b){e.preventDefault();var k=b.dataset.add;if(has(k))remove(k);else add(fromBtn(b));return}
    var r=e.target.closest('[data-rm]');if(r)remove(r.dataset.rm);
    var t=e.target.closest('.season-tabs button');if(t){var s=t.dataset.season;t.parentNode.querySelectorAll('button').forEach(function(x){x.setAttribute('aria-selected',x===t)});document.querySelectorAll('.xp').forEach(function(c){c.hidden=!(s==='all'||c.dataset.season===s||c.dataset.season==='all')})}});
  var q=new URLSearchParams(location.search).get('add');if(q){var b=document.querySelector('[data-add="'+q+'"]');if(b&&!has(q))add(fromBtn(b));}
  var w=document.getElementById('r-where');if(w)w.addEventListener('change',render);
  // hide the bar while the request form is on screen
  var rq=document.getElementById('request'),bar=document.getElementById('tripbar');
  if(rq&&bar&&'IntersectionObserver' in window)new IntersectionObserver(function(es){bar.classList.toggle('away',es[0].isIntersecting)},{threshold:0}).observe(rq);
  var f=document.getElementById('rq-form');if(f){var st=f.querySelector('.form-status');
    f.addEventListener('submit',async function(e){e.preventDefault();st.className='form-status';
      var miss=[].filter.call(f.querySelectorAll('[required]'),function(i){return !i.value.trim()});
      if(miss.length){st.textContent='Please add your name, email and dates.';st.classList.add('err');miss[0].focus();return}
      if(!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(f.email.value)){st.textContent='Please check your email address.';st.classList.add('err');f.email.focus();return}
      if(!list.length&&!f.notes.value.trim()){st.textContent='Add something to your trip, or tell us what you have in mind.';st.classList.add('err');return}
      var btn=f.querySelector('button[type=submit]');btn.disabled=true;btn.textContent='Sending…';
      var body=Object.fromEntries(new FormData(f));body.kind='trip';body.items=list.map(function(i){return i.title+' ('+i.price+')'});
      try{var r=await fetch('/api/basecamp',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});if(!r.ok)throw 0;
        list=[];save();render();var bx=document.getElementById('rq-box');bx.classList.add('sent');bx.querySelector('.thanks').focus();
      }catch(_){st.textContent='Something went wrong. Please text 970-779-8992 or email casey@ophirstays.com.';st.classList.add('err');btn.disabled=false;btn.textContent='Send my trip'}});}
  render();
})();
</script>'''


home_body = f'''
  <section class="hx-hero">
    <picture><source media="(min-width:721px)" srcset="{HERO_IMG_WIDE}"><img src="{HERO_IMG}" alt="{HERO_ALT}" fetchpriority="high"></picture>
    <div class="hx-in">
      <p class="hx-eb">Durango · Colorado</p>
      <h1 class="display">The private side of Durango.</h1>
      <p class="hx-sub">Homes, rentals and trips for a small circle of Durango homeowners and their guests.</p>
      <form class="hx-search" action="/book-direct" method="get">
        <div class="hs-row"><label><span>Check-in</span><input type="date" name="checkin"></label><label><span>Check-out</span><input type="date" name="checkout"></label></div>
        <label class="hs-g"><span>Guests</span><select name="guests"><option>1</option><option>2</option><option>3</option><option>4</option><option>5</option><option>6</option><option>7</option><option>8</option><option>9</option><option>10</option><option>11</option><option>12</option><option>13</option><option>14</option><option>15</option><option>16</option><option>17+</option></select></label>
        <button class="hs-btn" type="submit">Find your home</button>
        <a class="hs-own" href="#homeowners">Own a home in Durango? Start here</a>
      </form>
    </div>
    <a class="hx-down" href="#small" aria-label="Scroll down"><span></span></a>
  </section>

  <section class="hx-statement" id="small">
    <div class="wrap narrow center reveal">
      <p class="eyebrow">Small on purpose</p>
      <p class="hx-big">Twenty-five homes. One local who answers.</p>
      <p class="lead">Every owner has a direct line to the person running their home. Every guest gets a trip planned by someone who has skied, ridden and eaten here since 2003.</p>
      <div class="proof"><img src="/assets/peaks-polish-best-of-durango-2026.png" width="417" height="450" alt="Durango Herald 2026 Best of Durango and La Plata County, first place" loading="lazy"><p>Every Ophir home is cleaned by <b>Peaks &amp; Polish</b>, voted first place in the Durango Herald's 2026 Best of Durango.</p></div>
    </div>
  </section>

  <section class="hx-res">
    <div class="wrap hx-res-grid">
      <div class="hx-res-ph reveal"><img src="/assets/photos/hero-fireplace.jpg" alt="A fire lit in a Durango mountain home before the owners arrive" loading="lazy"></div>
      <div class="hx-res-tx reveal">
        <p class="eyebrow">Ophir Residence</p>
        <h2 class="display">For the home you keep for yourself.</h2>
        <p class="lead">A local in your home every week while you're away, photos the same day, and the house warm and stocked when you land. Anything else you need in Durango, one text away.</p>
        <p class="hx-res-offer"><b>Your first check is free.</b> We'll visit your home once, inside and out, and send you the photos. No membership needed.</p>
        <div class="hx-res-btns"><a class="btn" href="/residence#first-check">Book your free check</a><a class="link" href="/residence">See Residence</a></div>
      </div>
    </div>
  </section>

  <section class="hx-ways" id="homeowners">
    <div class="wrap">
      <div class="center reveal" style="margin-bottom:48px">
        <p class="eyebrow">For homeowners</p>
        <h2 class="display">However you use your home, it's looked after.</h2>
      </div>
      <div class="grid3 hx-cards">
        <a class="card reveal" href="/residence">{photo('fireplace', 'A wood stove lit beside a glass of red wine in a mountain home', 'ph')}
          <p class="post-meta">Ophir Residence</p><h3><span class="ital">Keep it for yourself.</span></h3>
          <p>A local in your home every week, photos the same day, and the house warm and stocked when you land. From $395 a month.</p><span class="link">See Residence</span></a>
        <a class="card reveal" href="/owners">{photo('home-1', 'Homes lit at dusk above a fairway near Durango', 'ph')}
          <p class="post-meta">Ophir Stays</p><h3><span class="ital">Rent it with us.</span></h3>
          <p>Run by one local, priced every day, cleaned to one standard, with your first year's take-home guaranteed in writing.</p><span class="link">See if your home fits</span></a>
        <a class="card reveal" href="/concierge">{photo('spa', 'A cedar barrel sauna with towels hung by the door', 'ph')}
          <p class="post-meta">At your request</p><h3><span class="ital">Anything else.</span></h3>
          <p>Chefs, drivers, ski valet, holiday setup and the rest, arranged by one person you can text.</p><span class="link">See what we arrange</span></a>
      </div>
    </div>
  </section>

  <section class="hx-gather">
    <div class="wrap narrow center reveal">
      <p class="eyebrow">Gather here</p>
      <h2 class="display">Wedding weekends</h2>
      <p class="lead">Homes near your venue for the wedding party and the families, with the whole weekend arranged around the day: getting ready at the house, a private chef for the rehearsal dinner, drivers to the venue and back, and brunch the morning after.</p>
      <p class="hx-quote">&ldquo;We look after the weekend, so you can be at the wedding.&rdquo;</p>
      <a class="btn" href="/weddings">Plan a wedding weekend</a>
    </div>
  </section>

  <section class="hx-services tint" id="services">
    <div class="wrap">
      <div class="hx-svc-head reveal">
        <p class="eyebrow">At your request</p>
        <h2 class="display">Tell us once. We'll remember.</h2>
        <p class="lead">For Ophir homeowners and their guests. Arranged through people we know and trust, billed at the partner's own rate with no markup, and nothing ordered above a limit you set.</p>
      </div>
      <dl class="hx-svc reveal">
        <div><dt>Arrival, ready</dt><dd>Heat on, fire laid, the fridge stocked to your list and flowers on the table.</dd></div>
        <div><dt>Met at the plane</dt><dd>A private driver at Durango-La Plata, commercial or private terminal, car seats if you need them.</dd></div>
        <div><dt>A chef in the house</dt><dd>A private chef for a night in, or several nights with two weeks’ notice.</dd></div>
        <div><dt>Ski valet</dt><dd>Skis tuned, boots warm, rentals fitted at the house and lift tickets waiting.</dd></div>
        <div><dt>Holidays, set</dt><dd>The tree up and lit before you arrive, and taken down after you leave.</dd></div>
        <div><dt>Your car, waiting</dt><dd>Kept at the house, started each week, washed and at the curb when you land.</dd></div>
        <div><dt>Wellness at home</dt><dd>Massage, yoga or a trainer, booked to your schedule.</dd></div>
        <div><dt>Family and dogs</dt><dd>Vetted sitters, ski school and camps for the kids, a walker or groomer for the dog.</dd></div>
        <div><dt>Tables and tee times</dt><dd>Dinner reservations, golf, fly fishing guides and hut trips.</dd></div>
        <div><dt>Projects, overseen</dt><dd>Contractors met at the door, work checked, photos to you the same day.</dd></div>
        <div><dt>Your gear, waiting</dt><dd>Ship your bikes, clubs or skis ahead. Built, tuned and at the house when you land, then packed and sent home. <a class="link" href="/basecamp#gear" style="font-size:11px">How it works</a></dd></div>
        <div><dt>Packages, handled</dt><dd>Deliveries brought in from the porch and set safely inside, out of the weather.</dd></div>
      </dl>
      <p class="center reveal" style="margin-top:44px"><a class="btn btn-rust" href="/residence">Start with Residence</a></p>
      <p class="center reveal" style="margin-top:16px"><a class="link" href="/concierge">See everything we arrange</a></p>
      <p class="center hx-text reveal">Or text Casey at <a href="sms:+19707798992">970-779-8992</a></p>
    </div>
  </section>

  <section id="experiences">
    <div class="wrap">
      <div class="center reveal" style="margin-bottom:44px">
        <p class="eyebrow">For guests</p>
        <h2 class="display">Durango, from a local.</h2>
      </div>
      <div class="grid3">{exps}</div>
      <p class="center reveal" style="margin-top:34px"><a class="btn" href="/stay#packages">See how we plan your trip</a></p>
    </div>
  </section>

  <section id="questions">
    <div class="wrap narrow">
      <p class="eyebrow">Questions</p>
      <h2 class="display" style="margin-bottom:24px">Ophir Stays, in short.</h2>
      <div class="faq">{faq_html(HOME_FAQ)}</div>
    </div>
  </section>

  <section id="signup">
    <div class="wrap">
      <div class="signups">
        <form class="su reveal" id="checklist-form" data-list="owner" data-source="checklist" novalidate>
          <p class="eyebrow">For owners</p>
          <h2 class="display">Seven things to check on your manager's statement</h2>
          <p>A one-page checklist from a local manager. Free, and useful even if you never call us.</p>
          <div class="nl-row">
            <label class="sr" for="ck-email">Email</label><input id="ck-email" name="email" type="email" autocomplete="email" placeholder="Your email" required>
            <button class="btn btn-rust" type="submit">Send me the checklist</button>
          </div>
          <div class="hp" aria-hidden="true"><input name="website" tabindex="-1" autocomplete="off"></div>
          <p class="nl-status" role="status" aria-live="polite"></p>
        </form>
        <form class="su reveal" id="guest-list" data-list="guest" data-source="guest-2027" novalidate>
          <p class="eyebrow">For guests</p>
          <h2 class="display">Our first homes open this winter.</h2>
          <p>Join the list to hear first when they go live, with first pick of dates.</p>
          <div class="nl-row">
            <label class="sr" for="gl-email">Email</label><input id="gl-email" name="email" type="email" autocomplete="email" placeholder="Your email" required>
            <button class="btn" type="submit">Join the list</button>
          </div>
          <div class="hp" aria-hidden="true"><input name="website" tabindex="-1" autocomplete="off"></div>
          <p class="nl-status" role="status" aria-live="polite"></p>
        </form>
      </div>
    </div>
  </section>
'''

SIGNUP_JS = '''
<script>
document.querySelectorAll('form.su').forEach(function(f){var st=f.querySelector('.nl-status');
f.addEventListener('submit',async function(e){e.preventDefault();
if(!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(f.email.value)){st.textContent='Please check your email address.';return}
var b=f.querySelector('button');b.disabled=true;
try{var r=await fetch('/api/subscribe',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:f.email.value,list:f.dataset.list,source:f.dataset.source,website:f.website.value,el:Math.round(performance.now())})});if(!r.ok)throw 0;
st.innerHTML=f.dataset.list==='owner'?'Thank you. <a href="/owner-checklist">Open the checklist</a>.':'Thank you. You will hear from us first.';f.email.value='';}catch(_){st.textContent='Something went wrong. Please email casey@ophirstays.com.';}
b.disabled=false;});});
</script>'''

HOME_JS = SIGNUP_JS + '''
<script>
(function(){var m=document.querySelector('.masthead'),h=document.querySelector('.hx-hero'),b=document.querySelector('.menu-btn');if(!m||!h)return;
function u(){m.classList.toggle('solid',window.scrollY>h.offsetHeight-90||(b&&b.getAttribute('aria-expanded')==='true'))}
window.addEventListener('scroll',u,{passive:true});if(b)b.addEventListener('click',function(){setTimeout(u,0)});u();})();
</script>'''
home = page('Ophir Stays · Durango Vacation Rental Management, Locally Owned',
            'Locally owned Durango vacation rental management, home watch and concierge for a small circle of homes. Twenty-five at most, each run by one local who answers.',
            '/', 'home', home_body, HOME_JS, image=HERO_IMG)

checklist_body = '<section><div class="wrap narrow"><p class="eyebrow">For owners</p><h1 class="display">Seven things to check on your manager\'s statement</h1><hr class="rule" style="margin-left:0"><ol class="cklist">' + ''.join(f'<li><b>{t}</b> {d}</li>' for t, d in CHECKLIST) + '''</ol>
<p class="lead">Want a second opinion? Send us last year's statements and we will review them at no cost.</p>
<p style="margin-top:28px"><a class="btn btn-rust" href="/owners#estimate">Get a free estimate</a> &nbsp; <a class="link" href="mailto:casey@ophirstays.com">casey@ophirstays.com</a></p></div></section>'''
checklist_page = page("Seven Things to Check on Your Rental Manager's Statement · Ophir Stays",
                      "A one-page checklist for Durango vacation rental owners: fees, cleaning, repairs, pass-through charges, your calendar, event pricing and your contract.",
                      '/owner-checklist', 'owners', checklist_body)

# ---------------- OWNERS ----------------

FEATURE_OPTS = [('hot_tub','Hot tub'),('views','Mountain views'),('water','On the river or lake'),('ski_in','Ski-in, ski-out'),('gear','Garage or gear room'),('ac','Air conditioning'),('game','Game or media room'),('acreage','Private acreage'),('pets','Pet friendly')]
AREA_OPTS = [('downtown','Downtown Durango'),('valley','Animas Valley'),('purgatory','Purgatory and Durango Mountain'),('vallecito','Vallecito Lake and Bayfield'),('west','West of Durango (Hesperus, Lightner Creek)'),('east','East of Durango (Florida Road, Florida Mesa)'),('other','Somewhere else in La Plata County')]
ESTIMATE_FORM = f"""<form class="form" id="estimate-form" novalidate>
          <fieldset class="field full roles"><legend>I am</legend>
            <label class="chip"><input type="radio" name="role" value="owner" checked><span>The owner</span></label>
            <label class="chip"><input type="radio" name="role" value="agent"><span>A real estate agent</span></label>
            <label class="chip"><input type="radio" name="role" value="buyer"><span>Buying a home</span></label></fieldset>
          <div class="field"><label for="f-name">Your name</label><input id="f-name" name="name" autocomplete="name" required></div>
          <div class="field"><label for="f-email">Email</label><input id="f-email" name="email" type="email" autocomplete="email" required></div>
          <div class="field"><label for="f-phone">Phone</label><input id="f-phone" name="phone" type="tel" autocomplete="tel"></div>
          <div class="field agent-only"><label for="f-brk">Brokerage</label><input id="f-brk" name="brokerage" autocomplete="organization"></div>
          <div class="field agent-only"><label for="f-own">Owner's name</label><input id="f-own" name="owner_name"><span class="hint">Shown on the report.</span></div>
          <div class="field full"><label for="f-addr">Home address</label><input id="f-addr" name="address" autocomplete="street-address" required><span class="hint buyer-only">The home you're looking at, or paste the listing link.</span></div>
          <div class="field buyer-only"><label for="f-price">Asking price</label><input id="f-price" name="asking_price" inputmode="numeric" placeholder="e.g. $1,250,000"></div>
          <div class="field buyer-only"><label for="f-bagent">Your agent</label><input id="f-bagent" name="buyer_agent" placeholder="Optional"><span class="hint">We'll copy them if you like.</span></div>
          <div class="field"><label for="f-area">Area</label><select id="f-area" name="area">{''.join(f'<option value="{k}">{v}</option>' for k,v in AREA_OPTS)}</select></div>
          <div class="field"><label for="f-type">Type of home</label><select id="f-type" name="home_type"><option value="house">House</option><option value="cabin">Cabin</option><option value="townhome">Townhome</option><option value="condo">Condo</option></select></div>
          <div class="field"><label for="f-beds">Bedrooms</label><select id="f-beds" name="bedrooms" required><option value="">Select</option>{''.join(f'<option>{n}</option>' for n in range(1,9))}</select></div>
          <div class="field"><label for="f-baths">Bathrooms</label><input id="f-baths" name="baths" inputmode="decimal" placeholder="e.g. 3.5"></div>
          <div class="field"><label for="f-sleeps">Sleeps</label><input id="f-sleeps" name="sleeps" inputmode="numeric"></div>
          <div class="field"><label for="f-hoa">HOA</label><select id="f-hoa" name="hoa"><option value="">Not sure</option><option>No HOA</option><option>HOA allows nightly rentals</option><option>HOA restricts rentals</option></select></div>
          <fieldset class="field full"><legend>Features</legend><div class="chips">{''.join(f'<label class="chip"><input type="checkbox" name="features" value="{k}"><span>{v}</span></label>' for k,v in FEATURE_OPTS)}</div></fieldset>
          <div class="field"><label for="f-use">Rented now?</label><select id="f-use" name="current_use"><option value="">Select</option><option>Yes, I manage it myself</option><option>Yes, with a manager</option><option>Long-term rental</option><option>Not yet, personal use only</option></select></div>
          <div class="field"><label for="f-rev">Last 12 months' rent</label><input id="f-rev" name="current_rent" inputmode="numeric" placeholder="Optional"><span class="hint not-buyer">Sets the year-one guarantee baseline.</span><span class="hint buyer-only">The seller's numbers, if you have them.</span></div>
          <div class="field full"><label for="f-src">How did you hear about us?</label><input id="f-src" name="source" placeholder="A friend, an agent, a letter…"></div>
          <div class="field full"><label for="f-notes">Anything we should know?</label><textarea id="f-notes" name="notes"></textarea></div>
          <div class="hp" aria-hidden="true"><label for="f-web">Website</label><input id="f-web" name="website" tabindex="-1" autocomplete="off"></div>
          <button class="btn" type="submit">Send my request</button>
          <p class="form-status" role="status" aria-live="polite"></p>
        </form>"""

owners_body = f'''
  <section class="center" style="padding-bottom:56px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">For homeowners</p>
      <h1 class="display">Your home, cared for like ours.</h1>
      <hr class="rule">
      <p class="lead">Our fee, our guarantee and our contract are all on this page. 22% for life for our founding homes, charged only on rent after the booking sites' commissions, which guests pay in the platform price, your first year's take-home guaranteed in writing, and thirty days' notice to leave, either way.</p>
      <p style="margin-top:32px;display:flex;gap:12px;justify-content:center;flex-wrap:wrap"><a class="btn btn-rust" href="#estimate">Get your free estimate</a><a class="btn" href="#guarantee">See the terms</a></p>
    </div>
  </section>
  <div class="wrap">{photo('hero-fireplace', 'A great room with the fire lit and the chairs ready, in a mountain home cared for by Ophir')}</div>

  <section>
    <div class="wrap">
      <div class="reveal"><p class="eyebrow">How it works</p><h2 class="display">Four steps to your first guest.</h2></div>
      <ol class="steps reveal">
        <li><h3>Estimate</h3><p>Tell us about your home. Within 24 hours you get a personal income estimate built from real Durango booking data.</p></li>
        <li><h3>Walkthrough</h3><p>We meet you at the house, or on a video call if you're out of state, and go through the standard together.</p></li>
        <li><h3>Ready</h3><p>Linens, photography, smart lock, gear room. We handle every item on the list and send you one bill.</p></li>
        <li><h3>Live</h3><p>Your home goes live. Every month you get a report: income, reviews, photos after each clean, and anything we fixed.</p></li>
      </ol>
    </div>
  </section>

  <section class="tint" id="guarantee">
    <div class="wrap split top">
      <div class="reveal">
        <p class="eyebrow">The guarantee</p>
        <h2 class="display">You keep more than last year, or we refund the difference.</h2>
        <p class="lead">If you take home less in your first twelve months with Ophir than in the twelve months before, we refund the difference, up to the full management fee we earned that year.</p>
      </div>
      <div class="reveal">
        <table class="terms">
          <tr><th scope="row">Who qualifies</th><td>Homes with at least twelve months of rental history we can see: Airbnb, VRBO or prior manager statements.</td></tr>
          <tr><th scope="row">Your baseline</th><td>Your take-home for the twelve months before you sign: nightly rent minus your old manager's fee, or the full rent if you managed it yourself. Cleaning fees, pet fees and taxes are excluded from both years.</td></tr>
          <tr><th scope="row">Example</th><td>Last year: $100,000 in rent at a 30% manager, so you kept $70,000. With Ophir at 22%, the same home only has to earn $89,800 for you to keep as much.</td></tr>
          <tr><th scope="row">Your own stays</th><td>Nights you block for yourself lower the baseline rent by that year's average nightly rate.</td></tr>
          <tr><th scope="row">Pricing</th><td>We set nightly rates and minimum stays. Nights you hold above our rate aren't covered.</td></tr>
          <tr><th scope="row">Not covered</th><td>Closures no one controls: wildfire or road closures, government orders, damage that keeps the home offline more than seven days.</td></tr>
          <tr><th scope="row">How it pays</th><td>We compare at month twelve and pay within thirty days.</td></tr>
          <tr><th scope="row">Leaving</th><td>Thirty days' notice, either way, no penalty.</td></tr>
        </table>
        <p class="fine">Summary only. Ask and we'll send you the full owner agreement to read before you decide, no call needed.</p>
      </div>
    </div>
  </section>

  <section>
    <div class="wrap">
      <div class="reveal"><p class="eyebrow">Our promises</p><h2 class="display">What we put in writing.</h2></div>
      <div class="details four reveal">
        <div><span class="ital">i.</span><h3>Damage, handled</h3><p>Guest damage is claimed through each booking site's host protection or the guest's deposit, and we handle every claim for you.</p></div>
        <div><span class="ital">ii.</span><h3>Small fixes, included</h3><p>Bulbs, batteries, filters, a loose handle: fixed and never billed. Bigger repairs are billed at cost, with no markup and with photos, and nothing over $300 happens without your yes.</p></div>
        <div><span class="ital">iii.</span><h3>A local who answers</h3><p>You and your guests text Casey directly, 7am to 10pm. Urgent problems get a response any hour, and someone local comes to the house.</p></div>
        <div><span class="ital">iv.</span><h3>Priced every day</h3><p>Nightly rates move daily with the season, events and demand, set by live Durango data and checked by someone who lives here.</p></div>
      </div>
      <p class="fine reveal" style="margin-top:28px">Every stay in your home also gives $10 to Durango: our trails, adaptive skiing at Purgatory, and local housing. It comes from our fee, never yours. <a href="/about#give">How we give back</a>.</p>
      <p class="fine reveal" style="margin-top:10px">And we keep it private. We never show your address, never name the owners we work with, and never post your home without your OK.</p>
    </div>
  </section>

  <section>
    <div class="wrap split top">
      <div class="reveal">
        <p class="eyebrow">The standard</p>
        <h2 class="display">What every home in the Collection has.</h2>
        <p class="lead">If your home falls short, we send you the list of what to fix. Often it's a weekend's work, and we can arrange it.</p>
      </div>
      <ul class="standard reveal">
        <li>Professional photography</li><li>Hotel-grade mattresses and white linens</li><li>A hot tub or a real view</li>
        <li>Room for gear: bikes, skis and boots</li><li>Fast Wi-Fi and a smart lock</li><li>A kitchen stocked for a real dinner</li>
        <li>No deferred maintenance</li><li>Within 45 minutes of town or Purgatory</li><li>Permitted for short-term rental</li>
      </ul>
    </div>
  </section>

  <section id="cleaning">
    <div class="wrap split">
      <div class="reveal">
        <p class="eyebrow">Who cleans your home</p>
        <h2 class="display">Cleaned by Durango's best.</h2>
        <p class="lead">Every Ophir home is cleaned by <a href="https://www.instagram.com/peaksandpolish" rel="noopener" target="_blank">Peaks &amp; Polish</a>, voted first place in the Durango Herald's 2026 Best of Durango and La Plata County.</p>
        <p style="color:var(--muted)">They're an independent local company that takes real pride in its work, and they clean to our checklist at every turnover: every bed stripped and every duvet cover washed, three sets of linens per bed so a fresh set is always ready, and photos of every room before they leave. Anything that needs attention reaches us the same day.</p>
      </div>
      <div class="reveal" style="display:flex;flex-direction:column;align-items:center;gap:24px"><img src="/assets/peaks-polish-logo.png" width="566" height="143" alt="Peaks &amp; Polish Cleaning" loading="lazy" style="width:280px;height:auto"><img src="/assets/peaks-polish-best-of-durango-2026.png" width="417" height="450" alt="Durango Herald 2026 Best of Durango and La Plata County, first place" loading="lazy" style="width:200px;height:auto;border-radius:8px;background:#fff"></div>
    </div>
  </section>

  <section class="tint">
    <div class="wrap split">
      <div class="reveal">
        <p class="eyebrow">Your owner report</p>
        <h2 class="display">Know exactly how your home is doing.</h2>
        <p class="lead">Every month, in the app and in your inbox: income against last year, every review word for word, photos after every clean, and anything we fixed, with the receipt.</p>
      </div>
      <div class="reveal">
        <div class="report" role="img" aria-label="Sample owner report: July income $11,840, up 18 percent on last year, 26 nights booked, 4.97 guest rating">
          <div class="report-head"><div><small>OWNER REPORT · JULY</small><div style="font-size:18px;margin-top:4px">The Glacier Cliff Home</div></div><svg aria-hidden="true"><use href="#summit"/></svg></div>
          <div class="report-body">
            <span class="sample-tag">SAMPLE</span>
            <div class="kpis"><div class="kpi"><b>$11,840</b><span>Income <span class="up">+18%</span></span></div><div class="kpi"><b>26</b><span>Nights booked</span></div><div class="kpi"><b>4.97</b><span>Guest rating</span></div></div>
            <div class="legend"><span><i style="background:#CFC3AC"></i>Last year</span><span><i style="background:#B4572B"></i>With Ophir</span></div>
            <div class="bars" aria-hidden="true"><div><i style="height:52%"></i><i style="height:58%"></i></div><div><i style="height:40%"></i><i style="height:49%"></i></div><div><i style="height:61%"></i><i style="height:70%"></i></div><div><i style="height:78%"></i><i style="height:92%"></i></div></div>
            <div class="bar-labels" aria-hidden="true"><span>Apr</span><span>May</span><span>Jun</span><span>Jul</span></div>
            <div class="log"><p><span>Hot tub cover latch replaced</span><span>$85 · Jul 9</span></p><p><span>"Best trip our family has taken." · 5★</span><span>Jul 21</span></p><p><span>Turnover photos, 6 cleans</span><span>View all</span></p></div>
          </div>
        </div>
      </div>
    </div>
  </section>

  <section>
    <div class="wrap center">
      <div class="reveal"><p class="eyebrow">Pricing</p><h2 class="display">One fee. No surprises.</h2></div>
      <div class="price p4 reveal">
        <div><b>22%</b><span>Founding rate for the first ten homes, locked for as long as you stay. 25% after. Everything included: pricing, guests, cleaning, photography, a local host for every guest, your monthly report, lodging and sales tax filings, and the paperwork for your rental permit (the permit fee is yours).</span></div>
        <div><b>78%</b><span>of your rent is yours. Airbnb and Vrbo's commissions are built into the price guests pay there, and our 22% is charged only on the rent left after them.</span></div>
        <div><b>$0</b><span>to join. Readiness work is quoted up front and billed at cost.</span></div>
        <div><b>30 days</b><span>notice to leave, either way. No long contracts.</span></div>
      </div>
      <div class="reveal" style="max-width:980px;margin:56px auto 0;text-align:left">
        <p class="eyebrow" style="text-align:center">How we compare</p>
        <h2 class="display" style="text-align:center;margin-bottom:28px">Ophir, on your own, or a large manager</h2>
        <table class="compare"><thead><tr><th scope="col"></th><th scope="col" class="us">Ophir</th><th scope="col">On your own</th><th scope="col">Large managers</th></tr></thead><tbody><tr><th scope="row">Fee</th><td class="us" data-l="Ophir">22% founding rate, on rent after booking-site commissions</td><td data-l="On your own">0%, plus your time</td><td data-l="Large managers">Typically 25 to 40%, plus add-on fees</td></tr><tr><th scope="row">Hidden fees</th><td class="us" data-l="Ophir">None. Repairs at cost.</td><td data-l="On your own">None</td><td data-l="Large managers">Linen, setup, card and repair markups are common</td></tr><tr><th scope="row">Year-one guarantee</th><td class="us" data-l="Ophir">Yes, up to our fee</td><td data-l="On your own">No</td><td data-l="Large managers">Rarely</td></tr><tr><th scope="row">Contract</th><td class="us" data-l="Ophir">30 days’ notice</td><td data-l="On your own">None</td><td data-l="Large managers">Often 12 months, sometimes with an exit fee</td></tr><tr><th scope="row">Who answers</th><td class="us" data-l="Ophir">Casey, a 23-year local</td><td data-l="On your own">You, at 2am</td><td data-l="Large managers">A call center or a rotating team</td></tr><tr><th scope="row">Homes per manager</th><td class="us" data-l="Ophir">25, at most</td><td data-l="On your own">1</td><td data-l="Large managers">Hundreds</td></tr><tr><th scope="row">Guest trip planning</th><td class="us" data-l="Ophir">Packages guests can add, paid by guests</td><td data-l="On your own">No</td><td data-l="Large managers">Rarely</td></tr><tr><th scope="row">Pricing</th><td class="us" data-l="Ophir">Set daily, by season and event</td><td data-l="On your own">Usually set once</td><td data-l="Large managers">Software, set by region</td></tr></tbody></table>
        <p class="fine" style="margin-top:12px">Large managers means national and regional companies with hundreds of homes. Terms vary by company and contract; ask yours for a full fee schedule.</p>
      </div>
    </div>
  </section>

  <section class="tint" id="guests">
    <div class="wrap">
      <div class="center reveal" style="margin-bottom:36px">
        <p class="eyebrow">What your guests get</p>
        <h2 class="display">Every Ophir stay comes with a local host.</h2>
        <hr class="rule">
        <p class="lead">Guests can add as much of the trip as they want us to handle. Package fees are paid by guests and never come out of your rental income.</p>
      </div>
      {ladder_html(who=False)}
      <p class="fine center" style="margin-top:22px">{MONEY}<br><a class="link" href="/stay#packages" style="display:inline-block;margin-top:10px">See the packages as guests see them</a></p>
    </div>
  </section>

  <section id="basecamp">
    <div class="wrap split top">
      <div class="reveal">
        <p class="eyebrow">Now seeking five Basecamp Ready homes</p>
        <h2 class="display">Guests for the weeks that sit empty.</h2>
        <p class="lead">Most Durango homes go quiet in May and October. Basecamp books riders, training camps and race-week athletes into exactly those weeks. We plan their routes, stock their fuel and book their shuttles and guides, so they stay longer and come back.</p>
        <p class="lead">Basecamp marks your home as rider-ready and puts it in front of bike and ski groups. We install the gear kit. Guests pay the trip fee, not you. We're choosing the first five homes now.</p>
        <p class="eyebrow" style="margin:32px 0 14px">Your home likely qualifies if it has</p>
        <ul class="standard">
          <li>A garage or locked bike storage</li><li>A hose or wash station</li><li>A mudroom or gear room</li><li>A spot in Durango, the Animas Valley, Hermosa or up toward Purgatory</li>
        </ul>
        <p class="fine" style="margin-top:14px">Missing a bike rack or a wash station? We source them at cost, usually $300 to $600.</p>
        <p style="margin-top:18px"><a class="link" href="/basecamp">See Basecamp as guests see it</a> · <a class="link" href="/durango-by-month">Durango, month by month</a></p>
      </div>
      <div class="reveal" id="bco-box">
        <h3 style="margin-bottom:18px">Think your home qualifies? Send us a message.</h3>
        <form class="form" id="bco-form" novalidate>
          <div class="field"><label for="o-name">Your name</label><input id="o-name" name="name" autocomplete="name" required></div>
          <div class="field"><label for="o-email">Email</label><input id="o-email" name="email" type="email" autocomplete="email" required></div>
          <div class="field"><label for="o-phone">Phone</label><input id="o-phone" name="phone" type="tel" autocomplete="tel"></div>
          <div class="field"><label for="o-beds">Bedrooms</label><select id="o-beds" name="bedrooms"><option>2</option><option selected>3</option><option>4</option><option>5</option><option>6 or more</option></select></div>
          <div class="field full"><label for="o-addr">Home address or neighborhood</label><input id="o-addr" name="address" required></div>
          <fieldset class="field full roles"><legend>It has</legend>
            <label class="chip"><input type="checkbox" name="has" value="garage"><span>Garage or bike storage</span></label>
            <label class="chip"><input type="checkbox" name="has" value="wash"><span>Hose or wash station</span></label>
            <label class="chip"><input type="checkbox" name="has" value="gear room"><span>Mudroom or gear room</span></label>
            <label class="chip"><input type="checkbox" name="has" value="room for a group"><span>Sleeps 6 or more</span></label></fieldset>
          <div class="field full"><label for="o-notes">Message</label><textarea id="o-notes" name="notes" placeholder="Who manages it now, and anything we should know"></textarea></div>
          <div class="hp" aria-hidden="true"><input name="website" tabindex="-1" autocomplete="off"></div>
          <div class="field full"><button class="btn btn-rust" type="submit">Send my home</button><p class="form-status" role="status" aria-live="polite"></p></div>
        </form>
        <div class="thanks" tabindex="-1"><h3>Thank you.</h3><p style="color:var(--muted);margin-top:8px">Casey will call you within a day to talk about your home.</p></div>
      </div>
    </div>
  </section>

  <section class="tint" id="estimate">
    <div class="wrap split top">
      <div class="reveal">
        <p class="eyebrow">Free estimate</p>
        <h2 class="display">What could your home earn?</h2>
        <p class="lead">Tell us about your home. Within 24 hours you get a three-page report: expected rent month by month, what you keep after every cost, comparable homes and our terms. Free, with no obligation.</p>
        <p class="fine" style="margin-top:16px"><a href="/assets/ophir-earnings-estimate-sample.pdf">See a sample report</a></p>
        <p class="fine" style="margin-top:28px">Prefer to talk? <a href="mailto:casey@ophirstays.com">casey@ophirstays.com</a></p>
        <p class="fine" style="margin-top:12px"><strong>Know another owner?</strong> Refer them to Ophir and we'll send you $1,000 after their home's first guest stay. <a href="mailto:casey@ophirstays.com?subject=Owner%20referral">Tell Casey who</a>.</p>
        <p class="fine" style="margin-top:12px">Before you apply: <a href="/journal/durango-home-earnings">what a Durango vacation home earns</a> and <a href="/journal/durango-short-term-rental-rules">the city and county rental rules</a>. Own nearby? <a href="/areas/purgatory">Purgatory</a> · <a href="/areas/cascade">Cascade Village</a> · <a href="/areas/hermosa">Hermosa</a> · <a href="/areas/animas-valley">Animas Valley</a>. Switching? <a href="/journal/switch-rental-managers-durango">How to switch managers</a>.</p>
      </div>
      <div class="reveal" id="estimate-box">
        {ESTIMATE_FORM}
        <div class="thanks" tabindex="-1"><svg aria-hidden="true"><use href="#summit"/></svg><h3>Thank you. We have your request.</h3><p style="color:var(--muted);margin:12px 0 0">Casey will check the numbers and email your report within 24 hours.</p></div>
      </div>
    </div>
  </section>

  <section id="fit">
    <div class="wrap">
      <div class="center reveal" style="margin-bottom:44px">
        <p class="eyebrow">Who Ophir is for</p>
        <h2 class="display">A good fit, and not.</h2>
      </div>
      <div class="fit reveal">
        <div>
          <h3>Ophir is a good fit if</h3>
          <ul>
            <li>You want one person to call, and you want that person to live in Durango.</li>
            <li>Your home is in town, the Animas Valley, Hermosa, near Purgatory, at Vallecito or by Lake Nighthorse, and nightly rentals are allowed there.</li>
            <li>You care how guests are treated as much as what they pay.</li>
            <li>You want the quiet weeks on your calendar working harder.</li>
            <li>You use the home yourself and want blocking your own dates to stay easy.</li>
          </ul>
        </div>
        <div>
          <h3>Ophir is probably not for you if</h3>
          <ul>
            <li>You are looking for the lowest fee in town and nothing else.</li>
            <li>You want to approve every booking yourself.</li>
            <li>You would rather not put anything back into the home: linens, repairs, a smart lock.</li>
            <li>You need a manager with hundreds of homes and a call center. We will never be that.</li>
          </ul>
        </div>
      </div>
    </div>
  </section>

  <section>
    <div class="wrap narrow">
      <p class="eyebrow">Questions</p>
      <h2 class="display" style="margin-bottom:24px">Before you apply.</h2>
      <div class="faq">
        <details><summary>I already have a manager. Can I switch?</summary><p>Yes, and we do the work. We read your current agreement, draft the notice for you to sign, and start the day after the last stay your manager keeps. Every booking that moves to us is honored at the same dates and price. Send us last year's owner statements and we'll show you, line by line, what you'd have kept with Ophir.</p></details>
        <details><summary>What if my contract has an exit fee?</summary><p>We cover it, up to $1,000, as a credit against our fees. You shouldn't pay a penalty to get better care for your home.</p></details>
        <details><summary>Can I still use my home?</summary><p>Of course. Block your dates in the app any time. Your own nights simply lower the guarantee baseline, so the comparison stays fair.</p></details>
        <details><summary>Where do you list my home?</summary><p>On Airbnb and VRBO, and on ophirstays.com, where returning guests book direct. Direct bookings skip platform fees, which means more for you.</p></details>
        <details><summary>Who cleans and maintains it?</summary><p>Local crews we've known for years, inspected after every clean. Small fixes are included. Nothing over $300 happens without your approval.</p></details>
        <details><summary>Why only twenty-five homes?</summary><p>Because the service only works if we know every home personally. When the Collection is full, new owners join a waiting list.</p></details>
      </div>
    </div>
  </section>
'''

FORM_JS = '''
<script>
(function(){
  var f=document.getElementById('estimate-form'),box=document.getElementById('estimate-box'),st=f.querySelector('.form-status');
  var setRole=function(){var v=f.role.value;f.querySelectorAll('.agent-only').forEach(function(el){el.hidden=v!=='agent'});f.querySelectorAll('.buyer-only').forEach(function(el){el.hidden=v!=='buyer'});f.querySelectorAll('.not-buyer').forEach(function(el){el.hidden=v==='buyer'})};[].forEach.call(f.role,function(r){r.onchange=setRole});
  var q=new URLSearchParams(location.search),r0=q.get('role')||f.dataset.role;if(r0==='agent'||r0==='buyer')f.role.value=r0;setRole();
  f.addEventListener('submit',async function(e){
    e.preventDefault();st.className='form-status';
    var miss=[].filter.call(f.querySelectorAll('[required]'),function(i){return !i.value.trim()});
    if(miss.length){st.textContent='Please fill in your name, email, the home address and bedrooms.';st.classList.add('err');miss[0].focus();return}
    if(!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(f.email.value)){st.textContent='Please check your email address.';st.classList.add('err');f.email.focus();return}
    var btn=f.querySelector('button');btn.disabled=true;btn.textContent='Sending…';
    try{
      var fd=new FormData(f),o=Object.fromEntries(fd);o.features=fd.getAll('features');var r=await fetch('/api/estimate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});
      if(!r.ok)throw 0;
      box.classList.add('sent');box.querySelector('.thanks').focus();
    }catch(_){
      st.textContent='Something went wrong. Please email casey@ophirstays.com and we\\'ll reply today.';st.classList.add('err');
      btn.disabled=false;btn.textContent='Send my request';
    }
  });
})();
</script>'''

import re as _re, html as _html
_faq = [(_html.unescape(_re.sub('<[^>]+>','',q)).strip(), _html.unescape(_re.sub('<[^>]+>','',x)).strip()) for q,x in _re.findall(r'<details><summary>(.*?)</summary><p>(.*?)</p></details>', owners_body, _re.S)]
POST_LD['/owners'] = '<script type="application/ld+json">' + _json.dumps({"@context":"https://schema.org","@graph":[
  {"@type":"Service","@id":SITE+"/owners#service","name":"Durango vacation rental management","serviceType":"Vacation rental management","url":SITE+"/owners","provider":{"@id":ORG_ID},"description":"Locally owned Durango vacation rental management: pricing, guests, cleaning, photography, a local host for every guest and a monthly report, for no more than 25 homes. 22% founding rate for the first ten homes, 25% after, with a first-year take-home guarantee and thirty days' notice to leave.","areaServed":["Durango, CO","Animas Valley, CO","Hermosa, CO","Purgatory, CO","La Plata County, CO"]},
  {"@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":x}} for q,x in _faq]}]}) + '</script>'

OWNER_BC_JS = '''
<script>
(function(){
  var f=document.getElementById('bco-form');if(!f)return;var st=f.querySelector('.form-status');
  f.addEventListener('submit',async function(e){
    e.preventDefault();st.className='form-status';
    var miss=[].filter.call(f.querySelectorAll('[required]'),function(i){return !i.value.trim()});
    if(miss.length){st.textContent='Please add your name, email and the home.';st.classList.add('err');miss[0].focus();return}
    if(!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(f.email.value)){st.textContent='Please check your email address.';st.classList.add('err');f.email.focus();return}
    var btn=f.querySelector('button');btn.disabled=true;btn.textContent='Sending…';
    try{var fd=new FormData(f),o=Object.fromEntries(fd);o.has=fd.getAll('has');o.kind='owner';
      var r=await fetch('/api/basecamp',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});if(!r.ok)throw 0;
      var bx=document.getElementById('bco-box');bx.classList.add('sent');bx.querySelector('.thanks').focus();
    }catch(_){st.textContent='Something went wrong. Please email casey@ophirstays.com.';st.classList.add('err');btn.disabled=false;btn.textContent='Send my home'}
  });
})();
</script>'''
owners = page('Durango Vacation Rental Management: Fees and Guarantee · Ophir Stays',
              'Apply to the Ophir Collection: twenty-five Durango homes, one standard, and a first-year income guarantee. Get a free estimate of what your home could earn.',
              '/owners', 'owners', owners_body, FORM_JS + OWNER_BC_JS)


TIMELINE = [('30 days before', 'Tell us what you love', 'Skiing, riding, the river, a slow morning with good coffee. A short form in the app, or a call with your host.'),
            ('14 days before', 'Sizes and lists', 'Heights, boot sizes and riding styles for everyone in the party. Your grocery list, dietary needs and how you take your coffee.'),
            ('7 days before', 'Your itinerary', 'Every day planned and built around the forecast: tickets, tee times, guides and tables confirmed.'),
            ('Arrival day', 'Walk in', 'Skis, boots and bikes wait in the gear room, each labeled with a name. Your door code arrives at four.'),
            ('During your stay', 'We adjust', 'Storms coming in? Your ride moves to tomorrow and we suggest the hot springs. Text your host from 7am to 10pm.'),
            ('After you leave', 'We remember', 'Your sizes, your coffee and your favorite table, saved for next time.')]
timeline = ''.join(f'<li class="reveal"><span class="when">{w}</span><div><h3>{h}</h3><p>{p}</p></div></li>' for w,h,p in TIMELINE)

STAY_FAQ = [
  ('What is included with every Ophir stay?', 'A home inspected before every arrival, hotel-grade linens, robes and toiletries, a welcome kit of local coffee and chocolate, your door code and house guide in the app, and a local host by text from 7am to 10pm who replies within 30 minutes. Urgent issues get a response at any hour.'),
  ('What is Basecamp?', 'Basecamp is our $595 trip package for bike and ski trips, for up to four riders and $100 for each rider after: everything in the Arranged Stay, plus fuel stocked for every rider, every day routed with shuttles booked, and spares on the shelf. It is added only to stays in Basecamp Ready homes, which have bike storage, a wash station, a gear room and our gear kit. Riders staying in other homes get the Arranged Stay. Basecamp opens for summer 2027. <a href="/basecamp">How Basecamp works</a>.'),
  ('How much do the packages cost?', 'The Stay is included with every booking. The Arranged Stay is $395 for up to six guests and $595 for seven to twelve. Basecamp is $595 for up to four riders and $100 for each rider after, up to twelve, with shipped bikes built and waiting at $150 per bike. The Private Stay is $1,950 for up to five nights and $295 for each extra night. Each is one fee per booking, for your whole group, not per person.'),
  ('What does the package fee cover?', MONEY + ' You see each price and confirm it in the app before anything is charged.'),
  ('What is the difference between the Arranged Stay and Basecamp?', 'The Arranged Stay plans a trip with some skiing or riding in it: gear sized and waiting, tickets and guides booked, dinners held. Basecamp builds every day around riding or skiing: a route for each rider, shuttles to the trailheads, bikes built and waiting and fuel stocked, in a home with bike storage and a wash station.'),
  ('What is the difference between the local host and a private host?', 'Every stay has a local host you can text from 7am to 10pm, with a reply within 30 minutes. With the Private Stay, one host is assigned to your group for the whole stay and handles everything for you, from the groceries to the chef.'),
  ('Can I upgrade later?', 'Yes. Add a package or a single add-on any time before you arrive, from the link in your booking email. If you move up to the Private Stay, what you paid for the Arranged Stay or Basecamp is credited.'),
  ('What if I cancel a package?', 'Cancel a package up to 14 days before you arrive for a full refund. Inside 14 days the package fee is not refundable, because the planning is under way. Rentals, guides and tickets follow each partner\'s own cancellation policy.'),
  ('Can skis and bikes come to the house?', 'Yes. Our ski concierge sends techs from Durango Ski & Patio to the house to fit everyone on site, with boots a size up and down to try, and collect it from you at the end of your stay: $150 per delivery, plus the shop\'s on-site rental prices. Or pick your gear up at the shop and get 10% off rentals. Bikes are fitted at our partner shop and delivered by us: $95 for up to four bikes and $20 for each bike after, plus the rental. <a href="/bikes">Send your riders\' sizes</a>. Any package books it for you. You pay the shop\'s prices through us, with no markup.'),
  ('Can someone pick us up at the airport?', 'Yes. A local driver meets your flight at the Durango airport, loads your bags and skis, and drives you to the home, with a grocery stop on the way if you want one. We bring you back for your flight home, and the same drivers can take you to Purgatory, Silverton, Ouray or dinner in town. You pay our transport partner\'s own fare through us, with no markup. <a href="/airport">Book an airport ride</a>.'),
  ('Can you set up a fishing trip?', 'Yes. We book a guide for Vallecito Lake, where trophy northern pike and big brown and rainbow trout live, or for fly fishing on a creek, and we can reserve a boat and buy your Colorado fishing licenses ahead of time. You pay the guide\'s own rates through us, with no markup. <a href="/fishing">Plan a fishing trip</a>.'),
  ('When can I book?', 'Our first homes open this winter. Email us your dates and we will hold the first look at our homes for you.')]
POST_LD['/stay'] = '<script type="application/ld+json">' + _json.dumps({"@context": "https://schema.org", "@graph": [
  {"@type": "Service", "@id": SITE + "/stay#service", "name": "Durango trip planning and concierge", "serviceType": "Trip planning", "url": SITE + "/stay", "provider": {"@id": ORG_ID}, "areaServed": {"@type": "City", "name": "Durango, Colorado"},
   "offers": [{"@type": "Offer", "name": "The Arranged Stay, up to 6 guests", "price": "395", "priceCurrency": "USD"}, {"@type": "Offer", "name": "The Arranged Stay, 7 to 12 guests", "price": "595", "priceCurrency": "USD"}, {"@type": "Offer", "name": "Basecamp, up to 4 riders", "price": "595", "priceCurrency": "USD"}, {"@type": "Offer", "name": "Basecamp, each additional rider", "price": "100", "priceCurrency": "USD"}, {"@type": "Offer", "name": "The Private Stay, up to five nights", "price": "1950", "priceCurrency": "USD"}]},
  faq_ld(STAY_FAQ)]}) + '</script>'

stay_body = f'''
  <section class="center" style="padding-bottom:36px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">Your Stay</p>
      <h1 class="display">Every Ophir stay comes with a local host.</h1>
      <hr class="rule">
      <p class="lead">Add anything else in a tap: skis fitted at the house, a guide for the high country, a stocked fridge. Or let us plan all of it.</p>
      <p style="margin-top:28px;display:flex;gap:12px;justify-content:center;flex-wrap:wrap"><a class="btn btn-rust" href="#menu">Build my trip</a> <a class="btn" href="#packages">See the packages</a></p>
    </div>
  </section>

  <section id="menu" style="padding-top:24px">
    <div class="wrap">
      <div class="center reveal" style="margin-bottom:28px">
        <p class="eyebrow">Add to your trip</p>
        <h2 class="display">Pick what you want. We handle the rest.</h2>
      </div>
      {menu_html()}
      <p class="fine center" style="margin-top:22px">{MONEY}</p>
    </div>
  </section>

  <section class="tint" id="packages">
    <div class="wrap">
      <div class="center reveal" style="margin-bottom:36px">
        <p class="eyebrow">Or let us handle all of it</p>
        <h2 class="display">Packages.</h2>
        <p class="lead" style="margin-top:14px">{PER_STAY}</p>
      </div>
      {ladder_html(here=True)}
      {howto_html()}
      <div class="center reveal" style="margin:64px 0 28px"><p class="eyebrow">Side by side</p><h2 class="display">What each package includes.</h2></div>
      {ladder_table()}
      <div class="money reveal">
        <p>{MONEY}</p>
        <p>{CANCEL}</p>
      </div>
    </div>
  </section>
{REQUEST_HTML}

  <div class="wrap" style="margin-top:clamp(48px,6vw,88px)">{photo('hero-fireplace', 'A great room with the fire lit at dusk, ready for arrival')}</div>

  <section>
    <div class="wrap">
      <div class="center reveal" style="margin-bottom:48px"><p class="eyebrow">With the Arranged Stay</p><h2 class="display">How a planned trip unfolds</h2></div>
      <ol class="timeline">{timeline}</ol>
    </div>
  </section>

  <section>
    <div class="wrap split">
      <div class="reveal">{photo('ski', 'Wooden skis against a cabin wall')}</div>
      <div class="reveal">
        <p class="eyebrow">Attention to detail</p>
        <h2 class="display">The small things are the whole thing.</h2>
        <ul class="standard" style="columns:1;margin-top:24px">
          <li>Tomorrow's snow report texted to you the night before</li>
          <li>Each guest's gear labeled with their name</li>
          <li>Your coffee order, already in the kitchen</li>
          <li>Kids' bikes and helmets in the right sizes</li>
          <li>A <a href="/trail-map">trail map</a> marked with the ride we planned for you</li>
          <li>Every preference remembered for your next stay</li>
        </ul>
      </div>
    </div>
  </section>

  <section id="questions">
    <div class="wrap narrow">
      <p class="eyebrow">Questions</p>
      <h2 class="display" style="margin-bottom:24px">Before you come.</h2>
      <div class="faq">{faq_html(STAY_FAQ)}</div>
    </div>
  </section>

  <section class="tint center">
    <div class="wrap narrow">
      <p class="eyebrow reveal">First homes open this winter</p>
      <h2 class="display reveal">Be first for the best dates.</h2>
      <p class="lead reveal">Tell us when you'd like to come, and we'll hold the first look at our homes for you.</p>
      <p class="reveal" style="margin-top:32px"><a class="btn btn-rust" href="mailto:casey@ophirstays.com?subject=First%20dates%20at%20Ophir%20Stays">Request first dates</a></p>
    </div>
  </section>
'''
stay_page = page('Durango Trip Planning, Ski and Bike Concierge · Ophir Stays',
                 'Skis and boots sized and waiting, bikes fitted, the fridge stocked and every table booked before you arrive. Ophir Stays packages for Durango, Colorado.',
                 '/stay', 'stay', stay_body, TRIP_JS)


# ---------------- BASECAMP ----------------
BASECAMP_FAQ = [
  ('What is Basecamp?', 'Two things work together. A Basecamp Ready home has bike storage, a wash station, a gear room and our gear kit, included with the stay. Basecamp is the trip package you add to it, $595 for up to four riders and $100 for each rider after: fuel stocked for every rider, every day routed with shuttles booked, and spares on the shelf, with help getting a broken bike to a local shop. It opens for summer 2027.'),
  ('How much does Basecamp cost?', 'Basecamp is $595 per stay for up to four riders, plus $100 for each rider after, up to twelve. Shipped bikes are $150 per bike, round trip: received, built, tuned, delivered to the house, then packed and shipped home, with shipping billed at cost. Training camps of a week or more are quoted to the group. The package covers our planning, the bike builds and the fuel. Shuttles, guides, rentals and lift tickets are billed at the partner\'s price, with no markup.'),
  ('Can I book Basecamp in any Ophir home?', 'No. Basecamp is added only to Basecamp Ready homes, because the trip depends on the bike storage, wash station and gear room. Riders staying in other Ophir homes get the Arranged Stay, with gear sized and guides booked.'),
  ('What if I cancel?', 'Cancel up to 14 days before you arrive for a full refund of the Basecamp fee. Shuttles, guides and rentals follow each partner\'s own cancellation policy.'),
  ('What is Iron Horse week?', 'The Iron Horse Bicycle Classic is Durango\'s Memorial Day weekend race, a road ride over two mountain passes from Durango to Silverton. Groups come for the race week, and we plan the training rides and the recovery around it.'),
  ('When is the best time to mountain bike the high country near Durango?', 'Mid-July to early October for the San Juan rides above 10,000 feet from Coal Bank and Molas Pass. Start early and be off the ridges by noon. Spring and fall are for the lower trails closer to town.'),
  ('Which high-country rides does Basecamp plan?', 'Seven San Juan routes: <a href="/trails/pass-creek-coal-creek">Pass Creek to Coal Creek</a>, <a href="/trails/pass-creek-engineer-cascade">Engineer Mountain Trail from Pass Creek</a>, <a href="/trails/deer-creek">Deer Creek</a>, <a href="/trails/engine-creek">Engine Creek</a>, <a href="/trails/little-molas-engineer-cascade">Little Molas to Engineer Mountain</a>, the <a href="/trails/blackhawk-loop">Blackhawk Pass Loop</a> and the <a href="/trails/little-molas-hermosa-corral-draw">Colorado Trail from Little Molas to Hermosa</a>, from 7.8 to 52.7 miles. Closer to town there are <a href="/trails">ten Durango rides</a> for arrival and rest days.'),
  ('Do the rides need a shuttle?', 'Most do. Pass Creek to Coal Creek and the Blackhawk Pass Loop are loops back to the car. The other five are point to point, and we book the shuttle with a licensed local shuttle company.'),
  ('What does a Basecamp Ready home have?', 'A garage or locked bike storage, a wash station, a gear room and our Basecamp gear kit: a gear wall, a repair stand and pump, a Tailwind shelf and a route map. It comes with the stay, no package needed. Basecamp Ready homes are in Durango, the Animas Valley or up toward Purgatory.'),
  ('Does Basecamp offer guided backcountry skiing?', 'Yes, always with certified, permitted mountain guides, with Purgatory for the rest days.'),
  ('How far ahead should a group book?', 'Most groups book three months ahead. Spring and fall camps fill first.')]
POST_LD['/basecamp'] = '<script type="application/ld+json">' + _json.dumps({"@context": "https://schema.org", "@graph": [
  {"@type": "Service", "@id": SITE + "/basecamp#service", "name": "Ophir Basecamp", "serviceType": "Mountain bike and ski trip planning", "url": SITE + "/basecamp", "provider": {"@id": ORG_ID},
   "description": "Durango homes set up for riders and skiers, with San Juan high-country routes planned, shuttles booked, fuel stocked and repairs handled.",
   "areaServed": [{"@type": "City", "name": "Durango, Colorado"}, {"@type": "Place", "name": "San Juan Mountains, Colorado"}],
   "offers": [{"@type": "Offer", "name": "Basecamp, up to 4 riders", "price": "595", "priceCurrency": "USD"}, {"@type": "Offer", "name": "Basecamp, each additional rider", "price": "100", "priceCurrency": "USD"}, {"@type": "Offer", "name": "Bike service, per bike round trip", "price": "150", "priceCurrency": "USD"}]},
  faq_ld(BASECAMP_FAQ)]}) + '</script>'

basecamp_body = f'''
  <section class="center" style="padding-bottom:48px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">Ophir Basecamp</p>
      <h1 class="display">Come to ride. We handle everything else.</h1>
      <hr class="rule">
      <p class="lead">Every day planned, your fuel stocked, and your own bikes built and waiting. Basecamp is our trip package for riders and skiers, added to a stay in a Basecamp Ready home.</p>
      <p style="margin-top:14px;color:var(--muted)">$595 for up to 4 riders, $100 for each rider after. Everything in the <a href="/stay#packages" style="color:inherit">Arranged Stay</a>, plus everything below.</p>
      <p style="margin-top:28px;display:flex;gap:12px;justify-content:center;flex-wrap:wrap"><a class="btn btn-rust" href="#inquire">Plan a trip</a> <a class="btn" href="#rides">See the rides</a></p>
      <p class="fine">Basecamp opens for summer 2027. Tell us your trip now and we'll plan it with you.</p>
    </div>
  </section>

  <section style="padding:0 0 clamp(48px,6vw,88px)">
    <div class="wrap reveal"><div class="photo wide"><img src="/assets/photos/library/high-country-crew.jpg" alt="Four riders crossing golden tundra toward red and orange San Juan peaks" loading="lazy"></div></div>
  </section>

  <section style="padding-top:0">
    <div class="wrap split">
      <div class="reveal"><div class="photo tall"><video class="bg-video" src="/assets/video/lizard-head-pan.mp4" poster="/assets/video/lizard-head-pan.jpg" autoplay muted loop playsinline preload="metadata" aria-label="Pan from Lizard Head across fall high country to a parked bike and the San Juan peaks"></video></div></div>
      <div class="reveal">
        <p class="eyebrow">Basecamp Ready · the home</p>
        <h2 class="display" style="font-size:clamp(30px,3.4vw,42px)">Set up for riders. Included with the stay.</h2>
        <ul class="standard" style="grid-template-columns:1fr;columns:1;margin-top:18px">
          <li>A garage or locked bike storage</li>
          <li>A wash station and a gear room</li>
          <li>Our gear kit: gear wall, repair stand and pump, Tailwind shelf, route map</li>
          <li>In town, the Animas Valley or up toward Purgatory</li>
        </ul>
        <p class="eyebrow" style="margin-top:36px">Basecamp · the trip, $595</p>
        <h2 class="display" style="font-size:clamp(30px,3.4vw,42px)">What the package adds.</h2>
        <ul class="standard" style="grid-template-columns:1fr;columns:1;margin-top:12px">
          <li><b>Fuel stocked.</b> Tailwind, bars and recovery drinks for every rider, for up to five days, on the shelf when you walk in.</li>
                    <li><b>Every day routed.</b> Rides matched to each rider, GPX files before you arrive, shuttles booked with licensed local companies.</li>
          <li><b>Spares on the shelf.</b> Tubes, sealant, plugs, chain lube and a shock pump, at no charge. If something breaks past a trailside fix, we get the bike to a local shop.</li>
          <li><b>Rentals to the door.</b> Renting instead? Bikes or skis are fitted and delivered to the house, billed at the shop's price.</li>
          <li><b>Your bikes, waiting. $150 a bike.</b> Ship them ahead. We build and tune them, check the tires, have them in the garage when you arrive, then pack and ship them home. Shipping at cost.</li>
        </ul>
        <p class="fine">Basecamp is added only to stays in Basecamp Ready homes. Riders in other Ophir homes get the Arranged Stay.</p>
      </div>
    </div>
  </section>

  <section class="tint" id="rides">
    <div class="wrap" style="max-width:980px">
      <div class="reveal center"><p class="eyebrow">The high country</p><h2 class="display">The San Juan rides we plan.</h2>
      <p class="lead" style="margin:18px auto 0;max-width:640px">Above 10,000 feet, from Coal Bank and Molas Pass. Ridden from mid-July to early October, started early, off the ridges by noon.</p></div>
      <table class="data wrap rides reveal" style="margin-top:36px"><thead><tr><th scope="col">Ride</th><th scope="col">Miles</th><th scope="col">Climbing</th><th scope="col">High point</th><th scope="col">Shuttle</th></tr></thead><tbody><tr><th scope="row"><a class="link" href="/trails/pass-creek-coal-creek">Pass Creek to Coal Creek</a></th><td>7.8</td><td>1,714 ft</td><td>11,884 ft</td><td>No, loop</td></tr><tr><th scope="row"><a class="link" href="/trails/pass-creek-engineer-cascade">Engineer Mountain Trail from Pass Creek</a></th><td>8.2</td><td>1,083 ft</td><td>11,731 ft</td><td>Yes</td></tr><tr><th scope="row"><a class="link" href="/trails/deer-creek">Deer Creek</a></th><td>8.6</td><td>1,558 ft</td><td>11,931 ft</td><td>Yes</td></tr><tr><th scope="row"><a class="link" href="/trails/engine-creek">Engine Creek</a></th><td>13.2</td><td>1,649 ft</td><td>11,802 ft</td><td>Yes</td></tr><tr><th scope="row"><a class="link" href="/trails/little-molas-engineer-cascade">Little Molas to Engineer Mountain</a></th><td>17.9</td><td>2,449 ft</td><td>12,190 ft</td><td>Yes</td></tr><tr><th scope="row"><a class="link" href="/trails/blackhawk-loop">Blackhawk Pass Loop</a></th><td>25.7</td><td>3,901 ft</td><td>11,992 ft</td><td>No, loop</td></tr><tr><th scope="row"><a class="link" href="/trails/little-molas-hermosa-corral-draw">Colorado Trail: Little Molas to Hermosa</a></th><td>52.7</td><td>6,675 ft</td><td>12,494 ft</td><td>Yes</td></tr></tbody></table>
      <div class="grid3 reveal" style="margin-top:36px">
        <div class="photo"><img src="/assets/photos/library/ridge-crew.jpg" alt="A rider descending a golden ridge as three others crest behind" loading="lazy"></div>
        <div class="photo"><img src="/assets/photos/library/engineer-climb.jpg" alt="A rider climbing meadow singletrack toward Engineer Mountain" loading="lazy"></div>
        <div class="photo"><img src="/assets/photos/library/scree-traverse.jpg" alt="A rider on red-dirt singletrack beside a huge scree slope" loading="lazy"></div>
      </div>
      <p class="fine">Closer to town: <a class="link" href="/trails">ten Durango rides</a> for arrival day and rest days. Trail data © OpenStreetMap contributors.</p>
    </div>
  </section>

  <section>
    <div class="wrap split">
      <div class="reveal">
        <p class="eyebrow">A sample week</p>
        <h2 class="display">Five days in July.</h2>
        <ol class="days" style="list-style:none;padding:0;margin:28px 0 0">
          <li><b>Day 1</b> Arrive, spin Telegraph and Sidewinder in town. 8.6 miles at 6,600 feet to settle in.</li>
          <li><b>Day 2</b> Pass Creek to Coal Creek from Coal Bank Pass. 7.8 miles, 1,700 feet, back to the car.</li>
          <li><b>Day 3</b> Engine Creek. 13 miles, mostly down, shuttle back from Cascade.</li>
          <li><b>Day 4</b> Rest. The river, a massage, an early dinner.</li>
          <li><b>Day 5</b> Little Molas to Engineer Mountain. 18 miles, 12,190 feet high, shuttled to Molas Pass.</li>
        </ol>
        <p class="fine">Every plan moves with the forecast and the group. Riders new to altitude start lower.</p>
      </div>
      <div class="reveal"><div class="photo tall"><video class="bg-video" src="/assets/video/tundra-ride.mp4" poster="/assets/video/tundra-ride.jpg" autoplay muted loop playsinline preload="metadata" aria-label="Red-dirt tundra ridge under blue sky with the Needle Mountains on the horizon"></video></div></div><script>if(matchMedia('(prefers-reduced-motion:reduce)').matches){{document.querySelectorAll('.bg-video').forEach(function(v){{v.removeAttribute('autoplay');v.pause();}});}}</script>
    </div>
  </section>

  <section class="tint">
    <div class="wrap">
      <div class="reveal center"><p class="eyebrow">Who it's for</p><h2 class="display">Built for groups who come to move.</h2></div>
      <div class="grid3" style="margin-top:44px">
        <div class="reveal">{photo('basecamp-trail', 'Singletrack across a green alpine meadow toward Engineer Mountain')}<h3 style="margin-top:18px">Bike trip crews</h3><p style="color:var(--muted);margin-top:8px">Four to eight riders, four to seven nights. Spring in the desert-edge trails, summer up high, fall in the aspens.</p></div>
        <div class="reveal">{photo('basecamp-notch', 'A rocky notch high in the San Juans looking down a forested valley')}<h3 style="margin-top:18px">Training camps</h3><p style="color:var(--muted);margin-top:8px">Clubs and teams training at altitude. A quiet house, big volume, fuel and recovery handled.</p></div>
        <div class="reveal"><div class="photo"><img src="/assets/photos/basecamp-backcountry.jpg" alt="Four backcountry skiers skinning across a meadow beneath snow-covered San Juan peaks" loading="lazy"></div><h3 style="margin-top:18px">Guided backcountry skiing</h3><p style="color:var(--muted);margin-top:8px">San Juan powder, always with certified, permitted mountain guides. Purgatory on the rest days, skis tuned and boots dry.</p></div>
      </div>
    </div>
  </section>

  <section id="gear">
    <div class="wrap">
      <div class="reveal center" style="max-width:720px;margin:0 auto 48px"><p class="eyebrow">Your gear, waiting</p><h2 class="display">Ship it ahead. It's ready when you land.</h2>
        <p class="lead">Bring your own bike, clubs or skis without carrying them through the airport. We receive them in Durango, get them trip-ready and have them at the house before you arrive.</p></div>
      <ol class="hx-steps reveal">
        <li><b>Ship it to us.</b><span>After you book, we send our Durango receiving address and an easy shipping link. Ship a week ahead.</span></li>
        <li><b>We build it.</b><span>Bikes are built and tuned by a local mechanic: your pedals on, suspension set to your weight, tires set for Durango dirt. Skis are tuned and waxed. Clubs are checked and stored.</span></li>
        <li><b>It's at the house.</b><span>Leaning in the garage when you walk in, with a pump, a stand and the day's route.</span></li>
        <li><b>We send it home.</b><span>On your last day we pack it, ship it and text you the tracking number.</span></li>
      </ol>
      <p class="center fine reveal" style="margin-top:28px">$150 per bike, round trip, with shipping billed at cost. Clubs and skis are priced per item.</p>
    </div>
  </section>

  <section style="padding:44px 0;background:var(--charcoal);color:#ECE4D3">
    <div class="wrap narrow center reveal">
      <p class="eyebrow" style="color:#E08A5C">For owners</p>
      <p class="lead" style="color:#ECE4D3;margin-top:10px">Own a home in town, the Animas Valley or up toward Purgatory? We're seeking five Basecamp Ready homes for 2027. <a class="link" style="color:#fff" href="/owners#basecamp">See if yours qualifies</a></p>
    </div>
  </section>

  <section>
    <div class="wrap narrow center reveal">
      <p class="eyebrow">Pricing</p>
      <h2 class="display">$595 per stay.</h2>
      <p class="lead" style="margin-top:18px">For up to four riders, plus $100 for each rider after, up to twelve. Shipped bikes are $150 each, round trip. Training camps of a week or more are quoted to the group.</p>
      <p style="margin-top:18px;color:var(--muted)">The package covers our planning, the bike builds and the fuel. Shuttles, guides, rentals and lift tickets are billed at the partner's price, with no markup. Guided rides and backcountry days are led by permitted, certified guide services.</p>
      <p class="fine">{CANCEL}</p>
      <p style="margin-top:22px"><a class="link" href="/stay#packages">Compare all four packages</a></p>
    </div>
  </section>

  <section id="questions">
    <div class="wrap narrow">
      <p class="eyebrow">Questions</p>
      <h2 class="display" style="margin-bottom:24px">Before you plan.</h2>
      <div class="faq">{faq_html(BASECAMP_FAQ)}</div>
    </div>
  </section>

  <section class="tint" id="inquire">
    <div class="wrap split top">
      <div class="reveal">
        <p class="eyebrow">Plan a trip</p>
        <h2 class="display">Tell us about your group.</h2>
        <p class="lead">Casey reads every one and replies within a day with a first plan and the homes that fit.</p>
        <p class="fine">Spring and fall camps fill first. Most groups book three months ahead.</p>
      </div>
      <div class="reveal" id="bc-box">
        <form class="form" id="bc-form" novalidate>
          <div class="field"><label for="b-name">Your name</label><input id="b-name" name="name" autocomplete="name" required></div>
          <div class="field"><label for="b-email">Email</label><input id="b-email" name="email" type="email" autocomplete="email" required></div>
          <div class="field"><label for="b-phone">Phone</label><input id="b-phone" name="phone" type="tel" autocomplete="tel"></div>
          <div class="field"><label for="b-type">The trip</label><select id="b-type" name="trip_type"><option value="bike">Bike trip</option><option value="camp">Training camp</option><option value="iron_horse">Iron Horse Bicycle Classic (Memorial Day weekend)</option><option value="ski">Ski trip</option><option value="other">Something else</option></select></div>
          <div class="field"><label for="b-size">Group size</label><select id="b-size" name="group_size"><option>2 to 4</option><option selected>5 to 8</option><option>9 to 12</option><option>13 or more</option></select></div>
          <div class="field"><label for="b-level">Riding level</label><select id="b-level" name="level"><option value="mixed">Mixed</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option><option value="expert">Expert or racing</option></select></div>
          <div class="field full"><label for="b-when">When</label><input id="b-when" name="dates" placeholder="Dates, or a month and how many nights" required></div>
          <div class="field full"><label for="b-notes">Anything else</label><textarea id="b-notes" name="notes" placeholder="The rides you have in mind, e-bikes, kids, a race you're training for"></textarea></div>
          <div class="hp" aria-hidden="true"><input name="website" tabindex="-1" autocomplete="off"></div>
          <div class="field full"><button class="btn btn-rust" type="submit">Send my trip</button><p class="form-status" role="status" aria-live="polite"></p></div>
        </form>
        <div class="thanks" tabindex="-1"><h3>Thank you.</h3><p style="color:var(--muted);margin-top:8px">Your trip is with Casey. Expect a first plan within a day.</p></div>
      </div>
    </div>
  </section>
'''
BASECAMP_JS = '''
<script>
(function(){
  var f=document.getElementById('bc-form'),st=f.querySelector('.form-status');
  f.addEventListener('submit',async function(e){
    e.preventDefault();st.className='form-status';
    var miss=[].filter.call(f.querySelectorAll('[required]'),function(i){return !i.value.trim()});
    if(miss.length){st.textContent='Please add your name, email and when you want to come.';st.classList.add('err');miss[0].focus();return}
    if(!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(f.email.value)){st.textContent='Please check your email address.';st.classList.add('err');f.email.focus();return}
    var btn=f.querySelector('button');btn.disabled=true;btn.textContent='Sending…';
    try{var r=await fetch('/api/basecamp',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.fromEntries(new FormData(f)))});if(!r.ok)throw 0;
      var bx=document.getElementById('bc-box');bx.classList.add('sent');bx.querySelector('.thanks').focus();
    }catch(_){st.textContent='Something went wrong. Please email casey@ophirstays.com and we\\'ll reply today.';st.classList.add('err');btn.disabled=false;btn.textContent='Send my trip'}
  });
})();
</script>'''
basecamp_page = page('Durango Mountain Bike and Ski Trips, Planned · Ophir Basecamp',
  'Ophir Basecamp: Durango homes set up for riders and skiers. San Juan high-country routes planned, shuttles booked, fuel stocked, repairs handled.',
  '/basecamp', 'basecamp', basecamp_body, BASECAMP_JS, image='/assets/photos/basecamp-hero.jpg')

# ---------------- ABOUT ----------------
about_body = f'''
  <section class="center" style="padding-bottom:56px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">About</p>
      <h1 class="display">Run from here. Not from a call center.</h1>
      <hr class="rule">
    </div>
  </section>
  <section style="padding-top:0">
    <div class="wrap split">
      <div class="reveal">{photo('casey', 'Casey Roberts laughing as he opens a bottle of champagne in the mountains', 'photo tall')}</div>
      <div class="reveal">
        <p class="eyebrow">The founder</p>
        <h2 class="display">Casey Roberts</h2>
        <p class="lead">I came to Durango in 2003 to play soccer at Fort Lewis College, won a national championship there in 2005, raced on the Fort Lewis cycling team, and never left.</p>
        <p style="color:var(--muted);margin-top:20px">Twenty-three years later I'm an orthopedic PA-C here and a dad. I founded Durango Bike Project, a coffee and bike shop, and spent years sending visitors to the right trail, the right river and the right table.</p>
        <p style="color:var(--muted);margin-top:20px">Ophir Stays is that same work, done properly: a small number of beautiful homes, cared for by people who live here, with every guest's trip planned by someone who knows this place. When you call, you get me.</p>
        <div class="facts"><div><b>23</b><span>years in Durango</span></div><div><b>25</b><span>homes, at most</span></div><div><b>30</b><span>minutes to a real reply</span></div></div>
      </div>
    </div>
  </section>
  <section style="padding-top:0">
    <div class="wrap">
      <p class="eyebrow reveal">Local since 2003</p>
      <div class="reveal" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px;margin-top:18px">
        <figure style="margin:0">{photo('casey-soccer', 'Casey and his son on the Fort Lewis College soccer field after a game', 'photo tall')}<figcaption class="fine" style="margin-top:10px">Back on the Fort Lewis pitch, where it started in 2003.</figcaption></figure>
        <figure style="margin:0">{photo('casey-cx', 'Casey racing cyclocross on a frosty course in Durango', 'photo tall')}<figcaption class="fine" style="margin-top:10px">Racing cyclocross in Durango.</figcaption></figure>
        <figure style="margin:0">{photo('casey-trout', 'Casey holding a brown trout on a drift boat', 'photo tall')}<figcaption class="fine" style="margin-top:10px">A brown trout from a day on the river.</figcaption></figure>
      </div>
    </div>
  </section>
  <section id="give">
    <div class="wrap">
      <div class="center reveal" style="max-width:720px;margin:0 auto 40px">
        <p class="eyebrow">Ophir in Durango</p>
        <h2 class="display">$10 from every stay stays in Durango.</h2>
        <hr class="rule">
        <p class="lead">It comes from our fee, never the owner's. After booking, each guest chooses where their $10 goes.</p>
      </div>
      <div class="give reveal">
        <a class="cause" href="https://www.durangotrails.org" rel="noopener" target="_blank"><span class="mk">Trails</span><h3>Durango Trails</h3><p>The nonprofit that builds and cares for the singletrack our guests ride, from Horse Gulch to Animas Mountain.</p><span class="link">durangotrails.org</span></a>
        <a class="cause" href="https://www.asadurango.com" rel="noopener" target="_blank"><span class="mk">Mountain</span><h3>Adaptive Sports Association</h3><p>Ski and outdoor programs at Purgatory for people with disabilities, for more than forty years.</p><span class="link">asadurango.com</span></a>
        <a class="cause" href="https://swhousingsolutions.com" rel="noopener" target="_blank"><span class="mk">Home</span><h3>Housing Solutions for the Southwest</h3><p>Helping local families find and keep a home in La Plata County, where housing is the hardest thing to find.</p><span class="link">swhousingsolutions.com</span></a>
      </div>
      <div class="split top reveal" style="margin-top:48px;gap:40px">
        <div><h3 class="display" style="font-size:26px">Spent here, too</h3><p style="color:var(--muted)">Our cleaners, handymen, guides, shops, coffee and restaurants are local, and paid fairly. Each year we publish how much of every booking dollar stayed in La Plata County.</p></div>
        <div><h3 class="display" style="font-size:26px">Given so far</h3><p style="color:var(--muted)">Our first donations go out with our first guest stays, and we'll post each one here as it happens. We volunteer at Durango Trails work days, and owners and returning guests are welcome to join us.</p></div>
      </div>
    </div>
  </section>
  <section class="tint">
    <div class="wrap split">
      <div class="reveal">
        <p class="eyebrow">The name</p>
        <h2 class="display">Why Ophir</h2>
        <p class="lead">Ophir was the legendary land of gold. Miners carried the name into the San Juans and gave it to a town and a high pass between the peaks. They came looking for riches and found something better. We named our homes for that feeling.</p>
      </div>
      <div class="reveal">{photo('ophir', 'Ice Lake Basin in the San Juans near Ophir')}</div>
    </div>
  </section>
  <section class="center">
    <div class="wrap narrow">
      <h2 class="display reveal">Own a home in Durango?</h2>
      <p class="lead reveal">See what it could earn, and whether it belongs in the Collection.</p>
      <p class="reveal" style="margin-top:32px"><a class="btn btn-rust" href="/owners#estimate">Get your free estimate</a></p>
    </div>
  </section>
'''
about = page('About Casey Roberts, Durango Local · Ophir Stays', 'Ophir Stays is locally owned and run from Durango, Colorado, by Casey Roberts, a Durango local of twenty-three years.', '/about', 'about', about_body)

# ---------------- JOURNAL ----------------
journal_body = f'''
  <section class="center" style="padding-bottom:56px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">The Journal</p>
      <h1 class="display">Notes from Durango.</h1>
      <hr class="rule">
      <p class="lead">Where to ride, ski, eat and slow down, from people who live here. And, for owners, what it takes to run a mountain home well.</p>
    </div>
  </section>
  <section style="padding-top:0">
    <div class="wrap grid3">
      <a class="card reveal" href="/journal/durango-rides">{photo('journal-1', 'Singletrack below Engineer Mountain', 'ph')}<p class="post-meta">Ride</p><h3>Five rides that show you Durango</h3><p>From a first lap at Horse Gulch to a long day on Hermosa Creek.</p><span class="link">Read</span></a>
      <a class="card reveal" href="/trails"><div class="ph"><img src="/assets/routes/telegraph-sidewinder.jpg" alt="Map of the Telegraph and Sidewinder mountain bike route, Durango" loading="lazy"></div><p class="post-meta">Ride</p><h3>Durango mountain bike routes</h3><p>Ten rides from town with maps, elevation profiles and free GPX downloads.</p><span class="link">Ride</span></a>
      <a class="card reveal" href="/trail-map"><div class="ph"><img src="/assets/trail-map-web.jpg?v=2" alt="Ophir Stays Durango mountain bike trail map" loading="lazy" style="object-position:top"></div><p class="post-meta">Ride</p><h3>Durango trail map</h3><p>Every trail system around town on one free, printable map.</p><span class="link">Open the map</span></a>
      <a class="card reveal" href="/journal/where-to-eat-durango">{photo('coffee', 'A latte at a Durango café table', 'ph')}<p class="post-meta">Eat</p><h3>Where to eat in Durango, from a local</h3><p>Thirteen places, sorted by the night you're having: a special dinner, a date, friends, kids, or lunch on the run.</p><span class="link">Read</span></a>
      <a class="card reveal" href="/journal/durango-second-home-winter-checklist">{lib_card('purg-storm-over-valley', 'A winter storm over the valley below Purgatory')}<p class="post-meta">Owners</p><h3>Leaving your Durango second home for the winter</h3><p>Heat, water, snow and vents, the insurance question, and what to look for in a home watch service.</p><span class="link">Read</span></a>
      <a class="card reveal" href="/journal/durango-home-earnings">{photo('journal-3', 'Gold aspens below Mount Sneffels', 'ph')}<p class="post-meta">Owners</p><h3>What a Durango vacation home earns, and what decides it</h3><p>Three data firms, three answers. What the numbers say, and the five things that separate the top homes.</p><span class="link">Read</span></a>
      <a class="card reveal" href="/journal/switch-rental-managers-durango">{photo('hero-fireplace', 'A great room with the fire lit in a Durango home', 'ph')}<p class="post-meta">Owners</p><h3>How to switch rental managers in Durango</h3><p>Your contract, booked stays, reviews, keys and taxes, on a 30 to 60 day timeline.</p><span class="link">Read</span></a>
      <a class="card reveal" href="/journal/la-plata-county-short-term-rental-permit">{photo('home-1', 'A mountain home in La Plata County', 'ph')}<p class="post-meta">Owners</p><h3>La Plata County rental permits, step by step</h3><p>No county permit yet. What you do need, and what may change in 2027.</p><span class="link">Read</span></a>
      <a class="card reveal" href="/journal/durango-short-term-rental-rules">{photo('ophir', 'Ice Lake Basin in the San Juans near Ophir', 'ph')}<p class="post-meta">Owners</p><h3>Can you rent your Durango home short-term?</h3><p>City permits, county taxes and the HOA question, in plain English.</p><span class="link">Read</span></a>
    </div>
  </section>
'''
journal = page('Durango Guides and Owner Notes · The Journal · Ophir Stays', 'Guides to riding, skiing, eating and slowing down in Durango, Colorado, plus notes for mountain-home owners.', '/journal', 'journal', journal_body)

post_body = f'''
  <section style="padding-bottom:40px">
    <div class="wrap narrow center reveal">
      <p class="eyebrow">Ride</p>
      <h1 class="display">Five rides that show you Durango</h1>
      <p class="post-meta">By Casey Roberts</p>
    </div>
  </section>
  <div class="wrap">{photo('rides', 'Riders resting on a sandstone point above Durango at dusk')}</div>
  <section style="padding-top:56px">
    <div class="wrap narrow article">
      <p>Durango has more good singletrack within a few minutes of town than most places have in a whole county. These are the five rides we send guests on first, from an easy shakeout to a full day out.</p>
      <figure style="margin:32px 0"><a href="/trail-map"><img src="/assets/trail-map-web.jpg?v=2" alt="Ride Durango: an Ophir Stays map of the trail systems around Durango, Colorado" loading="lazy" style="width:100%;height:auto;display:block;border:1px solid var(--line)"></a><figcaption class="fine" style="margin-top:10px">Our trail map of Durango. <a href="/trail-map">Open the full-size map</a> or <a href="/assets/ophir-durango-trail-map.pdf" download>download the PDF</a>.</figcaption></figure>
      <h2>1. Horse Gulch</h2>
      <p>Minutes from Main Avenue, a web of flowing trails through piñon and juniper. The right first ride: short loops, big views back over town, and easy to extend when your legs feel good.</p>
      <div class="pgrid pgrid-2" style="margin:8px 0 28px">{ptile(RBY['meadow-loop'])}{ptile(RBY['telegraph-sidewinder'])}</div>
      <h2>2. Animas Mountain</h2>
      <p>A steady climb on the north edge of town to views straight down the Animas Valley. Rocky in places, rewarding all the way. Go early in summer.</p>
      <div class="pgrid pgrid-1" style="margin:8px 0 28px">{ptile(RBY['animas-mountain-loop'])}</div>
      <h2>3. Log Chutes</h2>
      <p>Cool forest riding up Junction Creek Road, with smooth climbs and fun descents. A favorite on hot afternoons when town is baking.</p>
      <div class="pgrid pgrid-1" style="margin:8px 0 28px">{ptile(RBY['log-chutes'])}</div>
      <h2>4. The Colorado Trail from Junction Creek</h2>
      <p>The start, or the finish, of a 500-mile trail to Denver. Ride out and back as far as you like through some of the prettiest forest near town.</p>
      <h2>5. Hermosa Creek</h2>
      <p>The big one: a long day along a mountain creek, best done as a shuttle. We arrange the drop-off and have lunch packed.</p>
      <p style="margin-top:40px"><a href="/trails"><b>See all ten Durango routes with maps and GPX</b></a></p>
      <p>Staying with Ophir? Bikes are sized to each rider and delivered to the house, and we'll match the ride to the weather and your legs.</p>
    </div>
  </section>
'''
post = page('Five rides that show you Durango · The Journal · Ophir Stays',
            'The five Durango mountain bike rides we send guests on first: Horse Gulch, Animas Mountain, Log Chutes, the Colorado Trail and Hermosa Creek.',
            '/journal/durango-rides', 'journal', post_body)



post3_body = f'''
  <section style="padding-bottom:40px">
    <div class="wrap narrow center reveal">
      <p class="eyebrow">Eat</p>
      <h1 class="display">Where to eat in Durango, from a local</h1>
      <p class="post-meta">By Casey Roberts · October 2026</p>
    </div>
  </section>
  <div class="wrap">{photo('hero-coffee', 'A latte and pastry by the fire in a mountain café')}</div>
  <section style="padding-top:56px">
    <div class="wrap narrow article">
      <p><strong>I bartended at some of Durango’s best restaurants before PA school, and I’ve spent twenty-three years eating my way down Main Avenue. These are the thirteen places I send friends, sorted by the night you’re having.</strong></p>
      <p>A note on timing: summer weekends and Christmas week fill early everywhere on this list. Book a week or more ahead, or ask us and we’ll hold the table.</p>
      <h2>A night to remember</h2>
      <p><strong><a href="https://www.eolusdurango.com/" rel="noopener">Eolus Bar &amp; Dining</a></strong> <span class="fine">· 919 Main Ave</span><br>New American cooking and one of the few covered rooftops downtown, with the mountains in view. The pick for an anniversary. Book ahead.</p>
      <p><strong><a href="https://www.serafinassteakhouse.com/" rel="noopener">Serafina&#x27;s Steakhouse</a></strong> <span class="fine">· 144 E 9th St</span><br>The newest serious steakhouse in town, from the people behind Chimayo. A player piano, an intimate bar, and steak and seafood done properly. Open Thursday to Monday; reserve by phone.</p>
      <p><strong><a href="https://636mainave.com/" rel="noopener">636 Main Ave</a></strong> <span class="fine">· 636 Main Ave</span><br>The old Ken &amp; Sue&#x27;s, still one of the most reliable dinners on Main. Contemporary American with Asian touches and a good patio. Dinner only; book on Tock.</p>
      <h2>Date night</h2>
      <p><strong><a href="https://www.perbaccodurango.com/" rel="noopener">Perbacco Cucina Italiana</a></strong> <span class="fine">· 505 Main Ave</span><br>Classic pastas and risotto in a warm room on lower Main. Quiet enough to talk, good enough to come back. Reserve on OpenTable.</p>
      <p><strong><a href="https://www.primidurango.com/" rel="noopener">PRIMI Pasta &amp; Wine Bar</a></strong> <span class="fine">· 1201 Main Ave</span><br>Small, handmade pasta and an Italian wine list on north Main, with a patio when it’s warm. Call ahead; it fills up.</p>
      <p><strong><a href="https://elmorotavern.com/" rel="noopener">El Moro Spirits &amp; Tavern</a></strong> <span class="fine">· 945 Main Ave</span><br>Serious cocktails in a historic saloon building, with a gastropub menu to match. Book on weekends. Weekend brunch is worth knowing about.</p>
      <h2>Out with friends</h2>
      <p><strong><a href="https://eastbysouthwest.com/" rel="noopener">East by Southwest</a></strong> <span class="fine">· 160 E College Dr</span><br>Sushi and Pan-Asian plates, a sake lounge and a strong happy hour. The best option in town when someone at the table eats vegetarian or vegan.</p>
      <p><strong><a href="https://www.chimayodurango.com/" rel="noopener">Chimayo Stone Fired Kitchen</a></strong> <span class="fine">· 862 Main Ave</span><br>Stone-fired ovens, a long bar, a patio and a chef’s counter if you like to watch the kitchen. Lively without being loud.</p>
      <h2>With kids</h2>
      <p><strong><a href="http://www.fireduppizzeria.com" rel="noopener">Fired Up Pizzeria</a></strong> <span class="fine">· 735 Main Ave</span><br>Wood-fired Neapolitan pizza in a big room that handles families easily, with a rooftop patio in summer. Lunch is the calm time.</p>
      <p><strong><a href="https://www.carverbrewing.com" rel="noopener">Carver Brewing Co.</a></strong> <span class="fine">· 1022 Main Ave</span><br>Durango’s original brewery, pouring since 1988. Beer garden, a menu for everyone, open from breakfast to dinner. Walk in.</p>
      <p><strong><a href="https://www.steamworksbrewing.com" rel="noopener">Steamworks Brewing Co.</a></strong> <span class="fine">· 801 E 2nd Ave</span><br>Big, busy and happy to seat a group of twelve with three kids under ten. Brewpub food, a patio and parking.</p>
      <h2>Quick and good</h2>
      <p><strong><a href="https://ziataqueria.com/" rel="noopener">Zia Taqueria</a></strong> <span class="fine">· 2977 Main Ave and 400 S Camino del Rio</span><br>Counter service, burritos and tacos made from scratch, fast and cheap. A kids’ menu and two locations.</p>
      <p><strong><a href="https://rgpswraps.com/" rel="noopener">RGP&#x27;s Flame Grilled Wraps</a></strong> <span class="fine">· 835 Main Ave</span><br>Flame-grilled wraps at a weekday lunch counter downtown. Closed weekends, and not a dinner spot, but a great lunch.</p>
      <h2>Staying with Ophir?</h2>
      <p>Tell us what you’re in the mood for before you arrive. We book the tables, match them to your days, and with the Arranged Stay, a drink per guest is on us at one dinner.</p>
      <p style="margin-top:32px"><a class="btn btn-rust" href="/stay">See how a stay works</a></p>
      <p class="fine" style="margin-top:40px">Details checked October 2026. Hours change with the season, so check with the restaurant before you go. No restaurant paid to be on this list.</p>
    </div>
  </section>
'''
post3 = page('Best Restaurants in Durango, CO: Where a Local Eats (2026) · Ophir Stays',
             'Thirteen Durango restaurants a local recommends, by occasion: special dinners at Eolus, date night at Perbacco, pizza with kids at Fired Up, burritos at Zia.',
             '/journal/where-to-eat-durango', 'journal', post3_body)


post4_body = f"""
  <section style="padding-bottom:40px">
    <div class="wrap narrow center reveal">
      <p class="eyebrow">Owners</p>
      <h1 class="display">Can you rent your Durango home short-term? The rules, city and county</h1>
      <p class="post-meta">By Casey Roberts · October 2026</p>
    </div>
  </section>
  <div class="wrap">{photo('ophir', 'Ice Lake Basin in the San Juan Mountains near Ophir')}</div>
  <section style="padding-top:56px">
    <div class="wrap narrow article">
      <p><strong>It depends on one line on a map. Inside Durango city limits, short-term rentals need a city permit, and in the main residential zones those permits are capped and full. In unincorporated La Plata County, there is no county rental permit: you register to collect taxes, follow the county's good-neighbor guidelines, and check your HOA.</strong></p>
      <p>Here is what each side requires as of October 2026, and the questions to answer before you list.</p>

      <h2>Inside Durango city limits</h2>
      <p>The city regulates any stay of 1 to 29 nights. You need a Limited Use Permit before you advertise, plus a city business license, and you collect and remit the city's lodgers' and sales taxes.</p>
      <div class="table-wrap"><table class="data">
        <thead><tr><th scope="col">Zone</th><th scope="col">Permits allowed</th><th scope="col">Active</th><th scope="col">Waitlist</th></tr></thead>
        <tbody>
          <tr><th scope="row">EN-1 (established neighborhood)</th><td>22</td><td>21</td><td>26</td></tr>
          <tr><th scope="row">EN-2 (established neighborhood)</th><td>17</td><td>17</td><td>11</td></tr>
          <tr><th scope="row">Central Business, Mixed-Use, some Planned Developments</th><td>Set per development</td><td>87</td><td>Not published</td></tr>
        </tbody>
      </table></div>
      <p class="fine">Source: City of Durango, Vacation Rental Information, checked October 2026. About 125 permits are active citywide.</p>
      <p>Three things catch owners out. Permits don't transfer: a sale automatically ends the permit, so a buyer starts at the back of the line. In the EN zones, a second rental on the same block face needs Planning Commission approval and a third isn't allowed. And stays of 30 nights or more aren't regulated by the city at all, which is why some in-town owners rent by the month instead.</p>

      <h2>In unincorporated La Plata County</h2>
      <p>Most of the area's best rental homes sit outside city limits: Durango Mountain and Purgatory, the Animas Valley, Hermosa, Hesperus and Vallecito. Here the county does not issue a short-term rental permit or license. What it does require is taxes.</p>
      <p><strong>Required:</strong> collect and remit the county's 2% lodging tax and 2% county sales tax, plus state sales tax, on every stay. That means a Colorado sales tax license unless a manager handles collection for you. Booking platforms collect some of these taxes on their bookings; check which ones, and remit the rest.</p>
      <p><strong>Recommended by the county:</strong></p>
      <ul>
        <li>A local contact who can deal with problems, with that number shared with your neighbors.</li>
        <li>No more than two guests per bedroom, plus one.</li>
        <li>Enough parking on the property, and no campers or trailers unless there's room for them.</li>
        <li>A trash schedule that keeps up with turnovers.</li>
        <li>On a septic system, a check with La Plata County Public Health (970-247-5702) that it can handle rental use.</li>
      </ul>
      <p>The county has discussed regulating short-term rentals, but as of October 2026 it has not adopted a licensing program or a cap. That could change, so it's worth checking again before you buy a home on the strength of its rental income.</p>

      <h2>Then check your HOA. It's often the real answer.</h2>
      <p>County rules are light, but many subdivisions are not. Covenants can ban rentals shorter than 30 days, or six months, or set their own registration and fees. Read your declaration and any amendments, and ask the HOA in writing. Some neighborhoods inside the city also restrict rentals through their own development documents, even in zones where the city allows them.</p>

      <h2>Before you list: a short checklist</h2>
      <ul>
        <li>City or county? Look up your parcel on the county's map.</li>
        <li>In the city: do you hold a permit, or are you on the waitlist?</li>
        <li>HOA: written confirmation that short stays are allowed.</li>
        <li>Taxes: a sales tax license, or a manager who collects and remits for you.</li>
        <li>Insurance: a policy that covers short-term rental use. Most standard homeowner's policies don't.</li>
        <li>Septic: a capacity check if you're not on sewer.</li>
      </ul>

      <h2>How Ophir handles it</h2>
      <p>Before we sign a home, we check its zoning and HOA documents with the owner. Once it's live, we register for and remit taxes on direct bookings, act as the local contact, and keep occupancy and parking inside the county's guidelines. If you're not sure where your home stands, we'll look it up for you. Buying? We'll <a href="/buying">check a home and estimate its earnings</a> before you offer.</p>
      <p style="margin-top:32px"><a class="btn btn-rust" href="/owners#estimate">Get your free estimate</a></p>

      <h2 style="font-size:20px;margin-top:56px">Sources</h2>
      <p class="fine" style="margin:0">
        <a href="https://www.durangoco.gov/800/Vacation-Rental-Information" rel="noopener">City of Durango: Vacation Rental Information</a> (checked October 2026)<br>
        <a href="https://www.lpcgov.org/departments/finance___procurement/lodging_tax_information/be_a_good_neighbor_(vacation_rental).php" rel="noopener">La Plata County: Be a Good Neighbor (vacation rental)</a> (checked October 2026)<br>
        <a href="https://www.durangoherald.com/articles/voters-overwhelmingly-approve-la-plata-county-lodgers-tax-reallocation/" rel="noopener">Durango Herald: county lodgers tax capped at 2% by state law</a> (November 2024)<br>
        This is a plain-English summary, not legal advice. Rules change; confirm with the city, the county and your HOA before you rent.
      </p>
    </div>
  </section>
"""
post4 = page('Durango Short-Term Rental Rules: Permits, Taxes, HOAs · Ophir Stays',
             'Durango short-term rental rules for 2026: city permits are capped and waitlisted; La Plata County has no rental permit but requires lodging and sales tax.',
             '/journal/durango-short-term-rental-rules', 'journal', post4_body)


TRAILS = [
 ('Horse Gulch', 'East of downtown, minutes from Main Avenue. A big web of rolling singletrack through piñon and juniper, with easy and intermediate loops near the trailhead and harder lines farther out. The best first ride in Durango.', 'Horse Gulch trailhead, at the end of Horse Gulch Road, east of downtown.'),
 ('Raider Ridge', 'The rocky spine above Fort Lewis College. Technical and exposed in places, with views over town and the La Platas the whole way. Best linked with Horse Gulch.', 'Ride up from Horse Gulch or from the college.'),
 ('Animas Mountain', 'The mountain that looks down on north Durango. A steep, rocky climb to big views of the Animas Valley, and a technical descent. It closes each winter for wildlife, so check the dates before you go.', 'Animas Mountain trailhead, at the north end of West 4th Avenue.'),
 ('Overend and Perins', 'Short, punchy trails on the west side of town in Overend Mountain Park, with rock gardens and quick loops. Easy to fit in before dinner.', 'Overend Mountain Park, west of downtown.'),
 ('Twin Buttes', 'Newer, flowing singletrack west of town below the Twin Buttes, built for riding. A good intermediate day.', 'Off US 160 west of town.'),
 ('Colorado Trail', 'The start, or the finish, of the 500-mile trail to Denver. A long, steady climb up Junction Creek through forest, then back down the same way. As big a day as you want.', 'Junction Creek trailhead, northwest of town on Junction Creek Road.'),
 ('Log Chutes', 'Forested loops off Junction Creek Road, higher and cooler than town in summer. Intermediate climbing and a fun, fast descent.', 'Off Junction Creek Road, past the Colorado Trail trailhead.'),
 ('Carbon Junction', 'A steep climb out of the river corridor south of town that ties into Horse Gulch. Great for a big loop starting from the Animas River Trail.', 'South of town near the US 160 and US 550 junction, off the Animas River Trail.'),
]
TRAIL_RIDES = {'Horse Gulch': '<p class="fine">Ride it: ' + ' · '.join(['<a href="/trails/meadow-loop">Meadow Loop</a>', '<a href="/trails/telegraph-sidewinder">Telegraph and Sidewinder</a>']) + '</p>', 'Raider Ridge': '<p class="fine">Ride it: ' + ' · '.join(['<a href="/trails/raider-ridge">Raider Ridge</a>']) + '</p>', 'Animas Mountain': '<p class="fine">Ride it: ' + ' · '.join(['<a href="/trails/animas-mountain-loop">Animas Mountain Loop</a>']) + '</p>', 'Overend and Perins': '<p class="fine">Ride it: ' + ' · '.join(['<a href="/trails/star-wars-8-bells">Star Wars and 8 Bells</a>', '<a href="/trails/star-wars-spirit">Star Wars and Spirit</a>']) + '</p>', 'Twin Buttes': '<p class="fine">Ride it: ' + ' · '.join(['<a href="/trails/twin-buttes-loop">Twin Buttes Loop</a>']) + '</p>', 'Log Chutes': '<p class="fine">Ride it: ' + ' · '.join(['<a href="/trails/log-chutes">Log Chutes</a>']) + '</p>', 'Carbon Junction': '<p class="fine">Ride it: ' + ' · '.join(['<a href="/trails/carbon-junction-skull-rock">Carbon Junction and Skull Rock</a>', '<a href="/trails/sale-barn-skull-rock">Sale Barn and Skull Rock</a>']) + '</p>'}
trails_html = ''.join(f'''
      <h3 id="{n.lower().replace(' and ','-').replace(' ','-')}"><span class="tm-num">{i}</span> {n}</h3>
      <p>{d}</p>
      <p class="fine">Start: {s}</p>{TRAIL_RIDES.get(n,'')}''' for i,(n,d,s) in enumerate(TRAILS,1))

trailmap_body = f"""
  <section style="padding-bottom:32px">
    <div class="wrap narrow center reveal">
      <p class="eyebrow">Ride</p>
      <h1 class="display">Durango mountain bike trail map</h1>
      <p class="lead">A free, printable map of the singletrack around Durango, Colorado, and where to start: Horse Gulch, Raider Ridge, Animas Mountain, Overend, Twin Buttes, the Colorado Trail, Log Chutes and Carbon Junction.</p>
      <p style="margin-top:20px;display:flex;gap:12px;justify-content:center;flex-wrap:wrap"><a class="btn" href="/assets/ophir-durango-trail-map.jpg" download>Download image</a> <a class="btn" href="/assets/ophir-durango-trail-map.pdf" download>Download PDF to print</a></p>
      <p class="fine" id="license" style="margin-top:10px">Free to download, print and share with credit to Ophir Stays. Trail data © OpenStreetMap contributors, under the Open Database License. The PDF prints sharp at 12 by 16 inches.</p>
    </div>
  </section>
  <section style="padding-top:0">
    <figure class="wrap" style="max-width:1000px;margin:0 auto"><img src="/assets/trail-map-web.jpg?v=2" width="1200" height="1600" alt="Durango mountain bike trail map showing Horse Gulch, Raider Ridge, Animas Mountain, Overend, Twin Buttes, the Colorado Trail, Log Chutes and Carbon Junction, with trailheads and shaded terrain" style="width:100%;height:auto;display:block;border:1px solid var(--line)"></figure>
    <div class="wrap narrow article" style="margin-top:40px">
      <h2>The trail systems on the map</h2>
      <p>Durango is one of the few towns where you can ride singletrack from your front door. Each number on the map is a trail system, and each P is a trailhead with parking.</p>{trails_html}
      <h2>Before you ride</h2>
      <p>Stay off trails when they're muddy: ruts last all season. Summer afternoons bring lightning, so start early. Town sits at 6,500 feet and the high points on this map are near 9,000, so drink more than you think and go easy the first day. For turn-by-turn navigation on the trail, use Trailforks or MTB Project.</p>
      <h2>Staying with Ophir?</h2>
      <p>Bikes are sized to each rider and delivered to the house, and we'll match the ride to the weather and your legs. <a href="/stay">See how a stay works</a>.</p>
      <p><a href="/trails"><b>Ten routes with maps, elevation profiles and GPX</b></a></p>
      <p><a href="/journal/durango-rides">Read: five rides that show you Durango</a></p>
      <p class="fine">Trail data © OpenStreetMap contributors. Elevation from USGS via Mapzen Terrain Tiles. Trail conditions and closures change; check with the City of Durango and the San Juan National Forest before you ride.</p>
    </div>
  </section>
"""
trailmap = page('Durango Mountain Bike Trail Map (Free PDF) · Ophir Stays',
                'Free printable Durango mountain bike trail map: Horse Gulch, Raider Ridge, Animas Mountain, Overend, Twin Buttes, Log Chutes and the Colorado Trail.',
                '/trail-map', 'journal', trailmap_body, image='/assets/og-trail-map.jpg')

# ---------------- HOMES PAGES ----------------
homes_body = f'''
  <section class="center" style="padding-bottom:56px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">The Collection</p>
      <h1 class="display">Twenty-five homes. One standard.</h1>
      <hr class="rule">
      <p class="lead">Every home is chosen one at a time, inspected before every arrival, and comes with the whole trip handled.</p>
    </div>
  </section>
  <section style="padding-top:0"><div class="wrap">{collection_grid()}</div></section>
'''
homes_page = page('Durango Vacation Homes · The Collection · Ophir Stays', 'Luxury vacation homes in Durango, Colorado, each kept to one standard, each stay with the trip handled.', '/homes', 'homes', homes_body)

def home_page(h):
    slug = h['slug']
    feats = ''.join(f'<li>{f}</li>' for f in h['features'])
    sample = '<span class="sample-tag">SAMPLE · NOT A REAL LISTING</span>' if h['sample'] else ''
    body = f'''
  <section style="padding:48px 0 36px">
    <div class="wrap center reveal">{sample}
      <p class="eyebrow">{h['area']} · Durango</p>
      <h1 class="display">{h['name']}</h1>
      <p class="post-meta">{h['beds']} bedrooms · {h['baths']} baths · sleeps {h['sleeps']}</p>{'<p class="eyebrow" style="margin-top:14px">Basecamp Ready · garage, wash station, gear room, close to the trails</p>' if BASECAMP_ON and h.get('basecamp') else ''}
    </div>
  </section>
  <div class="wrap">
    <div class="gallery">
      {hphoto(slug, 1, h['name'] + ': exterior and view', 'g-main')}
      {hphoto(slug, 2, h['name'] + ': great room', 'g-a')}{hphoto(slug, 3, h['name'] + ': kitchen', 'g-b')}
      {hphoto(slug, 4, h['name'] + ': primary bedroom', 'g-c')}{hphoto(slug, 5, h['name'] + ': hot tub and deck', 'g-d')}
    </div>
  </div>
  <section>
    <div class="wrap split top">
      <div class="reveal">
        <p class="eyebrow">The home</p>
        <h2 class="display">{h['line']}</h2>
        <ul class="standard" style="columns:1;margin-top:28px">{feats}</ul>
      </div>
      <div class="reveal">
        <div class="band" style="grid-template-columns:1fr;text-align:left">
          <div><p class="eyebrow">A trip, already planned</p><p style="margin:0;font-family:var(--serif);font-style:italic;font-size:24px;line-height:1.35;color:var(--charcoal)">{h['trip']}</p></div>
          <div><p class="fine" style="margin:0 0 16px">Our first homes open this winter. Leave your name for first dates.</p>
          <a class="btn" href="mailto:casey@ophirstays.com?subject=First%20dates%20at%20{h['name'].replace(' ', '%20')}">Request first dates</a></div>
        </div>
      </div>
    </div>
  </section>
'''
    body += f'''
  <section class="tint">
    <div class="wrap">
      <div class="center reveal" style="margin-bottom:32px"><p class="eyebrow">Add to this stay</p><h2 class="display">Choose how much we handle.</h2></div>
      {ladder_html(who=False)}
      <p class="fine center" style="margin-top:20px">{MONEY}</p>
    </div>
  </section>'''
    return page(f"{h['name']} · {h['area']} · Ophir Stays", f"{h['name']}: {h['beds']}-bedroom vacation home in {h['area']}, Durango, Colorado. {h['line']}", f"/homes/{slug}", 'homes', body)


post2_body = f'''
  <section style="padding-bottom:40px">
    <div class="wrap narrow center reveal">
      <p class="eyebrow">Owners</p>
      <h1 class="display">What a Durango vacation home earns, and what decides it</h1>
      <p class="post-meta">By Casey Roberts · October 2026</p>
    </div>
  </section>
  <div class="wrap">{photo('journal-3', 'Gold aspens below Mount Sneffels in autumn')}</div>
  <section style="padding-top:56px">
    <div class="wrap narrow article">
      <p><strong>A typical Durango short-term rental earns somewhere between $41,000 and $55,000 a year, depending on whose data you trust. The top homes earn roughly double that, and almost everything that separates them is in the owner's control.</strong></p>
      <p>Below is what the three most-cited data firms report for Durango, what moves a home from average to excellent, and how to think about your own.</p>

      <h2>The market, three ways</h2>
      <p>Each firm counts listings and revenue differently, so their numbers don't match. Taken together, they draw a clear picture.</p>
      <div class="table-wrap"><table class="data">
        <thead><tr><th scope="col"></th><th scope="col">Airbtics</th><th scope="col">Rabbu</th><th scope="col">BnbCalc</th></tr></thead>
        <tbody>
          <tr><th scope="row">Active listings</th><td>1,256</td><td>581</td><td>~1,950</td></tr>
          <tr><th scope="row">Revenue per year</th><td>$55,000</td><td>$45,478</td><td>~$41,000</td></tr>
          <tr><th scope="row">Average nightly rate</th><td>$262</td><td>$301</td><td>$357</td></tr>
          <tr><th scope="row">Occupancy</th><td>56%</td><td>37%</td><td>29–31%</td></tr>
          <tr><th scope="row">Period</th><td>Feb 2025–Jan 2026</td><td>To Apr 2026</td><td>Oct 2025–Sep 2026</td></tr>
        </tbody>
      </table></div>
      <p>One trend shows up everywhere: nightly rates are rising (up 12–16% year over year) while occupancy is flat or falling. Guests are paying more, but they're choosier about where they stay. That rewards the homes that stand out.</p>

      <h2>Size matters most</h2>
      <p>Bedrooms drive revenue more than anything else. The largest homes book slightly less often but command far higher rates.</p>
      <div class="table-wrap"><table class="data">
        <thead><tr><th scope="col">Bedrooms</th><th scope="col">Avg revenue / year</th><th scope="col">Avg nightly rate</th></tr></thead>
        <tbody>
          <tr><th scope="row">2</th><td>$40,854</td><td>$242</td></tr>
          <tr><th scope="row">3</th><td>$54,698</td><td>$350</td></tr>
          <tr><th scope="row">4</th><td>$76,780</td><td>$496</td></tr>
          <tr><th scope="row">5</th><td>$97,480</td><td>$724</td></tr>
          <tr><th scope="row">6+</th><td>$112,767</td><td>$861</td></tr>
        </tbody>
      </table></div>
      <p class="fine">Source: Rabbu, trailing twelve months to April 2026.</p>

      <h2>Summer is the season. The shoulders decide the year.</h2>
      <p>July is Durango's best month, averaging about $7,260 per home; April is the slowest, at about $1,710. That's a fourfold swing. Summer, June through September, carries the year, with a second bump at Christmas and in March for spring skiing.</p>
      <p>Almost every home fills in July. The difference between an average year and a great one is made in April, May, October and November, when guests need a reason to come.</p>

      <h2>What separates the top homes</h2>
      <p>BnbCalc puts Durango's high performers at around $77,000 a year and its low performers at around $19,000. The gap isn't luck. It comes down to five things:</p>
      <p><strong>1. Photography.</strong> Guests decide from the first image. Professional, naturally lit photos are the single cheapest upgrade an owner can make.</p>
      <p><strong>2. A hot tub.</strong> In Durango, homes with a hot tub are associated with about 22% more revenue (BnbCalc). After a day on the mountain, it's the amenity guests search for.</p>
      <p><strong>3. Pricing every day, not every season.</strong> With rates rising and occupancy falling, a set-and-forget price either leaves money on the table in July or sits empty in October. Rates should move with events, weather and demand.</p>
      <p><strong>4. Reviews and response time.</strong> Ranking on Airbnb and VRBO rewards five-star stays and fast replies. A local who answers within thirty minutes, and gets the hot tub fixed the same day, protects both.</p>
      <p><strong>5. A reason to come in the shoulder season.</strong> A fall aspen ride with bikes delivered, a spring ski weekend with lift tickets waiting. Homes that sell the trip, not just the beds, fill the months others don't.</p>

      <h2>What it means for your home</h2>
      <p>Start with your bedroom count and the table above, then ask honestly how your home scores on those five points. Every one of them is within an owner's control.</p>
      <p>If you'd like a real number for your home, built from its size, location and history, we'll send you a personal estimate within two business days. No obligation.</p>
      <p style="margin-top:32px"><a class="btn btn-rust" href="/owners#estimate">Get your free estimate</a></p>

      <h2 style="font-size:20px;margin-top:56px">Sources</h2>
      <p class="fine" style="margin:0">
        <a href="https://airbtics.com/annual-airbnb-revenue-in-durango-united-states" rel="noopener">Airbtics: Airbnb revenue in Durango</a> (data Feb 2025–Jan 2026)<br>
        <a href="https://rabbu.com/airbnb-data/durango-co" rel="noopener">Rabbu: Durango, CO Airbnb market data</a> (as of Apr 2026)<br>
        <a href="https://www.bnbcalc.com/markets/us/durango-co" rel="noopener">BnbCalc: Durango, CO market</a> (12 months to Sep 2026)<br>
        Figures are third-party estimates of Airbnb and VRBO listings and vary by method.
      </p>
    </div>
  </section>
'''
post2 = page('What a Durango vacation home earns, and what decides it · The Journal · Ophir Stays',
             'Durango short-term rentals earn about $41,000 to $55,000 a year; top homes earn about double. Revenue by bedrooms, seasonality and what sets the best apart.',
             '/journal/durango-home-earnings', 'journal', post2_body)


# ---------------- ROUTES ----------------
ROUTE_COPY = {
 'meadow-loop': (['Horse Gulch Road', 'Meadow Loop', 'Cuchillo', 'Drop Over'], 'The right first ride in Durango. Climb Horse Gulch Road out of town, circle the open meadow on smooth, rolling singletrack, and roll back down with town below you. Short enough for kids and a first day at altitude.'),
 'telegraph-sidewinder': (['Telegraph', 'Sidewinder', 'Manilla Vanilla', 'Mesa Connector', 'Horse Gulch Road'], 'The classic Horse Gulch loop. A long, steady climb on Telegraph, then Sidewinder and the mesa trails back toward town. Flowing, fast, and the ride most locals do after work.'),
 'raider-ridge': (['Half Ridge', 'Extended Ridge', 'Hyper-Extended Ridge', 'Sugar', 'Horse Gulch Road'], 'The rocky spine above Fort Lewis College. Steep, technical and exposed in places, with views over town and the La Platas the whole way out. Strong riders only.'),
 'animas-mountain-loop': (['Animas Mountain Trail', 'Animas Mountain Upper'], 'A steep, rocky climb to the overlook above the Animas Valley, then a technical descent back to the trailhead. The view from the top is the best in town. Closed each winter for wildlife, so check the dates before you go.'),
 'star-wars-8-bells': (['Star Wars', '8 Bells', 'Spirit', 'Perins Gulch', "Ned's Hill", 'Ella Vita'], 'A short, punchy loop in Overend Mountain Park, a few minutes from downtown. Quick climbs, rock gardens and tight turns. Easy to fit in before dinner.'),
 'star-wars-spirit': (['Spirit', 'Star Wars', 'Perins Gulch', "Ned's Hill", 'Ella Vita', 'Tech Cutoff'], 'The longer Overend loop. Spirit adds more climbing and more of the park, with the same rocky, playful riding as Star Wars.'),
 'twin-buttes-loop': (['Twin Buttes', 'Upper Twin Buttes', 'Upper Ed & Flo', 'Ed & Flo', 'Lightner Creek'], 'Purpose-built flow trails below the Twin Buttes, west of town. Smooth climbing, berms on the way down, and big views of Perins Peak.'),
 'log-chutes': (['Log Chutes 1', 'Log Chutes 2'], 'Forested loops off Junction Creek Road, a thousand feet higher and cooler than town. Pine needles, steady climbing and a fast descent. The pick for a hot summer afternoon.'),
 'carbon-junction-skull-rock': (['Carbon Junction', 'Skull Rock', 'Big Canyon', 'Sidewinder', 'Cowboy Upper'], 'A steep climb out of the river corridor south of town that ties into Skull Rock and the Horse Gulch network. A big, hilly loop with views back up the Animas Valley.'),
 'sale-barn-skull-rock': (['Sale Barn', 'Skull Rock', 'South Rim', 'Big Canyon', 'Cowboy Upper'], 'Rolling mesa riding south of town, with long views and fewer people than Horse Gulch. Dry early in spring when higher trails are still snowed in.'),
}
DIFF_ORDER = {'Easy': 0, 'Intermediate': 1, 'Advanced': 2}

def profile_svg(r, w=1000, h=220):
    p = r['profile']; n = len(p); lo = min(p); hi = max(p)
    span = max(hi - lo, 300); lo2 = lo - span * 0.12; hi2 = lo2 + span * 1.25
    pl, pr, pt, pb = 72, 8, 12, 34
    X = lambda i: pl + (w - pl - pr) * i / (n - 1)
    Y = lambda e: pt + (h - pt - pb) * (1 - (e - lo2) / (hi2 - lo2))
    line = 'M' + 'L'.join(f'{X(i):.1f} {Y(e):.1f}' for i, e in enumerate(p))
    area = line + f'L{X(n-1):.1f} {h-pb}L{X(0):.1f} {h-pb}Z'
    step = 100 if span < 600 else 250 if span < 1500 else 500
    ticks = ''.join(f'<line x1="{pl}" x2="{w-pr}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="#E7E1D6"/><text x="{pl-8}" y="{Y(t)+4:.1f}" text-anchor="end">{t:,}</text>' for t in range(int(lo2 // step + 1) * step, int(hi2), step))
    mi = r['miles']; mstep = 1 if mi < 9 else 2
    xt = ''.join(f'<text x="{pl + (w-pl-pr)*m/mi:.1f}" y="{h-6}" text-anchor="middle">{m} mi</text>' for m in range(0, int(mi) + 1, mstep))
    return (f'<svg class="profile" viewBox="0 0 {w} {h}" role="img" aria-label="Elevation profile: {r["climb"]:,} feet of climbing, high point {r["high"]:,} feet" style="width:100%;height:auto;font-family:var(--sans);font-size:13px;fill:#6F685F">'
            f'{ticks}<path d="{area}" fill="#ECE4D3"/><path d="{line}" fill="none" stroke="#B4572B" stroke-width="2.5" stroke-linejoin="round"/>{xt}</svg>')


def route_stats(r):
    return (f'<div class="rstats"><div><span>Distance</span><b>{r["miles"]} mi</b></div><div><span>Climbing</span><b>{r["climb"]:,} ft</b></div>'
            f'<div><span>High point</span><b>{r["high"]:,} ft</b></div><div><span>Difficulty</span><b>{r["difficulty"]}</b></div></div>')

def route_page(r):
    trails, blurb = ROUTE_COPY[r['slug']]
    la, lo = r['start']
    faqs = [
        (f"How long is {r['name']}?", f"{r['miles']} miles with about {r['climb']:,} feet of climbing. Most riders take {max(1, round(r['miles'] / 5 + r['climb'] / 1500, 1))} to {round(r['miles'] / 3.5 + r['climb'] / 1000, 1)} hours."),
        (f"How hard is {r['name']}?", {'Easy': 'Easy. Smooth, rolling trail that suits new riders, kids and a first day at altitude.', 'Intermediate': 'Intermediate. Sustained climbs and some rocks and roots; comfortable for riders who ride singletrack regularly.', 'Advanced': 'Advanced. Steep, rocky and technical in places. Best for strong, experienced riders.'}[r['difficulty']]),
        (f"Where does {r['name']} start?", f"{r['trailhead']}. Use the directions button above for turn-by-turn driving directions to the start."),
        ("Can I download the route?", "Yes. The GPX file is free and loads into Trailforks, Strava, Garmin, Wahoo and most bike computers."),
    ]
    others = [o for o in ROUTES if o['slug'] != r['slug']][:0]
    same = [o for o in ROUTES if o['area'] == r['area'] and o['slug'] != r['slug']] + [o for o in ROUTES if o['area'] != r['area'] and o['slug'] != r['slug']]
    more = ''.join(f'<li><a href="/trails/{o["slug"]}">{o["name"]}</a> · {o["miles"]} mi · {o["difficulty"]}</li>' for o in same[:4])
    body = f"""
  <section style="padding-bottom:24px">
    <div class="wrap narrow reveal">
      <p class="eyebrow"><a href="/trails" style="text-decoration:none">Durango routes</a> · {r['area']}</p>
      <h1 class="display">{r['name']}</h1>
      <p class="lead">{blurb}</p>
      {route_stats(r)}
    </div>
  </section>
  <section style="padding-top:0">
    <div class="wrap" style="max-width:1000px">
      <img src="/assets/routes/{r['slug']}.jpg" width="1600" height="1024" alt="Map of the {r['name']} mountain bike route in {r['area']}, Durango, Colorado" style="width:100%;height:auto;border:1px solid var(--line)">
      <div style="margin-top:20px">{ptile(r, big=True, link=False)}</div>
      <p style="margin-top:20px;display:flex;gap:12px;flex-wrap:wrap"><a class="btn" href="/assets/routes/{r['slug']}.gpx" download>Download GPX</a> <a class="btn" href="/assets/routes/{r['slug']}-card.jpg" download>Save the route card</a> <a class="btn" href="https://www.google.com/maps/dir/?api=1&destination={la:.5f},{lo:.5f}" target="_blank" rel="noopener">Directions to the start</a></p>
    </div>
    <div class="wrap narrow article" style="margin-top:24px">
      <h2>The route</h2>
      <p>Start at {r['trailhead']}. The loop links {', '.join(trails[:-1])} and {trails[-1]}, {r['miles']} miles with about {r['climb']:,} feet of climbing, topping out near {r['high']:,} feet.</p>
      <p>Load the GPX into Trailforks, Strava or your bike computer to follow it turn by turn. Stay off the trails when they're muddy, and start early in summer to beat the afternoon storms.</p>
      <h2>Quick answers</h2>
      {''.join(f'<h3 class="faq-q">{q}</h3><p>{a}</p>' for q, a in faqs)}
      <h2>More Durango rides</h2>
      <ul>{more}</ul>
      <p><a href="/trail-map">See every trail system on our Durango trail map</a></p>
      <h2>Staying with Ophir?</h2>
      <p>We'll pick the ride for the day, size and deliver the bikes to the house, and set up a shuttle when the ride calls for one. <a href="/stay">See how a stay works</a>.</p>
      <p class="fine">Route from OpenStreetMap trail data, elevation from USGS. Trails and closures change; check current conditions before you ride.</p>
    </div>
  </section>
"""
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'TouristAttraction', 'name': r['name'] + ' mountain bike route', 'description': blurb,
         'url': 'https://ophirstays.com/trails/' + r['slug'], 'image': ['https://ophirstays.com/assets/routes/' + r['slug'] + '.jpg', 'https://ophirstays.com/assets/routes/' + r['slug'] + '-card.jpg'],
         'touristType': 'Mountain biking', 'isAccessibleForFree': True,
         'geo': {'@type': 'GeoCoordinates', 'latitude': round(la, 5), 'longitude': round(lo, 5)},
         'containedInPlace': {'@type': 'City', 'name': 'Durango, Colorado'}},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Ophir Stays', 'item': 'https://ophirstays.com/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Durango routes', 'item': 'https://ophirstays.com/trails'},
            {'@type': 'ListItem', 'position': 3, 'name': r['name'], 'item': 'https://ophirstays.com/trails/' + r['slug']}]},
        {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faqs]}]}
    html = page(f"{r['name']} · Durango MTB Route, Map, GPX · Ophir Stays",
                f"{r['name']} in {r['area']}, Durango: {r['miles']} miles, {r['climb']:,} ft of climbing, {r['difficulty'].lower()}. Free route map, elevation profile and GPX download.",
                '/trails/' + r['slug'], 'journal', body, image='/assets/routes/' + r['slug'] + '-card.jpg')
    return html.replace('</head>', '<script type="application/ld+json">' + _json.dumps(ld) + '</script>\n</head>', 1)

def route_card(r):
    return (f'<a class="rcard reveal" href="/trails/{r["slug"]}"><div class="ph"><img src="/assets/routes/{r["slug"]}.jpg" alt="Map of {r["name"]}, Durango" loading="lazy" width="1600" height="1024"></div>'
            f'<p class="post-meta">{r["area"]} · {r["difficulty"]}</p><h3>{r["name"]}</h3><p>{r["miles"]} mi · {r["climb"]:,} ft climbing</p></a>')


# ---------------- HIGH-COUNTRY ROUTES ----------------
import re as _re
HIGH_COUNTRY = _json.load(open('data/high_country.json'))
HC_ORDER = ['pass-creek-coal-creek', 'pass-creek-engineer-cascade', 'deer-creek', 'engine-creek', 'little-molas-engineer-cascade', 'blackhawk-loop', 'little-molas-hermosa-corral-draw']
HIGH_COUNTRY.sort(key=lambda r: HC_ORDER.index(r['slug']))
HC_GPX_LIVE = False  # flip to True once Casey has checked each line against his own rides
HC_COPY = {
 'pass-creek-coal-creek': 'The best short ride in the high country. Climb Pass Creek from Coal Bank Pass to the meadows under Engineer Mountain, cross on the Engineer Mountain Trail, then drop Coal Creek and spin a short stretch of US 550 back to the car. No shuttle needed.',
 'pass-creek-engineer-cascade': 'Climb Pass Creek to the shoulder of Engineer Mountain, then ride the Engineer Mountain Trail almost 2,700 feet down through meadow and spruce to Cascade. Short on climbing and long on descending, with a shuttle back up the pass.',
 'deer-creek': 'Up Pass Creek and across the Engineer Mountain Trail to the highest point of the day near 11,900 feet, then down Deer Creek to US 550. A quieter descent with a short shuttle back to Coal Bank.',
 'engine-creek': 'A big day for the miles. Climb Pass Creek, cross under Engineer Mountain, then descend Engine Creek and ride out Cascade Creek to Cascade, more than 3,200 feet down in all. Shuttled.',
 'little-molas-engineer-cascade': 'The high traverse. From Little Molas Lake the Colorado Trail stays above 11,000 feet for miles, tops out over 12,000, then joins the full Engineer Mountain Trail down to Cascade. Shuttled to Molas Pass.',
 'blackhawk-loop': 'A full backcountry loop from Hermosa Park. Climb the road to Bolam Pass, take the Colorado Trail over Blackhawk Pass, and drop Hotel Draw back to the car. Nearly 26 miles and 3,900 feet, with no shuttle.',
 'little-molas-hermosa-corral-draw': 'The big one. Fifty-three miles of the Colorado Trail from Little Molas Lake over Rolling Mountain and Bolam Pass, down Corral Draw and out Hermosa Creek. A full day for very fit riders, or two with support.',
}
HC_LEVEL = {'little-molas-hermosa-corral-draw': 'Expert', 'blackhawk-loop': 'Expert'}

def hc_track(slug):
    s = open(f'assets/routes/{slug}.gpx').read()
    pts = [(round(float(a), 5), round(float(b), 5)) for a, b in _re.findall(r'lat="([-\d.]+)" lon="([-\d.]+)"', s)]
    step = max(1, len(pts) // 400)
    return pts[::step] + ([pts[-1]] if (len(pts) - 1) % step else [])

def hc_level(r):
    return HC_LEVEL.get(r['slug'], 'Advanced')

def hc_page(r):
    lvl = hc_level(r)
    la, lo = r['start']; ela, elo = r['end']
    shuttle = ('Point to point. We book the shuttle with a licensed local company: drop at ' + r['trailhead'] + ', pickup at the finish.') if r['shuttle'] else 'A loop, back to the car. No shuttle needed.'
    stats = (f'<div class="rstats"><div><span>Distance</span><b>{r["miles"]} mi</b></div><div><span>Climbing</span><b>{r["climb"]:,} ft</b></div>'
             f'<div><span>High point</span><b>{r["high"]:,} ft</b></div><div><span>Shuttle</span><b>{"Yes" if r["shuttle"] else "No, loop"}</b></div></div>')
    gpx_btn = (f'<a class="btn" href="/assets/routes/{r["slug"]}.gpx" download>Download GPX</a> ' if HC_GPX_LIVE else '')
    faqs = [
        (f"How long is {r['name']}?", f"{r['miles']} miles with about {r['climb']:,} feet of climbing and {r['descent']:,} feet of descending. Most strong riders take {max(1.5, round(r['miles'] / 5 + r['climb'] / 1500, 1))} to {round(r['miles'] / 3.5 + r['climb'] / 1000, 1)} hours."),
        (f"When can you ride {r['name']}?", 'Usually mid-July to early October, once the snow is gone. Start early and be off the ridges by noon; summer afternoons bring lightning above treeline.'),
        (f"How hard is {r['name']}?", f"{lvl}. Everything here is above 10,000 feet, so riders coming from sea level should spend a day or two lower first." + (' This is a very long day with few bail-out points.' if lvl == 'Expert' else '')),
        ("Does it need a shuttle?", shuttle),
    ]
    coords = _json.dumps(hc_track(r['slug']), separators=(',', ':'))
    others = [o for o in HIGH_COUNTRY if o['slug'] != r['slug']]
    more = ''.join(f'<li><a href="/trails/{o["slug"]}">{o["name"]}</a> · {o["miles"]} mi · {o["climb"]:,} ft</li>' for o in others)
    body = f"""
  <section style="padding-bottom:24px">
    <div class="wrap narrow reveal">
      <p class="eyebrow"><a href="/trails#high-country" style="text-decoration:none">San Juan high country</a> · {r['area']}</p>
      <h1 class="display">{r['name']}</h1>
      <p class="lead">{HC_COPY[r['slug']]}</p>
      {stats}
    </div>
  </section>
  <section style="padding-top:0">
    <div class="wrap" style="max-width:1000px">
      <div id="hcmap" style="width:100%;aspect-ratio:1600/1024;border:1px solid var(--line);background:#F5F0E6"></div>
      <noscript><img src="/assets/routes/{r['slug']}.jpg" width="1600" height="1024" alt="Map of the {r['name']} route" style="width:100%;height:auto"></noscript>
      <div style="margin-top:20px">{profile_svg(r)}</div>
      <p style="margin-top:20px;display:flex;gap:12px;flex-wrap:wrap">{gpx_btn}<a class="btn btn-rust" href="/basecamp#inquire">Plan this ride with us</a> <a class="btn" href="https://www.google.com/maps/dir/?api=1&destination={la:.5f},{lo:.5f}" target="_blank" rel="noopener">Directions to the start</a></p>
    </div>
    <div class="wrap narrow article" style="margin-top:24px">
      <h2>The route</h2>
      <p>{r['route']}. {r['miles']} miles, about {r['climb']:,} feet up and {r['descent']:,} feet down, between {r['low']:,} and {r['high']:,} feet.</p>
      <p>{shuttle}</p>
      <h2>Riding up high</h2>
      <ul>
        <li>Start early. Plan to be off the ridges by noon from July through August.</li>
        <li>Bring a rain shell, a warm layer and more water and food than you think. Weather turns fast above 11,000 feet.</li>
        <li>Bikes are not allowed in the Weminuche Wilderness. This route stays outside it.</li>
        <li>New to altitude? Ride something in town on day one.</li>
      </ul>
      <h2>Quick answers</h2>
      {''.join(f'<h3 class="faq-q">{q}</h3><p>{a}</p>' for q, a in faqs)}
      <h2>More high-country rides</h2>
      <ul>{more}</ul>
      <p><a href="/trails">Ten rides closer to town</a> · <a href="/basecamp">Ophir Basecamp</a></p>
      <p class="fine">Route from OpenStreetMap trail data, elevation from USGS. Map tiles © OpenStreetMap contributors, SRTM, OpenTopoMap (CC-BY-SA). Trails, closures and snow change; check current conditions before you ride.</p>
    </div>
  </section>
"""
    js = ("<link rel=\"stylesheet\" href=\"https://unpkg.com/leaflet@1.9.4/dist/leaflet.css\">"
          "<script src=\"https://unpkg.com/leaflet@1.9.4/dist/leaflet.js\"></script><script>(function(){var c=" + coords + ";"
          "if(!window.L){document.getElementById('hcmap').innerHTML='<img src=\"/assets/routes/" + r['slug'] + ".jpg\" style=\"width:100%;height:auto\" alt=\"\">';return;}"
          "var m=L.map('hcmap',{scrollWheelZoom:false});"
          "L.tileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',{maxZoom:17,attribution:'&copy; OpenStreetMap contributors, SRTM | &copy; OpenTopoMap (CC-BY-SA)'}).addTo(m);"
          "var l=L.polyline(c,{color:'#B4572B',weight:5,opacity:.95}).addTo(m);m.fitBounds(l.getBounds(),{padding:[24,24]});"
          "L.circleMarker(c[0],{radius:8,color:'#262422',fillColor:'#262422',fillOpacity:1}).addTo(m).bindTooltip('" + ('Start · finish' if not r['shuttle'] else 'Start') + "',{permanent:true,direction:'right'});"
          + ("" if not r['shuttle'] else "L.circleMarker(c[c.length-1],{radius:8,color:'#262422',weight:3,fillColor:'#F5F0E6',fillOpacity:1}).addTo(m).bindTooltip('Finish',{permanent:true,direction:'right'});")
          + "})();</script>")
    ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'TouristAttraction', 'name': r['name'] + ' mountain bike route', 'description': HC_COPY[r['slug']],
         'url': 'https://ophirstays.com/trails/' + r['slug'], 'image': ['https://ophirstays.com/assets/routes/' + r['slug'] + '.jpg', 'https://ophirstays.com/assets/routes/' + r['slug'] + '-card.jpg'],
         'touristType': 'Mountain biking', 'isAccessibleForFree': True,
         'geo': {'@type': 'GeoCoordinates', 'latitude': la, 'longitude': lo},
         'containedInPlace': {'@type': 'Place', 'name': 'San Juan Mountains, Colorado'}},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Ophir Stays', 'item': 'https://ophirstays.com/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Durango routes', 'item': 'https://ophirstays.com/trails'},
            {'@type': 'ListItem', 'position': 3, 'name': r['name'], 'item': 'https://ophirstays.com/trails/' + r['slug']}]},
        {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faqs]}]}
    html = page(f"{r['name']} · San Juan MTB Route, Map, GPX · Ophir Stays",
                f"{r['name']} near Durango: {r['miles']} miles, {r['climb']:,} ft of climbing, high point {r['high']:,} ft. Route map, elevation profile and shuttle notes.",
                '/trails/' + r['slug'], 'journal', body, js, image='/assets/routes/' + r['slug'] + '-card.jpg')
    return html.replace('</head>', '<script type="application/ld+json">' + _json.dumps(ld) + '</script>\n</head>', 1)

hc_tiles = ''.join(ptile({**r, 'difficulty': hc_level(r)}) for r in HIGH_COUNTRY)

trails_index_body = f"""
  <section style="padding-bottom:32px">
    <div class="wrap narrow center reveal">
      <p class="eyebrow">Ride</p>
      <h1 class="display">Durango mountain bike routes</h1>
      <p class="lead">Ten rides from town, easy to advanced, each with a map, elevation profile and free GPX download. Every one starts within ten minutes of Main Avenue. Plus <a href="#high-country">seven high-country rides</a> up north.</p>
      <p style="margin-top:20px"><a class="btn" href="/trail-map">See the full trail map</a> &nbsp; <a class="link" href="/durango-spring-mountain-biking">Riding in April and May</a></p>
    </div>
  </section>
  <section style="padding-top:0">
    <div class="wrap"><div class="pgrid">{''.join(ptile(r) for r in sorted(ROUTES, key=lambda r: (DIFF_ORDER[r['difficulty']], r['miles'])))}</div></div>
  </section>
  <section class="tint" id="high-country">
    <div class="wrap narrow center reveal" style="margin-bottom:36px">
      <p class="eyebrow">The high country</p>
      <h2 class="display">Seven San Juan rides above 10,000 feet</h2>
      <p class="lead">From Coal Bank Pass, Molas Pass and Hermosa Park, 45 minutes north of town. Ridden mid-July to early October, started early, off the ridges by noon.</p>
    </div>
    <div class="wrap"><div class="pgrid">{hc_tiles}</div></div>
    <p class="fine center" style="margin-top:24px">Planning a trip around these? <a class="link" href="/basecamp">Ophir Basecamp</a> books the shuttles and plans the days.</p>
  </section>
  <section style="padding-top:0">
    <div class="wrap narrow article" style="margin-top:48px">
      <p>New to Durango? Start with the Meadow Loop to get used to the altitude, then work up to Telegraph and Sidewinder. Save Raider Ridge and Animas Mountain for when your legs and lungs have caught up.</p>
      <p class="fine">Routes from OpenStreetMap trail data, elevation from USGS. Trails and closures change; check current conditions before you ride.</p>
    </div>
  </section>
"""
trails_index = page('Durango Mountain Bike Routes: Maps, Elevation and GPX · Ophir Stays',
                    'Ten Durango mountain bike routes from town, easy to advanced: Horse Gulch, Raider Ridge, Animas Mountain, Twin Buttes and more. Free maps and GPX.',
                    '/trails', 'journal', trails_index_body, image='/assets/routes/telegraph-sidewinder-card.jpg').replace('</head>', '<script type="application/ld+json">' + _json.dumps({'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'Durango mountain bike routes', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'url': 'https://ophirstays.com/trails/' + r['slug'], 'name': r['name']} for i, r in enumerate(sorted(ROUTES, key=lambda r: (DIFF_ORDER[r['difficulty']], r['miles'])))]}) + '</script>\n</head>', 1)


# ---------------- GUEST APP PREVIEW ----------------
guestapp_body = """
  <section style="padding-bottom:32px">
    <div class="wrap narrow center reveal">
      <p class="eyebrow">The guest app</p>
      <h1 class="display">Every stay arrives planned</h1>
      <p class="lead">Each Ophir guest gets a private trip page: what's ready when they arrive, every day planned around the forecast, add-ons they can book and pay for, and Ask Ophir for any question, any hour.</p>
    </div>
  </section>
  <section style="padding-top:0">
    <div class="wrap" style="max-width:1100px"><img src="/assets/guest-app-preview.jpg" width="2012" height="1300" alt="Four screens from the Ophir Stays guest app: arrival checklist, a day-by-day itinerary, suggested add-ons and Ask Ophir" style="width:100%;height:auto;display:block;border:1px solid var(--line)"></div>
    <div class="wrap narrow article" style="margin-top:32px">
      <p>A sample itinerary for a family ski week at a home near Purgatory. Every guest's page is built from what they tell us before they arrive, then adjusted as the weather changes.</p>
      <p><a href="/stay">See how a stay works</a> · <a href="/owners">For owners</a></p>
    </div>
  </section>
"""
guestapp = page('The Ophir Guest App · Ophir Stays', 'Every Ophir Stays guest gets a private trip page: arrival checklist, daily plans built around the forecast, add-ons and Ask Ophir.', '/guest-app', 'stay', guestapp_body, image='/assets/guest-app-preview.jpg')


estimate_body = f'''
  <section class="tint" id="estimate" style="padding-top:72px">
    <div class="wrap split top">
      <div class="reveal">
        <p class="eyebrow">Free earnings estimate</p>
        <h1 class="display">What could this home earn?</h1>
        <p class="lead">For owners and agents. Tell us about the home and within 24 hours you get a three-page report: expected rent month by month, what the owner keeps after every cost, comparable homes and our terms.</p>
        <p class="fine" style="margin-top:20px"><a href="/assets/ophir-earnings-estimate-sample.pdf">See a sample report</a></p>
        <p class="fine" style="margin-top:12px">Casey checks every number himself before it goes out. Questions? <a href="mailto:casey@ophirstays.com">casey@ophirstays.com</a> or 970-779-8992.</p>
      </div>
      <div class="reveal" id="estimate-box">
        {ESTIMATE_FORM}
        <div class="thanks" tabindex="-1"><svg aria-hidden="true"><use href="#summit"/></svg><h3>Thank you. We have your request.</h3><p style="color:var(--muted);margin:12px 0 0">Casey will check the numbers and email the report within 24 hours.</p></div>
      </div>
    </div>
  </section>
'''
estimate_page = page('Free Durango Vacation Rental Earnings Estimate · Ophir Stays', 'Owners and agents: get a free three-page earnings report on any Durango home within 24 hours. Monthly rent, what the owner keeps, comparable homes.', '/estimate', 'owners', estimate_body, FORM_JS)

# ---------------- BUYERS ----------------
BUY_FAQ = [
 ('Does it cost anything?', 'No. The estimate and the rental check are free, and you owe nothing unless you buy the home and sign with Ophir.'),
 ('Can you tell me if a home can rent nightly?', 'We check the parcel (city or county), the city permit status if it is in town, and the HOA covenants we can get. We tell you what we find and what to confirm in writing during your inspection period. It is not legal advice, and the final word is the HOA and the city.'),
 ('How fast can the home take guests after closing?', 'Usually two to four weeks: photos, linens, a smart lock, the gear room and listings. If you tell us your closing date early, we can have most of it lined up before you get the keys.'),
 ('I already have an agent. Does this change anything?', 'No. Keep your agent. We send the report to you, and to them if you like. Agents can also request it for you.'),
]
buy_faq_html = ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q,a in BUY_FAQ)
POST_LD['/buying'] = '<script type="application/ld+json">' + _json.dumps({"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in BUY_FAQ]}) + '</script>'
buying_body = f"""
  <section class="center" style="padding-bottom:48px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">For buyers</p>
      <h1 class="display">Buying a vacation rental in Durango?</h1>
      <hr class="rule">
      <p class="lead">Know what it will earn before you make an offer. Tell us about the home and within 24 hours you get a free earnings report from a local manager: rent month by month, what you keep after every cost, and whether the home can rent nightly at all.</p>
      <p style="margin-top:32px"><a class="btn btn-rust" href="#estimate">Get a free estimate</a></p>
    </div>
  </section>
  <div class="wrap">{photo('hero-fireplace', 'A great room with the fire lit at dusk in a Durango mountain home')}</div>

  <section>
    <div class="wrap narrow article">
      <h2>Three things to check before you offer</h2>
      <p><strong>1. City or county.</strong> Inside Durango city limits, nightly rentals need a city permit, the residential permits are capped with waitlists, and <strong>a permit ends when the home sells</strong>. If the listing says "great rental," ask whether the permit survives the sale. It doesn't. In unincorporated La Plata County there is no rental permit, only lodging and sales tax.</p>
      <p><strong>2. The HOA.</strong> In the county, the covenants are usually the real answer. Some of the area's best neighborhoods, including the Glacier Club, Edgemont and Sky Ridge, don't allow short-term rentals at all. Get it in writing from the HOA during your inspection period.</p>
      <p><strong>3. The seller's numbers.</strong> A seller's rental history reflects their manager, their pricing and how often they used the home themselves. We build your estimate from comparable Durango homes, then check it against the seller's numbers if you have them.</p>
      <p class="fine">More detail in <a href="/journal/durango-short-term-rental-rules">the full city and county rental rules</a>. A plain-English summary, not legal advice.</p>

      <h2>What you get</h2>
      <ul>
        <li><strong>A three-page earnings report within 24 hours.</strong> Expected rent by month, a range, and what you keep after booking fees, management, utilities, supplies and a repair reserve. <a href="/assets/ophir-earnings-estimate-sample.pdf">See a sample.</a></li>
        <li><strong>A rental check.</strong> City or county, permit status, and what we know about the HOA.</li>
        <li><strong>A setup list.</strong> What the home needs to rent well (hot tub, gear room, beds for a group) and roughly what it costs.</li>
        <li><strong>A manager lined up at closing.</strong> If you buy and choose Ophir, the home can be ready for guests within weeks of getting the keys, at our founding rate of 22% for the first ten homes.</li>
      </ul>
      <p>Casey Roberts runs Ophir and checks every number himself. He's lived in Durango for 23 years and rides, skis and fishes the places your guests will come for.</p>

      <h2>Questions buyers ask</h2>
      <div class="faq">{buy_faq_html}</div>
      <p class="fine" style="margin-top:20px">Agents: request a report for your buyer <a href="/estimate?role=agent">here</a>, or send them this page.</p>
    </div>
  </section>

  <section class="tint" id="estimate">
    <div class="wrap split top">
      <div class="reveal">
        <p class="eyebrow">Free earnings estimate</p>
        <h2 class="display">What could this home earn?</h2>
        <p class="lead">The address or listing link, bedrooms and asking price are enough to start. The more you tell us, the sharper the numbers.</p>
        <p class="fine" style="margin-top:20px">Questions? <a href="mailto:casey@ophirstays.com">casey@ophirstays.com</a> or 970-779-8992.</p>
      </div>
      <div class="reveal" id="estimate-box">
        {ESTIMATE_FORM.replace('id="estimate-form"', 'id="estimate-form" data-role="buyer"', 1)}
        <div class="thanks" tabindex="-1"><svg aria-hidden="true"><use href="#summit"/></svg><h3>Thank you. We have your request.</h3><p style="color:var(--muted);margin:12px 0 0">Casey will check the numbers and email your report within 24 hours.</p></div>
      </div>
    </div>
  </section>
"""
buying_page = page('Buying a Vacation Rental in Durango? Free Earnings Estimate · Ophir Stays',
                   'Buying a short-term rental in Durango? Free earnings report in 24 hours from a local manager: monthly rent, what you keep, and whether it can rent nightly.',
                   '/buying', 'owners', buying_body, FORM_JS, image='/assets/photos/hero-fireplace.jpg')

# ---------------- OPHIR RESIDENCE (private home care for homes that aren't rented) ----------------
# Two memberships. Prices live here and in api/residence.js (labels only). No rentals involved.
RES_TIERS = [
  dict(key='watch', n='1', name='Watch', price='$395', unit='a month, founding price',
       line='Someone local in your home every single week, with photos after every visit.',
       items=['A documented check every week, inside and out, with dated photos of the thermostat and water, the record many insurers look for', 'Extra checks after big storms and hard freezes', 'A local key holder and emergency contact', 'Vendors scheduled, let in and checked: plow, hot tub, repairs', 'A full professional clean after any stay, on request'],
       who='Owners who want to know the home is fine, every week.'),
  dict(key='residence', n='2', name='Residence', price='$895', unit='a month, founding price', feature=True,
       line='Everything in Watch, and the home ready every time you land.',
       items=['Arrival prep for every stay: heat up, driveway plowed, hot tub hot, groceries in, beds made', 'Home closure when you leave: thermostat back down, water and hot tub set for an empty house, gas appliances off, trash out, locked up', 'A full professional clean by Peaks &amp; Polish after every stay, with the laundry done, the fridge cleared and the home set for the season', 'A host on text for your whole stay, with no hourly concierge fees: tables, tee times, rides, gear, a chef', 'A seasonal maintenance calendar, kept and carried out for you'],
       who='Owners who want to walk in and start their trip.'),
]
def res_tier(t):
    li = ''.join(f'<li>{x}</li>' for x in t['items'])
    return f'''<div class="rung reveal{' rung-feature' if t.get('feature') else ''}"><p class="rung-n">{t['n']}</p><h3>{t['name']}</h3><div class="rung-price"><b>{t['price']}</b><span>{t['unit']}</span></div>
        <p class="rung-line">{t['line']}</p><ul class="res-list">{li}</ul><p class="rung-for"><span>For</span> {t['who']}</p><a class="btn btn-rust rung-cta" href="#ask" data-plan="{t['key']}">Ask about {t['name']}</a></div>'''
RES_FAQ = [
 ('Do I have to rent my home?', 'No. Residence is for homes that are not rented, by choice or because the neighborhood does not allow it. No guests, no listings, no strangers in the house.'),
 ('What does a weekly check cover?', 'Heat and thermostat, water and signs of leaks, doors, windows and locks, appliances, the hot tub, the roof line and driveway from the ground, deliveries and mail, and anything that looks different from last week. You get a short report with photos the same day. <a href="/assets/docs/ophir-residence-sample-weekly-report.pdf">See a sample report</a>.'),
 ('Does this help with my insurance?', 'It can. Most homeowners policies only cover frozen pipes if heat was kept on in the home or the water was shut off and drained, and many limit coverage once a home sits empty for 30 to 60 days. Every weekly report records the thermostat reading and the water check with dated photos, so you have a written record that the home was looked after. Coverage terms vary by insurer, so ask yours what it counts and whether it lowers your premium. Some insurers also discount for automatic water shutoff valves, which we can have installed.'),
 ('What happens when something is wrong?', 'You hear from us the same day with photos and what we suggest. For anything urgent, like a leak or no heat in a freeze, someone is at the home within four hours and we call the right trade while we are on the way to you.'),
 ('Is the home cleaned after I leave?', 'Yes. After every owner stay, Peaks &amp; Polish gives the home a full professional clean: beds stripped and remade, every duvet cover washed, kitchen and baths done, and photos of every room before they lock up. They were voted first place in the Durango Herald\'s 2026 Best of Durango and La Plata County. Residence members get it after every stay without asking. Watch members can add it to any stay. The clean is billed at their own invoice, with no markup.'),
 ('What costs extra?', 'The work itself. Plowing, hot tub service, cleaning, repairs and groceries are billed at the vendor\'s own invoice, with no markup and the invoice attached. Trip add-ons are different: ski and bike rentals, rides, guides and a private chef are booked at the partner\'s own price with no markup, and some come with a discount for members. Residence covers arrival prep for every stay, and there are no hourly concierge fees and no holiday surcharges. Nothing is ordered above a limit you set without your OK.'),
 ('Is there a contract?', 'Six months to start, then month to month. Thirty days\' notice to leave, no exit fee. Winter only works too: six months, November to April, then stop or carry on.'),
 ('Does the price change for a large home?', 'Prices are for homes up to 6,000 square feet. Larger homes, estates and properties with guest houses are quoted, because a proper weekly walkthrough takes longer.'),
 ('Who has my keys?', 'Ophir, and only Ophir. Vendors are let in and out by us. They do not get door codes.'),
 ('Is there a summer-only option?', 'Yes. Summer Watch is $295 a month for a visit every other week from May through October. From November through April it switches to weekly Watch at $395, because in a mountain winter a problem cannot wait two weeks.'),
 ('I just bought a home in Durango. Can you set it up?', 'Yes. New owner setup is $1,500: utilities moved into your name, locks re-keyed, Wi-Fi, thermostat and cameras set up, every system walked and labeled, a home manual and vetted trades list, a first deep clean and stocked kitchen, and a video record of the home for your insurance. The fee covers our time; the locksmith, devices, groceries and clean are billed at cost.'),
 ('Can you look after a home in the Glacier Club, Edgemont, Sky Ridge or Dalton Ranch?', 'Yes. Those neighborhoods do not allow nightly rentals, and Residence has nothing to do with renting. It is care for the home and for you when you are here.'),
 ('What if I decide to rent the home later?', 'If your neighborhood allows it, Ophir Stays manages a small collection of rental homes with the same team. You can move across at any time.'),
]
res_faq_html = ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in RES_FAQ)
POST_LD['/residence'] = '<script type="application/ld+json">' + _json.dumps({"@context": "https://schema.org", "@graph": [
  {"@type": "Service", "@id": SITE + "/residence#service", "name": "Ophir Residence", "serviceType": "Private home management and home watch", "url": SITE + "/residence", "provider": {"@id": ORG_ID},
   "description": "Private home care for Durango second homes that are not rented: a documented weekly check, one local contact for every vendor, and the home ready each time the owner arrives.",
   "areaServed": ["Durango, CO", "Animas Valley, CO", "Hermosa, CO", "Purgatory, CO", "La Plata County, CO"],
   "offers": [{"@type": "Offer", "name": "Watch", "price": "395", "priceCurrency": "USD", "description": "Weekly documented home check, storm checks, key holder and vendor coordination. Per month."},
              {"@type": "Offer", "name": "Residence", "price": "895", "priceCurrency": "USD", "description": "Everything in Watch plus arrival prep and home closure for every stay, and a host during every stay. Per month. Founding price for the first ten homes."}]},
  {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in RES_FAQ]}]}) + '</script>'
RES_FORM = """<form class="form" id="res-form" novalidate>
          <div class="field"><label for="r-name">Your name</label><input id="r-name" name="name" autocomplete="name" required></div>
          <div class="field"><label for="r-email">Email</label><input id="r-email" name="email" type="email" autocomplete="email" required></div>
          <div class="field"><label for="r-phone">Phone</label><input id="r-phone" name="phone" type="tel" autocomplete="tel"></div>
          <div class="field"><label for="r-plan">I'm interested in</label><select id="r-plan" name="plan"><option value="">Not sure yet</option><option value="firstcheck">A free first check</option><option value="watch">Watch, $395 a month</option><option value="residence">Residence, $895 a month</option><option value="summer">Summer Watch, $295 a month</option><option value="newowner">New owner setup, $1,500</option></select></div>
          <div class="field full"><label for="r-addr">Home address or neighborhood</label><input id="r-addr" name="address" autocomplete="street-address" required></div>
          <div class="field"><label for="r-use">How often are you here?</label><select id="r-use" name="visits"><option value="">Select</option><option>A few weeks a year</option><option>One season a year</option><option>Most months</option><option>I live here and travel often</option></select></div>
          <div class="field"><label for="r-now">Who looks after it now?</label><select id="r-now" name="current_care"><option value="">Select</option><option>No one</option><option>A neighbor or friend</option><option>A caretaker or company</option><option>I do, from a distance</option></select></div>
          <div class="field full"><label for="r-src">How did you hear about us?</label><input id="r-src" name="source" placeholder="A friend, an agent, a letter…"></div>
          <div class="field full"><label for="r-notes">Anything we should know about the home?</label><textarea id="r-notes" name="notes" placeholder="Hot tub, long driveway, a caretaker you already like…"></textarea></div>
          <div class="hp" aria-hidden="true"><label for="r-web">Website</label><input id="r-web" name="website" tabindex="-1" autocomplete="off"></div>
          <div class="field full"><button class="btn btn-rust" type="submit">Ask about my home</button><p class="form-status" role="status" aria-live="polite"></p></div>
        </form>"""
RES_JS = '''
<style>.res-ladder{grid-template-columns:repeat(2,minmax(0,1fr));max-width:860px;margin:0 auto}.res-list{margin:18px 0 0;padding:0 0 0 18px;font-size:16px;line-height:1.5}.res-list li{margin:0 0 8px}.res-ladder .rung-cta{margin-top:18px;align-self:flex-start}@media (max-width:700px){.res-ladder{grid-template-columns:1fr}}</style>
<script>
(function(){
  var f=document.getElementById('res-form'),box=document.getElementById('res-box'),st=f.querySelector('.form-status');
  if(location.hash==='#first-check'){var sel=document.getElementById('r-plan');if(sel)sel.value='firstcheck'}
  var q=new URLSearchParams(location.search);if(q.get('from')==='letter')f.source.value='Letter from Casey';
  document.querySelectorAll('[data-plan]').forEach(function(a){a.addEventListener('click',function(){f.plan.value=a.dataset.plan})});
  f.addEventListener('submit',async function(e){
    e.preventDefault();st.className='form-status';
    var miss=[].filter.call(f.querySelectorAll('[required]'),function(i){return !i.value.trim()});
    if(miss.length){st.textContent='Please add your name, email and the home address or neighborhood.';st.classList.add('err');miss[0].focus();return}
    if(!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(f.email.value)){st.textContent='Please check your email address.';st.classList.add('err');f.email.focus();return}
    var btn=f.querySelector('button');btn.disabled=true;btn.textContent='Sending…';
    try{
      var r=await fetch('/api/residence',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.fromEntries(new FormData(f)))});
      if(!r.ok)throw 0;
      box.classList.add('sent');box.querySelector('.thanks').focus();
    }catch(_){
      st.textContent='Something went wrong. Please email casey@ophirstays.com and we\\'ll reply today.';st.classList.add('err');
      btn.disabled=false;btn.textContent='Ask about my home';
    }
  });
})();
</script>'''
residence_body = f"""
  <section class="center" style="padding-bottom:48px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">Ophir Residence</p>
      <h1 class="display">Your Durango home, looked after while you're away and ready when you land.</h1>
      <hr class="rule">
      <p class="lead">Private home care for homes that aren't rented. Someone local in the house every week, one person to text for anything it needs, and the heat on, the driveway clear and the fridge stocked when you arrive.</p>
      <p style="margin-top:32px"><a class="btn btn-rust" href="#ask">Ask about my home</a></p>
    </div>
  </section>
  <div class="wrap"><div class="photo"><img src="/assets/photos/hero-fireplace.jpg" alt="A mountain great room with the fire lit, leather chairs and coffee waiting" loading="lazy"></div></div>

  <section>
    <div class="wrap narrow article">
      <h2>A mountain home doesn't sit still</h2>
      <p>Pipes freeze. A storm drops two feet on the driveway the night before you fly in. The hot tub goes green in a month. Most owners learn about it when they open the door, or when a neighbor calls.</p>
      <p>Residence puts one local team between you and all of it. We are in the home every week, we send you what we saw, and we deal with what we find. When you're coming, you tell us the date and we get the house ready.</p>
      <p>It has nothing to do with renting. No guests, no listings. This is for the home you keep for yourself.</p>
    </div>
  </section>

  <section class="tint" id="plans">
    <div class="wrap">
      <p class="eyebrow center">Two ways to do it</p>
      <h2 class="display center">Pick the one that fits how you use the home.</h2>
      <div class="ladder res-ladder" style="margin-top:40px">{''.join(res_tier(t) for t in RES_TIERS)}</div>
      <div class="res-summer reveal"><p class="eyebrow">Summer only</p><p><b>Summer Watch, $295 a month.</b> A visit every other week from May through October, with the same photo report. From November it switches to weekly Watch at $395, because a frozen pipe can't wait two weeks. <a href="#ask" data-plan="summer">Ask about Summer Watch</a></p></div>
      <p class="fine center" style="margin-top:24px;max-width:720px;margin-left:auto;margin-right:auto">Founding prices: the first ten homes keep these prices for as long as they stay. After that, Watch is $495 and Residence is $995 a month. Prices are for homes up to 6,000 sq ft within 30 minutes of town; larger homes, estates and homes farther out, like Vallecito Lake, are quoted. Winter only? Six months, November to April, is fine. No holiday surcharges and no hourly concierge fees. Home vendor work (plowing, hot tub service, repairs, cleaning) and groceries are billed at the vendor's own invoice, with no markup and the invoice attached. Trip add-ons like ski and bike rentals, rides and guides are at the partner's own price with no markup, and some come with a member discount. Six months to start, then month to month.</p>
    </div>
  </section>

  <section id="new-owner">
    <div class="wrap narrow">
      <p class="eyebrow center">Just bought in Durango?</p>
      <h2 class="display center">New owner setup, $1,500.</h2>
      <p class="lead center">Most people who buy a second home here didn't build it and don't know who to call. In the first two weeks we make the house yours.</p>
      <ul class="standard" style="margin-top:28px">
        <li><b>Utilities and services</b> moved into your name: power, gas, water, trash, internet</li>
        <li><b>Locks re-keyed</b> or a smart lock installed, and the garage codes changed</li>
        <li><b>Wi-Fi, thermostat and cameras</b> set up so you can see the house from home</li>
        <li><b>A walk-through of every system,</b> with the shutoffs labeled and photographed</li>
        <li><b>A home manual</b> and a vetted list of local trades: plumber, electrician, HVAC, plow, hot tub, cleaner</li>
        <li><b>A first deep clean</b> and the kitchen stocked for your first stay</li>
        <li><b>A video record of every room</b> for your insurance, kept in a folder in your name</li>
      </ul>
      <p class="fine center" style="margin-top:18px">The $1,500 covers our time. The locksmith, devices, groceries and deep clean are billed at cost.</p>
      <p class="center" style="margin-top:28px"><a class="btn btn-rust" href="#ask" data-plan="newowner">Ask about new owner setup</a></p>
      <p class="fine center">Realtors: a good closing gift for buyers. <a href="sms:+19707798992">Text Casey</a> for the agent one-pager.</p>
    </div>
  </section>

  <section>
    <div class="wrap">
      <p class="eyebrow center">How it works</p>
      <h2 class="display center">Three steps.</h2>
      <ol class="steps steps3">
        <li><h3>We walk the home with you</h3><p>In person or on video. We learn the systems, the shutoffs, the quirks and who you already trust to work on it, and film every room so you have a record for your insurance.</p></li>
        <li><h3>We check it every week</h3><p>A short report with photos after each visit. If something needs doing, you get the fix and the cost before we start.</p></li>
        <li><h3>You tell us when you're coming</h3><p>Send the dates and a grocery list. Walk in to a warm house, then text your host for anything else. When you leave, just lock the door. A full professional clean follows every stay.</p></li>
      </ol>
    </div>
  </section>

  <section class="tint">
    <div class="wrap split top">
      <div class="reveal">
        <p class="eyebrow">While you're here</p>
        <h2 class="display">A host, not a help line.</h2>
        <p class="lead">Residence members get the same local host our guests do. Your private home page has an Ask Ophir button: the house, the car, a driver, a guide, a table. Ask once and it's handled, with where it stands right on the page.</p>
      </div>
      <div class="reveal article">
        <ul>
          <li><strong>Rides.</strong> Airport pickups and a driver for dinner or a day in Silverton.</li>
          <li><strong>Gear.</strong> Skis fitted at the house, bikes delivered, tuned and waiting.</li>
          <li><strong>Tables and tee times.</strong> Booked at the places locals go.</li>
          <li><strong>The car.</strong> Tires swapped, serviced and washed before you arrive.</li>
          <li><strong>The water.</strong> A fly fishing guide on the Animas or a day on the lake.</li>
          <li><strong>The house.</strong> A private chef, a mid-stay clean, a massage on the deck.</li>
          <li><strong>The day.</strong> A guide on the river, a route for the morning, a plan for the weather.</li>
        </ul>
        <p class="fine">Partner services are billed at the partner's price. The planning is part of your membership.</p>
      </div>
    </div>
  </section>

  <section>
    <div class="wrap narrow article">
      <h2>Who looks after it</h2>
      <p>Ophir is locally owned and run by Casey Roberts, who has lived in Durango for 23 years. We keep the number of homes small on purpose, so the person checking your home knows it, and the person you text knows you.</p>
      <p>We take a small number of Residence homes each season. When we're full, there's a waiting list.</p>
      <h2>Discretion</h2>
      <p>We don't talk about who we look after. Your name, your address and your home stay private: never in our photos, our posts or our conversations around town. Keys and codes are held by Ophir and given only to the person doing the job, for that visit.</p>
      <h2>Questions owners ask</h2>
      <div class="faq">{res_faq_html}</div>
    </div>
  </section>

  <section class="tint" id="ask">
    <div class="wrap split top">
      <div class="reveal">
        <span id="first-check" style="display:block;position:relative;top:-110px"></span><p class="eyebrow">Start here</p>
        <h2 class="display">Your first check is free.</h2>
        <p class="lead">We'll visit your home once, inside and out: water, heat, doors, windows, roof and snow. You get the photos and a short note the same day. No membership and nothing to sign.</p>
        <p>Or tell us about the home and Casey will set up a walk-through, in person or on video.</p>
        <p class="fine" style="margin-top:20px">Or reach him directly: <a href="mailto:casey@ophirstays.com">casey@ophirstays.com</a> or <a href="tel:+19707798992">970-779-8992</a>.</p>
      </div>
      <div class="reveal" id="res-box">
        {RES_FORM}
        <div class="thanks" tabindex="-1"><svg aria-hidden="true"><use href="#summit"/></svg><h3>Thank you. We have your note.</h3><p style="color:var(--muted);margin:12px 0 0">Casey will reply within a day to set up a walk-through.</p></div>
      </div>
    </div>
  </section>
"""
residence_page = page('Ophir Residence · Private Home Care for Durango Second Homes',
                      'Home care for Durango homes that aren’t rented: a weekly check with photos, one contact for every vendor, the house ready when you arrive. From $395 a month.',
                      '/residence', 'residence', residence_body, RES_JS, image='/assets/photos/hero-fireplace.jpg')

os.makedirs('journal', exist_ok=True); os.makedirs('homes', exist_ok=True); os.makedirs('trails', exist_ok=True)

# ---------------- AREA: PURGATORY ----------------
PURG_FAQ = [
 ('Can I rent my Purgatory condo or home nightly?', 'Usually yes. Unincorporated La Plata County, where Purgatory sits, has no short-term rental permit. The answer comes from your HOA covenants. Most resort condos and townhomes rent nightly today; Glacier Club homes do not. We check your documents before you sign anything.'),
 ('What does a Purgatory vacation home earn?', 'In our model, a 2-bedroom condo earns about $40,000 a year in rent, a 3-bedroom townhome with a hot tub about $64,000, and a 4-bedroom home with a hot tub and views about $94,000. About two-thirds of it comes in December through March. We send a free estimate for your home within 24 hours.'),
 ('I already have a manager. Can I switch in the middle of ski season?', 'Yes. We start the day after the last stay your current manager keeps, honor every reservation that moves to us, and handle the handoff. Many owners sign in the fall and start in January.'),
]
POST_LD['/areas/purgatory'] = '<script type="application/ld+json">' + _json.dumps({"@context":"https://schema.org","@graph":[
  {"@type":"Service","name":"Vacation rental management at Purgatory","serviceType":"Vacation rental management","provider":{"@type":"LocalBusiness","name":"Ophir Stays","url":"https://ophirstays.com","telephone":"+1-970-779-8992","address":{"@type":"PostalAddress","addressLocality":"Durango","addressRegion":"CO","postalCode":"81301","addressCountry":"US"}},"areaServed":{"@type":"Place","name":"Purgatory, Durango Mountain, Colorado"},"url":"https://ophirstays.com/areas/purgatory"},
  {"@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in PURG_FAQ]},
  {"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Ophir Stays","item":"https://ophirstays.com/"},{"@type":"ListItem","position":2,"name":"For owners","item":"https://ophirstays.com/owners"},{"@type":"ListItem","position":3,"name":"Purgatory","item":"https://ophirstays.com/areas/purgatory"}]}]}) + '</script>'
purg_faq_html = ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q,a in PURG_FAQ)
purg_body = f"""
  <section class="center" style="padding-bottom:40px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">Areas · Purgatory and Durango Mountain</p>
      <h1 class="display">Rental management for Purgatory homeowners</h1>
      <p class="post-meta">By Casey Roberts · October 2026</p>
      <p class="note" style="margin-top:18px;text-align:left">Planning a ski trip instead? See <a href="/purgatory-vacation-rentals">Purgatory Resort vacation rentals: where to stay</a>, our guide to slopeside condos, mountain homes and when to book.</p>
    </div>
  </section>
  <div class="wrap">{photo('hero-ski', 'Skiers touring below the San Juan peaks near Purgatory')}</div>
  <section style="padding-top:56px">
    <div class="wrap narrow article">
      <p><strong>Purgatory is the strongest rental market we serve. Most resort condos and homes can rent nightly, and about two-thirds of a home's year is earned from December through March. Here is what's allowed, what homes earn, and how we run them.</strong></p>

      <h2>Can you rent here?</h2>
      <p>Purgatory sits in unincorporated La Plata County. The county has no short-term rental permit, so the real answer is your HOA. This is where things stand for the neighborhoods we work in:</p>
      <div class="table-wrap"><table class="data wrap">
        <thead><tr><th scope="col">Neighborhood</th><th scope="col">Nightly rentals</th></tr></thead>
        <tbody>
          <tr><th scope="row">Purgatory Village condos (Angelhaus, Eolus, Needles, Sitzmark, Twilight View, Silverpick)</th><td>Yes</td></tr>
          <tr><th scope="row">Durango Mountain townhomes (Tacoma Village, Travertine, Alpenglow)</th><td>Yes</td></tr>
          <tr><th scope="row">Lake Purgatory, Lake of the Pines and Beaver Circle homes</th><td>Yes, check covenants</td></tr>
          <tr><th scope="row">Tamarron Lodge condos</th><td>Yes</td></tr>
          <tr><th scope="row">Glacier Club homes</th><td>No</td></tr>
          <tr><th scope="row">Cascade Village and homes north of the county line</th><td>San Juan County rules</td></tr>
        </tbody>
      </table></div>
      <p class="fine">"Yes" means homes in that neighborhood rent nightly today. Covenants differ by building and can change, so we read yours before you sign. Checked October 2026.</p>
      <p>Every stay owes the county's 2% lodging tax, 2% county sales tax and state sales tax. Airbnb and Vrbo collect some of these; we register for and remit the rest, including on direct bookings.</p>

      <h2>What a home here earns</h2>
      <div class="table-wrap"><table class="data">
        <thead><tr><th scope="col">Home</th><th scope="col">Rent a year</th><th scope="col">Owner keeps</th></tr></thead>
        <tbody>
          <tr><th scope="row">2-bedroom condo</th><td>$40,000</td><td>$18,200</td></tr>
          <tr><th scope="row">3-bedroom townhome, hot tub</th><td>$63,900</td><td>$28,700</td></tr>
          <tr><th scope="row">4-bedroom home, hot tub and views</th><td>$93,900</td><td>$47,600</td></tr>
        </tbody>
      </table></div>
      <p class="fine">From our estimate model for Purgatory. "Owner keeps" is after booking fees, Ophir's 22% founding rate, utilities, supplies, snow removal, a repair reserve and rental insurance, before mortgage and property tax. Your home will differ; your own estimate takes 24 hours.</p>
      <p>Winter carries the year. December through March brings in about two-thirds of the rent, July and August most of the rest. April, May and November are quiet, which is when we do the deep clean and the repairs, and when you can use the home yourself without costing much.</p>

      <h2>What guests come for</h2>
      <ul>
        <li>Ski days at Purgatory, with skis and boots sized and waiting in the gear room.</li>
        <li>Lift-served mountain biking and the alpine coaster in summer.</li>
        <li>Haviland Lake, Hermosa Creek Trail and the high passes toward Silverton.</li>
        <li>A hot tub at the end of the day. In our model it's one of the biggest lifts to a mountain home's rent.</li>
      </ul>

      <h2>Homes we take here</h2>
      <p>Every Ophir home meets one standard. At Purgatory that also means a ski room or closet for boots and gear, a plowed and reliable winter driveway, Wi-Fi of at least 100 Mbps, and beds for a group: most winter guests are families of six or more.</p>

      <h2>How we run a Purgatory home</h2>
      <ul>
        <li>The driveway is plowed and the walk cleared before every winter arrival.</li>
        <li>We check heat, heat tape and pipes in every cold snap, occupied or not.</li>
        <li>Rates move daily around holidays, spring break and powder forecasts.</li>
        <li>Guests are met on arrival, and their trip is planned before they come.</li>
        <li>Mud season brings a deep clean, a repair list for your approval and a photo report.</li>
      </ul>

      <h2>Questions owners ask</h2>
      <div class="faq">{purg_faq_html}</div>

      <p style="margin-top:36px"><a class="btn btn-rust" href="/owners#estimate">Get a free estimate for your Purgatory home</a></p>
      <p class="fine" style="margin-top:14px">Or read <a href="/journal/durango-short-term-rental-rules">the full city and county rental rules</a> and <a href="/owners">how Ophir works with owners</a>.</p>

      <h2 style="font-size:20px;margin-top:56px">Sources</h2>
      <p class="fine" style="margin:0">
        <a href="https://www.lpcgov.org/departments/finance___procurement/lodging_tax_information/be_a_good_neighbor_(vacation_rental).php" rel="noopener">La Plata County: Be a Good Neighbor (vacation rental)</a> (checked October 2026)<br>
        Neighborhood status from current nightly listings and HOA documents reviewed by Ophir, October 2026. This is a plain-English summary, not legal advice.
      </p>
    </div>
  </section>
"""
purg_page = page('Rental Management for Purgatory Homeowners · Ophir Stays',
                 'For owners of condos and homes at Purgatory and Durango Mountain: which can rent nightly, what they earn, and how a local manager runs them.',
                 '/areas/purgatory', 'owners', purg_body, image='/assets/photos/hero-ski.jpg')

# ---------------- GUEST GUIDE: PURGATORY VACATION RENTALS ----------------
PG_FAQ = [
 ("Are there vacation rentals at Purgatory Resort?", "Yes. Most are condos in Purgatory Village at the base of the lifts, with more in the homes and townhomes of the Durango Mountain neighborhoods above the village and in Cascade Village, about two miles north. For a big group, a home in the valley between the mountain and town gives you more space. Book holiday weeks by early fall."),
 ("How far is Purgatory from Durango?", "About 25 miles north on Highway 550, roughly 30 to 40 minutes by car in winter. Leave extra time on storm mornings; the road climbs over 2,000 feet."),
 ("Is it better to stay at Purgatory or in Durango?", "Stay at the mountain if skiing is the whole trip and you want to walk or drive five minutes to the lift. Stay in or near town if you want restaurants, the hot springs and a day or two off the slopes. Many families split it: a mountain home in the valley between the two."),
 ("When should I book a Purgatory vacation rental?", "For Christmas, New Year's, Presidents' Day and March spring break, book by early fall. January and early February are the quietest and best-value weeks of the season."),
 ("Does Ophir Stays have homes to book at Purgatory?", "Not yet. Our first homes open to guests in 2027. Join the list below and you'll hear first, with first pick of dates. Until then, we're happy to answer questions about where to stay."),
]
POST_LD['/purgatory-vacation-rentals'] = '<script type="application/ld+json">' + _json.dumps({"@context":"https://schema.org","@graph":[
  {"@type":"Article","headline":"Purgatory Resort vacation rentals: where to stay","datePublished":"2026-11-22","dateModified":"2026-12-02","author":{"@type":"Person","name":"Casey Roberts","url":"https://ophirstays.com/about"},"publisher":{"@type":"Organization","name":"Ophir Stays"},"mainEntityOfPage":"https://ophirstays.com/purgatory-vacation-rentals"},
  {"@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in PG_FAQ]}]}) + '</script>'
pg_faq_html = ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q,a in PG_FAQ)
pg_body = f'''
  <section class="center" style="padding-bottom:40px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">For guests · Purgatory Resort</p>
      <h1 class="display">Purgatory Resort vacation rentals: where to stay</h1>
      <p class="post-meta">By Casey Roberts · November 2026</p>
    </div>
  </section>
  <div class="wrap"><div class="photo"><img src="/assets/photos/library/needles-alpenglow-purgatory.jpg" alt="Alpenglow on the Needle Mountains above homes near Purgatory Resort" loading="lazy"></div></div>
  <section style="padding-top:56px">
    <div class="wrap narrow article">
      <p><strong>Purgatory Resort sits 25 miles north of Durango on Highway 550. Where you stay decides your trip: slopeside condos for the most ski time, the valley in between for space, or town for restaurants and the hot springs. Here is how a local would choose.</strong></p>

      <h2>The four places to stay</h2>
      <div class="table-wrap"><table class="data wrap">
        <thead><tr><th scope="col">Where</th><th scope="col">To the lifts</th><th scope="col">Best for</th></tr></thead>
        <tbody>
          <tr><th scope="row">Purgatory Village, at the base</th><td>Walk</td><td>Ski-first trips and families who want to come in for lunch</td></tr>
          <tr><th scope="row">Durango Mountain homes and townhomes, just off the base</th><td>A few minutes by car or shuttle</td><td>Groups who want more room and a hot tub</td></tr>
          <tr><th scope="row">Cascade Village, a few minutes north</th><td>About 5 minutes</td><td>Quiet, views of the Needles, good value</td></tr>
          <tr><th scope="row">Tamarron and the valley toward Durango</th><td>15 to 30 minutes</td><td>Splitting the trip between skiing and town</td></tr>
        </tbody>
      </table></div>

      <h2>Purgatory Village</h2>
      <p>The condos at the base put you closest to the lifts: from many you can walk over in boots, and some let you ski back close to the door. It's the easiest choice with small kids. Evenings are quiet; most dinners mean a drive to Durango.</p>

      <h2>Homes and townhomes at Durango Mountain</h2>
      <p>The neighborhoods around the base, from the townhomes off the main road to the homes around Lake Purgatory, give a group more bedrooms, a kitchen worth cooking in and, often, a hot tub. Check whether a home is a drive or a walk to the lift before you book.</p>

      <h2>Cascade Village</h2>
      <p>A few minutes north of the base on Highway 550, under the Needle Mountains. Quieter than the village, with big views and condos that often cost less for the same space.</p>

      <h2>Tamarron, the valley and Durango</h2>
      <p>Staying farther south trades a short drive for everything else: Durango's restaurants on Main Avenue, Trimble Hot Springs, the train and a day off skiing that doesn't feel like a wait. From downtown, plan on 30 to 40 minutes each way.</p>

      <h2>What to look for in a Purgatory rental</h2>
      <ul>
        <li><strong>A place for gear:</strong> a ski room, boot dryers or at least a heated garage.</li>
        <li><strong>A plowed, reliable driveway</strong> and parking that fits your cars, and four-wheel drive or snow tires for the road.</li>
        <li><strong>Beds for your whole group.</strong> Many winter groups are six or more.</li>
        <li><strong>A hot tub.</strong> After a full ski day, it's the thing guests mention most.</li>
        <li><strong>Someone local to call</strong> if the heat or the hot water quits on a cold night.</li>
      </ul>

      <h2>When to book</h2>
      <p>The ski season usually runs from late November into early April. Christmas, New Year's, Presidents' Day and March spring break fill first, so book those by early fall. January and early February have the shortest lift lines and the best rates.</p>

      <h2>Make it a Durango trip</h2>
      <p>Mix in a day in town: <a href="/journal/where-to-eat-durango">where to eat in Durango</a>, the hot springs, and in summer the <a href="/trails">mountain bike routes</a> from town and the high country around the resort.</p>

      <h2>Questions guests ask</h2>
      <div class="faq">{pg_faq_html}</div>
    </div>
  </section>
  <section class="tint">
    <div class="wrap narrow">
      <form class="su reveal" id="guest-list" data-list="guest" data-source="purgatory-guide" novalidate>
        <p class="eyebrow">Ophir Stays</p>
        <h2 class="display">Our homes open in 2027.</h2>
        <p>Mountain homes near Purgatory and Durango, run by a local who skis here. Join the list for first pick of dates.</p>
        <div class="nl-row">
          <label class="sr" for="pg-email">Email</label><input id="pg-email" name="email" type="email" autocomplete="email" placeholder="Your email" required>
          <button class="btn btn-rust" type="submit">Join the list</button>
        </div>
        <div class="hp" aria-hidden="true"><input name="website" tabindex="-1" autocomplete="off"></div>
        <p class="nl-status" role="status" aria-live="polite"></p>
      </form>
      <p class="fine" style="margin-top:20px">Own a home at Purgatory? <a href="/areas/purgatory">Vacation rental management at Purgatory</a>.</p>
    </div>
  </section>
'''
pg_page = page('Purgatory Resort Vacation Rentals: Where to Stay (2026-27) · Ophir Stays',
               'Purgatory vacation rentals compared by a local: slopeside condos, Durango Mountain homes, Cascade Village and town, with drive times to the lifts.',
               '/purgatory-vacation-rentals', 'stay', pg_body, SIGNUP_JS, image='/assets/photos/library/needles-alpenglow-purgatory.jpg')
os.makedirs('areas', exist_ok=True)

# ---------------- OWNER GUIDES + AREA PAGES (Nov 2026) ----------------
def lib(name, alt):
    return f'<div class="photo"><img src="/assets/photos/library/{name}.jpg" alt="{alt}" loading="lazy"></div>'

def guide_page(path, title, desc, eyebrow, h1, pic, body, faq=(), crumb='For owners', image='/assets/og.jpg', area=None, cta=('/owners#estimate', 'Get a free estimate'), month='November 2026', related=None, nav='owners', published='2026-11-22'):
    faq_html = ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)
    graph = [{"@type": "Article", "headline": h1, "datePublished": published, "author": {"@type": "Person", "name": "Casey Roberts", "url": "https://ophirstays.com/about"}, "publisher": {"@type": "Organization", "name": "Ophir Stays"}, "mainEntityOfPage": "https://ophirstays.com" + path},
             {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Ophir Stays", "item": "https://ophirstays.com/"}, {"@type": "ListItem", "position": 2, "name": crumb, "item": "https://ophirstays.com/owners"}, {"@type": "ListItem", "position": 3, "name": h1, "item": "https://ophirstays.com" + path}]}]
    if faq:
        graph.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    if area:
        graph.append({"@type": "Service", "name": f"Vacation rental management in {area}", "serviceType": "Vacation rental management", "provider": {"@type": "LocalBusiness", "name": "Ophir Stays", "url": "https://ophirstays.com", "telephone": "+1-970-779-8992"}, "areaServed": {"@type": "Place", "name": f"{area}, Colorado"}, "url": "https://ophirstays.com" + path})
    POST_LD[path] = '<script type="application/ld+json">' + _json.dumps({"@context": "https://schema.org", "@graph": graph}) + '</script>'
    html_body = f'''
  <section class="center" style="padding-bottom:40px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">{eyebrow}</p>
      <h1 class="display">{h1}</h1>
      <p class="post-meta">By Casey Roberts · {month}</p>
    </div>
  </section>
  <div class="wrap">{pic}</div>
  <section style="padding-top:56px">
    <div class="wrap narrow article">
{body}
      {('<h2>Questions owners ask</h2><div class="faq">' + faq_html + '</div>') if faq else ''}
      <p style="margin-top:36px"><a class="btn btn-rust" href="{cta[0]}">{cta[1]}</a></p>
{related if related is not None else '''      <p class="fine" style="margin-top:14px">Related: <a href="/journal/durango-short-term-rental-rules">city and county rental rules</a> · <a href="/journal/la-plata-county-short-term-rental-permit">La Plata County rentals, step by step</a> · <a href="/journal/switch-rental-managers-durango">how to switch managers</a> · <a href="/owner-checklist">the statement checklist</a> · <a href="/durango-by-month">Durango by month</a></p>'''}
    </div>
  </section>
'''
    return page(title, desc, path, nav, html_body, image=image)

AREA_NOTE = '<p class="fine">A plain-English summary from a local manager, not legal advice. HOA covenants differ by subdivision and change; we read yours before you sign anything. Checked November 2026.</p>'

# --- How to switch managers
SWITCH_FAQ = [
 ("Will I lose my reviews if I switch?", "It depends on whose account the listing lives on. If your Airbnb or Vrbo listing is under your own account, the reviews stay with you and we join as co-host. If it lives on your manager's account, the reviews usually stay with them, and your home starts a new listing. Ask your manager which it is before you give notice."),
 ("What happens to stays already booked?", "Every one is honored. Depending on your contract, your current manager either finishes the stays they booked, and we block those dates, or the reservations move to us. Either way the guest arrives to a home that's ready."),
 ("How long does a switch take?", "Most take 30 to 60 days from notice: your contract's notice period, then a week or two to photograph the home, set up the listing and stock it."),
 ("When is the best time to switch?", "In Durango, April to May or October to November. The calendar is quiet, so fewer stays are in the handoff and the home is ready before ski season or summer."),
 ("What does it cost to leave Ophir?", "Nothing. Thirty days' notice, no exit fee."),
]
switch_body = '''      <p><strong>Switching rental managers in Durango usually takes 30 to 60 days and costs nothing if you plan it around your contract. The work is in five places: your contract, your calendar, your listing, your home and your taxes. Here is how to handle each, in order.</strong></p>

      <h2>1. Read your contract first</h2>
      <p>Find four things before you say anything to anyone:</p>
      <ul>
        <li><strong>The notice period.</strong> Contracts commonly ask for 30 to 90 days, in writing.</li>
        <li><strong>Any termination fee.</strong> Some charge one in the first year, or a flat fee to leave.</li>
        <li><strong>Future bookings.</strong> Who keeps the stays already on the calendar, and whether the old manager earns a fee on them after you leave.</li>
        <li><strong>Who owns the listing.</strong> Whether your Airbnb and Vrbo listings, photos and reviews sit under your account or the manager's.</li>
      </ul>
      <p>Not sure what yours says? Send it to us and we'll read it with you before you decide anything.</p>

      <h2>2. Pick a start date</h2>
      <p>The best switches land in a quiet stretch: April to May, or October to November. Count back your notice period from that date, then give notice in writing. Email is usually enough; your contract says.</p>

      <h2>3. Plan for the stays already booked</h2>
      <p>Guests who booked your home should never feel the change. There are two common ways it goes:</p>
      <ul>
        <li><strong>Your old manager finishes their bookings.</strong> They host the stays they booked, and your new manager blocks those dates so nothing double-books.</li>
        <li><strong>The bookings move.</strong> Reservations transfer to the new manager, who contacts each guest with check-in details.</li>
      </ul>
      <p>At Ophir, every existing booking is honored either way, and the stays your old manager finishes count toward your first-year take-home under our guarantee.</p>

      <h2>4. Sort out the listing and the reviews</h2>
      <p>If the listing is on your own account, the switch is simple: the old manager is removed as co-host and the new one is added, and your reviews stay. If it's on the manager's account, your home will likely start a new listing. That costs some momentum for a few months, which is why good photos and early pricing matter most in the first season.</p>

      <h2>5. Hand over the home</h2>
      <ul>
        <li>Keys, garage remotes and lock codes. Change every code on the day of the switch.</li>
        <li>An inventory of what you own: linens, kitchen, gear, hot tub chemicals.</li>
        <li>Vendor contacts: cleaner, snow removal, hot tub, propane, trash.</li>
        <li>Your owner statements for the last twelve months. They set your baseline for our guarantee.</li>
      </ul>

      <h2>6. Update your taxes</h2>
      <p>Whoever collects lodging and sales tax on direct bookings changes with the manager. Make sure your old manager files through their last month, and your new one is registered from the first. In unincorporated La Plata County that means the state sales tax license that covers county sales and lodging tax; inside city limits, the city's taxes too.</p>

      <h2>A switch timeline</h2>
      <div class="table-wrap"><table class="data wrap">
        <thead><tr><th scope="col">When</th><th scope="col">What happens</th></tr></thead>
        <tbody>
          <tr><th scope="row">Week 1</th><td>Read the contract, pick a start date, get a free estimate and a copy of last year's statements.</td></tr>
          <tr><th scope="row">Week 1 to 2</th><td>Sign with the new manager and give written notice to the old one.</td></tr>
          <tr><th scope="row">During notice</th><td>Walkthrough, photos, listing setup. Booked stays are mapped and blocked.</td></tr>
          <tr><th scope="row">Start date</th><td>Codes change, the new listing goes live, the first guest is welcomed.</td></tr>
        </tbody>
      </table></div>
'''
switch_page = guide_page('/journal/switch-rental-managers-durango',
    'How to Switch Vacation Rental Managers in Durango · Ophir Stays',
    'Switching vacation rental managers in Durango: your contract, booked stays, listing and reviews, keys, taxes and a 30 to 60 day timeline.',
    'Owners', 'How to switch vacation rental managers in Durango', photo('hero-fireplace', 'A great room with the fire lit in a Durango mountain home'),
    switch_body, SWITCH_FAQ, image='/assets/photos/hero-fireplace.jpg')

WINTER_FAQ = [
 ("How often should someone check a vacant Durango home in winter?", "Weekly is the common standard for a home that sits empty through a mountain winter, plus a check after every big storm or hard freeze. Some insurance policies set a frequency for vacant homes, so ask your agent what yours requires."),
 ("What temperature should I leave the thermostat at?", "Most owners and insurers use 55°F as the floor. In a home with plumbing on exterior walls, in a crawlspace or over a garage, 58°F to 60°F buys more margin on a below-zero night."),
 ("Should I turn the water off when I leave?", "Shutting off the main water valve limits how much water a failed pipe can release, but it doesn't stop a pipe from freezing, and it can conflict with boilers, fire sprinklers or a well system. If you shut it off, keep the heat on and ask your plumber what your home's systems need."),
 ("Does homeowners insurance cover frozen pipes in a second home?", "Often only if heat was kept on or the water was shut off and drained, and many policies limit coverage once a home has been empty for 30 to 60 days. Policies differ, so ask your agent what yours says and whether it names a check frequency."),
 ("How much does home watch cost in Durango?", "Local home watch runs from about $150 a month for a visit every other week to $800 or more for weekly visits with arrival prep and vendor management. Ophir Residence is $395 a month for a weekly visit, and $895 with arrival prep and closing up for every stay, at founding prices."),
]
winter_body = '''      <p><strong>A Durango second home doesn't sit still in winter. Below-zero nights, heavy snow and power that drops for an hour at a time are normal from December to March. Most of what goes wrong in an empty house starts small and is found late. Here is how to leave a home so it's still warm and dry when you come back.</strong></p>

      <h2>Before you leave</h2>
      <ul>
        <li><b>Set the heat, and leave it on.</b> 55°F is the usual floor. Go to 58°F or 60°F if any plumbing runs along exterior walls, through a crawlspace or above a garage.</li>
        <li><b>Open the cabinet doors</b> under sinks on outside walls, so warm air reaches the pipes.</li>
        <li><b>Turn off the water to the washer and dishwasher</b> at their valves, and set the water heater to vacation mode.</li>
        <li><b>Know where the main water shutoff is,</b> and make sure whoever looks after the house does too.</li>
        <li><b>Check fuel.</b> On propane, ask for automatic delivery so the tank never runs low in January. On a well, make sure the pump house is heated.</li>
        <li><b>Clear the fridge,</b> forward the mail and stop packages, so nothing sits on the porch for weeks.</li>
        <li><b>Leave a few lights on timers</b> and the blinds the way you normally keep them.</li>
        <li><b>Turn off the hot tub,</b> or have it serviced and kept running. A hot tub that loses power in a freeze can crack.</li>
      </ul>

      <h2>What happens while it's empty</h2>
      <p><b>Heat fails quietly.</b> A furnace that trips, a power outage that doesn't restart the boiler, a propane tank that runs dry: the house cools for a day or two before a pipe goes. By the time a neighbor notices, the damage is done.</p>
      <p><b>Snow blocks what needs to breathe.</b> Drifts against the gas meter, the furnace intake or a high-efficiency vent can shut the heat off, or worse, push exhaust back into the house. After every storm, someone should clear them.</p>
      <p><b>Roofs and decks carry weight.</b> Ice builds at the gutters and eaves on cold nights after sunny days, and heavy snow sits on decks and over entries. Neither is a problem if someone sees it early.</p>
      <p><b>Small things become big ones.</b> A slow drip under a sink, a mouse in the pantry, a window left unlatched by a contractor: all easy on day three, expensive on day forty.</p>

      <h2>The insurance question</h2>
      <p>Many homeowners policies cover frozen pipes only if the heat was kept on or the water was shut off and drained, and many limit coverage once a home has been empty for 30 to 60 days. Some name how often a vacant home has to be checked. Ask your agent three questions: what counts as vacant, whether a check frequency is required, and what records they'd want after a claim. A dated photo of the thermostat and the water heater every week is the simplest record there is.</p>

      <h2>Who checks on it</h2>
      <p>A neighbor who walks through when they remember is better than nothing. A home watch service is better than a neighbor, and here is what separates a good one:</p>
      <ul>
        <li><b>Every week, inside and out,</b> not every other week, and an extra check after big storms.</li>
        <li><b>A written report with dated photos</b> of the thermostat, the water heater, under the sinks and the driveway, the same day.</li>
        <li><b>Insured and bonded,</b> with the people who hold your keys background-checked.</li>
        <li><b>A written agreement</b> with a response time for emergencies and a dollar limit above which they ask before spending.</li>
        <li><b>Vendors let in and checked,</b> and never given your door codes.</li>
        <li><b>Clear pricing:</b> what's included, what's billed at cost, and whether holidays cost extra.</li>
      </ul>

      <h2>When you're coming back</h2>
      <p>The best part of a looked-after home is arriving to it. Have the heat turned up the day before, the driveway and decks cleared that morning, the hot tub at temperature and a few groceries in the fridge. If you're flying into Durango, arrange the airport ride before you board, and if you're skiing, have the rentals fitted at the house so the first morning starts on the mountain.</p>

      <h2>How Ophir Residence does it</h2>
      <p>Ophir Residence looks after Durango second homes that aren't rented. Someone local walks the home every week, inside and out, and sends you a report with dated photos and the week's forecast for the house. We clear what the storm buried, schedule the plow, the hot tub service and any repairs, and check the work. Nothing is spent without your OK. When you're coming, you add your dates to your home's private page, and the house is warm, stocked and ready when you land. <a href="/assets/docs/ophir-residence-sample-weekly-report.pdf">See a sample weekly report</a>, or read <a href="/durango-home-watch">what a weekly visit covers</a>.</p>
'''
winter_page = guide_page('/journal/durango-second-home-winter-checklist',
    'Leaving a Durango Second Home for Winter: A Checklist',
    'How to leave a Durango second home for the winter: thermostat, water and pipes, snow and vents, insurance questions, and choosing a home watch service.',
    'Owners', 'Leaving your Durango second home for the winter: a checklist', lib('purg-storm-over-valley', 'A winter storm moving over the valley below Purgatory'),
    winter_body, WINTER_FAQ, crumb='Residence', image='/assets/photos/library/purg-storm-over-valley.jpg',
    cta=('/residence', 'See Ophir Residence'), month='December 2026', published='2026-12-22', nav='residence',
    related='      <p class="fine" style="margin-top:14px">Related: <a href="/durango-home-watch">Durango home watch</a> · <a href="/residence">Ophir Residence</a> · <a href="/assets/docs/ophir-residence-sample-weekly-report.pdf">a sample weekly report</a></p>')

# --- La Plata County permits, step by step
PERMIT_FAQ = [
 ("Do I need a short-term rental permit in La Plata County?", "Not outside city limits, as of November 2026. Unincorporated La Plata County has no short-term rental permit or license. You do need a Colorado sales tax license to collect state and county sales tax and the county lodging tax, and your HOA has to allow it. The county lists short-term rental rules as a future code amendment, targeted for the third quarter of 2027."),
 ("Is my home in the city or the county?", "Look up your parcel on the La Plata County assessor's map. An address that says Durango can still be in the county: most of the Animas Valley, Hermosa and Purgatory are."),
 ("Do Airbnb and Vrbo collect the taxes for me?", "On their own bookings, they collect and remit some or all of the state and local taxes. Check each platform's tax page for your address, and remit anything they don't collect. Direct bookings are always yours, or your manager's, to collect."),
]
permit_body = '''      <p><strong>There is no short-term rental permit in unincorporated La Plata County, as of November 2026. What you need is a Colorado sales tax license, your HOA's permission and a home that meets the county's good-neighbor guidelines. Inside Durango city limits it's different: you need a city permit first, and most are capped. Here are the steps for each.</strong></p>

      <h2>Step 1: City or county?</h2>
      <p>Everything depends on this. Look up your parcel on the La Plata County assessor's map. A Durango mailing address doesn't mean the city: most of the Animas Valley, Hermosa and the Purgatory area are unincorporated county.</p>

      <h2>In the county: five steps</h2>
      <ol>
        <li><strong>Get your HOA's answer in writing.</strong> In the county, covenants are usually the real rule. Some subdivisions ban stays under 30 days; others set their own registration.</li>
        <li><strong>Get a Colorado sales tax license.</strong> It's issued by the Colorado Department of Revenue, online. The state collects state sales tax, the county's 2% sales tax and the county lodging tax through it.</li>
        <li><strong>Check what the platforms collect.</strong> Airbnb and Vrbo collect some taxes on their own bookings. You file and remit the rest, including every direct booking.</li>
        <li><strong>Set the home up as the county recommends.</strong> A local contact who answers, shared with neighbors. Two guests per bedroom plus one. Parking on the property. Trash that keeps up. If you're on septic, ask La Plata County Public Health whether it can handle rental use.</li>
        <li><strong>Insure it for rental.</strong> Most homeowner's policies exclude short-term rental use. Get a policy that covers it.</li>
      </ol>
      <p>Hosting an event of 50 people or more, such as a wedding? That needs a separate county event permit.</p>

      <h2>Inside Durango city limits</h2>
      <ol>
        <li><strong>Check your zone.</strong> The city allows vacation rentals (stays of 1 to 29 nights) only in certain zones, and caps the permits in the main residential ones. Those caps are full, with waitlists.</li>
        <li><strong>Apply for a Limited Use Permit</strong> before you advertise, and get a city business license.</li>
        <li><strong>Register for city lodgers and sales taxes</strong> as well as the state license.</li>
        <li><strong>Know the permit doesn't transfer.</strong> A sale ends it, and a buyer starts again.</li>
      </ol>
      <p>Stays of 30 nights or more aren't regulated as vacation rentals by the city.</p>

      <h2>What could change</h2>
      <p>La Plata County lists short-term rentals among its planned code amendments, with a target of the third quarter of 2027. Nothing has been proposed in detail yet. If you're buying a home for its rental income, plan as if a county registration or permit could come, and watch for public hearings.</p>

      <h2>How Ophir handles it</h2>
      <p>Before we sign a home, we confirm city or county, read the HOA documents and check septic and parking. Once it's live, we hold the tax registration for direct bookings, remit monthly and act as the local contact.</p>

      <h2 style="font-size:20px;margin-top:48px">Sources</h2>
      <p class="fine" style="margin:0">
        <a href="https://www.lpcgov.org/services/community_development_services/planning/long_range_planning/code_amendments.php" rel="noopener">La Plata County: planned code amendments</a> (short-term rentals, target Q3 2027; checked November 2026)<br>
        <a href="https://cohost.freshdesk.com/support/solutions/articles/48000493608-la-plata-county-short-term-rental-guidelines" rel="noopener">La Plata County short-term rental guidelines, as summarized by a local manager</a><br>
        <a href="https://www.19pine.ai/short-term-rental-laws/colorado/durango/limited-use-permit" rel="noopener">City of Durango Limited Use Permit steps</a><br>
        A plain-English summary, not legal or tax advice. Confirm with the county, the city, the Colorado Department of Revenue and your HOA.
      </p>
'''
permit_page = guide_page('/journal/la-plata-county-short-term-rental-permit',
    'La Plata County Short-Term Rental Permit: Step by Step (2026) · Ophir Stays',
    "Do you need a short-term rental permit in La Plata County? Not outside city limits, as of November 2026. Tax license, HOA and city permit, step by step.",
    'Owners', 'La Plata County short-term rental permits, step by step', photo('home-1', 'A mountain home outside Durango in La Plata County'),
    permit_body, PERMIT_FAQ)

# --- Area pages
def area_body(lead, rent, guests, homes):
    return f'''      <p><strong>{lead}</strong></p>
      <h2>Can you rent here?</h2>
      {rent}
      {AREA_NOTE}
      <h2>What guests come for</h2>
      <ul>{''.join(f'<li>{g}</li>' for g in guests)}</ul>
      <h2>How we run a home here</h2>
      <ul>{''.join(f'<li>{h}</li>' for h in homes)}</ul>
      <p>Want numbers for your home? Our free estimate shows expected rent by month and what you keep, within 24 hours.</p>
'''

hermosa_page = guide_page('/areas/hermosa', 'Hermosa Vacation Rental Management · Ophir Stays',
    'Vacation rental management in Hermosa, north of Durango: whether you can rent nightly, what guests come for, and how a local manager runs a home.',
    'Areas · Hermosa', 'Vacation rental management in Hermosa', lib('bike-overlook', 'A mountain biker above the Animas Valley north of Durango'),
    area_body("Hermosa sits about ten miles north of downtown Durango on Highway 550, halfway between town and Purgatory. Homes here have room: acreage, valley views and space for gear. That makes them some of the best Basecamp Ready homes we know.",
      '<p>Hermosa is unincorporated La Plata County, so there is no rental permit. You need a state sales tax license for county sales and lodging tax, and your HOA or covenants decide the rest. Many Hermosa homes sit on acreage with no HOA at all.</p>',
      ['Hermosa Creek Trail, one of the best long rides in Colorado, starting minutes away.',
       'Purgatory in about 20 minutes, without paying resort prices to stay at the base.',
       'Downtown Durango in 15 minutes for dinner.',
       'The Durango and Silverton train running up the valley below.'],
      ['Snow cleared from the drive and walks before every winter arrival.',
       'Septic and well checked before we list, and on a schedule after.',
       'A gear room set up for bikes in summer and skis in winter.',
       'Rates priced around Purgatory holidays and summer trail season.']),
    area='Hermosa')

valley_page = guide_page('/areas/animas-valley', 'Animas Valley Vacation Rental Management · Ophir Stays',
    'Vacation rental management in the Animas Valley north of Durango, Colorado: rental rules, what guests come for, and how a local manager runs a valley home.',
    'Areas · Animas Valley', 'Vacation rental management in the Animas Valley', lib('son-durango-overlook', 'Looking down on Durango and the Animas Valley'),
    area_body("The Animas Valley runs north from Durango along the river, with homes on the West Side Road, East Animas Road and Highway 550. It's the quiet side of a Durango stay: big views, the river, and town ten minutes away.",
      '<p>Most of the valley is unincorporated La Plata County, so there is no county rental permit. A few homes near the north edge of town are inside city limits, where a city permit applies and most are capped. Look up your parcel, then check your covenants: some valley subdivisions limit short stays.</p>',
      ['The Animas River for fishing, floating and the river trail into town.',
       'Trimble Hot Springs, a few minutes up the valley from town.',
       'Purgatory in about 30 minutes, downtown in 10.',
       'The Durango and Silverton train passing through the valley.'],
      ['Snow removal on the drive and walks before every winter arrival.',
       'Irrigation, well and septic checks on homes that have them.',
       'Pricing around river season, fall colors and ski holidays.',
       'A local host who meets guests and plans their trip.']),
    area='Animas Valley')

cascade_page = guide_page('/areas/cascade', 'Cascade Village Vacation Rental Management · Ophir Stays',
    'Vacation rental management at Cascade Village near Purgatory, north of Durango: which county, the rental rules, and how a local manager runs a condo here.',
    'Areas · Cascade and Purgatory', 'Vacation rental management at Cascade Village', lib('needles-alpenglow-purgatory', 'Alpenglow on the Needle Mountains above homes near Purgatory'),
    area_body("Cascade Village sits a few minutes north of Purgatory on Highway 550, under the Needle Mountains. Condos here earn most of the year in ski season, with a strong summer behind it.",
      '<p>Cascade Village sits near the line between La Plata and San Juan counties, and the county decides which rules and taxes apply. Check your parcel on the assessor\'s map. San Juan County sets its own rules and taxes, and we confirm the current requirements with the county before we take on a Cascade home. Then the condo association decides whether nightly stays are allowed. Most Cascade Village condos rent nightly today.</p><p>For the rest of the mountain, see <a href="/areas/purgatory">vacation rental management at Purgatory</a>.</p>',
      ['Ski days at Purgatory, minutes away.',
       'The San Juan Skyway north to Silverton and Ouray.',
       'Summer hiking, biking and fishing at the edge of the Weminuche.',
       'Quiet: no resort base crowds outside the door.'],
      ['The walk cleared and heat checked before every winter arrival.',
       'Heat tape and pipes checked in every cold snap, occupied or not.',
       'Rates moved daily around holidays, spring break and powder forecasts.',
       'A deep clean and a repair report every mud season.']),
    area='Cascade Village, Durango Mountain')

# --- Landing page for mailed letters (QR code target)
LETTER_FORM = ESTIMATE_FORM.replace('name="source" placeholder="A friend, an agent, a letter…"', 'name="source" value="Letter from Casey"').replace('<option>Yes, with a manager</option>', '<option selected>Yes, with a manager</option>', 1)
letter_body = f'''
  <section class="center" style="padding-bottom:40px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">You got my letter</p>
      <h1 class="display">Thanks for scanning.</h1>
      <hr class="rule">
      <p class="lead">I'm Casey Roberts. I've lived in Durango for 23 years, and I run Ophir Stays, a local rental manager capped at twenty-five homes. Here's the short version, and a two-minute form for your free estimate.</p>
    </div>
  </section>
  <section style="padding-top:0">
    <div class="wrap">
      <div class="offer-grid">
        <div class="ocard"><p class="eyebrow">Keep more</p><h3 class="display">22%, locked for life.</h3><p>Our founding rate for the first ten homes. If you take home less in your first year than the year before, we refund the difference, up to our full fee.</p><a class="link" href="/owners#guarantee">How the guarantee works</a></div>
        <div class="ocard"><p class="eyebrow">Switch easily</p><h3 class="display">Every booked stay honored.</h3><p>Thirty days' notice to leave, no fee, no long contract. Here's <a href="/journal/switch-rental-managers-durango">how a switch works</a>, step by step, and <a href="/durango-by-month">how we fill every month</a>.</p><a class="link" href="/owner-checklist">Check your current statement</a></div>
      </div>
    </div>
  </section>
  <section class="tint" id="estimate">
    <div class="wrap split top">
      <div class="reveal">
        <p class="eyebrow">Free estimate</p>
        <h2 class="display">What would you keep with Ophir?</h2>
        <p class="lead">Send last year's rent if you have it, and I'll show you, line by line, what you would have kept. If I don't think we can do better, I'll tell you that too.</p>
        <p class="fine" style="margin-top:20px">Or call or text me: 970-779-8992 · <a href="mailto:casey@ophirstays.com">casey@ophirstays.com</a></p>
      </div>
      <div class="reveal" id="estimate-box">
        {LETTER_FORM}
        <div class="thanks" tabindex="-1"><svg aria-hidden="true"><use href="#summit"/></svg><h3>Thank you. I have your request.</h3><p style="color:var(--muted);margin:12px 0 0">I'll check the numbers myself and email your estimate within 24 hours.</p></div>
      </div>
    </div>
  </section>
'''
letter_page = page('Your Letter from Ophir Stays · Free Estimate', 'For Durango owners who received a letter from Casey Roberts at Ophir Stays: the founding rate, the guarantee and a free estimate.',
                   '/letter', 'owners', letter_body, FORM_JS).replace('<meta name="viewport"', '<meta name="robots" content="noindex">\n<meta name="viewport"', 1)

# ---------------- GEAR INTAKE (private link sent to guests) ----------------
gear_body = """
  <section class="center" style="padding-bottom:40px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">Ski gear</p>
      <h1 class="display">Your gear, ready when you arrive.</h1>
      <hr class="rule">
      <p class="lead" id="g-intro">Rentals from Durango Ski &amp; Patio, our partner shop. Have them fitted at your door, or pick them up at the shop for 10% off.</p>
    </div>
  </section>
  <section style="padding-top:0">
    <div class="wrap" style="max-width:900px" id="g-box">
      <form class="form" id="g-form" novalidate>
        <div class="field full"><h2 class="display" style="font-size:28px;margin:0">Your trip</h2></div>
        <div class="field"><label for="g-name">Your name</label><input id="g-name" name="name" autocomplete="name" required></div>
        <div class="field"><label for="g-email">Email</label><input id="g-email" name="email" type="email" autocomplete="email" required></div>
        <div class="field"><label for="g-phone">Mobile</label><input id="g-phone" name="phone" type="tel" autocomplete="tel"><span class="hint">For delivery day only.</span></div>
        <div class="field"><label for="g-dates">Trip dates</label><input id="g-dates" name="dates" placeholder="March 15 to 20" required></div>
        <fieldset class="field full g-mode"><legend>How would you like your gear?</legend>
          <label class="g-opt"><input type="radio" name="mode" value="delivery" checked><span><b>Fitted at your door</b><small>Ski techs bring everything and fit each person at the house, with boots a size up and down to try, then collect it from you at the end of your stay. $150 per delivery, plus rentals.</small></span></label>
          <label class="g-opt"><input type="radio" name="mode" value="pickup"><span><b>Pick up at the shop, 10% off</b><small>Your gear is paid and waiting at Durango Ski &amp; Patio, 21516 Hwy 160, about 10 minutes west of downtown. 10% off rentals with code OPHIR. Return it to the shop when you're done.</small></span></label>
        </fieldset>
        <div class="field full"><label for="g-addr">Where you're staying in Durango</label><input id="g-addr" name="address" placeholder="Rental address, hotel, or the area" required><span class="hint">Not your home address. For shop pickups it helps us plan rides and timing.</span></div>
        <div class="field"><label for="g-ddate" id="g-ddl">Delivery and fitting day</label><input id="g-ddate" name="delivery_date" type="date" required></div>
        <div class="field dv"><label for="g-win">Time</label><select id="g-win" name="window"><option value="morning" selected>Morning, 9 to noon</option><option value="evening">Late afternoon, 3 to 6</option></select></div>
        <div class="field full pu" hidden><span class="hint" style="margin-top:-6px">The shop is open 8 to 6 every day. Everyone renting should come so boots can be fitted, about 10 minutes a person. The shop needs 3 days' notice to have your gear ready.</span></div>
        <div class="field full dv"><span class="hint" style="margin-top:-6px">Someone 13 or older from your group needs to be there for the fitting. It takes about 10 minutes a person. The shop needs 3 days' notice.</span></div>
        <div class="field"><label for="g-days">Rental days (most skiers)</label><select id="g-days" name="days"></select></div>
        <div class="field dv"><label for="g-ret">Gear pickup</label><select id="g-ret" name="return_window"><option value="evening">Evening before checkout, 4 to 7</option><option value="morning" selected>Checkout morning, 8 to 10</option></select><span class="hint">Someone from your group hands the gear back to the techs. We never share door codes.</span></div>

        <div class="field full" style="margin-top:20px"><h2 class="display" style="font-size:28px;margin:0">Your skiers</h2><span class="hint">Height, weight and shoe size are what the shop needs to size boots and set bindings safely.</span>
          <div class="pk-key"><div><b>Basic ski package</b><span>Skis, boots and poles for most skiers. Delivered: $45 a day, kids $29.</span></div><div><b>Performance ski package</b><span>Higher-end skis for strong, confident skiers. Delivered: $55 a day.</span></div><div><b>Demo ski package</b><span>The shop\'s top skis this season. Delivered: $65 a day.</span></div><div><b>Snowboard packages</b><span>Board, boots and bindings. Delivered: basic $49, performance $55, kids $33.</span></div></div><p class="fine" style="margin:8px 0 0">Kids are 12 and under. Shop pickups use the shop\'s in-store prices, 10% off.</p></div>
        <div class="field full" id="g-party"></div>
        <div class="field full" style="flex-direction:row;gap:12px;flex-wrap:wrap"><button type="button" class="btn" id="g-add">Add a skier</button></div>

        <div class="field full"><div class="g-est" id="g-est" aria-live="polite"></div></div>
        <div class="field full" style="margin-top:20px"><h2 class="display" style="font-size:28px;margin:0">The rest of your trip</h2><span class="hint">So we can fit your gear around everything else.</span></div>
        <div class="field g-chk"><input type="checkbox" name="train" id="g-train"><label for="g-train">We're riding the Durango &amp; Silverton train</label></div>
        <div class="field"><label for="g-trd">Train day</label><input id="g-trd" name="train_date" type="date"></div>
        <div class="field full"><label for="g-plans">Other plans we should work around</label><input id="g-plans" name="plans" placeholder="Flights in and out, a day in Silverton, dinner reservations"></div>
        <div class="field full" style="margin-top:12px"><label for="g-les">Lessons</label><input id="g-les" name="lesson_notes" placeholder="Which days, half or full day, first time on skis"><span class="hint">Tick "Wants a lesson" for each skier above. We book them with Purgatory's ski school and send you the details. You pay the ski school directly.</span></div>
        <div class="field full" style="margin-top:12px"><label for="g-notes">Anything else</label><textarea id="g-notes" name="notes" placeholder="Demo skis, boots only, a snowboarder who rides goofy, goggles or gloves to buy"></textarea></div>
        <div class="hp" aria-hidden="true"><input name="website" tabindex="-1" autocomplete="off"></div>
        <div class="field full"><button class="btn btn-rust" type="submit">Send our sizes</button><p class="fine" style="margin-top:12px">Nothing is charged yet. Casey confirms the price by email, then you pay once, through Ophir, at the shop's own prices, with 9.4% sales tax. Your card is saved only for lost or damaged rental gear. Everyone renting (a parent, for kids) signs the shop's rental waiver online before they get their gear. Cancel or change up to 48 hours before at no charge; after that, the shop charges $100. Ophir Stays is paid for its planning, and earns a referral fee from partners you book through us. Partner prices are never higher than booking with them directly.</p><p class="form-status" role="status" aria-live="polite"></p></div>
      </form>
      <div class="thanks" tabindex="-1"><svg aria-hidden="true"><use href="#summit"/></svg><h3>Thank you. We have your sizes.</h3><p style="margin:10px 0 0"><a class="link" href="#waiver" id="g-wv-go" hidden>Sign the waivers now</a></p><p style="color:var(--muted);margin:12px 0 0">Casey will email you within a day with your price and one link to pay.</p></div>
      <div id="pay" class="g-cancel" hidden>
        <h3 class="display" style="font-size:24px;margin:0 0 8px">Your order</h3>
        <div id="pay-list"></div>
        <p class="form-status" id="pay-st" role="status" aria-live="polite"></p>
      </div>
      <div id="waiver" class="g-cancel" hidden>
        <h3 class="display" style="font-size:24px;margin:0 0 8px">Rental waivers</h3>
        <p style="color:var(--muted);margin:0 0 16px" id="wv-intro">Everyone renting signs Durango Ski &amp; Patio's rental waiver before they get their gear. A parent or guardian signs for anyone under 18. We keep your signed waivers only until the day after your trip ends; the shop keeps its own copy.</p>
        <div id="wv-list"></div>
      </div>
      <div id="cancel" class="g-cancel" hidden>
        <h3 class="display" style="font-size:24px;margin:0 0 8px">Need to cancel?</h3>
        <p style="color:var(--muted);margin:0 0 16px">Cancel up to 48 hours before delivery or pickup for a full refund of anything you've paid.</p>
        <div class="g-cx"><button type="button" class="btn" id="cx1">Cancel my gear order</button></div>
        <div class="g-cx" hidden><p style="margin:0 0 12px">Cancel the gear delivery for your whole group?</p><button type="button" class="btn btn-rust" id="cx2">Yes, cancel it</button> <button type="button" class="btn" id="cx0">Keep my order</button></div>
        <p class="form-status" id="cx-st" role="status" aria-live="polite"></p>
      </div>
    </div>
  </section>
"""
GEAR_JS = """
<style>
.g-chk{flex-direction:row;align-items:center;gap:10px;align-self:end;min-height:48px}.g-chk input{-webkit-appearance:checkbox;appearance:auto;width:20px;height:20px;padding:0;border:0;accent-color:#B4572B;flex:none}.g-chk label{text-transform:none;letter-spacing:normal;font-size:15px;font-weight:400}
.g-mode{border:0;padding:0;margin:0;display:grid;grid-template-columns:1fr 1fr;gap:12px}
.g-mode legend{font-size:12px;letter-spacing:.18em;text-transform:uppercase;font-weight:500;margin-bottom:10px;padding:0;grid-column:1/-1}
.field label.g-opt{text-transform:none;letter-spacing:normal;font-weight:400;font-size:16px;display:flex;gap:12px;align-items:flex-start;border:1px solid var(--line);background:#fff;padding:16px;cursor:pointer}
.g-opt:has(input:checked){border-color:var(--rust);box-shadow:inset 0 0 0 1px var(--rust)}
.g-opt input{-webkit-appearance:radio;appearance:auto;width:18px;height:18px;margin:3px 0 0;accent-color:#B4572B;flex:none}
.g-opt b{display:block;font-weight:500;font-size:16px}.g-opt small{display:block;color:var(--muted);font-size:14px;line-height:1.45;margin-top:4px}
.wv{border:1px solid var(--line);background:#fff;padding:18px 20px;margin:0 0 14px}
.wv h4{margin:0 0 4px;font-family:var(--serif);font-weight:500;font-size:21px}
.wv .done{color:var(--rust);font-size:14px;margin:0}
.wv-text{max-height:240px;overflow:auto;border:1px solid var(--line);background:var(--paper);padding:14px;font-size:14px;line-height:1.5;white-space:pre-wrap;margin:10px 0 12px}
.wv input[type=text]{width:100%;height:48px;border:1px solid var(--line);padding:0 12px;font:inherit;font-size:16px}
.wv canvas{display:block;width:100%;height:140px;border:1px dashed var(--sand);background:#fff;touch-action:none;margin:8px 0 4px;border-radius:2px}
.wv .row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:12px}
.wv label.ag{display:flex;gap:10px;align-items:flex-start;font-size:15px;margin:12px 0 0}
.wv label.ag input{-webkit-appearance:checkbox;appearance:auto;width:20px;height:20px;accent-color:#B4572B;flex:none;margin-top:2px}
@media(max-width:700px){.g-mode{grid-template-columns:1fr}}
.pk-key{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:14px}
.pk-key div{border:1px solid var(--line);background:#fff;padding:12px 14px;font-size:14px;line-height:1.45}
.pk-key b{display:block;font-weight:500;margin-bottom:2px}.pk-key span{color:var(--muted)}
@media(max-width:700px){.pk-key{grid-template-columns:1fr}}
.g-est{border:1px solid var(--line);background:var(--paper);padding:18px 20px}
.g-est div{display:flex;justify-content:space-between;gap:16px;padding:5px 0;font-size:15px}
.g-est div span{color:var(--muted)}
.g-est .tot{border-top:1px solid var(--charcoal);margin-top:8px;padding-top:10px;font-size:17px}.g-est .tot span{color:var(--charcoal)}
.sk{border:1px solid var(--line);background:#fff;padding:20px;margin:0 0 16px;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px 16px}
.sk h3{grid-column:1/-1;display:flex;justify-content:space-between;align-items:center;margin:0;font-family:var(--serif);font-weight:500;font-size:22px}
.sk h3 button{font:inherit;font-size:13px;letter-spacing:.12em;text-transform:uppercase;background:none;border:0;color:var(--muted);cursor:pointer}
.sk .field.w2{grid-column:span 2}
.sk .field input,.sk .field select{height:48px;font-size:16px}
.sk .chk{flex-direction:row;align-items:center;gap:10px;align-self:end;height:48px}
.sk .chk input{-webkit-appearance:checkbox;appearance:auto;width:20px;height:20px;padding:0;border:0;accent-color:#B4572B}
.sk .chk label{letter-spacing:.08em}
.sk .ht{display:grid;grid-template-columns:1fr 1fr;gap:8px}.sk .ht select{min-width:0;padding:0 28px 0 12px}
.g-cancel{border-top:1px solid var(--line);margin-top:40px;padding-top:28px}.g-cancel .btn{margin:0 8px 8px 0}
@media(max-width:700px){.sk{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>
<script>
(function(){
  var q=new URLSearchParams(location.search),f=document.getElementById('g-form'),party=document.getElementById('g-party'),st=f.querySelector('.form-status'),n=0;
  function esc(s){return String(s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
  if(q.get('n'))f.name.value=q.get('n');if(q.get('e'))f.email.value=q.get('e');if(q.get('d'))f.dates.value=q.get('d');
  var tok=q.get('t');if(tok){var hid=document.createElement('input');hid.type='hidden';hid.name='t';hid.value=tok;f.appendChild(hid);
    fetch('/api/gear?t='+encodeURIComponent(tok)).then(function(r){return r.ok?r.json():null}).then(function(j){if(!j)return;
      if(j.kind&&j.kind!=='ski'){location.replace((j.kind==='bike'?'/bikes':j.kind==='ride'?'/airport':'/fishing')+location.search+location.hash);return}
      var nice=function(x){return new Date(x+'T12:00:00Z').toLocaleDateString('en-US',{month:'long',day:'numeric',timeZone:'UTC'})};
      f.name.value=j.name||'';f.email.value=j.email||'';if(j.phone)f.phone.value=j.phone;f.dates.value=nice(j.check_in)+' to '+nice(j.check_out);
      document.getElementById('g-intro').textContent=String(j.name||'').split(' ')[0]+', your rentals for '+f.dates.value+' come from Durango Ski & Patio, our partner shop. Have them fitted at your door, or pick them up at the shop for 10% off.';
      if(j.mode){f.hidden=true;var eb=document.createElement('p');eb.innerHTML='<b>We have your sizes.</b> '+esc(j.when||'')+' <button type="button" class="btn" style="margin-left:10px;height:44px">Change our sizes</button>';eb.style.margin='0 0 8px';f.parentNode.insertBefore(eb,f);eb.querySelector('button').onclick=function(){eb.remove();f.hidden=false}}
      waiver(j);
      if(j.check_in){f.delivery_date.value=j.check_in;var nd=Math.round((new Date(j.check_out)-new Date(j.check_in))/864e5);if(nd>0)f.days.value=String(Math.min(nd,14))}est();
      while(party.children.length<Math.min(j.skiers||1,15))row();
      var pl=(j.charges||[]);if(pl.length&&j.status!=='cancelled'){var pw=document.getElementById('pay'),pst=document.getElementById('pay-st');pw.hidden=false;
        document.getElementById('pay-list').innerHTML=pl.map(function(c){return '<div style="display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;padding:14px 0;border-top:1px solid var(--line)"><div><b>'+esc(c.title)+'</b>'+(c.note?'<br><span style="color:var(--muted)">'+esc(c.note)+'</span>':'')+'</div><div style="display:flex;align-items:center;gap:14px"><span style="font-size:20px">$'+(c.cents/100).toFixed(2)+'</span>'+(c.status==='paid'?'<span class="pill">Paid</span>':'<button type="button" class="btn btn-rust" data-pay="'+esc(c.key)+'">Confirm and pay</button>')+'</div></div>'}).join('');
        if(q.get('paid'))pst.textContent='Thank you. Your payment is received.';
        pw.querySelectorAll('[data-pay]').forEach(function(bt){bt.onclick=async function(){bt.disabled=true;pst.className='form-status';pst.textContent='Opening secure checkout…';
          try{var r=await fetch('/api/checkout?t='+encodeURIComponent(tok),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key:bt.dataset.pay})});var k=await r.json();if(!r.ok||!k.url)throw new Error(k.error||'');location.href=k.url}
          catch(err){pst.textContent=err.message||'Payment could not start. Please try again.';pst.classList.add('err');bt.disabled=false}}});
        if(location.hash==='#pay')pw.scrollIntoView();}
      var cx=document.getElementById('cancel'),parts=cx.querySelectorAll('.g-cx'),cst=document.getElementById('cx-st');
      if(j.status==='cancelled'){document.getElementById('g-form').hidden=true;cx.hidden=false;parts[0].hidden=true;cst.textContent='This gear order is cancelled. Reply to Casey\\'s email if you\\'d like to set it back up.';return}
      cx.hidden=false;if(!j.can_cancel){parts[0].hidden=true;cst.textContent='Your delivery is less than 48 hours away. To cancel or change it, text Casey at 970-779-8992.';}
      if(location.hash==='#cancel')cx.scrollIntoView();
      document.getElementById('cx1').onclick=function(){parts[0].hidden=true;parts[1].hidden=false};
      document.getElementById('cx0').onclick=function(){parts[1].hidden=true;parts[0].hidden=false};
      document.getElementById('cx2').onclick=async function(){var b2=this;b2.disabled=true;cst.className='form-status';cst.textContent='Cancelling…';
        try{var r=await fetch('/api/gear',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'cancel',t:tok})});var k=await r.json().catch(function(){return{}});if(!r.ok)throw new Error(k.error||'');
          parts[1].hidden=true;document.getElementById('g-form').hidden=true;cst.textContent='Your gear order is cancelled. A confirmation is on its way to your email.'}
        catch(err){cst.textContent=err.message||'Something went wrong. Please text Casey at 970-779-8992.';cst.classList.add('err');b2.disabled=false}};
    }).catch(function(){})}
  if(q.get('n')){document.getElementById('g-intro').textContent=q.get('n').split(' ')[0]+', your rentals'+(q.get('d')?' for '+q.get('d'):'')+' come from Durango Ski & Patio, our partner shop. Have them fitted at your door, or pick them up at the shop for 10% off.'}
  for(var dd=1;dd<=14;dd++){var o=document.createElement('option');o.value=dd;o.textContent=dd+(dd===1?' day':' days');if(dd===4)o.selected=true;f.days.appendChild(o)}
  f.delivery_date.min=new Date(Date.now()+864e5*0).toISOString().slice(0,10);
  var RATES={basic:{d:[45,29],s:[38,27]},performance:{d:[55,29],s:[49,35]},demo:{d:[65,29],s:[65,29]},snowboard:{d:[49,33],s:[49,30]},snowboard_perf:{d:[55,33],s:[55,30]}},HEL=8;
  function money(n){return '$'+n.toLocaleString('en-US',{minimumFractionDigits:0,maximumFractionDigits:0})}
  function mode(){return (f.querySelector('[name=mode]:checked')||{}).value||'delivery'}
  function setMode(){var pu=mode()==='pickup';f.querySelectorAll('.dv').forEach(function(x){x.hidden=pu});f.querySelectorAll('.pu').forEach(function(x){x.hidden=!pu});f.address.required=!pu;document.getElementById('g-ddl').textContent=pu?'Pickup day':'Delivery and fitting day';est()}
  f.querySelectorAll('[name=mode]').forEach(function(x){x.addEventListener('change',setMode)});
  function est(){var el=document.getElementById('g-est'),days=+f.days.value||1,rows=[].slice.call(party.children),pu=mode()==='pickup',sum=pu?0:150,rent=0,ls=pu?[]:['<div><span>Delivery, fitting and pickup (trip charge)</span><b>$150</b></div>'];
    rows.forEach(function(d,i){var nm=d.querySelector('[data-k=name]').value||('Skier '+(i+1)),pk=d.querySelector('[data-k=pkg]').value,age=parseInt(d.querySelector('[data-k=age]').value,10),kid=age>0&&age<=12,h=d.querySelector('[data-k=helmet]').checked,per=RATES[pk][pu?'s':'d'][kid?1:0]+(h?HEL:0),sd=Math.min(days,+((d.querySelector('[data-k=days]')||{}).value)||days);sum+=per*sd;rent+=per*sd;
      ls.push('<div><span>'+esc(nm)+': '+{basic:'basic ski package',performance:'performance ski package',demo:'demo ski package',snowboard:'basic snowboard package',snowboard_perf:'performance snowboard package'}[pk]+(h?', helmet':'')+(kid?' (kid)':'')+', '+sd+(sd===1?' day':' days')+'</span><b>'+money(per*sd)+'</b></div>')});
    if(pu&&rent){var dsc=Math.round(rent*0.1);sum-=dsc;ls.push('<div><span>Ophir discount, 10% off rentals (code OPHIR)</span><b>−'+money(dsc)+'</b></div>')}
    var tax=Math.round(sum*0.094);
    el.innerHTML='<p class="eyebrow" style="margin:0 0 10px">Your estimate</p>'+ls.join('')+'<div style="border-top:1px solid var(--line);margin-top:6px;padding-top:8px"><span>Sales tax, 9.4%</span><b>'+money(tax)+'</b></div><div class="tot"><span>Estimated total</span><b>'+money(sum+tax)+'</b></div><p class="fine" style="margin:8px 0 0">The shop\\'s own prices, with no markup. Ophir Stays arranges your rental and collects payment on behalf of Durango Ski &amp; Patio; your rental agreement and waiver are with the shop.</p>'}
  f.addEventListener('input',est);f.addEventListener('change',est);
  function waiver(j){var w=document.getElementById('waiver'),list=document.getElementById('wv-list');if(!j.renters||!j.renters.length||j.status==='cancelled')return;w.hidden=false;
    if(!j.waiver){list.innerHTML='<p class="msg">Casey will email you when the shop\\'s waiver is ready to sign here.</p>';return}
    list.innerHTML=j.renters.map(function(r){return '<div class="wv" data-i="'+r.idx+'"><h4>'+esc(r.name)+(r.minor?' <small style="font-size:14px;color:var(--muted)">(under 18: a parent or guardian signs)</small>':'')+'</h4>'+
      (r.signed?'<p class="done">Signed by '+esc(r.signed)+'</p>':'<details><summary style="cursor:pointer;font-size:15px">Read and sign</summary><div class="wv-text">'+esc(j.waiver.title)+'\\n\\n'+esc(j.waiver.text)+'</div>'+
      '<label style="font-size:12px;letter-spacing:.16em;text-transform:uppercase">'+(r.minor?'Parent or guardian full legal name':'Full legal name')+'</label><input type="text" class="wv-n" autocomplete="name"'+(r.minor?'':' value="'+esc(r.name)+'"')+'>'+
      '<label class="ag"><input type="checkbox" class="wv-a"><span>I have read this agreement and agree to it'+(r.minor?' on behalf of '+esc(r.name)+', as their parent or legal guardian':'')+'.</span></label>'+
      '<p style="margin:12px 0 0;font-size:12px;letter-spacing:.16em;text-transform:uppercase">Sign here</p><canvas></canvas><div class="row"><button type="button" class="btn btn-rust wv-s">Sign waiver</button><button type="button" class="btn wv-c">Clear</button></div><p class="form-status wv-st" role="status" aria-live="polite"></p></details>')+'</div>'}).join('');
    list.querySelectorAll('.wv').forEach(function(card){var cv=card.querySelector('canvas');if(!cv)return;var ctx,drew=false,down=false;
      function size(){var r=cv.getBoundingClientRect();if(!r.width)return;cv.width=r.width*2;cv.height=r.height*2;ctx=cv.getContext('2d');ctx.scale(2,2);ctx.lineWidth=2.2;ctx.lineCap='round';ctx.strokeStyle='#1E1C1A'}
      card.querySelector('details').addEventListener('toggle',function(){if(this.open)size()});
      function pt(e){var r=cv.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]}
      cv.addEventListener('pointerdown',function(e){if(!ctx)size();down=true;cv.setPointerCapture(e.pointerId);var p=pt(e);ctx.beginPath();ctx.moveTo(p[0],p[1])});
      cv.addEventListener('pointermove',function(e){if(!down)return;var p=pt(e);ctx.lineTo(p[0],p[1]);ctx.stroke();drew=true});
      cv.addEventListener('pointerup',function(){down=false});
      card.querySelector('.wv-c').onclick=function(){size();drew=false};
      card.querySelector('.wv-s').onclick=async function(){var b=this,st=card.querySelector('.wv-st');st.className='form-status wv-st';
        var nm=card.querySelector('.wv-n').value.trim();if(nm.length<3){st.textContent='Type the full legal name.';st.classList.add('err');return}
        if(!card.querySelector('.wv-a').checked){st.textContent='Check the box to agree.';st.classList.add('err');return}
        if(!drew){st.textContent='Please sign in the box.';st.classList.add('err');return}
        b.disabled=true;b.textContent='Signing…';
        try{var r=await fetch('/api/gear',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'waiver',t:tok,idx:+card.dataset.i,signer:nm,agree:true,signature:cv.toDataURL('image/png')})});var k=await r.json().catch(function(){return{}});if(!r.ok)throw new Error(k.error||'');
          card.innerHTML='<h4>'+card.querySelector('h4').innerHTML+'</h4><p class="done">Signed by '+esc(nm)+'</p>';if(k.all){var d=document.createElement('p');d.className='msg';d.textContent='All waivers are signed. The shop has them.';list.appendChild(d)}}
        catch(err){st.textContent=err.message||'Could not save. Please try again.';st.classList.add('err');b.disabled=false;b.textContent='Sign waiver'}}});
    if(location.hash==='#waiver')w.scrollIntoView();}
  function opt(a){return a.map(function(x){return '<option>'+x+'</option>'}).join('')}
  function row(){n++;var i=n,d=document.createElement('div');d.className='sk';d.innerHTML=
    '<h3>Skier '+i+'<button type="button" aria-label="Remove skier '+i+'">Remove</button></h3>'+
    '<div class="field w2"><label for="s'+i+'n">Name</label><input id="s'+i+'n" data-k="name" required></div>'+
    '<div class="field"><label for="s'+i+'a">Age</label><input id="s'+i+'a" data-k="age" inputmode="numeric" placeholder="42"></div>'+
    '<div class="field w2"><label for="s'+i+'g">Package</label><select id="s'+i+'g" data-k="pkg"><option value="basic">Basic ski package</option><option value="performance">Performance ski package</option><option value="demo">Demo ski package</option><option value="snowboard">Basic snowboard package</option><option value="snowboard_perf">Performance snowboard package</option></select></div>'+
    '<div class="field w2"><label for="s'+i+'h">Height</label><div class="ht"><select id="s'+i+'h" data-ft required aria-label="Feet"><option value="">ft</option>'+[3,4,5,6,7].map(function(v){return '<option value="'+v+'">'+v+' ft</option>'}).join('')+'</select><select data-in aria-label="Inches"><option value="0">0 in</option>'+[1,2,3,4,5,6,7,8,9,10,11].map(function(v){return '<option value="'+v+'">'+v+' in</option>'}).join('')+'</select></div></div>'+
    '<div class="field"><label for="s'+i+'w">Weight (lb)</label><input id="s'+i+'w" data-k="weight" inputmode="numeric" placeholder="165" required></div>'+
    '<div class="field"><label for="s'+i+'b">Shoe size (US)</label><input id="s'+i+'b" data-k="shoe" placeholder="Men\\'s 10" required></div>'+
    '<div class="field"><label for="s'+i+'l">Ability</label><select id="s'+i+'l" data-k="level">'+opt(['Beginner','Intermediate','Advanced','Expert'])+'</select></div>'+
    '<div class="field"><label for="s'+i+'d">Ski days</label><select id="s'+i+'d" data-k="days"><option value="">Every rental day</option>'+[1,2,3,4,5,6,7].map(function(v){return '<option value="'+v+'">'+v+(v===1?' day':' days')+'</option>'}).join('')+'</select></div>'+
    '<div class="field chk"><input type="checkbox" id="s'+i+'m" data-k="helmet" checked><label for="s'+i+'m">Helmet, $8 a day</label></div>'+
    '<div class="field chk"><input type="checkbox" id="s'+i+'x" data-k="lesson"><label for="s'+i+'x">Wants a lesson at Purgatory</label></div>';
    d.querySelector('h3 button').onclick=function(){if(party.children.length>1){d.remove();est()}};party.appendChild(d);if(typeof est==='function')est()}
  var c=Math.min(Math.max(parseInt(q.get('s'),10)||1,1),15);for(var k=0;k<c;k++)row();
  document.getElementById('g-add').onclick=function(){if(party.children.length<15)row()};est();
  f.addEventListener('submit',async function(e){
    e.preventDefault();st.className='form-status';
    var miss=[].filter.call(f.querySelectorAll('[required]'),function(x){return !x.value.trim()});
    if(miss.length){st.textContent='Please fill in the highlighted details: delivery day, and height, weight and shoe size for every skier.';st.classList.add('err');miss[0].focus();return}
    if(!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(f.email.value)){st.textContent='Please check your email address.';st.classList.add('err');f.email.focus();return}
    var body=Object.fromEntries(new FormData(f));body.skiers=[].map.call(party.children,function(d){var o={};d.querySelectorAll('[data-k]').forEach(function(x){o[x.dataset.k]=x.type==='checkbox'?x.checked:x.value});o.height=d.querySelector('[data-ft]').value+' ft '+d.querySelector('[data-in]').value+' in';return o});
    var btn=f.querySelector('button[type=submit]');btn.disabled=true;btn.textContent='Sending…';
    try{var r=await fetch('/api/gear',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});if(!r.ok)throw 0;
      if(tok){document.getElementById('g-wv-go').hidden=false;document.getElementById('g-wv-go').onclick=function(e){e.preventDefault();location.reload()};history.replaceState(null,'','#waiver')}
      var bx=document.getElementById('g-box');bx.classList.add('sent');bx.querySelector('.thanks').focus();window.scrollTo({top:0,behavior:'smooth'});
    }catch(_){st.textContent='Something went wrong. Please email casey@ophirstays.com and we\\'ll take care of it today.';st.classList.add('err');btn.disabled=false;btn.textContent='Send our sizes'}
  });
})();
</script>"""
# ---------------- OPHIR RESIDENCE: owner's private calendar (/my-home?t=TOKEN) ----------------
MY_REQ_HOUSE = [('ready', 'Home warmed up and ready', 'Heat up, lights on, beds made, water running.', ''),
  ('plow', 'Driveway and walks plowed', 'The morning you arrive, and again if it snows.', ''),
  ('hottub', 'Hot tub hot', 'Checked, cleaned and up to temperature.', ''),
  ('groceries', 'Groceries stocked', 'Send the list. Receipts come with the invoice.', 'Your list: coffee, milk, eggs, a bottle of red, firewood starters...'),
  ('firewood', 'Firewood stacked', 'Split, dry and by the fireplace.', ''),
  ('flowers', 'Fresh flowers', 'From a local florist.', ''),
  ('midclean', 'A clean partway through the stay', 'Fresh towels and sheets for longer stays.', '')]
MY_REQ_TRIP = [('ski', 'Ski or snowboard rentals', 'Fitted at the house by Durango Ski &amp; Patio, or 10% off if you pick up at the shop. You\'ll add sizes and see prices on the next step.', ''),
  ('bike', 'Bike rentals', 'Delivered and fitted at the house. You\'ll add riders and see prices on the next step.', ''),
  ('ride', 'Airport ride', 'RAD Transportation meets you at Durango airport. You\'ll book your flight time and see the fare on the next step.', ''),
  ('dinner', 'Dinner reservations', 'We book them. No charge.', 'Which nights, how many, and any favorite places'),
  ('chef', 'A private chef night', 'Dinner cooked at the house.', 'Which night, how many, and anything to avoid'),
  ('activity', 'Guides, lessons, tee times or tours', 'Fishing, ski lessons, golf, the train.', 'What, when and for whom')]
def my_req(items):
    out = ''
    for k, label, sub, ph in items:
        det = f'<textarea data-d="{k}" rows="3" placeholder="{ph}" hidden></textarea>' if ph else ''
        out += f'<div class="mh-opt"><label><input type="checkbox" name="items" value="{k}"><span><b>{label}</b><small>{sub}</small></span></label>{det}</div>'
    return out
my_home_body = f"""
  <section class="mh-top">
    <div class="wrap">
      <p class="eyebrow" id="mh-eb">Ophir Residence</p>
      <h1 class="display" id="mh-name">Your home</h1>
      <p class="lead" id="mh-hi">Tell us when you're coming and what you'd like. We'll have the house ready.</p>
    </div>
  </section>
  <section class="mh-ask-s">
    <div class="wrap">
      <form id="ask-form" class="mh-ask" novalidate>
        <div class="mh-ask-hd"><h2 class="display mh-h" style="margin:0">Ask Ophir</h2><p class="fine" style="margin:4px 0 0">Anything you need in Durango, for the house or for you. Casey answers 7am to 10pm.</p></div>
        <div class="ask-cats" role="radiogroup" aria-label="What it's about">
          <label><input type="radio" name="category" value="house" checked><span>The house</span></label>
          <label><input type="radio" name="category" value="car"><span>The car</span></label>
          <label><input type="radio" name="category" value="around"><span>Getting around</span></label>
          <label><input type="radio" name="category" value="outdoors"><span>Fishing, rides, skiing, golf</span></label>
          <label><input type="radio" name="category" value="table"><span>A table or a chef</span></label>
          <label><input type="radio" name="category" value="errand"><span>An errand</span></label>
          <label><input type="radio" name="category" value="other"><span>Something else</span></label>
        </div>
        <textarea name="what" id="ask-what" rows="3" placeholder="A fly fishing guide for two on Saturday morning. Tires swapped on the Tahoe before we come in March. A table for six at a good place Friday."></textarea>
        <div class="mh-row" style="margin-top:10px">
          <div class="field"><label for="ask-when">When</label><input id="ask-when" name="when" placeholder="Saturday morning, or before March 12"></div>
          <div class="field"><label for="ask-urg">How soon</label><select id="ask-urg" name="urgency"><option value="week">This week</option><option value="today">Today</option><option value="whenever">Whenever</option></select></div>
        </div>
        <button class="btn btn-rust" type="submit">Send</button>
        <p class="form-status" role="status" aria-live="polite"></p>
        <div id="ask-list"></div>
      </form>
    </div>
  </section>
  <section class="mh">
    <div class="wrap mh-grid">
      <div>
        <div class="mh-cal" id="mh-cal" aria-label="Calendar"></div>
        <div id="mh-wx" class="mh-wxb" hidden><h2 class="display mh-h">This week at the house</h2><div id="mh-wxd"></div><p class="fine" style="margin-top:8px">From the National Weather Service. We check after every big storm and hard freeze.</p></div>
        <h2 class="display mh-h">Your stays</h2>
        <div id="mh-stays"><p class="msg">Loading…</p></div>
        <h2 class="display mh-h" id="mh-rh">Weekly reports</h2>
        <div id="mh-reports"><p class="msg">Your weekly visit reports will appear here.</p></div>
      </div>
      <form id="mh-form" class="mh-form" novalidate>
        <h2 class="display mh-h" style="margin-top:0" id="mh-fh">Add a stay</h2>
        <p class="fine" style="margin:-6px 0 18px" id="mh-fs">Tap your arrival day on the calendar, then the day you leave, or type them in.</p>
        <div class="mh-row">
          <div class="field"><label for="mh-a">Arriving</label><input id="mh-a" name="arrive" type="date" required></div>
          <div class="field"><label for="mh-d">Leaving</label><input id="mh-d" name="depart" type="date" required></div>
        </div>
        <div class="mh-row">
          <div class="field"><label for="mh-t">About what time</label><input id="mh-t" name="arrive_time" placeholder="Around 4 pm"></div>
          <div class="field"><label for="mh-g">Who's coming</label><input id="mh-g" name="guests" placeholder="Four of us, two kids"></div>
        </div>
        <div class="field"><label for="mh-tr">Getting here</label><input id="mh-tr" name="travel" placeholder="Flying into Durango, landing 2:15 pm, or driving from Denver"></div>
        <h3 class="mh-sub">For the house</h3>
        <div class="mh-opts">{my_req(MY_REQ_HOUSE)}</div>
        <h3 class="mh-sub">For your trip</h3>
        <div class="mh-opts">{my_req(MY_REQ_TRIP)}</div>
        <div class="field" style="margin-top:18px"><label for="mh-n">Anything else</label><textarea id="mh-n" name="notes" rows="3" placeholder="Birthday dinner on Saturday, dog is coming, leave the porch light on"></textarea></div>
        <p class="fine" id="mh-fp">House work is billed at the vendor's own invoice, with no markup and the invoice attached; arrival prep and home closure are included in Residence. Rentals, rides, guides and chefs are at the partner's own price, with no markup, and a member discount where we have one.</p>
        <button class="btn btn-rust" type="submit">Send to Casey</button>
        <p class="form-status" role="status" aria-live="polite"></p>
      </form>
    </div>
  </section>
"""
MY_HOME_JS = r"""
<style>
.mh-top{padding:120px 0 24px}.mh-top .lead{max-width:640px}
.mh-ask-s{padding:0 0 8px}.mh-ask{border:1px solid var(--line);background:#FBF6EE;padding:26px 28px}
.mh-ask-hd{margin-bottom:14px}
.ask-cats{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 12px}
.ask-cats label{cursor:pointer}.ask-cats input{position:absolute;opacity:0;pointer-events:none}
.ask-cats span{display:inline-block;border:1px solid var(--line);background:#fff;padding:8px 14px;font-size:14px;font-family:var(--sans)}
.ask-cats input:checked+span{border-color:var(--charcoal);background:var(--charcoal);color:#F8F1E6}
.ask-cats input:focus-visible+span{outline:2px solid var(--rust)}
.mh-ask textarea{width:100%;box-sizing:border-box;border:1px solid var(--line);padding:12px 14px;font:16px 'Newsreader',Georgia,serif;background:#fff}
.mh-ask .mh-row .field{margin-bottom:12px}
.ask-it{border-top:1px solid var(--line);padding:12px 0 0;margin-top:14px}
.ask-it .st{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--rust)}.ask-it .st.ok{color:#4F6B4A}
.ask-it p{margin:4px 0 0;font-size:15px}.ask-it .rp{color:var(--muted);font-style:italic}
@media(max-width:520px){.mh-ask{padding:20px}}
.mh{padding:16px 0 80px}
.mh-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:48px;align-items:start}
.mh-h{font-size:28px;margin:36px 0 14px}
.mh-cal{border:1px solid var(--line);background:#fff;padding:18px 18px 12px}
.mh-cal .hd{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}
.mh-cal .hd b{font-family:var(--serif);font-weight:500;font-size:22px}
.mh-cal .hd button{background:none;border:1px solid var(--line);width:38px;height:38px;font-size:18px;cursor:pointer;color:var(--charcoal)}
.mh-cal .g{display:grid;grid-template-columns:repeat(7,1fr);gap:3px}
.mh-cal .dw{font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);text-align:center;padding:4px 0}
.mh-cal .d{aspect-ratio:1/0.85;border:0;background:var(--paper);font:inherit;font-size:15px;cursor:pointer;color:var(--charcoal);position:relative}
.mh-cal .d:disabled{background:none;color:#c9c2b8;cursor:default}
.mh-cal .d.on{background:#E9D3C4}.mh-cal .d.ok{background:#CFDCCB}
.mh-cal .d.pick{background:var(--rust);color:#fff}.mh-cal .d.span{background:#F1E1D6}
.mh-cal .d.today{box-shadow:inset 0 0 0 1px var(--charcoal)}
.mh-cal .key{display:flex;gap:16px;font-size:13px;color:var(--muted);margin-top:10px;flex-wrap:wrap}
.mh-cal .key i{display:inline-block;width:12px;height:12px;margin-right:6px;vertical-align:-1px}
.mh-stay{border:1px solid var(--line);background:#fff;padding:16px 18px;margin:0 0 12px}
.mh-stay h4{margin:0 0 4px;font-family:var(--serif);font-weight:500;font-size:20px}
.mh-stay p{margin:0;font-size:14px;color:var(--muted);line-height:1.5}
.mh-stay .st{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--rust)}.mh-stay .st.ok{color:#4F6B4A}
.mh-stay button{margin-top:10px;background:none;border:0;padding:0;font:inherit;font-size:13px;color:var(--muted);text-decoration:underline;cursor:pointer}
.mh-form{border:1px solid var(--line);background:#fff;padding:28px}
.mh-row{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px}.mh-form input,.mh-form select{width:100%;min-width:0;box-sizing:border-box}
.mh-form .field{margin-bottom:14px}
.mh-form input,.mh-form textarea{font-size:16px}
.mh-sub{font-size:12px;letter-spacing:.18em;text-transform:uppercase;font-weight:500;margin:22px 0 10px}
.mh-opts{display:grid;gap:8px}
.mh-opt{border:1px solid var(--line);padding:12px 14px}
.mh-opt:has(input:checked){border-color:var(--rust);box-shadow:inset 0 0 0 1px var(--rust)}
.mh-opt label{display:flex;gap:12px;align-items:flex-start;cursor:pointer}
.mh-opt input{-webkit-appearance:checkbox;appearance:auto;width:20px;height:20px;margin:2px 0 0;accent-color:#B4572B;flex:none}
.mh-opt b{display:block;font-weight:500;font-size:16px}.mh-opt small{display:block;color:var(--muted);font-size:14px;line-height:1.4;margin-top:2px}
.mh-opt textarea{width:100%;margin-top:10px;border:1px solid var(--line);padding:10px 12px;font:inherit;font-size:15px}
.mh-form .fine{margin:16px 0}
.mh-done{border:1px solid var(--line);background:var(--paper);padding:28px}.nl{display:none!important}
.wx{display:grid;grid-template-columns:repeat(7,1fr);gap:4px;margin:6px 0 0}.wx div{background:#FBF8F3;border:1px solid #EEE8DF;padding:7px 2px;text-align:center;font-size:12px;line-height:1.35}.wx b{display:block;font-weight:500;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}.wx i{display:block;font-style:normal;color:var(--muted);font-size:11px;min-height:2.6em}.wx em{font-style:normal;color:#3D6E8C;font-size:11px;display:block}
.wxf{margin:0 0 6px;padding:0;list-style:none}.wxf li{font-size:14px;color:#A8532A;padding:2px 0}.wxf li:before{content:'▲';font-size:9px;margin-right:6px;position:relative;top:-1px}
@media(max-width:420px){.wx{grid-template-columns:repeat(4,1fr)}.wx div:nth-child(n+5){display:none}}
.mh-book{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}.mh-book .btn{font-size:12px;padding:10px 14px}
@media(max-width:860px){.mh-grid{grid-template-columns:1fr;gap:28px}.mh-top{padding-top:100px}}
@media(max-width:520px){.mh-row{grid-template-columns:1fr}.mh-form{padding:20px}}
</style>
<script>
(function(){
  var q=new URLSearchParams(location.search),tok=q.get('t')||'',demo=q.has('demo'),f=document.getElementById('mh-form'),st=f.querySelector('.form-status');
  var stays=[],view=new Date(),pickA=null,pickD=null,who={},rental=false;view.setDate(1);
  var BOOK={ski:['/gear','Book ski rentals'],bike:['/bikes','Book bike rentals'],ride:['/airport','Book your airport ride']};
  function books(items,a,d){var o=(items||[]).filter(function(k){return BOOK[k]});if(!o.length)return '';
    var qs='n='+encodeURIComponent(who.name||'')+'&e='+encodeURIComponent(who.email||'')+'&d='+encodeURIComponent(nice(a)+' to '+nice(d));
    return '<div class="mh-book">'+o.map(function(k){return '<a class="btn btn-rust sm" href="'+BOOK[k][0]+'?'+qs+'">'+BOOK[k][1]+'</a>'}).join('')+'</div>'}
  function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
  function wxStrip(w){if(!w||!w.days||!w.days.length)return '';var sw=function(t){return String(t||'').replace(/Chance /g,'').replace(/Slight /g,'').replace(/ then .*/,'')};return (w.flags&&w.flags.length?'<ul class="wxf">'+w.flags.map(function(f){return '<li>'+esc(f)+'</li>'}).join('')+'</ul>':'')+'<div class="wx">'+w.days.slice(0,7).map(function(d){return '<div><b>'+new Date(d.date+'T12:00:00Z').toLocaleDateString('en-US',{weekday:'short',timeZone:'UTC'})+'</b>'+(d.hi==null?'\u2013':d.hi)+'\u00b0 / '+(d.lo==null?'\u2013':d.lo)+'\u00b0<i>'+esc(sw(d.short))+'</i>'+(d.snow?'<em>'+(d.snow<1?'<1':Math.round(d.snow))+'\u2033 snow</em>':'')+'</div>'}).join('')+'</div>'}
function nice2(x){return new Date(x+'T12:00:00Z').toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric',timeZone:'UTC'})}
  function iso(d){return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')}
  function nice(x){return new Date(x+'T12:00:00').toLocaleDateString('en-US',{weekday:'short',month:'short',day:'numeric'})}
  var today=iso(new Date());
  var LABEL={};[].forEach.call(f.querySelectorAll('[name=items]'),function(c){LABEL[c.value]=c.parentNode.querySelector('b').textContent});
  f.querySelectorAll('[name=items]').forEach(function(c){c.addEventListener('change',function(){var t=f.querySelector('[data-d="'+c.value+'"]');if(t){t.hidden=!c.checked;if(c.checked)t.focus()}})});
  function cal(){
    var el=document.getElementById('mh-cal'),y=view.getFullYear(),m=view.getMonth(),first=new Date(y,m,1).getDay(),n=new Date(y,m+1,0).getDate();
    var h='<div class="hd"><button type="button" data-n="-1" aria-label="Previous month">&lsaquo;</button><b>'+view.toLocaleDateString('en-US',{month:'long',year:'numeric'})+'</b><button type="button" data-n="1" aria-label="Next month">&rsaquo;</button></div><div class="g">';
    'SMTWTFS'.split('').forEach(function(c){h+='<div class="dw">'+c+'</div>'});
    for(var i=0;i<first;i++)h+='<div></div>';
    for(var d=1;d<=n;d++){var x=iso(new Date(y,m,d)),c='d';
      stays.forEach(function(s){if(x>=s.arrive&&x<=s.depart)c+=s.status==='confirmed'?' ok':' on'});
      if(pickA&&(x===pickA||x===pickD))c+=' pick';else if(pickA&&pickD&&x>pickA&&x<pickD)c+=' span';
      if(x===today)c+=' today';
      h+='<button type="button" class="'+c+'" data-x="'+x+'"'+(x<today?' disabled':'')+'>'+d+'</button>'}
    h+='</div><div class="key"><span><i style="background:#E9D3C4"></i>Requested</span><span><i style="background:#CFDCCB"></i>Confirmed</span><span><i style="background:var(--rust)"></i>Your pick</span></div>';
    el.innerHTML=h;
    el.querySelectorAll('[data-n]').forEach(function(b){b.onclick=function(){view.setMonth(view.getMonth()+ +b.dataset.n);cal()}});
    el.querySelectorAll('[data-x]').forEach(function(b){b.onclick=function(){var x=b.dataset.x;if(!pickA||pickD||x<pickA){pickA=x;pickD=null}else pickD=x;f.arrive.value=pickA||'';f.depart.value=pickD||'';cal()}});
  }
  f.arrive.addEventListener('change',function(){pickA=f.arrive.value||null;if(pickA){var d=new Date(pickA+'T12:00:00');view=new Date(d.getFullYear(),d.getMonth(),1)}cal()});
  f.depart.addEventListener('change',function(){pickD=f.depart.value||null;cal()});
  function list(){
    var el=document.getElementById('mh-stays'),up=stays.filter(function(s){return s.depart>=today});
    if(!up.length){el.innerHTML='<p class="msg">Nothing on the calendar yet.</p>';return}
    el.innerHTML=up.map(function(s){var r=s.requests||{},it=(r.items||[]).map(function(k){return LABEL[k]||k});
      return '<div class="mh-stay"><span class="st'+(s.status==='confirmed'?' ok':'')+'">'+(s.status==='confirmed'?'Confirmed':'Received, Casey will confirm')+'</span><h4>'+nice(s.arrive)+' to '+nice(s.depart)+'</h4>'+
        '<p>'+esc([s.arrive_time,s.guests].filter(Boolean).join(' · '))+'</p>'+(it.length?'<p>'+esc(it.join(', '))+'</p>':'')+
        books(r.items,s.arrive,s.depart)+'<button type="button" data-c="'+s.id+'">'+(rental?'Cancel this trip':'Cancel this stay')+'</button></div>'}).join('');
    el.querySelectorAll('[data-c]').forEach(function(b){b.onclick=async function(){if(b.dataset.sure!=='1'){b.dataset.sure='1';b.textContent='Tap again to cancel';return}
      if(demo){stays=stays.filter(function(s){return s.id!==b.dataset.c});list();cal();return}
      b.disabled=true;var r=await fetch('/api/residence',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'cancel',t:tok,id:b.dataset.c})});if(r.ok)load();else{b.textContent='Could not cancel. Text Casey.'}}});
  }
  async function load(){
    if(demo){var a=new Date();a.setDate(a.getDate()+18);var d=new Date(a);d.setDate(d.getDate()+5);var b=new Date();b.setDate(b.getDate()+52);var e=new Date(b);e.setDate(e.getDate()+9);
      var W=[];for(var i=0;i<7;i++){var dd=new Date();dd.setDate(dd.getDate()+i);W.push({date:iso(dd),hi:[31,28,24,22,30,34,36][i],lo:[12,9,-2,-6,8,14,15][i],short:['Mostly Sunny','Snow Showers Likely','Snow','Mostly Sunny','Sunny','Partly Sunny','Sunny'][i],snow:[0,4,7,0,0,0,0][i]})}
      apply({asks:[{at:new Date(Date.now()-864e5*2).toISOString(),category:'Fishing, rides, skiing, golf',what:'A fly fishing guide for two, Saturday morning on the Animas.',status:'done',label:'Done',reply:'Booked with San Juan Angler, 7am Saturday. They\u2019ll pick you up at the house.'},{at:new Date(Date.now()-864e5*9).toISOString(),category:'The car',what:'Snow tires on the Tahoe before we come in March.',status:'on_it',label:'On it',reply:'Booked for the 4th. I\u2019ll take it in and bring it back.'}],weather:{days:W,flags:['Winter Storm Watch','About 11 inches of snow this week','Below zero 2 nights, as low as -6\u00b0F'],alerts:[]},home:{name:q.get('demo')==='rental'?'The Lake House':'The Aspen House',owners:'Welcome back',plan:q.get('demo')==='rental'?'rental':'residence'},stays:[{id:'s1',arrive:iso(a),depart:iso(d),arrive_time:'Around 4 pm',guests:'The two of us',requests:{items:['ready','plow','groceries','ride','chef']},status:'confirmed'},{id:'s2',arrive:iso(b),depart:iso(e),arrive_time:'Evening',guests:'Six of us, two kids',requests:{items:['ready','hottub','ski','ride','dinner']},status:'new'}]});return}
    if(!tok){document.getElementById('mh-stays').innerHTML='<p class="msg">This page needs your private link. Text Casey at 970-779-8992.</p>';f.hidden=true;return}
    try{var r=await fetch('/api/residence?t='+encodeURIComponent(tok)),j=await r.json();if(!r.ok)throw new Error(j.error);apply(j)}
    catch(err){document.getElementById('mh-stays').innerHTML='<p class="msg">'+esc(err.message||'Could not load your calendar.')+'</p>';f.hidden=true}
  }
  function apply(j){stays=j.stays||[];who=j.contact||{};ASKS=j.asks||[];asks();
    if(j.weather&&j.weather.days&&j.weather.days.length){document.getElementById('mh-wxd').innerHTML=wxStrip(j.weather);document.getElementById('mh-wx').hidden=false}
    var R=j.reports||[];if(R.length)document.getElementById('mh-reports').innerHTML=R.map(function(r){return '<a class="mh-stay" style="display:block;text-decoration:none;color:inherit" href="/visit?t='+encodeURIComponent(tok)+'&v='+r.id+'"><span class="st'+(r.verdict==='All well.'?' ok':'')+'">'+esc(r.verdict)+'</span><h4>'+new Date(r.at).toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric'})+'</h4><p>See the report and photos</p></a>'}).join('');document.getElementById('mh-name').textContent=j.home.name;
    if(j.home.owners)document.getElementById('mh-hi').textContent=j.home.owners+', tell us when you\u2019re coming and what you\u2019d like. We\u2019ll have the house ready.';
    if(j.home.plan==='rental'){rental=true;document.getElementById('mh-eb').textContent='Ophir Stays \u00b7 your private page';
      document.getElementById('mh-cal').hidden=true;document.getElementById('mh-rh').hidden=true;document.getElementById('mh-reports').hidden=true;
      document.getElementById('mh-fh').textContent='Plan a stay';
      document.getElementById('mh-fs').textContent='Block your dates in your owner portal first, so no guest can book them. Then tell us here when you\u2019re coming and what you\u2019d like.';
      document.getElementById('mh-fp').textContent='Repairs and house work are billed at cost. Rentals, rides, guides and chefs are at the partner\u2019s own price, with no markup, and an owner discount where we have one.'}
    document.title=j.home.name+' · '+(rental?'Ophir Stays':'Ophir Residence');list();if(!rental)cal()}
  f.addEventListener('submit',async function(e){
    e.preventDefault();st.className='form-status';
    if(!f.arrive.value||!f.depart.value||f.depart.value<f.arrive.value){st.textContent='Please pick the day you arrive and the day you leave.';st.classList.add('err');return}
    var items=[].filter.call(f.querySelectorAll('[name=items]'),function(c){return c.checked}).map(function(c){return c.value}),details={};
    f.querySelectorAll('[data-d]').forEach(function(t){if(!t.hidden&&t.value.trim())details[t.dataset.d]=t.value.trim()});
    var body={action:'stay',t:tok,arrive:f.arrive.value,depart:f.depart.value,arrive_time:f.arrive_time.value,guests:f.guests.value,travel:f.travel.value,notes:f.notes.value,items:items,details:details};
    var btn=f.querySelector('button[type=submit]');btn.disabled=true;btn.textContent='Sending…';
    try{if(!demo){var r=await fetch('/api/residence',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}),k=await r.json().catch(function(){return{}});if(!r.ok)throw new Error(k.error)}
      else stays.push({id:'d'+Date.now(),arrive:body.arrive,depart:body.depart,arrive_time:body.arrive_time,guests:body.guests,requests:{items:items},status:'new'});
      var when=nice(body.arrive)+' to '+nice(body.depart);
      f.innerHTML='<div class="mh-done"><h2 class="display mh-h" style="margin-top:0">Got it.</h2><p>'+esc(when)+'. Casey has your requests and will confirm within a day. A copy is in your email.</p>'+(books(items,body.arrive,body.depart)?'<p style="margin-top:14px">Finish these now, with live prices. They go straight to our partners:</p>'+books(items,body.arrive,body.depart):'')+'<p style="margin-top:16px"><a class="link" href="'+location.pathname+location.search+'">Add another stay</a></p></div>';
      if(!demo)load();else{list();cal()}
    }catch(err){st.textContent=err.message||'Something went wrong. Text Casey at 970-779-8992.';st.classList.add('err');btn.disabled=false;btn.textContent='Send to Casey'}
  });
  var af=document.getElementById('ask-form'),ast=af.querySelector('.form-status'),ASKS=[];
  function asks(){var el=document.getElementById('ask-list');if(!ASKS.length){el.innerHTML='';return}
    el.innerHTML='<h3 class="mh-sub" style="margin-top:22px">Your requests</h3>'+ASKS.map(function(x){var ok=x.status==='done';
      return '<div class="ask-it"><span class="st'+(ok?' ok':'')+'">'+esc(x.label)+'</span> <small style="color:var(--muted)">'+esc(x.category)+' · '+new Date(x.at).toLocaleDateString('en-US',{month:'short',day:'numeric'})+'</small><p>'+esc(x.what)+'</p>'+(x.reply?'<p class="rp">'+esc(x.reply)+'</p>':'')+'</div>'}).join('')}
  af.addEventListener('submit',async function(e){e.preventDefault();ast.className='form-status';
    var body={action:'ask',t:tok,category:(af.querySelector('[name=category]:checked')||{}).value,what:af.what.value,when:af.when.value,urgency:af.urgency.value};
    if((body.what||'').trim().length<3){ast.textContent='Tell us what you need.';ast.classList.add('err');return}
    var btn=af.querySelector('button[type=submit]');btn.disabled=true;btn.textContent='Sending…';
    try{if(!demo){var r=await fetch('/api/residence',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}),k=await r.json().catch(function(){return{}});if(!r.ok)throw new Error(k.error)}
      ASKS.unshift({at:new Date().toISOString(),category:(af.querySelector('[name=category]:checked+span')||{}).textContent||'',what:body.what,status:'new',label:'Received'});asks();
      af.what.value='';af.when.value='';ast.textContent=body.urgency==='today'?'Sent. Casey will be back to you shortly.':'Sent. Casey will be back to you within the day.';
    }catch(err){ast.textContent=err.message||'Something went wrong. Text Casey at 970-779-8992.';ast.classList.add('err')}
    btn.disabled=false;btn.textContent='Send'});
  cal();load();
})();
</script>"""
my_home_page = page('Your home · Ophir Residence', 'Your private Ophir Residence calendar.', '/my-home', 'residence', my_home_body, MY_HOME_JS).replace('<meta name="viewport"', '<meta name="robots" content="noindex">\n<meta name="viewport"', 1)

# ---------------- OPHIR RESIDENCE: checker page (/check?k=TOKEN) and visit report (/visit?t=HOME&v=VISIT) ----------------
CHECK_CSS = """<style>
header,.site-header,footer,.site-footer,.nl{display:none!important}body{background:#F6F3EE}
.ck{max-width:560px;margin:0 auto;padding:18px 16px 120px;font-size:16px}
.ck h1{font-family:var(--serif);font-weight:500;font-size:28px;margin:6px 0 2px}.ck .sub{color:var(--muted);font-size:14px;margin:0 0 16px}
.ck .eb{font-size:11px;letter-spacing:.2em;text-transform:uppercase;color:var(--rust);font-weight:500;margin:0}
.hm{display:block;width:100%;text-align:left;background:#fff;border:1px solid var(--line);padding:14px 16px;margin:0 0 10px;font:inherit;cursor:pointer}
.hm b{display:block;font-weight:500;font-size:17px}.hm small{color:var(--muted);font-size:13px}
.sec{background:#fff;border:1px solid var(--line);padding:14px 16px;margin:0 0 12px}
.sec h2{font-size:12px;letter-spacing:.18em;text-transform:uppercase;font-weight:500;margin:0 0 10px;color:var(--rust)}
.row{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:9px 0;border-top:1px solid #EEE8DF}.row:first-of-type{border-top:0}
.row span{flex:1;font-size:15px;line-height:1.3}
.tri{display:flex;gap:4px}.tri button{border:1px solid var(--line);background:#fff;font:inherit;font-size:13px;padding:8px 10px;min-width:44px;cursor:pointer}
.tri button.on[data-s=ok]{background:#4F6B4A;color:#fff;border-color:#4F6B4A}.tri button.on[data-s=problem]{background:#A8532A;color:#fff;border-color:#A8532A}.tri button.on[data-s=na]{background:#8A8278;color:#fff;border-color:#8A8278}
.pn{width:100%;margin:6px 0 2px;border:1px solid #E9D3C4;padding:8px 10px;font:inherit;font-size:15px}
.rd{display:grid;grid-template-columns:1fr 1fr;gap:10px}.rd label{font-size:12px;color:var(--muted);display:block}.rd input{width:100%;border:1px solid var(--line);padding:10px;font:inherit;font-size:16px}
.ph{display:grid;grid-template-columns:1fr 1fr;gap:10px}.slot{position:relative;border:1px dashed #C9C2B8;background:#FBF8F3;height:118px;display:flex;align-items:center;justify-content:center;text-align:center;font-size:13px;color:var(--muted);overflow:hidden;cursor:pointer}
.slot.done{border:1px solid #4F6B4A}.slot img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.slot em{position:absolute;left:0;right:0;bottom:0;background:rgba(42,40,38,.75);color:#fff;font-style:normal;font-size:12px;padding:4px}
.slot.req:not(.done):after{content:'Required';position:absolute;top:6px;right:6px;font-size:10px;letter-spacing:.1em;text-transform:uppercase;color:var(--rust)}
.slot input{display:none}
.slot:not(.done) em{position:static;background:none;color:var(--charcoal);font-size:14px}.slot:not(.done) em:after{content:'Tap to take photo';display:block;font-size:11px;color:var(--muted);margin-top:3px}
.ck textarea{width:100%;border:1px solid var(--line);padding:10px;font:inherit;font-size:16px}
.ask{display:grid;grid-template-columns:minmax(0,1fr) 84px;gap:8px;margin-bottom:8px}.ask input{border:1px solid var(--line);padding:10px;font:inherit;font-size:15px;width:100%;min-width:0;box-sizing:border-box}
.bar{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:1px solid var(--line);padding:12px 16px;display:flex;gap:10px;align-items:center;justify-content:center}
.bar .btn{flex:1;max-width:520px}.st{font-size:13px;color:var(--muted);text-align:center;margin:8px 0}.st.err{color:#A8532A}
.notes{font-size:14px;background:#FBF3EE;border:1px solid #E9D3C4;padding:10px 12px;margin:0 0 12px;white-space:pre-wrap}
.wx{display:grid;grid-template-columns:repeat(7,1fr);gap:4px;margin:6px 0 0}.wx div{background:#FBF8F3;border:1px solid #EEE8DF;padding:7px 2px;text-align:center;font-size:12px;line-height:1.35}.wx b{display:block;font-weight:500;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}.wx i{display:block;font-style:normal;color:var(--muted);font-size:11px;min-height:2.6em}.wx em{font-style:normal;color:#3D6E8C;font-size:11px;display:block}
.wxf{margin:0 0 6px;padding:0;list-style:none}.wxf li{font-size:14px;color:#A8532A;padding:2px 0}.wxf li:before{content:'▲';font-size:9px;margin-right:6px;position:relative;top:-1px}
@media(max-width:420px){.wx{grid-template-columns:repeat(4,1fr)}.wx div:nth-child(n+5){display:none}}
.nx{font-size:14px;line-height:1.5}.nx ul{margin:6px 0 0;padding-left:18px}
</style>"""
check_body = """<div class="ck" id="ck"><p class="st">Loading…</p></div>"""
CHECK_JS = CHECK_CSS + r"""<script>
(function(){
var q=new URLSearchParams(location.search),K=q.get('k')||'',root=document.getElementById('ck'),D=null,V=null,home=null,saveT=null;
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function post(b){b.k=K;return fetch('/api/residence',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json().then(function(j){if(!r.ok)throw new Error(j.error||'Something went wrong');return j})})}
function where(){return new Promise(function(ok){if(!navigator.geolocation)return ok(null);navigator.geolocation.getCurrentPosition(function(p){ok({lat:p.coords.latitude,lng:p.coords.longitude,acc:p.coords.accuracy})},function(){ok(null)},{enableHighAccuracy:true,timeout:8000})})}
function wxStrip(w){if(!w||!w.days||!w.days.length)return '';var sw=function(t){return String(t||'').replace(/Chance /g,'').replace(/Slight /g,'').replace(/ then .*/,'')};return (w.flags&&w.flags.length?'<ul class="wxf">'+w.flags.map(function(f){return '<li>'+esc(f)+'</li>'}).join('')+'</ul>':'')+'<div class="wx">'+w.days.slice(0,7).map(function(d){return '<div><b>'+new Date(d.date+'T12:00:00Z').toLocaleDateString('en-US',{weekday:'short',timeZone:'UTC'})+'</b>'+(d.hi==null?'\u2013':d.hi)+'\u00b0 / '+(d.lo==null?'\u2013':d.lo)+'\u00b0<i>'+esc(sw(d.short))+'</i>'+(d.snow?'<em>'+(d.snow<1?'<1':Math.round(d.snow))+'\u2033 snow</em>':'')+'</div>'}).join('')+'</div>'}
function nice2(x){return new Date(x+'T12:00:00Z').toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric',timeZone:'UTC'})}
function ago(iso){if(!iso)return 'No visits yet';var d=Math.round((Date.now()-new Date(iso))/864e5);return d<=0?'Visited today':d===1?'Visited yesterday':'Last visit '+d+' days ago'}
async function load(){
  if(!K){root.innerHTML='<p class="eb">Ophir Residence</p><h1>Checker sign-in</h1><p class="sub">Each checker has a private link that opens straight to their homes. Open it from the text Casey sent you, then add it to your home screen so it\u2019s one tap at the door.</p><div class="sec"><h2>Casey</h2><p style="margin:0;font-size:15px;line-height:1.5">Make a link in <a href="/admin">Admin</a>, under Residence, then <b>Add a checker</b>. Add yourself first.</p></div>';return}
  try{var r=await fetch('/api/residence?k='+encodeURIComponent(K));D=await r.json();if(!r.ok)throw new Error(D.error)}catch(e){root.innerHTML='<p class="st err">'+esc(e.message)+'</p>';return}
  list();
}
function list(){
  V=null;home=null;
  var open=D.open||[];
  root.innerHTML='<p class="eb">Ophir Residence</p><h1>Hi '+esc((D.checker.name||'').split(' ')[0])+'</h1><p class="sub">Pick the home you\u2019re at to start the visit.</p>'+
   (open.length?'<p class="eb" style="margin:6px 0 8px">Unfinished</p>'+open.map(function(v){var h=D.homes.find(function(x){return x.id===v.home_id})||{};return '<button class="hm" data-resume="'+v.id+'"><b>'+esc(h.name||'Home')+'</b><small>Started '+new Date(v.started_at).toLocaleString('en-US',{weekday:'short',hour:'numeric',minute:'2-digit'})+' \u00b7 tap to finish</small></button>'}).join('')+'<p class="eb" style="margin:16px 0 8px">All homes</p>':'')+
   D.homes.map(function(h){return '<button class="hm" data-home="'+h.id+'"><b>'+esc(h.name)+'</b><small>'+esc(h.address||'')+' \u00b7 '+esc(ago(h.last))+'</small></button>'}).join('');
  root.querySelectorAll('[data-home]').forEach(function(b){b.onclick=async function(){b.disabled=true;b.querySelector('small').textContent='Starting\u2026';try{var g=await where();var j=await post({action:'check_start',home_id:b.dataset.home,geo:g});V={id:j.id,started_at:j.started_at,items:{},readings:{},photos:[],asks:[],notes:''};home=D.homes.find(function(x){return x.id===b.dataset.home});visit()}catch(e){b.querySelector('small').textContent=e.message;b.disabled=false}}});
  root.querySelectorAll('[data-resume]').forEach(function(b){b.onclick=function(){var v=open.find(function(x){return x.id===b.dataset.resume});V={id:v.id,started_at:v.started_at,items:v.items||{},readings:v.readings||{},photos:v.photos||[],asks:v.asks||[],notes:v.notes||''};home=D.homes.find(function(x){return x.id===v.home_id});visit()}});
}
function rows(list){return list.map(function(it){var k=it[0],x=V.items[k]||{};return '<div class="row" data-k="'+k+'"><span>'+esc(it[1])+'</span><div class="tri">'+['ok','problem','na'].map(function(s){return '<button type="button" data-s="'+s+'" class="'+(x.s===s?'on':'')+'">'+(s==='ok'?'\u2713':s==='problem'?'!':'n/a')+'</button>'}).join('')+'</div></div>'+(x.s==='problem'?'<input class="pn" data-note="'+k+'" placeholder="What did you find? What do you suggest?" value="'+esc(x.note||'')+'">':'')}).join('')}
function visit(){
  var have={};(V.photos||[]).forEach(function(p){have[p.slot]=true});
  var r=V.readings||{};
  root.innerHTML='<p class="eb">Weekly visit</p><h1>'+esc(home.name)+'</h1><p class="sub">'+esc(home.address||'')+' \u00b7 started '+new Date(V.started_at).toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'})+'</p>'+
   ((home.access_notes||home.notes)?'<div class="notes">'+esc(home.access_notes||home.notes)+'</div>':'')+
   '<div class="sec" id="wxs"><h2>Weather and next stay</h2><p class="st" style="margin:0">Loading\u2026</p></div>'+
   '<div class="sec"><h2>Photos</h2><div class="ph">'+D.slots.map(function(sl){var p=(V.photos||[]).filter(function(x){return x.slot===sl[0]})[0];return '<label class="slot'+(D.required.indexOf(sl[0])>=0?' req':'')+(p?' done':'')+'" data-slot="'+sl[0]+'">'+(p&&p._thumb?'<img src="'+p._thumb+'">':'')+'<em>'+esc(sl[1])+(p?' \u2713':'')+'</em><input type="file" accept="image/*" capture="environment"></label>'}).join('')+
     '<label class="slot" data-slot="extra"><em>Add another photo'+((V.photos||[]).filter(function(x){return x.slot==='extra'}).length?' ('+(V.photos||[]).filter(function(x){return x.slot==='extra'}).length+')':'')+'</em><input type="file" accept="image/*" capture="environment"></label></div><p class="st" id="pst"></p></div>'+
   '<div class="sec"><h2>Readings</h2><div class="rd"><div><label>Inside \u00b0F</label><input inputmode="decimal" data-r="inside" value="'+esc(r.inside||'')+'"></div><div><label>Thermostat set to \u00b0F</label><input inputmode="decimal" data-r="setpoint" value="'+esc(r.setpoint||'')+'"></div><div><label>Outside \u00b0F</label><input inputmode="decimal" data-r="outside" value="'+esc(r.outside||'')+'"></div><div><label>Hot tub \u00b0F</label><input inputmode="decimal" data-r="hottub" value="'+esc(r.hottub||'')+'"></div><div><label>New snow, inches</label><input inputmode="decimal" data-r="snow" value="'+esc(r.snow||'')+'"></div></div></div>'+
   '<div class="sec"><h2>Inside</h2>'+rows(D.inside)+'</div><div class="sec"><h2>Outside</h2>'+rows(D.outside)+'</div>'+
   '<div class="sec"><h2>Needs the owner\u2019s OK</h2><div id="asks">'+(V.asks.length?V.asks:[{text:'',cost:''}]).map(function(a){return '<div class="ask"><input data-at placeholder="e.g. Furnace filter due" value="'+esc(a.text||'')+'"><input data-ac inputmode="decimal" placeholder="$" value="'+esc(a.cost||'')+'"></div>'}).join('')+'</div><button type="button" class="link" id="addask" style="background:none;border:0;padding:0;font:inherit;font-size:14px">+ Add another</button></div>'+
   '<div class="sec"><h2>Notes for the owner</h2><textarea id="vn" rows="4" placeholder="What you saw, what you did, anything to watch next time">'+esc(V.notes||'')+'</textarea></div>'+
   '<p class="st" id="fst"></p><div class="bar"><button class="btn" type="button" id="back" style="flex:0 0 auto;background:#fff;color:var(--charcoal);border:1px solid var(--line)">Homes</button><button class="btn btn-rust" type="button" id="fin">Finish and send</button></div>';
  root.querySelectorAll('.row').forEach(function(rw){rw.querySelectorAll('.tri button').forEach(function(b){b.onclick=function(){var k=rw.dataset.k;V.items[k]={s:b.dataset.s,note:(V.items[k]||{}).note||''};save();visit();if(b.dataset.s==='problem'){var n=root.querySelector('[data-note="'+k+'"]');if(n)n.focus()}}})});
  root.querySelectorAll('[data-note]').forEach(function(n){n.oninput=function(){V.items[n.dataset.note].note=n.value;save()}});
  root.querySelectorAll('[data-r]').forEach(function(n){n.oninput=function(){V.readings[n.dataset.r]=n.value;save()}});
  root.querySelector('#vn').oninput=function(e){V.notes=e.target.value;save()};
  function readAsks(){V.asks=[].map.call(root.querySelectorAll('.ask'),function(a){return {text:a.querySelector('[data-at]').value,cost:a.querySelector('[data-ac]').value}}).filter(function(a){return a.text.trim()})}
  root.querySelectorAll('.ask input').forEach(function(n){n.oninput=function(){readAsks();save()}});
  root.querySelector('#addask').onclick=function(){readAsks();V.asks.push({text:'',cost:''});visit()};
  root.querySelectorAll('.slot input').forEach(function(inp){inp.onchange=function(){var f=inp.files[0];if(f)upload(inp.parentNode.dataset.slot,f)}});
  root.querySelector('#back').onclick=function(){flush().then(load)};
  root.querySelector('#fin').onclick=finish;
  loadWx();
}
var WX={};
function loadWx(){var el=root.querySelector('#wxs');if(!el)return;function draw(j){var n=j.next;el.innerHTML='<h2>Weather and next stay</h2>'+(wxStrip(j.weather)||'<p class="st" style="margin:0">Forecast unavailable right now.</p>')+(n?'<div class="nx" style="margin-top:12px"><b>Owners arrive '+esc(nice2(n.arrive))+(n.arrive_time?', '+esc(n.arrive_time):'')+'</b> '+(n.confirmed?'(confirmed)':'(not confirmed yet)')+(n.items.length?'<ul>'+n.items.map(function(i){return '<li>'+esc(i.label)+(i.detail?': '+esc(i.detail):'')+'</li>'}).join('')+'</ul>':'')+'</div>':'<p class="nx" style="margin:10px 0 0;color:var(--muted)">No owner stay on the calendar.</p>')}
  if(WX[home.id])return draw(WX[home.id]);
  fetch('/api/residence?k='+encodeURIComponent(K)+'&wx='+home.id).then(function(r){return r.json()}).then(function(j){WX[home.id]=j;draw(j)}).catch(function(){el.querySelector('.st').textContent='Forecast unavailable right now.'})}
function save(){clearTimeout(saveT);saveT=setTimeout(flush,1500)}
function flush(){clearTimeout(saveT);return post({action:'check_save',visit_id:V.id,items:V.items,readings:V.readings,notes:V.notes,asks:V.asks}).catch(function(){})}
function shrink(file){return new Promise(function(ok,no){var img=new Image();img.onload=function(){var m=1600,w=img.width,h=img.height,s=Math.min(1,m/Math.max(w,h));var c=document.createElement('canvas');c.width=Math.round(w*s);c.height=Math.round(h*s);c.getContext('2d').drawImage(img,0,0,c.width,c.height);ok(c.toDataURL('image/jpeg',0.78));URL.revokeObjectURL(img.src)};img.onerror=function(){no(new Error('Could not read that photo'))};img.src=URL.createObjectURL(file)})}
async function upload(slot,file){
  var st=root.querySelector('#pst');st.className='st';st.textContent='Uploading photo\u2026';
  try{var data=await shrink(file);var t=document.createElement('canvas');var j;
    for(var i=0;i<3;i++){try{j=await post({action:'check_photo',visit_id:V.id,slot:slot,data:data});break}catch(e){if(i===2)throw e;await new Promise(function(r){setTimeout(r,1500)})}}
    if(slot!=='extra')V.photos=(V.photos||[]).filter(function(p){return p.slot!==slot});
    V.photos.push({slot:slot,_thumb:data});st.textContent='Photo saved.';visit();
  }catch(e){st.className='st err';st.textContent=e.message+' Tap the photo to try again.'}
}
async function finish(){
  var b=root.querySelector('#fin'),st=root.querySelector('#fst');b.disabled=true;b.textContent='Sending\u2026';st.className='st';st.textContent='';
  try{var g=await where();var j=await post({action:'check_finish',visit_id:V.id,items:V.items,readings:V.readings,notes:V.notes,asks:V.asks,geo:g});
    root.innerHTML='<p class="eb">Done</p><h1>'+esc(home.name)+'</h1><p class="sub">'+(j.sent?'The report went to the owners.':'Casey has the report and will send it to the owners.')+' Thank you.</p><button class="btn btn-rust" id="next" style="width:100%">Next home</button>';
    document.getElementById('next').onclick=load;
  }catch(e){st.className='st err';st.textContent=e.message;b.disabled=false;b.textContent='Finish and send'}
}
load();
})();
</script>"""
check_page = page('Weekly visit · Ophir Residence', 'Ophir Residence checker page.', '/check', 'residence', check_body, CHECK_JS).replace('<meta name="viewport"', '<meta name="robots" content="noindex">\n<meta name="viewport"', 1)

VISIT_JS = r"""<style>
.vr{max-width:880px;margin:0 auto;padding:110px 24px 80px}.vr h1{font-family:var(--serif);font-weight:400;font-size:38px;margin:6px 0 4px}.vr .sub{color:var(--muted);margin:0 0 18px}
.vk{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline;padding:14px 18px;margin:0 0 16px;border:1px solid}.vk b{font-size:20px;font-weight:500;white-space:nowrap}
.vk.ok{background:#EEF3EC;border-color:#CFDCCB}.vk.ok b{color:#3F5E3A}.vk.no{background:#FBF3EE;border-color:#E9D3C4}.vk.no b{color:#A8532A}
.vkv{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 18px}.vkv div{border:1px solid var(--line);background:#FBF8F3;padding:8px 12px;min-width:110px}.vkv small{display:block;font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted)}.vkv b{font-weight:500;font-size:17px}
.vph{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:0 0 20px}.vph a{display:block}.vph img{width:100%;aspect-ratio:4/3;object-fit:cover;border:1px solid var(--line);display:block}.vph p{margin:4px 0 0;font-size:13px}.vph p span{color:var(--muted)}
.vcols{display:grid;grid-template-columns:1fr 1fr;gap:28px}.vr h3{font-size:12px;letter-spacing:.18em;text-transform:uppercase;font-weight:500;color:var(--rust);margin:18px 0 8px}
.vl{list-style:none;margin:0;padding:0;font-size:15px}.vl li{display:flex;justify-content:space-between;gap:10px;border-bottom:1px dotted var(--line);padding:5px 0}.vl .ok{color:#4F6B4A}.vl .pr{color:#A8532A}.vl li>span:last-child{white-space:nowrap}
.vask{border:1px solid #E9D3C4;background:#FBF3EE;padding:12px 16px}
.vr .wx{display:grid;grid-template-columns:repeat(7,1fr);gap:4px;margin:6px 0 0}.wx div{background:#FBF8F3;border:1px solid #EEE8DF;padding:7px 2px;text-align:center;font-size:12px;line-height:1.35}.wx b{display:block;font-weight:500;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}.wx i{display:block;font-style:normal;color:var(--muted);font-size:11px;min-height:2.6em}.wx em{font-style:normal;color:#3D6E8C;font-size:11px;display:block}
.wxf{margin:0 0 6px;padding:0;list-style:none}.wxf li{font-size:14px;color:#A8532A;padding:2px 0}.wxf li:before{content:'▲';font-size:9px;margin-right:6px;position:relative;top:-1px}
@media(max-width:420px){.vr .wx{grid-template-columns:repeat(4,1fr)}.wx div:nth-child(n+5){display:none}}
.vnx ul{margin:6px 0 0;padding-left:18px}.nl{display:none!important}
@media(max-width:700px){.vph{grid-template-columns:1fr 1fr}.vcols{grid-template-columns:1fr;gap:0}.vr h1{font-size:30px}.vr{padding-top:92px}.vkv{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.vkv div{min-width:0}}
</style><script>
(function(){
var q=new URLSearchParams(location.search),el=document.getElementById('vr');
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function wxStrip(w){if(!w||!w.days||!w.days.length)return '';var sw=function(t){return String(t||'').replace(/Chance /g,'').replace(/Slight /g,'').replace(/ then .*/,'')};return (w.flags&&w.flags.length?'<ul class="wxf">'+w.flags.map(function(f){return '<li>'+esc(f)+'</li>'}).join('')+'</ul>':'')+'<div class="wx">'+w.days.slice(0,7).map(function(d){return '<div><b>'+new Date(d.date+'T12:00:00Z').toLocaleDateString('en-US',{weekday:'short',timeZone:'UTC'})+'</b>'+(d.hi==null?'\u2013':d.hi)+'\u00b0 / '+(d.lo==null?'\u2013':d.lo)+'\u00b0<i>'+esc(sw(d.short))+'</i>'+(d.snow?'<em>'+(d.snow<1?'<1':Math.round(d.snow))+'\u2033 snow</em>':'')+'</div>'}).join('')+'</div>'}
function nice2(x){return new Date(x+'T12:00:00Z').toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric',timeZone:'UTC'})}
fetch('/api/residence?t='+encodeURIComponent(q.get('t')||'')+'&v='+encodeURIComponent(q.get('v')||'')).then(function(r){return r.json().then(function(j){if(!r.ok)throw new Error(j.error);return j})}).then(function(j){
  var v=j.visit,r=v.readings||{},t=function(x){return new Date(x).toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'})};
  var L={};j.slots.forEach(function(s){L[s[0]]=s[1]});
  var kv=[['Inside',r.inside&&r.inside+'\u00b0F'],['Set to',r.setpoint&&r.setpoint+'\u00b0F'],['Outside',r.outside&&r.outside+'\u00b0F'],['Hot tub',r.hottub&&r.hottub+'\u00b0F'],['New snow',r.snow&&r.snow+' in']].filter(function(x){return x[1]});
  function list(items){return '<ul class="vl">'+items.map(function(it){var x=(v.items||{})[it[0]]||{};return '<li><span>'+esc(it[1])+(x.s==='problem'&&x.note?'<br><small class="pr">'+esc(x.note)+'</small>':'')+'</span><span class="'+(x.s==='problem'?'pr':'ok')+'">'+(x.s==='problem'?'Needs attention':x.s==='na'?'n/a':'\u2713')+'</span></li>'}).join('')+'</ul>'}
  document.title=j.home.name+' \u00b7 Weekly visit';
  el.innerHTML='<p class="eyebrow">Ophir Residence \u00b7 Weekly visit</p><h1>'+esc(j.home.name)+'</h1><p class="sub">'+new Date(v.started_at).toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric',year:'numeric'})+' \u00b7 '+t(v.started_at)+' to '+t(v.finished_at)+(j.checker?' \u00b7 '+esc(j.checker):'')+'</p>'+
   '<div class="vk '+(v.verdict[0]==='All well.'?'ok':'no')+'"><b>'+esc(v.verdict[0])+'</b><span>'+esc(v.verdict[1])+'</span></div>'+
   (kv.length?'<div class="vkv">'+kv.map(function(x){return '<div><small>'+x[0]+'</small><b>'+esc(x[1])+'</b></div>'}).join('')+'</div>':'')+
   '<div class="vph">'+v.photos.filter(function(p){return p.url}).map(function(p){return '<a href="'+p.url+'" target="_blank" rel="noopener"><img src="'+p.url+'" alt="'+esc(L[p.slot]||'Photo')+'"></a><p>'+esc(L[p.slot]||p.label||'Photo')+' <span>'+(p.at?t(p.at):'')+'</span></p>'}).map(function(h){return '<div>'+h+'</div>'}).join('')+'</div>'+
   (r.wx&&r.wx.days?'<h3 style="margin-top:0">The week ahead at the house</h3>'+wxStrip(r.wx)+'<div style="height:10px"></div>':'')+
   '<div class="vcols"><div><h3>Inside</h3>'+list(j.inside)+'<h3>Outside</h3>'+list(j.outside)+'</div><div>'+(v.notes?'<h3>Notes</h3><p>'+esc(v.notes).replace(/\n/g,'<br>')+'</p>':'')+((v.asks||[]).length?'<h3>Needs your OK</h3><div class="vask"><ul style="margin:0;padding-left:18px">'+v.asks.map(function(a){return '<li>'+esc(a.text)+(a.cost?', about $'+esc(a.cost):'')+'</li>'}).join('')+'</ul><p style="margin:8px 0 0">Text or email Casey YES and it\u2019s done.</p></div>':'')+(j.next?'<h3>Your next stay</h3><div class="vnx"><p style="margin:0">Arriving '+esc(nice2(j.next.arrive))+(j.next.arrive_time?', '+esc(j.next.arrive_time):'')+', leaving '+esc(nice2(j.next.depart))+'. <span style="color:'+(j.next.confirmed?'#3F5E3A':'#A8532A')+'">'+(j.next.confirmed?'Confirmed.':'Received. Casey will confirm.')+'</span></p>'+(j.next.items.length?'<ul>'+j.next.items.map(function(i){return '<li>'+esc(i.label)+(i.detail?': <span style="color:var(--muted)">'+esc(i.detail)+'</span>':'')+'</li>'}).join('')+'</ul>':'')+'</div>':'')+'<h3>Questions</h3><p>Casey Roberts \u00b7 970-779-8992 \u00b7 casey@ophirstays.com</p></div></div>';
}).catch(function(e){el.innerHTML='<p class="msg">'+esc(e.message||'Report not found')+'</p>'});
})();
</script>"""
job_body = """<section class="jb"><div class="wrap narrow"><div id="jb"><p class="msg">Loading the job…</p></div></div></section>"""
JOB_CSS = "<style>.jb{padding:130px 0 80px}.jb .card2{border:1px solid var(--line);background:#FBF6EE;padding:26px}.jb h1{font-weight:400;font-size:30px;margin:6px 0 10px}.jb dl{display:grid;grid-template-columns:110px 1fr;gap:6px 14px;margin:16px 0;font-size:16px}.jb dt{font-family:var(--sans);font-size:12px;letter-spacing:.16em;text-transform:uppercase;color:var(--muted);padding-top:3px}.jb dd{margin:0}.jb .priv{border-left:2px solid var(--rust);padding:6px 0 6px 14px;margin:16px 0}.jb textarea{width:100%;box-sizing:border-box;border:1px solid var(--line);padding:12px;font:16px 'Newsreader',Georgia,serif;margin:8px 0 12px}</style>"
JOB_JS = JOB_CSS + """<script>(function(){var q=new URLSearchParams(location.search),J=q.get('j'),V=q.get('v'),el=document.getElementById('jb');
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function br(s){return esc(s).replace(/\\n/g,'<br>')}
async function post(a,x){var r=await fetch('/api/residence',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.assign({action:a,j:J,v:V},x||{}))});var k=await r.json().catch(function(){return{}});if(!r.ok&&!k.job)throw new Error(k.error||'Something went wrong');return k}
function show(j,msg){var st=j.status==='open'?'Open':j.mine?(j.status==='done'?'Done, thank you':'Yours'):'Taken';
 var h='<div class="card2"><p class="eyebrow">'+esc(j.trade)+' · '+st+'</p><h1>'+esc(j.title)+'</h1>'+(msg?'<p class="form-status">'+esc(msg)+'</p>':'')+'<dl>'+(j.area?'<dt>Area</dt><dd>'+esc(j.area)+'</dd>':'')+(j.window?'<dt>When</dt><dd>'+esc(j.window)+'</dd>':'')+'<dt>Pay</dt><dd>'+(j.kind==='quote'?'Send your quote after you look':esc(j.pay))+'</dd></dl>'+(j.details?'<p>'+br(j.details)+'</p>':'');
 if(j.mine&&j.address)h+='<div class="priv"><p><b>Address:</b> '+esc(j.address)+'</p>'+(j.access?'<p><b>Access:</b> '+br(j.access)+'</p>':'')+'<p class="fine">For this job only. Please don\\'t share it.</p></div>';
 if(j.status==='open')h+='<button class="btn btn-rust" id="claim">Claim this job</button><p class="fine" style="margin-top:10px">First to claim gets it. The address appears after you claim.</p>';
 else if(j.mine&&j.status==='claimed')h+='<h3 class="mh-sub" style="margin-top:22px">When you\\'re done</h3><textarea id="note" rows="3" placeholder="What you did, anything the owner should know'+(j.kind==='quote'?', and your price':'')+'"></textarea><button class="btn" id="done">Mark done</button><p class="fine" style="margin-top:10px">Text before and after photos to Casey at 970-779-8992.</p>';
 else if(!j.mine&&j.status!=='open')h+='<p>Someone already claimed this one. Thanks for jumping on it, and watch for the next.</p>';
 el.innerHTML=h+'</div>';
 var c=document.getElementById('claim');if(c)c.onclick=async function(){c.disabled=true;c.textContent='Claiming…';try{var k=await post('job_claim');show(k.job,'It\\'s yours. Casey has been told.')}catch(e){c.disabled=false;c.textContent='Claim this job';alert(e.message)}};
 var d=document.getElementById('done');if(d)d.onclick=async function(){d.disabled=true;d.textContent='Sending…';try{var k=await post('job_done',{note:document.getElementById('note').value});show(k.job,'Thanks. Casey has your note.')}catch(e){d.disabled=false;d.textContent='Mark done';alert(e.message)}};
}
if(!J||!V){el.innerHTML='<p class="msg">This job link is missing something. Text Casey at 970-779-8992.</p>';return}
fetch('/api/residence?j='+encodeURIComponent(J)+'&v='+encodeURIComponent(V)).then(function(r){return r.json().then(function(k){if(!r.ok)throw new Error(k.error);return k})}).then(function(k){show(k.job)}).catch(function(e){el.innerHTML='<p class="msg">'+esc(e.message)+'</p>'});
})();</script>"""
job_page = page('A job from Ophir', 'A job from Ophir Stays.', '/job', 'residence', job_body, JOB_JS).replace('<meta name="viewport"', '<meta name="robots" content="noindex">\n<meta name="viewport"', 1)
visit_page = page('Weekly visit · Ophir Residence', 'Your Ophir Residence weekly visit report.', '/visit', 'residence', '<div class="vr" id="vr"><p class="msg">Loading your report…</p></div>', VISIT_JS).replace('<meta name="viewport"', '<meta name="robots" content="noindex">\n<meta name="viewport"', 1)

gear_page = page('Ski Concierge · Ophir Stays', 'Send your group\'s sizes. Ski techs bring your rental gear to where you are staying in Durango and fit everyone on site.',
                 '/gear', 'stay', gear_body, GEAR_JS).replace('<meta name="viewport"', '<meta name="robots" content="noindex">\n<meta name="viewport"', 1)

# ---------------- BIKES AND FISHING INTAKE ----------------
GEAR_CSS = GEAR_JS.split('</style>')[0] + '</style>'
def _out_tail(kind):
    what = 'bike order' if kind == 'bike' else 'airport ride' if kind == 'ride' else 'fishing trip'
    return f"""
        <div class="hp" aria-hidden="true"><input name="website" tabindex="-1" autocomplete="off"></div>
      </form>
      <div class="thanks" tabindex="-1"><svg aria-hidden="true"><use href="#summit"/></svg><h3>Thank you. We have it.</h3><p style="color:var(--muted);margin:12px 0 0">Casey will email you within a day with your total and one link to pay.</p></div>
      <div id="pay" class="g-cancel" hidden><h3 class="display" style="font-size:24px;margin:0 0 8px">Your order</h3><div id="pay-list"></div><p class="form-status" id="pay-st" role="status" aria-live="polite"></p></div>
      <div id="cancel" class="g-cancel" hidden>
        <h3 class="display" style="font-size:24px;margin:0 0 8px">Need to cancel?</h3>
        <p style="color:var(--muted);margin:0 0 16px">Cancel up to 48 hours before for a full refund of anything you've paid.</p>
        <div class="g-cx"><button type="button" class="btn" id="cx1">Cancel my {what}</button></div>
        <div class="g-cx" hidden><p style="margin:0 0 12px">Cancel the {what} for your whole group?</p><button type="button" class="btn btn-rust" id="cx2">Yes, cancel it</button> <button type="button" class="btn" id="cx0">Keep it</button></div>
        <p class="form-status" id="cx-st" role="status" aria-live="polite"></p>
      </div>
    </div>
  </section>
"""
_TRIP_FIELDS = """
        <div class="field full"><h2 class="display" style="font-size:28px;margin:0">Your trip</h2></div>
        <div class="field"><label for="o-name">Your name</label><input id="o-name" name="name" autocomplete="name" required></div>
        <div class="field"><label for="o-email">Email</label><input id="o-email" name="email" type="email" autocomplete="email" required></div>
        <div class="field"><label for="o-phone">Mobile</label><input id="o-phone" name="phone" type="tel" autocomplete="tel"></div>
        <div class="field"><label for="o-ci">Arriving</label><input id="o-ci" name="check_in" type="date" required></div>
        <div class="field"><label for="o-co">Leaving</label><input id="o-co" name="check_out" type="date" required></div>
"""
bikes_body = """
  <section class="center" style="padding-bottom:40px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">Bikes</p>
      <h1 class="display">Bikes fitted and waiting.</h1>
      <hr class="rule">
      <p class="lead" id="o-intro">Mountain, gravel, road, e-mountain and town e-bikes, fitted to each rider at our partner shop and delivered to where you're staying. We pick them up when you leave.</p>
    </div>
  </section>
  <section style="padding-top:0">
    <div class="wrap" style="max-width:900px" id="g-box">
      <form class="form" id="g-form" novalidate data-kind="bike">""" + _TRIP_FIELDS + """
        <div class="field full"><label for="o-addr">Where you're staying</label><input id="o-addr" name="address" placeholder="Street address, or the name of the home and area" required></div>
        <div class="field"><label for="o-dd">Delivery day</label><input id="o-dd" name="delivery_date" type="date" required></div>
        <div class="field"><label for="o-win">Time</label><select id="o-win" name="window"><option value="morning">Morning, 9 to noon</option><option value="afternoon" selected>Afternoon, noon to 4</option><option value="evening">Evening, 4 to 7</option></select></div>
        <div class="field"><label for="o-days">Rental days</label><select id="o-days" name="days"></select></div>
        <div class="field"><label for="o-ret">Bike pickup</label><select id="o-ret" name="return_window"><option value="evening">Evening before checkout, 4 to 7</option><option value="morning" selected>Checkout morning, 8 to 10</option></select><span class="hint">Someone from your group hands the bikes over. We never ask for door codes.</span></div>
        <div class="field full" style="margin-top:20px"><h2 class="display" style="font-size:28px;margin:0">Your riders</h2><span class="hint">Height and inseam are what the shop needs to fit the right frame size.</span></div>
        <div class="field full" id="g-party"></div>
        <div class="field full" style="flex-direction:row;gap:12px;flex-wrap:wrap"><button type="button" class="btn" id="g-add">Add a rider</button></div>
        <div class="field full"><div class="g-est" id="g-est" aria-live="polite"></div></div>
        <div class="field full" style="margin-top:12px"><label for="o-notes">Anything else</label><textarea id="o-notes" name="notes" placeholder="Your own pedals or saddle, a kids' trailer, a ride you have in mind"></textarea></div>
        <div class="field full"><button class="btn btn-rust" type="submit">Send our sizes</button><p class="fine" style="margin-top:12px">Nothing is charged yet. Casey confirms the bikes and your total by email, then you pay once, through Ophir, at the shop's own rental prices plus delivery. Your card is saved only for lost or damaged bikes. Cancel or change up to 48 hours before at no charge. Ophir Stays is paid for its planning, and earns a referral fee from partners you book through us. Partner prices are never higher than booking with them directly.</p><p class="form-status" role="status" aria-live="polite"></p></div>""" + _out_tail('bike')
fishing_body = """
  <section class="center" style="padding-bottom:40px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">Fishing</p>
      <h1 class="display">A day on the water, arranged.</h1>
      <hr class="rule">
      <p class="lead" id="o-intro">Trophy pike and big trout on Vallecito, or fly fishing on a creek with a local guide. We book the guide, the boat and your licenses, and you show up with a coffee.</p>
    </div>
  </section>
  <section style="padding-top:0">
    <div class="wrap" style="max-width:900px" id="g-box">
      <form class="form" id="g-form" novalidate data-kind="fish">""" + _TRIP_FIELDS + """
        <div class="field full"><label for="o-addr">Where you're staying</label><input id="o-addr" name="address" placeholder="So the guide knows where to meet you"></div>
        <fieldset class="field full g-mode"><legend>The trip</legend>
          <label class="g-opt"><input type="radio" name="trip" value="lake" checked><span><b>Vallecito Lake</b><small>Northern pike, rainbow and brown trout, kokanee in the fall. Fished from a guide's boat.</small></span></label>
          <label class="g-opt"><input type="radio" name="trip" value="creek"><span><b>Fly fishing on a creek</b><small>Wading Vallecito Creek, the Pine or the Animas with a fly fishing guide. Good for first-timers.</small></span></label>
          <label class="g-opt"><input type="radio" name="trip" value="both"><span><b>One of each</b><small>A day on the lake and a day on the creek.</small></span></label>
        </fieldset>
        <div class="field"><label for="o-len">How long</label><select id="o-len" name="length"><option value="half">Half day, about 4 hours</option><option value="full">Full day, about 8 hours</option></select></div>
        <div class="field"><label for="o-dd">Fishing day</label><input id="o-dd" name="delivery_date" type="date" required></div>
        <div class="field"><label for="o-win">Start</label><select id="o-win" name="window"><option value="morning" selected>Morning (the fish bite early)</option><option value="afternoon">Afternoon</option></select></div>
        <div class="field o-two" hidden><label for="o-d2">Second day</label><input id="o-d2" name="second_date" type="date"></div>
        <div class="field full chk"><input type="checkbox" id="o-lic" name="licenses" checked><label for="o-lic">Buy our Colorado fishing licenses for us</label></div>
        <div class="field full chk"><input type="checkbox" id="o-gear" name="gear" checked><label for="o-gear">We need rods and waders</label></div>
        <div class="field"><label for="o-boat">A boat for your own time on the lake</label><select id="o-boat" name="boat"><option value="none">No, thanks</option><option value="pontoon">Pontoon boat</option><option value="fishing">Fishing boat</option><option value="paddle">Paddleboards or kayaks</option></select></div>
        <div class="field full" style="margin-top:20px"><h2 class="display" style="font-size:28px;margin:0">Who's fishing</h2><span class="hint">Kids under 16 fish free in Colorado.</span></div>
        <div class="field full" id="g-party"></div>
        <div class="field full" style="flex-direction:row;gap:12px;flex-wrap:wrap"><button type="button" class="btn" id="g-add">Add an angler</button></div>
        <div class="field full" style="margin-top:12px"><label for="o-notes">Anything else</label><textarea id="o-notes" name="notes" placeholder="Fish you're after, a kid's first trip, catch and release"></textarea></div>
        <div class="field full"><button class="btn btn-rust" type="submit">Send our trip</button><p class="fine" style="margin-top:12px">Nothing is charged yet. Casey confirms the day with the guide and sends your total, then you pay once, through Ophir, at the guide's own rates. Cancel or change up to 48 hours before at no charge. Ophir Stays is paid for its planning, and earns a referral fee from partners you book through us. Partner prices are never higher than booking with them directly.</p><p class="form-status" role="status" aria-live="polite"></p></div>""" + _out_tail('fish')
airport_body = """
  <section class="center" style="padding-bottom:40px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">Airport rides and day trips</p>
      <h1 class="display">Met at the gate, driven to the door.</h1>
      <hr class="rule">
      <p class="lead" id="o-intro">A local driver meets your flight at Durango's airport, loads the bags and the skis, and drives you to where you're staying, with a grocery stop on the way if you want one. We bring you back for your flight home. The same drivers take you to Purgatory for the day, up to Silverton or Ouray, or into town for dinner.</p>
      <p class="fine" style="margin-top:14px">From the Durango airport: about 25 minutes to downtown, 45 to Vallecito Lake, an hour to Purgatory.</p>
    </div>
  </section>
  <section style="padding-top:0">
    <div class="wrap" style="max-width:900px" id="g-box">
      <form class="form" id="g-form" novalidate data-kind="ride">""" + _TRIP_FIELDS + """
        <div class="field full"><label for="o-addr">Where you're staying</label><input id="o-addr" name="address" placeholder="Street address, or the name of the home and area" required></div>
        <div class="field full"><label for="o-zone">Area</label><select id="o-zone" name="zone"><option value="town">Downtown Durango</option><option value="north">North Durango and the Animas Valley</option><option value="hermosa">Hermosa</option><option value="purgatory">Purgatory and Durango Mountain</option><option value="vallecito">Vallecito Lake</option><option value="nighthorse">Lake Nighthorse and west of town</option><option value="other">Somewhere else</option></select><span class="hint">So we can show your fare.</span></div>
        <fieldset class="field full g-mode"><legend>The ride</legend>
          <label class="g-opt"><input type="radio" name="ride_type" value="airport" checked><span><b>Airport</b><small>Met at your flight and driven to the home, and back for your flight out.</small></span></label>
          <label class="g-opt"><input type="radio" name="ride_type" value="local"><span><b>Around the area</b><small>Purgatory for the day, Silverton, Ouray's hot springs, Telluride, Mesa Verde, or dinner in town.</small></span></label>
        </fieldset>
        <div class="field full o-loc" style="margin-top:20px"><h2 class="display" style="font-size:28px;margin:0">Where to</h2></div>
        <div class="field o-loc"><label for="o-dest">Going to</label><select id="o-dest" name="dest"><option value="purgatory">Purgatory Resort</option><option value="silverton">Silverton</option><option value="ouray">Ouray and the hot springs</option><option value="telluride">Telluride</option><option value="mesaverde">Mesa Verde</option><option value="town">Downtown Durango (dinner, the train)</option><option value="other">Somewhere else</option></select></div>
        <div class="field o-loc o-dx"><label for="o-dxo">Where</label><input id="o-dxo" name="dest_other" placeholder="A trailhead, a restaurant, an address"></div>
        <div class="field o-loc"><label for="o-ld">Day</label><input id="o-ld" name="l_date" type="date"></div>
        <div class="field o-loc"><label for="o-lt">Pickup time</label><input id="o-lt" name="l_time" type="time"></div>
        <div class="field full chk o-loc"><input type="checkbox" id="o-lr" name="l_ret" checked><label for="o-lr">Bring us back the same day</label></div>
        <div class="field o-loc o-lb"><label for="o-lbt">Ride back at</label><input id="o-lbt" name="l_back" type="time"></div>
        <div class="field full o-air" style="margin-top:20px"><h2 class="display" style="font-size:28px;margin:0">Your flight in</h2></div>
        <div class="field full o-air"><label for="o-port">Airport</label><select id="o-port" name="airport"><option value="dro" selected>Durango-La Plata County Airport (DRO)</option><option value="mtj">Montrose (MTJ), about 2.5 hours</option><option value="abq">Albuquerque (ABQ), about 3.5 hours</option><option value="other">Another airport</option></select></div>
        <div class="field o-air"><label for="o-dd">Landing day</label><input id="o-dd" name="delivery_date" type="date" required></div>
        <div class="field o-air"><label for="o-at">Landing time</label><input id="o-at" name="arr_time" type="time" required></div>
        <div class="field o-air"><label for="o-af">Airline and flight</label><input id="o-af" name="arr_flight" placeholder="United 5521"><span class="hint">So the driver can track a late flight.</span></div>
        <div class="field full chk o-air"><input type="checkbox" id="o-ret" name="ret" checked><label for="o-ret">We need a ride back for our flight home</label></div>
        <div class="field o-ret o-air"><label for="o-dpd">Flight home</label><input id="o-dpd" name="dep_date" type="date"></div>
        <div class="field o-ret o-air"><label for="o-dt">Departure time</label><input id="o-dt" name="dep_time" type="time"></div>
        <div class="field o-ret o-air"><label for="o-df">Airline and flight</label><input id="o-df" name="dep_flight" placeholder="United 5534"></div>
        <div class="field full" style="margin-top:20px"><h2 class="display" style="font-size:28px;margin:0">Your group</h2><span class="hint">So we send a vehicle with room for everyone and everything.</span></div>
        <div class="field"><label for="o-px">Passengers</label><input id="o-px" name="passengers" type="number" min="1" max="30" value="2" inputmode="numeric"></div>
        <div class="field o-air"><label for="o-bg">Suitcases</label><input id="o-bg" name="bags" type="number" min="0" max="60" value="2" inputmode="numeric"></div>
        <div class="field"><label for="o-sk">Skis or boards</label><input id="o-sk" name="ski_bags" type="number" min="0" max="30" value="0" inputmode="numeric"></div>
        <div class="field"><label for="o-cs">Child car seats</label><input id="o-cs" name="car_seats" type="number" min="0" max="10" value="0" inputmode="numeric"></div>
        <div class="field full chk o-air"><input type="checkbox" id="o-gro" name="groceries"><label for="o-gro">Stop for groceries on the way in</label></div>
        <div class="field full" style="margin-top:12px"><label for="o-notes">Anything else</label><textarea id="o-notes" name="notes" placeholder="Kids' ages for the car seats, a dog, a bike box, an early flight out"></textarea></div>
        <div class="field full g-est" id="o-fare" hidden aria-live="polite"></div>
        <div class="field o-tipf" hidden><label for="o-tip">Driver gratuity</label><select id="o-tip" name="tip_pct"><option value="18" selected>18%</option><option value="20">20%</option><option value="15">15%</option><option value="0">No tip now, I'll tip in person</option></select><span class="hint">Goes 100% to your driver.</span></div>
        <div class="field full"><button class="btn btn-rust" type="submit" id="o-go">Book our ride</button><p class="fine" style="margin-top:12px" id="o-fine">When we can show your fare, you pay right away and your driver is booked. Otherwise Casey confirms the fare by email within a day and you pay once, through Ophir, at our transport partner's own rates. Rides are run by a licensed, insured local transport company. Cancel or change up to 48 hours before at no charge. Need a ride in the next 12 hours? Call 970-779-8992. Ophir Stays is paid for its planning, and earns a referral fee from partners you book through us. Partner prices are never higher than booking with them directly.</p><p class="form-status" role="status" aria-live="polite"></p></div>""" + _out_tail('ride')
OUT_JS = GEAR_CSS + r"""
<style>.field.chk{flex-direction:row;align-items:center;gap:10px}.field.chk input{-webkit-appearance:checkbox;appearance:auto;width:20px;height:20px;accent-color:#B4572B}.field.chk label{text-transform:none;letter-spacing:normal;font-size:16px;font-weight:400}</style>
<script>
(function(){
  var q=new URLSearchParams(location.search),f=document.getElementById('g-form'),kind=f.dataset.kind,bike=kind==='bike',party=document.getElementById('g-party'),st=f.querySelector('.form-status'),n=0,tok=q.get('t'),ride=kind==='ride';
  function esc(s){return String(s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
  function opt(a){return a.map(function(x){return '<option value="'+x[0]+'">'+x[1]+'</option>'}).join('')}
  var today=new Date().toISOString().slice(0,10);f.check_in.min=today;f.delivery_date.min=today;
  if(bike){for(var dd=1;dd<=14;dd++){var o=document.createElement('option');o.value=dd;o.textContent=dd+(dd===1?' day':' days');if(dd===3)o.selected=true;f.days.appendChild(o)}}
  else if(ride){var all=function(c){return [].slice.call(f.querySelectorAll(c))};
    function tg(){var loc=f.ride_type.value==='local',on=f.ret.checked,lr=f.l_ret.checked,dx=f.dest.value==='other';
      all('.o-air').forEach(function(x){x.hidden=loc});all('.o-loc').forEach(function(x){x.hidden=!loc});
      if(!loc)all('.o-ret').forEach(function(x){x.hidden=!on});else{all('.o-lb').forEach(function(x){x.hidden=!lr});all('.o-dx').forEach(function(x){x.hidden=!dx})}
      f.delivery_date.required=f.arr_time.required=!loc;f.dep_date.required=f.dep_time.required=!loc&&on;
      f.l_date.required=f.l_time.required=loc;f.l_back.required=loc&&lr;f.dest_other.required=loc&&dx}
    [f.ret,f.l_ret,f.dest].forEach(function(x){x.addEventListener('change',tg)});all('[name=ride_type]').forEach(function(x){x.addEventListener('change',tg)});tg();
    f.check_out.addEventListener('change',function(){if(!f.dep_date.value)f.dep_date.value=f.check_out.value});f.dep_date.min=today;f.l_date.min=today;
    f.check_in.addEventListener('change',function(){if(!f.l_date.value)f.l_date.value=f.check_in.value});
    var RF=null,fb=document.getElementById('o-fare'),go=document.getElementById('o-go'),tipf=f.querySelector('.o-tipf');
    function quote(){if(!RF)return null;var loc=f.ride_type.value==='local',n=Math.max(1,parseInt(f.passengers.value,10)||1),veh=null,ret=loc?f.l_ret.checked:f.ret.checked,legs=ret?2:1,c=null,lb='';
      Object.keys(RF.vehicles).some(function(k){var v=RF.vehicles[k];if(v.seats&&n<=v.seats){veh=k;return true}});if(!veh)return null;
      if(!loc){if(f.airport.value!=='dro')return null;var z=RF.airportFare[f.zone.value];if(!z||!z[veh])return null;c=z[veh]*legs;lb='Airport ride, '+(ret?'round trip':'one way')}
      else if(f.dest.value==='town'){if(!RF.townRide)return null;c=RF.townRide*legs;lb='Ride in town, '+(ret?'there and back':'one way')}
      else{var h=RF.dayHours[f.dest.value];if(!h||!RF.hourly[veh])return null;c=Math.round(h*RF.hourly[veh]);lb='Day trip, '+h+' hours'}
      return {c:c,lb:lb+' · '+RF.vehicles[veh].label}}
    function showFare(){var qq=quote();fb.hidden=!qq;tipf.hidden=!qq;if(!qq){go.textContent='Book our ride';return}
      var tp=parseInt(f.tip_pct.value,10)||0,tip=Math.round(qq.c*tp/100);
      fb.innerHTML='<p class="eyebrow" style="margin:0 0 10px">Your fare</p><div><span>'+esc(qq.lb)+'</span><b>$'+(qq.c/100).toFixed(2)+'</b></div>'+(tip?'<div><span>Driver gratuity, '+tp+'%</span><b>$'+(tip/100).toFixed(2)+'</b></div>':'')+'<div class="tot"><span>Total</span><b>$'+((qq.c+tip)/100).toFixed(2)+'</b></div><p class="fine" style="margin:8px 0 0">Our transport partner\'s own rates, with no markup.</p>';
      go.textContent='Book and pay $'+((qq.c+tip)/100).toFixed(2)}
    fetch('/api/gear?ride_fares=1').then(function(r){return r.ok?r.json():null}).then(function(j){RF=j;showFare()}).catch(function(){});
    f.addEventListener('input',showFare);f.addEventListener('change',showFare)}
  else{var two=f.querySelector('.o-two');f.querySelectorAll('[name=trip]').forEach(function(x){x.addEventListener('change',function(){two.hidden=f.trip.value!=='both'})})}
  f.check_in.addEventListener('change',function(){if(!f.delivery_date.value)f.delivery_date.value=f.check_in.value;f.check_out.min=f.check_in.value});
  var LV=[['Beginner','Beginner'],['Intermediate','Intermediate'],['Advanced','Advanced'],['Expert','Expert']];
  var TYPES=[['trail','Mountain bike (trail)'],['emtb','E-mountain bike'],['gravel','Gravel bike'],['road','Road bike'],['town','Town e-bike'],['kids','Kids bike']];
  function row(){n++;var i=n,d=document.createElement('div');d.className='sk';var who=bike?'Rider':'Angler';
    d.innerHTML='<h3>'+who+' '+i+'<button type="button" aria-label="Remove '+who.toLowerCase()+' '+i+'">Remove</button></h3>'+
    '<div class="field w2"><label for="r'+i+'n">Name</label><input id="r'+i+'n" data-k="name" required></div>'+
    '<div class="field"><label for="r'+i+'a">Age</label><input id="r'+i+'a" data-k="age" inputmode="numeric" placeholder="42"></div>'+
    (bike?'<div class="field"><label for="r'+i+'t">Bike</label><select id="r'+i+'t" data-k="type">'+opt(TYPES)+'</select></div>'+
      '<div class="field w2"><label for="r'+i+'h">Height</label><div class="ht"><select id="r'+i+'h" data-ft required aria-label="Feet"><option value="">ft</option>'+[3,4,5,6,7].map(function(v){return '<option value="'+v+'">'+v+' ft</option>'}).join('')+'</select><select data-in aria-label="Inches">'+[0,1,2,3,4,5,6,7,8,9,10,11].map(function(v){return '<option value="'+v+'">'+v+' in</option>'}).join('')+'</select></div></div>'+
      '<div class="field"><label for="r'+i+'i">Inseam (in)</label><input id="r'+i+'i" data-k="inseam" inputmode="decimal" placeholder="32"></div>'+
      '<div class="field"><label for="r'+i+'w">Weight (lb)</label><input id="r'+i+'w" data-k="weight" inputmode="numeric" placeholder="165"></div>'+
      '<div class="field"><label for="r'+i+'l">Riding</label><select id="r'+i+'l" data-k="level">'+opt(LV)+'</select></div>'+
      '<div class="field"><label for="r'+i+'p">Pedals</label><select id="r'+i+'p" data-k="pedals"><option value="flat">Flat</option><option value="clip">Clip-in (bring your shoes)</option></select></div>'+
      '<div class="field chk"><input type="checkbox" id="r'+i+'m" data-k="helmet" checked><label for="r'+i+'m">Helmet</label></div>'
    :'<div class="field"><label for="r'+i+'l">Experience</label><select id="r'+i+'l" data-k="level">'+opt([['First time','First time'],['Some','Some'],['Experienced','Experienced']])+'</select></div>');
    d.querySelector('h3 button').onclick=function(){if(party.children.length>1){d.remove();est()}};party.appendChild(d);est()}
  function est(){if(!bike)return;var el=document.getElementById('g-est'),k=party.children.length,fee=95+Math.max(0,k-4)*20;
    el.innerHTML='<p class="eyebrow" style="margin:0 0 10px">Delivery</p><div><span>Delivery and pickup, up to 4 bikes</span><b>$95</b></div>'+(k>4?'<div><span>'+(k-4)+' more bike'+(k-4===1?'':'s')+' × $20</span><b>$'+((k-4)*20)+'</b></div>':'')+'<div class="tot"><span>Delivery</span><b>$'+fee+'</b></div><p class="fine" style="margin:8px 0 0">Plus the shop\'s own rental prices, with no markup. Casey confirms your bikes and the total.</p>'}
  if(party){for(var k=0;k<Math.min(Math.max(parseInt(q.get('s'),10)||1,1),12);k++)row();
  document.getElementById('g-add').onclick=function(){if(party.children.length<12)row()}}
  if(q.get('n'))f.name.value=q.get('n');if(q.get('e'))f.email.value=q.get('e');
  if(tok){fetch('/api/gear?t='+encodeURIComponent(tok)).then(function(r){return r.ok?r.json():null}).then(function(j){if(!j)return;
    if(j.kind&&j.kind!==kind){location.replace((j.kind==='ski'?'/gear':j.kind==='bike'?'/bikes':j.kind==='ride'?'/airport':'/fishing')+'?t='+encodeURIComponent(tok)+location.hash);return}
    var hid=document.createElement('input');hid.type='hidden';hid.name='t';hid.value=tok;f.appendChild(hid);
    f.name.value=j.name||'';f.email.value=j.email||'';if(j.phone)f.phone.value=j.phone;f.check_in.value=j.check_in||'';f.check_out.value=j.check_out||'';
    if(j.when){f.hidden=true;var eb=document.createElement('p');eb.innerHTML='<b>We have your details.</b> '+esc(j.when)+' <button type="button" class="btn" style="margin-left:10px;height:44px">Change them</button>';eb.style.margin='0 0 8px';f.parentNode.insertBefore(eb,f);eb.querySelector('button').onclick=function(){eb.remove();f.hidden=false}}
    var pl=(j.charges||[]);if(pl.length&&j.status!=='cancelled'){var pw=document.getElementById('pay'),pst=document.getElementById('pay-st');pw.hidden=false;
      document.getElementById('pay-list').innerHTML=pl.map(function(c){return '<div style="display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;padding:14px 0;border-top:1px solid var(--line)"><div><b>'+esc(c.title)+'</b>'+(c.note?'<br><span style="color:var(--muted)">'+esc(c.note)+'</span>':'')+'</div><div style="display:flex;align-items:center;gap:14px"><span style="font-size:18px">$'+(c.cents/100).toFixed(2)+'</span>'+(c.status==='paid'?'<span class="pill">Paid</span>':'<button type="button" class="btn btn-rust" data-pay="'+esc(c.key)+'">Pay</button>')+'</div></div>'}).join('');
      if(q.get('paid'))pst.textContent='Thank you. Your payment is received.';
      if(ride&&pl.some(function(c){return c.status!=='paid'})){var tw=document.createElement('div');tw.className='field';tw.style.margin='14px 0 4px';tw.innerHTML='<label for="tip">Driver gratuity</label><select id="tip"><option value="18" selected>18%</option><option value="20">20%</option><option value="15">15%</option><option value="0">No tip now, I\'ll tip in person</option></select><span class="hint">Goes 100% to your driver.</span>';document.getElementById('pay-list').after(tw)}
      pw.querySelectorAll('[data-pay]').forEach(function(bt){bt.onclick=async function(){bt.disabled=true;pst.className='form-status';pst.textContent='Opening secure checkout…';
        try{var r=await fetch('/api/checkout?t='+encodeURIComponent(tok),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key:bt.dataset.pay,tip_pct:(document.getElementById('tip')||{}).value||0})});var k=await r.json();if(!r.ok||!k.url)throw new Error(k.error||'');location.href=k.url}
        catch(err){pst.textContent=err.message||'Payment could not start. Please try again.';pst.classList.add('err');bt.disabled=false}}});
      if(location.hash==='#pay')pw.scrollIntoView()}
    var cx=document.getElementById('cancel'),parts=cx.querySelectorAll('.g-cx'),cst=document.getElementById('cx-st');
    if(j.status==='cancelled'){f.hidden=true;cx.hidden=false;parts[0].hidden=true;cst.textContent='This order is cancelled. Reply to Casey\'s email if you\'d like to set it back up.';return}
    if(!j.when)return;cx.hidden=false;if(!j.can_cancel){parts[0].hidden=true;cst.textContent='It\'s less than 48 hours away. To cancel or change it, text Casey at 970-779-8992.'}
    if(location.hash==='#cancel')cx.scrollIntoView();
    document.getElementById('cx1').onclick=function(){parts[0].hidden=true;parts[1].hidden=false};
    document.getElementById('cx0').onclick=function(){parts[1].hidden=true;parts[0].hidden=false};
    document.getElementById('cx2').onclick=async function(){var b2=this;b2.disabled=true;cst.className='form-status';cst.textContent='Cancelling…';
      try{var r=await fetch('/api/gear',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:'cancel',t:tok})});var k=await r.json().catch(function(){return{}});if(!r.ok)throw new Error(k.error||'');
        parts[1].hidden=true;f.hidden=true;cst.textContent='Cancelled. A confirmation is on its way to your email.'}
      catch(err){cst.textContent=err.message||'Something went wrong. Please text Casey at 970-779-8992.';cst.classList.add('err');b2.disabled=false}};
  }).catch(function(){})}
  f.addEventListener('submit',async function(e){
    e.preventDefault();st.className='form-status';
    var miss=[].filter.call(f.querySelectorAll('[required]'),function(x){return !x.value.trim()});
    if(ride&&!miss.length){var loc=f.ride_type.value==='local',dd=loc?f.l_date.value:f.delivery_date.value,tt=loc?f.l_time.value:f.arr_time.value;if(dd&&tt&&(new Date(dd+'T'+tt+':00-07:00')-Date.now())<12*36e5){st.textContent='Rides within 12 hours are booked by phone so we can confirm a driver right away. Please call 970-779-8992.';st.className='form-status err';return}}
    if(miss.length){st.textContent=ride?(f.ride_type.value==='local'?'Please fill in your dates, where you\'re staying, and the day and pickup time.':'Please fill in your dates, where you\'re staying, and your arrival day and landing time.'):bike?'Please fill in the highlighted details: your dates, delivery day, where you\'re staying, and a name and height for every rider.':'Please fill in your dates, the fishing day and a name for everyone fishing.';st.classList.add('err');miss[0].focus();return}
    if(!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(f.email.value)){st.textContent='Please check your email address.';st.classList.add('err');f.email.focus();return}
    if(f.check_out.value<=f.check_in.value){st.textContent='Your leaving date needs to be after your arrival.';st.classList.add('err');f.check_out.focus();return}
    var body=Object.fromEntries(new FormData(f));body.kind=kind;['licenses','gear','ret','groceries','l_ret'].forEach(function(x){if(f[x])body[x]=f[x].checked});
    if(party){var list=[].map.call(party.children,function(d){var o={};d.querySelectorAll('[data-k]').forEach(function(x){o[x.dataset.k]=x.type==='checkbox'?x.checked:x.value});var ft=d.querySelector('[data-ft]');if(ft)o.height=ft.value+' ft '+d.querySelector('[data-in]').value+' in';return o});
    if(bike)body.riders=list;else body.anglers=list}
    var btn=f.querySelector('button[type=submit]'),lbl=btn.textContent;btn.disabled=true;btn.textContent='Sending…';
    try{var r=await fetch('/api/gear',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});var k=await r.json().catch(function(){return{}});if(!r.ok)throw new Error(k.error||'');
      if(k.t&&!tok)history.replaceState(null,'','?t='+k.t);
      if(k.pay&&k.t){st.textContent='Opening secure checkout…';var r2=await fetch('/api/checkout?t='+encodeURIComponent(k.t),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key:k.pay.key,tip_pct:f.tip_pct?f.tip_pct.value:0})});var k2=await r2.json().catch(function(){return{}});if(r2.ok&&k2.url){location.href=k2.url;return}}
      var bx=document.getElementById('g-box');bx.classList.add('sent');bx.querySelector('.thanks').focus();window.scrollTo({top:0,behavior:'smooth'});
    }catch(err){st.textContent=(err&&err.message)||'Something went wrong. Please email casey@ophirstays.com and we\'ll take care of it today.';st.classList.add('err');btn.disabled=false;btn.textContent=lbl}
  });
})();
</script>"""
bikes_page = page('Bike Rentals Delivered in Durango · Ophir Stays', 'Mountain, gravel, road and e-bikes fitted to each rider and delivered to where you are staying in Durango and Vallecito.',
                  '/bikes', 'stay', bikes_body, OUT_JS)
airport_page = page('Durango Airport Shuttle and Transfers · Ophir Stays', 'A local driver meets your flight at Durango airport (DRO) and takes you to your rental, Purgatory, Silverton or dinner. Room for skis and car seats.',
                    '/airport', 'stay', airport_body, OUT_JS)
fishing_page = page('Vallecito Lake Fishing Trips · Ophir Stays', 'Guided fishing on Vallecito Lake and fly fishing on local creeks, with the guide, boat and licenses arranged by Ophir Stays.',
                    '/fishing', 'stay', fishing_body, OUT_JS)

# ---------------- DIRECT BOOKING, GROUPS AND SEASONAL GUIDES ----------------
def guest_guide(path, title, desc, eyebrow, h1, pic, body, faq=(), cta=('/stay', 'Plan your stay'), image='/assets/og.jpg', date='December 2026', extra_js='', crumb=('Your Stay', '/stay'), nav='stay', faq_title='Questions guests ask', more=True):
    faq_html = ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in faq)
    graph = [{"@type": "Article", "headline": h1, "datePublished": "2026-12-10", "author": {"@type": "Person", "name": "Casey Roberts", "url": "https://ophirstays.com/about"}, "publisher": {"@type": "Organization", "name": "Ophir Stays"}, "mainEntityOfPage": "https://ophirstays.com" + path},
             {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Ophir Stays", "item": "https://ophirstays.com/"}, {"@type": "ListItem", "position": 2, "name": crumb[0], "item": "https://ophirstays.com" + crumb[1]}, {"@type": "ListItem", "position": 3, "name": h1, "item": "https://ophirstays.com" + path}]}]
    if faq:
        graph.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": _re.sub('<[^>]+>', '', a)}} for q, a in faq]})
    POST_LD[path] = '<script type="application/ld+json">' + _json.dumps({"@context": "https://schema.org", "@graph": graph}) + '</script>'
    body_html = f"""
  <section class="center" style="padding-bottom:40px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">{eyebrow}</p>
      <h1 class="display">{h1}</h1>
      <p class="post-meta">By Casey Roberts · {date}</p>
    </div>
  </section>
  {f'<div class="wrap">{pic}</div>' if pic else ''}
  <section style="padding-top:56px">
    <div class="wrap narrow article">
{body}
      {(f'<h2>{faq_title}</h2><div class="faq">' + faq_html + '</div>') if faq else ''}
      {f'<p style="margin-top:36px"><a class="btn btn-rust" href="{cta[0]}">{cta[1]}</a></p>' if cta else ''}
      {'''<p class="fine" style="margin-top:14px">More: <a href="/book-direct">book direct</a> · <a href="/groups">groups</a> · <a href="/vallecito-lake-cabin-rentals">Vallecito Lake</a> · <a href="/durango-fall-and-spring">fall and spring in Durango</a> · <a href="/durango-spring-mountain-biking">spring riding</a> · <a href="/purgatory-vacation-rentals">Purgatory</a> · <a href="/fishing">fishing trips</a> · <a href="/bikes">bikes delivered</a> · <a href="/airport">airport rides</a></p>''' if more else '<p class="fine" style="margin-top:14px">Related: <a href="/owners">how Ophir manages homes</a> · <a href="/journal/switch-rental-managers-durango">how to switch managers</a> · <a href="/owner-checklist">the statement checklist</a> · <a href="/journal/durango-home-earnings">what Durango homes earn</a></p>'}
    </div>
  </section>
"""
    return page(title, desc, path, nav, body_html, extra_js, image=image)

BOOK_DIRECT_FAQ = [
 ('Is it really cheaper to book direct?', 'Yes. Airbnb and Vrbo charge service fees that end up in what you pay, either added at checkout or built into the nightly price. When you book with us, there is no platform in the middle, so our direct price for the same home and dates is always lower.'),
 ('Is booking direct safe?', 'You pay through a secure Stripe checkout, you get a written confirmation and rental agreement, and you can reach a local by phone or text. Our cancellation terms are on every quote before you pay.'),
 ('What do returning guests get?', 'Another 10% off your stay when you book again with us directly, on top of the direct price. Just reply to any of our emails, or text Casey, with your dates.'),
 ('Can I still plan the trip with you?', 'That is the point. Direct guests get the same trip planning as every Ophir guest: skis fitted at the house, bikes delivered, a fishing guide booked, dinner held for your group.'),
]
book_direct_page = guest_guide('/book-direct', 'Book Direct · Lower Prices on Durango Vacation Homes',
  'Book your Durango vacation home direct: a lower price than Airbnb or Vrbo for the same home and dates, 10% off for returning guests, trips planned by a local.',
  'Book direct', 'Book direct. Pay less. Get more.', photo('hero-fireplace', 'A great room with the fire lit in a Durango home'),
  """<p class="lead">Every Ophir home is on Airbnb and Vrbo, so you can find us there. But when you book with us directly, you pay less and get the same home, the same local, and your whole trip planned.</p>
<h2>Why book direct</h2>
<ul>
<li><b>A lower price, always.</b> No booking-site service fees. Our direct price is lower than Airbnb and Vrbo for the same home and the same dates.</li>
<li><b>10% off when you come back.</b> Returning guests take another 10% off when they book with us directly.</li>
<li><b>Your trip, planned.</b> Skis fitted at the house, bikes delivered, a guide booked, dinner held. One local plans it and one bill covers it.</li>
<li><b>A person, not a platform.</b> Questions go to Casey, a Durango local for 23 years, who answers his own phone.</li>
</ul>
<h2>How to book</h2>
<p>Text Casey at <a href="sms:+19707798992">970-779-8992</a> or email <a href="mailto:casey@ophirstays.com">casey@ophirstays.com</a> with your dates and your group. You'll get a quote and a secure link to pay, usually within a few hours. Our first homes open for booking this winter, and online direct booking follows.</p>
<p>Traveling with a big group? See <a href="/groups">group trips</a>.</p>""", BOOK_DIRECT_FAQ, cta=('sms:+19707798992', 'Text Casey your dates'))

GROUPS_FAQ = [
 ('How big a group can you host?', 'We match your group to a home with enough beds, or put you in two or three homes close together and plan the trip as one.'),
 ('Can you plan the whole trip?', 'Yes. Ski or bike rentals for everyone, guides, rafting, a private chef or a dinner reservation for the whole group, and transportation. You get one plan and one bill.'),
 ('Do you host events or parties?', 'We host family gatherings, small rehearsal dinners and team dinners at the home. We do not host parties or large events, and every home has quiet hours.'),
]
groups_body = """<p class="lead">Family reunions, cycling clubs, ski weeks with three families, a small wedding weekend, a team retreat. Tell us your group and we'll put you in the right home, or homes close together, and plan the whole trip.</p>
<h2>Who we plan for</h2>
<ul>
<li><b>Family reunions</b> with room for the cousins, a big table and a day planned for every age.</li>
<li><b>Cycling and ski clubs</b> with gear space, routes and shuttles. See <a href="/basecamp">Ophir Basecamp</a>.</li>
<li><b>Wedding weekends</b> for the families and the wedding party, close to the venue.</li>
<li><b>Company retreats</b> with a place to work in the morning and something worth doing in the afternoon.</li>
</ul>
<h2>Tell us about your group</h2>
<p>Casey replies within a day with homes that fit and a first plan.</p>
</div></section>
<section style="padding-top:0"><div class="wrap narrow" id="bc-box">
<form class="form" id="bc-form" novalidate>
  <div class="field"><label for="g-name">Your name</label><input id="g-name" name="name" autocomplete="name" required></div>
  <div class="field"><label for="g-email">Email</label><input id="g-email" name="email" type="email" autocomplete="email" required></div>
  <div class="field"><label for="g-phone">Mobile</label><input id="g-phone" name="phone" type="tel" autocomplete="tel"></div>
  <div class="field"><label for="g-type">Your group</label><select id="g-type" name="trip_type"><option value="reunion">Family reunion</option><option value="friends">Friends trip</option><option value="team">Team or club</option><option value="wedding">Wedding weekend</option><option value="retreat">Company retreat</option><option value="other">Something else</option></select></div>
  <div class="field"><label for="g-size">How many people</label><input id="g-size" name="group_size" inputmode="numeric" placeholder="16"></div>
  <div class="field"><label for="g-dates">When</label><input id="g-dates" name="dates" placeholder="June 12 to 16, or flexible in September" required></div>
  <div class="field full"><label for="g-notes">What you have in mind</label><textarea id="g-notes" name="notes" placeholder="Bedrooms you need, ages, a rehearsal dinner, a day on the river"></textarea></div>
  <div class="hp" aria-hidden="true"><input name="website" tabindex="-1" autocomplete="off"></div>
  <div class="field full"><button class="btn btn-rust" type="submit">Send our group</button><p class="form-status" role="status" aria-live="polite"></p></div>
</form>
<div class="thanks" tabindex="-1"><h3>Thank you.</h3><p style="color:var(--muted);margin-top:8px">Your group is with Casey. Expect homes and a first plan within a day.</p></div>
</div></section>
<section style="padding-top:0"><div class="wrap narrow article">"""
groups_page = guest_guide('/groups', 'Durango Group Vacation Rentals · Reunions, Clubs and Retreats · Ophir Stays',
  'Durango vacation homes for groups: family reunions, cycling and ski clubs, wedding weekends and company retreats, with the whole trip planned by a local.',
  'Groups', 'Bring everyone. We plan the trip.', lib('ridge-top-four', 'Four riders on a ridge above Durango'),
  groups_body, GROUPS_FAQ, cta=None, extra_js=BASECAMP_JS)

WEDDING_FAQ = [
 ('Can we hold the ceremony or reception at the home?', 'No. Ophir homes are for staying, not for the ceremony or reception. Parties and large events are not allowed, and every home has quiet hours. A rehearsal dinner or brunch at the house, within the home\'s guest limit, is fine.'),
 ('Can you house our guests too?', 'We put the wedding party and the families in one home or several close together. For a larger guest list, we point guests to hotels and other homes and still help them plan their weekend.'),
 ('Do you work with our planner and venue?', 'Yes. We work around your planner\'s timeline and the venue\'s schedule, so the drivers, getting-ready morning and dinners line up with the day.'),
 ('How is it billed?', 'Homes are booked at their nightly rate. Chefs, drivers, hair and makeup and other partners are billed at their own rates, with no markup, on one bill.'),
]
WEDDING_FORM = groups_body[groups_body.index('<h2>Tell us about your group</h2>'):].replace('<h2>Tell us about your group</h2>', '<h2>Tell us about your wedding</h2>').replace('<option value="wedding">', '<option value="wedding" selected>').replace('Send our group', 'Send our wedding weekend').replace('Your group is with Casey. Expect homes and a first plan within a day.', 'Your wedding weekend is with Casey. Expect homes and a first plan within a day.').replace('Bedrooms you need, ages, a rehearsal dinner, a day on the river', 'Venue, wedding date, rooms for the wedding party, a rehearsal dinner')
wedding_body = """<p class="lead">Your venue has the day. We look after the rest of the weekend: the homes, the getting-ready morning, the rehearsal dinner, the drivers and the brunch after.</p>
<h2>What we arrange</h2>
<ul>
<li><b>Homes near your venue</b> for the wedding party and both families, in one home or several close together.</li>
<li><b>Getting ready at the house.</b> Hair and makeup brought to you, coffee and breakfast laid out, and room for the photographer.</li>
<li><b>A rehearsal dinner at the home</b> with a private chef, within the home\'s guest limit.</li>
<li><b>Drivers.</b> Airport pickups, rides to the venue and back, and a late ride home.</li>
<li><b>Welcome bags</b> with local coffee and a weekend guide, and groceries stocked before you arrive.</li>
<li><b>The morning after.</b> Brunch at the house, then a ride, a river float, the train or a slow day.</li>
</ul>
<p>Ophir homes are for staying, not for the ceremony or reception. Parties and large events aren\'t allowed, and every home has quiet hours.</p>
""" + WEDDING_FORM
weddings_page = guest_guide('/weddings', 'Durango Wedding Weekend Rentals · Homes for the Wedding Party · Ophir Stays',
  'Durango vacation homes for the wedding party and families, with the weekend arranged: getting ready at the house, a private chef rehearsal dinner, drivers and brunch.',
  'Gather here', 'Wedding weekends in Durango.', lib('needles-alpenglow-purgatory', 'Alpenglow on the Needle Mountains above Purgatory'),
  wedding_body, WEDDING_FAQ, cta=None, extra_js=BASECAMP_JS)

VALLECITO_FAQ = [
 ('How far is Vallecito Lake from Durango?', 'About 25 to 30 miles northeast of downtown, roughly 45 minutes to an hour by car through Bayfield or up Florida Road.'),
 ('What fish are in Vallecito Lake?', 'Northern pike, including trophy fish, plus rainbow and brown trout, kokanee salmon, walleye and smallmouth bass. The creeks that feed the lake hold trout for fly fishing.'),
 ('When is the best time to visit Vallecito?', 'Summer for the lake, boats and families. September and early October for fall color, quieter trails and the kokanee run. Spring for pike as the ice comes off.'),
 ('Can you set up a fishing trip?', 'Yes. We book a guide for the lake or a creek, reserve a boat at the marina, buy your Colorado fishing licenses ahead of time and leave rods on the porch. <a href="/fishing">Plan a fishing trip</a>.'),
]
HW_FAQ = [
 ('How much does home watch cost in Durango?', 'Ophir Residence Watch is $395 a month for a weekly visit inside and out, a same-day photo report, and vendors scheduled and checked. Residence, at $895 a month, adds arrival prep and home closure for every stay, a clean after every stay and a local host while you are here. Summer Watch, a visit every other week from May through October, is $295 a month. Those are founding prices for the first ten homes; after that Watch is $495 and Residence $995. Prices are for homes up to 6,000 sq ft, and larger homes are quoted. Vendor work is billed at the vendor\'s own invoice, with no markup and no holiday surcharges.'),
 ('How often should a vacant mountain home be checked?', 'Weekly is the common standard, with extra visits after big storms and hard freezes. Some insurance policies name a frequency for vacant homes, so it is worth asking your insurer what yours requires.'),
 ('Do you serve the Glacier Club, Edgemont, Sky Ridge and Dalton Ranch?', 'Yes, and every other neighborhood within about 45 minutes of Durango or Purgatory, including Falls Creek, Rockridge, the Animas Valley, Durango Mountain and Vallecito Lake.'),
 ('Is home watch the same as rental management?', 'No. Nothing is listed or rented. It is care for a home you keep for yourself, and help with your stays when you come.'),
 ('Who goes into my home?', 'Ophir, and only Ophir. Vendors are let in and out by us and never get door codes.'),
]
home_watch_page = guest_guide('/durango-home-watch', 'Durango Home Watch for Second Homes · Ophir Residence',
  'Home watch in Durango: a weekly check of your second home, a same-day photo report, vendors handled, and the house ready when you arrive. From $395 a month.',
  'Home watch', 'Durango home watch, for the homes people keep for themselves', lib('needles-alpenglow-purgatory', 'The Needle Mountains at sunset above Purgatory'),
  """<p class="lead">A mountain house doesn\'t sit still while you\'re away. Ophir Residence sends someone local through your Durango home every week, inside and out, and sends you photos the same day. When you\'re coming back, the heat is on and the house is ready.</p>
<h2>What a weekly visit covers</h2>
<ul><li>Heat and the thermostat reading, photographed and dated</li><li>Water: under sinks, around the water heater, and any sign of a leak</li><li>Doors, windows and locks</li><li>Appliances, the hot tub, and the roof line and driveway from the ground</li><li>Mail and deliveries, and anything that looks different from last week</li></ul>
<p>You get a short report with photos the same day (<a href="/assets/docs/ophir-residence-sample-weekly-report.pdf">see a sample</a>). If something needs attention, you hear from us with what we suggest and the cost before any work starts. Snow removal, hot tub service and repairs are scheduled, let in and checked by us.</p>
<h2>And when you\'re here</h2>
<p>Members have a private page for their home. Add your dates and anything you\'d like, and it\'s done before you land: a driver at the Durango airport, the fridge stocked, skis fitted at the house, a private chef for a night in. After you leave, the home gets a full professional clean.</p>
<h2>Two memberships</h2>
<p><b>Watch, $395 a month:</b> the weekly visit, same-day photo report, storm checks, a local key holder, and vendors handled. <b>Residence, $895 a month:</b> everything in Watch, plus the home ready for every arrival and closed up after you leave, a clean after every stay, and a local to text for your whole visit. Those are founding prices: the first ten homes keep them for as long as they stay. No holiday surcharges, no hourly concierge fees. <a href="/residence">See Ophir Residence</a>.</p>
<h2>Where we work</h2>
<p>The Glacier Club, Edgemont, Sky Ridge, Dalton Ranch, Falls Creek, Rockridge, the Animas Valley, Durango Mountain and Purgatory, Vallecito Lake, and anywhere within about 45 minutes of Durango.</p>
<p>Home watch by area: <a href="/home-watch/purgatory">Purgatory and Durango Mountain</a> · <a href="/home-watch/glacier-club">the Glacier Club</a> · <a href="/home-watch/vallecito-lake">Vallecito Lake</a> · <a href="/home-watch/animas-valley">the Animas Valley, Edgemont and Dalton Ranch</a>.</p>
<h2>Choosing a home watch company in Durango</h2>
<p>Ask who walks your home and whether it's the same person each week, whether you get dated photos every visit, what happens after a storm or a freeze, and who holds your door code. At Ophir, the answers are: one local who knows the house, photos the same day, an extra visit after every big storm, and only Ophir. <a href="/journal/durango-home-watch-cost">What home watch costs, and what it should include</a>.</p>""",
  faq=HW_FAQ, cta=('/residence#ask', 'Ask about Residence'), crumb=('Residence', '/residence'), nav='residence', faq_title='Questions owners ask', more=False)

vallecito_page = guest_guide('/vallecito-lake-cabin-rentals', 'Vallecito Lake Cabin Rentals: Where to Stay and What to Do · Ophir Stays',
  'Vallecito Lake cabin rentals near Durango and Bayfield, Colorado: where to stay, the fishing, the Weminuche trailheads, and a trip planned by a local.',
  'Vallecito Lake', 'Vallecito Lake cabin rentals: where to stay, and what to do', lib('lake-campfire', 'A campfire beside a mountain lake at dusk'),
  """<p class="lead">Vallecito is the mountain lake most visitors to Durango never find. A reservoir ringed by ponderosa and aspen at the edge of the Weminuche Wilderness, about 45 minutes from town, with creekside cabins, a marina, and some of the best lake fishing in Colorado.</p>
<h2>Why stay at Vallecito</h2>
<ul>
<li><b>The fishing.</b> Trophy northern pike, big rainbow and brown trout, and kokanee. Fly fish the creek out the back door, or take a guide's boat onto the lake.</li>
<li><b>The Weminuche at your door.</b> The Vallecito Creek and Pine River trailheads lead into Colorado's largest wilderness.</li>
<li><b>A real lake week.</b> Pontoon days, paddleboards, kids on the dock, a fish fry on the deck.</li>
<li><b>Quiet.</b> No traffic, no crowds, dark skies. Durango is close enough for a dinner downtown.</li>
</ul>
<h2>Where to stay</h2>
<p>Most of the cabins sit along the creeks at the north end of the valley or on the hillsides above the lake. For a group, look for a home with a garage or covered porch for gear, a deck with a grill, and room to park a boat trailer. Our Vallecito homes are planned around the water: rods and waders waiting, licenses handled, the boat reserved.</p>
<h2>A week, planned</h2>
<p>Here's how a summer week at a Vallecito cabin looks with us: a guided pike trip at sunrise, a casting lesson for the kids on the creek, a pontoon afternoon, a hike up the Vallecito Creek Trail, and dinner held at the lake. When afternoon storms roll in, we move the boat to the morning. <a href="/emails/vallecito">See it on a guest's phone</a>.</p>
<h2>When to come</h2>
<p><b>June to August</b> for the lake and families. <b>September and early October</b> for gold aspens, cool days and the kokanee run, with far fewer people. <b>May</b> for pike as the water warms. Most cabins close or slow down in winter, when the lake freezes and the roads take a four-wheel drive.</p>""",
  VALLECITO_FAQ, cta=('/fishing', 'Plan a fishing trip'), image='/assets/photos/library/lake-campfire.jpg')

SEASON_FAQ = [
 ('When do the aspens turn around Durango?', 'Usually from the last week of September into the first week of October, starting high on the passes and working down the valleys. Coal Bank and Molas passes, Kennebec Pass and the road to Vallecito are the classic drives.'),
 ('Is spring a good time to visit Durango?', 'Late April through early June is the best-kept secret. The low trails dry out first for riding, the Animas runs big for rafting in late May and June, and the town is quiet before summer.'),
 ('Are vacation rentals cheaper in fall and spring?', 'Usually, yes. Nightly rates and minimum stays drop outside ski season and July, and the best homes are easier to get.'),
]
SPRING_FAQ = [
 ('Can you mountain bike in Durango in April?', 'Yes. The in-town trails in Horse Gulch, along Raider Ridge and in Overend Mountain Park dry out while the high country is still under snow. After a storm they can be muddy for a day or two, so check the Durango Trails conditions report before you ride.'),
 ('Which Durango trails are closed in spring?', 'From December 1, some areas close to protect wintering deer and elk: the upper loops of Animas City Mountain, the upper Twin Buttes trails, the Grandview trails reached from Sale Barn and Three Springs, and the Durango Mesa Park downhill trails. They reopen by May 1, and some years April 15. The closures are marked with signs and gates.'),
 ('When do the high-country trails open?', 'Usually not until July. The rides above 10,000 feet off Coal Bank and Molas passes hold snow well into early summer.'),
 ('Do you plan the rides for us?', 'Yes. Tell us your group\'s riding level and we plan a ride for each day around that morning\'s trail conditions, and deliver fitted bikes to the house.'),
]
_sp = lambda *slugs: f'<div class="pgrid {"pgrid-1" if len(slugs) == 1 else "pgrid-2"}" style="margin:8px 0 28px">' + ''.join(ptile(RBY[x]) for x in slugs) + '</div>'
spring_page = guest_guide('/durango-spring-mountain-biking', 'Mountain Biking in Durango in Spring: April and May Trails · Ophir Stays',
  'Where to mountain bike in Durango in April and May: trails that dry out first, wildlife closures and when they lift, and mud etiquette.',
  'Spring riding', 'Mountain biking in Durango in April and May.', photo('basecamp-town', 'Riding singletrack above town in Durango'),
  f"""<p class="lead">While the San Juans are still under snow, Durango's in-town trails are dry, warm and quiet. Spring is one of the best times to ride here, and one of the easiest times to find a house.</p>
<h2>April: ride in town</h2>
<p>Horse Gulch, Raider Ridge and Overend Mountain Park sit low and catch the sun, so they dry out first. All of them start within ten minutes of Main Avenue.</p>
{_sp('meadow-loop', 'telegraph-sidewinder', 'raider-ridge', 'star-wars-8-bells', 'star-wars-spirit')}
<h2>May: the wildlife closures lift</h2>
<p>Every winter, Animas City Mountain, the upper Twin Buttes trails, the Grandview trails and the Durango Mesa Park downhill trails close to protect wintering deer and elk. They reopen by May 1, and some years on April 15. Once they do, these rides open up.</p>
{_sp('animas-mountain-loop', 'twin-buttes-loop', 'sale-barn-skull-rock', 'carbon-junction-skull-rock')}
<h2>Late May: the first ride up high</h2>
<p>Log Chutes, up Junction Creek Road, sits around 7,500 to 8,000 feet and holds snow longer. It is usually riding well by late May.</p>
{_sp('log-chutes')}
<h2>Mud: ride dry trails</h2>
<p>A spring storm can make the in-town trails sticky for a day or two. Riding them wet ruts the tread and widens the trail. Check the Durango Trails conditions report before you go. If you hit a short muddy stretch, ride straight through it rather than around it.</p>
<h2>How we plan your spring trip</h2>
<p>Tell us who is riding and how hard they like it. We plan a ride for each day around that morning's trail conditions, deliver fitted bikes to the house, and move the plan if a storm comes through.</p>""",
  faq=SPRING_FAQ, cta=('/bikes', 'Send your riders\' sizes'))
MONTHS_FAQ = [
 ('Which months are slow in Durango?', 'Late April, May and November. The ski season is ending or not yet open, the high country is still muddy or snowy, and summer has not started. Every manager in town sees it. The difference is whether someone is working to fill those weeks.'),
 ('How does Ophir fill the slow months?', 'With reasons to come that most managers do not sell: spring mountain bike trips on the in-town trails with routes planned for every day, fall-color trips in September and October, guided fishing on Vallecito and the San Juan, groups and retreats that want a whole house midweek, longer stays at a lower nightly rate, and offers to past guests who booked with us directly.'),
 ('Will my calendar really be fuller than with my current manager?', 'We will show you. Each month you get a short report comparing your nights booked and income with the same month last year, from your old statements. If we are not doing better, you will see it first, and you can leave with 30 days\' notice.'),
 ('Do you change prices by season?', 'Yes, every night. Prices follow demand, local events and what similar homes nearby charge, so peak weeks earn more and slow weeks still book.'),
]
MONTH_ROWS = [
 ('December', 'Ski season opens, holiday weeks, the Polar Express train', 'Holiday weeks book first. We price them high, set minimum stays, and fill the quiet nights before Christmas with ski packages.'),
 ('January', 'Powder days, quieter slopes, lower lift lines', 'Ski concierge with gear fitted at the house, and midweek stays for families and remote workers.'),
 ('February', 'Snowdown, Presidents\' Day weekend, peak ski season', 'Event weekends priced to demand, and groups booked for Snowdown.'),
 ('March', 'Spring break, the deepest snowpack of the year', 'One of the strongest months. Week-long family stays, ski concierge, airport rides.'),
 ('April', 'Spring skiing ends, the in-town trails dry out', 'Mountain bike trips. Durango\'s in-town trails are rideable while the high country is still snowed in. We plan the routes day by day and deliver the bikes.'),
 ('May', 'Iron Horse Bicycle Classic, the best riding of spring', 'Iron Horse weekend books early. The rest of the month: mountain bike trips on the in-town trails with routes planned for every day, and fishing as the lakes open.'),
 ('June', 'Summer starts: rafting, the narrow-gauge train, high trails open', 'Strong demand. Rafting, the train and guided fishing booked for every guest who wants them.'),
 ('July', 'Peak summer, Fourth of July, Music in the Mountains', 'The busiest month. Prices follow demand, and minimum stays protect the best weeks.'),
 ('August', 'Late summer, the high country at its best', 'Still strong. Families before school starts, and hikers and riders for the high trails.'),
 ('September', 'Fall colors start up high, quiet trails, warm days', 'An underrated month. Fall-color rides and drives, fly fishing, and couples and groups after the summer crowds.'),
 ('October', 'Peak fall colors, hunting season, the Cowboy Poetry Gathering', 'Fall colors are the draw. We plan aspen drives and rides around the week\'s best color, book whole houses for hunting groups, and set up fall fishing trips.'),
 ('November', 'Mud season, then Thanksgiving and the ski season opening', 'The hardest month. Thanksgiving week, early skiing, and direct-booking offers to past guests.'),
]
_mr = ''.join(f'<tr><th scope="row">{m}</th><td>{w}</td><td>{h}</td></tr>' for m, w, h in MONTH_ROWS)
months_page = guest_guide('/durango-by-month', 'Durango by Month: When Guests Come, Season by Season',
  'Durango vacation rental demand month by month, ski season to fall color, and how we fill the slow weeks with fishing, biking, groups and direct bookings.',
  'For owners', 'Durango, month by month.', photo('basecamp-ski', 'Skiing through the aspens at Purgatory above Durango'),
  f"""<p class="lead">There is a reason to come to Durango almost every month of the year. Most managers sell the ski weeks and the summer, and let the rest sit empty. Here is when guests come, and what we do to fill each month.</p>
<div style="overflow-x:auto"><table class="mtable"><thead><tr><th scope="col">Month</th><th scope="col">Why guests come</th><th scope="col">How we fill it</th></tr></thead><tbody>{_mr}</tbody></table></div>
<h2>The slow months, honestly</h2>
<p>Late April, May and November are slow for everyone in Durango. The lifts are closed or not yet open, and the high country is still snowed in. We do not pretend otherwise. We fill those weeks with what is good in town right then. In April and May that is mountain biking: Durango's <a href="/durango-spring-mountain-biking">in-town trails</a> dry out weeks before the high country, and we plan every guest's routes day by day and deliver the bikes. Add guided fishing as the lakes open, groups and retreats that want a whole house midweek, longer stays at a lower nightly rate, and offers to guests who have stayed with us before.</p>
<h2>How you will know it is working</h2>
<p>Every month you get a short report: nights booked, average nightly rate and income, next to the same month last year from your old manager's statements. If we are not beating it, you will see that first.</p>""",
  faq=MONTHS_FAQ, cta=('/owners#estimate', 'Get a free earnings estimate'), crumb=('For Owners', '/owners'), nav='owners', faq_title='Questions owners ask', more=False,
  extra_js='<style>.mtable{width:100%;border-collapse:collapse;font-size:15px;margin:18px 0 8px}.mtable th,.mtable td{text-align:left;vertical-align:top;padding:12px 10px;border-bottom:1px solid var(--line)}.mtable thead th{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);font-weight:500}.mtable tbody th{font-weight:500;white-space:nowrap}@media(max-width:640px){.mtable thead{display:none}.mtable tr{display:block;padding:12px 0;border-bottom:1px solid var(--line)}.mtable th,.mtable td{display:block;border:0;padding:3px 0}.mtable tbody th{font-size:17px}.mtable td:last-child{color:var(--muted)}}</style>')
season_page = guest_guide('/durango-fall-and-spring', 'Durango in Fall and Spring: The Best Time to Visit · Ophir Stays',
  'Why fall and spring are Durango’s best seasons: gold aspens, empty trails, the kokanee run, spring riding and big-water rafting, at lower rates.',
  'Fall and spring', 'Durango in fall and spring: the best time to come', photo('journal-3', 'Gold aspens below Mount Sneffels'),
  """<p class="lead">Ask a local when Durango is at its best and most will say September. Or May. The weeks between ski season and summer are quieter, cheaper, and often the best weather of the year to be outside.</p>
<h2>Fall: late September to October</h2>
<ul>
<li><b>Aspens.</b> The high country turns gold in the last week of September and the first week of October. Drive Coal Bank and Molas passes, or ride under the aspens on the Colorado Trail.</li>
<li><b>Riding.</b> Cool mornings, dry trails and no one on them. Hermosa Creek and the high-country rides are at their best. <a href="/trails">See the routes</a>.</li>
<li><b>Fishing.</b> Kokanee run up the creeks at <a href="/vallecito-lake-cabin-rentals">Vallecito</a>, and big brown trout follow them.</li>
<li><b>Hot springs and patios.</b> Warm afternoons downtown, cold nights for the hot tub.</li>
</ul>
<h2>Spring: late April to early June</h2>
<ul>
<li><b>Riding comes back first here.</b> Horse Gulch and the lower trails dry out early while the mountains are still white.</li>
<li><b>Big water.</b> The Animas runs high for rafting from late May into June.</li>
<li><b>Spring skiing, then summer.</b> Purgatory's last weeks in March and April, and the first warm days in town.</li>
<li><b>Pike season.</b> As the ice goes off Vallecito, the pike move shallow.</li>
</ul>
<h2>Why it's the smart time to book</h2>
<p>Rates and minimum stays come down, the best homes are open, and the restaurants have tables. We plan shoulder-season trips around the weather: a ride in the morning, the hot springs when it rains, a dinner held downtown. <a href="/book-direct">Book direct</a> for the lowest price, or <a href="/stay">see how we plan a stay</a>.</p>""",
  SEASON_FAQ, cta=('/book-direct', 'Book direct'), image='/assets/photos/journal-3.jpg')

os.makedirs('areas', exist_ok=True)
# ---------------- HOME WATCH: AREA PAGES + COST GUIDE ----------------
os.makedirs('home-watch', exist_ok=True)
HW_PRICE_P = '<p><b>Watch, $395 a month:</b> a weekly visit inside and out, a same-day photo report, storm checks, a local key holder and vendors handled. <b>Residence, $895 a month:</b> everything in Watch, plus the home ready for every arrival, closed up after you leave and cleaned after every stay. Founding prices for the first ten homes. <a href="/residence">See Ophir Residence</a>.</p>'
HW_AREAS = [
 dict(slug='purgatory', name='Purgatory and Durango Mountain', short='Purgatory', label='Purgatory', h1='Purgatory home watch, for second homes at Durango Mountain',
  title='Purgatory Home Watch: Second Homes at Durango Mountain · Ophir',
  desc='Purgatory home watch for Durango Mountain second homes: weekly checks, visits after big snow, roof and vent checks, plowing handled. From $395 a month.',
  pic=('purg-storm-over-valley','A storm moving over the valley below Purgatory'),
  body="""<p class="lead">At 8,800 feet, a Purgatory home sees more snow and colder nights than anywhere else we work. Ophir Residence checks it every week and again after every big storm, so you hear about a problem the day it starts.</p>
<h2>What we watch for at Purgatory</h2>
<ul><li><b>Snow load and ice dams.</b> Roof lines, decks and eaves checked from the ground after every storm, with shoveling or roof clearing arranged before it becomes a leak.</li>
<li><b>Buried vents and meters.</b> Furnace, boiler and dryer vents, gas meters and fire exits kept clear of drifts.</li>
<li><b>Heat and frozen pipes.</b> Thermostat and boiler readings photographed every visit, and an extra check after a hard freeze or a power outage.</li>
<li><b>Plowing and access.</b> Your plow contractor or HOA service confirmed after each storm, so the driveway is open when you arrive.</li>
<li><b>Hot tubs.</b> Water, cover and heater checked weekly. A frozen hot tub is one of the most expensive surprises in the mountains.</li></ul>
<h2>Where we work up here</h2>
<p>Cascade Village, Tamarron, Needles Country Square, Durango Mountain Resort and the homes along Highway 550 from Hermosa to Coal Bank.</p>"""),
 dict(slug='glacier-club', name='The Glacier Club', short='the Glacier Club', label='the Glacier Club', h1='Glacier Club home watch',
  title='Glacier Club Home Watch for Durango Second Homes · Ophir',
  desc='Home watch for Glacier Club homes in Durango: weekly inside-and-out checks, systems and generators checked, same-day photo reports, vendors met at the gate.',
  pic=('casey-sunset-ridge','A rider looking over forested ridges near Durango at sunset'),
  body="""<p class="lead">Glacier Club homes are large, well built and often empty for months between golf and ski seasons. Ophir Residence keeps one local walking each home every week, checking the systems a big house depends on.</p>
<h2>What we watch for at the Glacier Club</h2>
<ul><li><b>Systems.</b> Boilers and radiant heat, water heaters, water softeners, sump pumps and backup generators, with readings photographed every visit.</li>
<li><b>Water.</b> Every bathroom, the kitchen, the laundry and the mechanical room checked for leaks. In a large home, a slow drip in an unused wing can run for weeks.</li>
<li><b>Security and the gate.</b> Doors, windows and alarms checked. Vendors are met at the house and never given codes.</li>
<li><b>Seasonal changeovers.</b> Irrigation, outdoor furniture, hot tubs and fireplaces opened and closed with the seasons.</li></ul>
<h2>When you're here</h2>
<p>Members add their dates to a private page, and the home is ready when they land: heat on, fridge stocked, clubs or skis waiting, and a driver at the airport. <a href="/concierge">See what we arrange</a>.</p>"""),
 dict(slug='vallecito-lake', name='Vallecito Lake', short='Vallecito Lake', label='Vallecito Lake', h1='Vallecito Lake home watch, for cabins and second homes',
  title='Vallecito Lake Home Watch for Cabins and Second Homes · Ophir',
  desc='Home watch for Vallecito Lake cabins: weekly checks, power-outage and freeze visits, wells, propane and wildlife damage watched, photo reports the same day.',
  pic=('lake-campfire','A campfire beside a mountain lake at dusk'),
  body="""<p class="lead">Vallecito cabins sit 45 minutes from Durango, at the end of long power lines and private roads. That distance is why they need a weekly visit more than most. Ophir Residence checks your cabin every week, with an extra trip after outages and hard freezes.</p>
<h2>What we watch for at Vallecito</h2>
<ul><li><b>Power outages and freezes.</b> When the power goes out in winter, we check the heat and the pipes as soon as the roads are open.</li>
<li><b>Wells, pumps and propane.</b> Pressure tanks, well pumps and propane levels checked, with deliveries scheduled before you run low.</li>
<li><b>Wildlife.</b> Bears, mice and woodpeckers. Doors, crawlspaces and trash enclosures checked, and any damage photographed and fixed.</li>
<li><b>Docks, boats and creeks.</b> Docks, boat lifts and creekside banks checked after spring runoff and big storms.</li>
<li><b>Roads and access.</b> Private road plowing confirmed after each storm.</li></ul>
<h2>Local help</h2>
<p>We use local tradespeople at the lake whenever we can, so a repair at Vallecito doesn't wait for a crew from town.</p>"""),
 dict(slug='animas-valley', name='the Animas Valley, Edgemont and Dalton Ranch', short='the Animas Valley', label='the Animas Valley', h1='Animas Valley home watch: Edgemont, Dalton Ranch and Falls Creek',
  title='Animas Valley Home Watch: Edgemont, Dalton Ranch · Ophir',
  desc='Home watch in the Animas Valley north of Durango: Edgemont, Dalton Ranch, Falls Creek and Rockridge. Weekly checks, same-day photos and vendors handled.',
  pic=('needles-alpenglow-purgatory','Alpenglow on the peaks above the Animas Valley'),
  body="""<p class="lead">The Animas Valley is where many Durango second homes sit: Edgemont, Dalton Ranch, Falls Creek, Rockridge and the ranch properties along County Road 250. Ophir Residence checks your home every week and sends photos the same day.</p>
<h2>What we watch for in the valley</h2>
<ul><li><b>Heat and water.</b> Thermostats, boilers and water heaters photographed every visit, and every sink, toilet and appliance line checked for leaks.</li>
<li><b>Wells and septic.</b> On properties outside town service, pressure tanks, pumps and any alarm panels checked weekly.</li>
<li><b>Irrigation and the yard.</b> Sprinklers started and blown out on schedule, and wind or snow damage to trees and fences photographed.</li>
<li><b>Wildfire season.</b> Fire-season checks on defensible space and gutters, with mitigation work arranged before summer.</li>
<li><b>Deliveries.</b> Packages brought in from the porch and set safely inside, unopened.</li></ul>
<h2>Close to town</h2>
<p>Most valley homes are 10 to 20 minutes from downtown Durango, so we can be at your door the same day something comes up."""),
]
for a in HW_AREAS:
    others = ' · '.join(f'<a href="/home-watch/{b["slug"]}">{b["label"]}</a>' for b in HW_AREAS if b is not a)
    faq = [
      (f'How much does home watch cost at {a["short"]}?', 'Ophir Residence Watch is $395 a month for a weekly visit inside and out and a same-day photo report. Residence, at $895 a month, adds arrival prep, closing the home after each stay and a clean after every visit. Those are founding prices for the first ten homes, for homes up to 6,000 sq ft.'),
      ('How often do you check the home?', 'Every week, plus extra visits after big storms, hard freezes and power outages. Some insurance policies name a frequency for vacant homes, so check what yours requires.'),
      ('Who goes into my home?', 'Ophir, and only Ophir. Vendors are let in and out by us and never get door codes.'),
    ]
    body = a['body'] + '\n<h2>Two memberships</h2>\n' + HW_PRICE_P + ('<p class="fine">Vallecito Lake homes are about 45 minutes from town, so memberships here are quoted for the drive.</p>' if a['slug'] == 'vallecito-lake' else '') + f'\n<p class="fine">Home watch elsewhere around Durango: {others} · <a href="/durango-home-watch">all of Durango</a> · <a href="/journal/durango-home-watch-cost">what home watch costs</a></p>'
    html = guest_guide(f'/home-watch/{a["slug"]}', a['title'], a['desc'], 'Home watch', a['h1'],
      lib(*a['pic']), body, faq=faq, cta=('/residence#ask', 'Ask about your home'), crumb=('Home watch', '/durango-home-watch'), nav='residence', faq_title='Questions owners ask', more=False)
    open(f'home-watch/{a["slug"]}.html', 'w').write(html)

HWCOST_FAQ = [
 ('How much does home watch cost in Durango?', 'Most weekly home watch in mountain towns runs a few hundred dollars a month, depending on the size of the home, how often it is checked and what is included. Ophir Residence Watch is $395 a month for a weekly visit inside and out with a same-day photo report, at founding prices.'),
 ('Is a weekly or every-other-week check enough?', 'Weekly is the common standard for a mountain home in winter, with extra visits after storms and freezes. Some insurance policies set a minimum for vacant homes, so ask your insurer.'),
 ('What is not included in home watch?', 'The work itself. Snow removal, hot tub service, cleaning and repairs are billed separately. Ophir bills vendor work at the vendor\'s own invoice, with no markup, and never orders anything above the limit you set.'),
]
hw_cost = guest_guide('/journal/durango-home-watch-cost', 'What Home Watch Costs in Durango, and What It Should Include',
  'What home watch costs in Durango, what a weekly visit should include, what is billed separately, and the questions to ask before you hire someone.',
  'Owner notes', 'What home watch costs in Durango, and what it should include', lib('purg-storm-over-valley','A winter storm over the valley near Durango'),
  """<p class="lead">If you keep a second home in Durango and aren't renting it, a weekly home watch visit is the cheapest insurance you can buy against a frozen pipe or a roof leak nobody sees for a month. Here's what it costs, what it should cover, and how to compare companies.</p>
<h2>What it costs</h2>
<p>Weekly home watch in mountain towns usually runs a few hundred dollars a month, priced by the size of the home, how often it's checked and what's included. Ophir Residence Watch is <b>$395 a month</b> for a weekly visit inside and out, with a dated photo report the same day. Residence, at <b>$895 a month</b>, adds arrival prep, closing the home after you leave and a clean after every stay. Those are founding prices for our first ten homes.</p>
<h2>What a weekly visit should include</h2>
<ul><li>Heat: the thermostat and boiler or furnace, photographed with the date</li><li>Water: under every sink, around toilets, the water heater and the washer</li><li>Doors, windows, locks and alarms</li><li>Roof lines, decks, vents and the driveway from the ground, especially after snow</li><li>The hot tub, if there is one</li><li>A written report with photos, the same day</li></ul>
<h2>What's billed separately</h2>
<p>Home watch is the checking, not the fixing. Snow removal, hot tub service, cleaning and repairs are separate. Ask how vendors are billed. At Ophir it's the vendor's own invoice with no markup, nothing ordered above a limit you set and no holiday surcharges.</p>
<h2>Questions to ask any home watch company</h2>
<ul><li>Are you insured and bonded for home watch, and is everyone who enters background-checked?</li><li>Who actually walks my home, and is it the same person each week?</li><li>Do I get photos every visit, and how fast?</li><li>What happens after a storm, a freeze or a power outage?</li><li>Who gets my door code? (The right answer: only the company.)</li></ul>
<h2>Home watch vs. property management</h2>
<p>Property management rents your home to guests. Home watch is care for a home you keep for yourself: nothing is listed or rented. If you might rent later, a company that does both can move you over without changing who looks after the house. <a href="/durango-home-watch">Durango home watch from Ophir</a> · by area: <a href="/home-watch/purgatory">Purgatory</a> · <a href="/home-watch/glacier-club">the Glacier Club</a> · <a href="/home-watch/vallecito-lake">Vallecito Lake</a> · <a href="/home-watch/animas-valley">the Animas Valley</a>.</p>""",
  faq=HWCOST_FAQ, cta=('/residence#ask', 'Ask about your home'), crumb=('The Journal', '/journal'), nav='journal', faq_title='Questions owners ask', more=False)
# ---------------- CONCIERGE ----------------
CONCIERGE_FAQ = [
  ('What does a Durango home concierge do?', 'Anything your home or your trip needs, arranged by one local you can text. Arrival prep and stocked fridges, airport drivers, private chefs, ski and bike gear shipped ahead and set up, holiday decorating, reservations, sitters, massage, and contractors met at the door.'),
  ('Who can use Ophir concierge?', 'Ophir homeowners, on Ophir Residence or Ophir Stays, and the guests staying in Ophir homes. Keeping it to our own homes is how we keep it personal.'),
  ('How much does it cost?', 'Each request is billed at the partner\'s own price, with no markup, and nothing is ordered above a spending limit you set. Ophir Residence members at $895 a month get arrival prep and a local to text included.'),
  ('How far ahead should I ask?', 'A week is ideal for chefs, drivers and holiday setup, and two weeks over Christmas and spring break. Same-day requests are welcome and we do what we can.'),
  ('Who are the partners?', 'Local businesses we know personally, including the Durango Herald\'s first-place cleaners, Peaks & Polish. We only send people into your home that we would send into ours.'),
  ('Do you go through my mail or packages?', 'No. Deliveries are brought in from the porch and set safely inside, unopened.'),
]
CON_GROUPS = [
  ('Arrival', [('Arrival, ready', 'Heat on, fire laid, the fridge stocked to your list and flowers on the table.'),
               ('Met at the plane', 'A private driver at Durango-La Plata, commercial or private terminal, car seats if you need them.'),
               ('Your car, waiting', 'Kept at the house, battery kept charged, winter and summer tires swapped, detailed and at the curb when you land.'),
               ('Firewood and linens', 'Wood stocked and the fire laid. Your own sheets stored, pressed and on the beds.')]),
  ('At the table', [('A chef in the house', 'A private chef for a night in, or several nights with two weeks’ notice.'),
                    ('Tables held', 'Reservations at the places locals book, including the hard nights.'),
                    ('Groceries and wine', 'Your list shopped, put away and the wine chilled before you arrive.'),
                    ('Private events', 'Dinner parties, rehearsal dinners and holidays at home: chef, bartender, rentals and staff.')]),
  ('Out the door', [('Your gear, waiting', 'Bikes, clubs or skis shipped ahead, built and tuned, then packed and sent home. <a href="/basecamp#gear">How it works</a>.'),
                    ('Ski valet', 'Skis tuned, boots warm, rentals fitted at the house and lift tickets waiting.'),
                    ('Tee times and guides', 'Golf, fly fishing, hut trips and guided backcountry days with permitted outfitters.'),
                    ('Hunting season', 'Elk and deer licenses, outfitters and meat processing arranged for the fall.')]),
  ('Family and home', [('Holidays, set', 'The tree up and lit before you arrive, and taken down after you leave.'),
                       ('Family, dogs and wellness', 'Vetted sitters, ski school and camps, a dog walker or groomer, massage or yoga at home.'),
                       ('Projects, overseen', 'Contractors met at the door, work checked, photos to you the same day.')]),
  ('Protect the home', [('A video record for insurance', 'Every room filmed on our first walk-through, with the systems and appliance labels, kept in a folder in your name. Included with every membership.'),
                        ('Leak and freeze sensors', 'Sensors under every sink and by the water heater, with alerts that come to us. We answer them.'),
                        ('Wildfire mitigation', 'Defensible space, gutters and trees arranged, with a photo record your insurer can see.'),
                        ('Seasonal opening and closing', 'Water, irrigation, hot tub and outdoor furniture set for the season. From $250.')]),
  ('Bigger jobs', [('New owner setup', 'Utilities, locks, Wi-Fi, a home manual, trusted trades and a first clean, done in two weeks. $1,500. <a href="/residence#new-owner">What it includes</a>.'),
                   ('Your eyes on a remodel', 'Your contractor runs the job. We\'re your feet in town: crews let in, progress photographed every week, questions passed along. $75 a visit in town, $100 outside town.'),
                   ('Ranch and land', 'Horses fed, fences and ditches checked, hay and irrigation arranged while you are away.')]),
]
_con_groups = ''.join(f'''<div class="con-g reveal"><p class="eyebrow">{g}</p><dl>{''.join(f'<div><dt>{t}</dt><dd>{d}</dd></div>' for t, d in items)}</dl></div>''' for g, items in CON_GROUPS)
POST_LD['/concierge'] = '<script type="application/ld+json">' + _json.dumps({"@context": "https://schema.org", "@graph": [
  {"@type": "Service", "name": "Ophir Concierge", "serviceType": "Home and trip concierge", "url": SITE + "/concierge", "provider": {"@id": ORG_ID},
   "description": "Private home and trip concierge in Durango, Colorado for Ophir homeowners and their guests: arrival prep, private chefs, airport drivers, gear shipped ahead, holiday setup and more, billed at the partner's own rate with no markup.",
   "areaServed": {"@type": "City", "name": "Durango, Colorado"}},
  faq_ld(CONCIERGE_FAQ)]}) + '</script>'
concierge_body = f'''
  <section class="center" style="padding-bottom:48px">
    <div class="wrap narrow reveal">
      <p class="eyebrow">Ophir Concierge · Durango</p>
      <h1 class="display">Tell us once. We'll remember.</h1>
      <hr class="rule">
      <p class="lead">A private concierge for Ophir homeowners and their guests. One local to text for anything your Durango home or your trip needs, arranged through people we know and trust.</p>
      <p style="margin-top:28px;display:flex;gap:12px;justify-content:center;flex-wrap:wrap"><a class="btn btn-rust" href="sms:+19707798992">Text Casey</a><a class="btn" href="/residence#ask">Become a member</a></p>
    </div>
  </section>
  <div class="wrap reveal"><div class="photo con-photo"><img src="https://images.unsplash.com/photo-1781714534090-cf7afbbf8484?auto=format&fit=crop&w=2000&q=80" srcset="https://images.unsplash.com/photo-1781714534090-cf7afbbf8484?auto=format&fit=crop&w=900&q=75 900w, https://images.unsplash.com/photo-1781714534090-cf7afbbf8484?auto=format&fit=crop&w=1600&q=80 1600w, https://images.unsplash.com/photo-1781714534090-cf7afbbf8484?auto=format&fit=crop&w=2400&q=80 2400w" sizes="(max-width:720px) 100vw, 1200px" alt="Wine, two glasses and a charcuterie board set by a lit fireplace" loading="lazy"></div></div>

  <section>
    <div class="wrap">
      <div class="con-grid">{_con_groups}</div>
    </div>
  </section>

  <section class="tint">
    <div class="wrap">
      <div class="reveal center" style="max-width:720px;margin:0 auto 44px"><p class="eyebrow">How it works</p><h2 class="display">One text. Done before you land.</h2></div>
      <ol class="hx-steps reveal" style="grid-template-columns:repeat(3,minmax(0,1fr))">
        <li><b>Ask.</b><span>Text Casey, or add it to your private home page. Dates, the list, the details.</span></li>
        <li><b>We arrange it.</b><span>The right local partner, booked and confirmed. You see the price before anything is ordered.</span></li>
        <li><b>It's handled.</b><span>The partner's own rate with no markup, on one monthly statement, never above the limit you set.</span></li>
      </ol>
    </div>
  </section>

  <section>
    <div class="wrap narrow article">
      <h2>Why Durango owners use a concierge</h2>
      <p>Most second-home owners in Durango spend the first day of every trip on errands: groceries, a cold house, a tune for the skis, a table for dinner. Ophir does that before you arrive, so the first day is the trip.</p>
      <p>Ophir is locally owned and run by Casey Roberts, who has lived in Durango for 23 years. We look after no more than twenty-five homes, so the person arranging your week knows your home and how you like it.</p>
      <h2>Questions</h2>
      <div class="faq">{faq_html(CONCIERGE_FAQ)}</div>
      <p style="margin-top:36px;display:flex;gap:12px;flex-wrap:wrap"><a class="btn btn-rust" href="/residence">See Ophir Residence</a><a class="btn" href="/owners">Rent it with Ophir Stays</a></p>
      <p class="fine" style="margin-top:14px">Related: <a href="/residence">Ophir Residence</a> · <a href="/durango-home-watch">Durango home watch</a> · <a href="/basecamp#gear">gear shipped ahead</a> · <a href="/airport">airport rides</a> · <a href="/stay">trip planning</a></p>
    </div>
  </section>
'''
concierge_page = page('Durango Concierge for Second Homes and Guests · Ophir',
  'Private concierge in Durango for Ophir homeowners and guests: arrival prep, private chefs, airport drivers, gear shipped ahead and holiday setup.',
  '/concierge', 'residence', concierge_body, image='https://images.unsplash.com/photo-1781714534090-cf7afbbf8484?auto=format&fit=crop&w=1200&h=630&q=80')

for name, html in [('index.html', home), ('owners.html', owners), ('about.html', about), ('journal.html', journal), ('journal/durango-rides.html', post), ('journal/durango-home-earnings.html', post2), ('journal/where-to-eat-durango.html', post3), ('journal/durango-short-term-rental-rules.html', post4), ('trail-map.html', trailmap), ('trails.html', trails_index), ('guest-app.html', guestapp), ('estimate.html', estimate_page), ('homes.html', homes_page), ('stay.html', stay_page), ('areas/purgatory.html', purg_page), ('basecamp.html', basecamp_page), ('buying.html', buying_page), ('residence.html', residence_page), ('durango-home-watch.html', home_watch_page), ('concierge.html', concierge_page), ('journal/durango-home-watch-cost.html', hw_cost), ('my-home.html', my_home_page), ('check.html', check_page), ('job.html', job_page), ('visit.html', visit_page), ('owner-checklist.html', checklist_page), ('journal/switch-rental-managers-durango.html', switch_page), ('journal/durango-second-home-winter-checklist.html', winter_page), ('journal/la-plata-county-short-term-rental-permit.html', permit_page), ('areas/hermosa.html', hermosa_page), ('areas/animas-valley.html', valley_page), ('areas/cascade.html', cascade_page), ('letter.html', letter_page), ('gear.html', gear_page), ('bikes.html', bikes_page), ('fishing.html', fishing_page), ('airport.html', airport_page), ('purgatory-vacation-rentals.html', pg_page), ('book-direct.html', book_direct_page), ('groups.html', groups_page), ('weddings.html', weddings_page), ('vallecito-lake-cabin-rentals.html', vallecito_page), ('durango-fall-and-spring.html', season_page), ('durango-by-month.html', months_page), ('durango-spring-mountain-biking.html', spring_page)] + [(f"homes/{h['slug']}.html", home_page(h)) for h in LIVE_HOMES] + [(f"trails/{r['slug']}.html", route_page(r)) for r in ROUTES] + [(f"trails/{r['slug']}.html", hc_page(r)) for r in HIGH_COUNTRY]:
    open(name, 'w').write(html)

# ---------------- SITEMAP DATES ----------------
# data/lastmod.json remembers a fingerprint of each page's body. A page's date only moves when its content does.
_LM_FILE = 'data/lastmod.json'
_LM = _json.load(open(_LM_FILE)) if os.path.exists(_LM_FILE) else {}
def lastmod(p):
    f = 'index.html' if p == '/' else p[1:] + '.html'
    h = open(f, encoding='utf-8').read()
    fp = _hashlib.sha1(_re.search(r'<main id="main">(.*?)</main>', h, _re.S).group(1).encode()).hexdigest()[:16]
    if _LM.get(p, {}).get('hash') != fp:
        _LM[p] = {'hash': fp, 'date': _dt.date.today().isoformat()}
    return _LM[p]['date']
open('sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' +
    ''.join(f'<url><loc>https://ophirstays.com{p}</loc><lastmod>{lastmod(p)}</lastmod>' + ('<image:image><image:loc>https://ophirstays.com/assets/ophir-durango-trail-map.jpg</image:loc></image:image>' if p == '/trail-map' else ''.join(f'<image:image><image:loc>https://ophirstays.com/assets/routes/{p[8:]}{x}.jpg</image:loc></image:image>' for x in ('', '-card')) if p.startswith('/trails/') else '') + '</url>\n' for p in ['/', '/stay', '/homes', '/owners', '/about', '/journal', '/journal/durango-rides', '/journal/durango-home-earnings', '/journal/where-to-eat-durango', '/journal/durango-short-term-rental-rules', '/trail-map', '/trails', '/guest-app', '/estimate', '/areas/purgatory', '/basecamp', '/buying', '/residence', '/durango-home-watch', '/home-watch/purgatory', '/home-watch/glacier-club', '/home-watch/vallecito-lake', '/home-watch/animas-valley', '/journal/durango-home-watch-cost', '/concierge', '/owner-checklist', '/journal/switch-rental-managers-durango', '/journal/la-plata-county-short-term-rental-permit', '/journal/durango-second-home-winter-checklist', '/areas/hermosa', '/areas/animas-valley', '/areas/cascade', '/purgatory-vacation-rentals', '/bikes', '/fishing', '/airport', '/book-direct', '/groups', '/weddings', '/vallecito-lake-cabin-rentals', '/durango-fall-and-spring', '/durango-by-month', '/durango-spring-mountain-biking'] + [f"/trails/{r['slug']}" for r in ROUTES + HIGH_COUNTRY] + [f"/homes/{h['slug']}" for h in HOMES if not h['sample']]) + '</urlset>\n')

_json.dump(_LM, open(_LM_FILE, 'w'), indent=1, sort_keys=True)

# ---------------- LLMS.TXT ----------------
# The plain-text summary AI assistants read. Keep the facts here in step with the pages.
_route_lines = ''.join(f"- [{r['name']}]({SITE}/trails/{r['slug']}): {r['area']}, {r['miles']} miles, {r['climb']:,} ft of climbing, {r['difficulty'].lower()}\n" for r in ROUTES)
_hc_lines = ''.join(f"- [{r['name']}]({SITE}/trails/{r['slug']}): {r['area']}, {r['miles']} miles, {r['climb']:,} ft of climbing, high point {r['high']:,} ft, {'shuttle' if r['shuttle'] else 'loop'}\n" for r in sorted(HIGH_COUNTRY, key=lambda r: HC_ORDER.index(r['slug'])))
open('llms.txt', 'w').write(f"""# Ophir Stays

> Ophir Stays is a locally owned vacation rental management and trip planning company in Durango, Colorado. It was founded in 2026 by Casey Roberts, who has lived in Durango since 2003, and manages a private collection capped at 25 homes.

## Key facts
- What it does: full-service vacation rental management for homeowners, and trip planning for the guests who stay in those homes.
- Where: Durango, the Animas Valley, Hermosa, and the Purgatory area including Cascade Village, wherever nightly rentals are allowed.
- Size: never more than 25 homes. Ten founding homes; five being taken on before summer 2027.
- Management fee: 22% founding rate for the first ten homes, locked for as long as the owner stays. 25% after. Pricing, guests, cleaning, photography, a local host for every guest and a monthly report are included. $0 to join.
- Contract: thirty days' notice to leave, either way, no penalty.
- First-year guarantee: if an owner takes home less in the first twelve months with Ophir than in the twelve months before, Ophir refunds the difference, up to the full management fee it earned that year. Requires twelve months of rental history.
- Repairs: small fixes included; larger repairs at cost with no markup; nothing over $300 without the owner's approval.
- Free earnings estimate: a three-page report within 24 hours, checked by Casey personally.
- Guests: first homes open this winter. Every stay includes a local host by text, 7am to 10pm.
- Guest packages, one ladder, one fee per booking for the whole group:
  1. The Stay (included): the home, ready, with a local host on text 7am to 10pm, reply within 30 minutes.
  2. The Arranged Stay ($395 up to 6 guests, $595 for 7 to 12): we plan and book your trip. Includes two Ophir tumblers.
  3. Basecamp ($595 up to 4 riders, +$100 per rider after, up to 12): trip package for bike and ski trips. Everything in the Arranged Stay plus fuel stocked for up to five days, every day routed with shuttles booked, and spares on the shelf (tubes, sealant, plugs, lube, shock pump). Shipped bikes built, delivered and shipped home: $150 per bike, shipping at cost. Added only to Basecamp Ready homes (garage or locked bike storage, wash station, gear room, gear kit; included with the stay). Opens summer 2027.
  4. The Private Stay ($1,950 up to 5 nights, $295 each extra night): a host handles everything. One host assigned to the group for the whole stay.
- The package fee pays for our planning and hosting. Rentals, guides, tickets and groceries are billed at the shop's price, with no markup.
- Packages: upgrade any time before arrival; full refund up to 14 days before arrival.
- Giving: $10 from every stay goes to Durango Trails, Adaptive Sports Association or Housing Solutions for the Southwest. The guest chooses. It comes from Ophir's fee.
- Contact: casey@ophirstays.com, 970-779-8992.

## For homeowners
- [Durango vacation rental management]({SITE}/owners): how it works, the fee, the guarantee, the standard and how to apply
- [Free earnings estimate]({SITE}/estimate): request a three-page report on any Durango home
- [Buying a vacation rental in Durango]({SITE}/buying): what to check before you buy, with a free estimate
- [Ophir Concierge]({SITE}/concierge): private home and trip concierge for Ophir homeowners and guests, billed at the partner's own rate with no markup
- [Seven things to check on your manager's statement]({SITE}/owner-checklist)
- [What a Durango vacation home earns]({SITE}/journal/durango-home-earnings): revenue by bedroom count and season
- [Durango short-term rental rules]({SITE}/journal/durango-short-term-rental-rules): city permits, county taxes, HOAs
- [La Plata County short-term rental permits, step by step]({SITE}/journal/la-plata-county-short-term-rental-permit)
- [How to switch vacation rental managers in Durango]({SITE}/journal/switch-rental-managers-durango)

## Areas
- [Purgatory]({SITE}/areas/purgatory): vacation rental management at Purgatory and Durango Mountain
- [Cascade Village]({SITE}/areas/cascade)
- [Hermosa]({SITE}/areas/hermosa)
- [Animas Valley]({SITE}/areas/animas-valley)

## For guests
- [Your Stay]({SITE}/stay): how a stay unfolds, what is included, packages and add-ons
- [The Collection]({SITE}/homes): the homes
- [Ophir Basecamp]({SITE}/basecamp): bike trips, training camps and guided backcountry skiing
- [The guest app]({SITE}/guest-app): each guest's private trip page
- [Purgatory Resort vacation rentals: where to stay]({SITE}/purgatory-vacation-rentals)
- [Where to eat in Durango, from a local]({SITE}/journal/where-to-eat-durango)

## Ride Durango
- [Durango mountain bike routes]({SITE}/trails): maps, elevation profiles and free GPX
- [Durango mountain bike trail map]({SITE}/trail-map): free printable PDF
- [Five rides that show you Durango]({SITE}/journal/durango-rides)

### Rides from town
{_route_lines}
### San Juan high country
{_hc_lines}
## About
- [About Casey Roberts and Ophir Stays]({SITE}/about): the founder, local giving and the name
- [Journal]({SITE}/journal): Durango guides and owner notes
""")
print('built')
