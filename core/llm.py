# -*- coding: utf-8 -*-
"""可选：接入本地大模型（Ollama）做自然语言解析。

说明：
  - 这是「可选项」：不装 Ollama 时完全不影响，智能体照常用规则匹配。
  - 只有规则没匹配上的指令，才会尝试交给本地模型翻译成一个规范指令。
  - 纯标准库实现（urllib），不新增任何第三方依赖。
  - 模型与地址可用环境变量覆盖：
      DATA_AGENT_OLLAMA_URL    默认 http://127.0.0.1:11434
      DATA_AGENT_OLLAMA_MODEL  默认 qwen2.5:7b
"""
import json
import os
import urllib.request

OLLAMA_URL = os.environ.get("DATA_AGENT_OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("DATA_AGENT_OLLAMA_MODEL", "qwen2.5:7b")


def is_available(timeout=1.5):
    """本地 Ollama 是否在运行。"""
    try:
        req = urllib.request.Request(OLLAMA_URL + "/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def _chat(prompt, timeout=30):
    body = json.dumps({
        "model": OLLAMA_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": 0},
    }).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL + "/api/chat", data=body,
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8"))
    return data.get("message", {}).get("content", "").strip()


_PROMPT = (
    "你是文件数据处理智能体的命令解析器。把用户的自然语言请求翻译成一个规范指令，"
    "只输出指令本身（单行），不要任何解释、引号或标点。\n\n"
    "可用的指令（示例）：\n"
    "读取 data/sample.csv\n"
    "查看前几行\n"
    "查看列名\n"
    "绘图 柱状 城市 工资\n"
    "绘图 饼图 城市\n"
    "工资 从高到低排序\n"
    "工资 最高的前 3 个\n"
    "一键清洗\n"
    "分组 城市 平均 工资\n"
    "筛选 工资 大于 10000\n"
    "情感分析 data/notes.txt\n"
    "分词 data/notes.txt\n\n"
    "当前已载入表格的列：{columns}\n\n"
    "用户请求：{text}\n\n"
    "规范指令："
)


def parse_command(text, columns=None):
    """把自然语言翻译成规范指令；Ollama 不可用或失败时返回 None。"""
    if not is_available():
        return None
    col_str = "、".join(str(c) for c in (columns or [])) or "（暂无表格）"
    try:
        out = _chat(_PROMPT.format(columns=col_str, text=text))
    except Exception:
        return None
    out = out.strip().strip("`").strip()
    # 有些模型会包代码块 ```...```，去掉
    if out.startswith("```"):
        parts = out.split("```")
        if len(parts) >= 2:
            out = parts[1].strip()
    if not out or len(out) > 200:
        return None
    return out
