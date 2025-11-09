# Evaluation & Prompt-testing (本地使用说明)
本说明文档记录了用于评估 prompt 调整效果的脚本、运行方式，以及在编辑/调试过程中产生或使用到的过程文件。

## 概览

测评脚本：

- `scripts/evaluate_prompts.py` — 支持用 CSV 或 Hugging Face 数据集做批量评估，计算 token-level F1（含中日韩字符友好分词）、关键词 Jaccard、与“LM 语义相似度”（调用仓库内 `query_rewriter.context_similarity`）。脚本还会导出可视化图表与 per-example 报告。

输出/过程文件（测评运行或脚本编辑时会产生）：

- `report/eval_results_{baseline|custom}.csv` — per-example 结果表（包含 `question, gold, pred, f1, pred_tokens, gold_tokens, match_count, pred_len, gold_len, judgment, lm_sim, keyword_score, primary_score, primary_match, f1_match, primary_or_f1` 等列）。
- `report/eval_results_*.html` / `.txt` — 人类可读的报告（简洁表格和逐例文本）。
- `report/eval_dist_*.png` — F1 分布图（PNG）。
- `report/eval_per_example_*.png` — 每例条形图（显示原始 CSV index: question 前缀便于回溯）。
- `report/unanswered_for_augmentation.csv` — 当模型返回明显占位、演示或错误的回答时（被判为“未回答/失败”），脚本会把该例记录到此文件以便后续数据增强。
- `data/processed_web_security_short.csv.bak` — 若使用 `replace_csv_with_formatted.py` 覆盖 CSV，脚本会先把旧 CSV 备份为 `.bak`。

代码/行为变更记录（与测评相关）

- `scripts/evaluate_prompts.py`:
  - 新增对 CJK 的混合分词（每个汉字单独为 token，ASCII 连续字母为 token）以更合理计算 F1。
  - 新增 `keyword_score`（Jaccard）與 `lm_sim`（仓库内语义相似度函数），并引入 `primary_score = max(keyword_score, lm_sim)` 作为“以关键词/语义为主”的主要判定信号。
  - 增加 `--primary-threshold`、`--lm-threshold`、`--keyword-threshold`、`--f1-threshold` 等命令行参数，默认较为宽松（便于把注意力放在关键词和语义上）。
  - 支持 `--exclude-previous`：过滤掉 `report/eval_results_*.csv` 中已出现的问题，以便下一次取新样例。
  - 在无 `--random-seed` 时使用系统随机种子并打印出来，便于重现。默认也支持通过 `--random-seed` 固定抽样。
  - 增加 `primary_or_f1` 列（当 `primary_match` 或 `f1_match` 任一成立时视为通过），并在 summary 中打印该指标。

## 快速上手（PowerShell）

1. 激活已有 conda 环境 `rag`（请勿新建环境）：

```powershell
conda activate rag
```

2. （可选）若你想用项目内的 `data/formatted_web_security.txt` 覆盖短 CSV：

```powershell
python .\scripts\replace_csv_with_formatted.py --input .\data\formatted_web_security.txt --output .\data\processed_web_security_short.csv
```

3. 运行评估（小样例 smoke test）：

```powershell
python .\scripts\evaluate_prompts.py --input-csv .\data\processed_web_security_short.csv --limit 5 --max-attempts 200
```

常用参数说明：

- `--input-csv`：指定本地 CSV（优先）。如不提供会尝试从 Hugging Face 下载 `Conard/web_security`。
- `--limit`：要采样评估的样本数。
- `--random-seed`：可选，固定采样种子以复现实验。
- `--exclude-previous`：从候选池中排除已有 `report/eval_results_*.csv` 中的问题，用于“换一批数据”。
- `--primary-threshold`：`primary_score`（max(keyword, lm)）的阈值，默认 `0.25`。
- `--f1-threshold`：F1 的判定阈值，默认 `0.35`（已放宽以纳入部分匹配）。

4. 结果文件位置

- `report/` 下会生成上述 CSV/HTML/TXT/PNG 文件。打开 `report/eval_results_baseline.csv` 用 Excel 或 pandas 快速查看。

## 故障排查（常见问题）

- 模型返回的是演示文本 / 占位文本（如“这是预置演示回答”）导致 F1 很低：脚本会把这类例子记录到 `report/unanswered_for_augmentation.csv` 并跳过，这样不会消耗目标样本数。

- 后端不可达（`/api/chat` 超时或 连接被拒绝）：
  - 检查 `.env` 中 `BASE_URL` 是否正确，或启动本地后端：
    ```powershell
    conda activate rag
    uvicorn server.main:app --reload --port 8000
    ```
  - 脚本在失败时会尝试回退到 `attack_defense_bot.api_client.get_dialogue` 的直接接口（若配置了 token）。

出现：
```
网络请求错误: HTTPConnectionPool(host='10.1.0.220', port=9002): Read timed out. (read timeout=10)
```
解决办法（Linux / macOS / WSL）：
```bash
export no_proxy="localhost,127.0.0.1,10.1.0.220"

API_CLIENT_TIMEOUT=60 EVAL_CHAT_TIMEOUT=60 python scripts/evaluate_prompts.py --input-csv data/processed_web_security_short.csv --limit 5 --max-attempts 200

```


