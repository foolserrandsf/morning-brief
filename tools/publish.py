#!/usr/bin/env python3
"""Morning Brief publisher.

Everything personal is encrypted before it lands in this public repo.
The passphrase comes from the MB_KEY environment variable and is never
written to disk.

Commands
  state                 print the decrypted learning state (what's been taught, counters)
  brief FILE.json       validate a day's brief, add its quiz items to the pool, encrypt + write
  recs FILE.json        publish a Tue/Sat bottle-recs card (shows in the app until replaced)
  birthdays FILE        save her phone's Birthdays calendar (YYYY-MM-DD|Title lines) into the encrypted state
  check                 decrypt every file to prove the passphrase and files are good
  progress FILE         decrypt the synced quiz progress (the joined column A of the "sync" tab
                        in the "Morning Brief Sync" sheet, saved to FILE) and list what she
                        struggles with, so the brief can revisit it
  prompt                print the daily Morning Brief task's full instructions (kept encrypted in data/prompt.enc)
  prompt-set FILE       replace those instructions
  pings new ID...       print which Gmail message ids haven't been pinged to her phone yet
  pings add ID...       remember ids as pinged (kept 21 days), so no email is pinged twice
  backlog SYNC DATE     per lesson track, the past lessons she never touched (no quiz answer), oldest first
  catchup BRIEF SYNC    in a brief JSON, swap each track's lesson for her oldest untouched one
                        (marked catch_up), so no new lesson is introduced until she has caught up
"""
import base64, json, os, sys, hashlib, datetime, re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
ITER = 1000000
TRACKS = {'kanji', 'bottle', 'wset', 'stocks', 'crypto', 'filipino', 'football', 'japanese'}

# Furigana markup: {漢字|かんじ} shows kana under the kanji; {漢字|-} keeps it bare on purpose
# (used when a quiz is testing that very reading). Kanji she has learned never need it.
NUMBERS = set('一二三四五六七八九十百千万')
RUBY = re.compile(r'\{([^{}|]+)\|([^{}]*)\}')
KANJI = re.compile(r'[\u4e00-\u9fff\u3005]')
KANA = re.compile(r'^[\u3040-\u30ff\u30fc・ー\s]+$')
SKIP_KEYS = {'url', 'photo', 'img', 'ref'}


def plain(t):
    return RUBY.sub(lambda m: m.group(1), t)


def learned_kanji(st, upto):
    have = set(NUMBERS)
    for x in st.get('taught', {}).get('kanji', []):
        if x['date'] <= upto:
            have.update(KANJI.findall(x.get('ref', '')))
    return have


def check_furigana(b, have, errs):
    def walk(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in SKIP_KEYS or path + '.' + k == '.kanji.kanji':
                    continue
                walk(v, path + '.' + k)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f'{path}[{i}]')
        elif isinstance(o, str):
            for m in RUBY.finditer(o):
                if m.group(2) != '-' and not KANA.match(m.group(2)):
                    errs.append(f'{path}: reading for {m.group(1)} must be kana: {m.group(2)}')
            bare = [c for c in KANJI.findall(RUBY.sub('', o)) if c not in have]
            if bare:
                errs.append(f'{path}: add furigana for unlearned kanji {"".join(dict.fromkeys(bare))} in: {o[:60]}')
    walk(b, '')


def b64(b): return base64.b64encode(b).decode()


def salt():
    p = os.path.join(DATA, 'salt.json')
    if not os.path.exists(p):
        os.makedirs(DATA, exist_ok=True)
        json.dump({'salt': b64(os.urandom(16)), 'iter': ITER}, open(p, 'w'))
    j = json.load(open(p))
    return base64.b64decode(j['salt']), j['iter']


def key():
    pw = os.environ.get('MB_KEY')
    if not pw:
        sys.exit('MB_KEY is not set')
    s, it = salt()
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=s, iterations=it).derive(pw.encode())


def enc(obj, path):
    n = os.urandom(12)
    c = AESGCM(key()).encrypt(n, json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode(), None)
    json.dump({'v': 1, 'n': b64(n), 'c': b64(c)}, open(path, 'w'))


def dec(path):
    j = json.load(open(path))
    return json.loads(AESGCM(key()).decrypt(base64.b64decode(j['n']), base64.b64decode(j['c']), None))


