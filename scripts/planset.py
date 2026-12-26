"""Drawing engine for homeowner permit plan sets (letter landscape, one PDF).

Everything on a plan is placed in real inches, so drawings are to scale and
dimension text is computed from the geometry instead of typed.

    ps = PlanSet(project, sheets=[...titles...])
    s = ps.sheet("Demolition & construction plan")
    p = s.plan(x, top, width_in, depth_in, scale='3/8')
    ...
    ps.save(outdir, "Hall_Bath_Permit_Plan_Set")   # writes the next _vN.pdf, prints checks

Plan coordinates: x inches from the inside face of the left wall, y inches from
the inside face of the rear (top) wall. Elevations: x from the left, h above floor.
Sheet coordinates: PDF points, origin bottom left, 792 x 612.
"""
import datetime, glob, math, os, re, shutil, sys
from fractions import Fraction
from reportlab.lib.colors import Color, HexColor, white
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

PW, PH = 792, 612
FRAME = (16, 13, 776, 600.5)
L, R = 40, 420                      # the two column edges used on the cover
INK, GRAY, LIGHT = HexColor('#1f1f1f'), HexColor('#6b6b6b'), HexColor('#b5b5b5')
COL = dict(ink=INK, gray=GRAY, demo=HexColor('#c0392b'), new=HexColor('#2e7d32'),
           plumb=HexColor('#2f80c8'), elec=HexColor('#8e44ad'), vent=HexColor('#d9601f'),
           fan=HexColor('#5b6b7f'), work=HexColor('#d9601f'), equip=HexColor('#1f9e7a'))
SCALES = {'1/4': 18, '3/8': 27, '1/2': 36, '3/4': 54, '1': 72}     # points per foot
SUBS = {'\u2153': ' 1/3', '\u2154': ' 2/3', '\u2264': '<=', '\u2265': '>=', '\u2192': '>',
        '\u2248': 'about ', '\u00bd': ' 1/2', '\u00bc': ' 1/4', '\u00be': ' 3/4'}


def clean(t):
    """Stacked fractions garble in text extraction (3/4 is read as 34), so spell them out."""
    for a, b in SUBS.items():
        t = re.sub(r'(?<=\d)' + a, '-' + b.strip(), t) if '/' in b else t
        t = t.replace(a, b.strip() if '/' in b else b)
    return t


def frac(v, den=8):
    f = Fraction(round(v * den), den)
    w, r = divmod(f, 1)
    return f"{w}" if not r else (f"{w}-{r}" if w else f"{r}")


