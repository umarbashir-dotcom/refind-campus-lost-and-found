"""SQLite operations for the Campus Lost and Found Management System."""
import sqlite3
import os
from datetime import date, datetime

# Store the database next to this file, regardless of the working directory.
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'refind.db')
connection = sqlite3.connect(DB_PATH)
connection.row_factory = sqlite3.Row
connection.execute('PRAGMA foreign_keys = ON')

CATEGORIES = ('Electronics', 'Documents', 'Accessories', 'Books', 'Bags', 'Other')
STATUSES = ('lost', 'found', 'matched', 'claimed', 'returned')


def initialize_database():
    connection.execute('''
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            category TEXT NOT NULL,
            report_type TEXT NOT NULL CHECK(report_type IN ('lost', 'found')),
            location TEXT NOT NULL,
            incident_date TEXT NOT NULL,
            incident_time TEXT,
            reporter_name TEXT NOT NULL,
            contact TEXT NOT NULL,
            description TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            status TEXT NOT NULL CHECK(status IN ('lost', 'found', 'matched', 'claimed', 'returned'))
        )
    ''')
    connection.execute('''
        CREATE TABLE IF NOT EXISTS matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lost_report_id INTEGER NOT NULL UNIQUE REFERENCES reports(id),
            found_report_id INTEGER NOT NULL UNIQUE REFERENCES reports(id),
            matched_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            claimant_name TEXT,
            claimant_contact TEXT,
            verification_note TEXT,
            claimed_at TEXT,
            returned_at TEXT,
            CHECK(lost_report_id <> found_report_id)
        )
    ''')
    connection.commit()


def validate_report(item, category, kind, location, day, time, name, contact):
    if not item or not location or not day or not name or not contact:
        raise ValueError('Please fill in all required fields.')
    if category not in CATEGORIES or kind not in ('lost', 'found'):
        raise ValueError('Choose a valid category and report type.')
    try:
        parsed = date.fromisoformat(day)
        if parsed.isoformat() != day:
            raise ValueError()
    except ValueError:
        raise ValueError('Enter the incident date as YYYY-MM-DD.')
    if parsed > date.today():
        raise ValueError('The incident date cannot be in the future.')
    if time:
        try:
            parsed_time = datetime.strptime(time, '%H:%M')
            if parsed_time.strftime('%H:%M') != time:
                raise ValueError()
        except ValueError:
            raise ValueError('Enter the incident time as HH:MM (24-hour).')


