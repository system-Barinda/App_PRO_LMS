DROP DATABASE IF EXISTS KacyiruLibraryDB;
CREATE DATABASE KacyiruLibraryDB;
USE KacyiruLibraryDB;

CREATE TABLE Books (
    BookID INT PRIMARY KEY,
    Title VARCHAR(150) NOT NULL,
    Author VARCHAR(100) NOT NULL,
    Genre VARCHAR(50) NOT NULL,
    Price DECIMAL(8,2) NOT NULL
);

CREATE TABLE Members (
    MemberID INT PRIMARY KEY,
    Name VARCHAR(100) NOT NULL,
    Email VARCHAR(100) NOT NULL,
    PhoneNumber VARCHAR(20)
);

CREATE TABLE BorrowedBooks (
    TransactionID INT PRIMARY KEY,
    MemberID INT NOT NULL,
    BookID INT NOT NULL,
    BorrowedDate DATE NOT NULL,
    ReturnDate DATE NULL,
    FOREIGN KEY (MemberID) REFERENCES Members(MemberID),
    FOREIGN KEY (BookID) REFERENCES Books(BookID)
);

INSERT INTO Books (BookID, Title, Author, Genre, Price) VALUES
(1, 'The Great Gatsby', 'F. Scott', 'Fiction', 10.99),
(2, 'Introduction to Algorithms', 'Thomas H. Cormen', 'Educational', 59.99),
(3, 'The Catcher in the Rye', 'J.D. Salinger', 'Fiction', 12.99),
(4, 'The Art of Computer Programming', 'Donald Knuth', 'Educational', 75.00),
(5, 'Python Fundamentals', 'George Orwell', 'Fiction', 8.99);

INSERT INTO Members (MemberID, Name, Email, PhoneNumber) VALUES
(1, 'Alice Johnson', 'alice@gmail.com', '783-456-7890'),
(2, 'Bob Smith', 'bob@gmail.com', '787-654-3210'),
(3, 'Carol White', 'carol@gmail.com', '785-123-4567'),
(4, 'David Brown', 'david@gmail.com', '784-987-6543'),
(5, 'Eva Green', 'eva@gmail.com', '783-555-1234');

INSERT INTO BorrowedBooks (TransactionID, MemberID, BookID, BorrowedDate, ReturnDate) VALUES
(1, 1, 2, '2025-03-01', '2025-03-10'),
(2, 2, 3, '2025-03-05', '2025-03-15'),
(3, 3, 1, '2025-03-07', NULL),
(4, 4, 4, '2025-03-10', '2025-03-20'),
(5, 5, 5, '2025-03-12', NULL);
