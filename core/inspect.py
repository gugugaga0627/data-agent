# -*- coding: utf-8 -*-
"""基础查看：shape / columns / dtypes / head / info / describe / memory_usage。

这些是理解 DataFrame 结构（行索引、列标签、数据类型）的最基本操作。
"""
import pandas as pd

from . import utils


def overview(df):
    """打印数据集的整体概览：形状、列标签、类型、内存。"""
    if not isinstance(df, pd.DataFrame):
        utils.log("当前没有已读取的表格数据，请先执行「读取 <文件>」。", "WARN")
        return
    utils.log("数据形状 shape（行数, 列数）：{}".format(df.shape))
    utils.log("列标签 columns：{}".format(list(df.columns)))
    utils.log("行索引 index 范围：{} .. {}".format(df.index.min(), df.index.max()))
    print("--- 各列数据类型 dtypes ---")
    print(df.dtypes.to_string())
    utils.log("内存占用约 {}".format(
        utils.human_bytes(df.memory_usage(deep=True).sum())))


def head(df, n=5):
    """查看前 n 行。"""
    if not isinstance(df, pd.DataFrame):
        utils.log("当前没有表格数据。", "WARN")
        return
    print(df.head(n).to_string())


def tail(df, n=5):
    """查看后 n 行。"""
    if not isinstance(df, pd.DataFrame):
        utils.log("当前没有表格数据。", "WARN")
        return
    print(df.tail(n).to_string())


def info(df):
    """打印 info()：列数、非空数、dtype。"""
    if not isinstance(df, pd.DataFrame):
        utils.log("当前没有表格数据。", "WARN")
        return
    df.info()


def describe(df):
    """描述性统计（数值列），include='all' 同时覆盖文本列。"""
    if not isinstance(df, pd.DataFrame):
        utils.log("当前没有表格数据。", "WARN")
        return
    print(df.describe(include="all").to_string())


def memory(df):
    """逐列查看内存占用，合计后给出可读值。"""
    if not isinstance(df, pd.DataFrame):
        utils.log("当前没有表格数据。", "WARN")
        return
    s = df.memory_usage(deep=True)
    print(s.to_string())
    utils.log("内存合计 {}".format(utils.human_bytes(s.sum())))
