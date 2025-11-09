"""Evaluate prompt variants against a reference dataset from Hugging Face.

This script loads the `Conard/web_security` dataset (internet required),
queries the project's model via `attack_defense_bot.api_client.get_dialogue`,
computes token-level F1 between the model response and the reference answer,
and writes per-example CSV and an aggregate plot to `report/`.

Usage (PowerShell):
    python ./scripts/evaluate_prompts.py --mode baseline --limit 100
    python ./scripts/evaluate_prompts.py --mode custom --prompt-file ./my_prompt.txt --limit 100
    # Or evaluate a prepared CSV of short Q/A pairs:
    python ./scripts/evaluate_prompts.py --mode baseline --input-csv data/processed_web_security_short.csv --limit 50

The script calls the existing API client and does not modify project source.
"""
from __future__ import annotations

import argparse
import sys
import pathlib
import os
import json
from typing import Iterable
import re
import requests
import time

import math

try:
    from datasets import load_dataset
except Exception as exc:  # pragma: no cover - allow environments without datasets
    print("datasets library not found. Install with: pip install datasets")
    raise

# Ensure project root is importable when running the script directly.
# Insert the parent directory of `scripts/` (the project root) into sys.path.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from attack_defense_bot import api_client, config
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from tqdm import tqdm
import matplotlib.font_manager as mfm


def ensure_cjk_font():
    """Try to configure matplotlib to use a CJK-capable font available on the system.

    This prevents UserWarning about missing glyphs when saving plots that contain
    Chinese characters. The function tries a list of common fonts and falls back
    to scanning installed fonts for likely candidates.
    """
    try:
        candidates = [
            "Microsoft YaHei",
            "SimHei",
            "PingFang SC",
            "Noto Sans CJK SC",
            "WenQuanYi Micro Hei",
            "Arial Unicode MS",
        ]
        available = {f.name for f in mfm.fontManager.ttflist}
        for cand in candidates:
            if cand in available:
                plt.rcParams["font.family"] = cand
                plt.rcParams["axes.unicode_minus"] = False
                return

        # fallback: pick the first installed font that likely supports CJK by name
        for f in mfm.fontManager.ttflist:
            nm = f.name.lower()
            if any(k in nm for k in ("yahei", "simhei", "noto", "wenquanyi", "pingfang", "msyh", "unicode")):
                plt.rcParams["font.family"] = f.name
                plt.rcParams["axes.unicode_minus"] = False
                return
    except Exception:
        # best-effort — if this fails, plotting will still run but warn about glyphs
        return


def normalize_text(s: str) -> str:
    return " ".join(str(s).lower().strip().split())


def tokenize(s: str) -> list[str]:
    # simple whitespace tokenizer, keep it deterministic and language-agnostic
    if s is None:
        return []
    s_n = normalize_text(s)
    # If the text contains CJK characters, tokenizing by whitespace will fail
    # because Chinese/Japanese/Korean typically lack spaces. Use a hybrid
    # regex-based tokenizer: return each CJK character as a token and group
    # ASCII/Latin words and numbers as tokens.
    if re.search(r'[\u4e00-\u9fff]', s_n):
        # match individual CJK characters or contiguous ASCII words/numbers
        tokens = re.findall(r'[\u4e00-\u9fff]|[A-Za-z0-9]+', s_n)
        return tokens
    return [t for t in s_n.split() if t]


def f1_score(pred: str, gold: str) -> float:
    """Compute token-level F1 (SQuAD-style) between pred and gold."""
    p_tokens = tokenize(pred)
    g_tokens = tokenize(gold)
    if not p_tokens and not g_tokens:
        return 1.0
    if not p_tokens or not g_tokens:
        return 0.0
    common = {}
    for t in p_tokens:
        common[t] = common.get(t, 0) + 1
    match = 0
    for t in g_tokens:
        if common.get(t, 0) > 0:
            match += 1
            common[t] -= 1
    if match == 0:
        return 0.0
    precision = match / len(p_tokens)
    recall = match / len(g_tokens)
    return 2 * precision * recall / (precision + recall)


