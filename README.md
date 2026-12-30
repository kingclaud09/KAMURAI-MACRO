# Kamurai Capital Sentiment Tracker

US macro events by section, each with the latest number and an Up / Down / Flat arrow.
`engine.py` fetches the data, GitHub runs it for you, GitHub Pages shows it.

## 1. Get your keys (free)

| Key | Link | Used for |
|---|---|---|
| FRED (you have it) | https://fredaccount.stlouisfed.org/apikeys | most events and the indices |
| EIA | https://www.eia.gov/opendata/register.php | crude oil and natural gas |

Treasury auctions and the Forex Factory calendar need no key.
Never type a key into a file in the repo.

## 2. Launch (use a web browser, not the GitHub app)

1. Unzip `kamurai-tracker.zip`.
2. On github.com press **+** then **New repository**. Name it `sentiment-tracker`,
   choose **Public** (free Pages needs it), tick **Add a README file**, create.
3. **Settings > Secrets and variables > Actions > New repository secret**.
   Add `FRED_API_KEY`, then `EIA_API_KEY`.
4. **Settings > Pages > Source: GitHub Actions**.
5. **Add file > Upload files**. Select every file in the unzipped folder. **Commit changes**.
6. **Add file > Create new file**. For the name type exactly `.github/workflows/update.yml`.
   Paste everything from `workflow.txt`. **Commit changes**.
   (If the `.github` folder already uploaded in step 5, skip this.)
7. Open the **Actions** tab and wait for the green tick (a few minutes).
8. Your site: `https://YOUR-USERNAME.github.io/sentiment-tracker/`

It then updates on weekdays after US releases and on Monday before the open.
GitHub can start scheduled runs late. To update now: **Actions > Update tracker > Run workflow**.
The Refresh button on the site reloads the latest run; it does not start a new one.

## 3. Type in actuals

1. Open `manual.csv` in your repo and tap the pencil.
2. Add a line under the last one: `event,date,actual`
3. **Commit changes**. The site updates by itself in a few minutes.

Examples (made-up numbers):

    ism_mfg,2027-01-01,50.0
    fomc_statement,2027-01-27,Hawkish
    guidance,2027-01-15,Raised

- **date** is what the number is *for*: January's ISM is `2027-01-01`. Weekly data: the week-ending date.
- **actual**: no commas inside numbers. `K`, `M`, `%` are fine.
- Tone words: `Hawkish`, `Neutral`, `Dovish`. Guidance: `Raised`, `Unchanged`, `Lowered`.
- Add the last 4 readings the first time (8 for weekly ones) so the arrow has history.
- Each event's page on the site shows the exact line to copy. All codes are on **Add Actuals**.
- A typed line for an automatic event only counts while it is newer than FRED's latest.

### Events you type in

`ism_mfg` `ism_services` `sp_mfg` `sp_services` `chicago_pmi` `cb_confidence` `nahb`
`pending_sales` `mortgage_apps` `challenger` `tic` `api_crude` `fomc_statement`
`fed_presser` `fomc_minutes` `fed_speakers` `earnings_season` `eps` `revenue` `guidance`

## 4. How the arrows work

The arrow is about the number shown, compared with its own recent history.

| Data | Compared with |
|---|---|
| Monthly | average of the previous 3 |
| Weekly | last 4 weeks vs the 4 before |
| Quarterly, auctions, GDPNow, dot plot | the previous reading |
| FOMC rate | direction of the last change |
| Tone and guidance | the word you typed |

Very small differences show **Flat**. Change the limits (`flat=`) in `events.py`.

## If something is wrong

- **Red cross in Actions:** open it and read the "Fetch data" step. Usually a missing or mistyped key.
- **One event says "Fetch failed":** that source did not answer. Run the workflow again.
- **Typed line ignored:** the **Add Actuals** page lists the problem.
- **Updates stopped:** check the Actions tab; GitHub can pause schedules on quiet repos. Press Enable.

## Run on your PC (optional)

Make a file named `.env` with `FRED_API_KEY=...` and `EIA_API_KEY=...`, then:

    pip install -r requirements.txt
    python engine.py
    python -m http.server

Open http://localhost:8000
