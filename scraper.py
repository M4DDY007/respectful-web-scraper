"""Polite scraper for the EdVyro practice bookshop (Python Development Task 3).

    python scraper.py              # downloads the live practice page once
    python scraper.py --offline    # parses data/book-catalogue-practice.html (use this while developing)

Politeness rules: checks robots.txt first, sends a clear User-Agent, uses a timeout,
checks the status code before parsing, waits at least one second before the live
request, and makes at most one retry after a short delay on a transient error.
"""
import argparse
import csv
import datetime
import re
import sys
import time
import urllib.robotparser

import requests
from bs4 import BeautifulSoup

URL = "https://edvyro.in/datasets/source-materials/book-catalogue-practice.html"
ROBOTS_URL = "https://edvyro.in/robots.txt"
HEADERS = {"User-Agent": "EdVyroPracticeScraper/1.0 (student project; contact: you@example.com)"}
RATINGS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
TIMEOUT = 15
RETRY_DELAY = 2
CSV_FIELDS = ["id", "title", "author", "category", "price_inr", "rating", "in_stock", "pages"]


def allowed(url):
    """Check robots.txt before fetching. Return True if our User-Agent may fetch the URL."""
    try:
        response = requests.get(ROBOTS_URL, headers=HEADERS, timeout=TIMEOUT)
    except requests.RequestException as exc:
        raise RuntimeError(f"Could not read robots.txt: {exc}") from exc
    if response.status_code == 404:
        return True  # no robots.txt means no rules
    response.raise_for_status()
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(response.text.splitlines())
    return rp.can_fetch(HEADERS["User-Agent"], url)


def fetch(url):
    """One GET (plus at most one retry after a short delay) with our User-Agent and a timeout.

    Check the HTTP status code before returning HTML; raise a clear error otherwise.
    """
    last_error = None
    for attempt in range(1, 3):
        try:
            response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
            if response.status_code == 200:
                # The practice page declares UTF-8 in its meta tag; make sure we decode as such.
                if response.encoding is None or response.encoding.lower() == "iso-8859-1":
                    response.encoding = "utf-8"
                return response.text
            if 500 <= response.status_code < 600 and attempt == 1:
                last_error = f"HTTP {response.status_code} from {url}"
            else:
                raise RuntimeError(f"Failed to download {url}: HTTP {response.status_code}")
        except (requests.Timeout, requests.ConnectionError) as exc:
            if attempt == 2:
                raise RuntimeError(f"Failed to download {url} after one retry: {exc}") from exc
            last_error = str(exc)
        time.sleep(RETRY_DELAY)
    raise RuntimeError(f"Failed to download {url}: {last_error}")


def _read_rating(tag):
    """Read the rating (1-5) from the star-rating class, with aria-label as a fallback."""
    if tag is None:
        return None
    for css_class in tag.get("class", []):
        if css_class in RATINGS:
            return RATINGS[css_class]
    aria = tag.get("aria-label", "")
    match = re.match(r"(\d+)\s+out of\s+5", aria)
    if match:
        value = int(match.group(1))
        if 1 <= value <= 5:
            return value
    return None


def parse_books(html):
    """Return a list of dicts: id, title, author, category, price_inr (int), rating (1-5), in_stock (bool), pages (int or None)."""
    soup = BeautifulSoup(html, "html.parser")
    books = []
    for card in soup.select("article.book"):
        title_tag = card.select_one("h3.title")
        author_tag = card.select_one("p.author")
        category_tag = card.select_one("p.category")
        price_tag = card.select_one("p.price")
        rating_tag = card.select_one("p.rating")
        availability_tag = card.select_one("p.availability")
        pages_tag = card.select_one("p.pages")

        # Author text starts with "by ".
        author = author_tag.get_text(" ", strip=True) if author_tag else ""
        author = re.sub(r"^by\s+", "", author, flags=re.IGNORECASE).strip()

        price_text = price_tag.get_text(" ", strip=True) if price_tag else ""
        digits = re.sub(r"[^\d]", "", price_text)
        price = int(digits) if digits else None

        availability_text = availability_tag.get_text(" ", strip=True).lower() if availability_tag else ""
        classes = availability_tag.get("class", []) if availability_tag else []
        in_stock = ("in-stock" in classes) or (availability_text == "in stock")

        pages_text = pages_tag.get_text(" ", strip=True) if pages_tag else ""
        pages_match = re.search(r"(\d+)", pages_text)
        pages = int(pages_match.group(1)) if pages_match else None

        books.append(
            {
                "id": card.get("data-id", "").strip(),
                "title": title_tag.get_text(" ", strip=True) if title_tag else "",
                "author": author,
                "category": category_tag.get_text(" ", strip=True) if category_tag else "",
                "price_inr": price,
                "rating": _read_rating(rating_tag),
                "in_stock": in_stock,
                "pages": pages,
            }
        )
    return books


def save_csv(books, path):
    """Write a header and one row per book (empty cell when pages is None)."""
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for book in books:
            row = dict(book)
            row["pages"] = "" if row["pages"] is None else row["pages"]
            writer.writerow(row)


def summarise(books):
    """Print average price per category and the five highest-rated books that are in stock.

    Ties are broken by lower price first, then title alphabetically. Returns the
    computed values so they can also be checked in tests.
    """
    by_category = {}
    for book in books:
        by_category.setdefault(book["category"], []).append(book["price_inr"])

    averages = {
        category: round(sum(prices) / len(prices), 2)
        for category, prices in sorted(by_category.items())
    }

    in_stock = [book for book in books if book["in_stock"]]
    top_five = sorted(
        in_stock,
        key=lambda book: (-book["rating"], book["price_inr"], book["title"]),
    )[:5]

    print("\nAverage price per category (INR)")
    print("-" * 40)
    for category, average in averages.items():
        print(f"  {category:<15} {average:>9,.2f}")

    print("\nFive highest-rated books in stock")
    print("-" * 70)
    print(f"  {'Title':<28} {'Author':<15} {'Rating':>6} {'Price':>9}  Pages")
    for book in top_five:
        pages = str(book["pages"]) if book["pages"] is not None else "n/a"
        print(
            f"  {book['title']:<28} {book['author']:<15} "
            f"{book['rating']:>4}/5 {book['price_inr']:>9,}  {pages}"
        )
    print("-" * 70)
    print("Tie-break: lower price first, then title alphabetically.")
    return {"average_price_by_category": averages, "top_five_in_stock": top_five}


def main():
    parser = argparse.ArgumentParser(description="Polite scraper for the EdVyro practice bookshop.")
    parser.add_argument("--offline", action="store_true", help="parse the saved HTML copy instead of making a live request")
    args = parser.parse_args()

    if args.offline:
        with open("data/book-catalogue-practice.html", encoding="utf-8") as file:
            html = file.read()
        print("Mode: offline (saved copy data/book-catalogue-practice.html)")
    else:
        if not allowed(URL):
            sys.exit("robots.txt does not allow this page for our User-Agent.")
        time.sleep(1)  # be polite even for a single request
        html = fetch(URL)
        print(f"Mode: live request to {URL}")
        print(f"Scraped at: {datetime.datetime.now().isoformat(timespec='seconds')}")

    books = parse_books(html)
    if len(books) != 30:
        print(f"Warning: expected 30 books, found {len(books)}", file=sys.stderr)
    save_csv(books, "books.csv")
    missing_pages = sum(1 for book in books if book["pages"] is None)
    print(f"Books parsed: {len(books)} (saved to books.csv; {missing_pages} with no page count)")
    summarise(books)


if __name__ == "__main__":
    main()
