import mysql.connector

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",          # put your MySQL password here
    "database": "KacyiruLibraryDB",
}

try:
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()
    print("Connected to KacyiruLibraryDB\n")
except mysql.connector.Error as err:
    print("Could not connect to the database:", err)
    raise SystemExit(1)


def show(rows, headers):
    """Print rows in a simple readable format."""
    if not rows:
        print("  (no records)")
        return
    for row in rows:
        print("  " + " | ".join(f"{h}: {v}" for h, v in zip(headers, row)))


# a) Books that have not yet been returned

print("a) Books not yet returned")
cursor.execute("""
    SELECT b.BookID, b.Title, m.Name, bb.BorrowedDate
    FROM BorrowedBooks bb
    JOIN Books b ON bb.BookID = b.BookID
    JOIN Members m ON bb.MemberID = m.MemberID
    WHERE bb.ReturnDate IS NULL
""")
show(cursor.fetchall(), ["BookID", "Title", "Borrowed by", "BorrowedDate"])



# b) Books borrowed by member 2

print("\nb) Books borrowed by MemberID 2")
cursor.execute("""
    SELECT b.BookID, b.Title, b.Author, bb.BorrowedDate, bb.ReturnDate
    FROM BorrowedBooks bb
    JOIN Books b ON bb.BookID = b.BookID
    WHERE bb.MemberID = %s
""", (2,))
show(cursor.fetchall(), ["BookID", "Title", "Author", "BorrowedDate", "ReturnDate"])


# c) Total price of books borrowed by member 3


print("\nc) Total price of books borrowed by MemberID 3")
cursor.execute("""
    SELECT SUM(b.Price)
    FROM BorrowedBooks bb
    JOIN Books b ON bb.BookID = b.BookID
    WHERE bb.MemberID = %s
""", (3,))
total = cursor.fetchone()[0] or 0
print(f"  Total price: ${total}")


# d) Members who borrowed Fiction books

print("\nd) Members who borrowed Fiction books")
cursor.execute("""
    SELECT DISTINCT m.Name
    FROM BorrowedBooks bb
    JOIN Members m ON bb.MemberID = m.MemberID
    JOIN Books b ON bb.BookID = b.BookID
    WHERE b.Genre = 'Fiction'
""")
show(cursor.fetchall(), ["Name"])


# e) Borrowing duration (days) for each returned book

print("\ne) Borrowing duration for returned books")
cursor.execute("""
    SELECT bb.TransactionID, b.Title, DATEDIFF(bb.ReturnDate, bb.BorrowedDate) AS Days
    FROM BorrowedBooks bb
    JOIN Books b ON bb.BookID = b.BookID
    WHERE bb.ReturnDate IS NOT NULL
""")
show(cursor.fetchall(), ["TransactionID", "Title", "Days borrowed"])


# f) Update the price of book 4 to 70.00

print("\nf) Update price of BookID 4 to $70.00")
cursor.execute("UPDATE Books SET Price = %s WHERE BookID = %s", (70.00, 4))
conn.commit()
print(f"  Rows updated: {cursor.rowcount}")
cursor.execute("SELECT BookID, Title, Price FROM Books WHERE BookID = 4")
show(cursor.fetchall(), ["BookID", "Title", "Price"])


# g) Delete transaction 3


print("\ng) Delete TransactionID 3")
cursor.execute("DELETE FROM BorrowedBooks WHERE TransactionID = %s", (3,))
conn.commit()
print(f"  Rows deleted: {cursor.rowcount}")
cursor.execute("SELECT * FROM BorrowedBooks")
show(cursor.fetchall(),
     ["TransactionID", "MemberID", "BookID", "BorrowedDate", "ReturnDate"])


cursor.close()
conn.close()
print("\nConnection closed.")
