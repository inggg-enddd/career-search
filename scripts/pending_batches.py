#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""列出还需要生成的批次（out/ 缺文件、JSON 坏了、条数不对）。

用法：
    python3 scripts/pending_batches.py            # 打印一行一个 batch id
    python3 scripts/pending_batches.py --json     # 打印 JSON 数组（可直接喂 workflow args）
    python3 scripts/pending_batches.py --summary  # 只打印统计
"""

import argparse
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
ANS = ROOT / "data" / "bank-answers"
TASKS = ANS / "tasks"
OUT = ANS / "out"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--summary", action="store_true")
    args = ap.parse_args()

    pending, done, bad = [], 0, []
    task_files = sorted(TASKS.glob("batch-*.json"))
    for tf in task_files:
        want = len(json.loads(tf.read_text())["items"])
        of = OUT / tf.name
        if not of.exists():
            pending.append(tf.stem)
            continue
        try:
            got = len(json.loads(of.read_text()).get("answers", []))
        except Exception:
            bad.append(tf.stem)
            pending.append(tf.stem)
            continue
        if got != want:
            bad.append(tf.stem)
            pending.append(tf.stem)
        else:
            done += 1

    n_items = sum(len(json.loads(tf.read_text())["items"]) for tf in task_files)
    if args.summary:
        print(f"批次 {len(task_files)}，完成 {done}，待生成 {len(pending)}，其中异常重跑 {len(bad)}")
        print(f"题目 {n_items}，已覆盖约 {n_items - len([p for p in pending]) * 6} 题")
        return
    if args.json:
        print(json.dumps(pending, ensure_ascii=False))
        return
    for p in pending:
        print(p)


if __name__ == "__main__":
    main()
