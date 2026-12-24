import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime

import database


class StatsPage:
    def __init__(self, parent):
        self.frame = ttk.Frame(parent, padding=10)
        self.month_var = tk.StringVar(value=date.today().strftime("%Y-%m"))
        self.total_var = tk.StringVar()

        bar = ttk.Frame(self.frame)
        bar.pack(fill="x")
        ttk.Label(bar, text="月份").pack(side="left")
        ttk.Entry(bar, textvariable=self.month_var, width=9).pack(side="left", padx=5)
        ttk.Button(bar, text="统计", command=self.refresh).pack(side="left")

        ttk.Label(self.frame, textvariable=self.total_var).pack(anchor="w", pady=10)

        columns = ("category", "amount", "percent")
        self.tree = ttk.Treeview(self.frame, columns=columns,
                                 show="headings", height=10)
        for col, title in zip(columns, ("支出分类", "金额", "占比")):
            self.tree.heading(col, text=title)
            self.tree.column(col, width=100)
        self.tree.pack(fill="both", expand=True)

        self.refresh()

    def refresh(self):
        try:
            month = datetime.strptime(self.month_var.get().strip(), "%Y-%m")
        except ValueError:
            messagebox.showwarning("提示", "月份格式应为 2026-12")
            return
        rows = database.month_summary(month.strftime("%Y-%m"))

        income = sum(total for type_, _, total in rows if type_ == "收入")
        expense = sum(total for type_, _, total in rows if type_ == "支出")
        self.total_var.set(f"收入 {income / 100:.2f}　支出 {expense / 100:.2f}"
                           f"　结余 {(income - expense) / 100:.2f}")

        self.tree.delete(*self.tree.get_children())
        for type_, category, total in rows:
            if type_ == "支出":  # 有支出时 expense 一定大于 0
                self.tree.insert("", "end", values=(
                    category, f"{total / 100:.2f}", f"{total / expense:.1%}"))