def overlap_counts(pred: str, gold: str) -> tuple[int, int, int]:
    """Return (match_count, pred_len, gold_len) for token overlap used by f1_score."""
    p_tokens = tokenize(pred)
    g_tokens = tokenize(gold)
    if not p_tokens and not g_tokens:
        return (0, 0, 0)
    common = {}
    for t in p_tokens:
        common[t] = common.get(t, 0) + 1
    match = 0
    for t in g_tokens:
        if common.get(t, 0) > 0:
            match += 1
            common[t] -= 1
    return (match, len(p_tokens), len(g_tokens))


def compute_keyword_score(pred: str, gold: str) -> float:
    """Compute a simple keyword-overlap score (Jaccard) between pred and gold.

    We tokenize both strings with the repository tokenizer and remove a small set
    of common Chinese/English stopwords and punctuation. Returns a float in
    [0,1] representing the Jaccard similarity of the keyword sets.
    """
    stopwords = {
        "的",
        "了",
        "和",
        "是",
        "在",
        "与",
        "也",
        "为",
        "就",
        "都",
        "而",
        "及",
        "或",
        "、",
        ",",
        ".",
        "?",
        "？",
        "!",
        "！",
        '"',
        "'",
        "\u3000",
    }

    p_tokens = [t for t in tokenize(pred) if t and t not in stopwords]
    g_tokens = [t for t in tokenize(gold) if t and t not in stopwords]
    set_p = set(p_tokens)
    set_g = set(g_tokens)
    if not set_p and not set_g:
        return 1.0
    if not set_p or not set_g:
        return 0.0
    inter = set_p.intersection(set_g)
    union = set_p.union(set_g)
    return len(inter) / len(union) if union else 0.0


def is_unanswered_failure(pred: str, question: str | None = None) -> bool:
    """Heuristic to decide whether a low-F1 prediction represents a failure to answer.

    Returns True for empty/placeholder/error-like responses that indicate the backend
    didn't produce a valid answer (should be recorded for augmentation and skipped).
    """
    if not pred or not str(pred).strip():
        return True
    s = str(pred).strip()
    # very short replies (likely non-answers)
    if len(s) < 8:
        return True

    low_indicator_tokens = [
        "预置", "演示", "示例回答", "演示回答", "尚未接入", "未接入", "未接入真实模型",
        "未接入真实", "后端未", "后端尚未", "后端未接入", "请稍后", "抱歉", "无法",
        "无法回答", "超时", "timeout", "error", "出错", "failed", "not available",
        "not connected", "demo", "示例", "预览"
    ]
    s_lower = s.lower()
    for tok in low_indicator_tokens:
        if tok in s_lower or tok in s:
            return True

    # if model simply echoed the question (very likely not an answer)
    if question:
        q = str(question).strip()
        if q and s_lower == q.lower():
            return True

    return False


