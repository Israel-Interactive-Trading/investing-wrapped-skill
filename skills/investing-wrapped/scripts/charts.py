"""Static charts for the page: every chart is drawn here as inline SVG or HTML, so the page needs no JavaScript.
Chat apps show files in viewers that may block scripts; with no scripts the page looks and works the same everywhere.
Interactions use only HTML: <details> to open a drill-down, radio buttons with labels to pick a month.
"""
import html, math

E = html.escape
ACC, RED, DEEP, SKY, SKY2, LINE, INK, WINE, ICE = '#0000CC', '#DB1222', '#092473', '#2FB3F2', '#CBECFB', '#E3E3E3', '#000', '#740911', '#EBF8FE'
MIN = '−'


def b(s): return f'<bdi dir="ltr">{s}</bdi>'


def nice(lo, hi, k=4):
    if hi <= lo: hi = lo + 1
    r = (hi - lo) / k; p = 10 ** math.floor(math.log10(r)); m = next(x for x in (1, 2, 2.5, 5, 10) if x * p >= r) * p
    out, v = [], math.ceil(lo / m) * m
    while v <= hi + 1e-9: out.append(round(v, 8)); v += m
    return out


def _f(v): return f'{v:.1f}'


def line_svg(W, H, x, series, marks=(), extra=(), fy=str, padL=58, padR=16, zero=False, year=None, every=2, ticks_k=4, label=''):
    """One line chart drawn at a fixed size. x: ISO dates. series: dicts with y, c, fill, w, dash, end. marks: dicts with i, v, c, t, fill."""
    n = len(x); T, B = 22, 30
    xs = lambda i: padL + (i / (n - 1) if n > 1 else 0) * (W - padL - padR)
    vals = [v for s in series for v in s['y']] + list(extra)
    lo, hi = min(vals), max(vals); pd = (hi - lo) * .1 or 1; lo -= pd; hi += pd
    ys = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)
    g = []
    for t in nice(lo, hi, ticks_k):
        g.append(f'<line x1="{padL}" x2="{W - padR}" y1="{_f(ys(t))}" y2="{_f(ys(t))}" stroke="{LINE}"/><text x="{padL - 10}" y="{_f(ys(t) + 5)}" text-anchor="end">{fy(t)}</text>')
    if zero and lo < 0 < hi:
        g.append(f'<line x1="{padL}" x2="{W - padR}" y1="{_f(ys(0))}" y2="{_f(ys(0))}" stroke="{INK}" stroke-width="1.4"/>')
    last, k = '', 0
    for i, d in enumerate(x):
        m = d[5:7]
        if m != last and (year is None or d[:4] == str(year)):
            if k % every == 0: g.append(f'<text x="{_f(xs(i))}" y="{H - 6}" text-anchor="middle">{int(m)}/{d[2:4]}</text>')
            k += 1
        last = m
    # end labels: keep at least 18px apart so they never overlap
    ends = sorted([[ys(s['y'][-1]), s] for s in series if s.get('end')], key=lambda e: e[0])
    for k_ in range(1, len(ends)):
        if ends[k_][0] - ends[k_ - 1][0] < 18: ends[k_][0] = ends[k_ - 1][0] + 18
    end_y = {id(s): y for y, s in ends}
    for s in series:
        p = ''.join(('L' if i else 'M') + f'{xs(i):.1f} {ys(v):.1f}' for i, v in enumerate(s['y']))
        if s.get('fill'): g.append(f'<path d="{p}L{xs(n - 1):.1f} {H - B}L{xs(0):.1f} {H - B}Z" fill="{s["c"]}" opacity=".12"/>')
        dash = f' stroke-dasharray="{s["dash"]}"' if s.get('dash') else ''
        g.append(f'<path d="{p}" fill="none" stroke="{s["c"]}" stroke-width="{s.get("w", 2.6)}"{dash} stroke-linejoin="round" stroke-linecap="round"/>')
        if s.get('end'):
            g.append(f'<text x="{xs(n - 1) + 8:.1f}" y="{end_y[id(s)] + 5:.1f}" style="fill:{s["c"]};font-weight:700">{s["end"]}</text>')
    for m in marks:
        cx, cy = xs(m['i']), ys(m['v']); up = cy > H / 2
        g.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{m.get("r", 8)}" fill="{m.get("fill", "#fff")}" stroke="{m["c"]}" stroke-width="3.5"/>')
        if m.get('t'):
            anc = 'end' if cx > W * .7 else 'start' if cx < W * .3 else 'middle'
            g.append(f'<text x="{cx:.1f}" y="{cy - 18 if up else cy + 30:.1f}" text-anchor="{anc}" style="fill:{INK};font-weight:700;paint-order:stroke;stroke:#fff;stroke-width:5px">{m["t"]}</text>')
    return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{E(label)}">{"".join(g)}</svg>'


