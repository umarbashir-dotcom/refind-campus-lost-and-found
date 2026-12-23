# Refind — Campus Lost and Found Management System

A semester project for Advanced Programming in Python. Refind is a local desktop application that helps a campus administrator manage lost and found reports, connect matching records, verify ownership and record item returns.

![Refind workspace](previews/overview.png)

## Features

- Register lost and found reports, including incident date, location, reporter and contact details.
- View, search, filter, edit and delete open reports using a standard `ttk.Treeview`.
- Suggest matches when item names contain one another and categories agree. Suggestions are not automatic proof of a match.
- Manually confirm or cancel a match before ownership verification.
- Record one verified claimant and the evidence supplied; confirm the physical handover.
- View dashboard counts, pending actions and item recovery rate.
- Store records locally in SQLite, using parameterized queries and foreign keys.

## Technology

Python 3.10+ (standard library only), Tkinter/ttk, SQLite. No web server, pip packages, custom widget framework or internet connection is required at runtime. The app is procedural: simple functions, conditions, loops and ordinary widgets, without application classes or decorators.

## Run on Ubuntu

```bash
sudo apt update
sudo apt install python3-tk fonts-roboto
```

Open a terminal in the project directory. If using Anaconda, either deactivate its base environment or use the explicit system Python path below.

Start with an empty database:

```bash
/usr/bin/python3 main.py
```

For a demonstration, run the sample-data script **before** opening the app (or after closing it, provided the database is empty):

```bash
/usr/bin/python3 demo_data.py
/usr/bin/python3 main.py
```

The script adds 10 fictional reports only when the database is empty. A new `refind.db` file is created beside `database.py`. Your records are saved automatically and remain available after restarting. Never delete your database unless you intend to erase its records.

### Font

The interface prefers **Inter**, then Roboto, then DejaVu Sans. To use another Google font, install it on your computer and edit `PREFERRED_FONT` at the top of `main.py`, for example `PREFERRED_FONT = 'Poppins'`. The application footer shows the font actually selected. `fonts-roboto` installs Roboto only; it does not install Inter or Poppins. The fonts themselves are not bundled.

## Project structure

```text
refind_semester/
├── main.py                  # Tkinter pages, form callbacks and app startup
├── database.py              # SQLite schema, queries and status transitions
├── demo_data.py             # Optional fictional records
├── README.md                # Setup and usage
├── .gitignore               # Excludes local databases and generated files
├── docs/
│   ├── Project_Proposal.docx
│   ├── ER_Diagram.png
│   ├── ER_Diagram.dot
│   └── CODE_GUIDE.md         # Step-by-step code explanation and viva notes
└── previews/                # Application screenshots with fictional data
```

## How it works

```text
Tkinter user interface (main.py)
    | button callbacks / input values
    v
Database functions (database.py)
    | SQL queries and commit()
    v
Local SQLite database (refind.db)
```

A lost report and a found report describe separate incidents. Their `report_type` remains lost or found during recovery. Their `status` changes when the administrator confirms a match, verifies ownership and records a return.

```text
Open lost report + Open found report
               |
        Confirm match
               v
            Matched
               |
       Verify ownership
               v
            Claimed
               |
        Record handover
               v
            Returned
```

An unverified match can be cancelled, returning the reports to their original open statuses. Matched, claimed and returned reports cannot be edited or deleted by the application.

## Database design

![Entity relationship diagram](docs/ER_Diagram.png)

`reports` stores each incident and current status. `matches` links exactly one lost report and one found report, using two foreign keys referencing `reports.id`. Each foreign key is unique. An open report need not belong to any match, and a report may participate in at most one confirmed match, in its appropriate role. A match also stores optional claimant details, verification evidence and the claim and return timestamps.

Incident date/time describes when an item was lost or found. Registration and workflow timestamps are recorded separately using the computer's local time.

## Demonstration checklist

1. Start with sample data and view the dashboard.
2. Add a lost report and a found report with the same name and category. Check that both appear in Reports.
3. Search for the item; try filtering by type and status.
4. Open Matches, double-click a suggested pair, review both reports and confirm the match.
5. In Recovery, select the confirmed match and try returning it before verification (it should be rejected).
6. Verify ownership with a fictional claimant and identifying evidence, then mark it returned.
7. Check the status of both reports and the dashboard's returned count. Close and reopen the app to verify persistence.
8. Test cancellation of an unverified match, invalid dates, and deletion of an open report.

## Screenshots

[Reports](previews/reports.png) · [Registration form](previews/registration.png) · [Match center](previews/matching.png) · [Claims & returns](previews/recovery.png) · [Ownership verification](previews/verification.png)

## Scope and limitations

This is a single-administrator, offline academic project. It does not include authentication, online student access, independent claim histories, image uploads, notifications or AI matching. There is one verified claimant per confirmed match; unsuccessful claims are not stored. Custody is represented by found items that have not yet been returned, not by a separate storage-management system. The database is not encrypted. Real personal details must not be published in a public repository. Keep the database private and use only fictional data in demonstrations.

## Documentation

- [Project proposal (Word)](docs/Project_Proposal.docx)
- [ER diagram](docs/ER_Diagram.png)
- [Code walkthrough and viva guide](docs/CODE_GUIDE.md)
