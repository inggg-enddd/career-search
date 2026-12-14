#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""答案质量报告：覆盖率、字数分布、skip 原因、重复答案检测。

用法：
    python3 scripts/answer_report.py            # 全量报告
    python3 scripts/answer_report.py --short    # 只列不达标批次（用于重跑）
"""

import argparse
import glob
import json
import pathlib
import re
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
ANS = ROOT / "data" / "bank-answers"
OUT = ANS / "out"
INDEX = ANS / "index.json"


def cjk(s):
    return len(re.findall(r"[\u4e00-\u9fa5]", s or ""))


def chars(a):
    return (cjk(a.get("lead")) + sum(cjk(x) for x in a.get("body") or [])
            + sum(cjk(s.get("h")) + cjk(s.get("p")) for s in a.get("steps") or [])
            + sum(cjk(m) for m in a.get("mistakes") or [])
            + sum(cjk(f.get("q")) + cjk(f.get("a")) for f in a.get("fu") or []))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--short", action="store_true")
    ap.add_argument("--min", type=int, default=1600)
    args = ap.parse_args()

    idx = {i["qid"]: i for i in json.loads(INDEX.read_text())["items"]}
    per_batch, answers, skips = defaultdict(list), {}, []
    for fp in sorted(glob.glob(str(OUT / "batch-*.json"))):
        d = json.load(open(fp))
        b = d.get("batch") or pathlib.Path(fp).stem
        for a in d.get("answers", []):
            if a.get("skip"):
                skips.append((b, a["qid"], a.get("skip_reason", ""), idx.get(a["qid"], {}).get("q", "")))
                continue
            answers[a["qid"]] = a
            per_batch[b].append(chars(a))

    bad = {b: v for b, v in per_batch.items() if len([x for x in v if x < args.min]) >= 2}
    if args.short:
        for b in sorted(bad):
            print(b, [x for x in per_batch[b] if x < args.min])
        return

    lens = sorted(chars(a) for a in answers.values())
    n = len(lens)
    def pct(p):
        return lens[min(n - 1, int(n * p))] if n else 0

    print(f"批次文件 {len(per_batch)} 个 / 任务 309 批")
    print(f"有效答案 {len(answers)} / 1854，skip {len(skips)}（{len(skips) / max(1, len(answers) + len(skips)):.1%}）")
    print(f"字数：min {lens[0] if n else 0} · P25 {pct(.25)} · 中位 {pct(.5)} · P75 {pct(.75)} · max {lens[-1] if n else 0}")
    print(f"低于 {args.min} 字的：{sum(1 for x in lens if x < args.min)} 题，涉及 {len(bad)} 个批次有 ≥2 题偏短")

    # 重复答案（同一段 lead 出现在多个 qid）
    lead_map = defaultdict(list)
    for qid, a in answers.items():
        lead_map[(a.get("lead") or "")[:60]].append(qid)
    dups = {k: v for k, v in lead_map.items() if len(v) > 1 and k}
    print(f"疑似重复答案 {len(dups)} 组")
    for k, v in list(dups.items())[:5]:
        print("  ", k[:40], "->", v)

    # 分类覆盖
    cov = Counter()
    for qid in answers:
        cov[idx.get(qid, {}).get("cat", "?")] += 1
    total = Counter(i["cat"] for i in idx.values())
    print("\n分类覆盖（已答/总数）：")
    for cat, t in total.most_common():
        print(f"  {cov[cat]:4d}/{t:<4d} {cat}")

    if skips:
        print("\nskip 样例：")
        for b, qid, why, q in skips[:8]:
            print(f"  {qid} {q[:34]} … | {why[:40]}")


if __name__ == "__main__":
    main()
