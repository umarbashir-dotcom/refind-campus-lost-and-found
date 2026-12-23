"""Optional sample data. Run once in an empty database."""
import database as db
from datetime import date, timedelta

db.initialize_database()
if db.dashboard_counts()['total'] != 0:
    print('Database is not empty. No sample records were added.')
else:
    day = (date.today() - timedelta(days=2)).isoformat()
    data = [
        ('Black wallet', 'Accessories', 'lost', 'Main library', '09:30', 'Demo Student A', 'DEMO-001', 'Black wallet with a small mark.'),
        ('Black wallet', 'Accessories', 'found', 'Main library', '10:10', 'Demo Staff B', 'DEMO-002', 'Found beside the study desks.'),
        ('Blue backpack', 'Bags', 'lost', 'Computer lab', '', 'Demo Student C', 'DEMO-003', 'Contains notebooks.'),
        ('Scientific calculator', 'Electronics', 'found', 'Lecture hall', '12:15', 'Demo Staff D', 'DEMO-004', 'Stored at the department office.'),
        ('Student ID card', 'Documents', 'lost', 'Cafeteria', '', 'Demo Student E', 'DEMO-005', 'University ID.'),
        ('Student ID card', 'Documents', 'found', 'Cafeteria', '13:00', 'Demo Staff F', 'DEMO-006', 'Name printed on card.'),
        ('Data structures book', 'Books', 'lost', 'Library', '', 'Demo Student G', 'DEMO-007', 'Second edition.'),
        ('Data structures book', 'Books', 'found', 'Library', '', 'Demo Staff H', 'DEMO-008', 'Book has initials on cover.'),
        ('Key ring', 'Accessories', 'lost', 'Parking area', '', 'Demo Student I', 'DEMO-009', 'Three keys.'),
        ('Key ring', 'Accessories', 'found', 'Parking area', '', 'Demo Staff J', 'DEMO-010', 'Three keys on a ring.'),
    ]
    ids = []
    for item, category, kind, location, time, name, contact, description in data:
        ids.append(db.add_report(item, category, kind, location, day, time, name, contact, description))
    db.confirm_match(ids[4], ids[5])
    match_id = db.confirm_match(ids[6], ids[7])
    db.verify_claim(match_id, 'Demo Student G', 'DEMO-007', 'Correctly described the initials.')
    db.return_item(match_id)
    match_id = db.confirm_match(ids[8], ids[9])
    db.verify_claim(match_id, 'Demo Student I', 'DEMO-009', 'Correctly described all three keys.')
    print('Added 10 fictional reports. Start with python3 main.py.')
db.connection.close()