def dual(fn, label, **kw):
    """The same chart drawn for a wide screen and for a phone; CSS shows the one that fits."""
    wide = fn(W=900, H=360, every=2, label=label, **kw)
    narrow = fn(W=360, H=300, every=3, label=label, **kw)
    return f'<div class="fig2"><div class="vw">{wide}</div><div class="vn" aria-hidden="true">{narrow}</div></div>'


def donut(items, cols, center, legend_names):
    tot = sum(v for _, v in items) or 1; a = -math.pi / 2; g = []
    R, r = 92, 58
    p = lambda an, rr: f'{100 + rr * math.cos(an):.2f} {100 + rr * math.sin(an):.2f}'
    for i, (_, v) in enumerate(items):
        if v <= 0: continue
        a1 = a + v / tot * 2 * math.pi; big = 1 if a1 - a > math.pi else 0
        if v / tot > .9999:
            g.append(f'<circle cx="100" cy="100" r="{(R + r) / 2}" fill="none" stroke="{cols[i]}" stroke-width="{R - r}"/>')
        else:
            g.append(f'<path d="M{p(a, R)}A{R} {R} 0 {big} 1 {p(a1 - .005, R)}L{p(a1 - .005, r)}A{r} {r} 0 {big} 0 {p(a, r)}Z" fill="{cols[i]}"/>')
        a = a1
    g.append(f'<text x="100" y="98" text-anchor="middle" style="font-size:30px;font-weight:800;fill:{INK}">{center[0]}</text>'
             f'<text x="100" y="122" text-anchor="middle" style="font-size:13px">{center[1]}</text>')
    svg = f'<svg viewBox="0 0 200 200" role="img" aria-label="{E(center[1])}">{"".join(g)}</svg>'
    leg = ''.join(f'<li><i style="background:{cols[i]}"></i>{legend_names[i]}<b>{b(f"{v / tot * 100:.{1 if v / tot < .01 else 0}f}%")}</b></li>' for i, (_, v) in enumerate(items))
    return svg, leg


def clock(hours, label):
    mx = max(hours) or 1; cur = hours.index(max(hours)); c, r0, r1 = 200, 92, 192
    g = [f'<circle cx="{c}" cy="{c}" r="{r0 - 6}" fill="none" stroke="rgb(255 255 255/.25)"/>']
    p = lambda a, rr: f'{c + rr * math.cos(a):.2f} {c + rr * math.sin(a):.2f}'
    for h, v in enumerate(hours):
        a0 = h / 24 * 2 * math.pi - math.pi / 2 + .02; a1 = (h + 1) / 24 * 2 * math.pi - math.pi / 2 - .02; r = r0 + (r1 - r0) * v / mx
        fill = RED if h == cur else SKY if v else 'rgb(255 255 255/.1)'
        g.append(f'<path d="M{p(a0, r0)}L{p(a0, r)}A{r:.2f} {r:.2f} 0 0 1 {p(a1, r)}L{p(a1, r0)}A{r0} {r0} 0 0 0 {p(a0, r0)}Z" fill="{fill}"/>')
    for h in (0, 6, 12, 18):
        a = h / 24 * 2 * math.pi - math.pi / 2; rr = r0 - 22
        g.append(f'<text x="{c + rr * math.cos(a):.1f}" y="{c + rr * math.sin(a) + 5:.1f}" text-anchor="middle" style="fill:#CBECFB">{h:02d}</text>')
    g.append(f'<text x="{c}" y="{c + 14}" text-anchor="middle" style="fill:#fff;font-family:Anton,sans-serif;font-size:40px">{hours[cur]}</text>')
    return f'<svg viewBox="0 0 400 400" role="img" aria-label="{E(label)}">{"".join(g)}</svg>'


