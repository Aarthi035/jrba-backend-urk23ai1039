# app.py - Kalvi Reading Room library API
import os
import sqlite3
from datetime import date

from flask import Flask, jsonify, request

import loans

DB_PATH = os.environ.get("LIBRARY_DB", "library.db")

app = Flask(__name__)


# AI-assisted (Trae), checked by me
def get_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# A book query that always computes "available" from active loans (LEFT JOIN, Q5 logic)
BOOK_SELECT = (
    "SELECT books.id, books.title, books.author, books.category, books.copies, "
    "books.copies - COUNT(loans.id) AS available "
    "FROM books LEFT JOIN loans "
    "ON loans.book_id = books.id AND loans.returned_on IS NULL "
)


# AI-assisted (Trae), checked by me
def book_to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "category": row["category"],
        "copies": row["copies"],
        "available": row["available"],
    }


CATEGORIES = {"Tamil", "Fiction", "Biography", "Science"}


def api_key_ok():
    """Write endpoints require the X-API-Key header; the key is read per request."""
    expected = os.environ.get("LIBRARY_API_KEY", "kalvi-dev-key")
    return request.headers.get("X-API-Key") == expected


# AI-assisted (Trae), checked by me
def validate_book(data):
    details = {}
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        details["title"] = "title is required and must not be empty"
    elif len(title.strip()) > 200:
        details["title"] = "title must be at most 200 characters"

    author = data.get("author")
    if not isinstance(author, str) or not author.strip():
        details["author"] = "author is required and must not be empty"
    elif len(author.strip()) > 200:
        details["author"] = "author must be at most 200 characters"

    category = data.get("category")
    if not isinstance(category, str) or category not in CATEGORIES:
        details["category"] = "category must be one of Tamil, Fiction, Biography, Science"

    copies = data.get("copies")
    if isinstance(copies, bool) or not isinstance(copies, int):
        details["copies"] = "copies must be a whole number between 0 and 50"
    elif copies < 0 or copies > 50:
        details["copies"] = "copies must be a whole number between 0 and 50"

    return details


# AI-assisted (Trae), checked by me
def loan_to_dict(row):
    return {
        "id": row["id"],
        "book_id": row["book_id"],
        "member_id": row["member_id"],
        "borrowed_on": row["borrowed_on"],
        "due_on": row["due_on"],
        "returned_on": row["returned_on"],
        "fine": row["fine"],
    }


# AI-assisted (Trae), checked by me
def validate_loan_request(data):
    details = {}
    book_id = data.get("book_id")
    if isinstance(book_id, bool) or not isinstance(book_id, int):
        details["book_id"] = "book_id is required and must be a whole number"
    member_id = data.get("member_id")
    if isinstance(member_id, bool) or not isinstance(member_id, int):
        details["member_id"] = "member_id is required and must be a whole number"
    borrowed_on = data.get("borrowed_on")
    if borrowed_on is not None:
        details.update(validate_date_field("borrowed_on", borrowed_on))
    return details


# AI-assisted (Trae), checked by me
def validate_date_field(field, value):
    if not isinstance(value, str):
        return {field: field + " must be a date in YYYY-MM-DD format"}
    try:
        date.fromisoformat(value)
    except ValueError:
        return {field: field + " must be a date in YYYY-MM-DD format"}
    return {}


# AI-assisted (Trae), checked by me
def init_db():
    folder = os.path.dirname(os.path.abspath(__file__))
    connection = get_db()
    with open(os.path.join(folder, "schema.sql"), encoding="utf-8") as schema_file:
        connection.executescript(schema_file.read())
    with open(os.path.join(folder, "seed.sql"), encoding="utf-8") as seed_file:
        connection.executescript(seed_file.read())
    connection.commit()
    connection.close()


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


# AI-assisted (Trae), checked by me
@app.route("/books", methods=["GET"])
def list_books():
    conditions = []
    params = []
    category = request.args.get("category")
    search = request.args.get("search")
    if category:
        conditions.append("LOWER(books.category) = LOWER(?)")
        params.append(category)
    if search:
        conditions.append("LOWER(books.title) LIKE LOWER(?)")
        params.append("%" + search + "%")
    sql = BOOK_SELECT
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " GROUP BY books.id ORDER BY books.id"
    connection = get_db()
    rows = connection.execute(sql, params).fetchall()
    connection.close()
    books = [book_to_dict(row) for row in rows]
    return jsonify({"count": len(books), "books": books})


