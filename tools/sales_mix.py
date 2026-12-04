#!/usr/bin/env python3
"""Sales mix for the Fool's Errand card: what share of sales each kind of drink, food and item is.

  python3 tools/sales_mix.py add PRODUCT_MIX.csv [DATE]   store one day's Upserve product mix (DATE from the file if omitted)
  python3 tools/sales_mix.py build DATE                   print {"sales_mix": {...}} for fe_yesterday (DATE = yesterday, SF)
  python3 tools/sales_mix.py add-rest MONTHLY.csv FROM TO  store FROM..TO as (monthly product mix) minus (daily files already saved for that month)
  python3 tools/sales_mix.py add-months ITEMS.json        store item-level month blocks {"YYYY-MM": [[name, cat, sold, net], ...]} (Upserve HQ pmix/items.json)
  python3 tools/sales_mix.py add-totals ROWS.json          store month totals by group: [["2026-01", wine, beer, non_alc, food, fees], ...]
                                                          (from the Monthly tab of the Sales sheet; wine there = glass + bottles + to-go)

Blocks (periods without daily files) live under mix["_blocks"] = {id: {"from","to","items":[[name, cat, sold, net]]}}.

Stores every day's items, encrypted, in data/mix.enc: {date: [[item, upserve_category, sold, net], ...]}.
Percent = share of total net sales (same total as the Daily tab, card surcharge fees included as their own line).
"""
import csv, datetime as dt, io, json, os, re, sys

sys.path.insert(0, os.path.dirname(__file__))
import publish as P

MIX = os.path.join(P.DATA, 'mix.enc')

# Plain-language groups, in display order
GROUPS = ['Wine (glass, bottles and to-go together)', 'Wine by the glass', 'Bottles at the bar', 'To-go bottles', 'Beer and cider', 'Non-alcoholic', 'Food',
          'Card surcharge fees', 'Other']


# Upserve renames keep the item's history under the newest name, so a monthly report shows renamed
# buttons under their later name. Daily name -> name the monthly report uses.
ALIAS = {'Cab Franc BTG': 'Tempranillo BTG', 'Gruner BTG': 'Chardonnay BTG'}
BLOCK_GROUP = {'wine': 'Wine', 'beer': 'Beer and cider', 'non_alc': 'Non-alcoholic', 'food': 'Food',
               'fees': 'Card surcharge fees'}
WINE3 = ('Wine by the glass', 'Bottles at the bar', 'To-go bottles')


def norm(n):
    n = re.sub(r'\s+', ' ', n).strip()
    return ALIAS.get(n, n)


def group_of(name, cat):
    if (cat or '').startswith('_g:'):
        return cat[3:]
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


def rows_for(keys, mix):
    for k in keys:
        if k.startswith('_b:'):
            yield from mix['_blocks'][k[3:]]['items']
        else:
            yield from mix.get(k, [])


def summarize(days, mix, merge_wine=False, block_label=None, rest_label=None):
    tot = 0.0
    G = {}
    for name, cat, sold, net in rows_for(days, mix):
            g = group_of(name, cat)
            if merge_wine and g in WINE3:
                g = 'Wine'
            elif not merge_wine and g == 'Wine':
                g = 'Wine (glass, bottles and to-go together)'
            e = G.setdefault(g, {'net': 0.0, 'items': {}})
            e['net'] += net
            isb = (cat or '').startswith('_g:')
            nm = block_label if (block_label and isb) else rest_label if (rest_label and not isb) else pretty(name)
            it = e['items'].setdefault(nm, [0.0, 0.0])
            it[0] += 0 if (nm != pretty(name)) else (sold or 0)
            it[1] += net
            tot += net
    pct = lambda x: round(x / tot * 100, 1) if tot else 0
    groups = []
    for g in (['Wine'] if merge_wine else []) + GROUPS:
        if g not in G or abs(G[g]['net']) < 0.005:
            continue
        items = sorted(G[g]['items'].items(), key=lambda kv: -kv[1][1])
        groups.append({'name': g, 'net': round(G[g]['net'], 2), 'pct': pct(G[g]['net']),
                       'items': [{'name': k, 'sold': int(round(v[0])), 'net': round(v[1], 2), 'pct': pct(v[1])}
                                 for k, v in items if abs(v[1]) >= 0.005]})
    return round(tot, 2), groups


def blocks(mix):
    return mix.get('_blocks', {})


def nice(s):
    return dt.date.fromisoformat(s).strftime('%b %-d')