def load_state():
    p = os.path.join(DATA, 'state.enc')
    st = dec(p) if os.path.exists(p) else {}
    st.setdefault('pool', {})          # quiz items ever taught, by id
    st.setdefault('dates', [])         # published brief dates, newest last
    st.setdefault('taught', {})        # track -> list of {date, ref, title}
    st.setdefault('counters', {'kanji_next': 1, 'wset': 0, 'stocks': 0, 'crypto': 0, 'filipino': 0})
    st.setdefault('recs', None)
    return st


LESSONS = os.path.join(DATA, 'lessons.enc')
PAUSED = {'stocks', 'crypto'}  # Denise, Nov 4: leave these lessons out for now
SEC = {'football': 'football_101', 'japanese': 'japanese_lesson'}


def load_lessons():
    """Every new lesson as first published: track -> date -> section (so catch-ups can re-serve it)."""
    return dec(LESSONS) if os.path.exists(LESSONS) else {}


ANSWERED_CACHE = '/tmp/mb_answered.json'  # written by `progress`, read by `brief` in the same run


def catch_up_plan(done):
    today = datetime.date.today().isoformat()
    bl = backlog(None, '9999', done)
    if not bl:
        return 'All caught up: write a new lesson for every track.'
    return {'rule': ("Denise: bring back one missed lesson per track; don't introduce new ones until she's caught up. "
                     "For these tracks DON'T write a new lesson or advance the counter; put a minimal placeholder "
                     "section there and `publish.py brief` swaps in her oldest missed lesson automatically. "
                     "Write new lessons only for tracks not listed."),
            'tracks': {t: f'{len(v)} missed, oldest {v[0][0]}' for t, v in sorted(bl.items())}}


def cached_answered():
    try:
        c = json.load(open(ANSWERED_CACHE))
        if datetime.datetime.now().timestamp() - c['t'] < 8 * 3600:
            return set(c['ids'])
    except Exception:
        pass
    return None


def answered_ids(sync_path):
    j = json.loads(open(sync_path).read().strip())
    prog = json.loads(AESGCM(key()).decrypt(base64.b64decode(j['n']), base64.b64decode(j['c']), None))
    return set(prog.get('P', {}))


def backlog(sync_path, today, done=None):
    """track -> oldest-first list of (date, section) for past lessons with no quiz answer at all."""
    st, lessons = load_state(), load_lessons()
    done = answered_ids(sync_path) if done is None else done
    dates = {}
    for iid, it in st['pool'].items():
        if it.get('track') in TRACKS and it.get('date', '9') < today:
            t = dates.setdefault(it['track'], {}).setdefault(it['date'], [0, 0])
            t[0] += 1
            t[1] += iid in done
    out = {}
    for track, ds in dates.items():
        if track in PAUSED:
            continue
        for d in sorted(x for x, (n, a) in ds.items() if a == 0):
            sec = lessons.get(track, {}).get(d)
            if sec is None:
                f = os.path.join(DATA, 'briefs', d + '.enc')
                sec = (dec(f).get(SEC.get(track, track)) if os.path.exists(f) else None) or None
                if sec and sec.get('catch_up'):
                    sec = None
            if sec and sec.get('quiz'):
                out.setdefault(track, []).append((d, sec))
    return out


def cmd_backlog(sync_path, today):
    b = backlog(sync_path, today)
    print(json.dumps({t: {'left': len(v), 'oldest': v[0][0], 'title': v[0][1].get('title', ''), 'dates': [d for d, _ in v]}
                      for t, v in sorted(b.items())}, ensure_ascii=False, indent=1))


def apply_catchup(br, bl, only=None):
    done = []
    for track, items in bl.items():
        if only and track not in only:
            continue
        d, sec = items[0]
        sec = dict(sec, catch_up=d, catch_up_left=len(items) - 1)
        br[SEC.get(track, track)] = sec
        done.append(f'{track} <- {d} ({len(items) - 1} more after this)')
    return done


def cmd_catchup(brief_path, sync_path, only=None):
    br = json.load(open(brief_path))
    done = apply_catchup(br, backlog(sync_path, br['date']), only)
    json.dump(br, open(brief_path, 'w'), ensure_ascii=False)
    print('Catch-up lessons:\n  ' + ('\n  '.join(done) if done else 'none, all caught up'))


PROMPT = os.path.join(DATA, 'prompt.enc')


def cmd_prompt(path=None):
    if path:
        enc({'text': open(path).read(), 'updated': datetime.datetime.now().isoformat(timespec='minutes')}, PROMPT)
        print('Prompt saved')
    else:
        print(dec(PROMPT)['text'])


PINGS = os.path.join(DATA, 'pings.enc')


