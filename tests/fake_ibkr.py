"""A fake, read-only Interactive Brokers connector with a synthetic account. No real client data.

It answers the same calls the skill makes, relative to a chosen run date (`asof`), so the whole
plan -> fetch -> save -> render loop can be tested for runs in 2026, 2027 and 2028.
"""
import json, math, os, random
from datetime import date, datetime, timedelta, timezone

SYMS = {  # symbol: (contract_id, start price, daily drift, sector, country)
    'AAA': (1001, 50.0, 0.0012, 'Technology', 'United States'),
    'BBB': (1002, 120.0, 0.0004, 'Technology', 'United States'),
    'CCC': (1003, 30.0, -0.0006, 'Industrial', 'United States'),
    'DDD': (1004, 80.0, 0.0009, 'Financials', 'Israel'),
    'EEE': (1005, 15.0, 0.0020, 'Energy', 'Canada'),
    'FFF': (1006, 200.0, 0.0002, 'Healthcare', 'United States'),
}
BENCH = {'QQQ': (2001, 500.0, 0.0006), 'SPY': (2002, 600.0, 0.0004)}
OPENING = {'BBB': 40, 'FFF': 10}  # held on 31.12.2025


def days(a, b):
    d = a
    while d <= b:
        if d.weekday() < 5: yield d
        d += timedelta(days=1)


