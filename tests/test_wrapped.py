"""End-to-end tests with a synthetic account: run the skill's plan loop against a fake connector
for several run dates and check that the page always describes calendar year 2026.

    python3 tests/test_wrapped.py
"""
import json, os, re, subprocess, sys, tempfile
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(HERE, '..', 'skills', 'investing-wrapped')
SCRIPT = os.path.join(SKILL, 'scripts', 'wrapped.py')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(SKILL, 'scripts'))
from fake_ibkr import FakeIBKR, fulfil
import wrapped


def run(cmd, folder, asof, *extra):
    out = subprocess.run([sys.executable, SCRIPT, cmd, '--data', folder, '--asof', asof.isoformat(), *extra], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def build(asof, **kw):
    folder = tempfile.mkdtemp(prefix=f'wrapped_{asof}_'); fake = FakeIBKR(asof, **kw)
    for _ in range(12):
        p = run('plan', folder, asof)
        if p['status'] in ('ready', 'unavailable'): return folder, p
        fulfil(fake, p, folder)
    raise AssertionError('plan loop did not finish')


def metrics(folder, asof):
    M = wrapped.compute(wrapped.Data(folder, 2026, asof))
    keys = ['orders', 'R', 'wins', 'losses', 'lots', 'med', 'same_day', 'sold_out', 'buys', 'sells', 'comm']
    return {k: M[k] for k in keys}, M


def main():
    fails = []
    def check(cond, msg):
        print(('ok   ' if cond else 'FAIL ') + msg)
        if not cond: fails.append(msg)

    # 1. a run on the last day of 2026 is the reference
    ref_dir, p = build(date(2026, 12, 31)); ref, Mref = metrics(ref_dir, date(2026, 12, 31))
    check(p['status'] == 'ready' and p['year'] == 2026, 'December 2026 run is ready for 2026')
    check(Mref['orders'] > 20, 'synthetic account has activity')
    check(all(os.path.exists(os.path.join(ref_dir, f'earnings_{t}.json')) for t in ('AAA', 'BBB', 'DDD')), 'earnings details fetched for the newest reports')
    # a price that comes back empty is retried once, then the prior close is used
    import shutil; t_dir = tempfile.mkdtemp(); shutil.rmtree(t_dir); shutil.copytree(ref_dir, t_dir)
    snp = json.load(open(os.path.join(t_dir, 'snapshot.json'))); k0 = next(iter(snp)); snp[k0] = {'last': {'price': None}}
    json.dump(snp, open(os.path.join(t_dir, 'snapshot.json'), 'w')); os.remove(os.path.join(t_dir, 'snapshot_retry.json')) if os.path.exists(os.path.join(t_dir, 'snapshot_retry.json')) else None
    p2 = run('plan', t_dir, date(2026, 12, 31))
    check(p2['status'] == 'need_snapshot' and p2.get('retry') and p2['contract_id_exs'] == [k0], 'missing snapshot price triggers one retry')
    json.dump({k0: {'last': {'price': None}, 'prior-close': 99.5}}, open(os.path.join(t_dir, 'snapshot_retry.json'), 'w'))
    check(wrapped.snap_price(wrapped.Data(t_dir, 2026, date(2026, 12, 31)).snapshot[k0]) == 99.5, 'prior close is used when last price is empty')
    # if the retry also fails, the last daily close is fetched instead, and the page names anything still missing
    json.dump({}, open(os.path.join(t_dir, 'snapshot_retry.json'), 'w'))
    p3 = run('plan', t_dir, date(2026, 12, 31))
    check(p3['status'] == 'need_price_fallback' and len(p3['items']) == 1, 'second failure asks for the last daily close')
    sym = p3['items'][0]['symbol']; fulfil(FakeIBKR(date(2026, 12, 31)), p3, t_dir)
    D3 = wrapped.Data(t_dir, 2026, date(2026, 12, 31)); M3 = wrapped.compute(D3)
    check(sym in [x['sym'] for x in wrapped.scenarios(D3, M3)] and not wrapped.unpriced(D3, M3), 'daily close keeps the symbol in the scenarios')
    # a snapshot saved as a list of batches is read too
    check(wrapped.norm_snap([{'1@SMART': {'last': {'price': 2}}}, {'2@SMART': {'last': {'price': 3}}}]) == {'1@SMART': {'last': {'price': 2}}, '2@SMART': {'last': {'price': 3}}}, 'snapshot saved as a list of batches is merged')

    # 2. runs in January to March 2027 must give the same 2026 numbers
    for d in (date(2027, 1, 5), date(2027, 2, 15), date(2027, 3, 30)):
        f, p = build(d); m, M = metrics(f, d)
        check(p['status'] == 'ready', f'{d}: plan is ready')
        files = sorted(x for x in os.listdir(f) if x.startswith('trades_'))
        check(files == ['trades_FOUR_QUARTERS_AGO.json', 'trades_LAST_QUARTER.json', 'trades_THREE_QUARTERS_AGO.json',
                        'trades_TWO_QUARTERS_AGO.json', 'trades_YEAR_TO_DATE.json'], f'{d}: fetched the four 2026 quarters and 2027 to date')
        check(m == ref, f'{d}: 2026 trade metrics equal the December 2026 run')
        check(M['nodata_m'] == [] and M['end'] == '2026-12-31', f'{d}: all 12 months covered, page ends 31.12.2026')
        check(M['perf_from'] is not None and M['perf_from'] >= '2026-01-01', f'{d}: return series start is reported ({M["perf_from"]})')
        check(all(n[0][:4] == '2026' or n[0] == '2025-12-31' for n in (M['nav'] or [])), f'{d}: no 2027 values in the account chart')
        html_out = os.path.join(f, 'page.html'); r = run('render', f, d, '--out', html_out)
        page = open(html_out, encoding='utf-8').read()
        check('Investing Wrapped · 2026' in page, f'{d}: page title says 2026')
        check(not re.search(r'src\s*=\s*["\']https?:', page) and set(re.findall(r'href\s*=\s*["\'](https?:[^"\']*)', page)) <= {'https://www.inter-il.com/?utm_source=investing_wrapped&amp;utm_medium=report&amp;utm_campaign=wrapped_2026'} and 'fetch(' not in page and 'XMLHttpRequest' not in page,
              f'{d}: page makes no network requests')
        check('localStorage' not in page and 'sessionStorage' not in page, f'{d}: page stores nothing in the browser')
        check('<script' not in page and not re.search(r'\son[a-z]+=', page), f'{d}: page has no JavaScript at all, so it works the same in every viewer')
        MON = ['ינואר', 'פברואר', 'מרץ', 'אפריל', 'מאי', 'יוני', 'יולי', 'אוגוסט', 'ספטמבר', 'אוקטובר', 'נובמבר', 'דצמבר']
        for x in wrapped.scenarios(wrapped.Data(f, 2026, d), M):
            ms = sorted({int(e['d'][5:7]) for e in x['sales']})
            want = f'ב{MON[ms[0] - 1]}' if len(ms) == 1 else f'בין {MON[ms[0] - 1]} ל{MON[ms[-1] - 1]}'
            card = re.search(r'<span class="tk" dir="ltr">%s</span>.*?</summary>' % re.escape(x['sym']), page, re.S)
            if card: check(want in card.group(0), f'{d}: {x["sym"]} sale months shown in calendar order ({want})')  # only the cards on the page

    # 3. a run in May 2027 has lost Q1 2026 and says so
    d = date(2027, 5, 20); f, p = build(d); m, M = metrics(f, d)
    check(p['status'] == 'ready' and p['coverage']['months_without_trades'] == [1, 2, 3], 'May 2027: January to March marked as no data')
    check(any('אין נתוני מסחר' in x for x in p['coverage']['notes_he']), 'May 2027: coverage note for the user')
    check(not any(o for o in (M['months'][0]['n'], M['months'][1]['n'], M['months'][2]['n'])), 'May 2027: no orders invented for missing months')

    # 3b. a quarter that failed to load is "no data", not "no trades"
    d = date(2027, 2, 15); f, p = build(d)
    json.dump({'failed': True, 'error': 'timeout'}, open(os.path.join(f, 'trades_THREE_QUARTERS_AGO.json'), 'w'))
    p = run('plan', f, d); cov = p.get('coverage') or {}
    for _ in range(6):
        if p['status'] == 'ready': break
        fulfil(FakeIBKR(d), p, f); p = run('plan', f, d); cov = p.get('coverage') or {}
    check(p['status'] == 'ready' and cov['months_without_trades'] == [4, 5, 6], 'failed Q2 2026: April to June marked as no data')
    check(cov['trade_periods_failed'] == ['THREE_QUARTERS_AGO'] and cov['months_covered_he'] == 'ינואר–מרץ, יולי–דצמבר', 'failed Q2 2026: covered months are stated')
    check(any('החיבור לא החזיר' in x for x in cov['notes_he']), 'failed Q2 2026: chat note says the connector did not return the trades')

    # 3c. other kinds of accounts: different seeds, a shekel account, an account with no trades in 2026
    for kw, label in ((dict(seed=3), 'another account'), (dict(seed=99), 'a third account'), (dict(base='ILS'), 'shekel account'), (dict(active=False), 'no trades')):
        for d in (date(2026, 12, 20), date(2027, 2, 1)):
            f, p = build(d, **kw); out = os.path.join(f, 'page.html')
            try: r = run('render', f, d, '--out', out); ok = p['status'] == 'ready' and os.path.getsize(out) > 100000
            except AssertionError: ok = False
            check(ok, f'{label}, run {d}: page builds')
    page = open(out, encoding='utf-8').read()
    check('לא בוצעו פקודות' in page or 'שנה שקטה' in page, 'no trades: the page says so instead of showing zeros as findings')

    # 4. a run in 2028 stops cleanly
    d = date(2028, 2, 1); f, p = build(d)
    check(p['status'] == 'unavailable' and p['message_he'], '2028: plan reports that 2026 is no longer available')

    # 5. period mapping matches the connector's definition
    pr = wrapped.period_range
    check(pr('LAST_QUARTER', date(2027, 1, 10)) == (date(2026, 10, 1), date(2026, 12, 31)), 'LAST_QUARTER in January 2027 is Q4 2026')
    check(pr('FOUR_QUARTERS_AGO', date(2027, 3, 31)) == (date(2026, 1, 1), date(2026, 3, 31)), 'FOUR_QUARTERS_AGO in March 2027 is Q1 2026')
    check(wrapped.trade_periods(2026, date(2026, 12, 15)) == ['YEAR_TO_DATE'], 'during 2026 only YEAR_TO_DATE is needed')

    # 6. numbers changed on the way are caught (for example a lost decimal point: 663.23 saved as 66323)
    import glob, shutil
    d = date(2026, 12, 20); f, p = build(d); fake = FakeIBKR(d)
    D = wrapped.Data(f, 2026, d); M = wrapped.compute(D); sc = wrapped.scenarios(D, M)
    if sc:
        top = max(sc, key=lambda x: x['gap'])
        g = tempfile.mkdtemp(prefix='wrapped_bad_'); shutil.copytree(f, g, dirs_exist_ok=True)
        for q in glob.glob(os.path.join(g, 'price_*.json')): os.remove(q)
        snap = json.load(open(os.path.join(g, 'snapshot.json'))); cid = str(D.contracts[top['sym']])
        def bump(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    if cid in str(k) and isinstance(v, dict) and isinstance(v.get('last'), dict): v['last']['price'] = float(v['last']['price']) * 100
                    else: bump(v)
            elif isinstance(x, list):
                for i in x: bump(i)
        bump(snap); json.dump(snap, open(os.path.join(g, 'snapshot.json'), 'w'))
        st = run('plan', g, d)
        check(st['status'] == 'need_price_fallback' and any(i['symbol'] == top['sym'] for i in st['items']), 'price 100x too high: plan asks for the daily close instead')
        for _ in range(6):
            if st['status'] == 'ready': break
            fulfil(fake, st, g); st = run('plan', g, d)
        D2 = wrapped.Data(g, 2026, d); sc2 = wrapped.scenarios(D2, wrapped.compute(D2))
        x2 = next((x for x in sc2 if x['sym'] == top['sym']), None)
        check(st['status'] == 'ready' and (x2 is None or abs(x2['last'] / top['last'] - 1) < 0.5), 'price 100x too high: the page uses a sane price or leaves the symbol out')
    g = tempfile.mkdtemp(prefix='wrapped_bad_'); shutil.copytree(f, g, dirs_exist_ok=True)
    tf = sorted(glob.glob(os.path.join(g, 'trades*.json')))[0]; t = json.load(open(tf))
    rs = t['trades'] if isinstance(t, dict) else t
    r = next(x for x in rs if x.get('sec_type') == 'STK' and float(x.get('price') or 0) > 0 and float(x.get('net_amount') or 0))
    r['price'] = float(r['price']) * 100; json.dump(t, open(tf, 'w'))
    st = run('plan', g, d)
    check(st['status'] == 'need_refetch' and os.path.basename(tf) in st['files'], 'trade price changed: plan asks to fetch the file again')
    json.dump({'done': True}, open(os.path.join(g, 'refetch_done.json'), 'w'))
    st = run('plan', g, d)
    check(st['status'] == 'data_error' and st['message_he'], 'still wrong after the refetch: plan stops instead of building a wrong page')

    # 7. futures prices written as fractions (wheat "597 3/4" is 597.75) are read correctly, not flagged
    g = tempfile.mkdtemp(prefix='wrapped_fut_'); shutil.copytree(f, g, dirs_exist_ok=True)
    tf = sorted(glob.glob(os.path.join(g, 'trades*.json')))[0]; t = json.load(open(tf))
    rs = t['trades'] if isinstance(t, dict) else t
    base = dict(rs[0]); base.update(symbol='ZW', sec_type='FUT', size=1, price=597.75, formatted_price='597 3/4', net_amount=29887.5, realized_pnl=0, trade_id='FUT1', order_id='FUT1')
    rs.append(base); json.dump(t, open(tf, 'w'))
    check(wrapped.fp_value('597 3/4') == 597.75 and wrapped.fp_value('1,234.50') == 1234.5 and wrapped.fp_value("112'16") is None, 'formatted prices: fractions and thousands separators are read, unknown notations are skipped')
    check(run('plan', g, d)['status'] != 'need_refetch', 'a wheat future priced "597 3/4" does not stop the page')

    print(f'\n{len(fails)} failure(s)')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
