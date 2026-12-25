# -*- coding: utf-8 -*-
"""数据可视化：本地离线用 matplotlib 画图（柱状/条形/折线/饼图/直方图/散点）。

依赖说明（离线）：
  - 需要提前安装：pip install matplotlib（可离线 .whl 安装）。
  - 使用 Agg 后端，不弹窗，直接保存 PNG 到本地。
  - 中文字体默认微软雅黑；系统缺少该字体时中文可能显示为方块。
"""
import os

import pandas as pd

from . import utils


def _plt():
    """导入 matplotlib 并做好后端 + 中文字体设置，未安装时返回 None。"""
    try:
        import matplotlib
        matplotlib.use("Agg")  # 无界面后端，直接存图，不弹窗
        import matplotlib.pyplot as plt
    except ImportError:
        utils.log("未安装 matplotlib，请先执行：pip install matplotlib（可离线 .whl）", "ERROR")
        return None
    # Linux 云端优先 Noto CJK，Windows 本地回退微软雅黑，保证中文不乱码/不变方块
    plt.rcParams["font.sans-serif"] = [
        "Noto Sans CJK SC", "Noto Sans CJK JP", "WenQuanYi Zen Hei",
        "Microsoft YaHei", "SimHei", "sans-serif",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    return plt


def plot(df, kind="bar", x=None, y=None, out_path=None, title=None):
    """按类型画一张图并保存。

    参数：
        kind: bar / barh / line / pie / hist / scatter
        x, y: 列名。pie / hist 只需 x；bar / barh / line 需要 x(分类) + y(数值)；
              scatter 需要 x + y 两个数值列。
    返回：保存的文件绝对路径；失败返回 None。
    """
    plt = _plt()
    if plt is None:
        return None
    if df is None or df.empty:
        utils.log("当前表格为空，无法绘图。", "WARN")
        return None
    kind = (kind or "bar").lower()
    if kind not in ("bar", "barh", "line", "pie", "hist", "scatter"):
        utils.log("不支持的图表类型：{}（支持 bar/barh/line/pie/hist/scatter）".format(kind), "WARN")
        return None
    if x is None or x not in df.columns:
        utils.log("请指定存在的列名，例如：绘图 柱状 城市 工资 或 绘图 饼图 部门", "WARN")
        return None

    out_path = out_path or os.path.join("output", "chart_{}.png".format(kind))
    utils.ensure_dir(os.path.dirname(os.path.abspath(out_path)))

    if kind == "pie":
        counts = df[x].value_counts()
        counts.plot(kind="pie", autopct="%1.1f%%", startangle=90)
        plt.ylabel("")
        title = title or "{} 的分布".format(x)
    elif kind == "hist":
        if not pd.api.types.is_numeric_dtype(df[x]):
            utils.log("直方图需要一个数值列，例如：绘图 直方图 工资", "WARN")
            return None
        df[x].dropna().plot(kind="hist", bins=20)
        title = title or "{} 的分布".format(x)
    elif kind == "scatter":
        if y is None or y not in df.columns:
            utils.log("散点图需要两个数值列，例如：绘图 散点 工资 年龄", "WARN")
            return None
        if not (pd.api.types.is_numeric_dtype(df[x]) and pd.api.types.is_numeric_dtype(df[y])):
            utils.log("散点图的两个列都必须是数值列。", "WARN")
            return None
        df.plot(kind="scatter", x=x, y=y)
        title = title or "{} vs {}".format(x, y)
    else:
        # bar / barh / line：对 x 分组后求 y 的平均值
        if y is None or y not in df.columns:
            utils.log("请同时指定分类列和数值列，例如：绘图 柱状 城市 工资", "WARN")
            return None
        if not pd.api.types.is_numeric_dtype(df[y]):
            utils.log("列「{}」不是数值列，无法求平均，请换一个数值列。".format(y), "WARN")
            return None
        series = df.groupby(x)[y].mean().sort_values()
        if kind == "bar":
            series.plot(kind="bar")
        elif kind == "barh":
            series.plot(kind="barh")
        else:  # line
            series.plot(kind="line", marker="o")
        title = title or "各{}的平均{}".format(x, y)

    plt.title(title or "图表")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()
    utils.log("图表已保存到 {}".format(os.path.abspath(out_path)))
    return os.path.abspath(out_path)