# AI-assisted (Trae), checked by me
@app.route("/books/<int:book_id>", methods=["GET"])
def get_book(book_id):
    connection = get_db()
    row = connection.execute(
        BOOK_SELECT + " WHERE books.id = ? GROUP BY books.id", (book_id,)
    ).fetchone()
    connection.close()
    if row is None:
        return jsonify({"error": "Book not found"}), 404
    return jsonify(book_to_dict(row))


# AI-assisted (Trae), checked by me
@app.route("/books", methods=["POST"])
def create_book():
    if not api_key_ok():
        return jsonify({"error": "Invalid or missing API key"}), 401
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be JSON"}), 400
    details = validate_book(data)
    if details:
        return jsonify({"error": "Validation failed", "details": details}), 400
    connection = get_db()
    cursor = connection.execute(
        "INSERT INTO books (title, author, category, copies) VALUES (?, ?, ?, ?)",
        (data["title"].strip(), data["author"].strip(), data["category"], data["copies"]),
    )
    connection.commit()
    new_id = cursor.lastrowid
    row = connection.execute(
        BOOK_SELECT + " WHERE books.id = ? GROUP BY books.id", (new_id,)
    ).fetchone()
    connection.close()
    return jsonify(book_to_dict(row)), 201


# AI-assisted (Trae), checked by me
@app.route("/books/<int:book_id>", methods=["PUT"])
def update_book(book_id):
    if not api_key_ok():
        return jsonify({"error": "Invalid or missing API key"}), 401
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be JSON"}), 400
    details = validate_book(data)
    if details:
        return jsonify({"error": "Validation failed", "details": details}), 400
    connection = get_db()
    existing = connection.execute(
        "SELECT id FROM books WHERE id = ?", (book_id,)
    ).fetchone()
    if existing is None:
        connection.close()
        return jsonify({"error": "Book not found"}), 404
    connection.execute(
        "UPDATE books SET title = ?, author = ?, category = ?, copies = ? WHERE id = ?",
        (data["title"].strip(), data["author"].strip(), data["category"], data["copies"], book_id),
    )
    connection.commit()
    row = connection.execute(
        BOOK_SELECT + " WHERE books.id = ? GROUP BY books.id", (book_id,)
    ).fetchone()
    connection.close()
    return jsonify(book_to_dict(row))


# AI-assisted (Trae), checked by me
@app.route("/books/<int:book_id>", methods=["DELETE"])
def delete_book(book_id):
    if not api_key_ok():
        return jsonify({"error": "Invalid or missing API key"}), 401
    connection = get_db()
    existing = connection.execute(
        "SELECT id FROM books WHERE id = ?", (book_id,)
    ).fetchone()
    if existing is None:
        connection.close()
        return jsonify({"error": "Book not found"}), 404
    loan = connection.execute(
        "SELECT id FROM loans WHERE book_id = ? LIMIT 1", (book_id,)
    ).fetchone()
    if loan is not None:
        connection.close()
        return jsonify({"error": "Book cannot be deleted because it has loans"}), 409
    connection.execute("DELETE FROM books WHERE id = ?", (book_id,))
    connection.commit()
    connection.close()
    return "", 204


