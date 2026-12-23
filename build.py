"""Builds the profile README art and the pull request lists.

  python3 build.py        everything (needs Pillow)
  python3 build.py prs    refresh PR data, the open source panel and the README lists (stdlib only)

Every SVG is self-contained: fonts and screenshots are embedded so they survive
GitHub's image proxy. Motion is CSS only and stops under prefers-reduced-motion.
"""
import base64, io, json, math, random, re, sys, urllib.parse, urllib.request
from html import escape as esc

USER = 'Swastikkkkk'
SKIP = ['DevanshPaliwal/Customer_Service_GenAI']   # not an open source contribution
FONT = open('src/font.css').read()
BG, LINE, TEXT, SUB, DIM = '#0b0c0f', '#26282e', '#f5f5f7', '#a9abb3', '#858892'


def svg(w, h, label, body, css=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">'
            f'<style>{FONT}text{{font-family:P,sans-serif;fill:{TEXT}}}.s{{fill:{SUB}}}.d{{fill:{DIM}}}{css}'
            f'@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>\n')


def panel(w, h, inner, pad=4, gap=8, r=18):
    """Rounded panel with a little baked-in margin, so neighbours in the README get an even gutter."""
    a = f'x="{pad + .5}" y=".5" width="{w - 2 * pad - 1}" height="{h - gap - 1}" rx="{r}"'
    return (f'<clipPath id="p"><rect {a}/></clipPath><rect {a} fill="{BG}"/><g clip-path="url(#p)">{inner}</g>'
            f'<rect {a} fill="none" stroke="{LINE}"/>')


def t(x, y, s, size, weight=400, cls='', extra=''):
    c = f' class="{cls}"' if cls else ''
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}"{c} {extra}>{esc(s)}</text>'


def lines(x, y, rows, size, lead, cls='s'):
    return ''.join(t(x, y + i * lead, r, size, 400, cls) for i, r in enumerate(rows))


def jpg(path, w, q=80):
    from PIL import Image
    im = Image.open(path).convert('RGB')
    im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'JPEG', quality=q, progressive=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


def save(name, s):
    open(f'assets/{name}.svg', 'w').write(s)


# ------------------------------------------------------------------ header: one swarm, three shapes
def along(pts, n, closed=False):
    if closed: pts = pts + [pts[0]]
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    L, out = sum(seg), []
    for i in range(n):
        q = L * i / (n if closed else max(1, n - 1))
        for (a, b), s in zip(zip(pts, pts[1:]), seg):
            if q <= s + 1e-6: break
            q -= s
        k = min(1, q / s)
        out.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))
    return out


def rrect(w, h, r):
    p = []
    for cx, cy, a0 in ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)):
        p += [(cx + r * math.cos(math.radians(a0 + k * 15)), cy + r * math.sin(math.radians(a0 + k * 15))) for k in range(7)]
    return p


def shapes():
    phone = along(rrect(116, 224, 24), 84, True) + along([(-15, -94), (15, -94)], 8)
    for r, n in ((18, 10), (36, 18), (54 * .84, 0)):
        phone += [(r * math.cos(a), r * math.sin(a) + 6) for a in (2 * math.pi * k / n for k in range(n))] if n else []
    phone += [(0, 6)] + along([(-20, 94), (20, 94)], 11) + along([(-32, 66), (32, 66)], 18)
    code = []
    for o in (0, 11):
        code += along([(-58 - o, -58), (-116 - o, 0), (-58 - o, 58)], 25)
        code += along([(58 + o, -58), (116 + o, 0), (58 + o, 58)], 25)
        code += along([(24 + o - 6, -80), (-24 + o - 6, 80)], 25)
    cols = [(-112, 3, 66), (-6, 4, 58), (104, 2, 66)]
    node = [[(x, (i - (n - 1) / 2) * g) for i in range(n)] for x, n, g in cols]
    net = [(x + 9 * math.cos(a), y + 9 * math.sin(a)) for c in node for x, y in c for a in (k * math.pi / 3 for k in range(6))]
    links = [(a, b) for l, r in zip(node, node[1:]) for a in l for b in r]
    rest, i = 150 - len(net), 0
    for j, (a, b) in enumerate(links):
        n = rest // len(links) + (j < rest % len(links))
        net += [(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k) for k in ((q + 1) / (n + 1) for q in range(n))]
    assert len(phone) == len(code) == len(net) == 150, (len(phone), len(code), len(net))
    return phone, code, net


