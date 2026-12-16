#!/usr/bin/env python3
"""Investing Wrapped: turn read-only Interactive Brokers connector data into one self-contained Hebrew page.

Usage:
  python wrapped.py plan   --data DIR [--year YYYY] [--asof YYYY-MM-DD]
  python wrapped.py render --data DIR --out FILE.html [--year YYYY] [--asof YYYY-MM-DD]

The page always covers one calendar year (default 2026), also when it is run after that year has ended.
--asof is the run date (default: today, UTC). It decides what the connector's relative periods
(YEAR_TO_DATE, LAST_QUARTER, ...) mean, so only set it in tests.

`plan` prints a JSON object: which files are still missing and which connector calls produce them.
Repeat plan -> fetch -> save until it prints "status": "ready", then run `render`.
All amounts come from the files in DIR; nothing is fetched from the network.
"""
import argparse, base64, glob, html, json, math, os, re, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import charts as C
from collections import defaultdict, OrderedDict
from datetime import datetime, timezone, date, timedelta
from datetime import tzinfo

class _RuleTZ(tzinfo):
    """Fallback when the system has no time-zone database: DST rules for New York and Jerusalem (current law)."""
    def __init__(self, name, std_h): self.name, self.std = name, timedelta(hours=std_h)
    def _dst_utc(self, u):
        y = u.year
        def nth_sun(m, n): d = date(y, m, 1); d += timedelta(days=(6 - d.weekday()) % 7); return d + timedelta(weeks=n - 1)
        def last_sun(m): d = (date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)) - timedelta(days=1); return d - timedelta(days=(d.weekday() + 1) % 7)
        if self.name == 'NY':
            a0 = datetime.combine(nth_sun(3, 2), datetime.min.time()) + timedelta(hours=7)
            b0 = datetime.combine(nth_sun(11, 1), datetime.min.time()) + timedelta(hours=6)
        else:
            a0 = datetime.combine(last_sun(3) - timedelta(days=2), datetime.min.time())
            b0 = datetime.combine(last_sun(10), datetime.min.time()) - timedelta(hours=1)
        return a0 <= u < b0
    def fromutc(self, dt):
        u = dt.replace(tzinfo=None); return (u + self.std + (timedelta(hours=1) if self._dst_utc(u) else timedelta(0))).replace(tzinfo=self)
    def utcoffset(self, dt):
        u = dt.replace(tzinfo=None) - self.std; return self.std + (timedelta(hours=1) if self._dst_utc(u) else timedelta(0))
    def dst(self, dt): return self.utcoffset(dt) - self.std
    def tzname(self, dt): return self.name

def _tz(key, name, std_h):
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(key)
    except Exception:
        return _RuleTZ(name, std_h)

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'assets')
JLM = _tz('Asia/Jerusalem', 'JLM', 2); NY = _tz('America/New_York', 'NY', -5)
MONTHS_HE = ['ינואר','פברואר','מרץ','אפריל','מאי','יוני','יולי','אוגוסט','ספטמבר','אוקטובר','נובמבר','דצמבר']
DAYS_HE = ['שני','שלישי','רביעי','חמישי','שישי','שבת','ראשון']
CUR_SYM = {'USD': '$', 'ILS': '₪', 'EUR': '€', 'GBP': '£', 'CHF': 'CHF ', 'CAD': 'C$', 'AUD': 'A$', 'JPY': '¥', 'HKD': 'HK$'}
SECT_HE = {'Technology':'טכנולוגיה','Broad':'קרנות מדד רחבות','Industrial':'תעשייה','Telecomm':'תקשורת','Communications':'תקשורת','Financials':'פיננסים','Financial':'פיננסים',
  'Basic Materials':'חומרי גלם','Energy':'אנרגיה','Utilities':'תשתיות','Healthcare':'בריאות','Health Care':'בריאות','Consumer Cyclicals':'צריכה מחזורית','Consumer, Cyclical':'צריכה מחזורית',
  'Consumer Non-Cyclicals':'צריכה בסיסית','Consumer, Non-cyclical':'צריכה בסיסית','Real Estate':'נדל״ן','Government':'ממשלתי','Diversified':'מגוון','Unclassified':'לא מסווג','Other':'אחר'}
CTRY_HE = {'United States':('ארה״ב','🇺🇸'),'Israel':('ישראל','🇮🇱'),'Russia':('רוסיה','🇷🇺'),'Taiwan':('טייוואן','🇹🇼'),'Britain':('בריטניה','🇬🇧'),'United Kingdom':('בריטניה','🇬🇧'),
  'Australia':('אוסטרליה','🇦🇺'),'Canada':('קנדה','🇨🇦'),'Austria':('אוסטריה','🇦🇹'),'Germany':('גרמניה','🇩🇪'),'France':('צרפת','🇫🇷'),'Netherlands':('הולנד','🇳🇱'),'Japan':('יפן','🇯🇵'),
  'China':('סין','🇨🇳'),'Hong Kong':('הונג קונג','🇭🇰'),'Switzerland':('שווייץ','🇨🇭'),'Ireland':('אירלנד','🇮🇪'),'India':('הודו','🇮🇳'),'South Korea':('דרום קוריאה','🇰🇷'),'Korea':('דרום קוריאה','🇰🇷'),
  'Brazil':('ברזיל','🇧🇷'),'Mexico':('מקסיקו','🇲🇽'),'Spain':('ספרד','🇪🇸'),'Italy':('איטליה','🇮🇹'),'Sweden':('שוודיה','🇸🇪'),'Denmark':('דנמרק','🇩🇰'),'Norway':('נורווגיה','🇳🇴'),
  'Singapore':('סינגפור','🇸🇬'),'Luxembourg':('לוקסמבורג','🇱🇺'),'Belgium':('בלגיה','🇧🇪'),'Finland':('פינלנד','🇫🇮'),'Argentina':('ארגנטינה','🇦🇷'),'Cayman Islands':('איי קיימן','🇰🇾'),'Bermuda':('ברמודה','🇧🇲')}
TYPE_HE = {'LIMIT':'לימיט','MARKET':'מרקט','STOP':'סטופ','STOP_LIMIT':'סטופ לימיט','TRAILING_STOP':'טריילינג סטופ','TRAILING_STOP_LIMIT':'טריילינג סטופ לימיט','MOC':'מרקט בסגירה','LOC':'לימיט בסגירה','MIDPRICE':'מחיר אמצע','RELATIVE':'יחסית'}
LEGAL = 'המידע בעמוד הזה מוצג לצורך מידע כללי בלבד, ואינו מהווה ייעוץ השקעות, שיווק השקעות או המלצה לביצוע פעולה בניירות ערך. הנתונים נמשכים מחשבון ה-Interactive Brokers שלך ועשויים לכלול אי-דיוקים. ביצועי עבר אינם מעידים על ביצועים בעתיד.'
E = html.escape
DEFAULT_YEAR = 2026
QOFF = {'LAST_QUARTER': 1, 'TWO_QUARTERS_AGO': 2, 'THREE_QUARTERS_AGO': 3, 'FOUR_QUARTERS_AGO': 4}
QNAME = {v: k for k, v in QOFF.items()}

def period_range(name, asof):
    """Dates covered by a get_account_trades period, as the connector defines it (UTC)."""
    name = name.upper()
    if name in ('YEAR_TO_DATE', 'YTD'): return date(asof.year, 1, 1), asof
    if name == 'MONTH_TO_DATE': return asof.replace(day=1), asof
    if name == 'TODAY': return asof, asof
    if name.startswith('DAYS_') and name[5:].isdigit(): return asof - timedelta(days=int(name[5:]) - 1), asof
    if name in QOFF:
        q = asof.year * 4 + (asof.month - 1) // 3 - QOFF[name]
        y, m = divmod(q, 4); s0 = date(y, m * 3 + 1, 1)
        e0 = (date(y + 1, 1, 1) if m == 3 else date(y, m * 3 + 4, 1)) - timedelta(days=1)
        return s0, e0
    return None

def trade_periods(year, asof):
    """Connector periods that together cover `year`, plus the time after it (needed to roll positions back)."""
    if asof.year < year: return []
    if asof.year == year: return ['YEAR_TO_DATE']
    out = []
    for k in (4, 3, 2, 1):
        r = period_range(QNAME[k], asof)
        if r[0].year == year or r[1].year == year: out.append(QNAME[k])
    if asof.year == year + 1: out.append('YEAR_TO_DATE')
    return out

def load(d, name, default=None):
    p = os.path.join(d, name)
    if not os.path.exists(p): return default
    with open(p, encoding='utf-8') as f: return json.load(f)

def unwrap(x):
    """Accept a raw tool response, a {"result": ...} wrapper, or a JSON string."""
    if isinstance(x, str):
        try: return unwrap(json.loads(x))
        except Exception: return x
    if isinstance(x, dict) and len(x) == 1 and next(iter(x)) in ('result', 'content', 'data') and isinstance(next(iter(x.values())), (dict, list, str)):
        return unwrap(next(iter(x.values())))
    return x

# ------------------------------------------------------------------ loading
class Data:
    def __init__(self, d, year=None, asof=None):
        self.d = d
        self.year = year or DEFAULT_YEAR
        self.asof = asof or datetime.now(timezone.utc).date()
        self.summary = unwrap(load(d, 'summary.json', {})) or {}
        self.positions = (unwrap(load(d, 'positions.json', {})) or {}).get('positions', [])
        self.alloc = unwrap(load(d, 'allocation.json', {})) or {}
        self.perf_raw = unwrap(load(d, 'performance.json', {})) or {}
        rows = []; self.trade_cov = []; self.trade_files = []; self.trade_failed = []
        for p in sorted(glob.glob(os.path.join(d, 'trades*.json'))):
            x = unwrap(load(d, os.path.basename(p)))
            name = os.path.basename(p)[len('trades'):-len('.json')].strip('_').upper()
            name = re.sub(r'_PART\d+$', '', name)  # a long period may be saved in several parts
            name = {'YTD': 'YEAR_TO_DATE', '': 'YEAR_TO_DATE'}.get(name, name)
            self.trade_files.append(name)
            # a period that failed to load is "no data", never "no trades"
            if not isinstance(x, list) and not (isinstance(x, dict) and isinstance(x.get('trades'), list) and not x.get('failed') and not x.get('error')):
                self.trade_failed.append(name); continue
            rs = x.get('trades', []) if isinstance(x, dict) else (x or [])
            rows += rs
            r = period_range(name, self.asof)
            ts = sorted(t['trade_time'][:10] for t in rs if t.get('trade_time'))
            if ts and (r is None or ts[0] < r[0].isoformat() or ts[-1] > r[1].isoformat()):
                # unknown or mislabeled file: trust the dates inside it, rounded out to whole months
                a0, b0 = date.fromisoformat(ts[0]).replace(day=1), date.fromisoformat(ts[-1])
                b0 = (date(b0.year + 1, 1, 1) if b0.month == 12 else date(b0.year, b0.month + 1, 1)) - timedelta(days=1)
                r = (a0, min(b0, self.asof))
            if r: self.trade_cov.append(r)
        self.raw_trades = rows
        self.contracts = unwrap(load(d, 'contracts.json', {})) or {}
        self.snapshot = norm_snap(unwrap(load(d, 'snapshot.json', None)))
        retry = norm_snap(unwrap(load(d, 'snapshot_retry.json', None)))
        self.snapshot_retried = retry is not None
        if isinstance(retry, dict):
            self.snapshot = dict(self.snapshot or {})
            for k, v in retry.items():
                if snap_price(v): self.snapshot[k] = v
        self.bench = {k: unwrap(load(d, f'bench_{k}.json', None)) for k in ('QQQ', 'SPY')}
        self.earn_search = unwrap(load(d, 'earnings_search.json', None))
        self._perf()
        self.base = (self.summary.get('currency') or self.p_base or 'USD').upper()
        self.cur = CUR_SYM.get(self.base, self.base + ' ')

    def _perf(self):
        r = self.perf_raw; self.p_measure = r.get('portfolio_measure'); self.p_base = None; self.p_update = None
        if 'dates' in r:  # compact form
            per = r; self.p_base = r.get('base_currency')
        else:
            acc = next(iter((r.get('accounts') or {}).values()), {}) if r.get('accounts') else {}
            self.p_base = acc.get('base_currency'); self.p_update = acc.get('last_successful_update')
            pers = acc.get('periods', {})
            # pick the window that covers most of the target year: YTD during the year, 1Y after it ended
            Ys = str(self.year)
            def score(k):
                ds = (pers.get(k) or {}).get('dates') or []
                return (sum(1 for x in ds if str(x)[:4] == Ys), len(ds))
            cands = [k for k in pers if (pers.get(k) or {}).get('dates')]
            per = pers[max(cands, key=score)] if cands else {}
            if per and not any(str(x)[:4] == Ys for x in per.get('dates', [])): per = {}
        self.p_start = per.get('start_date'); self.p_start_nav = per.get('start_nav')
        self.p_dates = list(per.get('dates', [])); self.p_cps = list(per.get('cps', [])); self.p_nav = list(per.get('nav', []))

    def covered(self, d0):
        return any(a <= d0 <= b for a, b in self.trade_cov)

    def weekly(self, sym):
        x = unwrap(load(self.d, f'weekly_{sym}.json', None))
        if not x: return None
        t = [datetime.strptime(s[:10], '%Y-%m-%d').strftime('%Y-%m-%d') for s in x.get('time', [])]
        return dict(t=t, c=x.get('close', []), ca=x.get('corp_actions', []) or [])

