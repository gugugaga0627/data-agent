# -*- coding: utf-8 -*-
"""轻量自然语言理解（NLU）：把用户输入做归一化、复合指令拆分和意图识别。

本模块是纯函数集合，不联网、不调用在线 API、不执行任意代码。
"""

import re

# 礼貌/口语前缀（请、帮我、麻烦你…）——去掉后不改变原意
_PREFIX_RE = re.compile(
    r"^(请帮我|帮我|请你|能否|可以|能不能|我想|我要|给我|劳驾|拜托|麻烦|请)[，,、\s]*"
)
# 句尾标点
_SUFFIX_RE = re.compile(r"[。！!？?、，,；;]+$")

# 复合指令分隔词：一句话里出现这些词，就拆成多步依次执行
_STEP_SEP_RE = re.compile(
    r"(然后|接着|再然后|之后|然后再|并且|同时|；|;|第一步|第二步|第三步|第四步)"
)

# 意图关键词表（按优先级排列；前面的意图优先命中）
_INTENT_MAP = [
    ("load", ("读取", "读入", "打开", "加载", "导入", "载入", "read", "load")),
    ("visualize", ("绘图", "画图", "图表", "可视化", "画一张", "画个", "plot", "chart")),
    ("sentiment", ("情感", "情绪", "正负面", "态度", "好评", "差评", "sentiment")),
    ("chinese", ("分词", "词频", "高频词", "关键词", "摘要", "词云", "jieba")),
    ("aggregate", ("分组", "聚合", "透视", "交叉", "合并", "拼接",
                   "groupby", "pivot", "merge", "concat")),
    ("clean", ("清洗", "清理", "缺失", "填充", "去重", "类型转换", "字符串", "异常值",
               "dropna", "fillna")),
    ("select", ("选择", "筛选", "过滤", "排序", "抽样", "取行", "找出", "查询", "哪些",
                "满足", "select", "filter", "sort", "sample")),
    ("text", ("文本", "分行", "分句", "去空行", "字数", "txt")),
    ("save", ("保存", "导出", "另存为", "save", "export")),
    ("inspect", ("概览", "查看", "显示", "预览", "描述", "信息", "多少行", "多少列",
                 "前几行", "后几行", "head", "tail", "info", "describe", "shape", "columns")),
    ("help", ("帮助", "菜单", "help", "有哪些功能", "能做什么", "会什么")),
]


def normalize(s):
    """去掉礼貌前缀和句尾标点，返回干净的核心指令。"""
    c = s.strip()
    c = _PREFIX_RE.sub("", c)
    c = _SUFFIX_RE.sub("", c)
    return c.strip()


def split_steps(s):
    """把复合指令（先 A 再 B）拆成多个子指令。"""
    pieces = _STEP_SEP_RE.split(s)
    steps = []
    for piece in pieces:
        piece = piece.strip()
        if not piece:
            continue
        if _STEP_SEP_RE.fullmatch(piece):
            continue
        steps.append(piece)
    return steps


def detect_intent(s):
    """返回命中的意图标签（未识别返回 unknown）。"""
    low = s.lower()
    for intent, kws in _INTENT_MAP:
        for kw in kws:
            if kw.lower() in low:
                return intent
    return "unknown"