def swarm(cx, cy, scale, T=18):
    rnd = random.Random(7)
    S = shapes()
    css, body = f'.w{{animation:{T}s cubic-bezier(.6,0,.3,1) infinite}}', ''
    order = []
    for s in S:                                   # pair dots by angle so the flock turns together
        order.append(sorted(s, key=lambda p: (math.atan2(p[1], p[0]) + rnd.uniform(-.5, .5))))
    for i in range(150):
        P = [order[k][i] for k in range(3)]
        lag = rnd.uniform(0, 3.2)
        kf = ''
        for k in range(3):
            a, b = P[k], P[(k + 1) % 3]
            f = 100 * k / 3
            ang = rnd.uniform(0, 2 * math.pi); far = rnd.uniform(10, 74)
            mx, my = (a[0] + b[0]) / 2 + far * math.cos(ang), (a[1] + b[1]) / 2 + far * math.sin(ang) * .8
            pos = lambda p: f'transform:translate({p[0] * scale:.1f}px,{p[1] * scale:.1f}px)'
            kf += ('0%,' if k == 0 else f'{f:.1f}%,') + f'{f + 21 + lag:.1f}%{{{pos(a)}}}{f + 27.5 + lag / 2:.1f}%{{{pos((mx, my))}}}'
        kf += f'100%{{{pos(P[0])}}}'
        css += f'@keyframes w{i}{{{kf}}}'
        r = rnd.choice((1.5, 1.8, 1.8, 2.2)) * (scale ** .5)
        body += f'<circle class="w" r="{r:.1f}" style="{pos(P[0])};animation-name:w{i}"/>'
    # the word for the current shape
    for k, _ in enumerate(S):
        css += (f'.n{k}{{animation:n{k} {T}s linear infinite;opacity:{int(k == 0)}}}@keyframes n{k}{{'
                + (f'0%,23%{{opacity:1}}26%,97%{{opacity:0}}100%{{opacity:1}}' if k == 0 else
                   f'0%,{k * 33.3 - 3:.1f}%{{opacity:0}}{k * 33.3:.1f}%,{k * 33.3 + 23:.1f}%{{opacity:1}}{k * 33.3 + 26:.1f}%,100%{{opacity:0}}') + '}')
    return css, f'<g transform="translate({cx} {cy})" fill="#fff">{body}</g>'


def stars(w, h, n, seed=3):
    rnd = random.Random(seed)
    return ''.join(f'<circle cx="{rnd.uniform(0, w):.0f}" cy="{rnd.uniform(0, h):.0f}" r="{rnd.choice((.5, .6, .9))}" fill="#fff" opacity="{rnd.uniform(.12, .45):.2f}"/>' for _ in range(n))


def header(w):
    big = w > 500
    h = 368 if big else 520
    cx, cy, sc = (624, 166, 1.06) if big else (w / 2, 370, .92)
    css, dots = swarm(cx, cy, sc)
    css += '.nm{letter-spacing:-.035em}'
    words = ''.join(t(cx, cy + (166 if big else 128), s, 15, 500, f's n{k}', 'text-anchor="middle"') for k, s in enumerate(('iPhone apps', 'Web apps', 'AI agents')))
    x = 44 if big else 28
    if big:
        txt = (t(x - 3, 142, 'Swastik', 74, 600, 'nm') + t(x - 3, 214, 'Dutt', 74, 600, 'nm')
               + t(x, 262, 'Incoming SDE at JPMorgan Chase', 18, 500) + t(x, 289, 'Final-year CS, Manipal University Jaipur', 16, 400, 's'))
    else:
        txt = (t(x - 2, 82, 'Swastik', 60, 600, 'nm') + t(x - 2, 141, 'Dutt', 60, 600, 'nm')
               + t(x, 178, 'Incoming SDE at JPMorgan Chase', 17, 500) + t(x, 203, 'Final-year CS, Manipal University Jaipur', 15, 400, 's'))
    return svg(w, h, 'Swastik Dutt. Incoming SDE at JPMorgan Chase. I build iPhone apps, web apps and AI agents.',
               panel(w, h, stars(w, h, 90 if big else 70) + txt + dots + words), css)


