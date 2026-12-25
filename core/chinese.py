# -*- coding: utf-8 -*-
"""中文文本分析：jieba 分词、停用词、词频统计、摘要式报告、可选词云。

依赖说明（离线）：
  - jieba 需要提前本地安装：pip install jieba，或离线下载 .whl 安装。
  - jieba 首次运行读取的是自带的本地词典，不联网。
  - 词云是可选项，需要 wordcloud + matplotlib，且要指定中文字体。
"""
import os
import re
from collections import Counter

from . import utils

# 内置小型中文停用词表（教学用，可再配合外部停用词文件扩展）
DEFAULT_STOPWORDS = set(
    "的 了 是 在 我 有 和 就 不 人 都 一 一个 上 也 很 到 说 要 去 你 会 "
    "着 没有 看 好 自己 这 那 他 她 它 们 与 及 或 但 而 因为 所以 如果 "
    "那么 这些 那些 这个 那个 什么 怎么 呢 吗 吧 啊 呀 哦 对于 关于 通过 "
    "已经 可以 我们 你们 他们 它们 进行 什么 一点 一下 还有 但是 于是 然而".split()
)


def _load_jieba():
    """尝试导入 jieba，未安装时给出中文提示并返回 None。"""
    try:
        import jieba  # noqa: F401
    except ImportError:
        utils.log("未安装 jieba，请先执行：pip install jieba（可离线用 .whl 安装）", "ERROR")
        return None
    return jieba


def load_stopwords(path=None):
    """加载停用词：优先用户提供的文件，否则用内置表。"""
    if path and os.path.exists(path):
        with open(path, "r", encoding=utils.detect_encoding(path)) as f:
            return set(f.read().split())
    return DEFAULT_STOPWORDS


def segment(text, stopwords=None):
    """中文分词：去掉停用词、纯符号/纯数字，返回词列表。"""
    jieba = _load_jieba()
    if jieba is None:
        return []
    sw = stopwords if stopwords is not None else DEFAULT_STOPWORDS
    out = []
    for w in jieba.lcut(text):
        w = w.strip()
        if not w or w in sw:
            continue
        if re.fullmatch(r"[\W\d]+", w):  # 纯标点/纯数字
            continue
        out.append(w)
    return out


def word_freq(words, top=20):
    """词频统计，返回 (词, 次数) 列表，按次数降序取前 top 个。"""
    return Counter(words).most_common(top)


def summarize(text, top=20):
    """生成中文文本摘要式报告（字符串）。"""
    words = segment(text)
    freq = word_freq(words, top)
    lines = [
        "中文文本分析报告",
        "=" * 30,
        "分词后词数：{}，去重词数：{}".format(len(words), len(set(words))),
        "高频词 Top {}：".format(top),
    ]
    for w, n in freq:
        lines.append("  {}：{} 次".format(w, n))
    return "\n".join(lines)


def make_wordcloud(text, out_path="output/wordcloud.png", font_path=None):
    """可选：生成本地词云，全程离线。

    需要额外安装：pip install wordcloud matplotlib（离线 .whl）。
    font_path 需指向一个中文字体，例如 Windows 的
    C:/Windows/Fonts/msyh.ttc（微软雅黑），否则中文会显示成方块。
    """
    try:
        from wordcloud import WordCloud
    except ImportError:
        utils.log("未安装 wordcloud / matplotlib，跳过词云生成。"
                  "请 pip install wordcloud matplotlib", "ERROR")
        return None
    words = " ".join(segment(text))
    if not words.strip():
        utils.log("没有可用词，无法生成词云。", "WARN")
        return None
    kwargs = {"width": 800, "height": 600, "background_color": "white"}
    if font_path and os.path.exists(font_path):
        kwargs["font_path"] = font_path
    else:
        utils.log("未指定有效中文字体，中文可能显示为方块。", "WARN")
    utils.ensure_dir(os.path.dirname(os.path.abspath(out_path)))
    WordCloud(**kwargs).generate(words).to_file(out_path)
    utils.log("词云已保存到 {}".format(os.path.abspath(out_path)))
    return out_path