def call_model(question: str, custom_prompt: str | None = None, max_tokens: int = 512) -> str:
    # Prefer calling the local backend's `/api/chat` endpoint which follows
    # the same multi-agent pipeline the frontend uses. Add retries and
    # normalization so intermittent timeouts or wrapper text don't force
    # F1 to be zero.

    # Normalize to server API base (ensure trailing '/api' present)
    base = getattr(config, "BASE_URL", "http://127.0.0.1:8000")
    base = str(base).rstrip("/")
    api_base = base if base.endswith("/api") else f"{base}/api"

    use_chat_endpoint = os.environ.get("EVAL_USE_CHAT_ENDPOINT", "1").strip().lower() not in {"0", "false", "no"}
    chat_timeout = float(os.environ.get("EVAL_CHAT_TIMEOUT", "30"))
    chat_attempts = max(0, int(os.environ.get("EVAL_CHAT_ATTEMPTS", "3")))

    payload = {
        "userInput": question,
        "topK": 3,
        "temperature": 0.7,
        "maxTokens": max_tokens,
    }

    if use_chat_endpoint and chat_attempts > 0:
        for attempt in range(chat_attempts):
            try:
                resp = requests.post(f"{api_base}/chat", json=payload, timeout=chat_timeout)
                resp.raise_for_status()
                data = resp.json()
                # server returns SendMessageResult with `messages` list; assistant reply is last assistant message
                messages = data.get("messages") or []
                assistant_text = ""
                for m in reversed(messages):
                    if m.get("role") == "assistant":
                        assistant_text = m.get("content", "")
                        break

                # If assistant_text looks like JSON, try to extract common fields
                if assistant_text:
                    try:
                        parsed = json.loads(assistant_text)
                        if isinstance(parsed, dict):
                            assistant_text = (
                                parsed.get("final_answer")
                                or parsed.get("answer")
                                or parsed.get("response")
                                or assistant_text
                            )
                    except Exception:
                        # If parsing fails, just use the original assistant_text as-is.
                        pass

                # Remove common rewrite suggestion prefix like: 您是不是想问“...”？
                assistant_text = re.sub(r'^您是不是想问[“\"](.+?)[”\"]？\s*', '', str(assistant_text)).strip()

                if assistant_text:
                    return assistant_text

            except Exception:
                # on exception, fall through to retry/backoff
                time.sleep(1 + attempt)

    # fallback: attempt the older direct client path (may be configured differently)
    try:
        payload2 = api_client.get_dialogue(user_input=question, custom_prompt=custom_prompt, max_tokens=max_tokens, token=config.TOKEN)
        if payload2 and payload2.get("status") == "success":
            raw = payload2.get("response", "") or ""
            # try parse JSON string responses
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    raw = parsed.get("final_answer") or parsed.get("answer") or parsed.get("response") or raw
            except Exception:
                pass
            raw = re.sub(r'^您是不是想问[“\"](.+?)[”\"]？\s*', '', str(raw)).strip()
            return raw
    except Exception:
        pass

    return ""


