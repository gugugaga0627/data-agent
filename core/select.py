# -*- coding: utf-8 -*-
"""数据读取、选择与索引：列选择、loc/iloc、布尔索引、排序、去重、抽样。

所有函数都带中文友好提示，出错时不会崩溃。
"""
import pandas as pd

from . import utils


def select_columns(df, cols):
    """按列标签选择若干列（df[cols] 语义）。列名不存在时给出提示。"""
    if not isinstance(df, pd.DataFrame):
        utils.log("当前没有表格数据。", "WARN")
        return df
    missing = [c for c in cols if c not in df.columns]
    if missing:
        utils.log("以下列名不存在：{}".format(missing), "ERROR")
        utils.log("实际列名：{}".format(list(df.columns)), "WARN")
        return df
    return df[cols]


def filter_rows(df, col, op, value):
    """按条件筛选（布尔索引）。

    op 支持：== != > >= < <= contains（包含）。
    value 会自动尝试转成与列一致的类型。
    """
    if not isinstance(df, pd.DataFrame):
        utils.log("当前没有表格数据。", "WARN")
        return df
    if col not in df.columns:
        utils.log("列名不存在：{}，请先查看 columns。".format(col), "ERROR")
        return df
    s = df[col]
    if s.dtype != object:  # 数值列把输入值转成数字再比较
        try:
            value = pd.to_numeric(value)
        except Exception:
            pass
    if op == "==":
        mask = s == value
    elif op == "!=":
        mask = s != value
    elif op == ">":
        mask = s > value
    elif op == ">=":
        mask = s >= value
    elif op == "<":
        mask = s < value
    elif op == "<=":
        mask = s <= value
    elif op == "contains":
        mask = s.astype(str).str.contains(str(value), na=False)
    else:
        utils.log("不支持的比较符：{}".format(op), "ERROR")
        return df
    return df[mask]


def sort_df(df, col, ascending=True):
    """按某列排序。"""
    if col not in df.columns:
        utils.log("列名不存在：{}".format(col), "ERROR")
        return df
    return df.sort_values(col, ascending=ascending)


def drop_duplicates(df, subset=None, keep="first"):
    """去重：subset 为空表示按整行去重。"""
    before = len(df)
    out = df.drop_duplicates(subset=subset, keep=keep)
    utils.log("去重：{} 行 → {} 行，去掉 {} 行。".format(before, len(out), before - len(out)))
    return out


def sample_df(df, n=None, frac=None, random_state=42):
    """随机抽样：n 表示抽多少行，frac 表示抽多少比例。"""
    if n is not None:
        return df.sample(n=min(int(n), len(df)), random_state=random_state)
    if frac is not None:
        return df.sample(frac=frac, random_state=random_state)
    return df


def iloc_rows(df, start=0, end=None):
    """按位置取行（iloc 语义：整数位置，左闭右开）。"""
    if end is None:
        end = len(df)
    if start < 0 or end > len(df):
        utils.log("索引越界：有效范围是 0 .. {}。".format(len(df)), "ERROR")
        return df
    return df.iloc[start:end]


def loc_rows(df, start=0, end=None):
    """按行标签取行（loc 语义）。仅当行标签是整数时才有直观意义。"""
    if end is None:
        end = df.index.max()
    return df.loc[start:end]
