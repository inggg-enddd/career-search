#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合并 data/bank-answers/out/*.json → data/interview-bank-answers.json，并做质量校验。

用法：
    python3 scripts/merge_bank_answers.py            # 合并 + 报告
    python3 scripts/merge_bank_answers.py --strict   # 有缺批/短答案时非 0 退出
"""

import argparse
import json
import pathlib
import re
import sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent
ANS_DIR = ROOT / "data" / "bank-answers"
OUT_DIR = ANS_DIR / "out"
INDEX = ANS_DIR / "index.json"
TARGET = ROOT / "data" / "interview-bank-answers.json"

REQUIRED = ("qid", "lead", "body", "steps", "mistakes", "fu")


def cjk_len(s: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fa5]", s or ""))


def answer_chars(a: dict) -> int:
    n = cjk_len(a.get("lead", ""))
    n += sum(cjk_len(x) for x in a.get("body", []))
    n += sum(cjk_len(s.get("h", "")) + cjk_len(s.get("p", "")) for s in a.get("steps", []))
    n += sum(cjk_len(x) for x in a.get("mistakes", []))
    n += sum(cjk_len(f.get("q", "")) + cjk_len(f.get("a", "")) for f in a.get("fu", []))
    return n


def validate(a: dict) -> list:
    errs = []
    if a.get("skip"):
        if not a.get("skip_reason"):
            errs.append("skip 但缺 skip_reason")
        return errs
    for k in REQUIRED:
        if k not in a:
            errs.append(f"缺字段 {k}")
    if not isinstance(a.get("body"), list) or len(a.get("body", [])) < 2:
        errs.append("body 少于 2 段")
    if len(a.get("steps", [])) < 4:
        errs.append("steps 少于 4 条")
    if len(a.get("mistakes", [])) < 3:
        errs.append("mistakes 少于 3 条")
    if len(a.get("fu", [])) < 3:
        errs.append("fu 少于 3 条")
    if len((a.get("lead") or "")) < 40:
        errs.append("lead 过短")
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min", type=int, default=1600, help="单题汉字下限")
    ap.add_argument("--max", type=int, default=3200, help="单题汉字上限")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    index = json.loads(INDEX.read_text())
    want = {it["qid"]: it for it in index["items"]}
    have, answers, skipped = set(), {}, {}
    problems, short = [], []
    files = sorted(OUT_DIR.glob("batch-*.json"))
    batches_done = Counter()

    for fp in files:
        try:
            data = json.loads(fp.read_text())
        except Exception as e:
            problems.append(f"{fp.name}: JSON 解析失败 {e}")
            continue
        b = data.get("batch") or fp.stem
        batches_done[b] += 1
        for a in data.get("answers", []):
            qid = a.get("qid")
            if qid not in want:
                problems.append(f"{b}: 未知 qid {qid}")
                continue
            if qid in have:
                problems.append(f"{b}: 重复 qid {qid}")
                continue
            have.add(qid)
            errs = validate(a)
            if errs:
                problems.append(f"{b}/{qid}: {'; '.join(errs)}")
            if a.get("skip"):
                skipped[qid] = {"reason": a.get("skip_reason", ""), "q": want[qid]["q"],
                                "cat": want[qid]["cat"]}
                continue
            n = answer_chars(a)
            if n < args.min or n > args.max:
                short.append((b, qid, n, want[qid]["q"][:40]))
            answers[qid] = {
                "qid": qid,
                "cat": a.get("cat") or want[qid]["cat"],
                "lead": a.get("lead", ""),
                "body": a.get("body", []),
                "steps": a.get("steps", []),
                "mistakes": a.get("mistakes", []),
                "fu": a.get("fu", []),
                "tags": a.get("tags", []),
            }

    missing = [q for q in want if q not in have]
    TARGET.write_text(json.dumps({
        "meta": {"source": "interview-bank.json", "total": len(want),
                 "answered": len(answers), "skipped": len(skipped),
                 "batches_done": len(batches_done)},
        "answers": answers,
        "skipped": skipped,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    print(f"批次文件 {len(files)} 个 / 任务 {len(index['batches'])} 批")
    print(f"已生成 {len(have)} / {len(want)} 题；有效答案 {len(answers)}，skip {len(skipped)}，缺 {len(missing)}")
    if short:
        print(f"字数越界 {len(short)} 题：")
        for b, qid, n, q in short[:15]:
            print(f"  {b}/{qid} {n} 字  {q}")
    if problems:
        print(f"结构问题 {len(problems)} 条：")
        for p in problems[:20]:
            print("  " + p)
    if missing:
        print("缺题示例：", ", ".join(missing[:8]))
    print("written", TARGET, TARGET.stat().st_size, "bytes")

    if args.strict and (missing or problems):
        sys.exit(1)


if __name__ == "__main__":
    main()
