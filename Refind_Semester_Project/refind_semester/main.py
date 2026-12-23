"""Refind: a classroom-friendly Tkinter desktop application."""
import tkinter as tk
from tkinter import ttk, messagebox, font
from datetime import date
import sqlite3
import database as db

# 1. Application settings. Change this value to another installed font.
PREFERRED_FONT = 'Inter'
BG = '#F6F5FA'
WHITE = '#FFFFFF'
INK = '#211E2C'
MUTED = '#696578'
BORDER = '#E3E0EB'
PRIMARY = '#6544D7'
PALE = '#EDE8FF'
GREEN = '#08795D'


# 2. Small helpers for ordinary Tkinter widgets.
def label(parent, text, size=11, bold=False, color=INK, bg=WHITE):
    weight = 'bold' if bold else 'normal'
    return tk.Label(parent, text=text, font=(FONT, size, weight), fg=color, bg=bg,
                    anchor='w', justify='left')


def button(parent, text, action, primary=False):
    background = PRIMARY if primary else WHITE
    foreground = WHITE if primary else PRIMARY
    return tk.Button(parent, text=text, command=action, bg=background, fg=foreground,
                     activebackground=PALE, activeforeground=PRIMARY, font=(FONT, 10, 'bold'),
                     relief='flat', bd=0, padx=13, pady=8, cursor='hand2',
                     highlightthickness=1, highlightbackground=PRIMARY if primary else BORDER)


def panel(parent):
    return tk.Frame(parent, bg=WHITE, highlightthickness=1, highlightbackground=BORDER, highlightcolor=BORDER)


def clear_page(title, subtitle, active):
    for child in content.winfo_children():
        child.destroy()
    for name in nav_buttons:
        nav_buttons[name].configure(bg=PALE if name == active else WHITE)
    footer_text.set('Ready')
    label(content, title, 21, True, bg=BG).pack(anchor='w')
    label(content, subtitle, 10, color=MUTED, bg=BG).pack(anchor='w', pady=(3, 12))


def make_table(parent, columns, headings, widths, height=8):
    # A real ttk.Treeview, not a custom drawing or a web component.
    frame = tk.Frame(parent, bg=WHITE)
    frame.pack(fill='both', expand=True)
    tree = ttk.Treeview(frame, columns=columns, show='headings', height=height, selectmode='browse')
    for i in range(len(columns)):
        tree.heading(columns[i], text=headings[i], anchor='w')
        tree.column(columns[i], width=widths[i], minwidth=45, anchor='w')
    scroll = ttk.Scrollbar(frame, orient='vertical', command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side='right', fill='y')
    tree.pack(side='left', fill='both', expand=True)
    tree.tag_configure('lost', background='#FFFAF1')
    tree.tag_configure('found', background='#F3F7FF')
    tree.tag_configure('matched', background='#F6F3FF')
    tree.tag_configure('claimed', background='#FDF4FA')
    tree.tag_configure('returned', background='#F0FAF6')
    return tree


def fill_report_table(tree, records, compact=False):
    for row in tree.get_children():
        tree.delete(row)
    for report in records:
        if compact:
            values = (report['id'], report['item_name'], report['report_type'].title(), report['status'].title())
        else:
            values = (report['id'], report['item_name'], report['category'], report['report_type'].title(),
                      report['location'], report['incident_date'], report['status'].title())
        tree.insert('', 'end', values=values, tags=(report['status'],))


def selected_id(tree):
    selected = tree.selection()
    if not selected:
        messagebox.showinfo('Select a record', 'Please select a row in the table.')
        return None
    return int(tree.item(selected[0], 'values')[0])


def report_text(report):
    return (f"Report #{report['id']}  |  {report['report_type'].title()}  |  {report['status'].title()}\n\n"
            f"Item: {report['item_name']}\nCategory: {report['category']}\n"
            f"Location: {report['location']}\nIncident: {report['incident_date']} {report['incident_time'] or ''}\n"
            f"Reporter: {report['reporter_name']}\nContact: {report['contact']}\n"
            f"Description: {report['description'] or 'Not provided'}\nRegistered: {report['created_at']}")


def view_report(tree):
    report_id = selected_id(tree)
    if report_id is not None:
        messagebox.showinfo('Report details', report_text(db.get_report(report_id)))


def dashboard_details(event=None):
    view_report(recent_tree)


