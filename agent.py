# -*- coding: utf-8 -*-
"""文件数据处理智能体 —— 本地命令行入口。

数据流：
    用户输入（自然语言 / 菜单序号） → dispatch 解析 → 调用 core 模块 → 输出
"""
import os
import re
import time

from core import utils, io_data, inspect, select, clean, aggregate, text, chinese, sentiment, visualize, nlu, llm


class DataAgent:
    """文件数据处理智能体。"""

    def __init__(self):
        self.df = None          # 当前表格 DataFrame
        self.df_path = None     # 当前表格来源文件
        self.txt = None         # 当前文本内容（字符串）
        self.txt_path = None    # 当前文本来源文件
        self.out_dir = "output"
        self.log_dir = "logs"
        utils.init_log(self.log_dir)
        utils.ensure_dir(self.out_dir)
        utils.log("文件数据处理智能体已启动（本地离线模式）。")

    # ---------- 帮助与菜单 ----------
    def print_help(self):
        print("""
==== 可用指令（输入序号或自然语言均可） ====
  1  读取 <文件>            例如：读取 data/sample.csv（支持 csv/xlsx/json/txt）
  2  概览 / 查看前N行 / 后N行 / 列类型 / 统计描述 / 内存
  3  选择列 <列1 列2>       例如：选择列 姓名 工资
  4  筛选 <列> <比较符> <值> 例如：筛选 工资 > 10000 或 筛选 城市 contains 北京
  5  排序 <列> [降序]       例如：排序 工资 降序
  6  去重 / 抽样 N         例如：去重；抽样 3
  7  取行 <起> <止>         例如：取行 0 5（iloc 左闭右开）
  8  缺失值报告 / 删除缺失值 / 填充缺失值
  9  类型转换 <列> <数值|日期|类别>  字符串清洗 <列> [strip|fullwidth|lower|upper]
 10  异常值 <列>            用 IQR 法识别异常值
 11  一键清洗               填充缺失+去重+去空白，输出清洗前后对比
 12  分组 <列> [平均|求和|计数|最大|最小]  透视 <行> <列> <值>
 13  拼接 <文件1> <文件2>    / 合并 <文件1> <文件2> [键]
 14  内存建议               检查 dtype 并给出 category 转换建议
 15  文本 <文件>            读取 TXT；统计 / 分行 / 分句 / 去空行 / 去重
 16  分词 <文件> / 词频 <文件> / 文本摘要 <文件>
 17  情感分析 <文件>        逐句判断正面/负面/无法判断
 18  词云 <文件> [字体路径] 可选，需安装 wordcloud
 19  保存 <路径>            把当前表格结果保存到本地
 20  绘图 <类型> [X列] [Y列] 例如：绘图 柱状 城市 工资（支持 柱状/条形/折线/饼图/直方图/散点）
  21  帮助 / 菜单
  0  退出
=========================================
==== 自然语言与复合指令 ====
  支持「请 / 帮我 / 麻烦」开头、口语化列名，以及「先 A 再 B」式多步指令。
  示例：帮我读取 data/sample.csv 然后按工资从高到低排序
        哪个城市工资最高 / 年龄最大的3人
=========================================
""")

    # ---------- 主循环 ----------
    def run(self):
        self.print_help()
        while True:
            try:
                raw = input("\n指令> ").strip()
            except (EOFError, KeyboardInterrupt):
                utils.log("再见。")
                break
            if not raw:
                continue
            if raw in ("0", "exit", "quit", "退出", "q", "Q"):
                utils.log("再见。")
                break
            try:
                self.dispatch(raw)
            except FileNotFoundError:
                utils.log("文件不存在，请检查路径。", "ERROR")
            except UnicodeDecodeError:
                utils.log("文件编码无法识别（支持 UTF-8 / GBK）。", "ERROR")
            except Exception as e:  # 兜底，避免程序崩溃
                utils.log("操作失败：{}".format(e), "ERROR")

    # ---------- 解析辅助 ----------
    def _extract_path(self, s):
        """从输入里挑出形如 xxx.csv / xxx.xlsx / xxx.json / xxx.txt 的路径。"""
        for tok in s.split():
            t = tok.strip('"').strip("'")
            if t.lower().endswith((".csv", ".xlsx", ".xls", ".json", ".txt")):
                return t
        return None

    def _match_column(self, s):
        """从输入文本里找当前 DataFrame 中出现的列名。"""
        if self.df is None:
            return None
        for col in self.df.columns:
            if str(col) in s:
                return col
        return None

    def _match_columns(self, s):
        """从输入文本里找出所有出现的列名，按出现位置排序返回。"""
        if self.df is None:
            return []
        found = []
        for col in self.df.columns:
            idx = s.find(str(col))
            if idx >= 0:
                found.append((idx, col))
        found.sort(key=lambda t: t[0])
        return [col for _, col in found]

    @staticmethod
    def _extract_int(s, default):
        m = re.search(r"(\d+)", s)
        return int(m.group(1)) if m else default

    def _require_df(self):
        if self.df is None:
            utils.log("当前没有表格数据，请先执行「读取 <文件>」。", "WARN")
            return False
        return True

    # ---------- 读取 ----------
    def load(self, path):
        kind, data = io_data.read_file(path)
        if kind == "table":
            self.df = data
            self.df_path = path
            utils.log("已读取表格 {}：{} 行 × {} 列".format(
                path, data.shape[0], data.shape[1]))
            inspect.overview(data)
        else:
            self.txt = data
            self.txt_path = path
            utils.log("已读取文本 {}：共 {} 字符".format(path, len(data)))

    # ---------- 基础查看 ----------
    def do_inspect(self, c):
        if not self._require_df():
            return
        if "内存" in c and "建议" not in c:
            inspect.memory(self.df)
        elif "描述" in c or "describe" in c or "统计描述" in c:
            inspect.describe(self.df)
        elif "类型" in c or "dtypes" in c:
            print(self.df.dtypes.to_string())
        elif ("前" in c and "行" in c) or "head" in c or "查看前" in c:
            inspect.head(self.df, self._extract_int(c, 5))
        elif ("后" in c and "行" in c) or "tail" in c:
            inspect.tail(self.df, self._extract_int(c, 5))
        elif "info" in c or "信息" in c:
            inspect.info(self.df)
        else:
            inspect.overview(self.df)

    # ---------- 选择 / 筛选 / 排序 / 去重 / 抽样 ----------
    def do_select(self, c):
        if not self._require_df():
            return
        # 选择列
        if "选择" in c or "select" in c:
            cols = [t for t in c.split() if t in self.df.columns]
            if cols:
                self.df = select.select_columns(self.df, cols)
                print(self.df.head().to_string())
            else:
                utils.log("请写出要选择的列名，例如：选择列 姓名 工资", "WARN")
            return
        # 排序
        if "排序" in c or "sort" in c:
            col = self._match_column(c)
            if col:
                desc = any(k in c for k in ("降序", "desc", "从高到低", "从大到小"))
                self.df = select.sort_df(self.df, col, ascending=not desc)
                print(self.df.head().to_string())
            else:
                utils.log("请写出排序列名，例如：排序 工资 降序", "WARN")
            return
        # 去重
        if "去重" in c or "dedup" in c:
            self.df = select.drop_duplicates(self.df)
            return
        # 抽样
        if "抽样" in c or "sample" in c:
            n = self._extract_int(c, 5)
            self.df = select.sample_df(self.df, n=n)
            print(self.df.to_string())
            return
        # 取行
        if "取行" in c or "iloc" in c:
            nums = re.findall(r"\d+", c)
            start = int(nums[0]) if nums else 0
            end = int(nums[1]) if len(nums) > 1 else None
            self.df = select.iloc_rows(self.df, start, end)
            print(self.df.to_string())
            return
        # 筛选
        if "筛选" in c or "filter" in c or "过滤" in c:
            self._do_filter(c)
            return

    def _do_filter(self, c):
        col = self._match_column(c)
        if not col:
            utils.log("请写出筛选列名。", "WARN")
            return
        if "contains" in c or "包含" in c:
            op = "contains"
        else:
            for op in ["!=", ">=", "<=", "==", ">", "<"]:
                if op in c:
                    break
            else:
                utils.log("请写出比较符，例如：筛选 工资 > 10000", "WARN")
                return
        # 取比较符之后的值（去掉中文和多余空格）
        tail = c.split(op, 1)[-1].strip()
        value = tail.split()[0] if tail else None
        if value is None:
            utils.log("请写出比较值。", "WARN")
            return
        self.df = select.filter_rows(self.df, col, op, value)
        utils.log("筛选后共 {} 行。".format(len(self.df)))
        print(self.df.head().to_string())

    # ---------- 清洗 ----------
    def do_clean(self, c):
        if not self._require_df():
            return
        if "缺失值报告" in c or "缺失报告" in c:
            clean.missing_report(self.df)
            return
        if "删除缺失" in c or "dropna" in c:
            self.df = clean.dropna(self.df)
            return
        if "填充缺失" in c or "填充" in c:
            self.df = clean.fillna(self.df, value="未知")
            utils.log("已用「未知」填充（也可在代码里改成均值/中位数）。")
            return
        if "异常值" in c or "outlier" in c:
            col = self._match_column(c)
            if col:
                clean.outliers_iqr(self.df, col)
            return
        if "类型转换" in c:
            col = self._match_column(c)
            if not col:
                utils.log("请写出要转换的列名。", "WARN")
                return
            if "日期" in c:
                self.df = clean.to_datetime(self.df, col)
            elif "类别" in c or "category" in c:
                self.df = clean.to_category(self.df, col)
            else:
                self.df = clean.to_numeric(self.df, col)
            print(self.df.dtypes.to_string())
            return
        if "字符串" in c or "strip" in c or "fullwidth" in c:
            col = self._match_column(c)
            if not col:
                utils.log("请写出要处理的列名。", "WARN")
                return
            if "fullwidth" in c or "全角" in c:
                action = "fullwidth"
            elif "lower" in c:
                action = "lower"
            elif "upper" in c:
                action = "upper"
            else:
                action = "strip"
            self.df = clean.clean_string(self.df, col, action)
            print(self.df[col].head().to_string())
            return
        # 默认：一键清洗
        self._pipeline_clean()

    def _pipeline_clean(self):
        before = self.df.copy()
        out = self.df.copy()
        # 数值列用中位数填充，文本列用“未知”填充
        for col in out.columns:
            if out[col].dtype in ("int64", "float64"):
                out[col] = out[col].fillna(out[col].median())
            else:
                out[col] = out[col].fillna("未知")
        out = out.drop_duplicates()
        for col in out.columns:
            if out[col].dtype == "object":
                out[col] = out[col].astype(str).str.strip()
        self.df = out
        clean.report(before, out, path=os.path.join(self.out_dir, "clean_report.txt"))
        utils.save_table(out, os.path.join(self.out_dir, "cleaned.csv"))

    # ---------- 聚合 / 透视 / 整合 ----------
    def do_aggregate(self, c):
        if not self._require_df():
            return
        if "分组" in c or "groupby" in c:
            col = self._match_column(c)
            if not col:
                utils.log("请写出分组列，例如：分组 城市 平均", "WARN")
                return
            if "求和" in c or "sum" in c:
                func = "sum"
            elif "最大" in c:
                func = "max"
            elif "最小" in c:
                func = "min"
            elif "计数" in c or "count" in c:
                func = "count"
            else:
                func = "mean"
            res = aggregate.groupby(self.df, [col], funcs=[func])
            if res is not None:
                print(res.to_string())
                utils.save_table(res, os.path.join(self.out_dir, "groupby_{}.csv".format(col)))
            return
        if "透视" in c or "pivot" in c:
            cols = [t for t in c.split() if t in self.df.columns]
            if len(cols) >= 3:
                res = aggregate.pivot_table(self.df, cols[0], cols[1], cols[2])
                print(res.to_string())
                utils.save_table(res, os.path.join(self.out_dir, "pivot.csv"))
            else:
                utils.log("透视需要：行列、列列、值列，例如：透视 城市 部门 工资", "WARN")
            return
        if "交叉" in c or "crosstab" in c:
            cols = [t for t in c.split() if t in self.df.columns]
            if len(cols) >= 2:
                res = aggregate.crosstab(self.df, cols[0], cols[1])
                print(res.to_string())
            else:
                utils.log("交叉表需要两个列，例如：交叉 城市 部门", "WARN")
            return
        if "合并" in c or "merge" in c:
            paths = [self._extract_path(c)]
            # 简单支持：合并 a.csv b.csv
            toks = [t.strip('"') for t in c.split() if t.lower().endswith((".csv", ".xlsx", ".json"))]
            if len(toks) >= 2:
                _, a = io_data.read_file(toks[0])
                _, b = io_data.read_file(toks[1])
                res = aggregate.merge(a, b)
                if res is not None:
                    self.df = res
                    print(res.head().to_string())
                    utils.log("合并后 {} 行 × {} 列。".format(res.shape[0], res.shape[1]))
            else:
                utils.log("合并需要两个文件，例如：合并 a.csv b.csv", "WARN")
            return
        if "拼接" in c or "concat" in c:
            toks = [t.strip('"') for t in c.split() if t.lower().endswith((".csv", ".xlsx", ".json"))]
            if toks:
                res = aggregate.concat_files(toks)
                if res is not None:
                    self.df = res
                    print(res.head().to_string())
                    utils.log("拼接后 {} 行 × {} 列。".format(res.shape[0], res.shape[1]))
            else:
                utils.log("拼接需要文件列表，例如：拼接 a.csv b.csv", "WARN")
            return

    # ---------- 性能 / 内存 ----------
    def do_perf(self):
        if not self._require_df():
            return
        io_data.perf_advice(self.df)
        utils.log("数据规模边界提示：pandas 适合一次性载入内存的数据（通常 < 数 GB）。"
                  "更大数据请用分块读取、Polars、Dask 或数据库。")

    # ---------- 文本 ----------
    def do_text(self, c):
        path = self._extract_path(c)
        if path:
            try:
                self.txt = text.read_text(path)
                self.txt_path = path
                utils.log("已读取文本 {}：{} 字符".format(path, len(self.txt)))
            except FileNotFoundError:
                utils.log("文件不存在：{}".format(path), "ERROR")
                return
        if self.txt is None:
            utils.log("请先「文本 <文件>」读取一个 TXT。", "WARN")
            return
        if "统计" in c or "字数" in c:
            text.stats(self.txt)
        elif "分行" in c:
            for i, ln in enumerate(text.split_lines(self.txt)):
                print("{}: {}".format(i, ln))
        elif "分句" in c:
            for i, s in enumerate(text.split_sentences(self.txt)):
                print("{}: {}".format(i, s))
        elif "去空行" in c:
            self.txt = text.remove_blank_lines(self.txt)
            utils.log("已去掉空行。")
        elif "去重" in c:
            self.txt = text.dedup_lines(self.txt)
            utils.log("已按行去重。")
        elif "保存" in c and self.txt_path:
            out = os.path.join(self.out_dir, "text_out.txt")
            text.write_text(out, self.txt)
        else:
            print(self.txt[:500])

    # ---------- 中文分析 ----------
    def do_chinese(self, c):
        if self.txt is None:
            path = self._extract_path(c)
            if path:
                self.txt = text.read_text(path)
                self.txt_path = path
        if self.txt is None:
            utils.log("请先「文本 <文件>」读取一个 TXT，再分词/词频。", "WARN")
            return
        if "词云" in c:
            chinese.make_wordcloud(self.txt, os.path.join(self.out_dir, "wordcloud.png"),
                                   font_path=r"C:/Windows/Fonts/msyh.ttc")
            return
        if "词频" in c or "高频词" in c:
            words = chinese.segment(self.txt)
            for w, n in chinese.word_freq(words, 20):
                print("  {}：{} 次".format(w, n))
            return
        if "摘要" in c or "报告" in c:
            rep = chinese.summarize(self.txt, 20)
            print(rep)
            with open(os.path.join(self.out_dir, "chinese_report.txt"), "w", encoding="utf-8") as f:
                f.write(rep)
            utils.log("报告已保存到 output/chinese_report.txt")
            return
        # 默认：分词
        words = chinese.segment(self.txt)
        utils.log("分词结果（{} 个词）：".format(len(words)))
        print(" / ".join(words[:200]))

    # ---------- 情感 ----------
    def do_sentiment(self, c):
        if self.txt is None:
            path = self._extract_path(c)
            if path:
                self.txt = text.read_text(path)
                self.txt_path = path
        if self.txt is None:
            utils.log("请「情感分析 <文件>」或先「文本 <文件>」读取内容。", "WARN")
            return
        results = sentiment.analyze_sentences(self.txt)
        # 汇总
        from collections import Counter
        cnt = Counter(r["polarity"] for r in results)
        utils.log("汇总：{}".format(dict(cnt)))
        rep = "\n".join("{}|{}|{}".format(r["polarity"], r["score"], r["text"]) for r in results)
        with open(os.path.join(self.out_dir, "sentiment_report.txt"), "w", encoding="utf-8") as f:
            f.write("情感分析报告\n" + "=" * 30 + "\n" + rep + "\n")
        utils.log("报告已保存到 output/sentiment_report.txt")

    # ---------- 保存 ----------
    def do_save(self, c):
        path = self._extract_path(c)
        if not path:
            # 用户可能直接说“保存 xxx”，尝试取最后一个 token
            toks = c.split()
            path = toks[-1].strip('"') if toks else None
        if not path:
            utils.log("请指定保存路径，例如：保存 output/result.csv", "WARN")
            return
        if self.df is not None:
            utils.save_table(self.df, path)
        elif self.txt is not None:
            text.write_text(path, self.txt)
        else:
            utils.log("当前没有可保存的内容。", "WARN")

    # ---------- 可视化 ----------
    def do_visualize(self, c):
        if not self._require_df():
            return
        # 解析图表类型（默认柱状图）
        kind = "bar"
        if "条形" in c or "barh" in c or "横向" in c:
            kind = "barh"
        elif "折线" in c or "line" in c:
            kind = "line"
        elif "饼" in c or "pie" in c:
            kind = "pie"
        elif "直方" in c or "hist" in c:
            kind = "hist"
        elif "散点" in c or "scatter" in c:
            kind = "scatter"
        elif "柱状" in c or "bar" in c:
            kind = "bar"

        cols = self._match_columns(c)
        x = cols[0] if len(cols) >= 1 else None
        y = cols[1] if len(cols) >= 2 else None
        if x is None:
            utils.log("请指定列名，例如：绘图 柱状 城市 工资 或 绘图 饼图 部门", "WARN")
            return
        out = os.path.join(self.out_dir, "chart_{}_{}.png".format(kind, time.strftime("%Y%m%d_%H%M%S")))
        visualize.plot(self.df, kind=kind, x=x, y=y, out_path=out)

    # ---------- 排名 / 口语排序查询（"工资最高""哪个最多"） ----------
    def _do_rank(self, c):
        if not self._require_df():
            return
        # 排序值 = 紧邻「最高/最低/最大/最小/最多/最少」前面的那个列
        target_col = None
        m = re.search(r"(最高|最低|最大|最小|最多|最少)", c)
        if m:
            prefix = c[:m.start()]
            best = -1
            for col in self.df.columns:
                idx = prefix.rfind(str(col))
                if idx > best:
                    best = idx
                    target_col = col
        if target_col is None:
            cols = self._match_columns(c)
            target_col = cols[0] if cols else None
        if target_col is None:
            utils.log("请写出列名，例如：工资最高的城市 或 年龄最大的3人", "WARN")
            return
        ascending = any(k in c for k in ("最低", "最小", "最少", "升序", "从低到高", "从小到大"))
        self.df = select.sort_df(self.df, target_col, ascending=ascending)
        n = self._extract_int(c, 5)
        utils.log("已按「{}」{} 排列，显示前 {} 行：".format(target_col, "升序" if ascending else "降序", n))
        print(self.df.head(n).to_string())

    # ---------- 总调度 ----------
    def dispatch(self, raw):
        c = nlu.normalize(raw)
        if not c:
            return
        steps = nlu.split_steps(c)
        if len(steps) > 1:
            utils.log("识别到复合指令，共 {} 步：{}".format(len(steps), " → ".join(steps)))
        for step in steps:
            self._dispatch_one(step)

    def _dispatch_one(self, c, allow_llm=True):
        if c.isdigit():  # 菜单序号
            self.run_menu(int(c))
            return
        if any(k in c for k in ("帮助", "菜单", "help", "能做什么", "有哪些功能", "会什么")):
            self.print_help()
        elif any(k in c for k in ("读取", "读入", "打开", "加载", "导入", "载入", "read", "load")):
            p = self._extract_path(c)
            if p:
                self.load(p)
            else:
                utils.log("请写出文件名，例如：读取 data/sample.csv", "WARN")
        elif any(k in c for k in ("分组", "透视", "交叉", "合并", "拼接", "groupby", "pivot", "merge", "concat")):
            self.do_aggregate(c)
        elif any(k in c for k in ("情感", "情绪", "正负面", "态度", "sentiment")):
            self.do_sentiment(c)
        elif any(k in c for k in ("绘图", "画图", "图表", "可视化", "画一张", "画个", "plot", "chart",
                                   "饼图", "饼状图", "柱状图", "柱形图", "条形图", "折线图", "直方图", "散点图", "环形图", "环图")):
            self.do_visualize(c)
        elif any(k in c for k in ("分词", "词频", "高频词", "关键词", "摘要", "词云", "jieba")):
            self.do_chinese(c)
        elif any(k in c for k in ("文本", "分行", "分句", "去空行", "字数", "txt")):
            self.do_text(c)
        elif any(k in c for k in ("清洗", "清理", "缺失", "填充", "去重", "类型转换", "字符串", "异常值", "dropna", "fillna")):
            self.do_clean(c)
        elif any(k in c for k in ("最高", "最低", "最大", "最小", "最多", "最少")):
            self._do_rank(c)
        elif any(k in c for k in ("选择", "筛选", "过滤", "排序", "抽样", "取行", "找出", "查询", "哪些", "满足", "select", "filter", "sort", "sample")):
            self.do_select(c)
        elif "内存" in c or "建议" in c or "memory" in c:
            self.do_perf()
        elif any(k in c for k in ("保存", "导出", "另存为", "save", "export")):
            self.do_save(c)
        elif any(k in c for k in ("概览", "查看", "显示", "预览", "描述", "类型", "信息", "多少行", "多少列", "看看", "看下", "前几行", "后几行", "shape", "columns", "head", "info", "describe")):
            self.do_inspect(c)
        else:
            if allow_llm:
                cols = list(self.df.columns) if self.df is not None else []
                cmd = llm.parse_command(c, cols)
                if cmd and cmd != c:
                    utils.log("已用本地模型理解：{}".format(cmd.replace("\n", " → ")))
                    for line in cmd.splitlines():
                        line = line.strip()
                        if line:
                            self._dispatch_one(line, allow_llm=False)
                    return
            utils.log("未识别指令：{}（输入「帮助」查看支持的操作）".format(c), "WARN")

    def run_menu(self, num):
        """按菜单序号执行（与自然语言命令等价）。"""
        menu = {
            1: "读取 data/sample.csv", 2: "概览", 3: "选择列 姓名 工资",
            4: "筛选 工资 > 10000", 5: "排序 工资 降序", 6: "去重",
            7: "取行 0 5", 8: "缺失值报告", 9: "类型转换 工资 数值",
            10: "异常值 工资", 11: "一键清洗", 12: "分组 城市 平均",
            13: "拼接", 14: "内存建议", 15: "文本 data/notes.txt",
            16: "分词 data/notes.txt", 17: "情感分析 data/notes.txt",
            18: "词云", 19: "保存", 20: "绘图 柱状 城市 工资", 21: "帮助", 0: "退出",
        }
        if num == 0:
            return
        if num in menu:
            utils.log("执行菜单 {}：{}".format(num, menu[num]))
            if num != 1 and num != 15 and num != 16 and num != 17:
                self.dispatch(menu[num])
            else:
                self.dispatch(menu[num])
        else:
            utils.log("无效序号：{}".format(num), "WARN")


if __name__ == "__main__":
    DataAgent().run()
