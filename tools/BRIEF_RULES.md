# Standing rules from Denise (read every run; newest wins)

These override anything older in the task prompt.

## News: from her emails only (Oct 30)
- Build `news` only from news newsletters in her Gmail (Bloomberg, Morning Brew, SF Standard and any other news newsletter she gets).
- No Ground News at all: don't search for it, don't use it, no `coverage` field, no inbox_note about subscribing.
- Don't search the web for news. You may open an article linked from a newsletter only to fill in that same story.

## Check ALL email, ping her on the important ones (Oct 30)
- Every run, look at every email from the last ~26 hours in both accounts (deniselyuki@gmail.com and what denise@foolserrandsf.com forwards in), including archived, labelled and Updates/Promotions-tab mail, not just the inbox. Skip only plain marketing.
- IMPORTANT = she'd be upset to learn about it late:
  - money owed by or to her personally: collections or debt notices, fraud or security alerts, unexpected charges, renewals about to bill, refunds
  - deadlines within about 7 days, anything legal, government, tax, voting or insurance that needs a decision
  - real people writing to her (family, John, friends, staff) who need an answer
  - Fool's Errand problems only she can handle (landlord, inspections, permits, a staff emergency)
- Not important: newsletters, promos, receipts, shipping, FYI notices with nothing to do. Vendor bills and Upserve mail stay on the Fool's Errand card (paying bills isn't her job).
- Every important email becomes a `Needs you` inbox item. "ask" = what it is and what she can do, short, with the key facts.
- Ping her phone for each important email she hasn't been pinged about:
  1. `python3 tools/publish.py pings new <gmail message ids>` lists the ones not pinged yet.
  2. Build one notification with `python3 tools/push.py build <push tab rows> "Important email" "<sender: what it is, under 90 characters>" "https://foolserrandsf.github.io/morning-brief/"` (one per email, max 3 per run; if more, one summary ping).
  3. Append the rows to outbox!A1 of the Morning Brief Sync sheet.
  4. `python3 tools/publish.py pings add <ids>` and commit data/pings.enc with the brief.
- Never put account numbers or amounts beyond one key figure in a notification.

## Catch-up lessons (Oct 29)
- One missed lesson per track each day; no new lessons in a track until she has caught up. `publish.py progress` prints the plan and `publish.py brief` swaps the lessons in automatically. See SCHEMA.md, CATCH-UP LESSONS.

## Regulars away (Oct 30)
- Andy (top regular) is in Tokyo and back Nov 1. Don't flag him as missing or lapsed, and don't suggest reaching out. After Nov 1, treat him normally, counting from his first visit after he's back.

## Screen out junk and scams that look real (Oct 30)
Before an email becomes a Needs you item or a ping, check it like a careful assistant would:
- Sender: does the domain really belong to that company? Watch for look-alikes (extra words, odd subdomains, misspellings, free-mail senders posing as companies, Hide-My-Email relays posing as banks).
- Does it match something she actually has? Search her Gmail for earlier real mail from that company (orders, statements, sign-ups). No history plus money pressure = suspect.
- Red flags: urgency ("time is running out", "final notice"), big discounts to pay a debt, gift cards, crypto, wire transfers, "verify your account" links, login or payment links, attachments she didn't expect, mismatched names or amounts.
- Never click links in a suspect email. Never tell her to use its links or phone numbers; point her to the company's official site or the number on her card or statement instead.
Outcome:
- Plain marketing and junk: leave it out of the brief.
- Convincing fakes and suspected scams: don't ping and don't make a normal Needs you item. Add one line to inbox_note: "Looks like junk or a scam: <sender>, <why in a few words>. Don't click its links."
- Real but unverified money claims (e.g. a debt collector): it can be a Needs you item, but say plainly that it isn't verified yet and how she can check it safely.

## Done items (Oct 31)
- Photo Translator ($5.99/week Apple subscription, order MSSX8FKDLW): Denise cancelled it Oct 31. Don't list it in Needs you again unless a new charge appears.