def ftin(v):
    """126 -> 10'-6\" ; under 48 inches stays in inches."""
    if v < 48:
        return f'{frac(v)}"'
    ft = int(round(v * 8) / 8 // 12)
    return f"{ft}'-{frac(v - ft * 12)}\""


def fit_scale(width_in, depth_in, max_w, max_h):
    """Largest standard architectural scale that fits the space (points)."""
    ok = [k for k, v in SCALES.items() if width_in / 12 * v <= max_w and depth_in / 12 * v <= max_h]
    if not ok:
        raise ValueError('Does not fit at 1/4" = 1\'-0"; split the plan or show only the work area.')
    return ok[-1]


def crosses(p, q, b):
    """True if segment p-q passes through box b (Liang-Barsky)."""
    t0, t1, dx, dy = 0, 1, q[0] - p[0], q[1] - p[1]
    for d, e in ((-dx, p[0] - b[0]), (dx, b[2] - p[0]), (-dy, p[1] - b[1]), (dy, b[3] - p[1])):
        if d == 0:
            if e < 0: return False
        elif d < 0: t0 = max(t0, e / d)
        else: t1 = min(t1, e / d)
    return t0 < t1


class PlanSet:
    def __init__(self, project, sheets):
        self.p, self.titles, self.sheets = project, sheets, []
        self.tmp = os.path.join(os.path.expanduser('~'), '.planset_tmp.pdf')
        self.c = canvas.Canvas(self.tmp, pagesize=(PW, PH))
        self.c.setTitle(f"{project['title']} - Permit Plan Set")
        self.blockers, self.warnings = [], []

    def sheet(self, title, heading=None, sub=None):
        n = len(self.sheets) + 1
        if n > len(self.titles) or self.titles[n - 1] != title:
            raise ValueError(f'Sheet {n} is "{title}", but the sheet list says '
                             f'"{self.titles[n - 1] if n <= len(self.titles) else "nothing"}".')
        if self.sheets:
            self.c.showPage()
        s = Sheet(self, n, heading or title.upper(), sub)
        self.sheets.append(s)
        return s

    def cover(self, title, scope, notes, rows=None):
        """Cover sheet: project block, scope, general notes, automatic index. Returns (sheet, y below scope)."""
        p = self.p
        s = self.sheet(title, f"{p['title'].upper()} \u2014 PERMIT PLAN SET", p.get('subtitle'))
        s.head('PROJECT', L, 527)
        y = 510
        for k, v in rows or p['rows']:
            s.text(k, L, y, 8, bold=True)
            s.text(v, L + 78, y, 8)
            y -= 14
        s.head('SCOPE OF WORK', L, y - 10)
        y = s.para(scope, L, y - 24, 342)
        s.head('GENERAL NOTES', R, 527)
        y2 = 510
        for i, n in enumerate(notes, 1):
            y2 = s.para(f'{i}.  {n}', R, y2, 338) - 4
        s.head('SHEET INDEX', R, y2 - 12)
        y2 -= 27
        for i, t in enumerate(self.titles, 1):
            s.text(str(i), R, y2, 8, bold=True)
            s.text(t, R + 34, y2, 8)
            y2 -= 13
        return s, y

    # ---- checks and saving -------------------------------------------------
    def check(self):
        W, B = self.warnings, self.blockers
        if len(self.sheets) != len(self.titles):
            B.append(f'{len(self.titles)} sheets listed, {len(self.sheets)} drawn.')
        drawn, noted = {}, {}
        for s in self.sheets:
            for t in s.tags: drawn.setdefault(t, s.n)
            for t in s.noted: noted.setdefault(t, s.n)
            for (t, b) in s.boxes:
                if b[0] < FRAME[0] + 2 or b[2] > FRAME[2] - 2 or b[1] < FRAME[1] or b[3] > FRAME[3]:
                    W.append(f'Sheet {s.n}: "{t[:50]}" runs outside the border.')
            for i, (t, a) in enumerate(s.boxes):
                for (u, b) in s.boxes[i + 1:]:
                    if min(a[2], b[2]) - max(a[0], b[0]) > 1 and min(a[3], b[3]) - max(a[1], b[1]) > 1.2:
                        W.append(f'Sheet {s.n}: "{t[:34]}" overlaps "{u[:34]}".')
                if t not in s.halos and any(crosses(p, q, (a[0] + 1, a[1] + 1.5, a[2] - 1, a[3] - 1)) for p, q in s.segs):
                    W.append(f'Sheet {s.n}: a line runs through "{t[:40]}".')
                for w in s.solids:
                    if min(a[2], w[2]) - max(a[0], w[0]) > 1 and min(a[3], w[3]) - max(a[1], w[1]) > 1.2:
                        W.append(f'Sheet {s.n}: "{t[:40]}" sits on a wall.')
                        break
            full = ' '.join(s.words)
            for m in re.finditer(r'\bsheets?\s+(\d+)(?:\s*(?:-|\u2013|and|,)\s*(\d+))?', full, re.I):
                for g in m.groups():
                    if g and not 1 <= int(g) <= len(self.titles):
                        B.append(f'Sheet {s.n}: refers to sheet {g}, but there are {len(self.titles)}.')
            for pat, why in [(r'~|\bapprox|\bTBD\b|\bdesired\b|\bintended\b|\bpossibl[ey]\b|\(verify\)', 'tentative wording'),
                             (r'\bcontractor to\b|\bnot in contract\b|\bN\.?I\.?C\b|\bconceptual\b|not for construction', 'bid-package wording'),
                             (r'\b[RMPEG]\d{3,4}\.\d', 'code section number (name the code only)')]:
                for m in re.finditer(pat, full, re.I):
                    W.append(f'Sheet {s.n}: {why}: "...{full[max(0, m.start() - 22):m.end() + 22]}..."')
        for t in sorted(set(drawn) - set(noted)): W.append(f'Tag {t} is on sheet {drawn[t]} with no note.')
        for t in sorted(set(noted) - set(drawn)):
            if t[0] in 'DC': W.append(f'Note {t} (sheet {noted[t]}) has no tag on a plan.')

    def save(self, outdir, name, source=None):
        self.c.save()
        self.check()
        outdir = os.path.expanduser(outdir)
        os.makedirs(outdir, exist_ok=True)
        vs = [int(m.group(1)) for f in glob.glob(os.path.join(outdir, glob.escape(name) + '_v*.pdf'))
              if (m := re.search(r'_v(\d+)\.pdf$', f))]
        v = max(vs, default=0) + 1
        out = os.path.join(outdir, f'{name}_v{v}.pdf')
        shutil.move(self.tmp, out)
        source = source or os.path.abspath(sys.argv[0])
        if source.endswith('.py'):
            d = os.path.join(outdir, 'source'); os.makedirs(d, exist_ok=True)
            shutil.copy(source, os.path.join(d, f'{name}_v{v}.py'))
        print(out)
        for h, x in (('MUST FIX BEFORE SUBMITTING', self.blockers), ('CHECK', self.warnings)):
            x = list(dict.fromkeys(x)); print(f'{h}: {len(x)}')
            for i in x: print('  -', i)
        return out


class Sheet:
    def __init__(self, ps, n, title, sub):
        self.ps, self.c, self.n = ps, ps.c, n
        self.boxes, self.words, self.tags, self.noted, self.solids = [], [], [], [], []
        self.segs, self.halos = [], set()
        c, p = self.c, ps.p
        c.setStrokeColor(INK); c.setLineWidth(1.5)
        c.rect(FRAME[0], FRAME[1], FRAME[2] - FRAME[0], FRAME[3] - FRAME[1])
        self.text(title, 32, 572, 14.5, bold=True)
        if sub: self.text(sub, 32, 556, 8.5, col='gray')
        c.setStrokeColor(LIGHT); c.setLineWidth(.6); c.line(28, 33, 764, 33)
        self.text('  \u00b7  '.join(p['footer']), L, 20, 7.5, col='gray')
        date = p.get('date') or datetime.date.today().strftime('%b %-d, %Y')
        end = f'Sheet {n} of {len(ps.titles)}'
        w = self.text(end, 766, 20, 7.5, bold=True, align='r')
        self.text(f'Permit set  \u00b7  {date}  \u00b7  ', 766 - w, 20, 7.5, col='gray', align='r')

    # ---- text --------------------------------------------------------------
    def text(self, t, x, y, size=8, bold=False, col='ink', align='l', rot=0, halo=False, track=True):
        t = clean(str(t)); f = 'Helvetica-Bold' if bold else 'Helvetica'
        w = stringWidth(t, f, size); c = self.c
        dx = {'l': 0, 'c': -w / 2, 'r': -w}[align]
        c.saveState(); c.translate(x, y); c.rotate(rot)
        if halo:
            self.halos.add(t)
            c.setFillColor(white); c.rect(dx - 1.5, -size * .25, w + 3, size * 1.12, stroke=0, fill=1)
        c.setFillColor(COL[col] if isinstance(col, str) else col); c.setFont(f, size)
        c.drawString(dx, 0, t); c.restoreState()
        lo, hi = -size * .2, size * .72
        box = (x + dx, y + lo, x + dx + w, y + hi) if not rot else (x - hi, y + dx, x - lo, y + dx + w)
        if track and t.strip(): self.boxes.append((t, box))
        self.words.append(t)
        return w

    def head(self, t, x, y, col='ink', size=10): self.text(t, x, y, size, bold=True, col=col)

    def para(self, t, x, y, width, size=8, lead=None, col='ink', bold=False):
        lead = lead or size * 1.25
        for ln in simpleSplit(clean(t), 'Helvetica-Bold' if bold else 'Helvetica', size, width):
            self.text(ln, x, y, size, bold=bold, col=col); y -= lead
        return y

    def notes(self, title, items, x, y, width, col='ink', size=7.3, gap=1.6, indent=20):
        """items: [('D1', 'Remove ...'), ...]. Returns the y below the last note."""
        self.head(title, x, y, col); y -= 14
        for tag, t in items:
            self.noted.append(tag)
            self.text(tag, x, y, size, bold=True, col=col)
            y = self.para(t, x + indent, y, width - indent, size) - gap
        return y

    def table(self, title, header, rows, x, y, widths, size=7.2, rh=14):
        self.head(title, x, y); y -= 7
        c = self.c
        for r, row in enumerate([header] + rows):
            cx = x
            for w, cell in zip(widths, row):
                c.setStrokeColor(LIGHT); c.setLineWidth(.6); c.setFillColor(HexColor('#eef2f3') if r == 0 else white)
                c.rect(cx, y - rh, w, rh, fill=1)
                if stringWidth(clean(str(cell)), 'Helvetica', size) > w - 8:
                    self.ps.warnings.append(f'Sheet {self.n}: table cell too long: "{cell}"')
                self.text(cell, cx + (w / 2 if r == 0 else 6), y - rh + 4.4, size, bold=r == 0, align='c' if r == 0 else 'l')
                cx += w
            y -= rh
        return y

    # ---- shapes ------------------------------------------------------------
    def line(self, pts, col='ink', w=.8, dash=None):
        c = self.c; c.saveState(); c.setStrokeColor(COL[col] if isinstance(col, str) else col); c.setLineWidth(w)
        if dash: c.setDash(*dash)
        p = c.beginPath(); p.moveTo(*pts[0])
        for q in pts[1:]: p.lineTo(*q)
        c.drawPath(p); c.restoreState()
        self.segs += list(zip(pts, pts[1:]))

    def rect(self, x, y, w, h, stroke='ink', fill=None, lw=.8, dash=None):
        c = self.c; c.saveState(); c.setLineWidth(lw)
        if stroke: c.setStrokeColor(COL[stroke] if isinstance(stroke, str) else stroke)
        if dash: c.setDash(*dash)
        if fill: c.setFillColor(COL[fill] if isinstance(fill, str) else fill)
        c.rect(x, y, w, h, stroke=1 if stroke else 0, fill=1 if fill else 0); c.restoreState()
        if stroke:
            q = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]; self.segs += list(zip(q, q[1:]))

    def hatch(self, x, y, w, h, col='new', step=5):
        c = self.c; c.saveState(); self.rect(x, y, w, h, col, HexColor('#dcefdc'), .9)
        p = c.beginPath(); p.rect(x, y, w, h); c.clipPath(p, stroke=0)
        i = -h
        while i < w: self.line([(x + i, y), (x + i + h, y + h)], col, .7); i += step
        c.restoreState()

    def dim(self, x0, y0, x1, y1, t, size=7, side=1):
        """Dimension line with end ticks. side: +1 puts text above/left, -1 below/right."""
        k = dict(col='ink', w=.6); v = abs(x1 - x0) < abs(y1 - y0)
        self.line([(x0, y0), (x1, y1)], **k)
        for (x, y) in ((x0, y0), (x1, y1)):
            self.line([(x - 3, y), (x + 3, y)] if v else [(x, y - 3), (x, y + 3)], **k)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if v: self.text(t, mx - 4 * side, my - size * .35, size, align='r' if side > 0 else 'l', halo=True)
        else: self.text(t, mx, my + (3 if side > 0 else -size - 1), size, align='c', halo=True)

    def callout(self, t, x, y, tx, ty, size=6.6, col='ink', align='l'):
        """Label at (x, y) with a thin leader to the target (tx, ty)."""
        w = stringWidth(clean(t), 'Helvetica', size)
        sx = x - 3 if (align == 'l') == (tx < x + w / 2) and align == 'l' else (x + w + 3 if align == 'l' else x + 3)
        self.line([(sx, y + size * .3), (tx, ty)], 'gray', .5)
        self.c.setFillColor(GRAY); self.c.circle(tx, ty, 1.1, stroke=0, fill=1)
        self.text(t, x, y, size, col=col, align=align)

    def symbol(self, kind, x, y, label=None, r=6.5, col=None, lx=None, ly=None):
        """kinds: outlet, switch, light, fan, r240, register, shutoff, smoke, co, dot."""
        c = self.c; k = col or dict(smoke='demo', co='equip', register='ink', shutoff='plumb').get(kind, 'elec'); K = COL[k]
        c.saveState(); c.setStrokeColor(K); c.setFillColor(white); c.setLineWidth(1)
        if kind in ('outlet', 'light', 'smoke', 'co'): c.circle(x, y, r, fill=1)
        if kind == 'outlet': self.line([(x - 1.8, y - r * .5), (x - 1.8, y + r * .5)], k, 1); self.line([(x + 1.8, y - r * .5), (x + 1.8, y + r * .5)], k, 1)
        if kind == 'light':
            q = r * .7; self.line([(x - q, y - q), (x + q, y + q)], k, 1); self.line([(x - q, y + q), (x + q, y - q)], k, 1)
        if kind == 'fan': c.rect(x - r, y - r, 2 * r, 2 * r, fill=1)
        c.setFillColor(K)
        if kind == 'r240':
            p = c.beginPath(); p.moveTo(x, y + r); p.lineTo(x + r, y - r * .7); p.lineTo(x - r, y - r * .7); p.close(); c.setFillColor(white); c.drawPath(p, fill=1)
        if kind == 'register': c.rect(x - 9, y - 2.8, 18, 5.6, stroke=0, fill=1)
        if kind == 'shutoff':
            q = r * .75; p = c.beginPath(); p.moveTo(x, y + q); p.lineTo(x + q, y); p.lineTo(x, y - q); p.lineTo(x - q, y); p.close(); c.drawPath(p, stroke=0, fill=1)
        if kind == 'dot': c.circle(x, y, 2, stroke=0, fill=1)
        c.restoreState()
        t = dict(switch='S', fan='EF', smoke='SA', co='CO').get(kind)
        if t: self.text(t, x, y - 2.3 if kind != 'switch' else y - 3.5, 10 if kind == 'switch' else r * .85, bold=True, col=k, align='c', track=False)
        if label: self.text(label, x if lx is None else x + lx, y - r - 7.5 if ly is None else y + ly, 6.4, bold=True, col=k, align='c' if lx is None else 'l')

    def legend(self, items, x, y, title='LEGEND', gap=12):
        """items: [('light', 'Ceiling light'), ('wall'|'demo'|'infill', 'text'), ...]"""
        self.head(title, x, y); y -= 14
        for k, t in items:
            if k == 'wall': self.rect(x, y - 1, 22, 7, None, INK)
            elif k == 'demo': self.rect(x, y - 1, 22, 7, 'demo', None, .9, (3, 2))
            elif k == 'infill': self.hatch(x, y - 1, 22, 7)
            else: self.symbol(k, x + 10, y + 2.5, r=4.6)
            self.text(t, x + 32, y, 7.3); y -= gap
        return y

    def scale_bar(self, x, y, scale, feet=4, label='GRAPHIC SCALE'):
        k = SCALES[scale]
        self.text(f'{label}: {scale}" = 1\'-0"', x, y + 14, 7.3, bold=True)
        for i in range(feet): self.rect(x + i * k, y + 5, k, 4, 'ink', INK if i % 2 == 0 else white, .6)
        for i in range(feet + 1): self.text(f'{i} FT' if i == feet else i, x + i * k - 1.5, y - 3, 6)
        self.text('At 100% print on an 11 x 8.5" sheet. Written dimensions govern.', x, y - 12, 6.2)

    def plan(self, x, top, width, depth, scale, title=None, walls=(6, 4.5, 4.5, 4.5), **k):
        return Plan(self, x, top, width, depth, scale, title, walls, **k)

    def elevation(self, x, floor, width, height, scale, title=None): return Elev(self, x, floor, width, height, scale, title)

    # ---- ready-made blocks -------------------------------------------------
    def framing_detail(self, x, y, h, ro_w, ro_h, ceiling=96, header='Header: single flat 2x4, nonstructural', wall='non-bearing wall', side=17):
        """Door rough opening, drawn to its own scale. Do not use for a bearing wall without an engineered header."""
        k = h / (ceiling + 1.5); W = ro_w + 2 * side; tan = HexColor('#efe3cb')
        X = lambda i: x + k * i
        def m(a, b, c_, d): self.rect(X(a), y + k * b, k * (c_ - a), k * (d - b), 'ink', tan, .5)
        t = ceiling
        m(0, 0, side, 1.5); m(side + ro_w, 0, W, 1.5); m(0, t - 1.5, W, t); m(0, t, W, t + 1.5)
        for i in (0, W - 1.5): m(i, 1.5, i + 1.5, t - 1.5)
        for i in (side - 3, side + ro_w + 1.5): m(i, 1.5, i + 1.5, t - 1.5)
        for i in (side - 1.5, side + ro_w): m(i, 1.5, i + 1.5, ro_h)
        m(side - 1.5, ro_h, side + ro_w + 1.5, ro_h + 1.5)
        n = max(2, round(ro_w / 16))
        for i in range(1, n + 1): a = side + ro_w * i / (n + 1); m(a, ro_h + 1.5, a + 1.5, t - 1.5)
        self.head('DOOR FRAMING DETAIL', x, y + h + 16, size=8.5)
        self.text(f'{wall}, not to scale', x, y + h + 6, 6.6)
        self.dim(X(side), y - 7, X(side + ro_w), y - 7, f'{ftin(ro_w) if ro_w >= 48 else frac(ro_w) + chr(34)} R.O.', 6.4, -1)
        self.dim(X(side + ro_w * .8), y, X(side + ro_w * .8), y + k * ro_h, f'{frac(ro_h)}" R.O.', 6.4, 1)
        rx = X(W) + 14
        for t_, hy, tx in (('Double top plate, continuous', t, W - 4), ('Cripples above header', (ro_h + t) / 2, side + ro_w * n / (n + 1) + .7),
                           (header, ro_h + .7, side + ro_w - 3), ('King stud + trimmer each side', ro_h * .6, side + ro_w + 1.5),
                           ('Bottom plate cut out at opening', 1, side + ro_w + 1)):
            ly = y + k * hy + (4 if t_[0] == 'D' else -6 if t_[0] == 'H' else 0)
            self.callout(t_, rx, ly - 2, X(tx), y + k * hy, 6.4)

    def drain_isometric(self, x, floor, fixture, wall, drain, vent, trap_aff, inlet_aff, inlet,
                        k=2.6, supply='1/2"', below='BELOW FLOOR', box=None):
        """Schematic waste, vent and supply diagram for one fixture. Heights in inches AFF; drain connects below the floor."""
        H = lambda h: floor + k * h; br, gn = HexColor('#6b4a2f'), HexColor('#2e8b57'); W = 190; wx = x + 90
        self.rect(wx, floor, W, H(96) - floor, 'gray', HexColor('#f8f7f2'), .6); self.line([(wx - 28, floor), (wx + W + 30, floor)], 'gray', 1.4)
        self.text(wall, wx + 6, H(96) - 11, 6.8, bold=True, col='gray'); self.text('FLOOR', wx - 28, floor + 4, 6.6, bold=True, col='gray')
        self.text(below, wx - 28, floor - 92, 6.6, bold=True, col='gray')
        if box: self.rect(wx + 48, H(box[0]), 38, k * (box[1] - box[0]), 'plumb', HexColor('#e6f1fb'), .9)
        ix, tx, vx = wx + 77, wx + 112, wx + 148; ty, tie, dy = H(trap_aff), H(max(inlet_aff + 6, 48) + 8), floor - 56
        self.line([(vx, H(96)), (vx, tie - 24)], 'gray', 2, (5, 2)); self.line([(wx, dy), (wx + W + 30, dy)], 'gray', 3, (7, 2))
        c = self.c; c.saveState(); c.setLineCap(1); c.setStrokeColor(br); c.setLineWidth(3)
        c.line(ix, H(inlet_aff), ix, ty - 4); c.arc(ix, ty - 12, ix + 15, ty + 4, 180, 180); c.line(ix + 15, ty - 4, ix + 15, ty + 1); c.line(ix + 15, ty + 1, tx, ty - 1); c.line(tx, ty, tx, dy)
        c.setStrokeColor(gn); c.setLineWidth(2); c.line(tx, ty, tx, tie); c.line(tx, tie, vx, tie); c.restoreState()
        for a, col in ((wx + 56, HexColor('#d63a2f')), (wx + 63, COL['plumb'])):
            self.line([(a, H(inlet_aff + 4)), (a, floor - 26)], col, 1.6); self.line([(a - 26, floor - 26), (a + 8, floor - 26)], 'gray', 1.2, (3, 2))
        q = x + 90 + W + 44
        for t, px, py, col in ((f'Existing vent (field-verify)', vx, H(88), 'gray'), (f'{vent} vent; tie in 6" or more above the flood rim', vx - 8, tie, gn),
                (f'{drain} {inlet.lower()}, top at {inlet_aff}" AFF', ix, H((inlet_aff + trap_aff) / 2 + 3), br), (f'{drain} sanitary tee: vent up, drain down', tx, ty, br),
                (f'{drain} P-trap, {trap_aff}" AFF', ix + 8, ty - 12, br), (f'{drain} drain, sloped 1/4" per ft', tx, floor - 26, br), ('Connect to existing drain (field-verify)', tx, dy, 'gray')):
            self.callout(t, q, {tx: py - 2}.get(px, py) + (9 if 'tee' in t else -11 if 'P-trap' in t else 0) - 2, px, py, 6.6, col)
        self.text(f'{supply} hot + cold', wx - 6, H(inlet_aff / 2 + 8), 6.6, col='plumb', align='r'); self.line([(wx - 4, H(inlet_aff / 2 + 8) + 2), (wx + 55, H(inlet_aff / 2 + 8) + 2)], 'gray', .5)
        self.head(f'{fixture.upper()}: DRAIN, VENT & SUPPLY', wx, H(96) + 16, size=8.5); self.text('Schematic, not to scale. Final routing by licensed plumber.', wx, H(96) + 6, 6.6)

    def reference(self, caption, image=None, what='ORIGINAL PLAN SHEET', marks=()):
        """Full-page scan. marks: [(x0, y0, x1, y1, label)] in fractions of the image, from its top left."""
        self.para(caption, 32, 550, 720, 8)
        bx, by, bw, bh = 32, 60, 728, 470
        if not image:
            self.rect(bx, by, bw, bh, 'gray', None, 1, (6, 4))
            self.text(f'INSERT SCAN OF {what} HERE', PW / 2, 300, 12, bold=True, col='demo', align='c')
            self.ps.blockers.append(f'Sheet {self.n} is a placeholder: needs the scan of the {what.lower()}.')
            return
        self.image(image, bx, by, bw, bh, marks)

    def image(self, path, bx, by, bw, bh, marks=(), align='c'):
        im = ImageReader(os.path.expanduser(path)); iw, ih = im.getSize(); k = min(bw / iw, bh / ih)
        w, h = iw * k, ih * k; x = bx + (bw - w) / 2 if align == 'c' else bx; y = by + bh - h
        self.c.drawImage(im, x, y, w, h)
        for (a, b, c_, d, t) in marks:
            self.rect(x + a * w, y + h - d * h, (c_ - a) * w, (d - b) * h, 'work', Color(.85, .38, .12, .15), 1.6, (4, 2))
            self.text(t, x + c_ * w + 4, y + h - b * h - 7, 8, bold=True, col='work', halo=True)
        return x, y, w, h

    def location_plan(self, x, y, w, h, level, image=None, work=None, rooms=None, alarms=()):
        """Key plan. Give image + work=(x0,y0,x1,y1 fractions), or rooms=[(name,x,y,w,d inches)] + work in inches.
        alarms: [('smoke'|'co', x, y)] in the same units."""
        self.head(f'LOCATION PLAN \u2014 {level.upper()}', x, y + h + 24)
        self.text('Not to scale. Existing layout for reference; area of work outlined.', x, y + h + 12, 7.5)
        if image:
            ix, iy, iw, ih = self.image(image, x, y, w, h, [(*work, 'AREA OF WORK')] if work else (), align='l')
            f = lambda a, b: (ix + a * iw, iy + ih - b * ih)
        elif rooms:
            X = max(r[1] + r[3] for r in rooms); Y = max(r[2] + r[4] for r in rooms); k = min(w / X, h / Y)
            f = lambda a, b: (x + a * k, y + h - b * k)
            for n, a, b, rw, rd in rooms:
                px, py = f(a, b + rd); self.rect(px, py, rw * k, rd * k, 'ink', HexColor('#f6f3ee'), 1.8)
                self.text(n, px + rw * k / 2, py + rd * k / 2 - 2, 6.4, col='gray', align='c')
            if work:
                a, b, a1, b1 = work; px, py = f(a, b1)
                self.rect(px, py, (a1 - a) * k, (b1 - b) * k, 'work', Color(.85, .38, .12, .15), 1.6, (4, 2))
                self.text('AREA OF WORK', x + X * k + 8, f(a1, b)[1] - 8, 8, bold=True, col='work')
                self.line([(x + X * k + 6, f(a1, b)[1] - 5), (px + (a1 - a) * k, f(a1, b)[1] - 5)], 'work', .8)
        else:
            self.rect(x, y, w, h, 'gray', None, 1, (6, 4)); self.text('INSERT FLOOR PLAN', x + w / 2, y + h / 2, 10, bold=True, col='demo', align='c')
            self.ps.blockers.append(f'Sheet {self.n}: location plan needs a floor plan of the {level.lower()}.'); return
        for kind, a, b in alarms: self.symbol(kind, *f(a, b), r=5)
        lx = x
        for kind, t in (('smoke', 'Existing smoke alarm'), ('co', 'Existing CO alarm')):
            if any(q[0] == kind for q in alarms):
                self.symbol(kind, lx + 5, y - 11, r=5); self.text(t, lx + 13, y - 13.5, 6.8); lx += 110


