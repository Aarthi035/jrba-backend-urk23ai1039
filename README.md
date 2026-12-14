# Kalvi Reading Room – Library API

A small Flask + SQLite back-end for a neighbourhood library. It keeps a catalogue of
books, a list of members, and the loans between them. It exposes a JSON REST API for
browsing and managing books and for borrowing and returning them, with the loan rules
(14-day loans, Rs 2/day late fine capped at Rs 100, at most 3 active books per member)
kept in `loans.py`.

## Project layout

- `schema.sql` – tables `books`, `members`, `loans`.
- `seed.sql` – starter data (10 books, 5 members, 8 loans).
- `queries.sql` – report queries Q1–Q6.
- `app.py` – the Flask application.
- `loans.py` – loan rules (due dates, fines, limits, summaries).
- `tests/test_api.py` – pytest suite.
- `BUGS.md` – the six bugs found and fixed in `loans.py`.

## Run it

```
python -m venv .venv
.venv\Scripts\activate          # Windows  (use: source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
python app.py
```

The server starts on http://127.0.0.1:5000 (debug mode is off).

Run the tests with:

```
python -m pytest
```

## Configuration (environment variables)

- `LIBRARY_DB` – path to the SQLite file. Default: `library.db`. The database is created
  and seeded automatically the first time the file is missing.
- `LIBRARY_API_KEY` – the key required in the `X-API-Key` header for every write request.
  Default: `kalvi-dev-key`.

GET endpoints are public. POST, PUT and DELETE requests must send
`X-API-Key: kalvi-dev-key` (or your own value of `LIBRARY_API_KEY`).

## Endpoints

| Method | Path | What it does | Success status |
|--------|------|--------------|----------------|
| GET | `/health` | Health check. | 200 |
| GET | `/books` | List books (optional `category` and `search` filters, combinable). | 200 |
| GET | `/books/<id>` | Get one book, including its `available` count. | 200 |
| POST | `/books` | Create a book (needs API key). | 201 |
| PUT | `/books/<id>` | Update a book (needs API key). | 200 |
| DELETE | `/books/<id>` | Delete a book; refused if it has loans (needs API key). | 204 |
| POST | `/loans` | Borrow a book (needs API key). | 201 |
| POST | `/loans/<id>/return` | Return a book and record the fine (needs API key). | 200 |
| GET | `/members/<id>/summary` | Member summary: active loans, overdue loans, total fine (optional `today`). | 200 |

Every error is returned as JSON, for example `{"error": "Book not found"}` (404),
`{"error": "Validation failed", "details": {...}}` (400), or
`{"error": "Invalid or missing API key"}` (401).