def show_error(error):
    # Roll back any uncommitted write after a database error.
    db.connection.rollback()
    messagebox.showerror('Unable to complete action', str(error))


# 3. Dashboard page.
def show_overview():
    global recent_tree
    clear_page('Workspace overview', 'Manage reports, compare possible matches and track item recovery.', 'Overview')
    stats = db.dashboard_counts()
    cards = tk.Frame(content, bg=BG)
    cards.pack(fill='x', pady=(0, 12))
    data = [('All reports', stats['total'], 'Registered incidents', PRIMARY),
            ('Open lost', stats['open_lost'], 'Awaiting a match', '#A56316'),
            ('In custody', stats['custody'], 'Found, not yet returned', '#275FB2'),
            ('Returned', stats['returned'], 'Completed handovers', GREEN)]
    for i in range(4):
        cards.columnconfigure(i, weight=1, uniform='card')
        card = panel(cards)
        card.grid(row=0, column=i, sticky='nsew', padx=(0, 10 if i < 3 else 0))
        tk.Frame(card, bg=data[i][3], height=3).pack(fill='x')
        label(card, data[i][0], 11, True, data[i][3]).pack(anchor='w', padx=15, pady=(7, 1))
        label(card, str(data[i][1]), 24, True).pack(anchor='w', padx=15)
        label(card, data[i][2], 9, color=MUTED).pack(anchor='w', padx=15, pady=(2, 9))
    lower = tk.Frame(content, bg=BG)
    lower.pack(fill='both', expand=True)
    lower.columnconfigure(0, weight=3, uniform='bottom')
    lower.columnconfigure(1, weight=2, uniform='bottom')
    lower.rowconfigure(0, weight=1)
    recent = panel(lower)
    recent.grid(row=0, column=0, sticky='nsew', padx=(0, 12))
    head = tk.Frame(recent, bg=WHITE)
    head.pack(fill='x', padx=14, pady=12)
    label(head, 'Recent reports', 14, True).pack(side='left')
    button(head, 'View all', show_reports).pack(side='right')
    table_area = tk.Frame(recent, bg=WHITE)
    table_area.pack(fill='both', expand=True, padx=14, pady=(0, 8))
    recent_tree = make_table(table_area, ('id','item','type','status'), ('ID','Item name','Type','Status'), (50,190,75,90))
    fill_report_table(recent_tree, db.get_reports()[:8], True)
    recent_tree.bind('<Double-1>', dashboard_details)
    label(recent, 'Double-click a report to see its details.', 9, color=MUTED).pack(side='bottom', anchor='w', padx=14, pady=(0, 9), before=table_area)
    side = panel(lower)
    side.grid(row=0, column=1, sticky='nsew')
    button(side, 'Open match center', show_matching, True).pack(side='bottom', fill='x', padx=16, pady=(4, 12))
    label(side, 'Needs attention', 13, True).pack(anchor='w', padx=16, pady=(12, 3))
    label(side, 'Next steps in the recovery workflow', 10, color=MUTED).pack(anchor='w', padx=16, pady=(0, 8))
    attention = [('Suggested matches', len(db.suggested_matches())),
                 ('Awaiting ownership verification', stats['awaiting_claim']),
                 ('Ready for return', stats['ready_to_return'])]
    for text, count in attention:
        row = tk.Frame(side, bg=WHITE)
        row.pack(fill='x', padx=16, pady=4)
        label(row, text, 10, True).pack(side='left')
        label(row, str(count), 13, True, PRIMARY).pack(side='right')
        tk.Frame(side, bg=BORDER, height=1).pack(fill='x', padx=16)
    label(side, 'Recovery rate', 12, True).pack(anchor='w', padx=16, pady=(12, 3))
    found_total = stats['custody'] + stats['returned']
    rate = round(stats['returned'] / found_total * 100) if found_total else 0
    label(side, f'{rate}% of found items returned', 10, color=GREEN).pack(anchor='w', padx=16)
    ttk.Progressbar(side, maximum=100, value=rate, style='Recovery.Horizontal.TProgressbar').pack(fill='x', padx=16, pady=(6, 9))