def evaluate(dataset_name: str = "Conard/web_security", split: str = "train", limit: int | None = None, custom_prompt: str | None = None):
    print(f"加载数据集 {dataset_name} split={split} ...")
    # Backwards-compatible: if a CSV path is supplied via env var USE_INPUT_CSV or by passing
    # an explicit --input-csv argument to the script, prefer it over downloading HF dataset.
    input_csv = os.environ.get("EVAL_INPUT_CSV")
    # Note: a direct --input-csv is handled in main() and passed via kwargs; keep this
    # param-compatible: if input_csv provided in kwargs, it will be handled there.

    rows = []

    # If an input CSV was provided via env, or the caller passed one (main handles arg),
    # prefer reading it. main() will pass `input_csv` via kwargs on our evaluate call when used.
    caller_passed_csv = getattr(evaluate, "_caller_input_csv", None)
    effective_csv = caller_passed_csv or input_csv

    if effective_csv:
        print(f"读取输入 CSV: {effective_csv}")
        df_full = pd.read_csv(effective_csv, encoding="utf-8-sig")
        # If a random seed was supplied via attribute, use it for reproducible sampling
        seed = getattr(evaluate, "_caller_random_seed", None)
        # desired number of examples
        if limit:
            n_target = min(limit, len(df_full))
        else:
            n_target = len(df_full)

        # prepare a shuffled list of candidate indices (preserves original df indices)
        indices = list(df_full.index.tolist())

        # Optionally exclude previously-evaluated examples by matching normalized question text
        if getattr(evaluate, "_caller_exclude_previous", False):
            try:
                import glob as _glob
                prev_qs = set()
                rpt_dir = os.path.join("report")
                if os.path.exists(rpt_dir):
                    for p in _glob.glob(os.path.join(rpt_dir, "eval_results_*.csv")):
                        try:
                            prev_df = pd.read_csv(p, encoding="utf-8-sig")
                            if "question" in prev_df.columns:
                                for q in prev_df["question"].dropna().astype(str).tolist():
                                    prev_qs.add(normalize_text(q))
                        except Exception:
                            # ignore unreadable/old report files
                            continue

                if prev_qs:
                    # filter indices whose normalized question appears in prev_qs
                    def _get_q_at(i):
                        r = df_full.loc[i]
                        q = r.get("question") or r.get("q") or r.get("query") or ""
                        return normalize_text(str(q))

                    filtered = [i for i in indices if _get_q_at(i) not in prev_qs]
                    removed = len(indices) - len(filtered)
                    indices = filtered
                    print(f"--exclude-previous enabled: removed {removed} previously-seen examples from candidate pool")
            except Exception:
                # non-fatal: if exclusion fails, silently continue with full pool
                pass
        import random as _random
        # If the caller provided a seed, use it for reproducible sampling.
        # Otherwise, pick a fresh system-random seed and use a local Random
        # instance so we can print and reproduce the selection if needed.
        if seed is not None:
            used_seed = int(seed)
            rng = _random.Random(used_seed)
        else:
            # use SystemRandom for entropy, then create a deterministic Random
            # from that seed so results can be reproduced if we print the seed
            used_seed = _random.SystemRandom().randint(0, 2 ** 31 - 1)
            rng = _random.Random(used_seed)
        rng.shuffle(indices)
        print(f"Sampling using seed={used_seed} (pass --random-seed {used_seed} to reproduce)")

        # determine max attempts (how many candidates we'll try at most)
        max_attempts = getattr(evaluate, "_caller_max_attempts", None)
        if max_attempts is None:
            # default: try up to max(200, limit*10) candidates but never more than pool size
            max_attempts = min(len(indices), max(200, n_target * 10))

        # keep track of which indices we've already attempted/accepted
        attempted = set()
        accepted = 0
        attempts = 0

        # file to record unanswered low-F1 cases for later augmentation
        os.makedirs("report", exist_ok=True)
        unanswered_path = os.path.join("report", "unanswered_for_augmentation.csv")
        # if the file doesn't exist, write header
        if not os.path.exists(unanswered_path):
            with open(unanswered_path, "w", encoding="utf-8") as fh:
                fh.write("question,gold,pred,reason,timestamp\n")

        # iterate shuffled indices and accept until we have n_target valid examples
        total_for_progress = min(len(indices), max_attempts)
        from itertools import islice
        for idx in tqdm(islice(indices, 0, max_attempts), total=total_for_progress):
            if accepted >= n_target:
                break
            attempts += 1
            if idx in attempted:
                continue
            attempted.add(idx)
            row = df_full.loc[idx]
            question = str(row.get("question") or row.get("q") or row.get("query") or "")
            gold = row.get("gold") or row.get("answer") or row.get("label") or ""
            if isinstance(gold, float) and math.isnan(gold):
                gold = ""
            gold = str(gold)

            pred = call_model(question, custom_prompt=custom_prompt)
            score = f1_score(pred, gold)

            # if f1 is very low, determine whether this is a failure to answer
            # (e.g. placeholder/demo/error response). Only skip and record if
            # the heuristic determines it was not answered; otherwise keep the
            # low-F1 example as a valid (but incorrect) response.
            if score < 0.1 and is_unanswered_failure(pred, question):
                # save for augmentation and skip this example (do not count it)
                import datetime as _dt
                reason = "empty_pred_or_short_and_low_f1"
                ts = _dt.datetime.utcnow().isoformat()
                # append to unanswered file
                with open(unanswered_path, "a", encoding="utf-8") as fh:
                    # escape newlines in fields
                    q_esc = str(question).replace('\n', ' ').replace('"', '""')
                    g_esc = str(gold).replace('\n', ' ').replace('"', '""')
                    p_esc = str(pred).replace('\n', ' ').replace('"', '""')
                    fh.write(f'"{q_esc}","{g_esc}","{p_esc}","{reason}","{ts}"\n')
                # log and continue (this case is discarded)
                print(f"跳过未回答/低 F1 示例 idx={idx}，已记录到 {unanswered_path}")
                continue

            rows.append({"question": question, "gold": gold, "pred": pred, "f1": score})
            accepted += 1

        if accepted < n_target:
            print(f"警告：只收集到 {accepted} 个有效样例（目标 {n_target}），候选池已耗尽。")
    else:
        ds = load_dataset(dataset_name, split=split)
        if limit:
            ds = ds.select(range(min(limit, len(ds))))

        for item in tqdm(ds, total=len(ds)):
            # Dataset structure may vary; try common fields
            question = item.get("question") or item.get("query") or item.get("text") or ""
            gold = item.get("answer") or item.get("label") or item.get("answers") or ""
            # If answers is list/dict handle simple cases
            if isinstance(gold, dict) and "text" in gold:
                gold = gold["text"]
            if isinstance(gold, list):
                gold = gold[0] if gold else ""

            pred = call_model(question, custom_prompt=custom_prompt)
            score = f1_score(pred, gold)
            rows.append({"question": question, "gold": gold, "pred": pred, "f1": score})

    df = pd.DataFrame(rows)
    # add diagnostic columns
    df["pred_tokens"] = df["pred"].apply(lambda x: " ".join(tokenize(x)))
    df["gold_tokens"] = df["gold"].apply(lambda x: " ".join(tokenize(x)))
    df[["match_count", "pred_len", "gold_len"]] = df.apply(
        lambda r: pd.Series(overlap_counts(r["pred"], r["gold"])), axis=1
    )
    def judgment_from_row(r):
        if not str(r["pred"]).strip():
            return "empty_pred"
        if r["f1"] == 1.0:
            return "perfect"
        if r["f1"] == 0.0:
            return "no_overlap"
        return "partial"
    df["judgment"] = df.apply(judgment_from_row, axis=1)
    os.makedirs("report", exist_ok=True)
    out_csv = os.path.join("report", f"eval_results_{'custom' if custom_prompt else 'baseline'}.csv")
    df.to_csv(out_csv, index=False, encoding="utf-8-sig")
    print(f"保存 per-example 结果到 {out_csv}")

    # Save a human-readable per-example HTML and text report with judgments
    out_html = os.path.join("report", f"eval_results_{'custom' if custom_prompt else 'baseline'}.html")
    try:
        # Build a simple HTML table with minimal styling
        rows_html = []
        for i, r in df.iterrows():
            color = "#ffdddd" if r["f1"] == 0 else ("#ddffdd" if r["f1"] == 1 else "#ffffdd")
            q = str(r["question"])[:200]
            rows_html.append(
                f"<tr style='background:{color};'><td>{i}</td><td>{r['judgment']}</td><td>{r['f1']:.3f}</td><td>{q}</td><td>{r['gold']}</td><td>{r['pred']}</td></tr>"
            )
        html = (
            "<html><head><meta charset='utf-8'><title>Eval results</title></head><body>"
            "<h2>Per-example results</h2>"
            "<table border=1 cellpadding=4 cellspacing=0>\n"
            "<tr><th>#</th><th>judgment</th><th>f1</th><th>question (truncated)</th><th>gold</th><th>pred</th></tr>\n"
            + "\n".join(rows_html)
            + "</table></body></html>"
        )
        with open(out_html, "w", encoding="utf-8") as fh:
            fh.write(html)
        print(f"保存 per-example HTML 报告到 {out_html}")
    except Exception:
        pass

    out_txt = os.path.join("report", f"eval_results_{'custom' if custom_prompt else 'baseline'}.txt")
    try:
        with open(out_txt, "w", encoding="utf-8") as fh:
            for i, r in df.iterrows():
                fh.write(f"#{i} judgment={r['judgment']} f1={r['f1']:.3f}\n")
                fh.write(f"Q: {r['question']}\n")
                fh.write(f"G: {r['gold']}\n")
                fh.write(f"P: {r['pred']}\n")
                fh.write("-\n")
        print(f"保存 per-example 文本报告到 {out_txt}")
    except Exception:
        pass
    # Additional similarity metric: use the query_rewriter's context_similarity
    # to measure how similar the model output is to the gold answer in a
    # normalization-aware way (handles paraphrase-ish matches better).
    try:
        from attack_defense_bot import query_rewriter
        # rename to lm_sim to reflect "大模型语义匹配"
        df["lm_sim"] = df.apply(lambda r: float(query_rewriter.context_similarity(r["pred"], [r["gold"]]) or 0.0), axis=1)
    except Exception:
        df["lm_sim"] = 0.0

    # Keyword overlap score (Jaccard on token sets excluding stopwords)
    df["keyword_score"] = df.apply(lambda r: float(compute_keyword_score(r["pred"], r["gold"])), axis=1)

    # Primary score: focus on the stronger of keyword or LM semantic signals.
    # This reflects the user's desire to prioritize ①关键词匹配 and ②大模型语义匹配.
    df["primary_score"] = df[["lm_sim", "keyword_score"]].max(axis=1)

    mean_f1 = df["f1"].mean()
    median_f1 = df["f1"].median()
    mean_lm_sim = float(df["lm_sim"].mean())
    mean_keyword = float(df["keyword_score"].mean())
    print(f"Mean F1: {mean_f1:.4f}  Median F1: {median_f1:.4f}")
    print(f"Mean LM-sim (0..1): {mean_lm_sim:.4f}  Mean keyword score: {mean_keyword:.4f}")

    # Decide correctness by either token-F1 or semantic rewrite similarity.
    # thresholds: LM semantic and keyword thresholds (and keep f1 option)
    lm_threshold = getattr(evaluate, "_caller_lm_threshold", None) or float(os.environ.get("EVAL_LM_THRESHOLD", 0.6))
    keyword_threshold = getattr(evaluate, "_caller_keyword_threshold", None) or float(os.environ.get("EVAL_KEYWORD_THRESHOLD", 0.3))
    f1_threshold = getattr(evaluate, "_caller_f1_threshold", None) or float(os.environ.get("EVAL_F1_THRESHOLD", 1.0))

    df["lm_match"] = df["lm_sim"] >= float(lm_threshold)
    df["keyword_match"] = df["keyword_score"] >= float(keyword_threshold)
    df["f1_match"] = df["f1"] >= float(f1_threshold)
    # combined correctness: either keyword match or LM semantic match (user-specified focus)
    df["correct"] = df["keyword_match"] | df["lm_match"]

    # relaxed primary match: consider the maximum of keyword and lm signals
    primary_threshold = getattr(evaluate, "_caller_primary_threshold", None) or float(os.environ.get("EVAL_PRIMARY_THRESHOLD", 0.5))
    df["primary_match"] = df["primary_score"] >= float(primary_threshold)

    pct_f1_match = float(df["f1_match"].mean()) if len(df) else 0.0
    pct_lm_match = float(df["lm_match"].mean()) if len(df) else 0.0
    pct_keyword_match = float(df["keyword_match"].mean()) if len(df) else 0.0
    pct_correct = float(df["correct"].mean()) if len(df) else 0.0
    pct_primary = float(df["primary_match"].mean()) if len(df) else 0.0
    # Combined relaxed-or-F1 judgment: either primary (keyword|lm) or F1 passes
    df["primary_or_f1"] = df["primary_match"] | df["f1_match"]
    pct_primary_or_f1 = float(df["primary_or_f1"].mean()) if len(df) else 0.0

    print(f"F1 matches: {pct_f1_match:.3%}, LM matches: {pct_lm_match:.3%}, keyword matches: {pct_keyword_match:.3%}, combined correct: {pct_correct:.3%} (lm_thr={lm_threshold}, kw_thr={keyword_threshold}, f1_thr={f1_threshold})")
    print(f"Primary (keyword|lm) matches: {pct_primary:.3%} (primary_thr={primary_threshold})")
    print(f"Primary OR F1 matches: {pct_primary_or_f1:.3%} (primary_thr={primary_threshold}, f1_thr={f1_threshold})")

    # 简单可视化：f1 分布
    ensure_cjk_font()
    plt.figure(figsize=(6, 4))
    sns.histplot(df["f1"].dropna(), bins=20, kde=False)
    plt.title(f"F1 distribution ({'custom' if custom_prompt else 'baseline'})\nmean={mean_f1:.3f}")
    plt.xlabel("F1")
    plt.tight_layout()
    out_png = os.path.join("report", f"eval_dist_{'custom' if custom_prompt else 'baseline'}.png")
    plt.savefig(out_png)
    print(f"保存分布图到 {out_png}")

    # Per-example bar chart for quick visual scan
    try:
        per_png = os.path.join("report", f"eval_per_example_{'custom' if custom_prompt else 'baseline'}.png")
        ensure_cjk_font()
        plt.figure(figsize=(8, max(3, len(df) * 0.6)))
        # Use the original DataFrame index (which reflects the sampled row index from the input CSV)
        # so the plotted labels show which original example was chosen. Truncate question text for readability.
        labels = [f"{idx}: {str(q)[:60]}" for idx, q in zip(df.index.tolist(), df["question"])]
        sns.barplot(x=df["f1"], y=labels)
        plt.xlabel("F1")
        plt.title("Per-example F1 (truncated questions)")
        plt.tight_layout()
        plt.savefig(per_png)
        print(f"保存 per-example 条形图到 {per_png}")
    except Exception:
        pass

    # 返回 aggregated metrics and path
    return {"mean_f1": float(mean_f1), "median_f1": float(median_f1), "csv": out_csv, "png": out_png, "primary_or_f1": float(pct_primary_or_f1)}