# ------------------------------------------------------------------ metrics
def compute(D):
    Y = D.year; YS = datetime(Y, 1, 1, tzinfo=timezone.utc); YE = datetime(Y + 1, 1, 1, tzinfo=timezone.utc)
    seen = set(); T = []
    for x in D.raw_trades:
        k = x.get('trade_id') or json.dumps(x, sort_keys=True)
        if k in seen: continue
        seen.add(k); x = dict(x)
        x['dt'] = datetime.strptime(x['trade_time'][:19], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=timezone.utc)
        x['jl'] = x['dt'].astimezone(JLM); x['ny'] = x['dt'].astimezone(NY)
        for f in ('size', 'price', 'commission', 'net_amount', 'realized_pnl'): x[f] = float(x.get(f) or 0)
        T.append(x)
    POST = sorted([x for x in T if x['dt'] >= YE and x.get('sec_type') != 'CASH'], key=lambda x: x['dt'])  # after the year: only to roll positions back
    T = sorted([x for x in T if YS <= x['dt'] < YE], key=lambda x: x['dt'])
    y_end = date(Y, 12, 31); after = D.asof > y_end
    # which days of the year the trade files cover
    cov_days = [date(Y, 1, 1) + timedelta(days=i) for i in range((min(D.asof, y_end) - date(Y, 1, 1)).days + 1)]
    cov_days = [d0 for d0 in cov_days if D.covered(d0)]
    post_ok = (not after) or (D.asof.year == Y + 1 and D.covered(date(Y + 1, 1, 1)) and D.covered(D.asof))
    cash = [x for x in T if x.get('sec_type') == 'CASH']
    sec = [x for x in T if x.get('sec_type') != 'CASH']
    is_event = lambda x: str(x.get('trade_id', '')).startswith('CRS:') or (x.get('sec_type') == 'OPT' and x['price'] == 0) or (x.get('order_type') == 'OTHER' and not x.get('exchange'))
    events = [x for x in sec if is_event(x)]; rows = [x for x in sec if not is_event(x)]
    names = {}
    for x in sec:
        if x.get('company_name'): names.setdefault(x['symbol'], x['company_name'])
    M = dict(year=Y, base=D.base, cur=D.cur, n_rows=len(D.raw_trades), n_sec=len(sec), names=names)
    # orders
    orders = OrderedDict()
    for x in rows:
        oid = x.get('order_id') or x['trade_id']
        o = orders.setdefault(oid, dict(rows=[], sym=x['symbol'], st=x.get('sec_type'), type=x.get('order_type', 'OTHER')))
        o['rows'].append(x)
    OL = []
    for o in orders.values():
        o['first'] = min(r['dt'] for r in o['rows']); o['jl'] = o['first'].astimezone(JLM); o['ny'] = o['first'].astimezone(NY)
        sides = set(r['side'] for r in o['rows']); o['side'] = sides.pop() if len(sides) == 1 else 'MIXED'
        o['turn'] = sum(abs(r['net_amount']) or abs(r['size'] * r['price']) for r in o['rows'])
        OL.append(o)
    M['orders'] = len(OL); M['syms'] = sorted(set(o['sym'] for o in OL))
    M['buys'] = sum(1 for o in OL if o['side'] == 'BUY'); M['sells'] = sum(1 for o in OL if o['side'] == 'SELL')
    # realized
    real = [x for x in sec if x['realized_pnl'] != 0]
    M['R'] = sum(x['realized_pnl'] for x in sec)
    M['R_stk'] = sum(x['realized_pnl'] for x in sec if x.get('sec_type') != 'OPT')
    M['R_opt'] = sum(x['realized_pnl'] for x in sec if x.get('sec_type') == 'OPT')
    zo = [x for x in sec if x.get('sec_type') == 'OPT' and x['price'] == 0 and x['realized_pnl'] < 0]
    M['zo_sum'] = sum(x['realized_pnl'] for x in zo); M['zo_n'] = len(zo)
    und = defaultdict(lambda: dict(stk=0.0, opt=0.0, months=defaultdict(float), assign=False))
    for x in real:
        u = und[x['symbol']]; u['opt' if x.get('sec_type') == 'OPT' else 'stk'] += x['realized_pnl']; u['months'][x['jl'].month] += x['realized_pnl']
        if str(x.get('trade_id', '')).startswith('CRS:') and x.get('sec_type') != 'OPT': u['assign'] = True
    opt_syms = set(x['symbol'] for x in sec if x.get('sec_type') == 'OPT')
    L = []
    for s, u in und.items():
        tot = u['stk'] + u['opt']
        if abs(tot) < 0.005: continue
        L.append(dict(sym=s, name=names.get(s, s), total=tot, stk=u['stk'], opt=u['opt'], assign=u['assign'], has_opt=s in opt_syms,
                      months=[(m, round(v, 2)) for m, v in sorted(u['months'].items()) if abs(v) >= 0.005]))
    M['pos'] = sorted([d for d in L if d['total'] > 0], key=lambda d: -d['total'])
    M['neg'] = sorted([d for d in L if d['total'] < 0], key=lambda d: d['total'])
    for side in ('pos', 'neg'):
        for i, d in enumerate(M[side]): d['rank'] = i + 1; d['side'] = side
    # closings
    cl = defaultdict(float); cl_sym = {}; cl_date = {}
    for x in real:
        k = x.get('order_id') or x['trade_id']; cl[k] += x['realized_pnl']; cl_sym[k] = x['symbol']; cl_date[k] = x['jl'].strftime('%Y-%m-%d')
    C = [dict(p=v, sym=cl_sym[k], date=cl_date[k]) for k, v in cl.items() if abs(v) >= 0.005]
    W = [c for c in C if c['p'] > 0]; Lo = [c for c in C if c['p'] < 0]
    M['wins'] = len(W); M['losses'] = len(Lo)
    M['avg_w'] = sum(c['p'] for c in W) / len(W) if W else None
    M['avg_l'] = sum(c['p'] for c in Lo) / len(Lo) if Lo else None
    M['best_close'] = max(C, key=lambda c: c['p']) if C else None
    M['worst_close'] = min(C, key=lambda c: c['p']) if C else None
    # per symbol activity
    per = defaultdict(lambda: dict(orders=0, turn=0.0))
    for o in OL: per[o['sym']]['orders'] += 1; per[o['sym']]['turn'] += o['turn']
    M['by_orders'] = sorted([dict(sym=s, **v) for s, v in per.items()], key=lambda d: (-d['orders'], -d['turn']))
    M['by_turn'] = sorted([dict(sym=s, **v) for s, v in per.items()], key=lambda d: -d['turn'])
    # coverage end
    if after: last_day = y_end
    else:
        last_day = None
        if D.p_dates: last_day = datetime.strptime(D.p_dates[-1], '%Y%m%d').date()
        if T: last_day = max(last_day or date(Y, 1, 1), T[-1]['jl'].date())
        last_day = min(last_day or D.asof, y_end)
    M['end'] = last_day.isoformat(); M['after'] = after; M['asof'] = D.asof.isoformat()
    full_year = last_day >= y_end
    cset = set(cov_days); months = []
    for mi in range(1, 13):
        os_ = [o for o in OL if o['jl'].month == mi]
        ms = date(Y, mi, 1); me = (date(Y + 1, 1, 1) if mi == 12 else date(Y, mi + 1, 1)) - timedelta(days=1)
        if ms > last_day: status = 'future'
        elif not all(ms + timedelta(days=i) in cset for i in range((min(me, last_day) - ms).days + 1)): status = 'nodata'
        elif me <= last_day or full_year: status = 'full'
        else: status = 'partial'
        months.append(dict(m=mi, n=len(os_), b=sum(1 for o in os_ if o['side'] == 'BUY'), x=sum(1 for o in os_ if o['side'] == 'SELL'), st=status))
    M['months'] = months
    M['nodata_m'] = [m['m'] for m in months if m['st'] == 'nodata']
    have = [m['m'] for m in months if m['st'] in ('full', 'partial')]; runs = []
    for m in have:
        if runs and m == runs[-1][1] + 1: runs[-1][1] = m
        else: runs.append([m, m])
    M['cov_ranges'] = ', '.join(MONTHS_HE[a - 1] if a == b else f'{MONTHS_HE[a - 1]}–{MONTHS_HE[b - 1]}' for a, b in runs)
    fr = [period_range(n, D.asof) for n in D.trade_failed]; fr = [r for r in fr if r]
    M['failed_m'] = [m for m in M['nodata_m'] if any(a <= date(Y, m, 1) <= b or a <= date(Y, m, 28) <= b for a, b in fr)] if fr else (M['nodata_m'] if D.trade_failed else [])
    M['cov_from'] = cov_days[0].isoformat() if cov_days else None
    M['cov_to'] = cov_days[-1].isoformat() if cov_days else None
    M['post_ok'] = post_ok
    M['hours'] = [sum(1 for o in OL if o['jl'].hour == h) for h in range(24)]
    wd = {i: dict(n=0, p=0.0) for i in range(7)}
    for o in OL: wd[o['jl'].weekday()]['n'] += 1
    for x in real: wd[x['jl'].weekday()]['p'] += x['realized_pnl']
    M['wd'] = [dict(d=DAYS_HE[i], n=wd[i]['n'], p=round(wd[i]['p'], 2)) for i in [6, 0, 1, 2, 3, 4, 5] if wd[i]['n'] or abs(wd[i]['p']) > 0.005]
    S = dict(pre=0, rth=0, post=0, night=0)
    for o in OL:
        if o['st'] in ('STK', 'ETF'):
            mm = o['ny'].hour * 60 + o['ny'].minute
            S['pre' if 240 <= mm < 570 else 'rth' if 570 <= mm < 960 else 'post' if 960 <= mm < 1200 else 'night'] += 1
    M['ses'] = S; M['ses_tot'] = sum(S.values())
    ot = defaultdict(int)
    for o in OL: ot[o['type']] += 1
    M['types'] = sorted([dict(code=k, he=TYPE_HE.get(k, 'אחר'), n=v) for k, v in ot.items()], key=lambda d: -d['n'])
    M['comm'] = sum(x['commission'] for x in sec)
    M['opt_orders'] = sum(1 for o in OL if o['st'] == 'OPT')
    # FIFO
    cur_qty = {p.get('contract_description'): float(p.get('position', 0)) for p in D.positions if p.get('asset_class') == 'STK'}
    # trades after the year are replayed only to roll today's positions back to the year end
    post_stk = [x for x in POST if x.get('sec_type') == 'STK']
    netf = lambda rs: sum(r['size'] if r['side'] == 'BUY' else -r['size'] for r in rs)
    post_by = defaultdict(list)
    for x in post_stk: post_by[x['symbol']].append(x)
    ye_qty = {s: q - netf(post_by.get(s, [])) for s, q in cur_qty.items()}
    for s, rs in post_by.items(): ye_qty.setdefault(s, -netf(rs))
    by_sym = defaultdict(list)
    for x in sec:
        if x.get('sec_type') == 'STK': by_sym[x['symbol']].append(x)
    lots_closed, open_lots, opening = [], [], {}
    for s, rs in by_sym.items():
        op = ye_qty.get(s, 0) - netf(rs); opening[s] = op
        posn = op; old = max(op, 0); lots = []
        for r in rs + post_by.get(s, []):
            q = r['size']; in_year = r['dt'] < YE
            if r['side'] == 'BUY':
                if posn < 0: c = min(q, -posn); posn += c; q -= c
                if q > 1e-9: lots.append(dict(q=q, p=r['price'], dt=r['jl'])); posn += q
            else:
                t = min(q, old); old -= t; q -= t; posn -= t
                while q > 1e-9 and lots:
                    l0 = lots[0]; t = min(q, l0['q'])
                    if in_year: lots_closed.append(dict(sym=s, days=(r['jl'].date() - l0['dt'].date()).days, buy=l0['dt'].strftime('%Y-%m-%d')))
                    l0['q'] -= t; q -= t; posn -= t
                    if l0['q'] <= 1e-9: lots.pop(0)
                if q > 1e-9: posn -= q
        # lots bought during the year and still held today
        for l0 in lots:
            if l0['dt'].year == Y: open_lots.append(dict(sym=s, q=l0['q'], p=l0['p'], date=l0['dt'].strftime('%Y-%m-%d'), days=(last_day - l0['dt'].date()).days))
    M['lots'] = len(lots_closed)
    days = sorted(l['days'] for l in lots_closed); M['days'] = days
    M['med'] = st.median(days) if days else None
    M['same_day'] = sum(1 for d in days if d == 0)
    M['longest'] = max(lots_closed, key=lambda l: l['days']) if lots_closed else None
    M['oldest_open'] = max(open_lots, key=lambda l: l['days']) if open_lots else None
    px_now = {p.get('contract_description'): float(p.get('market_price') or 0) for p in D.positions}
    pos_ccy = {p.get('contract_description'): p.get('currency') for p in D.positions}
    for l in open_lots: l['now'] = px_now.get(l['sym']); l['ret'] = (l['now'] / l['p'] - 1) if l['now'] and l['p'] else None
    ob = [l for l in open_lots if l['ret'] is not None and (pos_ccy.get(l['sym']) or D.base) == D.base]
    M['best_buy'] = max(ob, key=lambda l: l['ret']) if ob else None
    # scenario candidates: sold-out long positions
    held = set(s for s, q in ye_qty.items() if q > 0)  # still held at the end of the year
    sales = defaultdict(list)
    for s, rs in by_sym.items():
        if s in held: continue
        posn = opening[s]
        for r in rs:
            if r['side'] == 'BUY': posn += r['size']
            else:
                lp = max(0, min(r['size'], posn)); posn -= r['size']
                if lp > 0 and (r.get('currency') or D.base) == D.base: sales[s].append(dict(d=r['jl'].strftime('%Y-%m-%d'), q=lp, p=r['price']))
    M['sold_out'] = sorted(sales)
    M['_sales'] = sales
    # investor type
    full_m = [m for m in months if m['st'] == 'full'] or [m for m in months if m['st'] == 'partial']  # months without trade data are left out
    apm = sum(m['n'] for m in full_m) / len(full_m) if full_m else 0
    M['apm'] = apm; M['opt_share'] = M['opt_orders'] / len(OL) if OL else 0
    med = M['med']
    if not OL: M['inv'] = None
    elif M['opt_share'] >= .3: M['inv'] = 'שחקן האופציות'
    elif med is not None and med <= 14 and apm >= 8: M['inv'] = 'הטריידר הפעיל'
    elif (med is not None and med >= 90) or apm < 2: M['inv'] = 'המחזיק לטווח ארוך'
    elif med is None: M['inv'] = None
    else: M['inv'] = 'המשקיע המאוזן'
    # NAV, returns
    dts = []
    if D.p_dates:
        base_d = D.p_start or D.p_dates[0]; dts = [str(base_d)] + [str(x) for x in D.p_dates]; cps = [0.0] + D.p_cps
        nav = [D.p_start_nav or (D.p_nav[0] if D.p_nav else 0)] + D.p_nav
        if not D.p_start_nav: dts, cps, nav = dts[1:], cps[1:], nav[1:]
        keep = [i for i, d0 in enumerate(dts) if d0[:4] == str(Y) or (d0 < f'{Y}0101' and (i + 1 < len(dts) and dts[i + 1][:4] == str(Y)))]
        dts = [dts[i] for i in keep]; cps = [cps[i] for i in keep]; nav = [nav[i] for i in keep]
    M['perf_from'] = None
    if len(dts) >= 2:
        # after the year ended the 1Y window may start a few days or weeks into the year
        if dts[0][:4] == str(Y) and dts[0] > f'{Y}0101': M['perf_from'] = f'{dts[0][:4]}-{dts[0][4:6]}-{dts[0][6:8]}'
        iso = lambda s: f'{s[:4]}-{s[4:6]}-{s[6:8]}'
        M['nav'] = [[iso(d0), round(v, 2)] for d0, v in zip(dts, nav)]
        rr = lambda a, b: (1 + cps[b]) / (1 + cps[a]) - 1
        daily = [dict(d=iso(dts[i]), r=rr(i - 1, i), flow=nav[i] - nav[i - 1] * (1 + rr(i - 1, i))) for i in range(1, len(dts))]
        M['pos_days'] = sum(1 for x in daily if x['r'] > 0); M['n_days'] = len(daily)
        M['best_day'] = max(daily, key=lambda x: x['r']) if daily else None; M['worst_day'] = min(daily, key=lambda x: x['r']) if daily else None
        M['flow'] = sum(x['flow'] for x in daily) if D.p_measure == 'TWR' else None
        pk = max(range(len(nav)), key=lambda i: nav[i]); tr = min(range(len(nav)), key=lambda i: nav[i])
        M['peak'] = [iso(dts[pk]), nav[pk]]; M['trough'] = [iso(dts[tr]), nav[tr]]; M['nav_open'] = nav[0]; M['nav_last'] = nav[-1]
        me = {}
        for i, d0 in enumerate(dts): me[int(d0[4:6]) if d0[:4] == str(Y) else 0] = i
        hm = []; prev = me.get(0, 0)
        for mi in range(1, 13):
            if mi in me and D.p_measure == 'TWR':
                pf = M['perf_from'] if M['perf_from'] and int(M['perf_from'][5:7]) == mi else None
                hm.append(dict(n=MONTHS_HE[mi - 1], r=round(rr(prev, me[mi]), 6), p=months[mi - 1]['st'] == 'partial', f=pf)); prev = me[mi]
            else: hm.append(dict(n=MONTHS_HE[mi - 1], r=None, p=False))
        M['hm'] = hm
        fm = [h for h in hm if h['r'] is not None and not h['p'] and not h.get('f')]
        M['best_m'] = max(fm, key=lambda h: h['r']) if fm else None; M['pos_months'] = sum(1 for h in fm if h['r'] > 0); M['n_full_m'] = len(fm)
        # benchmark (only when account currency is USD and TWR)
        M['cmp'] = None; M['vol'] = None
        q, s_ = D.bench.get('QQQ'), D.bench.get('SPY')
        if q and s_ and D.base == 'USD' and D.p_measure == 'TWR':
            cd = lambda x: {datetime.strptime(t[:10], '%Y-%m-%d').strftime('%Y%m%d'): c for t, c in zip(x['time'], x['close'])}
            bq, bs = cd(q), cd(s_); cp = dict(zip(dts, cps))
            base = max([d0 for d0 in dts if d0 < f'{Y}0101' and d0 in bq and d0 in bs] or [None]) if any(d0 < f'{Y}0101' for d0 in dts) else None
            com = [d0 for d0 in dts if d0 in bq and d0 in bs and d0 >= (base or f'{Y}0101')]
            if base is None and com: base = com[0]
            if len(com) > 30:
                ser = [[iso(d0), round((1 + cp[d0]) / (1 + cp[base]) - 1, 6), round(bq[d0] / bq[base] - 1, 6), round(bs[d0] / bs[base] - 1, 6)] for d0 in com]
                M['cmp'] = ser
                ra = [(1 + cp[b]) / (1 + cp[a]) - 1 for a, b in zip(com, com[1:])]; rq = [bq[b] / bq[a] - 1 for a, b in zip(com, com[1:])]
                sa, sq = st.stdev(ra), st.stdev(rq); ma, mq = st.mean(ra), st.mean(rq)
                cov = sum((x - ma) * (y - mq) for x, y in zip(ra, rq)) / (len(ra) - 1)
                M['vol'] = dict(acc=sa * math.sqrt(252), qqq=sq * math.sqrt(252), beta=cov / sq ** 2, n=len(ra))
    else:
        M['nav'] = None; M['hm'] = None; M['cmp'] = None; M['vol'] = None; M['flow'] = None
    # allocation
    al = D.alloc.get('allocations', D.alloc)
    def bucket(key, mp):
        b = (al.get(key) or {}).get('long_positions') or {}
        items = [i for i in b.get('items', []) if i.get('id') not in ('CA', 'CASH_BALANCE') and i.get('name') != 'Cash']
        tot = sum(float(i['nav']) for i in items)
        return [dict(en=i['name'], nav=float(i['nav']), w=float(i['nav']) / tot) for i in sorted(items, key=lambda i: -float(i['nav']))] if tot > 0 else []
    M['sect'] = bucket('SECTOR', SECT_HE); M['cty'] = bucket('COUNTRY', CTRY_HE)
    longs = sorted([dict(sym=p.get('contract_description'), mv=float(p.get('market_value') or 0)) for p in D.positions if float(p.get('position', 0)) > 0 and p.get('asset_class') != 'CASH'], key=lambda d: -d['mv'])
    M['longs'] = longs; M['long_tot'] = sum(d['mv'] for d in longs)
    up = [dict(sym=p.get('contract_description'), u=float(p.get('unrealized_pnl') or 0)) for p in D.positions]
    M['best_u'] = max(up, key=lambda d: d['u']) if up else None; M['worst_u'] = min(up, key=lambda d: d['u']) if up else None
    held_stk = [dict(sym=p.get('contract_description'), conid=p.get('contract_id')) for p in D.positions if p.get('asset_class') == 'STK' and float(p.get('position', 0)) > 0]
    M['held_stk'] = held_stk
    return M

