# -*- coding: utf-8 -*-
"""文本文件基本操作：读写、编码、分行分句、去空行、去重、统计。

所有读写都在本地完成，支持 UTF-8 / GBK 等常见中文编码。
"""
import os
import re

from . import utils


def read_text(path, encoding=None):
    """读取 TXT 全文，自动探测编码。"""
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    enc = encoding or utils.detect_encoding(path)
    with open(path, "r", encoding=enc) as f:
        return f.read()


def write_text(path, text, encoding="utf-8"):
    """把字符串写入本地 TXT 文件。"""
    utils.ensure_dir(os.path.dirname(os.path.abspath(path)))
    with open(path, "w", encoding=encoding) as f:
        f.write(text)
    utils.log("已保存到 {}".format(os.path.abspath(path)))


def split_lines(text):
    """按行拆分，返回行列表（含空行，供后续去空行使用）。"""
    return text.splitlines()


def split_sentences(text):
    """按中文句末标点分句，返回去掉空白的句子列表。"""
    parts = re.split(r"(?<=[。！？!?；;])", text)
    return [p.strip() for p in parts if p.strip()]


def remove_blank_lines(text):
    """去掉空行，返回新的字符串。"""
    return "\n".join(ln for ln in text.splitlines() if ln.strip() != "")


def dedup_lines(text):
    """按行去重（保持顺序）。"""
    seen = set()
    out = []
    for ln in text.splitlines():
        if ln not in seen:
            seen.add(ln)
            out.append(ln)
    return "\n".join(out)


def stats(text):
    """统计行数、字数等，返回 dict，同时打印中文摘要。"""
    lines = text.splitlines()
    n_lines = len(lines)
    n_nonblank = sum(1 for ln in lines if ln.strip())
    n_chars = len(text)
    n_chars_no_space = len(re.sub(r"\s", "", text))
    n_unique = len(set(lines))
    utils.log("行数：{}（其中非空 {} 行）".format(n_lines, n_nonblank))
    utils.log("字符数：{}（去掉空白后 {}）".format(n_chars, n_chars_no_space))
    utils.log("去重后行数：{}".format(n_unique))
    return {
        "lines": n_lines, "nonblank": n_nonblank,
        "chars": n_chars, "chars_no_space": n_chars_no_space,
        "unique": n_unique,
    }
