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
