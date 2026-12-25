# 文件数据处理智能体（Streamlit 网页版）

本地离线、规则驱动的文件数据处理智能体，打包成 Streamlit 网页应用，
可免费部署到 [Streamlit Community Cloud](https://streamlit.io/cloud)。

## 功能

- 读取 CSV / Excel(.xlsx/.xls) / JSON / TXT
- 概览、选择列、筛选、排序、去重、抽样、取行
- 缺失值/重复值处理、一键清洗、类型转换、异常值检测（IQR）
- 分组聚合、透视表、交叉表、合并、拼接
- 中文分词、词频、文本摘要、情感分析
- 数据可视化（柱状/条形/折线/饼图/直方图/散点）
- 自然语言指令（如「帮我读取 data/sample.csv 再按工资从高到低排序」）

## 本地运行

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## 部署到 Streamlit Community Cloud（免费）

### 第 1 步：推送到 GitHub（需要 GitHub 账号）

在本目录打开终端：

```bash
git init
git add .
git commit -m "init data-agent streamlit app"
git branch -M main
git remote add origin https://github.com/<你的用户名>/data-agent.git
git push -u origin main
```

> 先在 GitHub 上新建一个空仓库（**Public 公开**，免费版只支持公开仓库），
> 再把上面 `<你的用户名>` 换成你自己的。

### 第 2 步：在 Streamlit Cloud 部署

1. 打开 <https://share.streamlit.io>，用 GitHub 账号登录。
2. 点 **New app** → **Existing repo**。
3. 依次选择：仓库 `data-agent`、分支 `main`、主文件 `streamlit_app.py`。
4. 点 **Deploy**，等 1~2 分钟。

### 第 3 步：访问

部署完成后，应用地址是：

```
https://<应用名>.streamlit.app
```

应用名默认取仓库名（如 `data-agent.streamlit.app`），可在应用的
**Settings → General → App URL** 里改。

## 说明

- 免费版空闲一段时间后会休眠，再次访问自动唤醒（首次打开稍慢）。
- 图表中文依赖 `packages.txt` 里的 `fonts-noto-cjk` 字体包，部署时自动安装。
- 不调用任何外部 AI / 在线 API，数据只在当次会话内存中处理。

## 目录结构

```
data-agent-cloud/
├── streamlit_app.py        # Streamlit 入口
├── agent.py                # 智能体（指令解析与调度）
├── core/                   # 各功能模块
├── data/                   # 示例数据（sample.csv / notes.txt）
├── requirements.txt        # Python 依赖
├── packages.txt            # 系统包（中文字体）
├── .streamlit/config.toml  # 主题
└── README.md
```