# AI-assisted (Trae), checked by me
@app.route("/loans", methods=["POST"])
def create_loan():
    if not api_key_ok():
        return jsonify({"error": "Invalid or missing API key"}), 401
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be JSON"}), 400
    details = validate_loan_request(data)
    if details:
        return jsonify({"error": "Validation failed", "details": details}), 400
    book_id = data["book_id"]
    member_id = data["member_id"]
    borrowed_on = data.get("borrowed_on") or date.today().isoformat()
    connection = get_db()
    member = connection.execute(
        "SELECT id FROM members WHERE id = ?", (member_id,)
    ).fetchone()
    if member is None:
        connection.close()
        return jsonify({"error": "Member not found"}), 404
    book = connection.execute(
        "SELECT id FROM books WHERE id = ?", (book_id,)
    ).fetchone()
    if book is None:
        connection.close()
        return jsonify({"error": "Book not found"}), 404
    available = connection.execute(
        "SELECT books.copies - COUNT(loans.id) AS available FROM books "
        "LEFT JOIN loans ON loans.book_id = books.id AND loans.returned_on IS NULL "
        "WHERE books.id = ? GROUP BY books.id",
        (book_id,),
    ).fetchone()["available"]
    if available <= 0:
        connection.close()
        return jsonify({"error": "No copies available"}), 409
    active_loans = connection.execute(
        "SELECT COUNT(*) AS total FROM loans "
        "WHERE member_id = ? AND returned_on IS NULL",
        (member_id,),
    ).fetchone()["total"]
    if not loans.can_borrow(active_loans):
        connection.close()
        return jsonify({"error": "Member already has 3 books on loan"}), 409
    due_on = loans.due_date(borrowed_on)
    cursor = connection.execute(
        "INSERT INTO loans (book_id, member_id, borrowed_on, due_on, returned_on, fine) "
        "VALUES (?, ?, ?, ?, NULL, 0)",
        (book_id, member_id, borrowed_on, due_on),
    )
    connection.commit()
    new_id = cursor.lastrowid
    row = connection.execute("SELECT * FROM loans WHERE id = ?", (new_id,)).fetchone()
    connection.close()
    return jsonify(loan_to_dict(row)), 201


# AI-assisted (Trae), checked by me
@app.route("/loans/<int:loan_id>/return", methods=["POST"])
def return_loan(loan_id):
    if not api_key_ok():
        return jsonify({"error": "Invalid or missing API key"}), 401
    data = request.get_json(silent=True)
    if data is None:
        data = {}
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be JSON"}), 400
    returned_on = data.get("returned_on")
    if returned_on is not None:
        details = validate_date_field("returned_on", returned_on)
        if details:
            return jsonify({"error": "Validation failed", "details": details}), 400
    else:
        returned_on = date.today().isoformat()
    connection = get_db()
    row = connection.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
    if row is None:
        connection.close()
        return jsonify({"error": "Loan not found"}), 404
    if row["returned_on"] is not None:
        connection.close()
        return jsonify({"error": "Loan already returned"}), 409
    fine = loans.calculate_fine(row["due_on"], returned_on)
    connection.execute(
        "UPDATE loans SET returned_on = ?, fine = ? WHERE id = ?",
        (returned_on, fine, loan_id),
    )
    connection.commit()
    row = connection.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
    connection.close()
    return jsonify(loan_to_dict(row))


# AI-assisted (Trae), checked by me
@app.route("/members/<int:member_id>/summary", methods=["GET"])
def get_member_summary(member_id):
    today = request.args.get("today")
    if today is None:
        today = date.today().isoformat()
    else:
        details = validate_date_field("today", today)
        if details:
            return jsonify({"error": "Validation failed", "details": details}), 400
    connection = get_db()
    member = connection.execute(
        "SELECT id, name FROM members WHERE id = ?", (member_id,)
    ).fetchone()
    if member is None:
        connection.close()
        return jsonify({"error": "Member not found"}), 404
    rows = connection.execute(
        "SELECT due_on, returned_on, fine FROM loans WHERE member_id = ?",
        (member_id,),
    ).fetchall()
    connection.close()
    member_loans = [
        {"due_on": row["due_on"], "returned_on": row["returned_on"], "fine": row["fine"]}
        for row in rows
    ]
    summary = loans.member_summary(member_loans, today)
    summary["member_id"] = member["id"]
    summary["name"] = member["name"]
    return jsonify(summary)


# AI-assisted (Trae), checked by me
@app.errorhandler(404)
def handle_not_found(error):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(405)
def handle_method_not_allowed(error):
    return jsonify({"error": "Method not allowed"}), 405


@app.errorhandler(500)
def handle_internal_error(error):
    return jsonify({"error": "Internal server error"}), 500


if not os.path.exists(DB_PATH):
    init_db()


if __name__ == "__main__":
    app.run(debug=False)
