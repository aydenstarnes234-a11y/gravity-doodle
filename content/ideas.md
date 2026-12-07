# Video ideas: building things with Claude Code (non-programmer)

Format: 30–45 s, vertical 9:16, real screen recording of the build every time.

## Honesty rules (read before filming)

- Every **On-screen result** below is a *target*, not something that has happened yet. Film the build first; the video shows only what you actually got.
- Every **Failure / surprise** is a *likely* one, based on how these builds usually go. If a different thing breaks, film that instead and rewrite the beat. If nothing breaks, show the closest real surprise (a wrong guess, a slow step, an ugly first version), never a staged one.
- Status column: `planned` → `built` → `filmed` → `posted`. Don't write a script's final numbers until the status is `built`.

## Index

| # | Build | Status |
|---|-------|--------|
| 01 | Gravity Doodle: drawings that fall with real physics | built (in this repo); confirm details before filming |
| 02 | CSV sales data → weekly report | planned |
| 03 | Receipt photos → expense spreadsheet | planned |
| 04 | Photo renamer that sorts by date taken | planned |
| 05 | Bank export → spending dashboard | planned |
| 06 | "What's in my fridge" → meal plan + grocery list | planned |
| 07 | Browser extension that hides YouTube Shorts | planned |
| 08 | Habit tracker that runs in a browser tab | planned |
| 09 | Invoice PDF generator | planned |
| 10 | One-page website for a friend's business | planned |
| 11 | Price-drop checker for one product | planned |
| 12 | Group trip cost splitter | planned |
| 13 | Contact list de-duplicator | planned |
| 14 | Focus timer with sounds | planned |
| 15 | Workout log → progress chart | planned |
| 16 | Saved links → weekly reading list | planned |
| 17 | Flashcard quiz from my notes | planned |
| 18 | Plant-watering reminders in my calendar | planned |
| 19 | Voice memos → to-do list | planned |
| 20 | A tiny game for a kid in my family | planned |

---

## 01. I built a doodle app where my drawings fall with real physics
- **Hook:** Scribble a shape, let go, and it drops and bounces off the bottom of the screen.
- **On-screen result:** `index.html` in this repo. Draw, shapes fall and collide, "flip gravity" sends everything to the ceiling.
- **Failure / surprise (check on camera):** Reading the code suggests two things to test. (a) A self-crossing scribble may silently turn into a plain ball, because the app falls back to a circle when it can't build the shape. (b) A "cup" shape may not hold balls, because the physics library can treat a hollow shape as filled. Film whichever one actually happens.

## 02. I built a tool that turns CSV sales data into a weekly report
- **Hook:** A messy spreadsheet export on the left, a clean one-page report with a chart on the right.
- **On-screen result:** One command turns `sales.csv` into a report with weekly total, top 5 products, and a week-over-week chart.
- **Failure / surprise (likely):** Totals come out wrong because prices are stored as text like `"$1,204.50"` or dates mix formats (03/04 vs 04/03). Show the wrong number, then the fix.

## 03. I built a tool that turns receipt photos into an expense spreadsheet
- **Hook:** A pile of crumpled receipt photos becomes a filled-in spreadsheet.
- **On-screen result:** A folder of photos → spreadsheet with date, store, total, category.
- **Failure / surprise (likely):** One total is read wrong (a faded digit, or the tip line read as the total). Show the bad row next to the photo.

## 04. I built a script that renames 500 vacation photos by the date they were taken
- **Hook:** Scroll through `IMG_4821.jpg, IMG_4822.jpg…`, cut to `2025-07-14_beach_001.jpg`.
- **On-screen result:** The folder before and after, sorted by actual date.
- **Failure / surprise (likely):** Screenshots and messaging-app photos have no "date taken", so they all land on the same date or get skipped. Show the pile of leftovers.

## 05. I built a spending dashboard from my bank's CSV export
- **Hook:** A chart saying I spent way more than I thought, then the reason that number is wrong.
- **On-screen result:** Spending by category per month in a local web page. Use fake or blurred data on camera.
- **Failure / surprise (likely):** Transfers between my own accounts are counted as "spending", so the first total is inflated.

