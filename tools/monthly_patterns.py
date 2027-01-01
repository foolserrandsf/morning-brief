#!/usr/bin/env python3
"""Month-after-month patterns for the Fool's card ("What the numbers connect" → Month after month).

  python3 tools/monthly_patterns.py DAILY.json YESTERDAY
     DAILY.json = the Sales sheet's Daily tab as returned by get_values (range Daily!A1:G1000)
Prints JSON: {"ytd": {net, ly_net, pct, through} (→ fe_yesterday.ytd), "months": [...per-month table...], "mix": {...category share by month...}, "findings": [{title, detail}]}.
Findings are computed facts only; put 2–3 of them in fe_yesterday.connections with "kind": "month".
Only full months are compared (the current month is shown as month-to-date vs the same days last year).
"""
GOALS = {'2027': 0.10}  # sales growth goal per year, vs the year before
import datetime as dt, json, os, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import publish as P
import sales_mix as SM

M = lambda d: d[:7]
mon = lambda ym: dt.date(int(ym[:4]), int(ym[5:]), 1).strftime('%b %Y')
mon_s = lambda ym: dt.date(int(ym[:4]), int(ym[5:]), 1).strftime('%b')
num = lambda s: float(str(s).replace('$', '').replace(',', '') or 0)


def daily(path):
    v = json.load(open(path))['values']
    h = v[0]
    out = []
    for r in v[1:]:
        r = dict(zip(h, r + [''] * (len(h) - len(r))))
        if not r.get('Date'):
            continue
        out.append({'date': r['Date'], 'guests': int(num(r['Guests'])), 'net': num(r['Net sales']), 'tips': num(r['Tips']), 'dow': r['Day']})
    return out


