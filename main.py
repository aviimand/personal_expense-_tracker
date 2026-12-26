import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from database import create_table, connect_db
from datetime import date
from pathlib import Path
import hashlib
import secrets
import csv

# ==========================================
# INITIALIZATION
# ==========================================

create_table()

root = tk.Tk()
root.title("Personal Expense Tracker V3")
root.geometry("1200x800")
root.minsize(950, 650)

current_user = None
dark_mode = False

# ==========================================
# THEME
# ==========================================

def get_theme():

    if dark_mode:
        return {
            "bg": "#18212B",
            "card": "#263442",
            "fg": "#FFFFFF",
            "muted": "#B0BEC5",
            "entry": "#34495E"
        }

    return {
        "bg": "#F3F5F9",
        "card": "#FFFFFF",
        "fg": "#263238",
        "muted": "#607D8B",
        "entry": "#FFFFFF"
    }


# ==========================================
# PASSWORD SECURITY
# ==========================================

def hash_password(password):

    salt = secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        260000
    ).hex()

    return salt + "$" + hashed


def verify_password(password, stored):

    try:

        salt, old_hash = stored.split("$")

        new_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt.encode(),
            260000
        ).hex()

        return secrets.compare_digest(
            new_hash,
            old_hash
        )

    except ValueError:
        return False


# ==========================================
# DATABASE FUNCTIONS
# ==========================================

def get_summary():

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
        SUM(CASE WHEN transaction_type='Income'
        THEN amount ELSE 0 END),
        SUM(CASE WHEN transaction_type='Expense'
        THEN amount ELSE 0 END)

        FROM transactions
        WHERE user_id=?
    """, (current_user,))

    income, expense = cursor.fetchone()

    conn.close()

    income = income or 0
    expense = expense or 0

    return income, expense, income - expense


def get_transactions(search="", filter_type="All",
                     start_date="", end_date=""):

    conn = connect_db()
    cursor = conn.cursor()

    query = """
        SELECT id, title, amount, category,
        transaction_type, date

        FROM transactions
        WHERE user_id=?
    """

    params = [current_user]

    if search:

        query += """
            AND (title LIKE ? OR category LIKE ?)
        """

        params.extend([
            f"%{search}%",
            f"%{search}%"
        ])

    if filter_type != "All":

        query += " AND transaction_type=?"

        params.append(filter_type)

    if start_date:

        query += " AND date>=?"

        params.append(start_date)

    if end_date:

        query += " AND date<=?"

        params.append(end_date)

    query += " ORDER BY date DESC, id DESC"

    cursor.execute(query, params)

    records = cursor.fetchall()

    conn.close()

    return records


# ==========================================
# AUTHENTICATION
# ==========================================

def register_user(username, password):

    username = username.strip()

    if len(username) < 3:
        messagebox.showerror(
            "Invalid Username",
            "Username must contain at least 3 characters."
        )
        return False

    if len(password) < 8:
        messagebox.showerror(
            "Weak Password",
            "Password must contain at least 8 characters."
        )
        return False

    conn = connect_db()
    cursor = conn.cursor()

    try:

        cursor.execute("""
            INSERT INTO users(username, password_hash)
            VALUES (?, ?)
        """, (
            username,
            hash_password(password)
        ))

        user_id = cursor.lastrowid

        # Assign old transactions to first account only.

        cursor.execute("""
            SELECT COUNT(*) FROM users
        """)

        user_count = cursor.fetchone()[0]

        if user_count == 1:

            cursor.execute("""
                UPDATE transactions
                SET user_id=?
                WHERE user_id IS NULL
            """, (user_id,))

        conn.commit()
        conn.close()

        messagebox.showinfo(
            "Success",
            "Account created successfully!"
        )

        return True

    except Exception:

        conn.close()

        messagebox.showerror(
            "Registration Error",
            "Username already exists."
        )

        return False


def login_user(username, password):

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, password_hash
        FROM users
        WHERE username=?
    """, (username.strip(),))

    result = cursor.fetchone()

    conn.close()

    if result and verify_password(password, result[1]):

        global current_user

        current_user = result[0]

        return True

    return False


# ==========================================
# CLEAR WINDOW
# ==========================================

def clear_window():

    for widget in root.winfo_children():
        widget.destroy()


# ==========================================
# REGISTRATION SCREEN
# ==========================================