# 4. Reports page: display, search, filter, edit and delete.
def show_reports():
    global search_entry, type_filter, status_filter, category_filter, reports_tree
    clear_page('Item reports', 'Search and manage lost and found records.', 'Reports')
    card = panel(content)
    card.pack(fill='both', expand=True)
    filters = tk.Frame(card, bg=WHITE)
    filters.pack(fill='x', padx=16, pady=(15, 10))
    label(filters, 'Search', 10, True).grid(row=0, column=0, sticky='w')
    search_entry = ttk.Entry(filters, width=24)
    search_entry.grid(row=1, column=0, sticky='ew', padx=(0, 10))
    filters.columnconfigure(0, weight=1)
    label(filters, 'Type', 10, True).grid(row=0, column=1, sticky='w')
    type_filter = ttk.Combobox(filters, values=('All','lost','found'), state='readonly', width=9)
    type_filter.set('All')
    type_filter.grid(row=1, column=1, padx=(0, 10))
    label(filters, 'Status', 10, True).grid(row=0, column=2, sticky='w')
    status_filter = ttk.Combobox(filters, values=('All',) + db.STATUSES, state='readonly', width=10)
    status_filter.set('All')
    status_filter.grid(row=1, column=2, padx=(0, 10))
    label(filters, 'Category', 10, True).grid(row=0, column=3, sticky='w')
    category_filter = ttk.Combobox(filters, values=('All',) + db.CATEGORIES, state='readonly', width=12)
    category_filter.set('All')
    category_filter.grid(row=1, column=3, padx=(0, 10))
    button(filters, 'Apply', refresh_reports, True).grid(row=1, column=4, padx=(0, 5))
    button(filters, 'Reset', reset_filters).grid(row=1, column=5)
    search_entry.bind('<Return>', refresh_reports)
    table_area = tk.Frame(card, bg=WHITE)
    table_area.pack(fill='both', expand=True, padx=16, pady=(4, 8))
    reports_tree = make_table(table_area, ('id','item','category','type','location','date','status'),
        ('ID','Item name','Category','Type','Location','Incident date','Status'), (50,180,115,75,155,110,95), 10)
    reports_tree.bind('<Double-1>', reports_details)
    actions = tk.Frame(card, bg=WHITE)
    actions.pack(side='bottom', fill='x', padx=16, pady=(4, 12), before=table_area)
    button(actions, 'View details', reports_details).pack(side='left', padx=(0, 8))
    button(actions, 'Edit report', edit_selected).pack(side='left', padx=(0, 8))
    button(actions, 'Delete open report', delete_selected).pack(side='left')
    label(actions, 'Only open reports can be edited or deleted.', 9, color=MUTED).pack(side='right')
    refresh_reports()


def refresh_reports(event=None):
    records = db.get_reports(search_entry.get().strip(), type_filter.get(), status_filter.get(), category_filter.get())
    fill_report_table(reports_tree, records)
    footer_text.set(f'{len(records)} report(s) shown')


def reset_filters():
    search_entry.delete(0, 'end')
    type_filter.set('All')
    status_filter.set('All')
    category_filter.set('All')
    refresh_reports()


def reports_details(event=None):
    view_report(reports_tree)


def edit_selected():
    report_id = selected_id(reports_tree)
    if report_id is not None:
        if db.get_report(report_id)['status'] not in ('lost', 'found'):
            messagebox.showwarning('Locked report', 'Only open reports can be edited.')
        else:
            show_report_form(report_id)


def delete_selected():
    report_id = selected_id(reports_tree)
    if report_id is not None and messagebox.askyesno('Delete report', 'Permanently delete this open report?'):
        try:
            db.delete_report(report_id)
            refresh_reports()
            footer_text.set('Report deleted')
        except (ValueError, sqlite3.Error) as error:
            show_error(error)


# 5. Report registration form. The same form is reused for editing.
def form_field(parent, text, row, column):
    label(parent, text, 10, True).grid(row=row, column=column, sticky='w', padx=12, pady=(5, 3))
    entry = ttk.Entry(parent)
    entry.grid(row=row + 1, column=column, sticky='ew', padx=12, pady=(0, 3), ipady=0)
    return entry