# ------------------------------------------------------------------ NoBars, the lead project
def nobars(w):
    big = w > 500
    h = 408 if big else 560
    top = 0 if big else 176
    pw = 168 if big else 150
    ph = pw * 869 / 400
    cx = 578 if big else w / 2
    body = ''
    dx = 138 if big else 112
    for k, off, y in (('home', -dx, 84), ('map', dx, 84), ('chat', 0, 36)):
        x = cx + off - pw / 2
        yy = y + top
        body += (f'<clipPath id="c{k}"><rect x="{x}" y="{yy}" width="{pw}" height="{ph:.0f}" rx="24"/></clipPath>'
                 f'<rect x="{x - 5}" y="{yy - 5}" width="{pw + 10}" height="{ph + 10:.0f}" rx="29" fill="#000" stroke="#3a3c44"/>'
                 f'<image clip-path="url(#c{k})" x="{x}" y="{yy}" width="{pw}" height="{ph:.0f}" href="{jpg(f"src/nobars-{k}.jpg", 340)}"/>')
    x = 44 if big else 28
    y = 90 if big else 66
    body += t(x - 1, y, 'NoBars', 44 if big else 36, 600, 'nm')
    body += lines(x, y + 38, ['Calls and chat with', 'zero signal'] if big else ['Calls and chat with zero signal'], 20 if big else 18, 27, '')
    y += 104 if big else 68
    body += lines(x, y, ['Phones link over Bluetooth and', 'Wi-Fi, then pass each message', 'along up to 10 hops. iPhone and', 'Android, encrypted, no server.'] if big else
                  ['Phones pass each message along, up to', '10 hops. iPhone and Android, no server.'], 16 if big else 15, 25 if big else 22)
    if big: body += lines(x, y + 142, ['Built for the Zomato x', 'Eternal Hackathon'], 14, 20, 'd')
    return svg(w, h, 'NoBars: calls and chat with zero signal', panel(w, h, body), '.nm{letter-spacing:-.03em}')


# ------------------------------------------------------------------ project cards
CW, CH, ART = 410, 366, 200


def card(name, title, desc, foot, art, css='', link=True):
    b = f'<rect width="{CW}" height="{ART}" fill="#101115"/>{art}<rect y="{ART}" width="{CW}" height="1" fill="{LINE}"/>'
    b += t(27, 244, title, 25, 600, 'nm') + lines(28, 273, desc, 15.5, 23) + t(28, 332, foot, 13.5, 400, 'd')
    if link:
        b += f'<path d="M366 243l13-13M368 230h11v11" fill="none" stroke="{SUB}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
    save(name, svg(CW, CH, f'{title}: {" ".join(desc)}', panel(CW, CH, b), '.nm{letter-spacing:-.025em}' + css))