def strip(days, med, W, H, every=None, label=''):
    L, R = 14, 14; f = lambda v: math.log10(v + 1); mx = f(max(days)) or 1; x = lambda v: L + f(v) / mx * (W - L - R)
    g = [f'<line x1="{L}" x2="{W - R}" y1="{H - 30}" y2="{H - 30}" stroke="{INK}"/>']; cnt = {}
    rr = 4.5 if W > 500 else 3.6; step = 10 if W > 500 else 8
    for d in days:
        cnt[d] = cnt.get(d, 0) + 1
        g.append(f'<circle cx="{x(d):.1f}" cy="{H - 40 - (cnt[d] - 1) * step:.1f}" r="{rr}" fill="{ACC}"/>')
    for t, l in ((0, 'אותו יום'), (7, 'שבוע'), (30, 'חודש'), (90, '3 חודשים')):
        if t <= max(days) and not (W < 500 and t == 7): g.append(f'<text x="{x(t):.1f}" y="{H - 8}" text-anchor="middle">{l}</text>')
    xm = x(med); anc = 'end' if xm > W * .6 else 'start'; dx = -8 if anc == 'end' else 8
    g.append(f'<line x1="{xm:.1f}" x2="{xm:.1f}" y1="10" y2="{H - 30}" stroke="{RED}" stroke-width="2" stroke-dasharray="5 4"/>'
             f'<text x="{xm + dx:.1f}" y="22" text-anchor="{anc}" style="fill:{INK};font-weight:700">חציון: {med:g} ימים</text>')
    return f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{E(label)}">{"".join(g)}</svg>'


def picker(name, items, default, caption_of, bar_html, cls):
    """Tap a column to see its caption, with radio buttons and labels only (no script).
    items: list of dicts; bar_html(i, item) returns the inner HTML of label i; caption_of(i, item) returns the caption."""
    radios = ''.join(f'<input type="radio" class="rk" name="{name}" id="{name}-{i}"{" checked" if i == default else ""}>' for i in range(len(items)))
    labels = ''.join(f'<label for="{name}-{i}" class="{it.get("cls", "")}">{bar_html(i, it)}</label>' for i, it in enumerate(items))
    caps = ''.join(f'<p class="cap c{i}">{caption_of(i, it)}</p>' for i, it in enumerate(items))
    css = ''.join(f'#{name}-{i}:checked~.{cls} label[for={name}-{i}] i{{background:{ACC}}}#{name}-{i}:checked~.{cls} label[for={name}-{i}]{{font-weight:700}}'
                  f'#{name}-{i}:checked~.caps .c{i}{{display:block}}#{name}-{i}:focus-visible~.{cls} label[for={name}-{i}]{{outline:3px solid {DEEP};outline-offset:2px}}' for i in range(len(items)))
    return f'<div class="pick">{radios}<div class="{cls}">{labels}</div><div class="caps" aria-live="polite">{caps}</div><style>{css}</style></div>'


def lum(rgb):
    f = lambda v: (v / 255) / 12.92 if v / 255 <= .03928 else ((v / 255 + .055) / 1.055) ** 2.4
    return .2126 * f(rgb[0]) + .7152 * f(rgb[1]) + .0722 * f(rgb[2])


def ink_on(rgb): return '#fff' if 1.05 / (lum(rgb) + .05) >= 4.5 else '#000'