def show_report_form(report_id=None):
    global editing_id, item_entry, category_box, report_type, location_entry, date_entry
    global time_entry, name_entry, contact_entry, description_entry
    editing_id = report_id
    clear_page('New report' if report_id is None else 'Edit report',
               'Record the incident details and the person who reported it. Fields marked * are required.', 'Reports')
    card = panel(content)
    card.pack(fill='both', expand=True)
    form = tk.Frame(card, bg=WHITE)
    form.pack(fill='x', padx=12, pady=8)
    form.columnconfigure(0, weight=1, uniform='field')
    form.columnconfigure(1, weight=1, uniform='field')
    label(form, '01  /  Item information', 13, True, PRIMARY).grid(row=0, column=0, columnspan=2, sticky='w', padx=12)
    item_entry = form_field(form, 'Item name *', 1, 0)
    label(form, 'Category *', 10, True).grid(row=1, column=1, sticky='w', padx=12, pady=(5, 3))
    category_box = ttk.Combobox(form, values=db.CATEGORIES, state='readonly')
    category_box.grid(row=2, column=1, sticky='ew', padx=12, pady=(0, 3), ipady=0)
    category_box.set('Other')
    label(form, 'Report type *', 10, True).grid(row=3, column=0, sticky='w', padx=12, pady=(5, 3))
    choices = tk.Frame(form, bg=WHITE)
    choices.grid(row=4, column=0, sticky='w', padx=12)
    report_type = tk.StringVar(value='lost')
    tk.Radiobutton(choices, text='Lost item', variable=report_type, value='lost', bg=WHITE, fg=INK,
                   activebackground=WHITE, selectcolor=WHITE, font=(FONT, 11)).pack(side='left', padx=(0, 18))
    tk.Radiobutton(choices, text='Found item', variable=report_type, value='found', bg=WHITE, fg=INK,
                   activebackground=WHITE, selectcolor=WHITE, font=(FONT, 11)).pack(side='left')
    location_entry = form_field(form, 'Incident location *', 3, 1)
    date_entry = form_field(form, 'Incident date *  (YYYY-MM-DD)', 5, 0)
    date_entry.insert(0, date.today().isoformat())
    time_entry = form_field(form, 'Incident time  (HH:MM, optional)', 5, 1)
    label(form, '02  /  Reporter information', 13, True, PRIMARY).grid(row=7, column=0, columnspan=2, sticky='w', padx=12, pady=(8, 0))
    name_entry = form_field(form, 'Reporter name *', 8, 0)
    contact_entry = form_field(form, 'Contact number or email *', 8, 1)
    label(form, 'Item description / identifying features', 10, True).grid(row=10, column=0, columnspan=2, sticky='w', padx=12, pady=(5, 3))
    description_entry = tk.Text(form, height=2, font=(FONT, 10), fg=INK, relief='solid', bd=1, highlightthickness=0, wrap='word', padx=6, pady=5)
    description_entry.grid(row=11, column=0, columnspan=2, sticky='ew', padx=12)
    if report_id is not None:
        r = db.get_report(report_id)
        item_entry.insert(0, r['item_name'])
        category_box.set(r['category'])
        report_type.set(r['report_type'])
        location_entry.insert(0, r['location'])
        date_entry.delete(0, 'end')
        date_entry.insert(0, r['incident_date'])
        time_entry.insert(0, r['incident_time'] or '')
        name_entry.insert(0, r['reporter_name'])
        contact_entry.insert(0, r['contact'])
        description_entry.insert('1.0', r['description'] or '')
    actions = tk.Frame(card, bg=WHITE)
    actions.pack(side='bottom', fill='x', padx=24, pady=(3, 10), before=form)
    button(actions, 'Save report', save_report, True).pack(side='right')
    button(actions, 'Cancel', show_reports).pack(side='right', padx=10)
    item_entry.focus_set()


def save_report():
    item = item_entry.get().strip()
    category = category_box.get()
    kind = report_type.get()
    location = location_entry.get().strip()
    day = date_entry.get().strip()
    time = time_entry.get().strip()
    name = name_entry.get().strip()
    contact = contact_entry.get().strip()
    description = description_entry.get('1.0', 'end').strip()
    try:
        if editing_id is None:
            db.add_report(item, category, kind, location, day, time, name, contact, description)
        else:
            db.update_report(editing_id, item, category, kind, location, day, time, name, contact, description)
        show_reports()
        footer_text.set('Report saved successfully')
    except (ValueError, sqlite3.Error) as error:
        show_error(error)


