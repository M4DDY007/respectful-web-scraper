# Practice Bookshop Scraper

A polite Python scraper for the EdVyro fictional practice bookshop catalogue. It downloads the page with `requests`, sends a clear `User-Agent`, checks `robots.txt` and the HTTP status code before parsing with BeautifulSoup, saves all 30 books to `books.csv`, and prints the average price per category plus the five highest-rated books in stock.

## What it does

1. **Polite fetch:** reads `https://edvyro.in/robots.txt` and checks permission, waits 1 second, sends one GET with a descriptive `User-Agent` and a 15-second timeout, and checks `status_code == 200` before parsing. On a transient timeout/connection error or 5xx it makes **at most one retry** after a 2-second delay — never a tight loop.
2. **Parse all 30 books:** `id`, `title`, `author` (strips the leading `by `), `category`, `price_inr` (integer, rupee sign removed), `rating` (1–5 from the `star-rating` class), `in_stock` (bool), `pages` (integer, or `None`/blank cell for the 4 books with no page count).
3. **Save and summarise:** writes `books.csv`, prints average price per category and the five highest-rated in-stock books.

## Install

Needs Python 3.10 or newer (`python --version`).

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

## Run

```bash
python scraper.py --offline   # develop against the saved copy in data/
python scraper.py             # one polite live request to the practice page
```

`books.csv` is written in the project folder. The live run also prints the scrape timestamp.

## Sample output (real output from `python scraper.py`)

```text
Mode: live request to https://edvyro.in/datasets/source-materials/book-catalogue-practice.html
Scraped at: 2026-12-23T19:01:24
Books parsed: 30 (saved to books.csv; 4 with no page count)

Average price per category (INR)
----------------------------------------
  Fiction            649.00
  History            534.71
  Science            660.11
  Self-help          424.00
  Technology         449.00

Five highest-rated books in stock
----------------------------------------------------------------------
  Title                        Author          Rating     Price  Pages
  The Monsoon Market           A. Iyer            5/5       199  n/a
  The Midnight Orchard         Z. Iyer            5/5       249  460
  The Golden Compass           A. Kulkarni        5/5       299  390
  The Distant Orchard          C. Bose            5/5       699  n/a
  The Hidden Market            B. Mehra           5/5       749  450
----------------------------------------------------------------------
Tie-break: lower price first, then title alphabetically.
```

## Output CSV

`books.csv` has 30 rows and these columns:

```csv
id,title,author,category,price_inr,rating,in_stock,pages
BK001,The Silent River,O. Fernandes,Science,849,3,True,390
BK002,The Paper Compass,F. Rao,Science,699,4,False,340
BK004,The Distant Orchard,C. Bose,History,699,5,True,
```

Four books have **no page count** (`BK004`, `BK011`, `BK018`, `BK025`); their `pages` cell is left empty rather than filled with a guessed number.

## Tests

```bash
python -m pytest -q
```

8 tests cover parsing all 30 books, field extraction, missing page counts, ratings, stock status, CSV writing, summary calculations, and the status-code/User-Agent check in `fetch()`.

## Notes and polite scraping rules

- **robots.txt:** `https://edvyro.in/robots.txt` allows `/` for `User-agent: *` and disallows `/api/` and `/admin-frontend/`. The scraper checks `robots.txt` with `urllib.robotparser` before any live fetch and exits if the page is disallowed.
- **Website terms:** only the EdVyro practice page is scraped — a fictional catalogue explicitly published for scraping practice. No real shops, login-protected pages, or personal data. See [`polite_scraping.md`](polite_scraping.md) for the full checklist.
- **Rate and footprint:** one request at a time, 1-second pause before the live request, clear `User-Agent` naming the project, 15-second timeout, one retry after 2 seconds on transient errors, and no parallel requests.
- **Reproducibility:** the raw HTML parsed during development is saved in `data/book-catalogue-practice.html` so `--offline` gives identical results without network access.
- **Decisions:** ratings come from the `star-rating` word class (`aria-label` is a fallback). Ties in the top-five list are broken by **lower price first, then title alphabetically**. Missing page counts stay blank; missing values are never invented.
