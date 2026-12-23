import csv
from pathlib import Path

import scraper
from scraper import parse_books, save_csv, summarise

HTML = (Path(__file__).resolve().parents[1] / "data" / "book-catalogue-practice.html").read_text(encoding="utf-8")


def test_finds_all_30_books():
    assert len(parse_books(HTML)) == 30


def test_first_book_fields():
    book = parse_books(HTML)[0]
    assert book == {"id": "BK001", "title": "The Silent River", "author": "O. Fernandes", "category": "Science",
                    "price_inr": 849, "rating": 3, "in_stock": True, "pages": 390}


def test_missing_page_count_is_none():
    books = {b["id"]: b for b in parse_books(HTML)}
    assert books["BK004"]["pages"] is None


def test_ratings_are_1_to_5():
    assert all(1 <= b["rating"] <= 5 for b in parse_books(HTML))


def test_missing_pages_count_and_stock_status():
    books = parse_books(HTML)
    assert sum(1 for b in books if b["pages"] is None) == 4
    assert all(isinstance(b["in_stock"], bool) for b in books)
    assert sum(1 for b in books if b["in_stock"]) == 19


def test_save_csv_writes_blank_for_missing_pages(tmp_path):
    books = parse_books(HTML)
    out = tmp_path / "books.csv"
    save_csv(books, out)
    with out.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 30
    assert rows[0]["pages"] == "390"
    assert rows[3]["id"] == "BK004" and rows[3]["pages"] == ""


def test_summarise_top_five_and_averages(capsys):
    books = parse_books(HTML)
    result = summarise(books)
    assert len(result["top_five_in_stock"]) == 5
    assert all(b["in_stock"] and b["rating"] == 5 for b in result["top_five_in_stock"])
    assert result["average_price_by_category"]["Fiction"] == 649.0
    assert "Average price per category" in capsys.readouterr().out


def test_fetch_checks_status_code_and_sends_user_agent(monkeypatch):
    class FakeResponse:
        status_code = 404

    seen = {}

    def fake_get(url, headers=None, timeout=None):
        seen["url"] = url
        seen["headers"] = headers
        seen["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(scraper.requests, "get", fake_get)
    try:
        scraper.fetch(scraper.URL)
    except RuntimeError as exc:
        assert "HTTP 404" in str(exc)
    else:
        raise AssertionError("fetch should raise on a non-200 status")
    assert seen["headers"] == scraper.HEADERS
    assert seen["timeout"] == scraper.TIMEOUT
