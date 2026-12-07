# 05. Bank export → spending dashboard

- Target length: 40 s
- Status: planned. Use fake data or blur every amount and merchant you don't want public. Fill every [BRACKET].

## HOOK [0:00-0:02]
SCREEN: Dashboard with a big monthly spending number. Already on screen at frame 1.
VO: My dashboard said I spent [WRONG TOTAL] last month. [Only if true:] That's wrong.
CAPTIONS:
- "You spent [WRONG TOTAL]."
- [Only if true:] That's wrong.

## BEAT 1 [0:02-0:09]
SCREEN: Bank site → download CSV (blur account). Claude Code, type prompt, hold 1 s.
VO: I downloaded my bank's CSV and asked Claude Code for spending by category, by month.
CAPTIONS:
- Bank CSV in.
- Spending by category, by month.

## BEAT 2 [0:09-0:17]
SCREEN: Claude builds a local web page. Open it: category bars, month picker.
VO: [What really happened on the first build.]
CAPTIONS:
- [First build, under 8 words]
- [What it showed, under 8 words]

## BEAT 3 [0:17-0:29]
SCREEN: Click the biggest category. Show the rows inside it: transfers between your own accounts (blur numbers).
VO: Then I looked inside. [What you found, e.g. "Moving money to my savings counted as spending."]
CAPTIONS:
- Then I looked inside.
- [What was wrong, under 8 words]

## BEAT 4 [0:29-0:36]
SCREEN: Prompt the fix. Reload. Number drops to [REAL TOTAL].
VO: I told it [the fix]. Real number: [REAL TOTAL].
CAPTIONS:
- [Fix, under 8 words]
- Real number: [REAL TOTAL]

## ENDING [0:36-0:40]
SCREEN: Scroll the fixed dashboard.
VO: What category do you think wins for most people?
CAPTIONS:
- Guess my biggest category.