def registration_screen():

    clear_window()

    theme = get_theme()

    root.configure(bg=theme["bg"])

    frame = tk.Frame(
        root,
        bg=theme["card"],
        padx=45,
        pady=35
    )

    frame.place(
        relx=0.5,
        rely=0.5,
        anchor="center"
    )

    tk.Label(
        frame,
        text="CREATE ACCOUNT",
        font=("Arial", 23, "bold"),
        bg=theme["card"],
        fg=theme["fg"]
    ).pack(pady=15)

    tk.Label(
        frame,
        text="Username",
        bg=theme["card"],
        fg=theme["fg"]
    ).pack(anchor="w")

    username = tk.Entry(frame, width=35)
    username.pack(pady=8, ipady=6)

    tk.Label(
        frame,
        text="Password (minimum 8 characters)",
        bg=theme["card"],
        fg=theme["fg"]
    ).pack(anchor="w")

    password = tk.Entry(
        frame,
        width=35,
        show="*"
    )

    password.pack(pady=8, ipady=6)

    def create_account():

        if register_user(
            username.get(),
            password.get()
        ):

            login_screen()

    tk.Button(
        frame,
        text="REGISTER",
        command=create_account,
        bg="#2E7D32",
        fg="white",
        font=("Arial", 11, "bold"),
        width=25,
        pady=10
    ).pack(pady=15)

    tk.Button(
        frame,
        text="BACK TO LOGIN",
        command=login_screen
    ).pack()


# ==========================================
# LOGIN SCREEN
# ==========================================

def login_screen():

    clear_window()

    theme = get_theme()

    root.configure(bg=theme["bg"])

    frame = tk.Frame(
        root,
        bg=theme["card"],
        padx=45,
        pady=35
    )

    frame.place(
        relx=0.5,
        rely=0.5,
        anchor="center"
    )

    tk.Label(
        frame,
        text="PERSONAL EXPENSE TRACKER",
        font=("Arial", 21, "bold"),
        bg=theme["card"],
        fg=theme["fg"]
    ).pack(pady=20)

    tk.Label(
        frame,
        text="Manage your money smartly",
        bg=theme["card"],
        fg=theme["muted"]
    ).pack(pady=5)

    tk.Label(
        frame,
        text="Username",
        bg=theme["card"],
        fg=theme["fg"]
    ).pack(anchor="w")

    username = tk.Entry(frame, width=35)
    username.pack(pady=8, ipady=6)

    tk.Label(
        frame,
        text="Password",
        bg=theme["card"],
        fg=theme["fg"]
    ).pack(anchor="w")

    password = tk.Entry(
        frame,
        width=35,
        show="*"
    )

    password.pack(pady=8, ipady=6)

    def perform_login():

        if login_user(
            username.get(),
            password.get()
        ):

            dashboard()

        else:

            messagebox.showerror(
                "Login Failed",
                "Incorrect username or password."
            )

    tk.Button(
        frame,
        text="LOGIN",
        command=perform_login,
        bg="#1565C0",
        fg="white",
        font=("Arial", 11, "bold"),
        width=25,
        pady=10
    ).pack(pady=15)

    tk.Button(
        frame,
        text="CREATE NEW ACCOUNT",
        command=registration_screen
    ).pack()


# ==========================================
# DASHBOARD
# ==========================================