# 6. Matching page. Suggestions are optional; manual selection is always possible.
def show_matching():
    global suggestions_tree, lost_box, found_box, comparison_label
    clear_page('Match center', 'Compare open reports. Confirm a pair only after reviewing its details.', 'Matches')
    upper = panel(content)
    upper.pack(fill='both', expand=True, pady=(0, 12))
    label(upper, 'Suggested pairs', 14, True).pack(anchor='w', padx=15, pady=(12, 3))
    label(upper, 'Same category and similar item names. Double-click a suggestion to select it below.', 10, color=MUTED).pack(anchor='w', padx=15, pady=(0, 10))
    area = tk.Frame(upper, bg=WHITE)
    area.pack(fill='both', expand=True, padx=15, pady=(0, 12))
    suggestions_tree = make_table(area, ('lid','lost','fid','found','category'),
                                  ('Lost ID','Lost item','Found ID','Found item','Category'), (65,180,75,180,110), 4)
    for r in db.suggested_matches():
        suggestions_tree.insert('', 'end', values=(r['lost_id'], r['lost_item'], r['found_id'], r['found_item'], r['category']))
    suggestions_tree.bind('<Double-1>', use_suggestion)
    lower = panel(content)
    lower.pack(fill='x')
    label(lower, 'Confirm a match', 14, True).pack(anchor='w', padx=15, pady=(12, 6))
    fields = tk.Frame(lower, bg=WHITE)
    fields.pack(fill='x', padx=15)
    fields.columnconfigure(0, weight=1, uniform='choice')
    fields.columnconfigure(1, weight=1, uniform='choice')
    label(fields, 'Lost report', 10, True).grid(row=0, column=0, sticky='w')
    label(fields, 'Found report', 10, True).grid(row=0, column=1, sticky='w', padx=(12, 0))
    lost_values = []
    found_values = []
    for r in db.get_reports(status='lost'):
        lost_values.append(f"{r['id']} | {r['item_name']}")
    for r in db.get_reports(status='found'):
        found_values.append(f"{r['id']} | {r['item_name']}")
    lost_box = ttk.Combobox(fields, values=lost_values, state='readonly')
    found_box = ttk.Combobox(fields, values=found_values, state='readonly')
    lost_box.grid(row=1, column=0, sticky='ew', pady=4)
    found_box.grid(row=1, column=1, sticky='ew', padx=(12, 0), pady=4)
    lost_box.bind('<<ComboboxSelected>>', preview_pair)
    found_box.bind('<<ComboboxSelected>>', preview_pair)
    comparison_label = label(lower, 'Select two reports to compare their location and date.', 10, color=MUTED)
    comparison_label.pack(anchor='w', padx=15, pady=8)
    actions = tk.Frame(lower, bg=WHITE)
    actions.pack(fill='x', padx=15, pady=(0, 12))
    button(actions, 'Review full details', review_pair).pack(side='left')
    button(actions, 'Confirm match', save_match, True).pack(side='right')


def chosen_pair():
    if not lost_box.get() or not found_box.get():
        raise ValueError('Select one lost report and one found report.')
    return int(lost_box.get().split(' | ')[0]), int(found_box.get().split(' | ')[0])


def use_suggestion(event=None):
    selected = suggestions_tree.selection()
    if selected:
        values = suggestions_tree.item(selected[0], 'values')
        for option in lost_box['values']:
            if option.split(' | ')[0] == str(values[0]):
                lost_box.set(option)
        for option in found_box['values']:
            if option.split(' | ')[0] == str(values[2]):
                found_box.set(option)
        preview_pair()


def preview_pair(event=None):
    if lost_box.get() and found_box.get():
        lost_id, found_id = chosen_pair()
        l = db.get_report(lost_id)
        f = db.get_report(found_id)
        comparison_label.configure(text=f"Lost: {l['location']}  ({l['incident_date']})\nFound: {f['location']}  ({f['incident_date']})", wraplength=830)


def review_pair():
    try:
        lost_id, found_id = chosen_pair()
        messagebox.showinfo('Compare reports', report_text(db.get_report(lost_id)) + '\n\n' + report_text(db.get_report(found_id)))
    except ValueError as error:
        show_error(error)


def save_match():
    try:
        lost_id, found_id = chosen_pair()
        if messagebox.askyesno('Confirm match', 'Link these reports? Review identifying details before confirming.'):
            db.confirm_match(lost_id, found_id)
            show_recovery()
            footer_text.set('Match confirmed. Ownership verification is required.')
    except (ValueError, sqlite3.Error) as error:
        show_error(error)


