"""執行 sql/ 資料夾裡的分析查詢，把結果印成表格。

預設讀取專案已提交的 py/catering_analysis.sqlite.zip（解壓到暫存資料夾，不改動任何檔案），
這樣結果會和 README 上寫的數字同一版。要看自己重跑後的資料庫，用 --db 指定路徑。

用法：
    python sql/run_queries.py              # 跑全部查詢
    python sql/run_queries.py 03 05        # 只跑編號 03、05
    python sql/run_queries.py --db py/catering_analysis.sqlite
"""
import argparse
import sqlite3
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"
DB_ZIP = ROOT / "py" / "catering_analysis.sqlite.zip"


def open_db(db_path=None, workdir=None):
    """回傳唯讀 SQLite 連線。db_path 為 None 時，從提交版 zip 解壓到暫存資料夾。"""
    if db_path is None:
        workdir = Path(workdir or tempfile.mkdtemp(prefix="catering_sql_"))
        with zipfile.ZipFile(DB_ZIP) as z:
            name = next(n for n in z.namelist()
                        if n.endswith(".sqlite") and not n.startswith("__MACOSX"))
            db_path = Path(z.extract(name, workdir))
    uri = f"file:{Path(db_path).resolve()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def query_files(prefixes=None):
    files = sorted(SQL_DIR.glob("[0-9][0-9]_*.sql"))
    if prefixes:
        files = [f for f in files if f.name[:2] in prefixes]
    return files


def run_query(conn, sql_file):
    """執行一個 .sql 檔，回傳 (欄位名稱, 資料列)。"""
    cur = conn.execute(Path(sql_file).read_text(encoding="utf-8"))
    return [d[0] for d in cur.description], cur.fetchall()


def format_table(cols, rows):
    cells = [[("" if v is None else str(v)) for v in r] for r in rows]
    widths = [max(len(str(c)), *(len(r[i]) for r in cells)) if cells else len(str(c))
              for i, c in enumerate(cols)]
    line = lambda vals: " | ".join(v.ljust(w) for v, w in zip(vals, widths))
    out = [line([str(c) for c in cols]), "-+-".join("-" * w for w in widths)]
    out += [line(r) for r in cells]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("numbers", nargs="*", help="只跑這些編號，例如 03 05")
    ap.add_argument("--db", help="指定 SQLite 檔路徑（預設用提交版 zip）")
    args = ap.parse_args(argv)
    conn = open_db(args.db)
    for f in query_files(set(args.numbers) or None):
        first = f.read_text(encoding="utf-8").splitlines()[0]
        print(f"\n## {f.name}\n{first}")
        print(format_table(*run_query(conn, f)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