def hexrgb(h): return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def scrub_chart(name, fn, label, n, captions, padL, padR, default=None, step_target=50):
    """A line chart with a slider underneath, without scripts, in two forms:
    - computers (when the browser supports scroll-driven CSS): a wide red handle you drag; the date card and the red
      line on the chart follow it.
    - phones and every other case: a slider track and the chart itself are made of tap zones (radio buttons and labels).
      Tap anywhere on the track or the chart and the red knob, the red line and the date card jump there. This form works
      even in chat apps' file viewers, which block scripts and in-page scrolling tricks."""
    k = max(2, min(step_target, n)); pts = sorted(set(round(j * (n - 1) / (k - 1)) for j in range(k)))
    td, tp, N = f'--td{name}', f'--tp{name}', len(pts)
    default = pts[-1] if default is None else default
    radios = ''.join(f'<input type="radio" class="rk" name="{name}" id="{name}-{i}"{" checked" if i == default else ""}>' for i in pts)

    def zones(W, xs):
        out = []
        for j, i in enumerate(pts):
            a = xs(pts[j - 1]) if j else xs(i) - (xs(pts[1]) - xs(i))
            b_ = xs(pts[j + 1]) if j + 1 < len(pts) else xs(i) + (xs(i) - xs(pts[j - 1]))
            lo, hi = max((a + xs(i)) / 2, 0), min((xs(i) + b_) / 2, W)
            p = (xs(i) - lo) / (hi - lo) * 100 if hi > lo else 50
            out.append(f'<label for="{name}-{i}" style="left:{lo / W * 100:.3f}%;width:{(hi - lo) / W * 100:.3f}%;--p:{p:.1f}%"></label>')
        return ''.join(out)

    def layer(W, H, T=22, B=30):
        xs = lambda i: padL + (i / (n - 1) if n > 1 else 0) * (W - padL - padR)
        x_first, x_last = xs(pts[0]) / W * 100, xs(pts[-1]) / W * 100
        line = (f'<div class="sline" style="top:{T / H * 100:.2f}%;height:{(H - T - B) / H * 100:.2f}%;--from:{x_last:.3f}%;--to:{x_first:.3f}%;'
                f'left:{x_last:.3f}%" aria-hidden="true"></div>')
        chart_zones = f'<div class="scrub" style="top:{T / H * 100:.2f}%;height:{(H - T - B) / H * 100:.2f}%" aria-hidden="true">{zones(W, xs)}</div>'
        track = (f'<div class="ttrack" aria-hidden="true"><i class="tbar" style="left:{x_first:.3f}%;right:{100 - x_last:.3f}%"></i>{zones(W, xs)}</div>')
        return line + chart_zones, track

    vw = layer(900, 360); vn = layer(360, 300)
    wide = fn(W=900, H=360, every=2, label=label); narrow = fn(W=360, H=300, every=3, label=label)
    fig = (f'<div class="fig2"><div class="vw"><div class="sv">{wide}{vw[0]}</div>{vw[1]}</div>'
           f'<div class="vn" aria-hidden="true"><div class="sv">{narrow}{vn[0]}</div>{vn[1]}</div></div>')
    caps = ''.join(f'<p class="cap c{i}">{captions(i)}</p>' for i in pts)
    cards = ''.join(f'<div class="scard"><p>{captions(i)}</p></div>' for i in reversed(pts))
    # phones: the bar right under the chart is a real drag surface; moving the finger moves the red knob with it
    phone = (f'<div class="pwrap" style="--pl:{padL / 360 * 100:.2f}%;--pr:{padR / 360 * 100:.2f}%"><div class="pslider" style="scroll-timeline:{tp} inline" role="group" aria-label="בחירת תאריך: גררו את העיגול האדום"><i></i></div>'
             f'<div class="pknob" aria-hidden="true"><s></s><b></b></div></div>')
    desk = (f'<div class="dcap" aria-hidden="true"><div class="film" style="--fto:{(N - 1) * 100}%">{cards}</div></div>'
            f'<div class="dslider" style="scroll-timeline:{td} inline" tabindex="0" role="group" aria-label="בחירת תאריך: גררו את הפס האדום"><i></i></div>')
    css = ''.join(f'#{name}-{i}:checked~.fig2 label[for={name}-{i}]::after{{opacity:1}}#{name}-{i}:checked~.caps .c{i}{{display:block}}'
                  f'#{name}-{i}:focus-visible~.fig2 .ttrack label[for={name}-{i}]::after{{outline:3px solid var(--ink)}}' for i in pts)
    return (f'<div class="scr" style="timeline-scope:{td},{tp};--tld:{td};--tlp:{tp};--n:{N}">{radios}{fig}{phone}<div class="caps tcaps" aria-live="polite">{caps}</div>{desk}'
            f'<p class="sdrag"><span class="tp">לחצו על הפס או על הגרף כדי לבחור תאריך</span><span class="dk"><span>◀</span> גררו את הפס האדום ימינה ושמאלה <span>▶</span></span><span class="pk"><span>◀</span> גררו את העיגול האדום ימינה ושמאלה <span>▶</span></span></p><style>{css}</style></div>')