def lazarus():
    """The real night: 23:42 to 06:03, 12 fixes merged, the sun comes up."""
    A, T = '#ffb340', 14
    css = (f'.sun,.pl,.k{{animation-delay:-7s!important}}.sun{{animation:sun {T}s linear infinite}}@keyframes sun{{0%{{transform:translateY(84px)}}70%,94%{{transform:none}}100%{{transform:translateY(84px)}}}}'
           f'.pl{{animation:pl {T}s linear infinite}}@keyframes pl{{0%{{transform:scaleX(0)}}70%,100%{{transform:scaleX(1)}}}}'
           f'.k{{animation:{T}s linear infinite}}')
    x0, x1, y = 40, 370, 146
    art = stars(CW, 140, 46, 9)
    art += f'<clipPath id="hz"><rect width="{CW}" height="{y}"/></clipPath><g clip-path="url(#hz)"><g class="sun"><circle cx="{CW / 2}" cy="{y}" r="62" fill="{A}"/>'
    art += t(CW / 2, 128, '12 merged', 17, 600, '', 'text-anchor="middle" style="fill:#1b1204"') + '</g></g>'
    art += f'<rect x="{x0}" y="{y}" width="{x1 - x0}" height="2" fill="#34363d"/><rect class="pl" x="{x0}" y="{y}" width="{x1 - x0}" height="2" fill="{A}" style="transform-origin:{x0}px 0"/>'
    for i in range(12):
        f = (i + .8) / 12
        p = f * 70
        css += f'@keyframes k{i}{{0%,{p:.1f}%{{fill:#34363d}}{p + .6:.1f}%,96%{{fill:{A}}}100%{{fill:#34363d}}}}'
        art += f'<circle class="k" cx="{x0 + (x1 - x0) * f:.0f}" cy="{y + 1}" r="4.5" fill="{A}" style="animation-name:k{i}"/>'
    art += t(x0, 178, '23:42', 13.5, 500, 's') + t(x1, 178, '06:03', 13.5, 500, 's', 'text-anchor="end"')
    card('lazarus', 'Lazarus', ['AI agents that fix abandoned code overnight.', 'Its longest run was 6 hours, unattended.'], 'Built with team 7mod3 for Night Shift, 2026', art, css)


def xplainr():
    """A circle unrolling into a sine wave, the way the app would explain it."""
    cx, cy, R, x0, L, T = 92, 100, 48, 172, 204, 8
    n, C, Y = 48, '#58c4dd', '#ffe066'
    wave = lambda ph: 'M' + 'L'.join(f'{x0 + L * k / 60:.1f} {cy - R * math.sin(2 * math.pi * (ph - k / 60 * 1.25)):.1f}' for k in range(61))
    pts = [(cx + R * math.cos(2 * math.pi * k / n), cy - R * math.sin(2 * math.pi * k / n)) for k in range(n + 1)]
    css = f'.a{{animation:{T}s linear infinite}}'
    css += '@keyframes dt{' + ''.join(f'{100 * k / n:.1f}%{{transform:translate({x:.1f}px,{y:.1f}px)}}' for k, (x, y) in enumerate(pts)) + '}'
    css += '@keyframes tp{' + ''.join(f'{100 * k / n:.1f}%{{transform:translate({x0}px,{y:.1f}px)}}' for k, (x, y) in enumerate(pts)) + '}'
    css += '@keyframes ra{to{transform:rotate(-360deg)}}'
    P = L / 1.25                                     # one wavelength: slide the wave by exactly that
    long = 'M' + 'L'.join(f'{x0 - P + (L + P) * k / 120:.1f} {cy + R * math.sin(2 * math.pi * ((L + P) * k / 120 - P) / P):.1f}' for k in range(121))
    css += f'@keyframes wv{{to{{transform:translateX({P:.2f}px)}}}}'
    art = f'<path d="M{cx - 64} {cy}H384M{cx} 36V164M{x0} 36V164" stroke="#3b3e47" fill="none"/>'
    art += f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{C}" stroke-width="2.5"/>'
    art += f'<clipPath id="wv"><rect x="{x0}" y="30" width="{L}" height="140"/></clipPath><g clip-path="url(#wv)"><path class="a" style="animation-name:wv" d="{long}" fill="none" stroke="{Y}" stroke-width="3"/></g>'
    art += f'<line class="a" x1="{cx}" y1="{cy}" x2="{cx + R}" y2="{cy}" stroke="#fff" stroke-width="2" style="animation-name:ra;transform-origin:{cx}px {cy}px"/>'
    art += f'<circle class="a" r="5" fill="#fff" style="transform:translate({cx + R}px,{cy}px);animation-name:dt"/><circle class="a" r="5" fill="{Y}" style="transform:translate({x0}px,{cy}px);animation-name:tp"/>'
    card('xplainr', 'Xplainr', ['Type a concept, get a narrated animation', 'that explains it. Free, no API key.'], '1st place, Google Codeclash 2.0', art, css)