# 7. Recovery page: ownership verification and physical return.
def show_recovery():
    global recovery_tree
    clear_page('Claims & returns', 'Verify the owner, then record the physical handover.', 'Recovery')
    card = panel(content)
    card.pack(fill='both', expand=True)
    label(card, 'Confirmed matches', 14, True).pack(anchor='w', padx=15, pady=(15, 4))
    label(card, 'Matched = awaiting verification  |  Claimed = ready for return  |  Returned = completed', 10, color=MUTED).pack(anchor='w', padx=15, pady=(0, 12))
    area = tk.Frame(card, bg=WHITE)
    area.pack(fill='both', expand=True, padx=15)
    recovery_tree = make_table(area, ('id','lost','found','status','claimant'), ('Match ID','Lost item','Found item','Status','Verified owner'), (75,190,190,105,150))
    for r in db.get_matches():
        recovery_tree.insert('', 'end', values=(r['id'], r['lost_item'], r['found_item'], r['status'].title(), r['claimant_name'] or '-'), tags=(r['status'],))
    recovery_tree.bind('<Double-1>', recovery_details)
    actions = tk.Frame(card, bg=WHITE)
    actions.pack(side='bottom', fill='x', padx=15, pady=12, before=area)
    button(actions, 'View details', recovery_details).pack(side='left', padx=(0, 8))
    button(actions, 'Cancel match', cancel_selected_match).pack(side='left')
    button(actions, 'Mark returned', return_selected, True).pack(side='right')
    button(actions, 'Verify ownership', open_claim_form).pack(side='right', padx=8)


def recovery_details(event=None):
    match_id = selected_id(recovery_tree)
    if match_id is not None:
        m = db.get_match(match_id)
        lost = db.get_report(m['lost_report_id'])
        found = db.get_report(m['found_report_id'])
        messagebox.showinfo('Match details', f"Match #{m['id']}\nLost #{lost['id']}: {lost['item_name']}\nFound #{found['id']}: {found['item_name']}\n"
            f"Matched: {m['matched_at']}\nVerified owner: {m['claimant_name'] or '-'}\nContact: {m['claimant_contact'] or '-'}\n"
            f"Evidence: {m['verification_note'] or '-'}\nVerified: {m['claimed_at'] or '-'}\nReturned: {m['returned_at'] or '-'}")


def cancel_selected_match():
    match_id = selected_id(recovery_tree)
    if match_id is not None and messagebox.askyesno('Cancel match', 'Unlink these two reports? This is allowed only before verification.'):
        try:
            db.cancel_match(match_id)
            show_recovery()
            footer_text.set('Match cancelled. Both reports are open again.')
        except (ValueError, sqlite3.Error) as error:
            show_error(error)


def open_claim_form():
    global claim_match_id, claimant_entry, claim_contact_entry, evidence_entry
    match_id = selected_id(recovery_tree)
    if match_id is None:
        return
    m = db.get_match(match_id)
    if m['claimed_at'] is not None:
        messagebox.showwarning('Already verified', 'Ownership for this match has already been verified.')
        return
    claim_match_id = match_id
    clear_page('Verify ownership', f'Match #{match_id}: record evidence supplied by the claimant.', 'Recovery')
    card = panel(content)
    card.pack(fill='both', expand=True)
    form = tk.Frame(card, bg=WHITE)
    form.pack(fill='x', padx=16, pady=14)
    form.columnconfigure(0, weight=1)
    form.columnconfigure(1, weight=1)
    claimant_entry = form_field(form, 'Claimant name *', 0, 0)
    claim_contact_entry = form_field(form, 'Claimant contact *', 0, 1)
    label(form, 'Verification evidence *', 10, True).grid(row=2, column=0, columnspan=2, sticky='w', padx=12, pady=(14, 5))
    evidence_entry = tk.Text(form, height=5, font=(FONT, 11), fg=INK, wrap='word', relief='solid', bd=1, padx=6, pady=5)
    evidence_entry.grid(row=3, column=0, columnspan=2, sticky='ew', padx=12)
    label(card, 'Example: the claimant correctly describes a hidden mark or unique contents.', 10, color=MUTED).pack(anchor='w', padx=28, pady=5)
    actions = tk.Frame(card, bg=WHITE)
    actions.pack(fill='x', padx=28, pady=14)
    button(actions, 'Cancel', show_recovery).pack(side='left')
    button(actions, 'Confirm verification', save_claim, True).pack(side='right')


def save_claim():
    try:
        db.verify_claim(claim_match_id, claimant_entry.get().strip(), claim_contact_entry.get().strip(), evidence_entry.get('1.0', 'end').strip())
        show_recovery()
        footer_text.set('Ownership verified. Item is ready for return.')
    except (ValueError, sqlite3.Error) as error:
        show_error(error)


