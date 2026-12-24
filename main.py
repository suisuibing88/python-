import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import database
from bill_page import BillPage

CATEGORIES = {
    "支出": ["餐饮", "交通", "购物", "住宿", "学习", "娱乐", "医疗", "其他"],
    "收入": ["生活费", "工资", "兼职", "其他"],
}


def parse_amount(text):
    """把“12.50”变成 1250（分）；不合法就返回 None"""
    try:
        value = Decimal(text.strip())
    except InvalidOperation:
        return None
    if not value.is_finite() or value <= 0 or value >= 100_000_000:
        return None
    cents = value * 100
    if cents != int(cents):  # 超过两位小数
        return None
    return int(cents)


def is_valid_date(text):
    """检查是不是 2026-12-24 这种格式的真实日期"""
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        return False
    return parsed.strftime("%Y-%m-%d") == text


class App:
    def __init__(self, root):
        root.title("个人记账本")
        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True)
        frame = ttk.Frame(tabs, padding=20)
        self.bill_page = BillPage(tabs, CATEGORIES)
        tabs.add(frame, text="记账")
        tabs.add(self.bill_page.frame, text="账单")

        self.type_var = tk.StringVar(value="支出")
        self.amount_var = tk.StringVar()
        self.category_var = tk.StringVar()
        self.date_var = tk.StringVar(value=date.today().isoformat())
        self.note_var = tk.StringVar()

        type_box = ttk.Combobox(frame, textvariable=self.type_var,
                                values=list(CATEGORIES), state="readonly")
        type_box.bind("<<ComboboxSelected>>", self.update_categories)
        self.category_box = ttk.Combobox(frame, textvariable=self.category_var,
                                         state="readonly")
        self.amount_entry = ttk.Entry(frame, textvariable=self.amount_var)

        rows = [
            ("类型", type_box),
            ("金额（元）", self.amount_entry),
            ("分类", self.category_box),
            ("日期", ttk.Entry(frame, textvariable=self.date_var)),
            ("备注", ttk.Entry(frame, textvariable=self.note_var)),
        ]
        for i, (label, widget) in enumerate(rows):
            ttk.Label(frame, text=label).grid(row=i, column=0, sticky="w", pady=5)
            widget.grid(row=i, column=1, sticky="ew", padx=10, pady=5)

        ttk.Button(frame, text="保存", command=self.save).grid(
            row=len(rows), column=0, columnspan=2, pady=10)

        self.update_categories()

    def update_categories(self, event=None):
        """切换收入/支出时，换一套分类"""
        self.category_box["values"] = CATEGORIES[self.type_var.get()]
        self.category_var.set("")

    def save(self):
        cents = parse_amount(self.amount_var.get())
        note = self.note_var.get().strip()
        day = self.date_var.get().strip()

        if cents is None:
            messagebox.showwarning("提示", "金额要大于 0，最多两位小数")
        elif not self.category_var.get():
            messagebox.showwarning("提示", "请选择分类")
        elif not is_valid_date(day):
            messagebox.showwarning("提示", "日期格式应为 2026-12-24")
        elif len(note) > 50:
            messagebox.showwarning("提示", "备注最多 50 个字")
        else:
            database.add_record(self.type_var.get(), cents,
                                self.category_var.get(), day, note)
            self.amount_var.set("")
            self.note_var.set("")
            self.amount_entry.focus()
            self.bill_page.refresh()  # 账单页同步更新
            messagebox.showinfo("成功", "已保存")


if __name__ == "__main__":
    database.init_db()
    root = tk.Tk()
    App(root)
    root.mainloop()
