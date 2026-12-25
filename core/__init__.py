# -*- coding: utf-8 -*-
"""core 包：文件数据处理智能体的全部功能模块。

本智能体完全本地运行、不联网、不调用任何在线 API、不执行任意代码
（不使用 eval / exec），只把自然语言映射到一组预定义的安全操作。
"""
__all__ = [
    "utils", "io_data", "inspect", "select",
    "clean", "aggregate", "text", "chinese", "sentiment", "visualize", "nlu", "llm",
]
