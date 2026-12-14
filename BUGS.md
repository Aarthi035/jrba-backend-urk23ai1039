# Bugs found in loans.py

Six logic bugs were found in the starter `loans.py`. Each one was found by writing a
failing test from the rule first, then fixed, then the test was re-run until it passed.

| # | Function | What goes wrong | Cause in the code | Fix | How I found it |
|---|----------|-----------------|-------------------|-----|----------------|
| 1 | `due_date` | The due date is one day too early (a 14-day loan looks like 13 days). | `timedelta(days=LOAN_DAYS - 1)` subtracts a day from the loan length. | Added `timedelta(days=LOAN_DAYS)` so the due date is exactly 14 days later. | Failing test written from the rule: `due_date("2026-12-06")` returned `2026-12-19` instead of `2026-12-20`. |
| 2 | `days_late` | Days late are counted in the wrong direction, so late returns look on time and on-time returns look late. | `late = (due - returned).days` subtracts in the wrong order. | Changed it to `late = (returned - due).days`. | Failing test written from the rule: `days_late("2026-11-03", "2026-11-08")` returned `0` instead of `5`, and an early return gave `2` instead of `0`. |
| 3 | `calculate_fine` | The maximum fine of Rs 100 is almost never applied, so fines can grow past the cap. | The cap compared the day count instead of the money: `if late > MAX_FINE`. | Compared the fine amount instead: `if fine > MAX_FINE`. | Failing test written from the rule: `calculate_fine("2026-10-01", "2026-11-25")` returned `110` instead of `100`. |
| 4 | `can_borrow` | A member with 3 active loans is allowed to borrow a fourth book. | Used `active_loans <= MAX_ACTIVE_LOANS`, which allows one book too many. | Changed it to `active_loans < MAX_ACTIVE_LOANS`. | Failing test written from the rule: `can_borrow(3)` returned `True` instead of `False`. |
| 5 | `is_overdue` | Checking an overdue loan crashes. | A date was compared with a string: `date.fromisoformat(today) > due_on`, where `due_on` was never converted. | Converted both sides: `date.fromisoformat(today) > date.fromisoformat(due_on)`. | Traceback: `TypeError: '>' not supported between instances of 'datetime.date' and 'str'`. |
| 6 | `member_summary` | Building a member summary crashes on the first loan. | The loop read a key that does not exist: `total_fine += loan["fines"]`. | Read the correct key: `total_fine += loan["fine"]`. | Traceback: `KeyError: 'fines'`. |
