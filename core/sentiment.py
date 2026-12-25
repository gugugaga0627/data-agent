# -*- coding: utf-8 -*-
"""中文情感分析：基于本地情感词典 + 简单规则的方案，离线可用。

原理（词级规则，比纯计数更准一点）：
  1. 在文本里逐词匹配正面词 / 负面词；
  2. 若某个情感词前最多 2 个字内出现否定词（不、没、别、未），
     则把它的极性反转（“开心”→负面，“卡”→“不卡”变正面）；
  3. 得分 = 所有情感词的极性之和；正面词记 +1、负面词记 -1，反转后取相反符号；
  4. 没有任何情感词命中时，明确返回“无法判断”，不编造结果。

可选：安装 SnowNLP 作为补充（本地模型，不联网）。
"""
from . import utils

# 内置小型情感词典（教学用，可按需扩充）
POSITIVE = set(
    "好 棒 赞 喜欢 开心 高兴 满意 优秀 不错 靠谱 稳定 顺利 漂亮 完美 精彩 "
    "给力 顶 支持 爱 感谢 舒服 便捷 清晰 快 强 实惠 值 惊喜 温馨 贴心 友好 "
    "热情 认真 负责 高效 准确 流畅 智能 良心 好评 快乐 幸福 治愈 萌 可爱 "
    "简单 易用 好看 便宜 划算 丰富 有趣 厉害 靠谱 赞 好用 顺畅".split()
)

NEGATIVE = set(
    "差 糟 讨厌 生气 难过 失望 差劲 不行 垃圾 烂 卡 慢 贵 坑 烦 累 苦 难 "
    "复杂 难用 难懂 崩溃 报错 错误 失败 丢失 拖延 敷衍 冷漠 粗心 低效 不准 "
    "卡顿 闪退 臭 丑 心疼 委屈 郁闷 愤怒 无语 恶心 差评 不满 遗憾 后悔 "
    "糟糕 难吃 报错 崩溃 卡顿 闪退".split()
)

# 否定词：情感词前面 2 个字内出现这些字，则极性反转
NEGATIONS = set("不 没 别 未".split())


def _positions(text, word):
    """返回 word 在 text 中所有出现位置（起始下标）的列表。"""
    idxs, start = [], 0
    while True:
        i = text.find(word, start)
        if i == -1:
            return idxs
        idxs.append(i)
        start = i + 1


def _is_negated(text, pos):
    """判断位置 pos 的情感词是否被前面的否定词否定。"""
    start = max(0, pos - 2)
    return any(ch in NEGATIONS for ch in text[start:pos])


def analyze(text, use_snownlp=False):
    """分析一段文本的情感，返回 dict。

    返回字段：
      polarity   正面 / 负面 / 中性 / 无法判断
      score      情感得分（正=偏正面，负=偏负面）
      confidence 简单置信度 0~1
      reason     无法判断时的说明
    """
    text = str(text).strip()
    if not text:
        return {"text": text, "polarity": "无法判断", "score": 0,
                "confidence": 0, "reason": "文本为空"}

    if use_snownlp:
        r = _snownlp_analyze(text)
        if r is not None:
            return r

    score = 0
    pos_hits, neg_hits = [], []
    covered = set()  # 已匹配过的字符位置，避免“差劲”和“差”重复计数

    def scan(lex, kind):
        nonlocal score, covered
        for w in sorted(lex, key=len, reverse=True):  # 长词优先
            for i in _positions(text, w):
                span = set(range(i, i + len(w)))
                if span & covered:
                    continue
                covered |= span
                if _is_negated(text, i):
                    # 反转：正面词被否定→负面；负面词被否定→正面
                    (neg_hits if kind == "pos" else pos_hits).append("不" + w)
                    score += -1 if kind == "pos" else 1
                else:
                    (pos_hits if kind == "pos" else neg_hits).append(w)
                    score += 1 if kind == "pos" else -1

    scan(POSITIVE, "pos")
    scan(NEGATIVE, "neg")

    total = len(pos_hits) + len(neg_hits)
    if total == 0:
        return {"text": text, "polarity": "无法判断", "score": 0,
                "confidence": 0, "reason": "未命中任何情感词，不编造结果"}

    if score > 0:
        polarity = "正面"
    elif score < 0:
        polarity = "负面"
    else:
        polarity = "中性"

    confidence = round(min(1.0, total / 3.0), 2)
    return {"text": text, "polarity": polarity, "score": score,
            "confidence": confidence,
            "positive": pos_hits, "negative": neg_hits, "reason": ""}


def _snownlp_analyze(text):
    """可选：用 SnowNLP 本地模型打分（0~1，越接近 1 越正面）。"""
    try:
        from snownlp import SnowNLP
    except ImportError:
        return None
    score = SnowNLP(text).sentiments
    if score > 0.55:
        polarity = "正面"
    elif score < 0.45:
        polarity = "负面"
    else:
        polarity = "中性"
    return {"text": text, "polarity": polarity, "score": round(score, 4),
            "confidence": round(abs(score - 0.5) * 2, 2),
            "reason": "SnowNLP 本地模型"}


def analyze_sentences(text):
    """按句分析整段文本的情感，逐句打印，返回结果列表。"""
    from . import text as text_mod
    sentences = text_mod.split_sentences(text)
    results = []
    for s in sentences:
        r = analyze(s)
        results.append(r)
        line = "「{}」→ {}(得分 {})".format(s[:24], r["polarity"], r["score"])
        if r["reason"]:
            line += "（{}）".format(r["reason"])
        utils.log(line)
    return results