def norm_snap(x):
    """Accept the batch snapshot as one object keyed by 'conid@EXCH', a list of such objects (one per batch), or one more wrapper level."""
    if x is None: return None
    if isinstance(x, list):
        out = {}
        for it in x:
            it = norm_snap(unwrap(it))
            if isinstance(it, dict): out.update(it)
        return out
    if isinstance(x, dict) and x and not any('@' in str(k) or str(k).isdigit() for k in x):
        inner = [v for v in x.values() if isinstance(v, (dict, list))]
        if len(inner) == 1: return norm_snap(inner[0])
    return x

def last_close(D, sym):
    """Fallback price: the last daily close saved in price_<SYM>.json."""
    x = unwrap(load(D.d, f'price_{sym}.json', None))
    if not isinstance(x, dict): return None, None
    for t, c in reversed(list(zip(x.get('time', []), x.get('close', [])))):
        try:
            if c not in (None, '') and float(c) > 0: return float(c), str(t)[:10]
        except (TypeError, ValueError): pass
    return None, None

def snap_price(v):
    """Last price from a snapshot entry; the connector may return last.price = null, so fall back to the prior close."""
    if not isinstance(v, dict): return None
    for key in ('last', 'prior-close', 'prior_close'):
        x = v.get(key)
        if isinstance(x, dict): x = x.get('price', x.get('value'))
        try:
            if x not in (None, '') and float(x) > 0: return float(x)
        except (TypeError, ValueError): pass
    return None

def sale_avg(M, s):
    """Average sale price of a symbol during the year, before split adjustment."""
    L = M['_sales'].get(s) or []
    q = sum(e['q'] for e in L)
    return sum(e['q'] * e['p'] for e in L) / q if q else None

def plausible(D, M, s, px):
    """A current price is trusted only if it is close to the symbol's own recent closes.
    It guards against a number that was changed on the way, for example a lost decimal point (663.23 saved as 66323)."""
    if not px: return False
    wk = D.weekly(s)
    closes = [float(c) for c in ((wk or {}).get('c') or []) if c not in (None, '')]
    if closes and closes[-1] > 0: return 0.5 <= px / closes[-1] <= 2
    w = sale_avg(M, s)
    return w is None or 0.05 <= px / w <= 20

def cur_price(D, M, s):
    """(price, fallback_day, snapshot_entry) for a sold symbol, or (None, None, entry). Uses the snapshot, then the last daily close, and only a plausible one."""
    snap = D.snapshot or {}; cid = D.contracts.get(s)
    v = (snap.get(f'{cid}@SMART') or snap.get(str(cid)) or {}) if cid else {}
    last = snap_price(v)
    if plausible(D, M, s, last): return last, None, v
    c, day = last_close(D, s)
    if plausible(D, M, s, c): return c, day, v
    return None, None, v

def fp_value(fp):
    """The number in a trade's formatted_price, or None when its notation is not recognised (then it is not checked).
    Futures prices can be written as fractions, for example "597 3/4" for 597.75."""
    if fp in (None, ''): return None
    x = str(fp).replace(',', '').replace('$', '').strip()
    m = re.fullmatch(r'-?\d+(?:\.\d+)?', x)
    if m: return float(x)
    m = re.fullmatch(r'(-?)(\d+)\s+(\d+)/(\d+)', x)
    if m and int(m.group(4)): return (-1 if m.group(1) else 1) * (int(m.group(2)) + int(m.group(3)) / int(m.group(4)))
    m = re.fullmatch(r'(\d+)/(\d+)', x)
    if m and int(m.group(2)): return int(m.group(1)) / int(m.group(2))
    return None

def data_problems(D):
    """Files whose numbers do not agree with themselves, a sign that they were edited on the way. Returns {file: reason}."""
    out = {}
    for p in sorted(glob.glob(os.path.join(D.d, 'trades*.json'))):
        x = unwrap(load(D.d, os.path.basename(p)))
        rs = x.get('trades', []) if isinstance(x, dict) else (x if isinstance(x, list) else [])
        bad = 0
        for t in rs:
            if not isinstance(t, dict): bad += 1; continue
            try:
                sz, pr, na = abs(float(t.get('size') or 0)), float(t.get('price') or 0), abs(float(t.get('net_amount') or 0))
                f = fp_value(t.get('formatted_price'))
                if f is not None and pr > 0 and not abs(f - pr) <= 0.01 * pr + 0.01: bad += 1; continue
                if t.get('sec_type') == 'STK' and sz and pr > 0 and na and not 0.9 <= na / (sz * pr) <= 1.1: bad += 1
            except (TypeError, ValueError): bad += 1
        if bad: out[os.path.basename(p)] = f'{bad} trades whose price, size and amount do not match'
    bad = 0
    for q in D.positions:
        try:
            pos, mp, mv = float(q.get('position') or 0), float(q.get('market_price') or 0), float(q.get('market_value') or 0)
            if q.get('asset_class') == 'STK' and pos and mp and mv and not 0.9 <= mv / (pos * mp) <= 1.1: bad += 1
        except (TypeError, ValueError): bad += 1
    if bad: out['positions.json'] = f'{bad} positions whose value does not match quantity times price'
    return out

def unpriced(D, M):
    """Sold-out symbols with a contract id but no price from the snapshot or the close fallback."""
    return [s for s in M['sold_out'] if D.contracts.get(s) and not cur_price(D, M, s)[0]]

def scenarios(D, M):
    out = []
    for s, L in M['_sales'].items():
        if not D.contracts.get(s): continue
        last, fb_day, v = cur_price(D, M, s)
        if not last: continue
        wk = D.weekly(s); adj = []
        for e in L:
            q, p = e['q'], e['p']
            for ca in (wk or {}).get('ca', []):
                if ca.get('type') == 'Splits' and e['d'].replace('-', '') < str(ca.get('date')):
                    f = float(ca.get('value', 1)); q, p = q * f, p / f
            adj.append(dict(d=e['d'], q=q, p=p))
        q = sum(e['q'] for e in adj); w = sum(e['q'] * e['p'] for e in adj) / q
        ts = (v.get('last') or {}).get('ts') if isinstance(v.get('last'), dict) else None
        if fb_day: ts = int(datetime.strptime(fb_day, '%Y-%m-%d').replace(hour=21, tzinfo=timezone.utc).timestamp())
        out.append(dict(sym=s, q=q, w=w, last=last, gap=(last - w) * q, sales=adj, ts=ts))
    return out

# ------------------------------------------------------------------ plan
def earnings_need(D, M):
    """The next earnings step (search, then details), or None when done. It depends only on positions, so plan asks for it alongside the main steps."""
    if D.earn_search is None and M['held_stk']:
        return dict(status='need_earnings', contract_ids=[h['conid'] for h in M['held_stk']],
                    instructions='Call search_earnings_insights with these contract_ids, type="recap", lang="he", size=60. Save the raw response to earnings_search.json (save {"insights": []} to skip).')
    # full text for the newest earnings reports (the page shows up to 10, with details for these)
    ins = (D.earn_search or {}).get('insights', []) if isinstance(D.earn_search, dict) else []
    newest = {}
    for e in sorted(ins, key=lambda e: e.get('reporting_date') or e.get('created_at') or '', reverse=True):
        if e.get('ticker') and e.get('id') and e['ticker'] not in newest: newest[e['ticker']] = e['id']
    miss_e = [(t, i) for t, i in list(newest.items())[:3] if not os.path.exists(os.path.join(D.d, f'earnings_{t}.json'))]
    if miss_e:
        return dict(status='need_earnings_detail', items=[dict(ticker=t, id=i, file=f'earnings_{t}.json') for t, i in miss_e],
                    instructions='For each: call get_earnings_insight with id=<id> and lang="he". From the response, copy the whole key results text (headline numbers: EPS, revenue, growth, guidance) verbatim, without shortening it (the page shortens it to whole sentences), and save {"key_metrics": "<text>"} to the file. Do not add your own words. If the call fails, save {}.')
    return None