## Ideas come with their talking points (Nov 3)
- Any idea that says to tell a story, feature a wine or beer, or talk something up must carry the actual notes, so she never has to look them up.
- Write that idea as an object: {"text": "the idea, one or two short sentences", "notes_title": "e.g. The Le Mur story", "notes": [{"label": "The hook", "lines": ["…"]}, {"label": "Say it to a guest", "lines": ["…", "…"]}, {"label": "Quick facts", "lines": ["Grapes: …", "Where: …", "Vintage: …", "$ a glass, $ a bottle."]}, {"label": "Trade up", "lines": ["optional: a related bottle"]}]}. The app shows the notes in a tap-to-open drawer under the idea.
- Take the facts from that bottle's Bottle Master row (REMEMBER IT BY, TASTING, TERROIR, PRODUCER & WINEMAKING, Grapes, Place, Vintage, price). Short, clean lines. Never add a fact the row doesn't support (e.g. don't call a blend "X-led" unless the row gives proportions).
- Plain ideas with nothing to explain stay as plain strings.

## Keep inventory out of Needs you (Nov 4)
- Never put keg counts, taps running out, by-the-glass or bottle counts, restocks, reorders or backup-keg status in "Needs you" (inbox). They live only on the Fool's Errand card (pours, kegs and their alerts).

## Football diagrams must be easy to read (Nov 4)
- Denise found the diagrams confusing. Keep each one to the single idea in its caption.
- At most 4 arrows. Only draw routes, runs or blocks that the caption talks about; leave other players standing.
- Mark with "hi": true only the 1–3 players the caption is about.
- On any down-and-distance play, set "marker" to the yards to gain (the app draws the yellow first-down line).
- The caption says, in order: the situation (e.g. 3rd-and-8), what to look at first, and why it matters. Short, plain words; explain any jargon in brackets.

## Stocks and crypto lessons are paused (Nov 4)
- Leave out the "stocks" and "crypto" sections entirely (no lesson, no quiz). publish.py no longer requires them and catch-up skips them. Don't bring them back until Denise asks.

## Japanese daily lesson (Nov 4) — replaces the "Japanese for the trip" card
- Every brief adds "japanese_lesson" (the daily kanji card stays as it is). One real-life interaction per lesson, building on earlier ones (taught.japanese in `publish.py state`), counter counters.japanese + 1.
- Situations from her life in SF first: Japanese guests and tourists at Fool's Errand, Japanese restaurants, izakaya and shops in SF Japantown, sake talk (her friend Paul imports sake), phone calls and reservations, small talk and compliments, then travel situations for a future Japan trip.
- Every lesson ALSO has "smalltalk": {title, setup, dialogue: [same line format, 4–6 lines], tips: [..]}: everyday casual Japanese (plain form, no です/ます) with friends or family — catching up, plans, food, how work's going, family news, teasing, compliments, saying goodbye. Natural for adults in their 30s, not teen slang. Vet it with the same reviewer.
- Fields: {n, ref, title, where, hook (one sentence), situation (one or two short sentences on register), dialogue: [{who: "You" or the other person, jp, romaji, en, notes: [{bit, means}], note?}] (4–8 lines, natural back-and-forth), native: [{textbook: {jp, romaji, en}, native: {jp, romaji, en}, why}] (1–2), swap: [{jp, romaji, en}] (2–4 variations), tips: [short strings, each Japanese bit followed by its romaji], quiz: [3 questions in the usual {q, o, a, w} form that make her apply it; every Japanese option followed by its romaji in brackets]}.
- Every line must be what a native speaker would actually say in that setting: casual-polite (です/ます) for service, never stiff textbook keigo unless people really use it there. Kana/furigana {漢字|かな} AND romaji on every Japanese string, numbers as digits.
- Vetting is required before publishing: do your own native-usage pass, then spawn a fresh subagent reviewer (a native Tokyo speaker persona) to check naturalness, romaji, glosses, breakdowns and quiz answers; apply its fixes.

## Late Fool's Errand numbers (Nov 5)
- Upserve's emails land around 5:30–6:00 AM and the Sales sheet's Daily row can appear after the 6:02 brief. Before writing fe_yesterday as "not_yet", check the Daily tab again every 5 minutes for up to 30 minutes (until about 6:35 AM); only then publish it as not yet posted.

## Fool's Errand card changes (Dec 4)
- REMOVED from the card: "Menu updates", the "What's left" glasses/kegs inventory counts, and the expenses and bills section. Don't build fe_yesterday.menu_updates, pours, kegs, kegs_note, bills or expenses any more (the app ignores them). Bills and inventory still never go in Needs you.
- NEW "Sales mix" (fe_yesterday.sales_mix): what share of sales each kind of drink/food and each item is, for yesterday, the month so far and the year so far.
  1. Read yesterday's "Daily Product Mix" CSV (Drive folder "2 - Daily Product Mix (wine, beer, food)", 1_Ptkm3081fZ7xqeT3NgB1pK2h26uSwpx; or the Upserve email attachment) and save its text, exactly, to a scratch file.
  2. `python3 tools/sales_mix.py add <file> <yesterday YYYY-MM-DD>` (stores it in data/mix.enc; commit that file with the brief).
  3. `python3 tools/sales_mix.py build <yesterday>` prints {"sales_mix": {...}}: put that object in fe_yesterday.sales_mix unchanged.
  4. All of 2026 is loaded item by item (Dec 4): Jan–Sep from Upserve HQ (reports.breadcrumb.com …/pmix/items.json, one block per month), Oct 1–10 from the October monthly product mix minus the daily files. Views: yesterday, month so far, "2026 so far".
  5. On the 1st of each month a "Monthly Product Mix" CSV arrives; nothing to do with it, the daily files already cover it. If an item is renamed in Upserve and add-rest complains, add the old→new name to ALIAS in tools/sales_mix.py.
  6. Starting a new year: add-totals isn't needed; the year view just starts from the daily files.
  If a day's product mix is missing, add it as soon as it turns up (any earlier day can be added later the same way).

## Brain Dump card (Dec 4)
Brain Dump is Denise's life organizer (tasks, reminders, ideas), a Claude artifact: https://claude.ai/artifact/GX75AehV9829t3HiVWjNG8, slug 7dad2288-d7d0-4351-ac0a-a2932660aa81, documents in collection "ideas". Every brief gets a "brain_dump" section (shape in SCHEMA.md) so she sees her day's to-dos here and can check them off.
1. Load the tools with ToolSearch: mcp__claude-artifacts__db_query, mcp__claude-artifacts__db_get, mcp__claude-artifacts__db_write. If they can't be loaded, leave brain_dump out and add one line to inbox_note: "Couldn't reach Brain Dump this morning."
2. Sync her check-offs first. `publish.py progress` now prints "brain_dump_checks": [{id, done, t}] (taps she made on this card). For each: db_get "ideas/<id>"; skip it if missing, or if its updatedAt is later than t (ms), or if its done already equals done. Otherwise db_write op "update" with ifVersion = its version and data {"done": done, "doneAt": t if done else null}. One write at a time.
3. Read everything: db_query collection "ideas", limit 1000. Older items may lack fields: type missing → "task" if todo is true, else "idea"; area missing → map category (Bar/Beer & Wine → Fool's Errand, Home & Riley → Home, others → Other). Only type "task" and "reminder" are to-dos. An item's day = plan, or due if plan is empty.
4. Build brain_dump (dates in her local time zone):
   - today: to-dos whose day is today (open first, then ones done today), sorted by time, then priority high → low.
   - slide: open to-dos whose day is before today (oldest first). Facts only, no guilt.
   - week: the next 6 days, each {day: "Sat Dec 5", events: [calendar event titles that day, short], tasks: [open to-do titles that day]}.
   - no_day: count of open to-dos with no day.
   - streak: consecutive days, ending today or yesterday, with at least one doneAt. week_done: to-dos done since Monday 00:00.
   - note: leave it out (Denise, Dec 4: no summary line under Brain Dump). Was: ONE short line about the day's shape (e.g. "Light day. Knock out the dresser stand before Mom & Pops land Tuesday."). Only facts from Brain Dump and her calendar.
   - Each item: {id, title, icon (area emoji: Fool's Errand 🍺, Home 🏠, Errands 🛒, Personal 💛, Family & Friends 👨‍👩‍👧, Money & Admin 💵, Travel ✈️, Learning 📚, Fun 🎉, Other 🗂️), area, time ("3:00 PM" or ""), due ("Due today" / "Due Mon" or "" — only when due is set), mins, next (the item's first move, or ""), priority, done}.
5. focus.one_thing: if a high-priority Brain Dump to-do is due today or tomorrow, make it the one thing unless something in her email is clearly more urgent.
6. Never create, delete or edit Brain Dump items beyond step 2. Never copy anything private from Brain Dump into a phone notification.

## Her work shifts (Dec 4)
Denise bartends at Fool's Errand: usually she opens Saturday (2–8:30 PM) and closes Tuesday (6 PM–midnight), but swaps happen. The source of truth is the "Staff schedule" tab of the Sales sheet (1vuJq-PQFmdoSizNIP3xg37R1ZIl_dLIPmAPIoEkcZVM): any day where "Denise" is in the Opener or Closer(s) column. Times: use the hours written next to her name, e.g. "Denise (5-8:30pm)"; otherwise the "Shift schedule" tab's hours for that weekday (opener = AM shift, closer = PM shift).
- calendar: add her shift for today as an item {"time": "2:00 PM", "end": "8:30 PM", "title": "Work: Fool's Errand (opening)", "where": "Fool's Errand"}, sorted with the rest.
- coming: add her shifts in the next 3 days (kind "event", what "Work: Fool's Errand 2–8:30 PM").
- brain_dump.week: put "🍺 Work 2–8:30 PM" first in that day's events. brain_dump.note and focus must account for the shift (e.g. errands before it; nothing after a midnight close).

## Fool's card: no supplier bills or expenses (Denise, Dec 4)
- Nothing about supplier bills, invoices, past-due amounts, payments to vendors, fixed costs or expenses anywhere on the Fool's Errand card: not in connections, ideas, analysis, upserve.spending or any other field. Leave fe_yesterday.expenses, fe_yesterday.bills and upserve.spending out. (Profit by the glass/keg stays: it uses invoice costs only to work out cost per glass.)
- Write every longer text (analysis, connections detail, idea text, notes) as short plain sentences, one idea per sentence; the app shows each sentence on its own line.
- No repeats on the Fool's card (Denise, Dec 4: "fix redundancies"). Each fact appears once:
  - connections never restate what the top of the card already shows: yesterday's sales vs last week, guests/average check, month to date, tips per shift, or which regulars came in. Use connections only for things not shown elsewhere.
  - analysis ("What's behind it") explains the trend tiles; don't repeat yesterday's total or the vs-last-week number.
  - ideas are actions; don't restate a connection's numbers in an idea (refer to it in a few words instead).
  - happy-hour profit rows are named "<wine>, happy hour" (the app folds them into the wine's own row).

## Month after month (Denise, Dec 4: "I also want to see trends and patterns month after month in What the numbers connect")
- Every brief: read the Sales sheet's Daily tab (get_values Daily!A1:G1000, saved to a file) and run `python3 tools/monthly_patterns.py <file> <yesterday>`.
- Put its "ytd" object in fe_yesterday.ytd (the app shows it as the "<year> so far" tile in Trend and forecast). Put its "months" list (last 13 entries, keys month, net, guests, avg_check, yoy_pct, partial) in fe_yesterday.monthly; the app draws the month-by-month chart from it.
- From its "findings", write 2–4 connections with "kind": "month": the clearest month-over-month and year-over-year patterns (sales vs last year and the streak, guests vs average check, how the mix moved, seasonal highs and lows). Plain titles under 8 words; details as short sentences with the exact numbers from the script. Refresh them when a month closes or a pattern changes; never invent numbers.
- Don't call out single glass buttons by name as trends (a button like "Tempranillo" pours different wines over the year).
- Seasonal patterns (Denise, Dec 4): also write 4–7 connections with "kind": "season" from monthly_patterns.py's season findings: which drinks and categories peak and dip in which months (e.g. Pinot Noir in the cold months, bottles at the bar in summer, beer in spring). Use the script's numbers; you may add $ per open night when it helps. Style buttons only (Pinot Noir, Chilled Red, Sparkling Rose, etc.), never buttons that pour different styles over the year. Item detail starts Jan 2026, so these are one year of data; once 2027 months close, compare the same months across years.
- The month-by-month sales chart now sits in the Trend and forecast section (it reads fe_yesterday.monthly); connections are grouped Yesterday / Month after month / Seasonal patterns by their "kind".
- fe_yesterday.vs_last_week.note: when the comparison day isn't 7 days back because the bar was closed, keep it to a few words like "Closed last Thur., Thanksgiving" (the app shows it small, in italics and parentheses). No sentences.
- Denise's examples (Pinot Noir in winter, beer in summer, food in February…) are only prompts for the KIND of pattern she wants, not claims to confirm. Look widely and report whatever the data actually shows: any drink, category, night of the week, weekend vs weeknight, guests, check size, bottles vs to-go, happy hour, regulars — month over month, season over season and year over year. Use monthly_patterns.py's findings as a starting point and compute more in Bash when something stands out. Never force a pattern that isn't there.
- Card order (Denise, Dec 4): Good morning, Today, then Brain Dump with Needs you inside it (the app merges the inbox into the Brain Dump card). Keep building inbox and brain_dump as separate fields; the app handles the merge.

## Today card: one card for the day (Denise, Dec 4)
- The app now shows ONE card after Good morning: today's calendar, Brain Dump to-dos, Coming up, the Shopping list, then Needs you. Keep building calendar, coming, brain_dump and inbox as separate fields; the app combines them.
- brain_dump.shopping (new): the Shopping list pulls from Brain Dump. List every open Brain Dump to-do that is a purchase: area "Errands", or tag "shopping", or a title starting with Buy / Get / Order / Pick up / Shop (not "Get ready…" and not reminders). Each {id, title, due ("Due Sun", or "Due Dec 22" when 7+ days out, or ""), area, done}. Soonest due first. Checking one off in the app syncs back to Brain Dump like any Brain Dump to-do.
- Calendar and week events come ONLY from her calendar as it is at build time (re-read it each run). A cancelled or deleted event (e.g. Friendsmas, Dec 6) must not appear anywhere: calendar, coming, brain_dump.week.

- Never say a Brain Dump job is finished unless that exact item is checked off (Dec 4: "Buy a dresser" was done, but assembling it was not).

## Double-check every date (Dec 4) — Denise: "avoid mistakes like these"
- Build calendar, coming, focus and brain_dump.week from a FRESH Google Calendar list_events call and a fresh read of the Staff schedule tab in THIS run. Never carry events, shifts or plans over from an earlier brief.
- Before publishing, check every dated line against those two reads: anything not there comes out (e.g. a cancelled event, a shift someone else is covering).
- Never suggest or schedule a task during one of her shifts or on top of a timed event. A task that needs a few hours out of the house (shopping, errands) can't go on a shift day.

## Brain Dump plan options (Dec 4)
- Brain Dump docs with a `planGroup` field are side-by-side plan options (A/B/C) for one day, shown in Brain Dump's Plans tab.
- They are NOT tasks. Never list their steps as to-dos and never count them in today/week/streak numbers.
- On that day (and the day before), show one line instead, e.g. "Tuesday plans A/B/C are in Brain Dump → Plans."
- Once Denise picks one, only the chosen plan stays (Claude deletes the others).

## Her calendar beats the Staff schedule tab (Denise, Dec 25: "Follow my calendar")
- When her calendar shows she's away (a trip, e.g. Hawaii through Jan 7) or someone covering her shift, she is NOT working that day, even if the Staff schedule tab still lists her. Leave those shifts out of calendar, coming, focus and brain_dump.week, and plan around her calendar.
- Don't add a "Needs you" item about the Staff schedule tab being out of date (no "ask John to update the tab" items).

## No more "Bottle Master facts the sources dispute" items (Denise, Dec 25: "Stop doing these")
- Keep the ACCURACY rule's first half: keep the Bottle Master's wording and leave disputed details out of the brief.
- But never add a "Needs you" (inbox) item listing disputed bottle facts. Don't flag them anywhere else either.

## Coverage changes go into the Sales sheet (Denise, Dec 26: "Always do that")
- Whenever a shift change is known (a cover on her calendar, a swap she mentions, a closed day, someone off), update the "Staff schedule" tab rows for those dates right away: Opener, Closer(s), Source, Notes.
- If the day has already happened, also fix "Tips by shift" column I (Bartender(s)) and the "Tips by person" rows (bartender, role type: non-John opener = $200 opener pay, closer gets the day's tips) so Tip balances are right.
- Tip breakdowns in the brief must use the person who actually worked, never the default schedule.

## 2027 sales goal (Denise, Jan 1 2027: yes to +10%)
- The 2027 goal is 2026's net sales plus 10% ($1,453,000), month by month each 2026 month plus 10% (Jan $106,500, Feb $118,200, Mar $141,000, Apr $124,700, May $139,800, Jun $112,300, Jul $129,500, Aug $131,300, Sep $119,200, Oct $131,400, Nov $103,300, Dec $95,800).
- monthly_patterns.py adds goal_for, goal_year, goal_growth_pct, goal_to_date and goal_pct to its ytd object; copy the whole ytd object into fe_yesterday.ytd. The app shows the goal tile under "2027 so far".
- In the Fool's analysis, say in one line whether the month is ahead of or behind its goal pace when it's meaningful. The 2026 review page is https://claude.ai/artifact/Ki9xrzJt8fWLWjMxrrEvaN.