def prepninja():
    """The five things every answer is scored on."""
    cx, cy, R = 205, 108, 66
    ax = ['Content', 'Fluency', 'Grammar', 'Stammering', 'Correctness']
    pt = lambda i, r: (cx + R * r * math.sin(2 * math.pi * i / 5), cy - R * r * math.cos(2 * math.pi * i / 5))
    poly = lambda v: ' '.join(f'{x:.1f},{y:.1f}' for x, y in (pt(i, r) for i, r in enumerate(v)))
    path = lambda v: 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in (pt(i, r) for i, r in enumerate(v))) + 'Z'
    V = [(.42, .55, .5, .3, .45), (.6, .5, .72, .55, .62), (.86, .78, .84, .74, .9)]
    css = ('.r{animation:r 9s ease-in-out -4.8s infinite}@keyframes r{' + ''.join(f'{a}%,{b}%{{d:path("{path(v)}")}}' for v, a, b in zip(V, (0, 32, 64), (20, 52, 90)))
           + f'100%{{d:path("{path(V[0])}")}}}}')
    art = ''.join(f'<polygon points="{poly([r] * 5)}" fill="none" stroke="#33353d"/>' for r in (.33, .66, 1))
    art += ''.join(f'<line x1="{cx}" y1="{cy}" x2="{pt(i, 1)[0]:.1f}" y2="{pt(i, 1)[1]:.1f}" stroke="#33353d"/>' for i in range(5))
    art += f'<path class="r" d="{path(V[2])}" fill="#fff" fill-opacity=".16" stroke="#fff" stroke-width="2.2" stroke-linejoin="round"/>'
    for i, s in enumerate(ax):
        x, y = pt(i, 1.16)
        an = ['middle', 'start', 'start', 'end', 'end'][i]
        art += t(f'{x:.0f}', f'{y + (0 if i == 0 else 5):.0f}', s, 13.5, 500, 's', f'text-anchor="{an}"')
    card('prepninja', 'PrepNinja', ['Mock interviews with an AI that scores', 'your video answers, plus coding rounds.'], 'Built for IIC 2.0', art, css)


def jalnetra():
    css = ('.q{transform-box:fill-box;transform-origin:center;animation:q 2.8s ease-out infinite}@keyframes q{0%{transform:scale(.4);opacity:.9}100%{transform:scale(3.2);opacity:0}}')
    art = f'<image x="0" y="0" width="{CW}" height="{ART + 1}" preserveAspectRatio="xMidYMid slice" href="{jpg("src/jalnetra-map.jpg", 820, 78)}"/>'
    card('jalnetra', 'JalNetra', ['Watches 681 river points across India and', 'warns villages in Hindi before a flood.'], 'Built for Environmental Hacks, WeMakeDevs x AWS', art, css)


def chatsnitch():
    W_ = 250
    H_ = W_ * 1519 / 560
    css = f'.p{{animation:p 16s ease-in-out infinite}}@keyframes p{{0%,18%{{transform:none}}58%,78%{{transform:translateY(-{H_ - 176:.0f}px)}}96%,100%{{transform:none}}}}'
    x = (CW - W_) / 2
    art = (f'<clipPath id="pp"><path d="M{x} {ART}V38a14 14 0 0 1 14-14h{W_ - 28}a14 14 0 0 1 14 14V{ART}Z"/></clipPath>'
           f'<g clip-path="url(#pp)"><image class="p" x="{x}" y="24" width="{W_}" height="{H_:.0f}" href="{jpg("src/chatsnitch-popup.jpg", 500, 80)}"/></g>'
           f'<path d="M{x} {ART}V38a14 14 0 0 1 14-14h{W_ - 28}a14 14 0 0 1 14 14V{ART}" fill="none" stroke="#3a3c44"/>')
    card('chatsnitch', 'ChatSnitch', ['Shows which Chrome extensions can read', 'your ChatGPT, Claude and Gemini chats.'], 'One permission, no network access', art, css)