class Plan:
    """Room plan. walls = thickness (rear, right, front, left) in inches."""
    def __init__(self, s, x, top, width, depth, scale, title, walls, names=None, room_dims=True):
        self.s, self.x, self.top, self.w, self.d, self.k, self.t = s, x, top, width, depth, SCALES[scale] / 12, walls
        if title:
            h = top + walls[0] * self.k + 24 + 6; s.head(title, x - 34, h + 10); s.text(f'SCALE {scale}" = 1\'-0"', x - 34, h, 6.6, bold=True)
        rear, right, front, left = walls
        self._w(-left, -rear, width + right, 0); self._w(-left, depth, width + right, depth + front)
        self._w(-left, 0, 0, depth); self._w(width, 0, width + right, depth)
        if room_dims:
            s.dim(self.X(0), self.Y(-rear) + 24, self.X(width), self.Y(-rear) + 24, ftin(width))
            s.dim(self.X(-left) - 18, self.Y(depth), self.X(-left) - 18, self.Y(0), ftin(depth))
        n = dict(rear=None, right=None, front=None, left=None); n.update(names or {})
        mx, my = self.X(width / 2), self.Y(depth / 2)
        if n['rear']: s.text(n['rear'], mx, self.Y(-rear) + 5, 6.8, col='gray', align='c')
        if n['front']: s.text(n['front'], mx, self.Y(depth + front) - 40, 6.8, col='gray', align='c')
        if n['left']: s.text(n['left'], self.X(-left) - 6, my, 6.8, col='gray', align='c', rot=90)
        if n['right']: s.text(n['right'], self.X(width + right) + 11, my, 6.8, col='gray', align='c', rot=90)

    def X(self, i): return self.x + self.k * i
    def Y(self, j): return self.top - self.k * j
    def pt(self, i, j): return self.X(i), self.Y(j)

    def _w(self, a, b, c, d):
        r = (self.X(a), self.Y(d), self.k * (c - a), self.k * (d - b)); self.s.rect(*r, None, INK)
        self.s.solids.append((r[0], r[1], r[0] + r[2], r[1] + r[3]))

    def _side(self, side, a, b):
        rear, right, front, left = self.t
        return {'rear': (a, -rear, b, 0), 'front': (a, self.d, b, self.d + front),
                'left': (-left, a, 0, b), 'right': (self.w, a, self.w + right, b)}[side]

    def _cut(self, r):
        """Remove a wall piece from the drawing and from the text-on-wall check."""
        x0, y0, x1, y1 = self.X(r[0]), self.Y(r[3]), self.X(r[2]), self.Y(r[1]); out = []
        for (a, b, c, d) in self.s.solids:
            if x0 >= c or x1 <= a or y0 >= d or y1 <= b: out.append((a, b, c, d)); continue
            for q in ((a, b, x0, d), (x1, b, c, d), (a, b, c, y0), (a, y1, c, d)):
                if q[2] - q[0] > .5 and q[3] - q[1] > .5: out.append(q)
        self.s.solids[:] = out

    def opening(self, side, a, width, kind='clear', label=None):
        """a = inches along the wall from the left (rear/front) or from the rear (left/right).
        kinds: clear, window, demo (being cut or removed), infill (new wall)."""
        r = self._side(side, a, a + width); x, y = self.X(r[0]), self.Y(r[3]); w, h = self.k * (r[2] - r[0]), self.k * (r[3] - r[1])
        self.s.rect(x - (.6 if h > w else 0), y - (.6 if w > h else 0), w + (1.2 if h > w else 0), h + (1.2 if w > h else 0), None, white)
        s = self.s; self._cut(r)
        if kind == 'window':
            s.rect(x, y, w, h, 'plumb', white, .9)
            s.line([(x, y + h / 2), (x + w, y + h / 2)] if w > h else [(x + w / 2, y), (x + w / 2, y + h)], 'plumb', .9)
        elif kind == 'demo': s.rect(x, y, w, h, 'demo', None, .9, (3, 2))
        elif kind == 'infill': s.hatch(x, y, w, h)
        if label: s.text(label, x + w / 2, y + h + 4 if side == 'rear' else y - 9, 6.4, bold=True, col='gray', align='c')

    def wall(self, a, b, c, d, kind='existing'):
        """Interior wall as a rectangle in inches. kinds: existing, demo, new."""
        if kind == 'existing': return self._w(a, b, c, d)
        r = (self.X(a), self.Y(d), self.k * (c - a), self.k * (d - b))
        self.s.hatch(*r) if kind == 'new' else self.s.rect(*r, 'demo', None, .9, (3, 2))

    def door(self, hx, hy, width, closed, opened, kind='new'):
        """Hinge at (hx, hy) inches. closed/opened = leaf angle in degrees, 0 = right, 90 = toward the rear wall."""
        col, dash = dict(new=('new', None), demo=('demo', (3, 2)), existing=('gray', None), sweep=('work', (4, 3)))[kind]
        x, y = self.pt(hx, hy); r = self.k * width; a = math.radians(opened); s = self.s
        s.line([(x, y), (x + r * math.cos(a), y + r * math.sin(a))], col, 1.3, dash)
        c = s.c; c.saveState(); c.setStrokeColor(COL[col]); c.setLineWidth(.8); c.setDash(3, 2)
        c.arc(x - r, y - r, x + r, y + r, min(closed, opened), abs(opened - closed)); c.restoreState()
        q = [(x + r * math.cos(math.radians(closed + (opened - closed) * i / 24)), y + r * math.sin(math.radians(closed + (opened - closed) * i / 24))) for i in range(25)]
        s.segs += list(zip(q, q[1:]))

    def box(self, a, b, w, d, label=None, kind='new', size=7):
        """Fixture, cabinet or appliance; label may be a list of lines. kinds: new, equip, exist, demo, counter."""
        st = dict(new=('new', HexColor('#eef7ee'), None), equip=('equip', HexColor('#e8f5f0'), None), exist=('gray', None, (3, 2)),
                  demo=('demo', None, (3, 2)), counter=('gray', HexColor('#ebebeb'), None))[kind]
        self.s.rect(self.X(a), self.Y(b + d), self.k * w, self.k * d, st[0], st[1], 1, st[2])
        if label:
            ls = [label] if isinstance(label, str) else label; cy = self.Y(b + d / 2) + (len(ls) - 1) * size * .6 - size * .3
            for i, t in enumerate(ls):
                self.s.text(t, self.X(a + w / 2), cy - i * size * 1.2, size if i == 0 else size - .6, bold=i == 0,
                            col='ink' if kind == 'counter' else 'gray' if kind == 'exist' else st[0], align='c')

    def tag(self, t, a, b):
        x, y = self.pt(a, b); col = 'demo' if t[0] == 'D' else 'new'; c = self.s.c
        c.saveState(); c.setStrokeColor(COL[col]); c.setFillColor(white); c.setLineWidth(1); c.circle(x, y, 7.6, fill=1); c.restoreState()
        self.s.text(t, x, y - 2, 5.8, bold=True, col=col, align='c', track=False)
        self.s.tags.append(t); self.s.boxes.append((f'tag {t}', (x - 7, y - 7, x + 7, y + 7)))

    def dim_h(self, a, b, y, t=None, side=1): self.s.dim(self.X(a), self.Y(y), self.X(b), self.Y(y), (t or '{}').format(ftin(b - a)), 6.6, side)
    def dim_v(self, x, a, b, t=None, side=1): self.s.dim(self.X(x), self.Y(b), self.X(x), self.Y(a), (t or '{}').format(ftin(b - a)), 6.6, side)
    def symbol(self, kind, a, b, label=None, **k): self.s.symbol(kind, *self.pt(a, b), label, **k)
    def text(self, t, a, b, size=6.8, **k): self.s.text(t, *self.pt(a, b), size, **k)
    def path(self, pts, col, dash=(3, 2), w=1.4): self.s.line([self.pt(*p) for p in pts], col, w, dash)


