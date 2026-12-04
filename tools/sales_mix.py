#!/usr/bin/env python3
"""Sales mix for the Fool's Errand card: what share of sales each kind of drink, food and item is.

  python3 tools/sales_mix.py add PRODUCT_MIX.csv [DATE]   store one day's Upserve product mix (DATE from the file if omitted)
  python3 tools/sales_mix.py build DATE                   print {"sales_mix": {...}} for fe_yesterday (DATE = yesterday, SF)

Stores every day's items, encrypted, in data/mix.enc: {date: [[item, upserve_category, sold, net], ...]}.
Percent = share of total net sales (same total as the Daily tab, card surcharge fees included as their own line).
"""
import csv, datetime as dt, io, json, os, re, sys

sys.path.insert(0, os.path.dirname(__file__))
import publish as P

MIX = os.path.join(P.DATA, 'mix.enc')

# Plain-language groups, in display order
GROUPS = ['Wine by the glass', 'Bottles at the bar', 'To-go bottles', 'Beer and cider', 'Non-alcoholic', 'Food',
          'Card surcharge fees', 'Other']


def group_of(name, cat):
    n, c = name.lower(), (cat or '').lower()
    if 'togo' in n or 'to go' in n or c == 'to go btl':
        return 'To-go bottles'
    if c.startswith('retail btl') or n == 'open (btl)':
        return 'Bottles at the bar'
    if 'surcharge' in n or c == 'fees':
        return 'Card surcharge fees'
    if c == 'food':
        return 'Food'
    if n.startswith('n/a') or 'non-alc' in n or 'na ' == n[:3]:
        return 'Non-alcoholic'
    if 'btg' in n or re.match(r'happy hour (white|red|ros)', n) or c == 'wine btg':
        return 'Wine by the glass'
    if 'beer' in n or 'cider' in n or c == 'beer':
        return 'Beer and cider'
    if c == 'n/a beverages':
        return 'Non-alcoholic'
    return 'Other'


def pretty(name):
    m = {'Open (TOGO BTL)': 'To-go bottles', 'Open (BTL)': 'Bottles opened at the bar',
         'Credit Card Surcharge Fee': 'Card surcharge fee'}
    if name in m:
        return m[name]
    return re.sub(r'\s*BTG$', '', re.sub(r'(?i)blanc\s*btg', 'Blanc', name)).strip()


def parse(text):
    lines = [l for l in text.replace('\r', '').split('\n')]
    start = next(i for i, l in enumerate(lines) if l.startswith('Type,'))
    rows = list(csv.reader(io.StringIO('\n'.join(l.strip() for l in lines[start:] if l.strip()))))
    h = rows[0]
    out = []
    for r in rows[1:]:
        if len(r) < len(h):
            continue
        d = dict(zip(h, r))
        if d['Type'] != 'Item':
            continue
        out.append([d['Name'], d['Category Name'], float(d['Sold'] or 0), round(float(d['Net'] or 0), 2)])
    m = re.search(r'(\d{2})-(\d{2})-(\d{4}) to', text)
    date = f'{m.group(3)}-{m.group(1)}-{m.group(2)}' if m else None
    return date, out


def load():
    return P.dec(MIX) if os.path.exists(MIX) else {}


def cmd_add(path, date=None):
    d, items = parse(open(path, encoding='utf-8-sig').read())
    date = date or d
    mix = load()
    mix[date] = items
    P.enc(mix, MIX)
    print(f'{date}: {len(items)} items, ${sum(i[3] for i in items):,.2f} net')


def summarize(days, mix):
    tot = 0.0
    G = {}
    for day in days:
        for name, cat, sold, net in mix.get(day, []):
            g = group_of(name, cat)
            e = G.setdefault(g, {'net': 0.0, 'items': {}})
            e['net'] += net
            it = e['items'].setdefault(pretty(name), [0.0, 0.0])
            it[0] += sold
            it[1] += net
            tot += net
    pct = lambda x: round(x / tot * 100, 1) if tot else 0
    groups = []
    for g in GROUPS:
        if g not in G or abs(G[g]['net']) < 0.005:
            continue
        items = sorted(G[g]['items'].items(), key=lambda kv: -kv[1][1])
        groups.append({'name': g, 'net': round(G[g]['net'], 2), 'pct': pct(G[g]['net']),
                       'items': [{'name': k, 'sold': int(round(v[0])), 'net': round(v[1], 2), 'pct': pct(v[1])}
                                 for k, v in items if abs(v[1]) >= 0.005]})
    return round(tot, 2), groups


def cmd_build(date):
    mix = load()
    have = sorted(d for d in mix if d <= date and mix[d])
    if not have:
        print(json.dumps({'sales_mix': None}))
        return
    D = dt.date.fromisoformat(date)
    nice = lambda s: dt.date.fromisoformat(s).strftime('%b %-d')
    periods = []
    for key, label, days in (
            ('day', D.strftime('%a %b %-d'), [d for d in have if d == date]),
            ('month', D.strftime('%B') + ' so far', [d for d in have if d[:7] == date[:7]]),
            ('year', (str(D.year) + ' so far') if min(d for d in have if d[:4] == date[:4])[5:] == '01-01'
             else 'Since ' + nice(min(d for d in have if d[:4] == date[:4])), [d for d in have if d[:4] == date[:4]])):
        if not days:
            continue
        total, groups = summarize(days, mix)
        rng = nice(days[0]) + (('–' + nice(days[-1])) if len(days) > 1 else '')
        periods.append({'key': key, 'label': label, 'range': rng, 'days': len(days), 'total': total, 'groups': groups})
    first = have[0]
    note = ('Item sales are saved from ' + nice(first) + ' on (when the daily product-mix emails start), so the longest view starts there. Send an Upserve product mix export for Jan 1 to ' + nice(first) + ' to fill in the whole year.') if first[5:] > '01-01' else ''
    print(json.dumps({'sales_mix': {'periods': periods, 'note': note,
                                    'basis': 'Upserve daily product mix; share of total net sales (before tax), card surcharge fees shown on their own line.'}},
                     ensure_ascii=False, indent=1))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'add':
        cmd_add(a[1], a[2] if len(a) > 2 else None)
    elif a and a[0] == 'build':
        cmd_build(a[1])
    else:
        print(__doc__)
