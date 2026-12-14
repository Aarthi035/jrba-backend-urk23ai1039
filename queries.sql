-- Kalvi Reading Room - report queries
-- AI-assisted (Trae), checked by me

-- Q1 Tamil books: id, title, author, sorted by title A-Z
SELECT id, title, author
FROM books
WHERE category = 'Tamil'
ORDER BY title;

-- Q2 Number of books in each category, sorted by category
SELECT category, COUNT(*) AS book_count
FROM books
GROUP BY category
ORDER BY category;

-- Q3 Loans not yet returned: loan id, book title, member name, due date, earliest due first
SELECT loans.id, books.title, members.name, loans.due_on
FROM loans
JOIN books ON books.id = loans.book_id
JOIN members ON members.id = loans.member_id
WHERE loans.returned_on IS NULL
ORDER BY loans.due_on;

-- Q4 Overdue loans on 2026-12-06: same columns as Q3, earliest due first
SELECT loans.id, books.title, members.name, loans.due_on
FROM loans
JOIN books ON books.id = loans.book_id
JOIN members ON members.id = loans.member_id
WHERE loans.returned_on IS NULL AND loans.due_on < '2026-12-06'
ORDER BY loans.due_on;

-- Q5 Availability: id, title, copies, available (copies minus active loans), all books, sorted by id
SELECT books.id, books.title, books.copies,
       books.copies - COUNT(loans.id) AS available
FROM books
LEFT JOIN loans ON loans.book_id = books.id AND loans.returned_on IS NULL
GROUP BY books.id
ORDER BY books.id;

-- Q6 Total fine per member (only members owing more than 0), highest first
SELECT members.name, SUM(loans.fine) AS total_fine
FROM members
JOIN loans ON loans.member_id = members.id
GROUP BY members.id
HAVING SUM(loans.fine) > 0
ORDER BY total_fine DESC;