def cmd_pings(action, ids):
    p = dec(PINGS) if os.path.exists(PINGS) else {}
    if action == 'new':
        print(json.dumps([i for i in ids if i not in p]))
        return
    now = datetime.date.today().isoformat()
    for i in ids:
        p.setdefault(i, now)
    cutoff = (datetime.date.today() - datetime.timedelta(days=21)).isoformat()
    enc({k: v for k, v in p.items() if v >= cutoff}, PINGS)
    print(f'{len(ids)} marked pinged')


def save_state(st):
    enc(st, os.path.join(DATA, 'state.enc'))


def bump_version(date):
    p = os.path.join(DATA, 'latest.json')
    try:
        old = json.load(open(p))
    except Exception:
        old = {}
    new = {'date': date, 'v': datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).strftime('%Y%m%d%H%M%S')}
    if old.get('app'):
        new['app'] = old['app']  # keep the app build stamp so phones still notice app updates
    json.dump(new, open(p, 'w'))


def check_quiz(items, where, errs):
    for i, q in enumerate(items or []):
        tag = f'{where}[{i}]'
        for k in ('q', 'o', 'a', 'w'):
            if k not in q:
                errs.append(f'{tag} missing "{k}"')
        if isinstance(q.get('o'), list):
            if not 2 <= len(q['o']) <= 5:
                errs.append(f'{tag} needs 2-5 options')
            if not isinstance(q.get('a'), int) or not 0 <= q['a'] < len(q['o']):
                errs.append(f'{tag} answer index out of range')


def validate(b):
    errs = []
    if not re.match(r'^\d{4}-\d{2}-\d{2}$', b.get('date', '')):
        errs.append('date must be YYYY-MM-DD')
    for k in ('focus', 'calendar', 'inbox', 'news', 'kanji', 'bottle', 'wset', 'filipino'):
        if k not in b:
            errs.append(f'missing section "{k}"')
    for k in ('kanji', 'bottle', 'wset', 'stocks', 'crypto', 'filipino'):
        if k in PAUSED and not b.get(k):
            continue
        sec = b.get(k) or {}
        if not sec.get('quiz'):
            errs.append(f'{k}.quiz is empty (every lesson ends in a check)')
        check_quiz(sec.get('quiz'), k + '.quiz', errs)
    if b.get('japanese_lesson'):
        if not b['japanese_lesson'].get('quiz'):
            errs.append('japanese_lesson.quiz is empty (every lesson ends in a check)')
        check_quiz(b['japanese_lesson'].get('quiz'), 'japanese_lesson.quiz', errs)
    if b.get('football_101'):
        if not b['football_101'].get('quiz'):
            errs.append('football_101.quiz is empty (every lesson ends in a check)')
        check_quiz(b['football_101'].get('quiz'), 'football_101.quiz', errs)
    for i, n in enumerate(b.get('news') or []):
        if not n.get('url'):
            errs.append(f'news[{i}] has no url')
    bt = b.get('bottle') or {}
    if bt and not bt.get('photo'):
        errs.append('bottle.photo missing (label photo is required)')
    return errs


def shuffle_options(b):
    """Put each quiz's right answer in a varied position (stable per question), so it's never always A."""
    import random
    for k in ('kanji', 'bottle', 'wset', 'stocks', 'crypto', 'filipino', 'football_101', 'japanese_lesson'):
        for q in (b.get(k) or {}).get('quiz') or []:
            o, a = q.get('o'), q.get('a')
            if not isinstance(o, list) or not isinstance(a, int) or not 0 <= a < len(o):
                continue
            right = o[a]
            r = random.Random(hashlib.sha1(plain(q['q']).encode()).hexdigest())
            o2 = o[:]
            r.shuffle(o2)
            q['o'], q['a'] = o2, o2.index(right)