def clock_pick(name, hours, label, cap_of):
    """24-hour clock: tap an hour to highlight it and read its count. Radio buttons and labels only."""
    mx = max(hours) or 1; cur = hours.index(max(hours)); c, r0, r1 = 200, 92, 192
    p = lambda a, rr: f'{c + rr * math.cos(a):.2f} {c + rr * math.sin(a):.2f}'
    g = [f'<circle cx="{c}" cy="{c}" r="{r0 - 6}" fill="none" stroke="rgb(255 255 255/.25)"/>']
    for h, v in enumerate(hours):
        a0 = h / 24 * 2 * math.pi - math.pi / 2 + .02; a1 = (h + 1) / 24 * 2 * math.pi - math.pi / 2 - .02; r = r0 + (r1 - r0) * v / mx
        g.append(f'<path class="w w{h}" d="M{p(a0, r0)}L{p(a0, r)}A{r:.2f} {r:.2f} 0 0 1 {p(a1, r)}L{p(a1, r0)}A{r0} {r0} 0 0 0 {p(a0, r0)}Z" fill="{SKY if v else "rgb(255 255 255/.1)"}"/>')
    for h in (0, 6, 12, 18):
        a = h / 24 * 2 * math.pi - math.pi / 2; rr = r0 - 22
        g.append(f'<text x="{c + rr * math.cos(a):.1f}" y="{c + rr * math.sin(a) + 5:.1f}" text-anchor="middle" style="fill:#CBECFB">{h:02d}</text>')
    for h, v in enumerate(hours):
        g.append(f'<text class="cn cn{h}" x="{c}" y="{c + 14}" text-anchor="middle" style="fill:#fff;font-family:Anton,sans-serif;font-size:40px">{v}</text>')
    svg = f'<svg viewBox="0 0 400 400" role="img" aria-label="{E(label)}">{"".join(g)}</svg>'
    radios = ''.join(f'<input type="radio" class="rk" name="{name}" id="{name}-{h}"{" checked" if h == cur else ""}>' for h in range(24))
    # each tap target is the hour's whole slice of the ring (cut out with clip-path), so tapping the bar itself selects the hour
    def slice_(h, ri=r0 - 12, ro=r1 + 8, k=6):
        a0 = h / 24 * 2 * math.pi - math.pi / 2; a1 = (h + 1) / 24 * 2 * math.pi - math.pi / 2
        pt = lambda a, rr: f'{(c + rr * math.cos(a)) / 4:.2f}% {(c + rr * math.sin(a)) / 4:.2f}%'
        outer = [pt(a0 + (a1 - a0) * j / k, ro) for j in range(k + 1)]; inner = [pt(a1 - (a1 - a0) * j / k, ri) for j in range(k + 1)]
        return 'polygon(' + ','.join(outer + inner) + ')'
    labels = ''.join(f'<label for="{name}-{h}" style="clip-path:{slice_(h)};-webkit-clip-path:{slice_(h)}" title="{h:02d}:00"></label>' for h in range(24))
    caps = ''.join(f'<p class="cap c{h}">{cap_of(h, hours[h])}</p>' for h in range(24))
    css = f'.ck-{name} .cn{{display:none}}.ck-{name}:has(.ckl label:hover) .caps .cap{{display:none!important}}'
    css += ''.join(f'#{name}-{h}:checked~.clockbox .w{h}{{fill:{RED}}}#{name}-{h}:checked~.clockbox .cn{h}{{display:inline}}#{name}-{h}:checked~.caps .c{h}{{display:block}}'
                   f'#{name}-{h}:focus-visible~.clockbox label[for={name}-{h}]{{outline:2px solid #fff;border-radius:50%}}'
                   f'.ck-{name}:has(label[for={name}-{h}]:hover) .w{h}{{fill:#FF8A94}}.ck-{name}:has(label[for={name}-{h}]:hover) .caps .c{h}{{display:block!important}}' for h in range(24))
    return f'<div class="pick ck-{name}">{radios}<div class="clockbox"><div class="ckw">{svg}<div class="ckl">{labels}</div></div></div><div class="caps" aria-live="polite">{caps}</div><style>{css}</style></div>'


def heat_pick(name, cells, default, cap_of):
    """Monthly returns grid: tap a month to read its exact return. cells: (month name, value or None, partial note, bg, ink)."""
    radios = ''.join(f'<input type="radio" class="rk" name="{name}" id="{name}-{i}"{" checked" if i == default else ""}>' for i, c_ in enumerate(cells) if c_[1] is not None)
    out = ''
    for i, (n, v, note, bg, ink) in enumerate(cells):
        if v is None: out += f'<div class="cell fut"><span>{n[:3]}</span><b>—</b></div>'; continue
        out += f'<label for="{name}-{i}" class="cell{" part" if note else ""}" style="background:{bg};color:{ink}"><span>{n[:3]}</span><b>{"−" if v < 0 else "+"}{abs(v * 100):.1f}%</b></label>'
    caps = ''.join(f'<p class="cap c{i}">{cap_of(i)}</p>' for i, c_ in enumerate(cells) if c_[1] is not None)
    css = ''.join(f'#{name}-{i}:checked~.hm label[for={name}-{i}]{{outline:3px solid var(--ink);outline-offset:2px}}#{name}-{i}:checked~.caps .c{i}{{display:block}}'
                  f'#{name}-{i}:focus-visible~.hm label[for={name}-{i}]{{outline:3px dashed var(--ink);outline-offset:2px}}' for i, c_ in enumerate(cells) if c_[1] is not None)
    return f'<div class="pick">{radios}<div class="hm">{out}</div><div class="caps" aria-live="polite">{caps}</div><style>{css}</style></div>'
