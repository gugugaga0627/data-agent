# -*- coding: utf-8 -*-
"""数据清洗与预处理：缺失值、重复值、类型转换、字符串、异常值、报告。"""
import os

import pandas as pd

from . import utils


def missing_report(df):
    """缺失值检测，返回 (报告 DataFrame, 缺失总数)。"""
    total = df.isna().sum()
    total_all = int(total.sum())
    rpt = pd.DataFrame({
        "列": total.index,
        "缺失数": total.values,
        "缺失比例": (total / max(len(df), 1)).round(4).values,
    })
    print(rpt.to_string(index=False))
    utils.log("共 {} 个缺失单元格。".format(total_all))
    return rpt, total_all


def dropna(df, how="any", subset=None):
    """删除含缺失值的行：how='any' 任一列缺失即删，'all' 全缺失才删。"""
    before = len(df)
    out = df.dropna(how=how, subset=subset)
    utils.log("删除缺失值：{} 行 → {} 行。".format(before, len(out)))
    return out


def fillna(df, value=None, method=None, columns=None):
    """填充缺失值。

    value  ：用固定值填充；method='ffill'/'bfill' 用前/后值填充；
    columns：只填充指定列。
    """
    df = df.copy()
    sub = df[columns] if columns is not None else df
    if method in ("ffill", "pad"):
        filled = sub.ffill()
    elif method in ("bfill", "backfill"):
        filled = sub.bfill()
    else:
        filled = sub.fillna(value)
    if columns is not None:
        df[columns] = filled
        return df
    return filled


def drop_duplicates(df, subset=None):
    """删除重复行，subset 指定按哪些列判断重复。"""
    before = len(df)
    out = df.drop_duplicates(subset=subset)
    utils.log("去重：{} 行 → {} 行。".format(before, len(out)))
    return out


def to_numeric(df, col):
    """把某列转成数值类型，转换失败的值变成 NaN（errors='coerce'）。"""
    if col not in df.columns:
        utils.log("列名不存在：{}".format(col), "ERROR")
        return df
    df = df.copy()
    df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def to_datetime(df, col, fmt=None):
    """把某列解析成日期类型。fmt 可指定格式，例如 '%Y-%m-%d'。"""
    if col not in df.columns:
        utils.log("列名不存在：{}".format(col), "ERROR")
        return df
    df = df.copy()
    df[col] = pd.to_datetime(df[col], format=fmt, errors="coerce")
    return df


def to_category(df, col):
    """把某列转成 category 类型，用于低基数列省内存。"""
    if col not in df.columns:
        utils.log("列名不存在：{}".format(col), "ERROR")
        return df
    df = df.copy()
    df[col] = df[col].astype("category")
    return df


def clean_string(df, col, action="strip"):
    """字符串处理。

    action 可选：
      strip     去掉首尾空白
      lower     转小写
      upper     转大写
      spaces    压缩连续空白
      fullwidth 全角转半角（NFKC 归一化，处理中文异常字符）
    """
    if col not in df.columns:
        utils.log("列名不存在：{}".format(col), "ERROR")
        return df
    df = df.copy()
    s = df[col].astype(str)
    if action == "strip":
        df[col] = s.str.strip()
    elif action == "lower":
        df[col] = s.str.lower()
    elif action == "upper":
        df[col] = s.str.upper()
    elif action == "spaces":
        df[col] = s.str.replace(r"\s+", " ", regex=True).str.strip()
    elif action == "fullwidth":
        df[col] = s.str.normalize("NFKC")
    else:
        utils.log("不支持的字符串操作：{}".format(action), "ERROR")
    return df


def outliers_iqr(df, col):
    """用 IQR 法识别数值列的异常值，返回 (正常区间, 异常值 DataFrame)。"""
    s = pd.to_numeric(df[col], errors="coerce")
    q1 = s.quantile(0.25)
    q3 = s.quantile(0.75)
    iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    mask = (s < lo) | (s > hi)
    utils.log("列「{}」：Q1={:.2f}  Q3={:.2f}  IQR={:.2f}  "
              "正常区间 [{:.2f}, {:.2f}]".format(col, q1, q3, iqr, lo, hi))
    utils.log("发现 {} 个异常值。".format(int(mask.sum())))
    return (lo, hi), df[mask]


def report(before, after, path=None):
    """生成清洗前后对比报告，并可选写入文件。"""
    def stat(d):
        return "{} 行 × {} 列，缺失 {} 个".format(
            d.shape[0], d.shape[1], int(d.isna().sum().sum()))
    txt = "清洗前：{}\n清洗后：{}".format(stat(before), stat(after))
    utils.log(txt)
    if path:
        utils.ensure_dir(os.path.dirname(os.path.abspath(path)))
        with open(path, "w", encoding="utf-8") as f:
            f.write("数据清洗报告\n" + "=" * 30 + "\n" + txt + "\n")
        utils.log("清洗报告已保存到 {}".format(path))
    return txt
