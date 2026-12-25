# -*- coding: utf-8 -*-
"""数据整合、聚合与透视：concat / merge / groupby / agg / pivot / crosstab。"""
import os

import pandas as pd

from . import utils, io_data


def concat_files(paths, axis=0):
    """把多个本地表格按行（axis=0）或列（axis=1）拼接。

    每个文件都用 io_data 的自动类型识别读取，非表格文件会跳过并提示。
    """
    frames = []
    for p in paths:
        if not os.path.exists(p):
            utils.log("文件不存在：{}，已跳过".format(p), "WARN")
            continue
        kind, d = io_data.read_file(p)
        if kind != "table":
            utils.log("{} 不是表格文件，已跳过".format(p), "WARN")
            continue
        frames.append(d)
    if not frames:
        utils.log("没有可拼接的表格。", "ERROR")
        return None
    return pd.concat(frames, axis=axis, ignore_index=True)


def merge(left, right, on=None, how="inner"):
    """按共同列合并两个 DataFrame（类似 SQL JOIN）。

    on 为空时自动取两个表共有的列作为合并键。
    """
    if on is None:
        on = list(set(left.columns) & set(right.columns))
        if not on:
            utils.log("两个表没有共同列，无法自动确定合并键。", "ERROR")
            return None
        utils.log("自动使用共同列作为合并键：{}".format(on))
    return pd.merge(left, right, on=on, how=how)


def groupby(df, by, funcs=None, agg_dict=None):
    """分组聚合。

    funcs 默认 ['count', 'mean', 'sum', 'max', 'min']，只对数值列生效；
    也可以传 agg_dict，例如 {'工资': ['mean', 'max']}。
    """
    if isinstance(by, str):
        by = [by]
    missing = [c for c in by if c not in df.columns]
    if missing:
        utils.log("分组列不存在：{}".format(missing), "ERROR")
        return None
    if agg_dict:
        return df.groupby(by).agg(agg_dict)
    funcs = funcs or ["count", "mean", "sum", "max", "min"]
    num_cols = df.select_dtypes(include="number").columns.tolist()
    targets = [c for c in num_cols if c not in by]
    if not targets:
        utils.log("没有可聚合的数值列，改为分组计数。", "WARN")
        return df.groupby(by).size().reset_index(name="count")
    return df.groupby(by)[targets].agg(funcs)


def pivot_table(df, index, columns, values, aggfunc="mean"):
    """数据透视表。"""
    return pd.pivot_table(df, index=index, columns=columns,
                          values=values, aggfunc=aggfunc)


def crosstab(df, index, columns):
    """交叉表（频数统计）。"""
    return pd.crosstab(df[index], df[columns])


def make_text_report(title, result):
    """把聚合结果转成简短的文字报告字符串。"""
    lines = [title, "=" * 30]
    lines.append(result.to_string())
    return "\n".join(lines)