def add_report(item, category, kind, location, day, time, name, contact, description):
    validate_report(item, category, kind, location, day, time, name, contact)
    cursor = connection.execute('''
        INSERT INTO reports (item_name, category, report_type, location,
            incident_date, incident_time, reporter_name, contact, description, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (item, category, kind, location, day, time, name, contact, description, kind))
    connection.commit()
    return cursor.lastrowid


def get_report(report_id):
    return connection.execute('SELECT * FROM reports WHERE id = ?', (report_id,)).fetchone()


def update_report(report_id, item, category, kind, location, day, time, name, contact, description):
    validate_report(item, category, kind, location, day, time, name, contact)
    report = get_report(report_id)
    if report is None or report['status'] not in ('lost', 'found'):
        raise ValueError('Only open reports can be edited.')
    connection.execute('''
        UPDATE reports SET item_name=?, category=?, report_type=?, location=?,
            incident_date=?, incident_time=?, reporter_name=?, contact=?, description=?, status=?
        WHERE id=?
    ''', (item, category, kind, location, day, time, name, contact, description, kind, report_id))
    connection.commit()


def delete_report(report_id):
    report = get_report(report_id)
    if report is None or report['status'] not in ('lost', 'found'):
        raise ValueError('Only open reports can be deleted.')
    connection.execute('DELETE FROM reports WHERE id = ?', (report_id,))
    connection.commit()


def get_reports(search='', kind='All', status='All', category='All'):
    # LIKE searches for a substring; parameters keep user input out of SQL syntax.
    pattern = '%' + search + '%'
    return connection.execute('''
        SELECT * FROM reports
        WHERE (item_name LIKE ? OR location LIKE ? OR reporter_name LIKE ? OR CAST(id AS TEXT) = ?)
        AND (? = 'All' OR report_type = ?)
        AND (? = 'All' OR status = ?)
        AND (? = 'All' OR category = ?)
        ORDER BY id DESC
    ''', (pattern, pattern, pattern, search, kind, kind, status, status, category, category)).fetchall()


def suggested_matches():
    # Simple rule: same category and one item name contains the other.
    # The administrator must still compare the details and confirm the pair.
    return connection.execute('''
        SELECT l.id AS lost_id, l.item_name AS lost_item, l.location AS lost_location,
               f.id AS found_id, f.item_name AS found_item, f.location AS found_location,
               l.category
        FROM reports AS l JOIN reports AS f ON l.category = f.category
        WHERE l.report_type = 'lost' AND l.status = 'lost'
          AND f.report_type = 'found' AND f.status = 'found'
          AND (instr(lower(l.item_name), lower(f.item_name)) > 0
            OR instr(lower(f.item_name), lower(l.item_name)) > 0)
        ORDER BY l.id DESC, f.id DESC
    ''').fetchall()


def confirm_match(lost_id, found_id):
    lost = get_report(lost_id)
    found = get_report(found_id)
    if lost is None or found is None:
        raise ValueError('Both reports must exist.')
    if lost['report_type'] != 'lost' or lost['status'] != 'lost':
        raise ValueError('Select an open lost report.')
    if found['report_type'] != 'found' or found['status'] != 'found':
        raise ValueError('Select an open found report.')
    # All three changes must succeed together.
    try:
        cursor = connection.execute('INSERT INTO matches (lost_report_id, found_report_id) VALUES (?, ?)',
                                    (lost_id, found_id))
        connection.execute("UPDATE reports SET status='matched' WHERE id IN (?, ?)", (lost_id, found_id))
        connection.commit()
        return cursor.lastrowid
    except sqlite3.Error:
        connection.rollback()
        raise


def get_matches():
    return connection.execute('''
        SELECT m.*, l.item_name AS lost_item, f.item_name AS found_item, f.status
        FROM matches AS m
        JOIN reports AS l ON m.lost_report_id = l.id
        JOIN reports AS f ON m.found_report_id = f.id
        ORDER BY m.id DESC
    ''').fetchall()


def get_match(match_id):
    return connection.execute('SELECT * FROM matches WHERE id=?', (match_id,)).fetchone()


def cancel_match(match_id):
    match = get_match(match_id)
    if match is None or match['claimed_at'] is not None:
        raise ValueError('Only a match awaiting verification can be cancelled.')
    try:
        connection.execute('DELETE FROM matches WHERE id=?', (match_id,))
        connection.execute("UPDATE reports SET status='lost' WHERE id=?", (match['lost_report_id'],))
        connection.execute("UPDATE reports SET status='found' WHERE id=?", (match['found_report_id'],))
        connection.commit()
    except sqlite3.Error:
        connection.rollback()
        raise


def verify_claim(match_id, name, contact, note):
    match = get_match(match_id)
    if match is None or match['claimed_at'] is not None:
        raise ValueError('Choose a match that has not been verified.')
    if not name or not contact or not note:
        raise ValueError('Enter the claimant name, contact and verification evidence.')
    try:
        connection.execute('''
            UPDATE matches SET claimant_name=?, claimant_contact=?, verification_note=?,
                claimed_at=datetime('now', 'localtime') WHERE id=?
        ''', (name, contact, note, match_id))
        connection.execute("UPDATE reports SET status='claimed' WHERE id IN (?, ?)",
                           (match['lost_report_id'], match['found_report_id']))
        connection.commit()
    except sqlite3.Error:
        connection.rollback()
        raise


def return_item(match_id):
    match = get_match(match_id)
    if match is None or match['claimed_at'] is None or match['returned_at'] is not None:
        raise ValueError('Only verified, unreturned matches can be returned.')
    try:
        connection.execute("UPDATE matches SET returned_at=datetime('now', 'localtime') WHERE id=?", (match_id,))
        connection.execute("UPDATE reports SET status='returned' WHERE id IN (?, ?)",
                           (match['lost_report_id'], match['found_report_id']))
        connection.commit()
    except sqlite3.Error:
        connection.rollback()
        raise


def dashboard_counts():
    return connection.execute('''
        SELECT COUNT(*) AS total,
          COUNT(CASE WHEN status='lost' THEN 1 END) AS open_lost,
          COUNT(CASE WHEN report_type='found' AND status<>'returned' THEN 1 END) AS custody,
          COUNT(CASE WHEN report_type='found' AND status='returned' THEN 1 END) AS returned,
          COUNT(CASE WHEN report_type='found' AND status='matched' THEN 1 END) AS awaiting_claim,
          COUNT(CASE WHEN report_type='found' AND status='claimed' THEN 1 END) AS ready_to_return
        FROM reports
    ''').fetchone()
