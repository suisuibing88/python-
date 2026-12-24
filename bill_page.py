import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime

import database


class BillPage:
    def __init__(self, parent, categories):
        self.categories = categories
        self.frame = ttk.Frame(parent, padding=10)

        self.month_var = tk.StringVar(value=date.today().strftime("%Y-%m"))
        self.type_var = tk.StringVar(value="全部")
        self.category_var = tk.StringVar(value="全部")

        # 上方：筛选条件
        bar = ttk.Frame(self.frame)
        bar.pack(fill="x")
        ttk.Label(bar, text="月份").pack(side="left")
        ttk.Entry(bar, textvariable=self.month_var, width=9).pack(side="left", padx=5)
        type_box = ttk.Combobox(bar, textvariable=self.type_var, width=6,
                                values=["全部", *categories], state="readonly")
        type_box.pack(side="left", padx=5)
        type_box.bind("<<ComboboxSelected>>", self.update_categories)
        self.category_box = ttk.Combobox(bar, textvariable=self.category_var,
                                         width=8, state="readonly")
        self.category_box.pack(side="left", padx=5)
        ttk.Button(bar, text="查询", command=self.refresh).pack(side="left")

        # 中间：表格
        columns = ("date", "type", "category", "amount", "note")
        titles = ("日期", "类型", "分类", "金额", "备注")
        self.tree = ttk.Treeview(self.frame, columns=columns,
                                 show="headings", height=12)
        for col, title in zip(columns, titles):
            self.tree.heading(col, text=title)
            self.tree.column(col, width=90)
        self.tree.pack(fill="both", expand=True, pady=10)

        # 下方：合计
        self.total_var = tk.StringVar()
        ttk.Label(self.frame, textvariable=self.total_var).pack(anchor="w")

        self.update_categories()
        self.refresh()

    def update_categories(self, event=None):
        type_ = self.type_var.get()
        if type_ == "全部":
            names = [n for group in self.categories.values() for n in group]
            names = list(dict.fromkeys(names))  # 去掉重复的“其他”
        else:
            names = self.categories[type_]
        self.category_box["values"] = ["全部", *names]
        self.category_var.set("全部")

    def refresh(self):
        month = self.month_var.get().strip()
        if month:
            try:
                month = datetime.strptime(month, "%Y-%m").strftime("%Y-%m")
            except ValueError:
                messagebox.showwarning("提示", "月份格式应为 2026-12，留空查全部")
                return
        type_ = self.type_var.get()
        category = self.category_var.get()
        rows = database.query_records(
            month,
            "" if type_ == "全部" else type_,
            "" if category == "全部" else category,
        )

        self.tree.delete(*self.tree.get_children())
        totals = {"收入": 0, "支出": 0}
        for _id, kind, cents, cat, day, note in rows:
            totals[kind] += cents
            self.tree.insert("", "end", iid=str(_id),
                             values=(day, kind, cat, f"{cents / 100:.2f}", note))

        if rows:
            self.total_var.set(f"共 {len(rows)} 条　收入 {totals['收入'] / 100:.2f}"
                               f"　支出 {totals['支出'] / 100:.2f}")
        else:
            self.total_var.set("暂无记录")