def return_selected():
    match_id = selected_id(recovery_tree)
    if match_id is not None and messagebox.askyesno('Record handover', 'Has the physical item been handed to its verified owner?'):
        try:
            db.return_item(match_id)
            show_recovery()
            footer_text.set('Item returned successfully')
        except (ValueError, sqlite3.Error) as error:
            show_error(error)


def close_app():
    db.connection.close()
    root.destroy()


# 8. Start the application directly. No classes or __name__ condition needed.
db.initialize_database()
root = tk.Tk()
root.title('Refind | Campus Lost and Found Management System')
root.geometry('1160x780')
root.minsize(1000, 720)
root.configure(bg=BG)
root.protocol('WM_DELETE_WINDOW', close_app)

# Use the chosen font only if Tkinter recognizes it.
installed_fonts = font.families(root)
FONT = 'TkDefaultFont'
for family in (PREFERRED_FONT, 'Roboto', 'DejaVu Sans'):
    if family in installed_fonts:
        FONT = family
        break
font.nametofont('TkDefaultFont').configure(family=FONT, size=10)
font.nametofont('TkTextFont').configure(family=FONT, size=10)
root.option_add('*Font', (FONT, 10))
style = ttk.Style(root)
style.theme_use('clam')
style.configure('TEntry', padding=3, fieldbackground=WHITE, foreground=INK, bordercolor=BORDER, lightcolor=WHITE, darkcolor=WHITE)
style.configure('TCombobox', padding=3, fieldbackground=WHITE, foreground=INK, background=WHITE, bordercolor=BORDER, lightcolor=WHITE, darkcolor=WHITE)
style.map('TCombobox', fieldbackground=[('readonly', WHITE)], selectbackground=[('readonly', WHITE)], selectforeground=[('readonly', INK)])
style.configure('Vertical.TScrollbar', background='#DDD9E9', troughcolor='#F5F3F9', bordercolor=BORDER, arrowcolor=MUTED, lightcolor='#DDD9E9', darkcolor='#DDD9E9')
style.configure('Treeview', font=(FONT, 10), rowheight=30, background=WHITE, fieldbackground=WHITE, foreground=INK, borderwidth=0, bordercolor=BORDER, lightcolor=WHITE, darkcolor=WHITE)
style.configure('Treeview.Heading', font=(FONT, 10, 'bold'), background='#F0EEF6', foreground=MUTED, padding=(7, 6), relief='flat')
style.map('Treeview', background=[('selected', PALE)], foreground=[('selected', PRIMARY)])
style.configure('Recovery.Horizontal.TProgressbar', background=GREEN, troughcolor=BORDER, borderwidth=0)

header = tk.Frame(root, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
header.pack(fill='x')
brand = tk.Frame(header, bg=WHITE)
brand.pack(side='left', padx=25, pady=6)
label(brand, 'refind.', 19, True, PRIMARY).pack(anchor='w')
label(brand, 'CAMPUS LOST & FOUND', 8, True, MUTED).pack(anchor='w')
button(header, '+ New report', show_report_form, True).pack(side='right', padx=25, pady=12)
label(header, 'Administrator workspace', 10, color=MUTED).pack(side='right', padx=4)
nav = tk.Frame(root, bg=WHITE, highlightbackground=BORDER, highlightthickness=1)
nav.pack(fill='x')
nav_buttons = {}
for name, action in [('Overview', show_overview), ('Reports', show_reports), ('Matches', show_matching), ('Recovery', show_recovery)]:
    b = button(nav, name, action)
    b.configure(highlightthickness=0)
    b.pack(side='left', padx=(22 if name == 'Overview' else 3, 0), pady=3)
    nav_buttons[name] = b
label(nav, date.today().strftime('%d %b %Y'), 10, color=MUTED).pack(side='right', padx=25)
footer = tk.Frame(root, bg=BG)
footer.pack(side='bottom', fill='x', padx=25, pady=(0, 9))
footer_text = tk.StringVar(value='Ready')
tk.Label(footer, textvariable=footer_text, bg=BG, fg=PRIMARY, font=(FONT, 10)).pack(side='left')
label(footer, 'Local SQLite  /  ' + FONT, 10, color=MUTED, bg=BG).pack(side='right')
content = tk.Frame(root, bg=BG)
content.pack(fill='both', expand=True, padx=25, pady=14)
show_overview()
root.mainloop()