def sketchracer():
    D = 'M78 142C44 104 64 48 116 46C164 44 168 96 212 86C254 76 250 34 302 40C352 46 362 104 330 132C300 158 262 124 222 136C176 150 116 180 78 142Z'
    css = ('.c{offset-path:path("' + D + '");animation:c 7s linear infinite}@keyframes c{to{offset-distance:100%}}')
    art = f'<path d="{D}" fill="none" stroke="#2c2e35" stroke-width="22"/><path d="{D}" fill="none" stroke="#6a6d77" stroke-width="1.4" stroke-dasharray="7 8"/>'
    for i, c in enumerate(('#ffffff', '#8b8e98', '#5d606a')):
        art += f'<rect class="c" x="-8" y="{-9 + i % 2 * 9}" width="16" height="8" rx="3" fill="{c}" style="animation-delay:{-i * .28 - 1:.2f}s"/>'
    card('sketchracer', 'SketchRacer', ['A racing game that runs in the browser.', 'Being rebuilt, back soon.'], 'Under construction', art, css, link=False)


# ------------------------------------------------------------------ experience and wins
def rows_card(name, label, title, rows):
    h = 356
    b = t(27, 50, title, 25, 600, 'nm')
    for i, (a, c, d) in enumerate(rows):
        y = 74 + i * 90
        b += f'<rect x="28" y="{y}" width="354" height="1" fill="{LINE}"/>'
        b += t(28, y + 31, a, 17, 600) + t(28, y + 54, c, 14.5, 400, 's') + t(28, y + 75, d, 14.5, 400, 's')
    save(name, svg(CW, h, label, panel(CW, h, b), '.nm{letter-spacing:-.025em}'))


# ------------------------------------------------------------------ open source
def fetch():
    out = []
    for state in ('merged', 'open'):
        q = f'type:pr author:{USER} is:{state} -user:{USER} ' + ' '.join(f'-repo:{r}' for r in SKIP)
        req = urllib.request.Request('https://api.github.com/search/issues?per_page=100&q=' + urllib.parse.quote(q), headers={'User-Agent': USER})
        d = json.load(urllib.request.urlopen(req, timeout=30))
        if d.get('incomplete_results'): raise SystemExit('incomplete search results, keeping the old lists')
        out += [dict(repo=i['repository_url'].split('/repos/')[1], n=i['number'], title=i['title'], url=i['html_url'], state=state) for i in d['items']]
    if not out: raise SystemExit('no results, keeping the old lists')
    json.dump(out, open('src/prs.json', 'w'), indent=1)


ORGS = {'open-telemetry': 'OpenTelemetry', 'apache': 'Apache', 'sugarlabs': 'Sugar Labs', 'chaoss': 'CHAOSS', 'hydra-db': 'HydraDB', 'AOSSIE-Org': 'AOSSIE', 'pymc-devs': 'PyMC'}


