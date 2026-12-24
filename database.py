import sqlite3
from pathlib import Path

# 数据库文件放在本代码所在的文件夹里
DB_PATH = Path(__file__).with_name("ledger.db")


def init_db():
    """建表：如果表已经存在就什么都不做"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS records (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            type         TEXT    NOT NULL,
            amount_cents INTEGER NOT NULL,
            category     TEXT    NOT NULL,
            date         TEXT    NOT NULL,
            note         TEXT
        )
    """)
    conn.commit()
    conn.close()


def add_record(type_, amount_cents, category, date, note=""):
    """新增一条记录"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO records (type, amount_cents, category, date, note) "
        "VALUES (?, ?, ?, ?, ?)",
        (type_, amount_cents, category, date, note),
    )
    conn.commit()
    conn.close()


def get_records():
    """查询全部记录，最新的排在前面"""
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT id, type, amount_cents, category, date, note "
        "FROM records ORDER BY date DESC, id DESC"
    ).fetchall()
    conn.close()
    return rows


def query_records(month="", type_="", category=""):
    """按条件查询；参数留空表示不限制这一项"""
    sql = ("SELECT id, type, amount_cents, category, date, note "
           "FROM records WHERE 1=1")
    params = []
    if month:
        sql += " AND date LIKE ?"
        params.append(month + "-%")
    if type_:
        sql += " AND type = ?"
        params.append(type_)
    if category:
        sql += " AND category = ?"
        params.append(category)
    sql += " ORDER BY date DESC, id DESC"
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return rows


def update_record(record_id, type_, amount_cents, category, date, note):
    """按 id 修改一条记录"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "UPDATE records SET type = ?, amount_cents = ?, category = ?, "
        "date = ?, note = ? WHERE id = ?",
        (type_, amount_cents, category, date, note, record_id),
    )
    conn.commit()
    conn.close()


def delete_record(record_id):
    """按 id 删除一条记录"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM records WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()


def month_summary(month):
    """返回某个月每种类型、每个分类的金额合计，金额大的排前面"""
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT type, category, SUM(amount_cents) FROM records "
        "WHERE date LIKE ? "
        "GROUP BY type, category "
        "ORDER BY SUM(amount_cents) DESC",
        (month + "-%",),
    ).fetchall()
    conn.close()
    return rows


if __name__ == "__main__":
    # 直接运行本文件时做一个小测试
    init_db()
    add_record("支出", 1250, "餐饮", "2026-12-24", "午饭")
    for row in get_records():
        print(row)