class Elev:
    """Wall elevation, to scale. Heights are inches above the finished floor (AFF)."""
    def __init__(self, s, x, floor, width, height, scale, title):
        self.s, self.x, self.f, self.w, self.h, self.k = s, x, floor, width, height, SCALES[scale] / 12
        s.rect(x, floor, self.k * width, self.k * height, 'ink', HexColor('#fbfaf6'), 1.2)
        if title:
            s.text(title, x + self.k * width / 2, floor - 24, 8, bold=True, align='c')
            s.text(f'SCALE {scale}" = 1\'-0"', x + self.k * width / 2, floor - 33, 6.6, align='c')

    def X(self, i): return self.x + self.k * i
    def H(self, h): return self.f + self.k * h

    def box(self, a, h0, w, h1, label=None, col='gray', fill=None, dash=None, size=6.6):
        self.s.rect(self.X(a), self.H(h0), self.k * w, self.k * (h1 - h0), col, fill, .9, dash)
        if label:
            ls = [label] if isinstance(label, str) else label; cy = self.H((h0 + h1) / 2) + (len(ls) - 1) * size * .6 - size * .3
            for i, t in enumerate(ls): self.s.text(t, self.X(a + w / 2), cy - i * size * 1.2, size, bold=i == 0, col=col, align='c')

    def height(self, h0, h1, x, t='{}', side=1):
        """Vertical dimension; x in inches (negative = left of the wall)."""
        self.s.dim(self.X(x), self.H(h0), self.X(x), self.H(h1), t.format(ftin(h1 - h0) if h1 - h0 > 96 else frac(h1 - h0) + '"'), 6.4, side)
    def width(self, a, b, h, t='{}', side=1): self.s.dim(self.X(a), self.H(h), self.X(b), self.H(h), t.format(ftin(b - a)), 6.4, side)
    def symbol(self, kind, a, h, label=None, **k): self.s.symbol(kind, self.X(a), self.H(h), label, **k)
    def text(self, t, a, h, size=6.6, **k): self.s.text(t, self.X(a), self.H(h), size, **k)
