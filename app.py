# app.py - Kalvi Reading Room library API
import os
import sqlite3

from flask import Flask, jsonify, request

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