def cmd_brief(path):
    b = json.load(open(path))
    ans = cached_answered()
    if ans is not None and not os.environ.get('MB_NO_CATCHUP'):
        cu = apply_catchup(b, backlog(None, b['date'], ans),
                           [t for t in TRACKS if not (b.get(SEC.get(t, t)) or {}).get('catch_up')])
        if cu:
            print('Catch-up lessons (oldest missed, one per track):\n  ' + '\n  '.join(cu))
    shuffle_options(b)
    errs = validate(b)
    st = load_state()
    d = b['date']
    have = learned_kanji(st, d)
    have.update(KANJI.findall(b.get('kanji', {}).get('kanji', '')))
    check_furigana(b, have, errs)
    if errs:
        sys.exit('Brief not published:\n  ' + '\n  '.join(errs))
    added = 0
    lessons = load_lessons()
    for track in ('kanji', 'bottle', 'wset', 'stocks', 'crypto', 'filipino', 'football', 'japanese'):
        sec = b.get(SEC.get(track, track))
        if not sec or not sec.get('quiz'):
            continue
        ref = sec.get('ref') or sec.get('title') or track
        cu = sec.get('catch_up')
        for i, q in enumerate(sec['quiz']):
            iid = hashlib.sha1(f'{track}|{ref}|{plain(q["q"])}'.encode()).hexdigest()[:12]
            item = dict(q, id=iid, track=track, date=(cu or d), ref=ref, title=sec.get('title', ''))
            if track == 'bottle' and sec.get('photo'):
                item.setdefault('img', sec['photo'])
                if sec.get('photo_blur') is not None:
                    item.setdefault('blur', sec['photo_blur'])
            if iid not in st['pool']:
                added += 1
            st['pool'][iid] = item
        if cu:
            continue  # a re-served lesson: not new, keeps its original date
        lessons.setdefault(track, {})[d] = sec
        log = st['taught'].setdefault(track, [])
        if not any(x['date'] == d for x in log):
            log.append({'date': d, 'ref': ref, 'title': sec.get('title', '')})
    k = b['kanji']
    if isinstance(k.get('n'), int):
        st['counters']['kanji_next'] = max(st['counters'].get('kanji_next', 1), k['n'] + 1)
    for t in ('wset', 'stocks', 'crypto', 'filipino', 'football', 'japanese'):
        n = (b.get(SEC.get(t, t)) or {}).get('n')
        if isinstance(n, int):
            st['counters'][t] = max(st['counters'].get(t, 0), n)
    if d not in st['dates']:
        st['dates'].append(d)
        st['dates'].sort()
    b['published_at'] = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat() + 'Z'
    os.makedirs(os.path.join(DATA, 'briefs'), exist_ok=True)
    enc(b, os.path.join(DATA, 'briefs', d + '.enc'))
    save_state(st)
    enc(lessons, LESSONS)
    save_phrasebook(d, b.get('japan'))
    bump_version(d)
    print(f'Published {d}: {added} new quiz items, pool now {len(st["pool"])}')


def cmd_recs(path):
    r = json.load(open(path))
    for k in ('posted', 'title', 'try', 'push'):
        if k not in r:
            sys.exit(f'recs missing "{k}"')
    st = load_state()
    st['recs'] = r
    save_state(st)
    latest = json.load(open(os.path.join(DATA, 'latest.json')))
    bump_version(latest['date'])
    print('Recs published:', r['title'])


def cmd_state():
    st = load_state()
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-7))).strftime('%Y-%m-%d')
    out = {
        'birthdays_next_3_days': birthdays_near(st, today),
        'counters': st['counters'],
        'dates': st['dates'][-10:],
        'pool_size': len(st['pool']),
        'taught': {t: [f"{x['date']} {x['ref']}" for x in v] for t, v in st['taught'].items()},
        'recs': (st['recs'] or {}).get('title'),
    }
    print(json.dumps(out, ensure_ascii=False, indent=1))


def cmd_progress(path):
    j = json.loads(open(path).read().strip())
    prog = json.loads(AESGCM(key()).decrypt(base64.b64decode(j['n']), base64.b64decode(j['c']), None))
    st = load_state()
    P = prog.get('P', {})
    rows = []
    for iid, p in P.items():
        it = st['pool'].get(iid)
        if it:
            rows.append((p.get('wrong', 0), p.get('box', 0), it['track'], it['ref'], it['q']))
    struggling = sorted([r for r in rows if r[0] > 0 and r[1] < 3], reverse=True)
    mastered = [r for r in rows if r[1] >= 3]
    print(json.dumps({
        'answered': len(rows), 'mastered': len(mastered),
        'struggling': [{'track': t, 'ref': ref, 'q': q, 'misses': w} for w, b, t, ref, q in struggling[:20]],
        'days_with_cards_done': sorted(k for k in prog.get('DONE', {}) if k[:1].isdigit())[-14:],
        'one_thing': {d: last_focus(v) for d, v in sorted((k, v) for k, v in prog.get('DONE', {}).items() if k[:1].isdigit())[-3:]},
        'phone_tz': phone_tz(prog),
        'shopping': shopping(prog),
        'brain_dump_checks': bd_checks(prog),
        'catch_up': catch_up_plan(set(P)),
    }, ensure_ascii=False, indent=1))
    json.dump({'t': datetime.datetime.now().timestamp(), 'ids': sorted(P)}, open(ANSWERED_CACHE, 'w'))


