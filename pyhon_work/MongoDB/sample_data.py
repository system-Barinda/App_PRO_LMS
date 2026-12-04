"""
Fictional sample records for RP-Tumba College Management System.

The SAME records are used for both the MySQL and the MongoDB programs
(submission instruction 7). This file is identical in both folders.
"""

TUITION_FEE = 300000  # RWF per student

MODULES = ["Database Management", "Python Programming", "Computer Networks"]

# (department_id, department_name, location)
DEPARTMENTS = [
    (1, "Information Technology", "Block A"),
    (2, "Electronics and Telecommunication", "Block B"),
    (3, "Renewable Energy", "Block C"),
    (4, "Mechatronics", "Block D"),
    (5, "Creative Arts", "Block E"),
]

# (student_id, registration_number, full_name, gender, age, department_id)
STUDENTS = [
    (1, "24RP00001", "Jean Claude Habimana", "Male", 21, 1),
    (2, "24RP00002", "Aline Uwase", "Female", 19, 1),
    (3, "24RP00003", "Eric Niyonzima", "Male", 23, 2),
    (4, "24RP00004", "Diane Mukamana", "Female", 22, 2),
    (5, "24RP00005", "Patrick Mugisha", "Male", 26, 3),
    (6, "24RP00006", "Grace Ingabire", "Female", 20, 3),
    (7, "24RP00007", "Kevin Nshimiyimana", "Male", 24, 4),
    (8, "24RP00008", "Sandrine Umutoni", "Female", 18, 4),
    (9, "24RP00009", "Olivier Hakizimana", "Male", 25, 5),
    (10, "24RP00010", "Claudine Iradukunda", "Female", 21, 5),
    (11, "24RP00011", "Emmanuel Bizimana", "Male", 27, 1),
    (12, "24RP00012", "Josiane Uwimana", "Female", 22, 2),
    (13, "24RP00013", "Fabrice Ndayisaba", "Male", 20, 3),
    (14, "24RP00014", "Divine Mutoni", "Female", 23, 4),
    (15, "24RP00015", "Yves Manzi", "Male", 19, 5),
    (16, "24RP00016", "Chantal Nyirahabimana", "Female", 24, 1),
    (17, "24RP00017", "Samuel Twagirayezu", "Male", 28, 2),
    (18, "24RP00018", "Esther Uwamahoro", "Female", 21, 3),
    (19, "24RP00019", "David Kwizera", "Male", 22, 4),
    (20, "24RP00020", "Ange Keza", "Female", 25, 5),
]

# Marks per student, in the same order as MODULES
_MARKS = {
    1: (78, 85, 69),   2: (65, 72, 58),   3: (88, 91, 84),   4: (55, 60, 62),
    5: (70, 68, 75),   6: (92, 87, 90),   7: (45, 52, 60),   8: (73, 79, 81),
    9: (61, 58, 66),  10: (84, 76, 88),  11: (50, 64, 57),  12: (95, 89, 93),
    13: (67, 71, 74), 14: (80, 83, 77),  15: (58, 49, 63),  16: (76, 82, 70),
    17: (63, 69, 55), 18: (89, 94, 86),  19: (71, 66, 79),  20: (54, 61, 68),
}

# (result_id, student_id, module_name, marks) -> 3 results per student = 60
RESULTS = []
_rid = 1
for _sid in range(1, 21):
    for _module, _mark in zip(MODULES, _MARKS[_sid]):
        RESULTS.append((_rid, _sid, _module, _mark))
        _rid += 1

# (payment_id, student_id, amount_paid, payment_date)
# Students 4, 8, 12 and 17 have NOT paid anything (used in Q4e / Q9e).
PAYMENTS = [
    (1, 1, 150000, "2026-01-15"),
    (2, 1, 150000, "2026-04-10"),
    (3, 2, 100000, "2026-01-20"),
    (4, 3, 200000, "2026-01-22"),
    (5, 5, 50000, "2026-02-01"),
    (6, 5, 50000, "2026-05-03"),
    (7, 6, 300000, "2026-01-18"),
    (8, 7, 120000, "2026-02-11"),
    (9, 9, 150000, "2026-02-14"),
    (10, 10, 80000, "2026-01-25"),
    (11, 10, 100000, "2026-04-28"),
    (12, 11, 250000, "2026-03-02"),
    (13, 13, 140000, "2026-02-19"),
    (14, 14, 150000, "2026-01-30"),
    (15, 14, 50000, "2026-05-12"),
    (16, 15, 60000, "2026-03-08"),
    (17, 16, 300000, "2026-01-16"),
    (18, 18, 100000, "2026-02-05"),
    (19, 18, 30000, "2026-05-20"),
    (20, 19, 200000, "2026-03-15"),
    (21, 20, 149000, "2026-02-27"),
]
