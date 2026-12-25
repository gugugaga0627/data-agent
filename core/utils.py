# -*- coding: utf-8 -*-
"""通用工具：日志、目录、编码探测、文件保存、友好错误提示。

说明：本模块不依赖任何联网能力，全部操作都在本机完成。
"""
import os
import datetime
import pandas as pd

LOG_FILE = None          # 运行日志文件路径，由 init_log 设置
BIG_FILE_THRESHOLD = 200 * 1024 * 1024   # 200 MB，超过即提示“大文件”


def ensure_dir(path):
    """确保目录存在，不存在则递归创建。"""
    if path and not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def init_log(log_dir):
    """初始化运行日志，返回日志文件路径。"""
    global LOG_FILE
    ensure_dir(log_dir)
    LOG_FILE = os.path.join(log_dir, "run.log")


def log(msg, level="INFO"):
    """打印一条带时间戳的日志，同时追加写入日志文件。"""
    line = "[{}] [{}] {}".format(
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), level, msg)
    print(line)
    if LOG_FILE:
        try:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            pass  # 日志写失败不影响主流程


def human_bytes(n):
    """把字节数转成人类可读的字符串，例如 1.5 MB。"""
    n = float(n)
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024 or unit == "TB":
            return "{:.2f} {}".format(n, unit)
        n /= 1024.0


def detect_encoding(path, default="utf-8"):
    """简单探测文本文件编码：逐个尝试常见中文编码，不依赖 chardet。

    顺序：utf-8-sig（带 BOM）→ utf-8 → gb18030 → gbk → big5。
    这样保证断网离线也能用，且不会把文件读成乱码。
    """
    for enc in [default, "utf-8-sig", "gb18030", "gbk", "big5"]:
        try:
            with open(path, "r", encoding=enc) as f:
                f.read(4096)
            return enc
        except (UnicodeDecodeError, LookupError):
            continue
    return default


def file_size(path):
    """返回文件字节数，文件不存在时返回 0。"""
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def save_table(df, path):
    """把 DataFrame 保存到本地文件，按扩展名选择格式。

    - .xlsx  → Excel
    - .json  → JSON（records，保留中文）
    - 其它    → CSV（utf-8-sig，Excel 直接打开不乱码）
    """
    if not isinstance(df, pd.DataFrame):
        log("当前结果不是表格，无法保存。", "ERROR")
        return
    ensure_dir(os.path.dirname(os.path.abspath(path)))
    if path.lower().endswith(".xlsx"):
        df.to_excel(path, index=False)
    elif path.lower().endswith(".json"):
        df.to_json(path, orient="records", force_ascii=False)
    else:
        df.to_csv(path, index=False, encoding="utf-8-sig")
    log("已保存到 {}".format(os.path.abspath(path)))