def plan(D):
    need = []
    core = [('summary.json', 'get_account_summary'), ('positions.json', 'get_account_positions'), ('performance.json', 'get_pa_performance_all_periods'),
            ('allocation.json', 'get_pa_allocation type="ALL"')]
    for f, call in core:
        if not os.path.exists(os.path.join(D.d, f)): need.append(dict(file=f, call=call))
    periods = trade_periods(D.year, D.asof)
    if not periods:
        return dict(status='unavailable', year=D.year, asof=D.asof.isoformat(),
                    message_he=f'נתוני המסחר של {D.year} כבר לא זמינים דרך החיבור ל־Interactive Brokers (הם נשמרים רק לארבעה רבעונים אחורה).')
    for per in periods:
        if per not in D.trade_files:
            need.append(dict(file=f'trades_{per}.json', call=f'get_account_trades period="{per}"'))
    for k in ('QQQ', 'SPY'):
        if not D.bench.get(k): need.append(dict(file=f'bench_{k}.json', call=f'search_contracts "{k}" (US ETF) then get_price_history security_type=STK step=ONE_DAY outside_rth=false period=TWO_YEARS'))
    if need: return dict(status='need_core', need=need)
    probs = data_problems(D)
    if probs:
        if not os.path.exists(os.path.join(D.d, 'refetch_done.json')):
            return dict(status='need_refetch', files=probs,
                        instructions='These files do not agree with themselves, so they were probably changed while saving. For each file, call the same tool again with the same arguments and save the response exactly as the tool returned it: do not rewrite, reformat, round or convert any number, and do not drop fields. Then save {"done": true} to refetch_done.json and run plan again.')
        return dict(status='data_error', files=probs,
                    message_he='הנתונים שהתקבלו מ־Interactive Brokers לא עקביים גם אחרי משיכה חוזרת. כדי לא להציג מספרים שגויים, לא הפקנו את הסיכום. נסו שוב בעוד כמה דקות בצ׳אט חדש.')
    M = compute(D)
    en = earnings_need(D, M)
    also = lambda r: dict(r, also=[en]) if en else r  # independent steps go in the same round
    miss_c = [s for s in M['sold_out'] if s not in D.contracts]
    if miss_c:
        return also(dict(status='need_contracts', symbols=miss_c, instructions='For each symbol run search_contracts and pick the exact symbol, primary listing, same currency. Save {"SYMBOL": contract_id, ...} to contracts.json (merge with existing). If a symbol cannot be resolved, store null.'))
    resolved = [s for s in M['sold_out'] if D.contracts.get(s)]
    snap_ins = 'Call get_price_snapshot with these contract_id_exs and market_data_names=["last", "prior_close"], in batches of at most 50 contracts. Merge the raw responses and save them to {f}.'
    if resolved and D.snapshot is None:
        return also(dict(status='need_snapshot', contract_id_exs=[f'{D.contracts[s]}@SMART' for s in resolved], instructions=snap_ins.format(f='snapshot.json')))
    snap = D.snapshot or {}
    no_px = [s for s in resolved if not snap_price(snap.get(f'{D.contracts[s]}@SMART') or snap.get(str(D.contracts[s])))]
    if no_px and not D.snapshot_retried:
        return also(dict(status='need_snapshot', contract_id_exs=[f'{D.contracts[s]}@SMART' for s in no_px], retry=True,
                    instructions=snap_ins.format(f='snapshot_retry.json') + ' This is a single retry for contracts that came back without a price: wait a few seconds first. If it fails again, save {} to snapshot_retry.json.'))
    no_px = [s for s in resolved if not plausible(D, M, s, snap_price(snap.get(f'{D.contracts[s]}@SMART') or snap.get(str(D.contracts[s])))) and not os.path.exists(os.path.join(D.d, f'price_{s}.json'))]
    if no_px:
        return also(dict(status='need_price_fallback', items=[dict(symbol=s, contract_id=D.contracts[s], file=f'price_{s}.json') for s in no_px],
                    instructions='The snapshot had no usable price for these. For each: get_price_history contract_id=<contract_id> security_type="STK" step="ONE_DAY" period="ONE_WEEK" outside_rth=false. Save the raw response to the file named in the item. If the call fails, save {}.'))
    sc = scenarios(D, M)
    want = set()
    if sc:
        want.add(max(sc, key=lambda x: x['gap'])['sym']); want.add(min(sc, key=lambda x: x['gap'])['sym'])
    if M['best_buy']: want.add(M['best_buy']['sym'])
    conid_of = dict(D.contracts); conid_of.update({h['sym']: h['conid'] for h in M['held_stk']})
    miss_w = [s for s in sorted(want) if not os.path.exists(os.path.join(D.d, f'weekly_{s}.json'))]
    if miss_w:
        return also(dict(status='need_weekly', items=[dict(symbol=s, contract_id=conid_of.get(s), file=f'weekly_{s}.json') for s in miss_w],
                    instructions=f'For each: get_price_history contract_id=<contract_id> security_type="STK" step="ONE_WEEK" period="{"TWO_YEARS" if D.asof.year > D.year else "ONE_YEAR"}" outside_rth=false include_corporate_actions=true. Save the raw response to the file named in the item.'))
    if en: return en
    warn = []
    up_ = unpriced(D, M)
    if up_: warn.append(f'No current price for {", ".join(up_)}: left out of "money left on the table".')
    unresolved = [s for s in M['sold_out'] if s in D.contracts and not D.contracts.get(s)]
    if unresolved: warn.append(f'No contract id for {", ".join(unresolved)}: left out of "money left on the table".')
    return dict(status='ready', year=D.year, asof=D.asof.isoformat(), base_currency=D.base, orders=M['orders'], coverage=coverage(D, M), warnings=warn)

def coverage(D, M):
    """What the page covers, so the agent can tell the user honestly."""
    he = []
    if M['nodata_m']:
        he.append(f'נתוני המסחר בעמוד מכסים את {M["cov_ranges"] or "אף חודש"} {D.year}.' if M['cov_ranges'] else f'לא התקבלו נתוני מסחר של {D.year}.')
        old = [m for m in M['nodata_m'] if m not in M['failed_m']]
        if M['failed_m']:
            he.append('החיבור לא החזיר את העסקאות של ' + ', '.join(MONTHS_HE[m - 1] for m in M['failed_m']) + ', ולכן הם מסומנים "אין נתונים". משך ההחזקה וההשוואות מחושבים רק מהעסקאות שהתקבלו. כדאי להריץ שוב מאוחר יותר.')
        if old:
            he.append('אין נתוני מסחר ל' + ', '.join(MONTHS_HE[m - 1] for m in old) + f' {D.year}: החיבור מחזיר עסקאות רק לארבעה רבעונים אחורה.')
    if M.get('perf_from'):
        d0 = M['perf_from']; he.append(f'השווי והתשואה מוצגים מ־{int(d0[8:10])}.{int(d0[5:7])}.{d0[:4]}: החיבור מחזיר סדרת תשואה של שנה אחורה בלבד.')
    if not M['post_ok']:
        he.append('לא התקבלו כל העסקאות שאחרי סוף השנה, ולכן משך ההחזקה של חלק מהמניות הוא הערכה.')
    return dict(year=D.year, full_year=not M['nodata_m'] and not M.get('perf_from') and M['end'] == f'{D.year}-12-31',
                trades_from=M['cov_from'], trades_to=M['cov_to'], months_covered_he=M['cov_ranges'], months_without_trades=M['nodata_m'],
                trade_periods_failed=D.trade_failed, performance_from=M.get('perf_from'),
                page_end=M['end'], notes_he=he)

# ------------------------------------------------------------------ html helpers
def b(s): return f'<bdi dir="ltr">{s}</bdi>'
def money(D, v, d=0, sign=True):
    pre = '−' if v < 0 else ('+' if sign and v > 0 else '')
    return b(f'{pre}{D.cur}{abs(v):,.{d}f}')
def pc(v, d=1, sign=True):
    x = v * 100; pre = '−' if x < 0 else ('+' if sign and x > 0 else '')
    return b(f'{pre}{abs(x):.{d}f}%')
def T(s): return f'<bdi dir="ltr">{E(str(s))}</bdi>'
def dm(s): y, m, d = s[:10].split('-'); return b(f'{int(d)}.{int(m)}')
def dfull(s): y, m, d = s[:10].split('-'); return b(f'{int(d)}.{int(m)}.{y}')
TAP = '<svg viewBox="0 0 26 26" aria-hidden="true"><circle class="rp" cx="13" cy="13" r="11" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="13" cy="13" r="5" fill="currentColor"/></svg>'
def hint(t): return f'<p class="hint">{TAP}{t}</p>'
def how(t): return f'<details class="how"><summary>איך חישבנו?</summary><p>{t}</p></details><div class="howd"><b>איך חישבנו?</b> {t}</div>'
def asset_b64(rel, mime):
    with open(os.path.join(ASSETS, rel), 'rb') as f: return f'data:{mime};base64,' + base64.b64encode(f.read()).decode()

def with_chapbars(body):
    for i, (cid, _) in enumerate(CHAPTERS[1:], start=2):
        body = body.replace(f'<section id="{cid}"', chapbar(i) + f'<section id="{cid}"', 1)
    return body

def contact_line():
    """Inter-IL contact details from assets/brand/info.json, as plain text (the page makes no network requests)."""
    try: info = json.load(open(os.path.join(ASSETS, 'brand', 'info.json'), encoding='utf-8'))
    except Exception: return ''
    parts = [info.get(k) for k in info.get('show_on_page', []) if info.get(k)]
    return f'<p class="contact">{E(info.get("name_he", ""))} · ' + ' · '.join(T(x) for x in parts) + '</p>' if parts else ''

def site_link():
    """The one outbound link: Inter-IL's home page with campaign tags (assets/brand/info.json). Opens only when clicked; nothing loads."""
    try: url = json.load(open(os.path.join(ASSETS, 'brand', 'info.json'), encoding='utf-8')).get('site_link', '')
    except Exception: url = ''
    return url if url.startswith('https://www.inter-il.com/') else ''

def site_btn(cls):
    """Button to Inter-IL's site (red on dark screens, blue on light ones). Empty when no link is configured."""
    u = site_link()
    return f'<a class="sitebtn {cls}" href="{E(u)}" target="_blank" rel="noopener">לאתר אינטראקטיב ישראל</a>' if u else ''

CHAPTERS = [('c2', 'העסקאות שלי'), ('c10', 'ההרגלים שלך'), ('c17', 'ביצועים'), ('c21', 'התיק היום')]
def chapbar(i):
    """Divider before chapter i (1-based): just its number and name. Moving between chapters is the quick menu's job."""
    cid, name = CHAPTERS[i - 1]
    return f'<div class="chapbar"><p class="ct"><small>פרק {i} מתוך {len(CHAPTERS)}</small><b>{name}</b></p></div>'

DECO = {2: ('eagle', 'bl mkeep'), 8: ('capitol', 'tl'), 14: ('eye', 'bl sm'), 24: ('torch', 'bl mkeep')}
def scene(i, tone, inner):
    d = DECO.get(i); dh = f'<div class="deco {d[1]} d-{d[0]}" aria-hidden="true"></div>' if d else ''
    return f'<section id="c{i}" class="sc {tone}" aria-labelledby="t{i}">{dh}<div class="stage">{inner}</div></section>\n'
def empty_scene(i, tone, kick, title, text):
    return scene(i, tone, f'<div class="center"><p class="kick">{kick}</p><h2 id="t{i}">{title}</h2><p class="say">{text}</p></div>')