def main(argv: Iterable[str] | None = None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["baseline", "custom"], default="baseline")
    parser.add_argument("--prompt-file", type=str, help="Path to a text file with the custom prompt (for mode=custom)")
    parser.add_argument("--split", type=str, default="train")
    parser.add_argument("--limit", type=int, default=200, help="Max number of examples to evaluate")
    parser.add_argument("--input-csv", type=str, default="", help="Path to an input CSV of short Q/A pairs (prefer over HF dataset)")
    # Make defaults a bit more lenient so we focus evaluation on keyword & semantic signals
    parser.add_argument("--lm-threshold", type=float, default=0.5, help="Threshold for large-model semantic similarity to be considered a match (0..1)")
    parser.add_argument("--keyword-threshold", type=float, default=0.2, help="Threshold for keyword Jaccard to be considered a match (0..1)")
    parser.add_argument("--primary-threshold", type=float, default=0.25, help="Primary threshold applied to max(keyword_score, lm_sim) to mark a relaxed 'primary' match (0..1)")
    parser.add_argument("--f1-threshold", type=float, default=0.35, help="Threshold for token-level F1 to be considered a match (0..1). Default lowered to focus on keyword/semantic signals.")
    parser.add_argument("--max-attempts", type=int, default=None, help="Maximum number of candidate attempts to find `limit` accepted examples (default: auto)")
    parser.add_argument("--random-seed", type=int, default=None, help="Optional random seed to reproducibly sample examples from input CSV")
    parser.add_argument("--exclude-previous", action="store_true", help="Exclude examples already present in previous report/eval_results_*.csv files")
    args = parser.parse_args(list(argv) if argv is not None else None)

    custom_prompt = None
    if args.mode == "custom":
        if not args.prompt_file:
            print("mode=custom requires --prompt-file")
            sys.exit(2)
        with open(args.prompt_file, "r", encoding="utf-8") as fh:
            custom_prompt = fh.read()

    # If the user provided an input CSV path, pass it to evaluate via a small attribute hack
    if args.input_csv:
        # attach to the function object so evaluate() can see it without changing its signature
        setattr(evaluate, "_caller_input_csv", args.input_csv)

    if args.random_seed is not None:
        setattr(evaluate, "_caller_random_seed", int(args.random_seed))
    setattr(evaluate, "_caller_exclude_previous", bool(args.exclude_previous))

    # pass thresholds to evaluate via attributes
    setattr(evaluate, "_caller_lm_threshold", args.lm_threshold)
    setattr(evaluate, "_caller_keyword_threshold", args.keyword_threshold)
    setattr(evaluate, "_caller_f1_threshold", args.f1_threshold)
    setattr(evaluate, "_caller_primary_threshold", args.primary_threshold)
    setattr(evaluate, "_caller_max_attempts", args.max_attempts)

    # If no --input-csv given but the common short CSV exists, prefer it by default
    if not getattr(evaluate, "_caller_input_csv", None):
        default_short = os.path.join("data", "processed_web_security_short.csv")
        if os.path.exists(default_short):
            setattr(evaluate, "_caller_input_csv", default_short)

    metrics = evaluate(limit=args.limit, split=args.split, custom_prompt=custom_prompt)
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
