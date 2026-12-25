# -*- coding: utf-8 -*-
"""数据入口：从本地 CSV / Excel / JSON / TXT 读取数据，以及大文件分块。

只读本地文件，不上传、不联网。支持的文件类型见 SUPPORTED。
"""
import os
import pandas as pd

from . import utils

SUPPORTED = {".csv", ".xlsx", ".xls", ".json", ".txt"}


def check_size(path):
    """读取表格前检查文件大小，过大时给出警告与替代方案。"""
    size = utils.file_size(path)
    if size > utils.BIG_FILE_THRESHOLD:
        utils.log(
            "警告：文件 {} 约 {}，直接一次性读入可能耗尽内存。"
            "建议使用分块读取（chunk）或改用 Polars / Dask / 数据库。".format(
                os.path.basename(path), utils.human_bytes(size)), "WARN")
    return size


def read_file(path, **kwargs):
    """按扩展名自动选择读取方式，返回 (kind, data)。

    kind == 'table' 时 data 是 DataFrame；
    kind == 'text'  时 data 是字符串。
    """
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        check_size(path)
        return "table", read_csv(path, **kwargs)
    if ext in (".xlsx", ".xls"):
        return "table", read_excel(path, **kwargs)
    if ext == ".json":
        return "table", read_json(path, **kwargs)
    if ext == ".txt":
        return "text", read_txt(path, **kwargs)
    raise ValueError("暂不支持的文件类型：{}（支持 {}）".format(ext, SUPPORTED))


def read_csv(path, **kwargs):
    """读取 CSV，自动探测编码。可传 encoding 覆盖。"""
    enc = kwargs.pop("encoding", utils.detect_encoding(path))
    return pd.read_csv(path, encoding=enc, **kwargs)


def read_csv_chunks(path, chunksize=100000, **kwargs):
    """分块读取大 CSV，返回一个可迭代对象（每块是一个 DataFrame）。

    用法：
        for chunk in read_csv_chunks("big.csv", chunksize=100000):
            # 对每一块做处理，处理完即释放内存
    """
    enc = kwargs.pop("encoding", utils.detect_encoding(path))
    return pd.read_csv(path, encoding=enc, chunksize=chunksize, **kwargs)


def read_excel(path, sheet_name=0, **kwargs):
    """读取 Excel（.xlsx 依赖 openpyxl，.xls 依赖 xlrd）。"""
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == ".xls":
            return pd.read_excel(path, sheet_name=sheet_name, engine="xlrd", **kwargs)
        return pd.read_excel(path, sheet_name=sheet_name, engine="openpyxl", **kwargs)
    except ImportError:
        engine = "xlrd" if ext == ".xls" else "openpyxl"
        raise RuntimeError(
            "读取 .{} 文件需要 {} 库。请先安装：pip install {}（离线可用 .whl）".format(
                ext, engine, engine))


def read_json(path, **kwargs):
    """读取 JSON 文件为 DataFrame。"""
    return pd.read_json(path, **kwargs)


def read_txt(path, encoding=None, **kwargs):
    """读取 TXT 全文为字符串，自动探测编码。"""
    enc = encoding or utils.detect_encoding(path)
    with open(path, "r", encoding=enc) as f:
        return f.read()


def sheet_names(path):
    """列出 Excel 的工作表名，方便用户选择 sheet。"""
    try:
        return pd.ExcelFile(path).sheet_names
    except Exception:
        return []


def perf_advice(df):
    """检查 dtype 与内存占用，给出类别型（category）转换建议。

    这是“性能边界”模块的核心：对象列如果唯一值占比低，
    转成 category 通常能省大量内存。
    """
    mem = df.memory_usage(deep=True)
    utils.log("当前内存占用约 {}".format(utils.human_bytes(mem.sum())))
    print(mem.to_string())
    for col in df.columns:
        if df[col].dtype == "object":
            ratio = df[col].nunique(dropna=True) / max(len(df), 1)
            if ratio < 0.5:
                utils.log(
                    "建议把列「{}」转成 category：唯一值 {} 个，占比 {:.1%}，"
                    "可显著降低内存。".format(col, df[col].nunique(dropna=True), ratio))
    return mem.sum()