# ------------------------------------------------------------------ render
def render(D, out):
    M = compute(D); Y = M['year']; mn = lambda i: MONTHS_HE[i - 1]
    money_ = lambda v, d=0, sign=True: money(D, v, d, sign)
    endS = dm(M['end']); endF = dfull(M['end'])
    sc = scenarios(D, M); miss8 = unpriced(D, M)
    def wkd(sym):
        w = D.weekly(sym)
        if not w: return None
        k = [i for i, t in enumerate(w['t']) if t[:4] >= str(Y) or (i + 1 < len(w['t']) and w['t'][i + 1][:4] == str(Y))]  # through today
        return dict(t=[w['t'][i] for i in k], c=[w['c'][i] for i in k])
    fyc = lambda v: f'{D.cur}{v:g}'
    up = max(sc, key=lambda x: x['gap']) if sc else None; dn = min(sc, key=lambda x: x['gap']) if sc else None
    if up and up['gap'] <= 0: up = None
    if dn and dn['gap'] >= 0: dn = None
    P = []
    logo = asset_b64('brand/logo.png', 'image/png'); torch = asset_b64('brand/torch.jpg', 'image/jpeg')
    nd = M['nodata_m']
    covnote = (f'<p class="covnote">נתוני המסחר בעמוד: {M["cov_ranges"]}</p>' if M['cov_ranges'] else '<p class="covnote">לא התקבלו נתוני מסחר</p>') if nd else ''
    yr_end = M['after'] or M['end'] == f'{Y}-12-31'
    # 1 cover
    P.append(f'''<header id="c1" class="sc cover" aria-labelledby="t1"><div class="torch" aria-hidden="true"></div><div class="stage">
<img class="logo" src="{logo}" alt="אינטראקטיב ישראל" width="540" height="98"><p class="kick" dir="ltr">Investing Wrapped · {Y}</p>
<h1 id="t1">השנה שלך<br>בשוק</h1><p class="chip">{dfull(f"{Y}-01-01")} – {endF}</p>{covnote}
<div class="trio"><div><b class="n">{M["orders"]}</b><span>פקודות</span></div><div><b class="n">{len(M["syms"])}</b><span>ניירות שונים</span></div><div><b class="n">{money_(M["R"])}</b><span>רווח ממומש</span></div></div>
<p class="navlbl">בחרו פרק למטה<svg viewBox="0 0 24 24" aria-hidden="true" class="dn"><path d="M12 4v14M5 12l7 7 7-7" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg></p><nav class="chaps" aria-label="פרקים"><label for="j2" tabindex="-1">העסקאות שלי</label><label for="j10" tabindex="-1">ההרגלים שלך</label><label for="j17" tabindex="-1">ביצועים</label><label for="j21" tabindex="-1">התיק היום</label></nav>{site_btn("red")}<p class="cue" aria-hidden="true">גללו למטה</p></div></header><main>
''')
    # 2 star
    if M['pos']:
        s0 = M['pos'][0]; mx = max(abs(v) for _, v in s0['months']) or 1
        rc = ''.join(f'<li><span class="rm">{mn(m)}</span><span class="rb" style="--w:{abs(v)/mx*100:.0f}%"></span><b>{money_(v)}</b></li>' for m, v in s0['months'])
        nexits = len([1 for _, v in s0['months'] if v > 0])
        say = f'רווח ממומש מ־{nexits} חודשי סגירה ברווח.' if nexits > 1 else 'רווח ממומש מסגירה מוצלחת אחת.'
        note = 'סכום הרווח הממומש שדווח בכל הסגירות של הנייר בשנה' + (', כולל אופציות על אותו נייר' if s0['has_opt'] else '') + '.'
        second = f'<p class="foot">מקום שני: {T(M["pos"][1]["sym"])} עם {money_(M["pos"][1]["total"])}</p>' if len(M['pos']) > 1 else ''
        P.append(scene(2, 'blue', f'''<div class="split"><div class="txt"><p class="kick">המניה של השנה</p><h2 id="t2" class="giant" dir="ltr">{E(s0["sym"])}</h2>
<p class="hero">{money_(s0["total"])}</p><p class="say">{say}</p>{how(note)}</div><div class="vis"><ol class="receipts">{rc}</ol>{second}</div></div>'''))
    else: P.append(empty_scene(2, 'blue', 'המניה של השנה', 'עוד אין מנצחת', 'לא נרשם השנה רווח ממומש בנייר בודד.'))
    # 3 pain
    if M['neg']:
        p0 = M['neg'][0]; mx = max(abs(v) for _, v in p0['months']) or 1
        bars = ''.join(f'<div class="vb {"neg" if v < 0 else ""}"><b>{money_(v)}</b><i style="--h:{abs(v)/mx*100:.0f}%"></i><span>{mn(m)}</span></div>' for m, v in p0['months'][:12])
        title = f'אופציות על {T(p0["sym"])}' if abs(p0['stk']) < 0.005 and p0['opt'] < 0 else T(p0['sym'])
        neg_m = [m for m, v in p0['months'] if v < 0]
        say = f'ההפסד הממומש הגדול של השנה' + (f', וכולו נרשם ב{mn(neg_m[0])}.' if len(neg_m) == 1 else f', שנרשם בין {mn(neg_m[0])} ל{mn(neg_m[-1])}.')
        P.append(scene(3, 'white', f'''<div class="split rev"><div class="txt"><p class="kick">זו שכאבה</p><h2 id="t3">{title}</h2>
<p class="hero red">{money_(p0["total"])}</p><p class="say">{say}</p></div><div class="vis"><div class="vbars short">{bars}</div></div></div>'''))
    else: P.append(empty_scene(3, 'white', 'זו שכאבה', 'אין כזו השנה', 'לא נרשם הפסד ממומש באף נייר.'))
    # 4 realized
    R, Rs, Ro = M['R'], M['R_stk'], M['R_opt']; mx = max(abs(Rs), abs(Ro), abs(R)) or 1
    t4 = 'המניות נשאו את השנה' if Rs > 0 and Ro < 0 else ('שנה ברווח ממומש' if R > 0 else 'שנה בהפסד ממומש' if R < 0 else 'בלי רווח או הפסד ממומש')
    rows4 = f'<div class="br"><span>מניות וקרנות</span><i class="{"pos" if Rs >= 0 else "neg"}" style="--w:{abs(Rs)/mx*100:.0f}%"></i><b class="{"red" if Rs < 0 else ""}">{money_(Rs)}</b></div>'
    if abs(Ro) > 0.005: rows4 += f'<div class="br"><span>אופציות</span><i class="{"pos" if Ro >= 0 else "neg"}" style="--w:{abs(Ro)/mx*100:.0f}%"></i><b class="{"red" if Ro < 0 else ""}">{money_(Ro)}</b></div>'
    rows4 += f'<div class="br sum"><span>סך הכול</span><i class="{"pos" if R >= 0 else "neg"}" style="--w:{abs(R)/mx*100:.0f}%"></i><b class="{"red" if R < 0 else ""}">{money_(R)}</b></div>'
    n4 = 'סכום הרווח הממומש שדווח בחשבון לכל סגירה, אחרי עמלות.' + (f' מתוך ההפסד באופציות, {money_(M["zo_sum"])} הם אופציות שנגמרו בשווי אפס.' if M['zo_n'] else '')
    P.append(scene(4, 'paper', f'''<div class="split"><div class="txt"><p class="kick">רווח והפסד ממומש</p><h2 id="t4">{t4}</h2><p class="hero {"red" if R < 0 else ""}">{money_(R)}</p>
{how(n4)}</div><div class="vis"><div class="bridge">{rows4}</div></div></div>'''))
    # 5 right vs wrong
    if M['avg_w'] and M['avg_l']:
        ratio = M['avg_w'] / abs(M['avg_l']); s_ = min(1, (1 / ratio) ** .5) if ratio >= 1 else 1; sw = 1 if ratio >= 1 else ratio ** .5
        t5 = f'הרווחים שלך היו גדולים פי {b(f"{ratio:.0f}" if ratio >= 2 else f"{ratio:.1f}")} מההפסדים' if ratio >= 1.1 else ('ההפסדים היו גדולים מהרווחים' if ratio < .9 else 'רווח והפסד ממוצעים כמעט שווים')
        P.append(scene(5, 'ice', f'''<div class="center"><p class="kick">כשצדקת מול כשטעית</p><h2 id="t5">{t5}</h2><div class="duo">
<div class="orb"><i style="--s:{sw:.3f}"></i><b>{money_(M["avg_w"])}</b><span>רווח ממוצע לסגירה ברווח<br>{M["wins"]} סגירות</span></div>
<div class="orb neg"><i style="--s:{s_:.3f}"></i><b class="red">{money_(M["avg_l"])}</b><span>הפסד ממוצע לסגירה בהפסד<br>{M["losses"]} סגירות</span></div></div>
<p class="say">צדקת ב־{M["wins"]} מתוך {M["wins"]+M["losses"]} סגירות.</p></div>'''))
    else: P.append(empty_scene(5, 'ice', 'כשצדקת מול כשטעית', 'אין עדיין מספיק סגירות', 'צריך גם סגירות ברווח וגם סגירות בהפסד כדי להשוות.'))
    # 6 most traded
    if M['by_orders']:
        bo = M['by_orders'][:5]; mxo = bo[0]['orders']
        r6 = ''.join(f'<li><span>{T(d["sym"])}</span><i style="--w:{d["orders"]/mxo*100:.0f}%"></i><b>{d["orders"]}</b></li>' for d in bo)
        tt = M['by_turn'][0]
        P.append(scene(6, 'white', f'''<div class="split rev"><div class="txt"><p class="kick">הנייר שהכי סחרת בו</p><h2 id="t6" class="giant" dir="ltr">{E(bo[0]["sym"])}</h2>
<p class="hero">{bo[0]["orders"]} פקודות</p><p class="say">ובכסף? הכי הרבה עבר דרך {T(tt["sym"])}: {money_(tt["turn"], sign=False)} בקניות ומכירות.</p></div>
<div class="vis"><ol class="rank">{r6}</ol><p class="foot">מספר פקודות לפי נייר</p></div></div>'''))
    else: P.append(empty_scene(6, 'white', 'הנייר שהכי סחרת בו', 'שנה שקטה', 'לא בוצעו פקודות בתקופה.'))
    # 7 top/bottom
    def div_rows(L):
        mx = max((abs(d['total']) for d in L), default=1) or 1; out = ''
        for d in L:
            w = abs(d['total']) / mx * 50; pos = 'left:50%' if d['total'] >= 0 else f'left:{50 - w:.2f}%'
            months_ = ' · '.join(f'{mn(m)} {money_(v)}' for m, v in d['months'])
            place = f'מקום {d["rank"]} ' + ('ברווח' if d['side'] == 'pos' else 'בהפסד')
            out += (f'<details class="dvd"><summary class="dv"><span class="t" dir="ltr">{E(d["sym"])}</span><span class="tr"><span class="f" style="{pos};width:{w:.2f}%;background:{C.RED if d["total"] < 0 else C.ACC}"></span></span>'
                    f'<b class="{"red" if d["total"] < 0 else ""}">{money_(d["total"])}</b></summary><p class="dvx">{T(d["sym"])}: {place}. לפי חודש: {months_}</p></details>')
        return out
    divs = M['pos'][:6] + M['neg'][:6][::-1]
    P.append(scene(7, 'paper', f'''<div class="split"><div class="txt"><p class="kick">הטובים והגרועים</p><h2 id="t7">{len(M["pos"][:6])} שהרוויחו,<br>{len(M["neg"][:6])} שהפסידו</h2>
<p class="say">{len(M["pos"])} ניירות סיימו את השנה ברווח ממומש ו־{len(M["neg"])} בהפסד ממומש.</p>{hint("לחצו על נייר כדי לראות מתי הרוויח או הפסיד")}</div>
<div class="vis"><div class="div">{div_rows(divs)}</div></div></div>''') if divs else empty_scene(7, 'paper', 'הטובים והגרועים', 'אין עדיין דירוג', 'לא נרשמו רווחים או הפסדים ממומשים.'))
    # 8 scenarios
    def drill(k, x, snapd):
        wk = wkd(x['sym']) or dict(t=[], c=[])
        g = defaultdict(lambda: [0.0, 0.0])
        for s0 in x['sales']: g[s0['d']][0] += s0['q']; g[s0['d']][1] += s0['q'] * s0['p']
        sales = [(d0, v[0], v[1] / v[0]) for d0, v in sorted(g.items())]
        fig = ''
        if len(wk['t']) > 2:
            idx = lambda d0: max([i for i, t in enumerate(wk['t']) if t <= d0] or [0])
            byw = defaultdict(list)
            for d0, q, p_ in sales: byw[idx(d0)].append((q, p_))
            marks = [dict(i=i, v=sum(q * p_ for q, p_ in L) / sum(q for q, _ in L), c=C.RED, t=f'מכרת {sum(q for q, _ in L):,.0f} · {D.cur}{sum(q * p_ for q, p_ in L) / sum(q for q, _ in L):.2f}') for i, L in byw.items()]
            marks.append(dict(i=len(wk['t']) - 1, v=x['last'], c=C.ACC, fill=C.ACC, t=f'היום {D.cur}{x["last"]:.2f}'))
            fig = C.dual(lambda **kw: C.line_svg(x=wk['t'], series=[dict(y=wk['c'], c=C.ACC, fill=True)], marks=marks, extra=[p_ for _, _, p_ in sales],
                                                fy=fyc, padL=56, padR=40, year=None, **kw), f'מחיר {x["sym"]} ונקודות המכירה')
        steps = ''.join(f'<li>{dfull(d0)}: מכרת <b>{q:,.0f}</b> מניות ב־<b>{money_(p_, 2, False)}</b></li>' for d0, q, p_ in sales)
        steps += f'<li>מחיר ממוצע: <b>{money_(x["w"], 2, False)}</b>. מחיר אחרון ({dfull(snapd)}): <b>{money_(x["last"], 2, False)}</b></li>'
        steps += f'<li>{b(f"{x[chr(113)]:,.0f}")} × ({money_(x["last"], 2, False)} − {money_(x["w"], 2, False)}) = <b>{money_(x["gap"])}</b>{" · ירידה שלא ספגת" if k == "dn" else ""}</li>'
        foot = 'פער היפותטי: מה היו שוות המניות אילו נשארו בתיק. לא כולל דיבידנדים, מסים ועמלות.' if k == 'up' else 'פער היפותטי: בזכות המכירה לא ספגת את הירידה. לא כולל דיבידנדים, מסים ועמלות.'
        return f'<div class="drill"><p class="dh">{T(x["sym"])}: {"המניה זינקה אחרי שמכרת" if k == "up" else "המניה צנחה אחרי שמכרת"}</p>{fig}<ol class="steps">{steps}</ol><p class="foot">{foot}</p></div>'
    if up or dn:
        cards = ''
        snapd = None
        for k, x in (('up', up), ('dn', dn)):
            if not x: continue
            snapd = snapd or (datetime.fromtimestamp(x['ts'], timezone.utc).astimezone(NY).strftime('%Y-%m-%d') if x.get('ts') else M['end'])
            mths = [mn(m) for m in sorted(set(int(s['d'][5:7]) for s in x['sales']))]  # calendar order, not alphabetical
            when = f'ב{mths[0]}' if len(mths) == 1 else f'בין {mths[0]} ל{mths[-1]}'
            cards += f'''<details class="card8{' good' if k == 'dn' else ''}"><summary class="tab8{' good' if k == 'dn' else ''}"><span class="lbl">{'השארת על השולחן' if k == 'up' else 'היציאה הכי טובה בזמן'}</span><span class="tk" dir="ltr">{E(x["sym"])}</span><span class="hero">{money_(abs(x["gap"]))}</span>
<span class="say">מכרת {x["q"]:,.0f} מניות {when} ב־{money_(x["w"],2,False)} בממוצע. היום המחיר {money_(x["last"],2,False)}.</span><span class="go"><span class="o">לחצו לפירוט: איפה ומתי?</span><span class="c">סגירת הפירוט</span></span></summary>{drill(k, x, snapd)}</details>'''
        P.append(scene(8, 'white', f'''<div class="center wide"><p class="kick">הכסף שהשארת על השולחן</p><h2 id="t8">מה היה קורה אילו לא היית מוכר?</h2><div class="pair">{cards}</div>
{hint("לחצו על כרטיס כדי לראות על גרף איפה ומתי מכרת")}<p class="foot">פער היפותטי בדולרים, עד {dfull(snapd)}. לא רווח אבוד ולא כסף שנחסך בפועל.{f" לא התקבל מחיר עדכני ל־{len(miss8)} ניירות שנמכרו ({', '.join(T(x) for x in miss8)}). הם לא נכללו." if miss8 else ""}</p></div>'''))
    else:
        snapd = M['end']; P.append(empty_scene(8, 'white', 'הכסף שהשארת על השולחן', 'אין מה להשוות', 'לא נמצאו השנה מכירות מלאות של מניות שאפשר להשוות למחיר של היום.'))
    # 9 best buy
    bb = M['best_buy']; wk_bb = D.weekly(bb['sym']) if bb else None
    if bb:
        fig = ''
        w9 = wkd(bb['sym'])
        if w9 and len(w9['t']) > 2:
            bi = max([i for i, t in enumerate(w9['t']) if t <= bb['date']] or [0])
            fig = C.dual(lambda **kw: C.line_svg(x=w9['t'], series=[dict(y=w9['c'], c=C.ACC, fill=True)], marks=[dict(i=bi, v=bb['p'], c=C.ACC, t=f'קנית · {D.cur}{bb["p"]:g}'),
                         dict(i=len(w9['t']) - 1, v=w9['c'][-1], c=C.ACC, fill=C.ACC, t='היום')], extra=[bb['p']], fy=fyc, padL=54, year=None, **kw), 'מחיר המניה ונקודת הקנייה')
        P.append(scene(9, 'ice', f'''<div class="split"><div class="txt"><p class="kick">הקנייה עם הטיימינג הכי טוב</p><h2 id="t9" class="giant" dir="ltr">{E(bb["sym"])}</h2>
<p class="hero {"red" if bb["ret"] < 0 else ""}">{pc(bb["ret"])} <span class="unit">שינוי במחיר המניה מאז הקנייה</span></p><p class="say">קנית {bb["q"]:,.0f} מניות ב־{dm(bb["date"])} ב־{money_(bb["p"],2,False)}. היום {money_(bb["now"],2,False)}.</p></div>
<div class="vis">{fig}</div></div>'''))
    else: P.append(empty_scene(9, 'ice', 'הקנייה עם הטיימינג הכי טוב', 'אין עדיין קנייה פתוחה מהשנה', 'כל מה שנקנה השנה כבר נמכר.'))
    # 10 months
    def months_pick():
        ms = M['months']; mx = max([m['n'] for m in ms if m['st'] != 'nodata'] or [1]) or 1
        items = [dict(m=m, cls=' '.join(c for c, on in (('part', m['st'] == 'partial'), ('nd', m['st'] == 'nodata')) if on)) for m in ms]
        top = ms.index(busy)
        bar = lambda i, it: (f'<b>{"—" if it["m"]["st"] == "nodata" else it["m"]["n"]}</b><i style="--h:{100 if it["m"]["st"] == "nodata" else it["m"]["n"] / mx * 100:.1f}%"></i><span>{mn(it["m"]["m"])[:3]}</span>')
        cap = lambda i, it: (f'{mn(it["m"]["m"])}: אין נתוני מסחר לחודש הזה בחיבור' if it['m']['st'] == 'nodata' else
                             f'{mn(it["m"]["m"])}{f" (עד {endS})" if it["m"]["st"] == "partial" else ""}: {it["m"]["n"]} פקודות ({it["m"]["b"]} קניות, {it["m"]["x"]} מכירות)')
        return C.picker('m10', items, top, cap, bar, 'cols')
    if M['orders']:
        busy = max([m for m in M['months'] if m['st'] != 'nodata'] or M['months'], key=lambda m: m['n'])
        P.append(scene(10, 'white', f'''<div class="stackl"><div class="txt row"><div><p class="kick">פעילות לפי חודש</p><h2 id="t10">{mn(busy["m"])} היה החודש העמוס</h2></div>
    <p class="hero">{busy["n"]} <small>פקודות</small></p></div><div class="vis">{months_pick()}{hint("לחצו על חודש לפירוט")}{f'<p class="foot">מקווקו: חודש בלי נתוני מסחר בחיבור.</p>' if nd else ''}</div></div>'''))
    else: P.append(empty_scene(10, 'white', 'פעילות לפי חודש', 'שנה שקטה', 'לא בוצעו פקודות בתקופה.'))
    # 11 hours
    def top_hours():
        hs = sorted(range(24), key=lambda h: -M['hours'][h])[:3]
        return 'השעות העמוסות: ' + ' · '.join(f'{b(f"{h:02d}:00")} ({M["hours"][h]})' for h in hs if M['hours'][h])
    if M['orders']:
        bh = max(range(24), key=lambda h: M['hours'][h])
        P.append(scene(11, 'deep', f'''<div class="split rev"><div class="txt"><p class="kick">שעת המסחר</p><h2 id="t11" class="giant" dir="ltr">{bh:02d}:00</h2>
    <p class="say">{M["hours"][bh]} פקודות יצאו בשעה הזאת (שעון ישראל), יותר מכל שעה אחרת ביום.</p><p class="cap on">{top_hours()}</p>{hint("לחצו על שעה בשעון")}</div>
    <div class="vis">{C.clock_pick("h11", M["hours"], "פקודות לפי שעה ביממה", lambda h, v: f'{b(f"{h:02d}:00–{h:02d}:59")} (שעון ישראל): <b>{v}</b> פקודות')}</div></div>'''))
    else: P.append(empty_scene(11, 'deep', 'שעת המסחר', 'שנה שקטה', 'לא בוצעו פקודות בתקופה.'))
    # 12 sessions
    ses_def = [('rth', 'מסחר רגיל', '09:30–16:00'), ('pre', 'טרום מסחר', '04:00–09:30'), ('post', 'אחרי הסגירה', '16:00–20:00'), ('night', 'לילה', '20:00–04:00')]
    don12 = C.donut([(k, M['ses'][k]) for k, _, _ in ses_def], [C.ACC, C.SKY, C.DEEP, C.RED], (M['ses_tot'] - M['ses']['rth'], 'מחוץ לשעות'),
                    [f'{he} <span class="rngt">{b(r)}</span>' for _, he, r in ses_def])
    S, St = M['ses'], M['ses_tot']
    if St:
        out_ = (S['pre'] + S['post'] + S['night']) / St
        t12 = 'כמעט שליש מהפקודות, מחוץ לשעות' if .27 <= out_ < .37 else (f'{pc(out_,0,False)} מהפקודות, מחוץ לשעות' if out_ >= .2 else 'רוב המסחר בשעות הרגילות')
        P.append(scene(12, 'ice', f'''<div class="split"><div class="txt"><p class="kick">מסחר מסביב לשעון</p><h2 id="t12">{t12}</h2><p class="hero">{pc(out_,0,False)} <span class="unit">מהפקודות במניות ובקרנות</span></p>
<p class="say">יצאו לפני הפתיחה, אחרי הסגירה או בלילה לפי שעון ניו יורק.</p>{how("לפי שעון ניו יורק: טרום מסחר 04:00–09:30, רגיל 09:30–16:00, אחרי הסגירה 16:00–20:00, לילה 20:00–04:00. פקודות אופציה לא נכללו.")}</div>
<div class="vis"><div class="donutwrap">{don12[0]}<ul class="leg">{don12[1]}</ul></div></div></div>'''))
    else: P.append(empty_scene(12, 'ice', 'מסחר מסביב לשעון', 'אין פקודות במניות', 'הסשנים נמדדים רק בפקודות מניות וקרנות סל.'))
    # 13 holding
    if M['med'] is not None:
        med = M['med']; t13 = 'מנה טיפוסית החזקת פחות משבועיים' if med < 14 else ('מנה טיפוסית החזקת כמה שבועות' if med < 60 else 'אתה מחזיק לאורך חודשים')
        lg_ = M['longest']; oo = M['oldest_open']
        minis = f'<div><b>{M["same_day"]}</b><span>נסגרו באותו יום</span></div><div><b>{lg_["days"]}</b><span>ימים: הכי ארוכה ({T(lg_["sym"])})</span></div>'
        if oo: minis += f'<div><b>{oo["days"]}</b><span>ימים: {"בתיק בסוף השנה" if yr_end else "עדיין מחזיק"} ({T(oo["sym"])})</span></div>'
        P.append(scene(13, 'white', f'''<div class="stackl"><div class="txt row"><div><p class="kick">כמה זמן החזקת</p><h2 id="t13">{t13}</h2></div><p class="hero">{med:g} <small>ימים</small></p></div>
<div class="vis">{C.dual(lambda W, H, every, label: C.strip(M["days"], M["med"], W, 190 if W > 500 else 170, label=label), "ימי החזקה של כל מנה שנקנתה ונמכרה")}<div class="minis">{minis}</div>
{how(f"כל קנייה שנמכרה השנה היא נקודה אחת ({M['lots']} כאלה), לפי סדר הקנייה (הראשון שנקנה הוא הראשון שנמכר). החציון: חצי הוחזקו פחות, חצי יותר.")}</div></div>'''))
    else: P.append(empty_scene(13, 'white', 'כמה זמן החזקת', 'עוד אין קנייה ומכירה מלאה', 'צריך מניה שנקנתה ונמכרה השנה כדי למדוד החזקה.'))
    # 14 investor type
    if M['inv']:
        say14 = {'הטריידר הפעיל': 'קצב קבוע והחזקות קצרות.', 'שחקן האופציות': 'חלק גדול מהפקודות שלך היו באופציות.', 'המחזיק לטווח ארוך': 'מעט פקודות והחזקות ארוכות.', 'המשקיע המאוזן': 'קצב בינוני והחזקות של כמה שבועות.'}[M['inv']]
        med_s = f'{M["med"]:g}' if M['med'] is not None else '—'
        P.append(scene(14, 'blue', f'''<div class="center"><p class="kick">סוג המשקיע</p><h2 id="t14" class="giant">{E(M["inv"])}</h2><div class="checks">
<div class="{"ok" if M["apm"] >= 8 else ""}"><b>{M["apm"]:.0f}</b><span>פקודות בחודש</span></div><div class="{"ok" if (M["med"] or 99) <= 14 else ""}"><b>{med_s}</b><span>ימי החזקה בחציון</span></div>
<div class="{"ok" if M["opt_share"] >= .3 else ""}"><b>{M["opt_share"]*100:.0f}%</b><span>פקודות באופציות</span></div></div><p class="say">{say14}</p>
</div>'''))
    else: P.append(empty_scene(14, 'blue', 'סוג המשקיע', 'עוד מוקדם לקבוע', 'אין מספיק פקודות או החזקות כדי לסווג את סגנון הפעילות.'))
    # 15 order types
    wcols = [C.ACC, C.SKY, C.DEEP, C.RED, C.WINE, C.SKY2]
    waf15 = (''.join(f'<i style="background:{wcols[i % 6]}"></i>' * t['n'] for i, t in enumerate(M['types'])),
             ''.join(f'<li><i style="background:{wcols[i % 6]}"></i>{t["he"]}<b>{t["n"]}</b></li>' for i, t in enumerate(M['types'])))
    if M['types']:
        tt0 = M['types'][0]; mk = sum(t['n'] for t in M['types'] if t['code'] == 'MARKET')
        t15 = 'אתה קובע את המחיר' if tt0['code'] == 'LIMIT' else f'רוב הפקודות: {tt0["he"]}'
        P.append(scene(15, 'white', f'''<div class="split rev"><div class="txt"><p class="kick">סוגי הפקודות</p><h2 id="t15">{t15}</h2><p class="hero">{pc(tt0["n"]/M["orders"],0,False)}</p>
<p class="say">מהפקודות שלך היו פקודות {tt0["he"]}.{f" רק {mk} פקודות מרקט בכל השנה." if tt0["code"] == "LIMIT" else ""}</p></div>
<div class="vis"><div class="waffle" role="img" aria-label="כל ריבוע הוא פקודה">{waf15[0]}</div><ul class="leg">{waf15[1]}</ul></div></div>'''))
    else: P.append(empty_scene(15, 'white', 'סוגי הפקודות', 'אין פקודות', 'לא בוצעו פקודות בתקופה.'))
    # 16 weekdays
    def days16():
        W_ = M['wd']; mx = max(w['n'] for w in W_) or 1; busy_ = max(W_, key=lambda w: w['n']); rich = max(W_, key=lambda w: w['p'])
        return ''.join(f'<div class="day{" busy" if w is busy_ else ""}{" rich" if w is rich else ""}"><span class="n">{w["n"]}</span><div class="bx"><i style="--h:{w["n"] / mx * 100:.1f}%"></i></div>'
                       f'<span class="d">{w["d"]}</span><span class="p {"red" if w["p"] < 0 else ""}">{money_(w["p"])}</span></div>' for w in W_)
    if M['wd']:
        wb = max(M['wd'], key=lambda w: w['n']); wp = max(M['wd'], key=lambda w: w['p'])
        t16 = f'ביום {wb["d"]} הכי עסוק, ביום {wp["d"]} הכי רווחי' if wb is not wp else f'יום {wb["d"]}: הכי עסוק וגם הכי רווחי'
        P.append(scene(16, 'paper', f'''<div class="stackl"><div class="txt"><p class="kick">הימים שלך בשבוע</p><h2 id="t16">{t16}</h2></div>
<div class="vis"><div class="days" style="grid-template-columns:repeat({len(M["wd"])},minmax(0,1fr))">{days16()}</div><p class="foot">גובה העמודה: מספר פקודות. מתחת: הרווח הממומש בסגירות של אותו יום.</p></div></div>'''))
    else: P.append(empty_scene(16, 'paper', 'הימים שלך בשבוע', 'שבוע בלי מסחר', 'לא בוצעו פקודות בתקופה, אז אין יום מועדף.'))
    # 17 NAV
    def nav17():
        X = [p_[0] for p_ in M['nav']]; Yv = [p_[1] for p_ in M['nav']]; pi, ti = X.index(M['peak'][0]), X.index(M['trough'][0])
        fk = lambda v: f'{D.cur}{round(v / 1000)}K'
        mk = [dict(i=pi, v=Yv[pi], c=C.ACC, t='שיא'), dict(i=ti, v=Yv[ti], c=C.RED, t='שפל')]
        if min(abs(len(X) - 1 - pi), abs(len(X) - 1 - ti)) > len(X) * .04: mk.append(dict(i=len(X) - 1, v=Yv[-1], c=C.ACC, fill=C.ACC))
        cap = lambda i: f'שווי החשבון ב־{dfull(X[i])}: <b>{money_(Yv[i], sign=False)}</b>'
        return C.scrub_chart('n17', lambda **kw: C.line_svg(x=X, series=[dict(y=Yv, c=C.ACC, fill=True, w=2.4)], marks=mk, fy=fk, year=Y, **kw),
                             'שווי החשבון היומי', len(X), cap, padL=58, padR=16)
    if M['nav']:
        swing = (M['peak'][1] - M['trough'][1]) / max(M['trough'][1], 1)
        t17 = 'שנה של טלטלות' if swing > .4 else 'השווי לאורך השנה'
        fl = M['flow']; fs = ' חלק מהשינוי בשווי הוא כסף או ניירות ערך שהוכנסו לחשבון או הוצאו ממנו, לא תשואה.' if fl is not None and abs(fl) > .05 * max(M['nav_open'], 1) else ''
        P.append(scene(17, 'white', f'''<div class="stackl"><div class="txt row"><div><p class="kick">שווי החשבון</p><h2 id="t17">{t17}</h2>
<p class="say">שפל של {money_(M["trough"][1],sign=False)} ב־{dm(M["trough"][0])} ושיא של {money_(M["peak"][1],sign=False)} ב־{dm(M["peak"][0])}.{fs}</p></div>
<p class="hero">{money_(M["nav_last"],sign=False)} <small>{"בסוף השנה" if yr_end else "היום"}</small></p></div><div class="vis">{nav17()}{how("השווי הוא שווי החשבון בסוף כל יום מסחר, כפי שדווח בחשבון.")}</div></div>'''))
    else: P.append(empty_scene(17, 'white', 'שווי החשבון', 'אין סדרת שווי', 'לא התקבלה סדרת שווי יומית מהחשבון.'))
    # 18 heatmap
    def hm18():
        H_ = M['hm'] or []; vals = [h['r'] for h in H_ if h['r'] is not None]; mx = max([abs(v) for v in vals] or [1]) or 1; cells = []
        for h in H_:
            if h['r'] is None: cells.append((h['n'], None, False, '', '')); continue
            a_ = abs(h['r']) / mx; base = [0, 0, 204] if h['r'] >= 0 else [219, 18, 34]; t_ = .15 + a_ * .85
            rgb = [round(c_ * t_ + 255 * (1 - t_)) for c_ in base]
            cells.append((h['n'], h['r'], bool(h['p'] or h.get('f')), f'rgb({rgb[0]},{rgb[1]},{rgb[2]})', C.ink_on(rgb)))
        def cap(i):
            h = H_[i]
            return f'{h["n"]}{f" (עד {endS})" if h["p"] else ""}{f" (מ־{dfull(h[chr(102)])})" if h.get("f") else ""}: תשואה חודשית <b>{pc(h["r"], 2)}</b>'
        best = max([i for i, h in enumerate(H_) if h['r'] is not None], key=lambda i: H_[i]['r'])
        return C.heat_pick('m18', cells, best, cap)
    if M.get('best_m'):
        P.append(scene(18, 'ice', f'''<div class="stackl"><div class="txt row"><div><p class="kick">חודש אחרי חודש</p><h2 id="t18">{M["best_m"]["n"]} היה החודש הטוב שלך</h2></div>
<p class="hero {"red" if M["best_m"]["r"] < 0 else ""}">{pc(M["best_m"]["r"])} <span class="unit">תשואה חודשית</span></p></div><div class="vis">{hm18()}{hint("לחצו על חודש")}
<p class="foot">{M["pos_months"]} מתוך {M["n_full_m"]} חודשים מלאים היו חיוביים.{" מקווקו: חודש חלקי." if any(h["p"] or h.get("f") for h in (M["hm"] or [])) else ""}{f" סדרת התשואה מתחילה ב־{dfull(M['perf_from'])}." if M.get('perf_from') else ""}</p></div></div>'''))
    else: P.append(empty_scene(18, 'ice', 'חודש אחרי חודש', 'אין תשואה חודשית', 'התשואה החודשית מחושבת מסדרת תשואה משוקללת זמן (TWR) של החשבון.'))
    # 19 vs market
    def cmp19():
        Cm = M['cmp']; X = [c_[0] for c_ in Cm]
        fp = lambda v: ('+' if v > 0 else '−' if v < 0 else '') + f'{abs(v):g}%'
        def cap(i):
            c_ = Cm[i]; g_ = 100 * (c_[1] - c_[2])
            return f'{dfull(c_[0])} · החשבון <b>{pc(c_[1])}</b> · QQQ <b>{pc(c_[2])}</b> · SPY <b>{pc(c_[3])}</b> · פער מול QQQ: <b>{b(("−" if g_ < 0 else "+") + f"{abs(g_):.1f}")}</b> נקודות אחוז'
        return C.scrub_chart('n19', lambda **kw: C.line_svg(x=X, zero=True, padR=64, padL=54, ticks_k=5, series=[dict(y=[c_[1] * 100 for c_ in Cm], c=C.RED, w=3.2, end='אתה'), dict(y=[c_[2] * 100 for c_ in Cm], c=C.ACC, end='QQQ'),
                      dict(y=[c_[3] * 100 for c_ in Cm], c=C.DEEP, dash='7 5', w=2, end='SPY')], fy=fp, year=Y, **kw), 'תשואה מצטברת של החשבון מול QQQ ו־SPY',
                      len(X), cap, padL=54, padR=64)
    if M['cmp']:
        a, q, s_ = M['cmp'][-1][1], M['cmp'][-1][2], M['cmp'][-1][3]; gap = 100 * (a - q)
        t19 = 'השוק עלה, החשבון ירד' if a < 0 < q else ('ניצחת את הנאסד״ק' if a > q else 'השוק הקדים אותך')
        P.append(scene(19, 'white', f'''<div class="stackl"><div class="txt row"><div><p class="kick">אתה מול השוק</p><h2 id="t19">{t19}</h2>
<p class="say">{f"מ־{dm(M['cmp'][0][0])}" if M.get('perf_from') else "מתחילת השנה"} עד {dm(M["cmp"][-1][0])}: החשבון {pc(a)}, QQQ {pc(q)}, SPY {pc(s_)}.</p></div><p class="hero {"red" if gap < 0 else ""}">{b(("−" if gap < 0 else "+") + f"{abs(gap):.1f}")} <span class="unit">נקודות אחוז: הפער בין התשואה שלך לתשואת QQQ</span></p></div>
<div class="vis">{cmp19()}
{how(f"תשואת החשבון מנוטרלת מהפקדות, ממשיכות ומהעברות ניירות ערך (TWR). מולה מוצג שינוי המחיר של QQQ ו־SPY, בלי דיבידנדים. הפער נמדד בנקודות אחוז: {pc(a)} פחות {pc(q)} = {b((chr(0x2212) if gap < 0 else chr(43)) + format(abs(gap), chr(46)+chr(49)+chr(102)))} נקודות אחוז.")}</div></div>'''))
    else: P.append(empty_scene(19, 'white', 'אתה מול השוק', 'ההשוואה לא זמינה', 'ההשוואה ל־QQQ ול־SPY מוצגת רק כשהחשבון בדולרים ויש סדרת תשואה TWR.'))
    # 20 vol
    if M['vol']:
        v = M['vol']; rt = v['acc'] / v['qqq']
        t20 = f'פי {b(f"{rt:.1f}")} יותר תנודתי מהנאסד״ק' if rt >= 1.15 else ('תנודתי בערך כמו הנאסד״ק' if rt > .85 else 'רגוע יותר מהנאסד״ק')
        P.append(scene(20, 'deep', f'''<div class="split"><div class="txt"><p class="kick">כמה התיק שלך תנודתי</p><h2 id="t20">{t20}</h2>
<p class="say">בטא {v["beta"]:.2f}: כשהנאסד״ק (QQQ) זז ב־1%, החשבון זז בממוצע ב־{v["beta"]:.1f}%.</p>{how(f"תנודתיות שנתית מתוך התשואות היומיות של החשבון ושל QQQ באותם ימי מסחר ({v['n']} ימי מסחר). הבטא מודדת כמה החשבון זז ביחס ל־QQQ.")}</div>
<div class="vis"><div class="vol"><div><span>החשבון</span><i style="--w:{min(1, v["acc"]/max(v["acc"], v["qqq"]))*100:.0f}%"></i><b>{pc(v["acc"],0,False)}</b></div>
<div><span dir="ltr">QQQ</span><i class="q" style="--w:{v["qqq"]/max(v["acc"], v["qqq"])*100:.0f}%"></i><b>{pc(v["qqq"],0,False)}</b></div></div><p class="foot">תנודתיות שנתית באחוזים (סטיית תקן של התשואות היומיות, ימי מסחר בלבד)</p></div></div>'''))
    else: P.append(empty_scene(20, 'deep', 'כמה התיק שלך תנודתי', 'אין מספיק נתונים', 'נדרשים לפחות 30 ימי מסחר עם נתונים גם לחשבון וגם ל־QQQ.'))
    # 21 sector
    sect = [dict(n=SECT_HE.get(s['en'], s['en']), w=s['w']) for s in M['sect']]
    if sect:
        scol = [C.ACC, C.SKY, C.DEEP, C.SKY2, C.WINE, C.RED, '#5A6B9E', '#9FD9F6', '#B8B8B8', '#3B3B8F']
        don21 = C.donut([(x_['n'], x_['w']) for x_ in sect], scol, (f'{round(sect[0]["w"] * 100)}%', sect[0]['n']), [x_['n'] for x_ in sect])
        P.append(scene(21, 'white', f'''<div class="split rev"><div class="txt"><p class="kick">הסקטור שלך</p><h2 id="t21">{sect[0]["n"]} מובילה</h2><p class="hero">{pc(sect[0]["w"],0,False)} <span class="unit">משווי התיק</span></p>
<p class="say">משווי ההחזקות (בלי מזומן) נמצא בסקטור הזה, לפי הסיווג של Interactive Brokers.</p></div><div class="vis"><div class="donutwrap">{don21[0]}<ul class="leg">{don21[1]}</ul></div></div></div>'''))
    else: P.append(empty_scene(21, 'white', 'הסקטור שלך', 'אין חלוקה זמינה', 'לא התקבלה חלוקת סקטורים מהחשבון.'))
    # 22 countries
    cty = [dict(n=CTRY_HE.get(c['en'], (c['en'], ''))[0], f=CTRY_HE.get(c['en'], ('', '🏳'))[1], w=c['w'], en=c['en']) for c in M['cty']]
    if cty:
        il = next((c for c in cty if c['en'] == 'Israel'), None)
        t22 = f'{cty[0]["n"]} מובילה' + (', ישראל במקום השני' if len(cty) > 1 and cty[1]['en'] == 'Israel' else '')
        hero22 = f'<p class="hero">{pc(il["w"],1,False)} <span class="unit">משווי התיק בישראל</span></p>' if il else f'<p class="hero">{pc(cty[0]["w"],0,False)} <small>{cty[0]["n"]}</small></p>'
        P.append(scene(22, 'paper', f'''<div class="split"><div class="txt"><p class="kick">המפה שלך</p><h2 id="t22">{t22}</h2>{hero22}<p class="say">{len(cty)} מדינות בתיק, לפי הסיווג של Interactive Brokers.</p></div>
<div class="vis"><ul class="flags">{''.join(f'<li class="{"il" if c_["en"] == "Israel" else ""}"><span><span aria-hidden="true">{c_["f"]}</span> {c_["n"]}</span><i style="--w:{c_["w"] / cty[0]["w"] * 100:.1f}%"></i><b>{b(f"{c_[chr(119)] * 100:.1f}%")}</b></li>' for c_ in cty)}</ul></div></div>'''))
    else: P.append(empty_scene(22, 'paper', 'המפה שלך', 'אין חלוקה זמינה', 'לא התקבלה חלוקת מדינות מהחשבון.'))
    # 23 concentration
    def stk23():
        cols = ['#092473', '#0000CC', '#2FB3F2', '#740911', '#CBECFB']; t5_ = longs[:5]; rest = 1 - sum(d_['mv'] for d_ in t5_) / LT; out = ''
        for i, d_ in enumerate(t5_):
            w_ = d_['mv'] / LT; ink = '#fff' if C.ink_on(C.hexrgb(cols[i])) == '#fff' else '#092473'
            out += f'<div class="{"thin" if w_ < .12 else ""}" style="flex:{w_:.4f};background:{cols[i]};color:{ink}"><b dir="ltr">{E(d_["sym"])}</b><span dir="ltr">{w_ * 100:.0f}%</span></div>'
        return out + f'<div style="flex:{rest:.4f};background:#F1F1F1;color:#092473"><b>שאר התיק</b><span dir="ltr">{rest * 100:.0f}%</span></div>'
    longs = M['longs']; LT = M['long_tot']
    if longs and LT > 0:
        t5 = longs[:5]; w5 = sum(d['mv'] for d in t5) / LT
        t23 = 'חמש מניות הן חצי מהתיק' if .45 <= w5 < .56 else (f'חמש הגדולות: {pc(w5,0,False)} מהתיק' if len(longs) > 5 else f'{len(longs)} החזקות בתיק')
        P.append(scene(23, 'white', f'''<div class="stackl"><div class="txt row"><div><p class="kick">ריכוזיות</p><h2 id="t23">{t23}</h2></div><p class="hero">{pc(w5,0,False)} <span class="unit">משווי התיק בחמש ההחזקות הגדולות</span></p></div>
<div class="vis"><div class="stack">{stk23()}</div><ul class="leg leg23">{''.join(f'<li><i style="background:{["#092473", "#0000CC", "#2FB3F2", "#740911", "#CBECFB"][i]}"></i><span dir="ltr">{E(d_["sym"])}</span><b>{d_["mv"] / LT * 100:.1f}%</b></li>' for i, d_ in enumerate(longs[:5]))}</ul><p class="foot">מתוך {len(longs)} החזקות. {T(t5[0]["sym"])} לבדה {pc(t5[0]["mv"]/LT,0,False)}.</p></div></div>'''))
    else: P.append(empty_scene(23, 'white', 'ריכוזיות', 'אין החזקות פתוחות', 'התיק כרגע ללא פוזיציות לונג.'))
    # 24 facts
    facts = []
    if M['wins'] + M['losses']: facts.append((pc(M['wins'] / (M['wins'] + M['losses']), 0, False), f'מהסגירות היו ברווח ({M["wins"]} מתוך {M["wins"] + M["losses"]})'))
    if M['best_close']: facts.append((money_(M['best_close']['p']), f'רווח בסגירה הטובה · {T(M["best_close"]["sym"])}'))
    if M['worst_close'] and M['worst_close']['p'] < 0: facts.append((money_(M['worst_close']['p']), f'הפסד בסגירה הקשה · {T(M["worst_close"]["sym"])}'))
    if M.get('best_day'): facts.append((pc(M['best_day']['r']), f'תשואה ביום הטוב · {dm(M["best_day"]["d"])}'))
    if M.get('worst_day'): facts.append((pc(M['worst_day']['r']), f'תשואה ביום הקשה · {dm(M["worst_day"]["d"])}'))
    if M.get('n_days'): facts.append((str(M['pos_days']), f'ימים שבהם החשבון עלה (מתוך {M["n_days"]})'))
    facts.append((money_(M['comm'], 0, False), 'עמלות מסחר בכל השנה'))
    facts.append((b(f'{M["sells"]} / {M["buys"]}'), 'מכירות / קניות'))
    fh = ''.join(('<div><b class="red">' if '−' in v else '<div><b>') + v + '</b><span>' + l + '</span></div>' for v, l in facts[:8])
    P.append(scene(24, 'ice', f'<div class="center wide"><p class="kick">עובדות קטנות</p><h2 id="t24">עוד כמה רגעים מהשנה</h2><div class="tiles four">{fh}</div></div>'))
    # 25 today
    sm = D.summary
    tiles = [(money_(float(sm.get('net_liquidation') or M.get('nav_last') or 0), sign=False), 'שווי החשבון')]
    if longs: tiles.append((T(longs[0]['sym']), f'ההחזקה הגדולה · {money_(longs[0]["mv"], sign=False)}'))
    if M['best_u'] and M['best_u']['u'] > 0: tiles.append((money_(M['best_u']['u']), f'רווח שעוד לא מומש · {T(M["best_u"]["sym"])}'))
    if M['worst_u'] and M['worst_u']['u'] < 0: tiles.append((money_(M['worst_u']['u']), f'הפסד שעוד לא מומש · {T(M["worst_u"]["sym"])}'))
    th = ''.join(('<div><b class="red">' if '−' in v else '<div><b>') + v + '</b><span>' + l + '</span></div>' for v, l in tiles)
    today = D.asof.isoformat() if M['after'] else (datetime.strptime(D.p_dates[-1], '%Y%m%d').strftime('%Y-%m-%d') if D.p_dates else D.asof.isoformat())
    tcls = ('one', 'one', 'two', 'three', 'four')[min(len(tiles), 4)]
    P.append(scene(25, 'today fit', f'<div class="center wide"><p class="stamp">היום · {dfull(today)}</p><h2 id="t25">איפה אתה עומד היום</h2><div class="tiles light {tcls}">{th}</div><p class="foot">צילום מצב של החשבון, לא חלק מסיכום {Y}.</p>{site_btn("blue")}</div>'))
    # 26 earnings
    ins = (D.earn_search or {}).get('insights', []) if isinstance(D.earn_search, dict) else []
    latest = {}
    for e in ins:
        t = e.get('ticker'); d0 = e.get('reporting_date') or e.get('created_at') or ''
        if t and (t not in latest or d0 > (latest[t].get('reporting_date') or latest[t].get('created_at') or '')): latest[t] = e
    el = sorted(latest.values(), key=lambda e: e.get('reporting_date') or e.get('created_at') or '', reverse=True)[:10]
    if el:
        def short_km(t, limit=600):
            """Whole sentences up to about `limit` characters, so every platform shows the same text and no word is cut."""
            t = ' '.join(str(t).split())
            parts = re.split(r'(?<=[.!?])\s+', t)
            if parts and not re.search(r'[.!?]$', parts[-1]): parts = parts[:-1] or parts  # drop an unfinished last sentence
            out = ''
            for p in parts:
                if out and len(out) + 1 + len(p) > limit: break
                out = (out + ' ' + p).strip()
            if len(out) > limit:
                cut = out[:limit].rsplit(' ', 1)[0]; out = cut.rstrip(',;:') + '…'
            return out
        cards = ''
        for e in el:
            title = e.get('title', ''); heb = any('֐' <= ch <= '׿' for ch in title)
            body = unwrap(load(D.d, f'earnings_{e.get("ticker")}.json', None)) or {}
            km = body.get('key_metrics') if isinstance(body, dict) else None
            km = short_km(km) if km else None
            d0 = (e.get('reporting_date') or e.get('created_at') or '')[:10]
            cards += f'''<details class="ecard"><summary><span class="et" dir="ltr">{E(e.get("ticker",""))}</span><span class="ed">{dm(d0) if d0 else ""}</span><span class="eh" {"" if heb else 'dir="ltr" lang="en"'}>{E(title)}</span></summary>
<div class="eb">{f"<p>{E(km)}</p>" if km else '<p class="foot">הסיכום של Interactive Brokers כולל כותרת בלבד.</p>'}{"" if heb else '<p class="foot">כותרת המקור באנגלית.</p>'}</div></details>'''
        P.append(scene(26, 'white fit', f'<div class="center wide"><p class="kick">הדוחות האחרונים של המניות שלך</p><h2 id="t26">מה סיפרו החברות שלך</h2>{hint("לחצו על חברה כדי לקרוא את עיקרי הדוח")}<div class="ecards">{cards}</div><p class="foot">סיכומי דוחות של Interactive Brokers.</p></div>'))
    else: P.append(empty_scene(26, 'white fit', 'הדוחות האחרונים של המניות שלך', 'אין סיכומי דוחות', 'Interactive Brokers לא החזירו סיכומי דוחות למניות שבתיק.'))
    # 27 methodology + 28 legal
    P.append(scene(27, 'paper fit', f'''<div class="center wide"><p class="kick">איך חושבו המספרים</p><h2 id="t27" class="smallh">בקצרה</h2>{hint("לחצו על נושא כדי לפתוח")}<div class="meth">
<details><summary>מאיפה הנתונים</summary><p>כל הנתונים בדוח נמשכים מחשבון המסחר שלך, המתנהל ב־Interactive Brokers באמצעות אינטראקטיב ישראל ובסיועה. משיכת הנתונים מחשבונך מתבצעת באמצעות המחבר הרשמי (MCP) של Interactive Brokers. עיבוד הנתונים והפקת הדוח מתבצעים במערכת ה־AI שבה הופק הדוח. הדוח הזה אינו מחליף את דוחות החשבון הרשמיים. המידע המחייב והמדויק מופיע תמיד בדוחות החשבון (Statements) בפורטל ניהול החשבון. הנתונים כוללים {f"עסקאות של {M['cov_ranges']} {Y} (לשאר החודשים לא התקבלו נתונים)" if nd else f"עסקאות מ־{dfull(M['cov_from'] or f'{Y}-01-01')} עד {dfull(M['cov_to'] or M['end'])}"}, שווי ותשואה יומיים{f" מ־{dfull(M['perf_from'])}" if M.get('perf_from') else ""}, החזקות ומחירים. סכומים ב־{E(D.base)}, מטבע הבסיס של החשבון.{f" ההחזקות, חלוקת הסקטורים והמדינות והמחירים נכונים ליום הפקת העמוד, {dfull(M['asof'])}. עסקאות שבוצעו אחרי {Y} שימשו רק כדי לשחזר את התיק כפי שהיה בסוף השנה." if M['after'] else ""}</p></details>
<details><summary>פקודה ורווח ממומש</summary><p>פקודה היא הוראה אחת שבוצעה, גם אם בוצעה בכמה חלקים. רווח ממומש הוא מה שהחשבון דיווח בכל סגירה, אחרי עמלות. אופציות נספרות לפי המניה או הקרן שעליהן נכתבו.</p></details>
<details><summary>תשואה ושווי</summary><p>התשואה מנוטרלת מהפקדות, ממשיכות ומהעברות ניירות ערך (TWR). השווי כולל את כל אלה. לכן השווי יכול לעלות גם כשהתשואה שלילית.</p></details>
<details><summary>מה היה קורה אילו</summary><p>תרחישי ״הכסף שהשארת על השולחן״ משווים את מחיר המכירה למחיר האחרון שדווח, בלי דיבידנדים, מסים ועמלות. המחירים מותאמים לפיצולי מניות.</p></details>
<details><summary>מגבלות</summary><ul class="lim"><li>המחבר של Interactive Brokers אינו מאפשר להציג בדוח פירוט של הפקדות, משיכות והעברות ניירות ערך שבוצעו במהלך תקופת הדוח. עם זאת, פעולות אלו משתקפות בשווי התיק המוצג בדוח, והשפעתן מנוטרלת לצורך חישוב הרווח או ההפסד בתקופה. לפיכך, הפקדות והעברות ניירות ערך לחשבון אינן נחשבות לרווח, ואילו משיכות והעברות ניירות ערך מהחשבון אינן נחשבות להפסד.</li><li>ההשוואה לקרנות הסל QQQ ו־SPY מבוססת על שיעור השינוי במחירן במהלך תקופת הדוח, ללא התחשבות בדיבידנדים שחילקו הקרנות בתקופה זו. לעומת זאת, תשואת חשבון המסחר כוללת גם את הדיבידנדים שהתקבלו בחשבון. לפיכך, ההשוואה אינה מבוססת על שיטת חישוב זהה ועשויה להציג את ביצועי החשבון באור חיובי יותר ביחס לביצועי הקרנות בפועל.</li></ul></details></div></div>'''))
    logo_end = (f'<a class="logolink" href="{E(site_link())}" target="_blank" rel="noopener" aria-label="אינטראקטיב ישראל, לאתר"><img class="logo sm" src="{logo}" alt="אינטראקטיב ישראל" width="540" height="98"></a>') if site_link() else f'<img class="logo sm" src="{logo}" alt="אינטראקטיב ישראל" width="540" height="98">'
    P.append(f'<section id="c28" class="legalband" aria-label="הבהרה משפטית"><div class="stage"><p>{LEGAL}</p>{contact_line()}{logo_end}</div></section></main>')
    SHEET = ''
    tpl = open(os.path.join(ASSETS, 'template.html'), encoding='utf-8').read()
    fonts = [('IIHead', 'karantina-hebrew-700-normal.woff2', '100 900', True), ('Anton', 'anton-latin-400-normal.woff2', '400', False),
             ('Antonio', 'antonio-latin-500-normal.woff2', '400 500', False), ('Antonio', 'antonio-latin-700-normal.woff2', '600 900', False),
             ('IIText', 'assistant-hebrew-400-normal.woff2', '100 500', True), ('IIText', 'assistant-hebrew-700-normal.woff2', '600 900', True),
             ('IIText', 'assistant-latin-400-normal.woff2', '100 500', False), ('IIText', 'assistant-latin-700-normal.woff2', '600 900', False)]
    HEB = 'U+0590-05FF,U+200C-2010,U+20AA,U+25CC,U+FB1D-FB4F'
    css = ''.join('@font-face{font-family:"%s";src:url(%s) format("woff2");font-weight:%s;font-display:swap;%s}\n' % (n, asset_b64('fonts/' + f, 'font/woff2'), w, ('unicode-range:' + HEB + ';') if h else '') for n, f, w, h in fonts)
    for k in ('capitol', 'eagle', 'eye'): css += f'.d-{k}{{--img:url({asset_b64("brand/" + k + ".jpg", "image/jpeg")});--ar:1.205}}'
    css += '.d-torch{--img:var(--torch);--ar:1.205}'
    css += f':root{{--torch:url({torch})}}'
    page = tpl.replace('__FONTS__', css).replace('__FAV__', asset_b64('brand/fav.png', 'image/png')).replace('__YEAR__', str(Y)) \
              .replace('__BODY__', with_chapbars(''.join(P))) \
              .replace('__SITE__', f'<a class="qsite" href="{E(site_link())}" target="_blank" rel="noopener">לאתר אינטראקטיב ישראל</a>' if site_link() else '')
    # quick-nav targets: a hidden read-only field at the top of each chapter. A <label for> click focuses it and the
    # browser scrolls it into view, so the menu works without links, URL fragments or JavaScript (srcdoc viewers included).
    for n in (1, 2, 10, 17, 21, 27):
        page = re.sub(r'(<(?:section|header) id="c%d"[^>]*>)' % n, r'<div class="jw"><input id="j%d" class="jmp" readonly inputmode="none" tabindex="-1" aria-hidden="true"></div>\1' % n, page, count=1)
    with open(out, 'w', encoding='utf-8') as f: f.write(page)
    return dict(out=out, bytes=len(page.encode()), year=Y, orders=M['orders'], realized=round(M['R'], 2), coverage=coverage(D, M))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['plan', 'render']); ap.add_argument('--data', required=True); ap.add_argument('--out')
    ap.add_argument('--year', type=int, default=DEFAULT_YEAR); ap.add_argument('--asof', type=date.fromisoformat, help='run date, for tests only')
    a = ap.parse_args(); D = Data(a.data, a.year, a.asof)
    if a.cmd == 'plan': print(json.dumps(plan(D), ensure_ascii=False, indent=1))
    else:
        if not a.out: sys.exit('--out is required')
        print(json.dumps(render(D, a.out), ensure_ascii=False))
