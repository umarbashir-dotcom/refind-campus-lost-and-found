# Code walkthrough — Refind

The goal is to understand the code, not memorize every layout option. Begin with `database.py`, then read `main.py` in the order below. The app uses procedural programming; there are no user-defined classes, decorators or context managers.

## 1. Startup (bottom of main.py)

`import database as db` loads the database module and opens its SQLite connection. `db.initialize_database()` creates the two tables if they do not already exist. Then `root = tk.Tk()` creates the main window; `geometry()` and `minsize()` set its initial and minimum dimensions. The `ttk.Style` settings control the appearance of standard widgets. The header, navigation and content frame are created. `show_overview()` builds the first page. `root.mainloop()` starts Tkinter's event loop, which waits for user actions. Closing the window calls `close_app()` to close the database and destroy the window.

## 2. Layout and basic Tkinter widgets

- `Label`: displays text; `Entry`: collects short text; `Text`: accepts a longer description; `Radiobutton`: chooses lost/found; `StringVar`: stores the selected value.
- `Frame`: groups widgets. `pack()` is used for page sections; `grid()` is used for the two-column form. They are not mixed inside the same parent frame.
- `ttk.Combobox`: provides fixed dropdown choices. `ttk.Treeview`: displays database rows in columns. `Scrollbar`: scrolls the table. `messagebox`: shows confirmations, errors and record details.
- `label()`, `button()`, `panel()` and `make_table()` are ordinary functions that create standard widgets with consistent settings. No custom drawing is used.
- `clear_page()` destroys the previous page's widgets and adds a new heading. The header and navigation stay visible. Clicking a navigation button invokes a page function.
- `command=show_reports` passes the function to a button. `command=show_reports()` would call it immediately, which is not what we want.
- `bind('<Double-1>', reports_details)` invokes a function on a double click. The optional `event=None` lets the same function also be used by a button.
- A few widgets are declared `global` because a page-building function creates them and another callback needs to read them. This is a simple design for a small procedural app. Larger applications often organize state in classes instead.

## 3. Create and read records

Start with `show_report_form()` in `main.py`. It creates the form and assigns the `save_report` callback to the Save button. `save_report()` uses `.get()` to read each widget, `.strip()` to remove outside whitespace, and `db.add_report()` to save the data (or `db.update_report()` for editing).

In `database.py`, `validate_report()` checks required fields, category, type and date/time formats. `add_report()` runs an SQL INSERT. The final `status` argument is initially the same as `report_type`. `connection.commit()` saves the changes. `cursor.lastrowid` returns the new report ID.

The `?` symbols are SQL parameters. SQLite receives user values separately instead of joining user text into a query. This also handles quotes in names correctly.

`get_reports()` executes SELECT, uses LIKE with `%` for text matching, and filters by type, status and category. Passing `All` means that filter is disabled. `fetchall()` returns the query results. `connection.row_factory = sqlite3.Row` permits `report['item_name']` instead of a numeric index like `report[1]`.

In `fill_report_table()`, a loop removes the old Treeview rows and inserts the latest records. Selecting a row and using `tree.item(..., 'values')` obtains the ID. Edit and delete operations use that ID in a WHERE condition. Only open reports may be edited/deleted.

## 4. Matching logic

Read `suggested_matches()` in the database module. It joins the `reports` table to itself: `l` represents lost reports and `f` represents found reports. The join requires the same category. The WHERE conditions require open lost/found statuses and check whether either name occurs inside the other (case-insensitive via `lower()` and `instr()`). This is a simple rule, not AI. Location and incident date are shown for administrator review but are not part of the automatic suggestion rule.

`show_matching()` displays suggestions in a Treeview and open records in two dropdowns. The selected pair can be reviewed before confirmation. `confirm_match()` checks the roles and statuses, inserts one match row, and updates both reports to matched.

## 5. Claims and returns

`show_recovery()` lists confirmed matches. `open_claim_form()` collects the claimant's name, contact and verification evidence. `verify_claim()` saves those fields on the match record and updates both reports to claimed. `return_item()` rejects unverified/already returned matches; it records the handover time and updates both reports to returned. `cancel_match()` deletes an unverified match and reopens both reports.

Why update both reports? They represent the same recovery workflow after a match is confirmed. The original report_type remains separate. The `matches` table records their relationship. A single match can contain one lost and one found report, and unique foreign keys prevent duplicate links in each role. The app checks that each selected report is used in the correct role.

A `try/except` block catches errors. For actions with multiple database changes, `commit()` saves them as one transaction; `rollback()` undoes the uncommitted changes if a database operation fails. This prevents a match from being saved while only one report is updated. No Python context manager (`with`) is used.

## 6. Dashboard

`dashboard_counts()` uses `COUNT` with conditions to count reports in particular states. Returned counts physical items by counting only found reports in returned status, not both records. The recovery rate is returned found items divided by all found items (times 100); a zero-count check avoids division by zero.

## 7. Why do Python programs use if __name__ == '__main__'?

Python sets a module's special `__name__` variable to `'__main__'` when it is executed directly (`python main.py`). When imported, it is usually set to the module's name (`'main'` for `main.py`). A common pattern is:

```python
if __name__ == '__main__':
    main()
```

This prevents the startup code from running automatically when another file imports the module. It is not mandatory. Refind uses the direct approach you learned in class: startup statements appear at the end of `main.py`, outside any condition. That is perfectly workable for an application entry file, but importing `main.py` would open the GUI. Import `database.py` to use database functions instead. Note that this module opens a database connection on import, while table creation is explicitly called.

## 8. Short viva questions

**Why SQLite?** It stores data in a local file, requires no database server and works with Python's standard library.

**What is a primary key?** A unique identifier for a record (`reports.id`, `matches.id`).

**Why two foreign keys in matches?** Both reference reports.id, but one identifies the lost report and one identifies the found report.

**Why separate report_type and status?** Type describes the original incident; status describes recovery progress.

**What is the difference between matched and claimed?** Matched means two reports may describe the same item; claimed means the administrator has verified a claimant's ownership evidence.

**What happens if a claim is incorrect?** Do not verify it. The match stays in matched status and can be cancelled if the pair was wrong. This basic version does not retain rejected claims.

**Why use a Treeview instead of a list?** Treeview provides multiple named columns, headings and selectable rows suitable for tabular database records.

**What is mainloop()?** The Tkinter event loop that waits for and dispatches GUI events.

**Can this be used by multiple students online?** No. It is a local single-administrator desktop application.