def main(path, yday):
    D = [d for d in daily(path) if d['date'] <= yday]
    by = collections.defaultdict(lambda: {'net': 0, 'guests': 0, 'tips': 0, 'days': 0, 'dow': collections.Counter(), 'dow_days': collections.Counter(), 'dowl': collections.defaultdict(list)})
    for d in D:
        m = by[M(d['date'])]
        m['net'] += d['net']; m['guests'] += d['guests']; m['tips'] += d['tips']; m['days'] += 1
        m['dow'][d['dow']] += d['net']; m['dow_days'][d['dow']] += 1; m['dowl'][d['dow']].append(d['net'])
    cur = M(yday)
    full = sorted(k for k in by if k < cur)
    months = []
    for k in full + [cur]:
        m = by[k]
        ly = f'{int(k[:4]) - 1}{k[4:]}'
        row = {'month': k, 'net': round(m['net'], 2), 'guests': m['guests'], 'avg_check': round(m['net'] / m['guests'], 2) if m['guests'] else None,
               'open_days': m['days'], 'per_day': round(m['net'] / m['days'], 2) if m['days'] else None, 'partial': k == cur}
        if k == cur:  # same days last year
            last_day = int(yday[8:])
            lyd = [d for d in D if M(d['date']) == ly and int(d['date'][8:]) <= last_day]
            if lyd:
                row['ly_same_days'] = round(sum(d['net'] for d in lyd), 2)
        elif ly in by:
            row['ly_net'] = round(by[ly]['net'], 2)
            row['yoy_pct'] = round((m['net'] / by[ly]['net'] - 1) * 100, 1)
            row['ly_avg_check'] = round(by[ly]['net'] / by[ly]['guests'], 2) if by[ly]['guests'] else None
        months.append(row)

    # category mix by month (2026, from data/mix.enc: monthly blocks + daily files)
    mix = SM.load()
    keys = collections.defaultdict(list)
    for b in mix.get('_blocks', {}).values():
        if not any(i[1].startswith('_g:') for i in b['items']):
            keys[b['from'][:7]].append('_b:' + b['from'] + '..' + b['to'])
    for d in mix:
        if not d.startswith('_') and d <= yday:
            keys[d[:7]].append(d)
    share = {}
    items = {}
    for k in sorted(keys):
        tot, groups = SM.summarize(keys[k], mix)
        share[k] = {g['name']: g['pct'] for g in groups}
        items[k] = {i['name']: i['pct'] for g in groups if g['name'] == 'Wine by the glass' for i in g['items']}

    F = []
    fm = [r for r in months if not r['partial']]
    last = fm[-1] if fm else None
    # 1. last full month vs same month last year, and the streak
    yo = [r for r in fm if 'yoy_pct' in r]
    if yo:
        streak = 0
        for r in reversed(yo):
            if r['yoy_pct'] > 0: streak += 1
            else: break
        r = yo[-1]
        F.append({'title': f"{mon_s(r['month'])} vs last {mon_s(r['month'])}",
                  'detail': f"{mon(r['month'])} made ${r['net']:,.0f}, {'+' if r['yoy_pct']>=0 else '−'}{abs(r['yoy_pct'])}% vs ${r['ly_net']:,.0f} in {mon(str(int(r['month'][:4])-1)+r['month'][4:])}. "
                            + (f"That makes {streak} months in a row ahead of last year." if streak >= 2 else "It breaks a run of months ahead of last year." if r['yoy_pct'] <= 0 else '')})
    # 2. average check trend across 2026
    yr = [r for r in fm if r['month'][:4] == (last or {}).get('month', '0000')[:4] and r['avg_check']]
    if len(yr) >= 3:
        hi = max(yr, key=lambda r: r['avg_check']); lo = min(yr, key=lambda r: r['avg_check'])
        F.append({'title': 'Average check, month by month',
                  'detail': f"Highest in {mon_s(hi['month'])} (${hi['avg_check']:.2f}), lowest in {mon_s(lo['month'])} (${lo['avg_check']:.2f}). "
                            f"{mon_s(last['month'])} averaged ${last['avg_check']:.2f}" + (f" vs ${last['ly_avg_check']:.2f} a year earlier." if last.get('ly_avg_check') else '.')})
    # 3. best and slowest months by sales per open day this year
    if len(yr) >= 3:
        b = max(yr, key=lambda r: r['per_day']); s = min(yr, key=lambda r: r['per_day'])
        F.append({'title': 'Busiest and slowest months',
                  'detail': f"Per open day, {mon_s(b['month'])} was busiest (${b['per_day']:,.0f} a day) and {mon_s(s['month'])} slowest (${s['per_day']:,.0f})."})
    # 4. mix shifts: glass, bottles, to-go, beer — first full month vs last full month with item data
    fmk = [k for k in sorted(share) if k < cur]
    if len(fmk) >= 3:
        a, z = fmk[0], fmk[-1]
        for g in ('Bottles at the bar', 'To-go bottles', 'Beer and cider', 'Wine by the glass'):
            sa, sz = share[a].get(g), share[z].get(g)
            if sa is None or sz is None:
                continue
            series = [share[k].get(g, 0) for k in fmk]
            hk = fmk[series.index(max(series))]
            F.append({'title': f'{g}, month by month',
                      'detail': f"{sz}% of sales in {mon_s(z)}, {'up' if sz>sa else 'down' if sz<sa else 'level'} from {sa}% in {mon_s(a)}. Peak: {mon_s(hk)} at {max(series)}%."})
        # last full month vs the month before: biggest mix moves (in percentage points)
        if len(fmk) >= 2:
            p, z2 = fmk[-2], fmk[-1]
            mv = sorted(((share[z2].get(g, 0) - share[p].get(g, 0), g) for g in ('Wine by the glass', 'Bottles at the bar', 'To-go bottles', 'Beer and cider', 'Food', 'Non-alcoholic')), key=lambda x: -abs(x[0]))[:3]
            F.append({'title': f'What shifted from {mon_s(p)} to {mon_s(z2)}',
                      'detail': ' '.join(f"{g}: {share[p].get(g,0)}% to {share[z2].get(g,0)}% of sales." for d, g in mv if abs(d) >= 0.5)})
        # seasonal patterns: which months each drink/category peaks and dips (share of that month's sales)
        STY = ['Pinot Noir', 'Chilled Red', 'Sparkling Rose', 'Sauv Blanc', 'Riesling', 'Skin Contact', 'Chardonnay', 'Sparkling',
               'Still Rose', 'Ruche', 'Nebbiolo', 'Cider', '$9 Beer', '$12 Beer', 'Meat & Cheese Plate $28']
        nice_n = {'Sparkling Rose': 'Sparkling rosé', 'Still Rose': 'Still rosé', 'Ruche': 'Ruchè', 'Sauv Blanc': 'Sauvignon Blanc',
                  'Meat & Cheese Plate $28': 'The meat & cheese plate', '$9 Beer': '$9 draft', '$12 Beer': '$12 draft'}
        allit = {}
        for k in fmk:
            tot, groups = SM.summarize(keys[k], mix)
            for g in groups:
                for i in g['items']:
                    allit.setdefault(i['name'], {})[k] = i['pct']
        series = [(g, {k: share[k].get(g, 0) for k in fmk}, 1.15) for g in ('Bottles at the bar', 'To-go bottles', 'Beer and cider', 'Food', 'Non-alcoholic', 'Wine by the glass')]
        series += [(n, {k: allit.get(n, {}).get(k, 0) for k in fmk}, 1.35) for n in STY if all(allit.get(n, {}).get(k, 0) > 0 for k in fmk)]
        seas = []
        for n, sr, need in series:
            order = sorted(fmk, key=lambda k: -sr[k])
            top, low = order[:2], order[-2:]
            ht = sum(sr[k] for k in top) / 2; lt = sum(sr[k] for k in low) / 2
            if lt <= 0 or ht / lt < need:
                continue
            fmt = lambda ks: ' and '.join(mon_s(k) for k in sorted(ks))
            pl = n in ('To-go bottles', 'Bottles at the bar')
            seas.append((ht / lt, {'kind': 'season', 'title': f"{nice_n.get(n, n)} peak{'' if pl else 's'} in {fmt(top)}",
                                   'detail': f"{nice_n.get(n, n)} {'were' if pl else 'was'} {sr[top[0]]}% of sales in {mon_s(top[0])} and {sr[top[1]]}% in {mon_s(top[1])}, "
                                             f"against {sr[low[-1]]}% in {mon_s(low[-1])} and {sr[low[0]]}% in {mon_s(low[0])}. "
                                             f"(Share of each month's sales, {mon_s(fmk[0])}–{mon_s(fmk[-1])} {fmk[-1][:4]}.)"}))
        F += [f for _, f in sorted(seas, key=lambda x: -x[0])[:10]]
    # tip rate by month (real tips only start Oct 2026; earlier months use the estimate column, so only real months)
    # weeknight vs weekend: share of each full month's sales from Fri+Sat, and which weekday moves most with the seasons
    yr2 = [r['month'] for r in fm if r['month'][:4] == (last or {}).get('month', '0000')[:4]]
    if len(yr2) >= 4:
        ws = {k: round((by[k]['dow']['Fri'] + by[k]['dow']['Sat']) / by[k]['net'] * 100, 1) for k in yr2 if by[k]['net']}
        hi = max(ws, key=ws.get); lo = min(ws, key=ws.get)
        F.append({'kind': 'season', 'title': 'When weekends carry the most',
                  'detail': f"Friday and Saturday were {ws[hi]}% of sales in {mon_s(hi)} and {ws[lo]}% in {mon_s(lo)}."})
        best = None
        for dname in ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'):
            import statistics
            pd = {k: statistics.median(by[k]['dowl'][dname]) for k in yr2 if len(by[k]['dowl'][dname]) >= 3}
            if len(pd) < 4: continue
            h, l = max(pd, key=pd.get), min(pd, key=pd.get)
            r = pd[h] / pd[l] if pd[l] else 0
            if not best or r > best[0]: best = (r, dname, h, l, pd)
        if best and best[0] >= 1.4:
            r, dname, h, l, pd = best
            full = {'Mon': 'Mondays', 'Tue': 'Tuesdays', 'Wed': 'Wednesdays', 'Thu': 'Thursdays', 'Fri': 'Fridays', 'Sat': 'Saturdays', 'Sun': 'Sundays'}[dname]
            F.append({'kind': 'season', 'title': f'{full} swing most with the season',
                      'detail': f"{full} made about ${pd[h]:,.0f} on a typical night in {mon_s(h)} and ${pd[l]:,.0f} in {mon_s(l)}, the biggest seasonal swing of any night (median night, so one holiday rush doesn't skew it)."})
    # guests vs average check: where last month's change came from
    if last and last.get('ly_net'):
        ly = by[f"{int(last['month'][:4]) - 1}{last['month'][4:]}"]
        gp = round((last['guests'] / ly['guests'] - 1) * 100, 1)
        F.append({'title': 'More guests or bigger checks?',
                  'detail': f"{mon_s(last['month'])} had {last['guests']:,} guests, {'+' if gp>=0 else '−'}{abs(gp)}% vs {ly['guests']:,} a year earlier. The average check went from ${last['ly_avg_check']:.2f} to ${last['avg_check']:.2f}."})
    yd = [d for d in D if d['date'][:4] == yday[:4]]
    lyd = [d for d in D if d['date'][:4] == str(int(yday[:4]) - 1) and d['date'][5:] <= yday[5:]]
    ytd = {'net': round(sum(d['net'] for d in yd), 2), 'through': yday, 'guests': sum(d['guests'] for d in yd)}
    if lyd:
        ytd['ly_net'] = round(sum(d['net'] for d in lyd), 2)
        if ytd['ly_net']:
            ytd['pct'] = round((ytd['net'] / ytd['ly_net'] - 1) * 100, 1)
    # Yearly goal (Denise, Jan 1 2027: "+10% over 2026"): goal = last year's same days x (1 + growth)
    g = GOALS.get(yday[:4])
    if g is not None:
        ly_full = sum(d['net'] for d in D if d['date'][:4] == str(int(yday[:4]) - 1))
        ytd['goal_for'] = yday[:4]
        ytd['goal_growth_pct'] = round(g * 100)
        ytd['goal_year'] = round(ly_full * (1 + g), -3)
        if ytd.get('ly_net'):
            ytd['goal_to_date'] = round(ytd['ly_net'] * (1 + g), 2)
            ytd['goal_pct'] = round((ytd['net'] / ytd['goal_to_date'] - 1) * 100, 1)
    print(json.dumps({'ytd': ytd, 'months': months, 'mix': share, 'findings': F}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
