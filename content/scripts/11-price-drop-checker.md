# 11. A checker that tells me when a price drops

- Target length: 40 s
- Status: planned. Only show a "price dropped" alert if one really fired. Respect the store's terms; check once a day, not every minute. Fill every [BRACKET].

## HOOK [0:00-0:02]
SCREEN: Product page with a price, plus your script's log of prices by day.
VO: I wanted this [product] under [TARGET PRICE]. So I built something to watch it.
CAPTIONS:
- Want it under [TARGET PRICE].
- So I built a watcher.

## BEAT 1 [0:02-0:09]
SCREEN: Claude Code, paste the product link, type the prompt, hold 1 s.
VO: I gave Claude Code the link and asked it to check the price once a day.
CAPTIONS:
- One link.
- Check the price daily.

## BEAT 2 [0:09-0:20]
SCREEN: First run in the terminal. Show the actual output. Hold 1 s.
VO: First run: [what really happened, e.g. "It found no price at all."] [Why, e.g. "The price loads after the page does."]
CAPTIONS:
- First run: [result]
- [Why, under 8 words]

## BEAT 3 [0:20-0:29]
SCREEN: Paste the problem into Claude Code. Its fix. Re-run: real price printed.
VO: [The fix and whether it worked.]
CAPTIONS:
- [Fix, under 8 words]
- [Result, under 8 words]

## BEAT 4 [0:29-0:36]
SCREEN: Price log after [N] days of daily runs. If it dropped: the alert. If not: the flat line.
VO: [N] days later: [what really happened].
CAPTIONS:
- [N] days later:
- [What happened, under 8 words]

## ENDING [0:36-0:40]
SCREEN: Log + product page side by side.
VO: What would you set a price alert for?
CAPTIONS:
- What would you watch?
