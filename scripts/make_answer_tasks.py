#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 data/interview-bank.json 里没答案的题切成「可生成」的任务批次。

产出：
    data/bank-answers/tasks/batch-XXXX.json   每批 6 题，供生成 agent 读取
    data/bank-answers/index.json              全量索引（qid → 分类/原题）

规则：
    1. 排除 exclude_cats（Java/JVM/并发，站上不展示）
    2. 按 dedupe_key 去重（与 build_interview_bank.py 口径一致）
    3. 复合题（一个问号里塞多问）标记 kind=multi 并拆出 sub 列表
    4. 公司/HR/求职类标记 kind=reply，答案写成「怎么答」而不是技术讲解

用法：
    python3 scripts/make_answer_tasks.py [--batch-size 6]
"""

import argparse
import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
BANK = ROOT / "data" / "interview-bank.json"
OUT_DIR = ROOT / "data" / "bank-answers"
TASKS_DIR = OUT_DIR / "tasks"



def dedupe_key(q: str) -> str:
    return re.sub(r"[\s，。,.？?！!、（）：:；;“”\"'’]", "", q).lower()[:48]


def qid_for(q: str) -> str:
    return "a" + hashlib.sha1(dedupe_key(q).encode()).hexdigest()[:10]


def split_subs(q: str):
    """把「A？B？C」或「A；B；C」拆成子问题列表，拆不动就返回空。"""
    parts = [p.strip(" ，,；;。") for p in re.split(r"[？?]", q)]
    parts = [p for p in parts if len(p) >= 4]
    if len(parts) < 2:
        parts = [p.strip(" ，,。") for p in re.split(r"[；;]", q)]
        parts = [p for p in parts if len(p) >= 4]
    return parts if len(parts) >= 2 else []


def junk_hint(q: str) -> bool:
    """面经正文碎片（不是完整问句）——交给生成 agent 再判一次，这里只做提示。"""
    if re.search(r"\[[^\]]{1,8}\]", q):
        return True
    if not re.search(r"[？?]", q) and len(q) < 20:
        return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-size", type=int, default=6)
    args = ap.parse_args()

    bank = json.loads(BANK.read_text())
    exclude = set(bank.get("exclude_cats") or [])
    rows = [r for r in bank["questions"] if r.get("cat") not in exclude]

    seen, items = set(), []
    for r in rows:
        q = (r.get("q") or "").strip()
        if not q:
            continue
        k = dedupe_key(q)
        if k in seen:
            continue
        seen.add(k)
        items.append({
            "qid": qid_for(q),
            "cat": r.get("cat") or "未分类",
            "q": q,
            "junk_hint": junk_hint(q),
            "subs": split_subs(q),
            "note": r.get("title") or "",
        })

    TASKS_DIR.mkdir(parents=True, exist_ok=True)
    for old in TASKS_DIR.glob("batch-*.json"):
        old.unlink()

    bs = args.batch_size
    batches = []
    for i in range(0, len(items), bs):
        chunk = items[i:i + bs]
        bid = f"batch-{i // bs + 1:04d}"
        (TASKS_DIR / f"{bid}.json").write_text(
            json.dumps({"batch": bid, "items": chunk}, ensure_ascii=False, indent=1)
        )
        batches.append({"batch": bid, "n": len(chunk),
                        "cats": sorted({c["cat"] for c in chunk})})

    (OUT_DIR / "index.json").write_text(json.dumps({
        "total": len(items),
        "batch_size": bs,
        "batches": batches,
        "items": items,
    }, ensure_ascii=False, indent=1))

    from collections import Counter
    c = Counter(i["cat"] for i in items)
    k = Counter("junk_hint" if i["junk_hint"] else "ok" for i in items)
    print(f"题目 {len(items)} 题，{len(batches)} 批（每批 {bs}）")
    print("kind:", dict(k))
    for cat, n in c.most_common():
        print(f"  {n:5d}  {cat}")


if __name__ == "__main__":
    main()
