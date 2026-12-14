import os
import pytest

os.environ["LIBRARY_DB"] = "test_library.db"   # tests use their own database
import app as library_app
import loans

KEY = {"X-API-Key": "kalvi-dev-key"}


@pytest.fixture
def client():
    library_app.init_db()                       # fresh tables + seed data for every test
    return library_app.app.test_client()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_due_date_is_14_days_later():
    assert loans.due_date("2026-12-06") == "2026-12-20"


# AI-assisted (Trae), checked by me
def test_days_late_counts_days_after_due_date():
    assert loans.days_late("2026-11-03", "2026-11-08") == 5
    assert loans.calculate_fine("2026-11-03", "2026-11-08") == 10


def test_days_late_is_zero_when_not_late():
    assert loans.days_late("2026-11-03", "2026-11-01") == 0
    assert loans.calculate_fine("2026-11-03", "2026-11-03") == 0


def test_fine_is_capped_at_max_fine():
    assert loans.calculate_fine("2026-10-01", "2026-11-25") == 100


def test_can_borrow_blocks_the_fourth_book():
    assert loans.can_borrow(2) is True
    assert loans.can_borrow(3) is False


def test_is_overdue_compares_dates_not_strings():
    assert loans.is_overdue("2026-11-24", None, "2026-12-06") is True
    assert loans.is_overdue("2026-12-06", None, "2026-12-06") is False
    assert loans.is_overdue("2026-11-24", "2026-11-30", "2026-12-06") is False


# AI-assisted (Trae), checked by me
def test_member_summary_counts_active_overdue_and_fines():
    member_loans = [
        {"due_on": "2026-11-03", "returned_on": "2026-11-08", "fine": 10},
        {"due_on": "2026-11-24", "returned_on": None, "fine": 0},
    ]
    assert loans.member_summary(member_loans, "2026-12-06") == {
        "active_loans": 1,
        "overdue_loans": 1,
        "total_fine": 10,
    }


# AI-assisted (Trae), checked by me
def test_get_books_returns_all_ten(client):
    response = client.get("/books")
    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 10
    assert len(body["books"]) == 10
    assert body["books"][0]["id"] == 1


def test_get_books_filters_combine(client):
    response = client.get("/books?category=science&search=THE")
    assert response.status_code == 200
    assert response.get_json()["count"] == 1


def test_get_books_search_injection_returns_nothing(client):
    response = client.get("/books", query_string={"search": "' OR '1'='1"})
    assert response.status_code == 200
    assert response.get_json()["count"] == 0


def test_get_book_missing_returns_404(client):
    response = client.get("/books/99")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Book not found"}


def test_post_book_without_key_is_401(client):
    response = client.post(
        "/books",
        json={"title": "X", "author": "Y", "category": "Tamil", "copies": 1},
    )
    assert response.status_code == 401
    assert response.get_json() == {"error": "Invalid or missing API key"}


def test_post_book_invalid_body_reports_all_fields(client):
    response = client.post(
        "/books",
        json={"title": "", "author": "Kalki", "category": "Comics", "copies": -2},
        headers=KEY,
    )
    assert response.status_code == 400
    body = response.get_json()
    assert body["error"] == "Validation failed"
    assert set(body["details"]) == {"title", "category", "copies"}


def test_post_book_copies_string_is_rejected(client):
    response = client.post(
        "/books",
        json={"title": "Ok", "author": "Someone", "category": "Tamil", "copies": "5"},
        headers=KEY,
    )
    assert response.status_code == 400
    assert set(response.get_json()["details"]) == {"copies"}


def test_post_book_plain_text_is_not_json(client):
    response = client.post("/books", data="hello", content_type="text/plain", headers=KEY)
    assert response.status_code == 400
    assert response.get_json() == {"error": "Request body must be JSON"}


def test_post_book_creates_book_with_available(client):
    response = client.post(
        "/books",
        json={
            "title": "Kurinji Malar",
            "author": "Na. Parthasarathy",
            "category": "Tamil",
            "copies": 2,
        },
        headers=KEY,
    )
    assert response.status_code == 201
    body = response.get_json()
    assert body["id"] == 11
    assert body["available"] == 2


def test_delete_book_with_loans_is_409(client):
    response = client.delete("/books/1", headers=KEY)
    assert response.status_code == 409
    assert response.get_json() == {"error": "Book cannot be deleted because it has loans"}


def test_unknown_url_returns_json_404(client):
    response = client.get("/nothing")
    assert response.status_code == 404
    assert response.get_json() == {"error": "Not found"}


def test_delete_on_collection_is_405(client):
    response = client.delete("/books")
    assert response.status_code == 405
    assert response.get_json() == {"error": "Method not allowed"}


def test_post_loan_borrows_a_book(client):
    response = client.post(
        "/loans",
        json={"book_id": 6, "member_id": 4, "borrowed_on": "2026-12-06"},
        headers=KEY,
    )
    assert response.status_code == 201
    body = response.get_json()
    assert body["due_on"] == "2026-12-20"
    assert body["fine"] == 0
    assert body["returned_on"] is None


def test_post_loan_no_copies_is_409(client):
    response = client.post(
        "/loans",
        json={"book_id": 7, "member_id": 4, "borrowed_on": "2026-12-06"},
        headers=KEY,
    )
    assert response.status_code == 409
    assert response.get_json() == {"error": "No copies available"}


def test_post_loan_without_key_is_401(client):
    response = client.post(
        "/loans",
        json={"book_id": 1, "member_id": 1, "borrowed_on": "2026-12-06"},
    )
    assert response.status_code == 401


def test_return_loan_calculates_fine(client):
    response = client.post(
        "/loans/5/return", json={"returned_on": "2026-12-06"}, headers=KEY
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["fine"] == 34
    assert body["returned_on"] == "2026-12-06"


def test_return_loan_twice_is_409(client):
    client.post("/loans/5/return", json={"returned_on": "2026-12-06"}, headers=KEY)
    response = client.post(
        "/loans/5/return", json={"returned_on": "2026-12-06"}, headers=KEY
    )
    assert response.status_code == 409
    assert response.get_json() == {"error": "Loan already returned"}


def test_return_missing_loan_is_404(client):
    response = client.post("/loans/999/return", json={"returned_on": "2026-12-06"}, headers=KEY)
    assert response.status_code == 404
    assert response.get_json() == {"error": "Loan not found"}


def test_member_summary_values(client):
    response = client.get("/members/2/summary?today=2026-12-06")
    assert response.status_code == 200
    body = response.get_json()
    assert body["member_id"] == 2
    assert body["name"] == "Divya R"
    assert body["active_loans"] == 1
    assert body["overdue_loans"] == 1
    assert body["total_fine"] == 10


def test_member_summary_invalid_today_is_400(client):
    assert client.get("/members/2/summary?today=2026-13-99").status_code == 400


def test_member_summary_missing_member_is_404(client):
    assert client.get("/members/99/summary").status_code == 404


def test_member_cannot_hold_a_fourth_book(client):
    assert client.post("/loans", json={"book_id": 3, "member_id": 1, "borrowed_on": "2026-12-06"}, headers=KEY).status_code == 201
    assert client.post("/loans", json={"book_id": 5, "member_id": 1, "borrowed_on": "2026-12-06"}, headers=KEY).status_code == 201
    response = client.post("/loans", json={"book_id": 9, "member_id": 1, "borrowed_on": "2026-12-06"}, headers=KEY)
    assert response.status_code == 409
    assert response.get_json() == {"error": "Member already has 3 books on loan"}
