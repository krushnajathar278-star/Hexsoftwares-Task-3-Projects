import customtkinter as ctk
import sqlite3
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from datetime import datetime
from tkinter import messagebox
import tkinter as tk
from tkinter import ttk

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class ExpenseTrackerApp:
    def __init__(self):
        self.conn = sqlite3.connect("expenses.db")
        self.cur = self.conn.cursor()
        self._init_db()

        self.root = ctk.CTk()
        self.root.title("Professional Expense Tracker")
        self.root.geometry("1100x700")
        self.root.minsize(950, 600)

        self._build_ui()
        self._load_records()

    # ========== DB ==========

    def _init_db(self):
        self.cur.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                category TEXT,
                description TEXT,
                amount REAL
            )
            """
        )
        self.conn.commit()

    # ========== UI ==========

    def _build_ui(self):
        self.root.grid_columnconfigure(0, weight=0)
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        # LEFT PANEL
        left = ctk.CTkFrame(self.root, corner_radius=12)
        left.grid(row=0, column=0, padx=10, pady=10, sticky="ns")

        ctk.CTkLabel(
            left, text="Expense Manager",
            font=ctk.CTkFont(size=24, weight="bold")
        ).pack(pady=(20, 10))

        self.date_var = ctk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        ctk.CTkLabel(left, text="Date (YYYY-MM-DD)").pack(anchor="w", padx=20, pady=(10, 0))
        ctk.CTkEntry(left, textvariable=self.date_var, width=260).pack(padx=20, pady=5)

        self.category_var = ctk.StringVar()
        ctk.CTkLabel(left, text="Category").pack(anchor="w", padx=20, pady=(10, 0))
        ctk.CTkEntry(left, textvariable=self.category_var, width=260).pack(padx=20, pady=5)

        self.desc_var = ctk.StringVar()
        ctk.CTkLabel(left, text="Description").pack(anchor="w", padx=20, pady=(10, 0))
        ctk.CTkEntry(left, textvariable=self.desc_var, width=260).pack(padx=20, pady=5)

        self.amount_var = ctk.StringVar()
        ctk.CTkLabel(left, text="Amount").pack(anchor="w", padx=20, pady=(10, 0))
        ctk.CTkEntry(left, textvariable=self.amount_var, width=260).pack(padx=20, pady=5)

        btn_row = ctk.CTkFrame(left)
        btn_row.pack(pady=15)

        ctk.CTkButton(
            btn_row, text="Add Expense",
            command=self.add_expense,
            fg_color="#22aa55", hover_color="#1c8c45",
            width=130,
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            btn_row, text="Clear",
            command=self.clear_form, width=80
        ).pack(side="left", padx=5)

        search_frame = ctk.CTkFrame(left)
        search_frame.pack(pady=(10, 20), padx=10, fill="x")

        ctk.CTkLabel(search_frame, text="Search").pack(side="left", padx=(5, 5))
        self.search_var = ctk.StringVar()
        ctk.CTkEntry(search_frame, textvariable=self.search_var, width=150).pack(side="left")
        ctk.CTkButton(search_frame, text="Go", command=self.search_expenses, width=50).pack(side="left", padx=5)
        ctk.CTkButton(search_frame, text="Reset", command=lambda: self._load_records(None), width=60).pack(side="left", padx=5)

        # RIGHT PANEL
        right = ctk.CTkFrame(self.root, corner_radius=12)
        right.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            right, text="Expense Records",
            font=ctk.CTkFont(size=20, weight="bold")
        ).grid(row=0, column=0, sticky="w", padx=15, pady=(10, 0))

        table_frame = ctk.CTkFrame(right)
        table_frame.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")

        columns = ("ID", "Date", "Category", "Description", "Amount")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)

        for col, width, anchor in [
            ("ID", 50, "center"),
            ("Date", 110, "center"),
            ("Category", 130, "center"),
            ("Description", 260, "w"),
            ("Amount", 100, "e"),
        ]:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width, anchor=anchor)

        y_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        x_scroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        actions = ctk.CTkFrame(right)
        actions.grid(row=2, column=0, padx=10, pady=(0, 10), sticky="ew")

        ctk.CTkButton(actions, text="Graph", command=self.show_graph, width=90).pack(side="right", padx=5)
        ctk.CTkButton(actions, text="Summary", command=self.show_summary, width=100).pack(side="right", padx=5)
        ctk.CTkButton(actions, text="Edit", command=self.edit_expense, width=80).pack(side="right", padx=5)
        ctk.CTkButton(
            actions, text="Delete", command=self.delete_expense,
            fg_color="#bb3333", hover_color="#992626", width=90
        ).pack(side="right", padx=5)

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    # ========== CRUD ==========

    def add_expense(self):
        date = self.date_var.get().strip()
        category = self.category_var.get().strip()
        desc = self.desc_var.get().strip()
        amount_str = self.amount_var.get().strip()

        if not date or not category or not amount_str:
            messagebox.showerror("Error", "Date, Category, and Amount are required.")
            return

        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Error", "Date must be in format YYYY-MM-DD.")
            return

        try:
            amount = float(amount_str)
        except ValueError:
            messagebox.showerror("Error", "Amount must be numeric.")
            return

        self.cur.execute(
            "INSERT INTO expenses (date, category, description, amount) VALUES (?, ?, ?, ?)",
            (date, category, desc, amount),
        )
        self.conn.commit()
        self.clear_form()
        self._load_records()
        messagebox.showinfo("Success", "Expense added successfully.")

    def clear_form(self):
        self.date_var.set(datetime.now().strftime("%Y-%m-%d"))
        self.category_var.set("")
        self.desc_var.set("")
        self.amount_var.set("")

    def _load_records(self, search_query=None):
        for row in self.tree.get_children():
            self.tree.delete(row)

        if search_query:
            self.cur.execute(
                """
                SELECT * FROM expenses
                WHERE category LIKE ? OR description LIKE ?
                ORDER BY date DESC, id DESC
                """,
                (f"%{search_query}%", f"%{search_query}%"),
            )
        else:
            self.cur.execute("SELECT * FROM expenses ORDER BY date DESC, id DESC")

        for row in self.cur.fetchall():
            self.tree.insert("", "end", values=row)

    def search_expenses(self):
        q = self.search_var.get().strip()
        self._load_records(q if q else None)

    def _get_selected_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("Error", "Select a row first.")
            return None
        item = self.tree.item(sel[0])
        row = item["values"]
        return int(row[0]), row

    def delete_expense(self):
        result = self._get_selected_id()
        if not result:
            return
        expense_id, _ = result
        if not messagebox.askyesno("Confirm", "Delete selected expense?"):
            return
        self.cur.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        self.conn.commit()
        self._load_records()
        messagebox.showinfo("Deleted", "Expense deleted.")

    def edit_expense(self):
        result = self._get_selected_id()
        if not result:
            return
        expense_id, row = result

        edit_win = ctk.CTkToplevel(self.root)
        edit_win.title(f"Edit Expense #{expense_id}")
        # allow it to grow if needed, and start with a taller size
        edit_win.geometry("460x480")
        edit_win.minsize(460, 420)           # important so button never gets cut off [web:105][web:108]
        edit_win.resizable(True, True)

        ctk.CTkLabel(
            edit_win,
            text=f"Edit Expense #{expense_id}",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(pady=15)

        date_var = ctk.StringVar(value=row[1])
        cat_var = ctk.StringVar(value=row[2])
        desc_var = ctk.StringVar(value=row[3])
        amt_var = ctk.StringVar(value=str(row[4]))

        ctk.CTkLabel(edit_win, text="Date").pack(anchor="w", padx=30, pady=(5, 0))
        ctk.CTkEntry(edit_win, textvariable=date_var, width=360).pack(padx=30, pady=5)

        ctk.CTkLabel(edit_win, text="Category").pack(anchor="w", padx=30, pady=(5, 0))
        ctk.CTkEntry(edit_win, textvariable=cat_var, width=360).pack(padx=30, pady=5)

        ctk.CTkLabel(edit_win, text="Description").pack(anchor="w", padx=30, pady=(5, 0))
        ctk.CTkEntry(edit_win, textvariable=desc_var, width=360).pack(padx=30, pady=5)

        ctk.CTkLabel(edit_win, text="Amount").pack(anchor="w", padx=30, pady=(5, 0))
        ctk.CTkEntry(edit_win, textvariable=amt_var, width=360).pack(padx=30, pady=5)

        def save_changes():
            new_date = date_var.get().strip()
            new_cat = cat_var.get().strip()
            new_desc = desc_var.get().strip()
            new_amt_str = amt_var.get().strip()

            if not new_date or not new_cat or not new_amt_str:
                messagebox.showerror("Error", "Date, Category, and Amount are required.")
                return

            try:
                datetime.strptime(new_date, "%Y-%m-%d")
            except ValueError:
                messagebox.showerror("Error", "Date must be in format YYYY-MM-DD.")
                return

            try:
                new_amt = float(new_amt_str)
            except ValueError:
                messagebox.showerror("Error", "Amount must be numeric.")
                return

            self.cur.execute(
                """
                UPDATE expenses
                SET date = ?, category = ?, description = ?, amount = ?
                WHERE id = ?
                """,
                (new_date, new_cat, new_desc, new_amt, expense_id),
            )
            self.conn.commit()
            self._load_records()
            edit_win.destroy()
            messagebox.showinfo("Updated", "Expense updated successfully.")

        # clearly visible save button
        ctk.CTkButton(
            edit_win,
            text="Save Changes",
            command=save_changes,
            fg_color="#22aa55",
            hover_color="#1c8c45",
            width=260,
            height=40,
        ).pack(pady=25)

    # ========== SUMMARY & GRAPH ==========

    def show_summary(self):
        self.cur.execute("SELECT SUM(amount) FROM expenses")
        total = self.cur.fetchone()[0] or 0
        self.cur.execute(
            "SELECT category, SUM(amount) FROM expenses GROUP BY category ORDER BY SUM(amount) DESC"
        )
        rows = self.cur.fetchall()
        text = f"Total expenses: ₹{total:.2f}\n\n"
        if not rows:
            text += "No expenses recorded yet."
        else:
            text += "By category:\n"
            for cat, amt in rows:
                text += f"  {cat}: ₹{amt:.2f}\n"
        messagebox.showinfo("Summary", text)

    def show_graph(self):
        self.cur.execute(
            "SELECT category, SUM(amount) FROM expenses GROUP BY category ORDER BY SUM(amount) DESC"
        )
        data = self.cur.fetchall()
        if not data:
            messagebox.showinfo("Graph", "No data to display.")
            return
        categories = [d[0] for d in data]
        amounts = [d[1] for d in data]

        fig, ax = plt.subplots(figsize=(7, 5))
        bars = ax.bar(categories, amounts, color="#4c9be8", edgecolor="#1e4f86")
        ax.set_title("Expenses by Category")
        ax.set_ylabel("Amount (₹)")
        plt.xticks(rotation=45, ha="right")
        ax.bar_label(bars, fmt="₹%.0f", padding=3, fontsize=8)
        plt.tight_layout()

        win = ctk.CTkToplevel(self.root)
        win.title("Expenses by Category")
        win.geometry("800x500")

        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    # ========== APP LIFECYCLE ==========

    def on_close(self):
        self.conn.close()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = ExpenseTrackerApp()
    app.run()