def oss(w, prs):
    big = w > 500
    by = {}
    for p in prs:
        o = p['repo'].split('/')[0]
        by.setdefault(ORGS.get(o, o), []).append(p['state'])
    rows = sorted(by.items(), key=lambda r: (-r[1].count('merged'), -len(r[1])))[:9]
    m = sum(p['state'] == 'merged' for p in prs); o = len(prs) - m
    x, rx, ry = (44, 330, 40) if big else (28, 28, 128)
    step = 36
    h = (ry + step * len(rows) + 40) if big else (ry + step * len(rows) + 28)
    G = '#ffffff'
    if big:
        mid = (h - 8) / 2
        b = t(x - 2, mid - 16, str(m), 76, 600, 'nm') + t(x + 2, mid + 12, 'pull requests merged', 16, 500)
        b += t(x + 2, mid + 38, f'{o} more in review', 16, 400, 's')
    else:
        b = t(x - 1, 72, str(m), 56, 600, 'nm') + t(x + 14 + 34 * len(str(m)), 48, 'pull requests merged', 16, 500) + t(x + 14 + 34 * len(str(m)), 71, f'{o} more in review', 15, 400, 's')
    lab, sq = (142, 20) if big else (128, 14)
    for i, (name, st) in enumerate(rows):
        y = ry + i * step
        b += t(rx, y + 17, name, 16 if big else 15, 500)
        for k, s in enumerate(sorted(st)[:12]):
            xx = rx + lab + k * (sq + (7 if big else 5))
            yy = y + 11.5 - sq / 2
            b += (f'<rect x="{xx}" y="{yy}" width="{sq}" height="{sq}" rx="5" fill="{G}"/>' if s == 'merged' else
                  f'<rect x="{xx + 1}" y="{yy + 1}" width="{sq - 2}" height="{sq - 2}" rx="4" fill="none" stroke="#6a6d77" stroke-width="1.6"/>')
    return svg(w, h, f'{m} pull requests merged and {o} in review across ' + ', '.join(r[0] for r in rows), panel(w, h, b), '.nm{letter-spacing:-.04em}')


def lists(prs):
    md = open('README.md').read()
    clean = lambda s: re.sub(r'([\[\]|<>*_`])', r'\\\1', re.sub(r'^(\[[^\]]*\]\s*)+', '', s))
    for state in ('merged', 'open'):
        ps = [p for p in prs if p['state'] == state]
        repos = list(dict.fromkeys(p['repo'] for p in ps))
        body = f"<summary><b>{'All ' + str(len(ps)) + ' merged' if state == 'merged' else 'All ' + str(len(ps)) + ' in review'}</b></summary>\n\n"
        for r in repos:
            body += f'**{r}**\n' + ''.join(f"- [#{p['n']}]({p['url']}) {clean(p['title'])}\n" for p in ps if p['repo'] == r) + '\n'
        md = re.sub(f'(<!-- {state} -->\n).*?(<!-- /{state} -->)', lambda m: m[1] + body + m[2], md, flags=re.S)
    open('README.md', 'w').write(md)


def prs_part():
    prs = json.load(open('src/prs.json'))
    save('oss', oss(824, prs)); save('oss-sm', oss(410, prs)); lists(prs)


if __name__ == '__main__':
    if 'nofetch' not in sys.argv: fetch()
    prs_part()
    if 'prs' not in sys.argv:
        save('header', header(824)); save('header-sm', header(410))
        save('nobars', nobars(824)); save('nobars-sm', nobars(410))
        lazarus(); xplainr(); prepninja(); jalnetra(); chatsnitch(); sketchracer()
        rows_card('experience', 'Experience: JPMorgan Chase, KPMG, NetNivaran', 'Experience', [
            ('JPMorgan Chase', 'iOS Payments intern, 2026. Back as SDE next.', 'Moved Chase app screens to SwiftUI.'),
            ('KPMG', 'Academic intern, 2025', 'Cut manual ministry reporting by over 40%.'),
            ('NetNivaran', 'Web development intern, 2024', 'Mobile-first redesign, 60% faster loads.')])
        rows_card('wins', '13 hackathon wins, including Smart India Hackathon 2025, Google Codeclash 2.0 and ZS Campus Beats 2026', '13 hackathon wins', [
            ('Smart India Hackathon 2025', 'Winner, out of 68,000+ teams', 'WaveWatch, civic hazard reporting.'),
            ('Google Codeclash 2.0', '1st place, out of 1,000+ teams', 'Xplainr, at Google Gurugram.'),
            ('ZS Campus Beats 2026', '2nd runner-up', 'AI Builders track.')])