def ndays(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days + 1


def cmd_add_rest(path, frm, to):
    """Monthly product mix minus the daily files already saved for that month = the days without daily files."""
    _, items = parse(open(path, encoding='utf-8-sig').read())
    mix = load()
    month = frm[:7]
    agg = {}
    for k in mix:
        if k[:7] == month and not k.startswith('_') and not (frm <= k <= to):
            for n, c, sold, net in mix[k]:
                a = agg.setdefault(norm(n), [0.0, 0.0])
                a[0] += sold
                a[1] += net
    rest = []
    for n, c, sold, net in items:
        a = agg.pop(norm(n), [0.0, 0.0])
        r = [norm(n), c, round(sold - a[0]), round(net - a[1], 2)]
        if abs(r[3]) >= 0.005:
            rest.append(r)
    if agg:
        sys.exit('Daily items missing from the monthly file (add them to ALIAS): ' + ', '.join(agg))
    bad = [r for r in rest if r[3] < -0.01]
    if bad:
        sys.exit('Negative leftovers, check renamed items: ' + repr(bad))
    mix.setdefault('_blocks', {})[f'{frm}..{to}'] = {'from': frm, 'to': to, 'items': rest,
                                                      'source': os.path.basename(path)}
    P.enc(mix, MIX)
    print(f'{frm}..{to}: {len(rest)} items, ${sum(r[3] for r in rest):,.2f} net')


def cmd_add_totals(path):
    rows = json.load(open(path))
    mix = load()
    B = mix.setdefault('_blocks', {})
    for m, *vals in rows:
        y, mo = map(int, m.split('-'))
        last = (dt.date(y + mo // 12, mo % 12 + 1, 1) - dt.timedelta(days=1)).isoformat()
        label = dt.date(y, mo, 1).strftime('%B') + ' (monthly report, no item detail)'
        B[f'{m}-01..{last}'] = {'from': f'{m}-01', 'to': last, 'source': 'Sales sheet, Monthly tab',
                                'items': [[label, '_g:' + BLOCK_GROUP[k], 0, float(v)]
                                          for k, v in zip(('wine', 'beer', 'non_alc', 'food', 'fees'), vals) if v]}
    P.enc(mix, MIX)
    print(len(rows), 'months saved')


def cmd_add_months(path):
    """Item-level monthly product mix: {"YYYY-MM": [[name, category, sold, net], ...]} (from Upserve HQ pmix/items.json)."""
    data = json.load(open(path))
    mix = load()
    B = mix.setdefault('_blocks', {})
    for m, items in sorted(data.items()):
        y, mo = map(int, m.split('-'))
        last = (dt.date(y + mo // 12, mo % 12 + 1, 1) - dt.timedelta(days=1)).isoformat()
        B[f'{m}-01..{last}'] = {'from': f'{m}-01', 'to': last, 'source': 'Upserve HQ product mix (items)',
                                'items': [[norm(n), c, s, round(float(v), 2)] for n, c, s, v in items]}
        print(m, len(items), 'items', f"${sum(float(i[3]) for i in items):,.2f}")
    P.enc(mix, MIX)


def cmd_build(date):
    mix = load()
    have = sorted(d for d in mix if not d.startswith('_') and d <= date and mix[d])
    if not have:
        print(json.dumps({'sales_mix': None}))
        return
    D = dt.date.fromisoformat(date)
    yr = date[:4]
    blk = sorted((b for b in blocks(mix).values() if b['from'][:4] == yr and b['to'] <= date and b['to'] < have[0]),
                 key=lambda b: b['from'])
    bkeys = lambda bs: ['_b:' + b['from'] + '..' + b['to'] for b in bs]
    periods = []

    def add(key, label, keys, first, last, ndays_, merge=False, bl=None, rl=None):
        if not keys:
            return
        total, groups = summarize(keys, mix, merge, bl, rl)
        rng = nice(first) + (('–' + nice(last)) if last != first else '')
        periods.append({'key': key, 'label': label, 'range': rng, 'days': ndays_, 'total': total, 'groups': groups})

    day = [d for d in have if d == date]
    add('day', D.strftime('%a %b %-d'), day, date, date, 1)
    mon = [d for d in have if d[:7] == date[:7]]
    mb = [b for b in blk if b['from'][:7] == date[:7]]
    if mon:
        f = (mb[0]['from'] if mb else mon[0])
        add('month', D.strftime('%B') + ' so far', bkeys(mb) + mon, f, mon[-1], len(mon) + sum(ndays(b['from'], b['to']) for b in mb))
    yd = [d for d in have if d[:4] == yr]
    item_blk = [b for b in blk if not any(i[1].startswith('_g:') for i in b['items'])]
    grp_blk = [b for b in blk if b not in item_blk]
    # Full item detail (glass vs bottles vs to-go) from the first day it exists
    f = item_blk[0]['from'] if item_blk else yd[0]
    if grp_blk:
        add('since', 'Since ' + nice(f), bkeys(item_blk) + yd, f, yd[-1],
            len(yd) + sum(ndays(b['from'], b['to']) for b in item_blk))
    yf = blk[0]['from'] if blk else yd[0]
    ylabel = (yr + ' so far') if yf[5:] == '01-01' else 'Since ' + nice(yf)
    add('year', ylabel, bkeys(blk) + yd, yf, yd[-1], len(yd) + sum(ndays(b['from'], b['to']) for b in blk), merge=bool(grp_blk),
        bl=(nice(grp_blk[0]['from']) + '–' + nice(grp_blk[-1]['to'])) if grp_blk else None,
        rl=(nice(f) + '–' + nice(yd[-1])) if grp_blk else None)
    note = ''
    if grp_blk:
        note = (f'The {nice(grp_blk[0]["from"])}–{nice(grp_blk[-1]["to"])} reports only split wine, beer, non-alcoholic, food and fees, '
                f'so "{yr} so far" shows wine as one line. For glass vs bottles vs to-go and each item, tap "Since {nice(f)}".')
    elif yf[5:] != '01-01':
        note = f'Item sales start {nice(yf)}.'
    print(json.dumps({'sales_mix': {'periods': periods, 'note': note,
                                    'basis': 'Upserve product mix; share of total net sales (before tax), card surcharge fees on their own line.'}},
                     ensure_ascii=False, indent=1))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'add':
        cmd_add(a[1], a[2] if len(a) > 2 else None)
    elif a and a[0] == 'add-rest':
        cmd_add_rest(a[1], a[2], a[3])
    elif a and a[0] == 'add-months':
        cmd_add_months(a[1])
    elif a and a[0] == 'add-totals':
        cmd_add_totals(a[1])
    elif a and a[0] == 'build':
        cmd_build(a[1])
    else:
        print(__doc__)