class FakeIBKR:
    def __init__(self, asof, seed=11, base='USD', active=True):
        self.asof = asof; self.base = base
        rnd = random.Random(seed)
        self.cal = list(days(date(2025, 1, 1), date(2028, 12, 31)))
        self.px = {}
        for s, (cid, p0, mu, *_ ) in list(SYMS.items()) + [(k, (v[0], v[1], v[2])) for k, v in BENCH.items()]:
            p, ser = p0, {}
            for d in self.cal:
                p *= math.exp(rnd.gauss(mu, 0.02)); ser[d] = round(p, 2)
            self.px[s] = ser
        # trades: 2026 activity plus a few trades after the year ended
        self.trades = []; pos = dict(OPENING); oid = 5000
        for i, d in enumerate(d for d in self.cal if date(2026, 1, 2) <= d <= date(2027, 11, 30)):
            forced = d in (date(2026, 10, 15), date(2026, 10, 16)) and pos.get(('CCC', 'EEE')[d.day - 15], 0) > 0
            if not active: break
            if not forced and rnd.random() > (0.35 if d.year == 2026 else 0.08): continue
            s = ('CCC', 'EEE')[d.day - 15] if forced else rnd.choice(list(SYMS)); held = pos.get(s, 0)
            if not forced and s in ('CCC', 'EEE') and date(2026, 10, 15) <= d <= date(2026, 12, 31): continue  # stay sold out
            side = 'SELL' if forced or (held > 0 and rnd.random() < 0.45) else 'BUY'
            q = held if forced or (side == 'SELL' and rnd.random() < 0.5) else (max(1, held // 2) if side == 'SELL' else rnd.choice([5, 10, 20]))
            price = self.px[s][d]; oid += 1
            hh = rnd.choice([8, 13, 15, 17, 19, 22])
            pnl = round((price - self.px[s][d - timedelta(days=42)]) * q - 1, 2) if side == 'SELL' else 0
            self.trades.append(dict(trade_id=f'T{oid}', symbol=s, company_name=f'{s} CORP', sec_type='STK', currency='USD', side=side, size=q, price=price,
                                    order_type=rnd.choice(['LIMIT', 'LIMIT', 'LIMIT', 'MARKET']), trade_time=f'{d}T{hh:02d}:{rnd.randint(0, 59):02d}:00Z',
                                    exchange='NASDAQ', commission=-1.0, net_amount=round(q * price * (1 if side == 'SELL' else -1), 2), realized_pnl=pnl, order_id=oid))
            pos[s] = held + (q if side == 'BUY' else -q)
        self.trades.sort(key=lambda t: t['trade_time'])
        # NAV series
        nav, n, self.nav = 100000.0, 0, {}
        for d in self.cal:
            r = rnd.gauss(0.0006, 0.013); nav *= 1 + r; self.nav[d] = (round(nav, 2), r)

    # ---- helpers
    def _upto(self, d): return [t for t in self.trades if t['trade_time'][:10] <= d.isoformat()]

    def positions_now(self):
        pos = dict(OPENING)
        for t in self._upto(self.asof): pos[t['symbol']] = pos.get(t['symbol'], 0) + (t['size'] if t['side'] == 'BUY' else -t['size'])
        last = max(d for d in self.cal if d <= self.asof)
        out = []
        for s, q in pos.items():
            if q <= 0: continue
            p = self.px[s][last]
            out.append(dict(contract_description=s, contract_id=SYMS[s][0], asset_class='STK', position=q, market_price=p, market_value=round(p * q, 2),
                            currency='USD', unrealized_pnl=round(q * (p - self.px[s][date(2026, 1, 2)]), 2)))
        return out

    def period_range(self, name):
        a = self.asof
        if name == 'YEAR_TO_DATE': return date(a.year, 1, 1), a
        k = {'LAST_QUARTER': 1, 'TWO_QUARTERS_AGO': 2, 'THREE_QUARTERS_AGO': 3, 'FOUR_QUARTERS_AGO': 4}[name]
        q = a.year * 4 + (a.month - 1) // 3 - k; y, m = divmod(q, 4)
        s0 = date(y, 3 * m + 1, 1); e0 = (date(y, 3 * m + 4, 1) if m < 3 else date(y + 1, 1, 1)) - timedelta(days=1)
        return s0, e0

    # ---- tools
    def call(self, tool, **kw):
        last = max(d for d in self.cal if d < self.asof)
        if tool == 'get_account_summary':
            return dict(currency=self.base, net_liquidation=self.nav[last][0], leverage='1.05')
        if tool == 'get_account_positions':
            return dict(positions=self.positions_now())
        if tool == 'get_pa_allocation':
            P = self.positions_now(); sect, cty = {}, {}
            for p in P:
                sect[SYMS[p['contract_description']][3]] = sect.get(SYMS[p['contract_description']][3], 0) + p['market_value']
                cty[SYMS[p['contract_description']][4]] = cty.get(SYMS[p['contract_description']][4], 0) + p['market_value']
            it = lambda d: dict(items=[dict(id=k[:3].upper(), name=k, nav=v) for k, v in d.items()])
            return dict(allocations=dict(SECTOR=dict(long_positions=it(sect)), COUNTRY=dict(long_positions=it(cty))))
        if tool == 'get_pa_performance_all_periods':
            def win(start):
                ds = [d for d in self.cal if start <= d <= last]; base = max(d for d in self.cal if d < start)
                c, cps = 1.0, []
                for d in ds: c *= 1 + self.nav[d][1]; cps.append(round(c - 1, 8))
                return dict(start_date=base.strftime('%Y%m%d'), start_nav=self.nav[base][0], dates=[d.strftime('%Y%m%d') for d in ds],
                            nav=[self.nav[d][0] for d in ds], cps=cps)
            one_y = self.asof.replace(year=self.asof.year - 1) + timedelta(days=1)
            return dict(portfolio_measure='TWR', accounts={'U0000000': dict(base_currency=self.base, periods={'YTD': win(date(self.asof.year, 1, 1)), '1Y': win(one_y)})})
        if tool == 'get_account_trades':
            a, b = self.period_range(kw['period'])
            return dict(trades=[t for t in self._upto(self.asof) if a.isoformat() <= t['trade_time'][:10] <= b.isoformat()])
        if tool == 'search_contracts':
            s = kw['symbol']; cid = (SYMS.get(s) or BENCH.get(s) or (None,))[0]
            return dict(contracts=[dict(symbol=s, contract_id=cid)] if cid else [])
        if tool == 'get_price_history':
            s = next(k for k, v in list(SYMS.items()) + list(BENCH.items()) if v[0] == kw['contract_id'])
            ds = [d for d in self.cal if self.asof - timedelta(days=730) <= d <= last]
            if kw.get('step') == 'ONE_WEEK': ds = [d for d in ds if d.weekday() == 4]
            out = dict(time=[f'{d}T00:00:00Z' for d in ds], close=[self.px[s][d] for d in ds])
            if kw.get('include_corporate_actions'): out['corp_actions'] = []
            return out
        if tool == 'get_price_snapshot':
            ts = int(datetime.combine(last, datetime.min.time(), timezone.utc).timestamp()) + 72000
            res = {}
            for ce in kw['contract_id_exs']:
                cid = int(ce.split('@')[0]); s = next(k for k, v in SYMS.items() if v[0] == cid)
                res[ce] = dict(last=dict(price=self.px[s][last], ts=ts))
            return res
        if tool == 'search_earnings_insights':
            return dict(insights=[dict(id=f'ins-{s}', ticker=s, title=f'{s} quarterly results', reporting_date=f'{self.asof.year - 1}-11-0{i + 1}')
                                  for i, s in enumerate(['AAA', 'BBB', 'DDD'])])
        if tool == 'get_earnings_insight':
            return dict(id=kw['id'], key_metrics=f'Synthetic results for {kw["id"][4:]}: EPS 1.00, revenue +10%.')
        raise ValueError(tool)


def fulfil(fake, plan, folder):
    """Do what a `plan` status asks, the way the agent would, using the fake connector."""
    st = plan['status']
    save = lambda name, obj: json.dump(obj, open(os.path.join(folder, name), 'w'))
    if st == 'need_core':
        for it in plan['need']:
            f = it['file']
            if f.startswith('trades_'): save(f, fake.call('get_account_trades', period=f[7:-5]))
            elif f.startswith('bench_'):
                s = f[6:-5]; cid = fake.call('search_contracts', symbol=s)['contracts'][0]['contract_id']
                save(f, fake.call('get_price_history', contract_id=cid, step='ONE_DAY'))
            else:
                tool = it['call'].split()[0]; save(f, fake.call(tool))
    elif st == 'need_contracts':
        p = os.path.join(folder, 'contracts.json'); cur = json.load(open(p)) if os.path.exists(p) else {}
        for s in plan['symbols']:
            c = fake.call('search_contracts', symbol=s)['contracts']; cur[s] = c[0]['contract_id'] if c else None
        save('contracts.json', cur)
    elif st == 'need_snapshot':
        save('snapshot_retry.json' if plan.get('retry') else 'snapshot.json', fake.call('get_price_snapshot', contract_id_exs=plan['contract_id_exs']))
    elif st == 'need_weekly':
        for it in plan['items']: save(it['file'], fake.call('get_price_history', contract_id=it['contract_id'], step='ONE_WEEK', include_corporate_actions=True))
    elif st == 'need_earnings':
        save('earnings_search.json', fake.call('search_earnings_insights', contract_ids=plan['contract_ids']))
    elif st == 'need_price_fallback':
        for it in plan['items']: save(it['file'], fake.call('get_price_history', contract_id=it['contract_id'], step='ONE_DAY'))
    elif st == 'need_earnings_detail':
        for it in plan['items']: save(it['file'], dict(key_metrics=fake.call('get_earnings_insight', id=it['id'])['key_metrics']))
    else:
        raise ValueError(st)
    for extra in plan.get('also', []):
        fulfil(fake, extra, folder)
