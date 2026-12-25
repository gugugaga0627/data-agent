# -*- coding: utf-8 -*-
"""文件数据处理智能体 —— Streamlit 网页版。

复用 agent.py 的 DataAgent，把用户输入的指令交给它执行，
用 redirect_stdout 捕获 print 输出，以对话形式展示，
并自动把「绘图」命令生成的 PNG 显示出来。

本地运行：
    pip install -r requirements.txt
    streamlit run streamlit_app.py
"""
import contextlib
import glob
import io
import os

import streamlit as st

from agent import DataAgent

BASE = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE)  # 让 output/、logs/、data/ 等相对路径始终指向项目目录

st.set_page_config(page_title="文件数据处理智能体", page_icon="📊", layout="wide")


def run_command(cmd):
    """执行一条指令，返回 (文本回复, 本次新生成的图表路径列表)。"""
    before = set(glob.glob(os.path.join(BASE, "output", "*.png")))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            st.session_state.agent.dispatch(cmd)
        except Exception as e:  # 兜底，避免界面报错
            print("操作失败：{}".format(e))
    after = set(glob.glob(os.path.join(BASE, "output", "*.png")))
    new_charts = sorted(after - before)
    return buf.getvalue().strip(), new_charts


# ---- 会话状态 ----
if "agent" not in st.session_state:
    st.session_state.agent = DataAgent()
if "messages" not in st.session_state:
    st.session_state.messages = []  # {"role", "content", "charts"}
if "last_upload" not in st.session_state:
    st.session_state.last_upload = None

agent = st.session_state.agent


def push_message(role, content, charts=None):
    st.session_state.messages.append(
        {"role": role, "content": content, "charts": charts or []})


# ---- 侧边栏 ----
with st.sidebar:
    st.header("📊 文件数据处理智能体")
    st.caption("本地规则引擎 · 不调用外部 AI · 数据不上传")

    # 上传文件
    uploaded = st.file_uploader(
        "上传数据文件", type=["csv", "xlsx", "xls", "json", "txt"],
        help="支持 CSV / Excel(.xlsx/.xls) / JSON / TXT",
    )
    if uploaded is not None and st.session_state.last_upload != uploaded.name:
        st.session_state.last_upload = uploaded.name
        os.makedirs(os.path.join(BASE, "uploads"), exist_ok=True)
        save_path = os.path.join(BASE, "uploads", uploaded.name)
        with open(save_path, "wb") as f:
            f.write(uploaded.getbuffer())
        reply, _ = run_command("读取 " + save_path)
        push_message("user", "上传并读取：{}".format(uploaded.name))
        push_message("assistant", reply or "（已读取）")
        st.rerun()

    st.divider()
    st.markdown("**快捷指令**（点击发送）")
    for q in [
        "概览", "查看前10行", "统计描述",
        "缺失值报告", "一键清洗",
        "分组 城市 平均", "排序 工资 降序",
        "绘图 柱状 城市 工资", "绘图 饼图 部门",
        "情感分析 data/notes.txt", "帮助",
    ]:
        if st.button(q, use_container_width=True):
            reply, charts = run_command(q)
            push_message("user", q)
            push_message("assistant", reply, charts)
            st.rerun()

    st.divider()
    if st.button("🔄 清空会话", use_container_width=True):
        st.session_state.agent = DataAgent()
        st.session_state.messages = []
        st.session_state.last_upload = None
        st.rerun()

    st.markdown("**当前数据**")
    if agent.df is not None:
        st.write("表格：{} 行 × {} 列".format(agent.df.shape[0], agent.df.shape[1]))
        csv = agent.df.to_csv(index=False).encode("utf-8-sig")
        st.download_button("⬇️ 下载结果 CSV", csv, file_name="result.csv",
                           mime="text/csv", use_container_width=True)
    elif agent.txt is not None:
        st.write("文本：{} 字符".format(len(agent.txt)))
    else:
        st.write("（尚未读取数据）")


# ---- 主区 ----
st.title("📊 文件数据处理智能体")
st.caption("上传数据文件，或用自然语言下指令。输入「帮助」查看全部指令；"
           "例如：`读取 data/sample.csv`、`分组 城市 平均`、`绘图 饼图 部门`。")


def render_message(m):
    with st.chat_message(m["role"]):
        if m["content"]:
            if m["role"] == "assistant":
                # 用等宽代码块，保持表格/列对齐
                st.markdown("```\n{}\n```".format(m["content"]))
            else:
                st.markdown(m["content"])
        for p in m.get("charts", []):
            if os.path.isfile(p):
                st.image(p, caption=os.path.basename(p))


# 历史消息
for m in st.session_state.messages:
    render_message(m)

# 输入框
prompt = st.chat_input("输入指令，例如：读取 data/sample.csv 或 分组 城市 平均")

if prompt:
    push_message("user", prompt)
    with st.chat_message("user"):
        st.markdown(prompt)
    reply, charts = run_command(prompt)
    push_message("assistant", reply, charts)
    with st.chat_message("assistant"):
        if reply:
            st.markdown("```\n{}\n```".format(reply))
        for p in charts:
            if os.path.isfile(p):
                st.image(p, caption=os.path.basename(p))
