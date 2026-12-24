import csv
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date, datetime

import database
from validators import parse_amount, is_valid_date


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

        # 操作按钮
        actions = ttk.Frame(self.frame)
        actions.pack(anchor="e")
        ttk.Button(actions, text="修改", command=self.edit).pack(side="left", padx=5)
        ttk.Button(actions, text="删除", command=self.delete).pack(side="left")
        ttk.Button(actions, text="导出 CSV", command=self.export).pack(side="left", padx=5)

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

        self.rows = rows          # 记下当前结果，导出时用
        self.shown_month = month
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

    def export(self):
        """把表格里当前显示的记录导出为 CSV"""
        if not self.rows:
            messagebox.showwarning("提示", "当前没有可导出的记录")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV 文件", "*.csv")],
            initialfile=f"账单_{self.shown_month or '全部'}.csv",
        )
        if not path:  # 用户点了取消
            return
        try:
            # utf-8-sig 让 Excel 正确显示中文
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["日期", "类型", "分类", "金额", "备注"])
                for _id, type_, cents, category, day, note in self.rows:
                    writer.writerow([day, type_, category, f"{cents / 100:.2f}", note])
        except OSError:
            messagebox.showerror("导出失败", "无法写入文件，它可能正被 Excel 打开")
            return
        messagebox.showinfo("成功", "导出完成")

    def selected_id(self):
        """返回表格中选中记录的 id；没选中返回 None"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先在表格里点选一条记录")
            return None
        return int(selected[0])

    def delete(self):
        record_id = self.selected_id()
        if record_id is None:
            return
        if messagebox.askyesno("确认删除", "确定删除这条记录吗？删除后无法恢复。"):
            database.delete_record(record_id)
            self.refresh()

    def edit(self):
        record_id = self.selected_id()
        if record_id is None:
            return
        row = next(r for r in database.get_records() if r[0] == record_id)
        _id, type_, cents, category, day, note = row

        win = tk.Toplevel(self.frame)
        win.title("修改记录")
        win.grab_set()  # 改完之前不能操作主窗口

        values = [type_, f"{cents / 100:.2f}", category, day, note or ""]
        variables = [tk.StringVar(value=v) for v in values]
        type_var, amount_var, category_var, date_var, note_var = variables

        type_box = ttk.Combobox(win, textvariable=type_var,
                                values=list(self.categories), state="readonly")
        category_box = ttk.Combobox(win, textvariable=category_var,
                                    values=self.categories[type_], state="readonly")

        def change_type(event):
            category_box["values"] = self.categories[type_var.get()]
            category_var.set("")

        type_box.bind("<<ComboboxSelected>>", change_type)

        rows = [
            ("类型", type_box),
            ("金额（元）", ttk.Entry(win, textvariable=amount_var)),
            ("分类", category_box),
            ("日期", ttk.Entry(win, textvariable=date_var)),
            ("备注", ttk.Entry(win, textvariable=note_var)),
        ]
        for i, (label, widget) in enumerate(rows):
            ttk.Label(win, text=label).grid(row=i, column=0, padx=10, pady=5)
            widget.grid(row=i, column=1, padx=10, pady=5)

        def save():
            new_cents = parse_amount(amount_var.get())
            new_day = date_var.get().strip()
            new_note = note_var.get().strip()
            if new_cents is None:
                error = "金额要大于 0，最多两位小数"
            elif not category_var.get():
                error = "请选择分类"
            elif not is_valid_date(new_day):
                error = "日期格式应为 2026-12-24"
            elif len(new_note) > 50:
                error = "备注最多 50 个字"
            else:
                database.update_record(record_id, type_var.get(), new_cents,
                                       category_var.get(), new_day, new_note)
                win.destroy()
                self.refresh()
                return
            messagebox.showwarning("提示", error, parent=win)

        ttk.Button(win, text="保存修改", command=save).grid(
            row=len(rows), column=0, columnspan=2, pady=10)