def dashboard():

    clear_window()

    theme = get_theme()

    root.configure(bg=theme["bg"])

    header = tk.Frame(
        root,
        bg="#263238",
        height=75
    )

    header.pack(fill="x")
    header.pack_propagate(False)

    tk.Label(
        header,
        text="PERSONAL EXPENSE TRACKER",
        font=("Arial", 20, "bold"),
        bg="#263238",
        fg="white"
    ).pack(side="left", padx=20, pady=20)

    tk.Button(
        header,
        text="LOGOUT",
        command=logout,
        bg="#C62828",
        fg="white"
    ).pack(side="right", padx=15)

    tk.Button(
        header,
        text="DARK MODE",
        command=toggle_theme,
        bg="#455A64",
        fg="white"
    ).pack(side="right", padx=5)

    main = tk.Frame(
        root,
        bg=theme["bg"],
        padx=20,
        pady=15
    )

    main.pack(fill="both", expand=True)

    tk.Label(
        main,
        text="Financial Overview",
        font=("Arial", 19, "bold"),
        bg=theme["bg"],
        fg=theme["fg"]
    ).pack(anchor="w", pady=10)

    # Dashboard cards

    card_frame = tk.Frame(
        main,
        bg=theme["bg"]
    )

    card_frame.pack(fill="x")

    income_var = tk.StringVar()
    expense_var = tk.StringVar()
    balance_var = tk.StringVar()

    def make_card(title, variable, color):

        card = tk.Frame(
            card_frame,
            bg=theme["card"],
            padx=20,
            pady=15
        )

        card.pack(
            side="left",
            expand=True,
            fill="both",
            padx=6
        )

        tk.Label(
            card,
            text=title,
            bg=theme["card"],
            fg=theme["muted"]
        ).pack()

        tk.Label(
            card,
            textvariable=variable,
            font=("Arial", 19, "bold"),
            bg=theme["card"],
            fg=color
        ).pack(pady=10)

    make_card("TOTAL INCOME", income_var, "#2E7D32")
    make_card("TOTAL EXPENSE", expense_var, "#C62828")
    make_card("TOTAL BALANCE", balance_var, "#1565C0")

    # Monthly summary

    monthly_label = tk.StringVar()

    tk.Label(
        main,
        textvariable=monthly_label,
        bg=theme["bg"],
        fg="#1565C0",
        font=("Arial", 11, "bold")
    ).pack(anchor="w", pady=10)

    # Budget summary

    budget_label = tk.StringVar()

    tk.Label(
        main,
        textvariable=budget_label,
        bg=theme["bg"],
        fg=theme["fg"],
        font=("Arial", 11, "bold")
    ).pack(anchor="w", pady=5)

    # Action buttons

    actions = tk.Frame(
        main,
        bg=theme["bg"]
    )

    actions.pack(fill="x", pady=10)

    def button(text, command, color):

        tk.Button(
            actions,
            text=text,
            command=command,
            bg=color,
            fg="white",
            font=("Arial", 9, "bold"),
            padx=9,
            pady=9,
            relief="flat",
            cursor="hand2"
        ).pack(side="left", padx=3)

    # Transaction history

    history = tk.Frame(
        main,
        bg=theme["card"],
        padx=12,
        pady=10
    )

    history.pack(fill="both", expand=True, pady=10)

    tk.Label(
        history,
        text="TRANSACTION HISTORY",
        font=("Arial", 13, "bold"),
        bg=theme["card"],
        fg=theme["fg"]
    ).pack(anchor="w", pady=8)

    # Search

    search_frame = tk.Frame(
        history,
        bg=theme["card"]
    )

    search_frame.pack(fill="x", pady=5)

    search_var = tk.StringVar()
    filter_var = tk.StringVar(value="All")
    start_var = tk.StringVar()
    end_var = tk.StringVar()

    tk.Entry(
        search_frame,
        textvariable=search_var,
        width=20
    ).pack(side="left", padx=3, ipady=4)

    ttk.Combobox(
        search_frame,
        textvariable=filter_var,
        values=["All", "Income", "Expense"],
        state="readonly",
        width=12
    ).pack(side="left", padx=5)

    tk.Label(
        search_frame,
        text="From",
        bg=theme["card"],
        fg=theme["fg"]
    ).pack(side="left")

    tk.Entry(
        search_frame,
        textvariable=start_var,
        width=12
    ).pack(side="left", padx=3)

    tk.Label(
        search_frame,
        text="To",
        bg=theme["card"],
        fg=theme["fg"]
    ).pack(side="left")

    tk.Entry(
        search_frame,
        textvariable=end_var,
        width=12
    ).pack(side="left", padx=3)

    # Table

    table_frame = tk.Frame(
        history,
        bg=theme["card"]
    )

    table_frame.pack(
        fill="both",
        expand=True
    )

    columns = (
        "ID", "Title", "Amount",
        "Category", "Type", "Date"
    )

    tree = ttk.Treeview(
        table_frame,
        columns=columns,
        show="headings",
        height=8
    )

    for col in columns:

        tree.heading(col, text=col)
        tree.column(
            col,
            anchor="center",
            width=125
        )

    tree.column("ID", width=45)

    scrollbar = ttk.Scrollbar(
        table_frame,
        orient="vertical",
        command=tree.yview
    )

    tree.configure(
        yscrollcommand=scrollbar.set
    )

    tree.pack(
        side="left",
        fill="both",
        expand=True
    )

    scrollbar.pack(side="right", fill="y")

    tree.tag_configure(
        "Income",
        foreground="#2E7D32"
    )

    tree.tag_configure(
        "Expense",
        foreground="#C62828"
    )

    # ======================================
    # REFRESH DATA
    # ======================================

    def refresh():

        income, expense, balance = get_summary()

        income_var.set(f"₹ {income:,.2f}")
        expense_var.set(f"₹ {expense:,.2f}")
        balance_var.set(f"₹ {balance:,.2f}")

        today = date.today()
        month = today.strftime("%Y-%m")

        conn = connect_db()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
            SUM(CASE WHEN transaction_type='Income'
            THEN amount ELSE 0 END),

            SUM(CASE WHEN transaction_type='Expense'
            THEN amount ELSE 0 END)

            FROM transactions
            WHERE user_id=?
            AND strftime('%Y-%m', date)=?
        """, (current_user, month))

        m_income, m_expense = cursor.fetchone()

        cursor.execute("""
            SELECT amount FROM budgets
            WHERE user_id=? AND month=?
        """, (current_user, month))

        budget = cursor.fetchone()

        conn.close()

        m_income = m_income or 0
        m_expense = m_expense or 0

        monthly_label.set(
            f"{today.strftime('%B %Y')} | "
            f"Income: ₹{m_income:,.2f} | "
            f"Expenses: ₹{m_expense:,.2f}"
        )

        if budget:

            remaining = budget[0] - m_expense

            budget_label.set(
                f"Monthly Budget: ₹{budget[0]:,.2f} | "
                f"Spent: ₹{m_expense:,.2f} | "
                f"Remaining: ₹{remaining:,.2f}"
            )

            if m_expense >= budget[0]:

                budget_label.set(
                    budget_label.get() + " | BUDGET EXCEEDED!"
                )

        else:

            budget_label.set(
                "No monthly budget set."
            )

        load_history()

    # ======================================
    # LOAD TRANSACTIONS
    # ======================================

    def load_history():

        for item in tree.get_children():
            tree.delete(item)

        try:

            start = start_var.get().strip()
            end = end_var.get().strip()

            if start:
                date.fromisoformat(start)

            if end:
                date.fromisoformat(end)

            if start and end and start > end:
                raise ValueError

            records = get_transactions(
                search_var.get().strip(),
                filter_var.get(),
                start,
                end
            )

            for record in records:

                tree.insert(
                    "",
                    "end",
                    values=record,
                    tags=(record[4],)
                )

        except ValueError:

            messagebox.showerror(
                "Invalid Date",
                "Use YYYY-MM-DD and ensure From is before To."
            )

    # ======================================
    # ADD / EDIT TRANSACTION
    # ======================================

    def transaction_form(trans_type="Income", record=None):

        form = tk.Toplevel(root)

        form.title("Transaction Details")
        form.geometry("400x490")
        form.configure(bg=theme["card"])
        form.transient(root)
        form.grab_set()

        is_edit = record is not None

        tk.Label(
            form,
            text="EDIT TRANSACTION" if is_edit
            else "ADD TRANSACTION",
            font=("Arial", 18, "bold"),
            bg=theme["card"],
            fg=theme["fg"]
        ).pack(pady=15)

        fields = {}

        def make_field(label):

            tk.Label(
                form,
                text=label,
                bg=theme["card"],
                fg=theme["fg"]
            ).pack()

            entry = tk.Entry(
                form,
                width=35
            )

            entry.pack(pady=6, ipady=4)

            return entry

        fields["title"] = make_field("Title")
        fields["amount"] = make_field("Amount")

        tk.Label(
            form,
            text="Category",
            bg=theme["card"],
            fg=theme["fg"]
        ).pack()

        category = ttk.Combobox(
            form,
            values=[
                "Food", "Shopping", "Travel",
                "Education", "Bills", "Salary",
                "Health", "Entertainment", "Other"
            ],
            state="readonly",
            width=32
        )

        category.pack(pady=6)

        tk.Label(
            form,
            text="Type",
            bg=theme["card"],
            fg=theme["fg"]
        ).pack()

        type_box = ttk.Combobox(
            form,
            values=["Income", "Expense"],
            state="readonly",
            width=32
        )

        type_box.pack(pady=6)

        fields["date"] = make_field("Date (YYYY-MM-DD)")

        if is_edit:

            fields["title"].insert(0, record[1])
            fields["amount"].insert(0, str(record[2]))
            category.set(record[3])
            type_box.set(record[4])
            fields["date"].insert(0, record[5])

        else:

            category.set(
                "Salary" if trans_type == "Income" else "Food"
            )

            type_box.set(trans_type)

            fields["date"].insert(
                0,
                date.today().isoformat()
            )

        def save():

            title = fields["title"].get().strip()
            amount_text = fields["amount"].get().strip()
            cat = category.get()
            typ = type_box.get()
            dt = fields["date"].get().strip()

            if not all([title, amount_text, cat, typ, dt]):

                messagebox.showerror(
                    "Error",
                    "Please complete every field.",
                    parent=form
                )
                return

            try:

                amount = float(amount_text)

                if amount <= 0:
                    raise ValueError

                date.fromisoformat(dt)

            except ValueError:

                messagebox.showerror(
                    "Invalid Input",
                    "Enter a positive amount and valid date.",
                    parent=form
                )
                return

            conn = connect_db()
            cursor = conn.cursor()

            if is_edit:

                cursor.execute("""
                    UPDATE transactions

                    SET title=?, amount=?, category=?,
                    transaction_type=?, date=?

                    WHERE id=? AND user_id=?
                """, (
                    title,
                    amount,
                    cat,
                    typ,
                    dt,
                    record[0],
                    current_user
                ))

            else:

                cursor.execute("""
                    INSERT INTO transactions
                    (title, amount, category,
                    transaction_type, date, user_id)

                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    title,
                    amount,
                    cat,
                    typ,
                    dt,
                    current_user
                ))

            conn.commit()
            conn.close()

            form.destroy()

            refresh()

            messagebox.showinfo(
                "Success",
                "Transaction saved successfully!"
            )

        tk.Button(
            form,
            text="SAVE TRANSACTION",
            command=save,
            bg="#2E7D32",
            fg="white",
            font=("Arial", 10, "bold"),
            pady=10
        ).pack(pady=15)

    # ======================================
    # DELETE
    # ======================================

    def delete_transaction():

        selected = tree.selection()

        if not selected:

            messagebox.showwarning(
                "Select",
                "Select a transaction first."
            )
            return

        record = tree.item(selected[0])["values"]

        if not messagebox.askyesno(
            "Confirm",
            "Delete this transaction?"
        ):
            return

        conn = connect_db()
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM transactions
            WHERE id=? AND user_id=?
        """, (record[0], current_user))

        conn.commit()
        conn.close()

        refresh()

    # ======================================
    # EDIT
    # ======================================

    def edit_transaction():

        selected = tree.selection()

        if not selected:

            messagebox.showwarning(
                "Select",
                "Select a transaction first."
            )
            return

        record = tree.item(selected[0])["values"]

        transaction_form(record=record)

    # ======================================
    # MONTHLY BUDGET
    # ======================================

    def set_budget():

        window = tk.Toplevel(root)

        window.title("Monthly Budget")
        window.geometry("350x250")

        tk.Label(
            window,
            text="SET MONTHLY BUDGET",
            font=("Arial", 16, "bold")
        ).pack(pady=20)

        amount = tk.Entry(window, width=25)
        amount.pack(pady=10)

        def save_budget():

            try:

                value = float(amount.get())

                if value <= 0:
                    raise ValueError

            except ValueError:

                messagebox.showerror(
                    "Error",
                    "Enter a valid positive budget."
                )
                return

            month = date.today().strftime("%Y-%m")

            conn = connect_db()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO budgets(user_id, month, amount)

                VALUES (?, ?, ?)

                ON CONFLICT(user_id, month)

                DO UPDATE SET amount=excluded.amount
            """, (
                current_user,
                month,
                value
            ))

            conn.commit()
            conn.close()

            window.destroy()

            refresh()

            messagebox.showinfo(
                "Success",
                "Monthly budget updated!"
            )

        tk.Button(
            window,
            text="SAVE BUDGET",
            command=save_budget,
            bg="#1565C0",
            fg="white"
        ).pack(pady=15)

    # ======================================
    # ANALYTICS
    # ======================================

    def show_analytics():

        try:

            import matplotlib.pyplot as plt
            from matplotlib.backends.backend_tkagg import (
                FigureCanvasTkAgg
            )

        except ImportError:

            messagebox.showerror(
                "Missing Package",
                "Run: pip install matplotlib"
            )
            return

        conn = connect_db()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT category, SUM(amount)

            FROM transactions

            WHERE user_id=?
            AND transaction_type='Expense'

            GROUP BY category
        """, (current_user,))

        categories = cursor.fetchall()

        cursor.execute("""
            SELECT
            strftime('%Y-%m', date),

            SUM(CASE WHEN transaction_type='Income'
            THEN amount ELSE 0 END),

            SUM(CASE WHEN transaction_type='Expense'
            THEN amount ELSE 0 END)

            FROM transactions

            WHERE user_id=?

            GROUP BY strftime('%Y-%m', date)

            ORDER BY strftime('%Y-%m', date)
        """, (current_user,))

        monthly = cursor.fetchall()

        conn.close()

        if not categories and not monthly:

            messagebox.showinfo(
                "No Data",
                "Add transactions to view analytics."
            )
            return

        window = tk.Toplevel(root)

        window.title("Financial Analytics")
        window.geometry("1000x650")

        figure, axes = plt.subplots(
            1, 2,
            figsize=(11, 5)
        )

        if categories:

            axes[0].pie(
                [r[1] for r in categories],
                labels=[r[0] for r in categories],
                autopct="%1.1f%%"
            )

            axes[0].set_title("Expense Distribution")

        else:

            axes[0].text(
                0.5, 0.5,
                "No expense data",
                ha="center"
            )

        if monthly:

            months = [r[0] for r in monthly]

            income = [r[1] or 0 for r in monthly]
            expense = [r[2] or 0 for r in monthly]

            x = list(range(len(months)))

            width = 0.35

            axes[1].bar(
                [i - width/2 for i in x],
                income,
                width,
                label="Income"
            )

            axes[1].bar(
                [i + width/2 for i in x],
                expense,
                width,
                label="Expense"
            )

            axes[1].set_xticks(x)
            axes[1].set_xticklabels(
                months,
                rotation=45
            )

            axes[1].legend()

            axes[1].set_title("Monthly Comparison")

        else:

            axes[1].text(
                0.5, 0.5,
                "No monthly data",
                ha="center"
            )

        figure.tight_layout()

        canvas = FigureCanvasTkAgg(
            figure,
            master=window
        )

        canvas.draw()

        canvas.get_tk_widget().pack(
            fill="both",
            expand=True
        )

        def close_chart():

            plt.close(figure)
            window.destroy()

        window.protocol(
            "WM_DELETE_WINDOW",
            close_chart
        )

    # ======================================
    # EXPORT CSV
    # ======================================

    def export_csv():

        records = get_transactions()

        if not records:

            messagebox.showinfo(
                "No Data",
                "No transactions available."
            )
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")],
            initialfile="expense_report.csv"
        )

        if not filepath:
            return

        with open(
            filepath,
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            writer = csv.writer(file)

            writer.writerow(columns)

            writer.writerows(records)

        messagebox.showinfo(
            "Success",
            "CSV report exported successfully!"
        )

    # ======================================
    # SEARCH
    # ======================================

    def apply_filter():

        load_history()

    tk.Button(
        search_frame,
        text="APPLY",
        command=apply_filter,
        bg="#1565C0",
        fg="white"
    ).pack(side="left", padx=5)

    # ======================================
    # BUTTONS
    # ======================================

    button(
        "+ ADD INCOME",
        lambda: transaction_form("Income"),
        "#2E7D32"
    )

    button(
        "+ ADD EXPENSE",
        lambda: transaction_form("Expense"),
        "#C62828"
    )

    button(
        "EDIT",
        edit_transaction,
        "#1565C0"
    )

    button(
        "DELETE",
        delete_transaction,
        "#C62828"
    )

    button(
        "BUDGET",
        set_budget,
        "#6A1B9A"
    )

    button(
        "ANALYTICS",
        show_analytics,
        "#1565C0"
    )

    button(
        "EXPORT CSV",
        export_csv,
        "#263238"
    )

    search_var.trace_add(
        "write",
        lambda *args: load_history()
    )

    filter_var.trace_add(
        "write",
        lambda *args: load_history()
    )

    refresh()


# ==========================================
# LOGOUT
# ==========================================

def logout():

    global current_user

    current_user = None

    login_screen()


# ==========================================
# THEME SWITCH
# ==========================================

def toggle_theme():

    global dark_mode

    dark_mode = not dark_mode

    dashboard()


# ==========================================
# START APPLICATION
# ==========================================

login_screen()

root.mainloop()