def bd_checks(prog):
    """Brain Dump check-offs she made in this app (DONE['bd'] events): the latest event per task id,
    as [{id, done, t (ms)}]. Copy each into the Brain Dump app only if it's newer than that item's updatedAt there."""
    last = {}
    for v in prog.get('DONE', {}).get('bd', {}).values():
        if isinstance(v, dict) and v.get('k') == 'bd' and v.get('id') and v.get('t', 0) >= last.get(v['id'], {}).get('t', 0):
            last[v['id']] = v
    return [{'id': i, 'done': e.get('a') == 'done', 't': e.get('t', 0)} for i, e in sorted(last.items(), key=lambda x: x[1].get('t', 0))]


def cmd_bdchecks(path):
    """Print the Brain Dump check-offs from her synced progress blob (see bd_checks)."""
    j = json.loads(open(path).read().strip())
    prog = json.loads(AESGCM(key()).decrypt(base64.b64decode(j['n']), base64.b64decode(j['c']), None))
    print(json.dumps(bd_checks(prog), ensure_ascii=False, indent=1))


def shopping(prog):
    """Her in-app shopping list (DONE['shop'] add/got/undo/del events): items still to buy."""
    ev = sorted((v for v in prog.get('DONE', {}).get('shop', {}).values() if isinstance(v, dict) and v.get('k') == 'shop'), key=lambda v: v.get('t', 0))
    items = {}
    for e in ev:
        if e.get('a') == 'add':
            items[e.get('id')] = {'text': e.get('text', ''), 'got': False, 'del': False}
        elif e.get('id') in items:
            it = items[e['id']]
            if e.get('a') == 'got': it['got'] = True
            if e.get('a') == 'undo': it['got'] = False
            if e.get('a') == 'del': it['del'] = True
    return [it['text'] for it in items.values() if not it['got'] and not it['del']]


def phone_tz(prog):
    """Her phone's time zone the last time she opened the app (IANA name), or ''."""
    ev = [v for day in prog.get('DONE', {}).values() for k, v in day.items() if k.startswith('f_') and isinstance(v, dict) and v.get('k') == 'tz']
    return max(ev, key=lambda v: v.get('t', 0)).get('tz', '') if ev else ''


def last_focus(day):
    """What she did with that day's one thing: done / later (with reminder time) / undo / not touched."""
    ev = [v for k, v in day.items() if k.startswith('f_') and isinstance(v, dict) and v.get('k') == 'focus']
    if not ev:
        return 'not checked off'
    e = max(ev, key=lambda v: v.get('t', 0))
    return {'done': 'done', 'later': f"finish later (reminder {e.get('at', '')})", 'undo': 'unchecked'}.get(e.get('s'), '?')


def cmd_birthdays(path):
    """Store her phone's Birthdays calendar (lines 'YYYY-MM-DD|Name's 39th Birthday') as month-day + name + birth year."""
    out = []
    for line in open(path, encoding='utf-8'):
        if '|' not in line:
            continue
        d, title = line.strip().split('|', 1)
        m = re.match(r"^(.*?)[\u2019']s?(?: (\d+)(?:st|nd|rd|th))? Birthday$", title)
        name, age = (m.group(1), m.group(2)) if m else (title, None)
        out.append({'md': d[5:], 'name': name.strip(), 'born': int(d[:4]) - int(age) if age else None})
    st = load_state()
    st['birthdays'] = out
    save_state(st)
    print(f'Saved {len(out)} birthdays')


def birthdays_near(st, d, days=3):
    base = datetime.date.fromisoformat(d)
    hits = []
    for b in st.get('birthdays', []):
        for k in range(days + 1):
            day = base + datetime.timedelta(days=k)
            if day.strftime('%m-%d') == b['md']:
                age = f" (turns {day.year - b['born']})" if b.get('born') else ''
                hits.append(('today' if k == 0 else day.strftime('%a %b ') + str(day.day)) + f": {b['name']}{age}")
    return hits


def cmd_check():
    for f in ['state.enc'] + ['briefs/' + x for x in sorted(os.listdir(os.path.join(DATA, 'briefs')))]:
        dec(os.path.join(DATA, f))
    print('All files decrypt.')


REPLIES = os.path.join(DATA, 'replies.enc')


def load_replies():
    r = dec(REPLIES) if os.path.exists(REPLIES) else {}
    r.setdefault('items', {})
    return r


