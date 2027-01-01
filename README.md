# PaperPush · 论文日报

每天从 arXiv 的五个 AI 相关分类选出最多 10 篇近期论文。先用中文摘要和三条要点筛选，再展开英文摘要，或直接打开 arXiv 原文和 PDF。

**[打开论文日报](https://liuying527.github.io/PaperPush/)** · [往期数据](./data/) · [查看采集流程](./.github/workflows/daily_papers.yml)

## 怎么读

- 选日期、按分类筛选，点卡片上的 ★ 收藏论文。浏览和收藏无需登录，也无需 API 密钥。
- 当天没有数据时，首页会尝试加载昨天的日报。更早的内容可以在历史页按日期查找。
- 想追问某篇论文，可在设置里填写自己的 DeepSeek API 密钥，再点「提问」。例如，问它“这项工作的主要对照方法是什么？摘要里哪些结论缺少实验细节？”

**阅读范围**　日报根据论文标题和原始摘要的前 2,000 个字符生成。问答使用论文卡片和对话上下文，不会自动下载 PDF。引用结果或复现实验前，请核对原文。

## 论文如何入选

[采集脚本](./fetch_papers.py) 按提交时间从 `cs.AI`、`cs.LG`、`cs.CL`、`cs.CV`、`cs.RO` 各取最近 4 条记录。脚本按 arXiv ID 去重，每个来源分类先取至多 2 篇，再用剩余候选补足 10 篇。相邻两期可能出现相同论文。

GitHub Actions 计划每天北京时间 10:00 运行。脚本调用 DeepSeek 生成中英文摘要和中文要点，并将结果写入 `data/YYYY-MM-DD.json`。日期对应采集日，论文的发表时间单独保存在 `published` 字段。

## 本地预览与更新

在仓库根目录运行以下命令，然后打开 [本地页面](http://127.0.0.1:8000/)。预览现有日报只需要 Python，无需安装采集依赖。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

如需重新采集，在另一个终端使用 Python 3.11 运行以下命令。脚本会先写临时文件，写完再替换同日的 JSON 文件。

```sh
python -m pip install -r requirements.txt
python fetch_papers.py
```

首次采集时，没有密钥也能抓取论文，摘要位置会显示配置提示。要生成双语摘要，请在运行前设置环境变量 `DEEPSEEK_API_KEY`。若在自己的 Fork 中运行，请把同名密钥存入 Actions Secrets，允许工作流写入仓库内容，再从 **Actions → Daily Paper Fetch** 手动运行一次，检查生成的 JSON。

如果没有抓到任何论文，脚本会停止，不发布空日报。同日已有非空日报时，缺少来源分类、篇数减少、缺少密钥或摘要生成失败都会使本次更新中止，原文件保留。可运行 `python -m unittest -v test_fetch_papers` 离线验证这些情况。

## 数据与隐私

浏览器将收藏、聊天记录和用户输入的 API 密钥保存在 `localStorage`。提问会将论文上下文及最近的对话发送给 DeepSeek。登录后，收藏和最近 100 条聊天记录可同步到 Supabase。请勿在共享设备保存密钥。

独立部署前，请在 [index.html](./index.html) 中改用自己的 Supabase 项目和可发布密钥。同步依赖 `sync_data` 表，按 `user_id` 与 `app_name` 的组合区分记录。为每位用户设置仅允许访问自己记录的行级安全策略。请勿把 DeepSeek 密钥或 Supabase 服务端密钥写入前端源码。