## 06. I built an app that turns what's in my fridge into a 5-day meal plan
- **Hook:** Photo or list of fridge contents, cut to a meal plan and grocery list.
- **On-screen result:** Typed list in, meal plan + shopping list out.
- **Failure / surprise (likely):** Odd quantities ("0.33 eggs") or a recipe that needs something I don't have.

## 07. I built a browser extension that hides YouTube Shorts
- **Hook:** YouTube homepage full of Shorts, click, they're gone.
- **On-screen result:** The extension loaded in Chrome, Shorts shelf hidden.
- **Failure / surprise (likely):** Works on first load but Shorts come back after clicking around, because YouTube changes pages without reloading.

## 08. I built a habit tracker that lives in a browser tab
- **Hook:** A grid of green checkmarks building a streak.
- **On-screen result:** Single HTML file, tap to check off habits, streak counter.
- **Failure / surprise (likely):** Open it in another browser or private window and all the data is gone (it's stored per browser).

## 09. I built an invoice generator so I stop editing a Word template
- **Hook:** Fill 5 fields, get a clean PDF invoice.
- **On-screen result:** Form → PDF with invoice number, line items, total.
- **Failure / surprise (likely):** A long client name or many line items overflow the page.

## 10. I built a website for my friend's business in one sitting
- **Hook:** Their current page (or no page) vs. the new one.
- **On-screen result:** One-page site with hours, menu/services, map link. Get the friend's OK before showing it.
- **Failure / surprise (likely):** Looks right on the laptop, broken on a phone. Show both.

## 11. I built a checker that tells me when one product's price drops
- **Hook:** A notification "price dropped to $X" (only if it really fires).
- **On-screen result:** Script reads the price and logs it, alerts below a target.
- **Failure / surprise (likely):** The store blocks the request or the price loads by JavaScript, so the first version finds nothing.

## 12. I built a trip cost splitter so nobody argues about Venmo
- **Hook:** Messy list of who paid what → "Sam owes Alex $42.10".
- **On-screen result:** Enter expenses, get the fewest payments to settle up.
- **Failure / surprise (likely):** Rounding leaves a cent or two unaccounted for.

## 13. I built a tool that cleans duplicate contacts out of a spreadsheet
- **Hook:** 1,200 rows → fewer rows, with the duplicates shown.
- **On-screen result:** Cleaned CSV plus a list of what was merged.
- **Failure / surprise (likely):** Fuzzy matching merges two different people with similar names. Show it and the fix (ask before merging).

## 14. I built a focus timer that plays sounds between sessions
- **Hook:** Timer hits zero, sound plays, break starts.
- **On-screen result:** 25/5 timer in a browser tab with a session count.
- **Failure / surprise (likely):** The browser blocks the sound until you click the page once.

## 15. I built a workout log that charts my progress
- **Hook:** A line going up over 8 weeks (use your real log).
- **On-screen result:** Paste or type workouts, chart per exercise.
- **Failure / surprise (likely):** lbs and kg mixed in the data make the line jump.

## 16. I built a tool that turns my saved links into a weekly reading list
- **Hook:** 40 open tabs → one tidy list with one-line summaries.
- **On-screen result:** List of URLs in, Markdown reading list out.
- **Failure / surprise (likely):** Paywalled or login pages come back empty or summarized from the cookie banner.

## 17. I built a flashcard quiz from my own notes
- **Hook:** My messy notes → a quiz that grades me.
- **On-screen result:** Notes file → flashcards → quiz page with score.
- **Failure / surprise (likely):** At least one generated card has a wrong or ambiguous answer. Show catching it.

## 18. I built a plant-watering schedule that shows up in my calendar
- **Hook:** Calendar fills with "water the fern" reminders.
- **On-screen result:** List of plants + intervals → `.ics` file imported into calendar.
- **Failure / surprise (likely):** Reminders land at 3 a.m. or on the wrong day because of time zones.

## 19. I built a tool that turns my voice memos into a to-do list
- **Hook:** Rambling voice memo plays, a checklist appears.
- **On-screen result:** Audio file → transcript → to-do list.
- **Failure / surprise (likely):** Names or brand words transcribed wrong.

## 20. I built a tiny game for my [niece/nephew/kid]
- **Hook:** Kid's hands on the screen playing it (or just the game, if you don't film the kid).
- **On-screen result:** Simple browser game (catch falling things, typing game, etc.).
- **Failure / surprise (likely):** First version is way too hard or too easy. Show the tuning.