def cmd_asks(path):
    """List what she typed under Needs you items (and Send-it taps) that hasn't been handled yet."""
    j = json.loads(open(path).read().strip())
    prog = json.loads(AESGCM(key()).decrypt(base64.b64decode(j['n']), base64.b64decode(j['c']), None))
    items = load_replies()['items']
    todo = []
    for d, day in sorted(prog.get('DONE', {}).items())[-3:]:
        for k, v in day.items():
            if not (k.startswith('f_') and isinstance(v, dict)):
                continue
            if v.get('k') == 'ask' and v.get('id') and items.get(v['id'], {}).get('status') in (None, 'waiting', 'working'):
                todo.append({'type': 'ask', 'date': d, **{x: v.get(x) for x in ('id', 'key', 'text', 'from', 'subject', 'url', 'account')}})
            if v.get('k') == 'send' and v.get('ask'):
                r = items.get(v['ask'], {})
                if r.get('status') == 'draft_ready':
                    todo.append({'type': 'send', 'date': d, 'id': v['ask'], 'draft': r.get('draft'), 'draft_id': r.get('draft_id')})
    print(json.dumps(todo, ensure_ascii=False, indent=1))


PHRASEBOOK = os.path.join(DATA, 'phrasebook.enc')


def save_phrasebook(d, jp):
    """Keep every day's Japanese (Say it today, what you'll hear back, practice situations) forever in data/phrasebook.enc."""
    if not jp or not (jp.get('phrase') or jp.get('scenarios') or jp.get('vocab')):
        return
    pb = dec(PHRASEBOOK) if os.path.exists(PHRASEBOOK) else {'days': {}}
    pb['days'][d] = {k: jp[k] for k in ('phrase', 'hear', 'tip', 'scenarios') if jp.get(k)}
    # Useful words & phrases: one growing list, grouped by title; new items are added, nothing is dropped.
    voc = pb.setdefault('vocab', [])
    for g in jp.get('vocab') or []:
        cur = next((x for x in voc if x['title'] == g['title']), None)
        if not cur:
            cur = {'title': g['title'], 'items': []}
            voc.append(cur)
        have = {i['jp'] for i in cur['items']}
        cur['items'] += [i for i in g.get('items', []) if i['jp'] not in have]
    enc(pb, PHRASEBOOK)


def cmd_phrasebook_backfill():
    """Rebuild data/phrasebook.enc from every published brief."""
    for f in sorted(os.listdir(os.path.join(DATA, 'briefs'))):
        if f.endswith('.enc'):
            b = dec(os.path.join(DATA, 'briefs', f))
            save_phrasebook(f[:-4], b.get('japan'))
    print(json.dumps({d: list(v) for d, v in dec(PHRASEBOOK)['days'].items()}))


def cmd_reply(path):
    """Merge reply entries [{id, date, status, text, draft{to,subject,body}, draft_id}] into data/replies.enc (keeps 14 days)."""
    new = json.load(open(path))
    r = load_replies()
    for e in new if isinstance(new, list) else [new]:
        cur = r['items'].get(e['id'], {})
        cur.update(e)
        cur['updated'] = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat() + 'Z'
        r['items'][e['id']] = cur
    cutoff = (datetime.date.today() - datetime.timedelta(days=14)).isoformat()
    r['items'] = {k: v for k, v in r['items'].items() if v.get('date', '9') >= cutoff}
    enc(r, REPLIES)
    print(f"Saved {len(new) if isinstance(new, list) else 1} repl(ies); {len(r['items'])} kept")


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    {'state': lambda: cmd_state(), 'check': lambda: cmd_check(),
     'brief': lambda: cmd_brief(a[1]), 'recs': lambda: cmd_recs(a[1]),
     'progress': lambda: cmd_progress(a[1]), 'asks': lambda: cmd_asks(a[1]), 'bdchecks': lambda: cmd_bdchecks(a[1]), 'reply': lambda: cmd_reply(a[1]), 'birthdays': lambda: cmd_birthdays(a[1]), 'phrasebook': lambda: cmd_phrasebook_backfill(),
     'prompt': lambda: cmd_prompt(), 'prompt-set': lambda: cmd_prompt(a[1]),
     'pings': lambda: cmd_pings(a[1], a[2:]),
     'backlog': lambda: cmd_backlog(a[1], a[2]), 'catchup': lambda: cmd_catchup(a[1], a[2], a[3].split(',') if len(a) > 3 else None)}[a[0]]()
