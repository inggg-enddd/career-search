#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 prep/index.html —— 「非 AI · 四模块」独立备考模块。

只保留四个模块，AI 方向（Agent / RAG / LLM / AI 工程落地）整块剔除：
    ① Go 语言 / 运行时
    ② 分布式 / 微服务
    ③ 系统设计 / 场景题
    ④ 算法 / 手撕

答案按模块拆成 prep/answers-NN.js 懒加载，交互与面经题库页一致。

用法：
    python3 scripts/build_prep4.py
"""

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_interview_bank as B  # noqa: E402  复用去重 / qid / 答案渲染

OUT_DIR = ROOT / "prep"
OUT = OUT_DIR / "index.html"

# 模块顺序 = 建议投入顺序（边际收益从高到低）
MODULES = [
    {
        "id": "go",
        "name": "Go 语言 / 运行时",
        "cat": "Go 语言 / 运行时",
        "baseline": ("<b>3 / 5</b> —— 4 年主力语言，写得多不等于讲得透。"
                     "面试考的是 GC、GMP、channel 内部结构，不是「用过」。"),
        "why": "排第一，因为主投里 Wind（Go 硬性）和昆仑芯直接考 Go 内部机制，"
               "而且它是唯一「投入两三天、当场就能换分」的模块。",
        "target": "能不看稿讲满 3 分钟，且被追问两层不塌。",
        "checks": [
            "能画出 schedule → findRunnable → execute，并说清 61 / 256 / 4 / 10ms 各是什么",
            "能讲三色标记 + 混合写屏障，说清 STW 为什么越来越短",
            "能说清 channel 阻塞后 G 去哪、M 为什么还占着 P",
            "能解释 GOGC / GOMAXPROCS 对线上延迟的影响，而不是背默认值",
        ],
        "trap": "最容易翻车的问法：「你项目里 P 数设多少、为什么」——只背默认核数会当场露。",
    },
    {
        "id": "dist",
        "name": "分布式 / 微服务",
        "cat": "分布式 / 微服务",
        "baseline": ("<b>1 / 5</b> —— 了解微服务，但没主导过一致性 / 事务 / 分片。"
                     "profile 里这是最大的短板。"),
        "why": "排第二，因为主投岗把「服务治理」写成硬性项（得物、携程、百度 BLS），"
               "而 level 1 的候选人在这一轮会被追到答不出来为止。",
        "target": "能用自己项目里的三件事（幂等、对账、限流）把分布式讲成「做过」而不是「知道」。",
        "checks": [
            "能手写/口述幂等方案：唯一键 + 状态机 + 去重表，说清各自代价",
            "能讲分布式事务三种取舍（2PC / TCC / 最终一致），并说清你选哪个、为什么",
            "能画出一次限流 + 熔断 + 降级的完整链路，指标从哪来",
            "能说清对账怎么发现差异、差异怎么收敛（这正好接你的资金域经验）",
        ],
        "trap": "别答「我们用了 XX 框架」——面试官问的是「一致性怎么保证、出错怎么兜」，"
                "框架名不算答案。",
    },
    {
        "id": "design",
        "name": "系统设计 / 场景题",
        "cat": "系统设计 / 场景题",
        "baseline": ("<b>没有独立评分</b> —— 靠项目量化叙事：高并发 2、可观测 2、性能调优 2，"
                     "但缺「从 0 设计一个系统」的完整案例。"),
        "why": "排第三，因为主管面权重最高，而它和项目深挖共用同一套素材——"
               "准备一次，两处得分。",
        "target": "三个能白板画图的场景：长连接推送、行情 tick 接入、资金对账。",
        "checks": [
            "能给容量估算：QPS / 连接数 / 存储量，数字从假设推出来，不是拍",
            "能画出长连接推送的全链路，并说清断线重连、消息补偿、背压怎么处理",
            "能讲清「26 家交易所 tick 接入」的削峰与乱序问题（你的真项目，必须能深挖）",
            "被问「哪里会挂」时，能主动说出三个单点及各自的兜底",
        ],
        "trap": "场景题最忌直接进细节。先讲需求边界与量级，再讲架构，最后讲异常——顺序错了就成背答案。",
    },
    {
        "id": "algo",
        "name": "算法 / 手撕",
        "cat": "算法 / 手撕",
        "baseline": "<b>2 / 5</b> —— 够用，非竞赛级；题库里只有 80 题，覆盖不到大厂手撕轮。",
        "why": "排最后不是因为不重要，而是因为它是唯一「必须真敲」的模块，"
               "看题解等于没练。手撕挂了，前面讲得再好也直接结束。",
        "target": "Hot 100 里挑 60 题，白板/IDE 不看答案 15 分钟内写完并跑过。",
        "checks": [
            "链表 / 二叉树 / 堆 TopK / LRU / 双指针 五个模板能默写",
            "每道题能先说复杂度与边界，再动手（面试官看的是过程）",
            "写完能自己造 3 个用例验证，包括空、单元素、重复值",
            "ACM 模式能读输入（机考岗位必须；纯白板岗可略）",
        ],
        "trap": "只「看懂」不算掌握。判据只有一个：关掉答案，计时写完，一次过。",
    },
]

CSS = """
:root{--bg:#fbfaf8;--panel:#fff;--ink:#1b1b1f;--muted:#6b6b76;--line:#e8e5df;--accent:#ff2e4d;--accent-soft:#ffe9ec;--chip:#f3f1ec;--ok:#0f766e;--shadow:0 1px 2px rgba(20,18,15,.05),0 8px 24px rgba(20,18,15,.05)}
@media (prefers-color-scheme: dark){:root{--bg:#141416;--panel:#1b1b1e;--ink:#ececef;--muted:#9a9aa5;--line:#2b2b31;--accent:#ff5c74;--accent-soft:#331820;--chip:#232329;--ok:#34d399;--shadow:0 1px 2px rgba(0,0,0,.5),0 8px 24px rgba(0,0,0,.35)}}
*{box-sizing:border-box}html,body{margin:0;padding:0}
body{background:var(--bg);color:var(--ink);font:15px/1.75 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:1080px;margin:0 auto;padding:0 20px 90px}
a{color:var(--accent)}
header.hero{padding:52px 0 22px;border-bottom:1px solid var(--line)}
.kicker{display:inline-flex;align-items:center;gap:8px;font-size:12.5px;letter-spacing:.08em;color:var(--accent);font-weight:600;text-transform:uppercase}
.kicker:before{content:"";width:22px;height:2px;background:var(--accent);display:block}
h1{font-size:33px;line-height:1.3;margin:14px 0 10px;letter-spacing:-.01em}
h1 small{display:block;font-size:15px;font-weight:400;color:var(--muted);letter-spacing:0;margin-top:8px;line-height:1.7}
.nav{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px;font-size:13px}
.nav a{color:var(--muted);text-decoration:none;border-bottom:1px dashed var(--line);padding-bottom:1px}
.nav a:hover{color:var(--accent);border-color:var(--accent)}
.stats{display:flex;flex-wrap:wrap;gap:10px;margin-top:20px}
.stat{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 16px;min-width:104px;box-shadow:var(--shadow)}
.stat b{display:block;font-size:22px;line-height:1.2}.stat span{font-size:12px;color:var(--muted)}
.note{margin:28px 0 0;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:22px 24px;box-shadow:var(--shadow)}
.note h2{margin:0 0 10px;font-size:17px}
.note p{margin:0 0 10px;color:#3a3a42}.note p:last-child{margin:0}
@media (prefers-color-scheme: dark){.note p{color:#c9c9d2}}
.note ul{margin:8px 0 0;padding-left:20px;color:#3a3a42}
@media (prefers-color-scheme: dark){.note ul{color:#c9c9d2}}
.note b{color:var(--ink)}
.note .muted{color:var(--muted);font-size:13px}
.overview{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:22px 0 0}
@media (max-width:760px){.overview{grid-template-columns:1fr}}
.ovc{display:block;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px 18px;box-shadow:var(--shadow);text-decoration:none;color:inherit}
.ovc:hover{border-color:var(--accent)}
.ovc .ovt{display:flex;align-items:baseline;gap:9px;font-size:15.5px;font-weight:600}
.ovc .ovn{font-size:12px;color:var(--accent);font-weight:700;letter-spacing:.05em}
.ovc .ovq{font-size:12px;color:var(--muted);font-weight:400;margin-left:auto}
.ovc .ovd{font-size:13px;color:var(--muted);margin:7px 0 12px;line-height:1.65}
.prog{display:flex;align-items:center;gap:10px;font-size:12px;color:var(--muted)}
.track{flex:1;height:6px;background:var(--chip);border-radius:99px;overflow:hidden}
.track i{display:block;height:100%;width:0;background:var(--accent);border-radius:99px;transition:width .25s}
section.mod{margin:42px 0 0;padding-top:8px;border-top:1px solid var(--line)}
.modhead{display:flex;flex-wrap:wrap;align-items:baseline;gap:12px;margin:14px 0 6px}
.modhead .modn{font-size:12.5px;font-weight:700;letter-spacing:.08em;color:var(--accent)}
.modhead h2{margin:0;font-size:23px;letter-spacing:-.01em}
.modhead h2 em{font-style:normal;font-size:13px;font-weight:400;color:var(--muted);margin-left:8px}
.modlead{margin:0 0 16px;color:#3a3a42;font-size:14.5px}
@media (prefers-color-scheme: dark){.modlead{color:#c9c9d2}}
.facts{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
@media (max-width:820px){.facts{grid-template-columns:1fr}}
.fact{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:13px 15px}
.fact h3{margin:0 0 6px;font-size:11.5px;letter-spacing:.06em;color:var(--muted);font-weight:600;text-transform:uppercase}
.fact p{margin:0;font-size:13.5px;line-height:1.7;color:#3a3a42}
@media (prefers-color-scheme: dark){.fact p{color:#c9c9d2}}
.checks{margin:14px 0 0;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 18px}
.checks>p{margin:0 0 8px;font-size:12px;letter-spacing:.05em;color:var(--muted);font-weight:600;text-transform:uppercase}
.checks label{display:flex;gap:10px;align-items:flex-start;padding:6px 0;font-size:13.8px;line-height:1.7;cursor:pointer}
.checks input{margin-top:5px;accent-color:var(--accent);flex:none}
.trap{margin:12px 0 0;padding:12px 15px;background:var(--accent-soft);border-left:3px solid var(--accent);border-radius:8px;font-size:13.5px;line-height:1.7}
.qlist{margin:18px 0 0;padding:0;list-style:none}
li.q{display:flex;gap:12px;padding:11px 2px;border-bottom:1px dashed var(--line)}
li.q:last-child{border-bottom:0}
.qchk{flex:none;padding-top:4px}
.qchk input{accent-color:var(--ok);cursor:pointer}
.qbody{flex:1;min-width:0}
.qtext{font-size:14.2px;line-height:1.72}
li.q.done .qtext{color:var(--muted);text-decoration:line-through;text-decoration-color:var(--line)}
.qmeta{margin-top:4px;font-size:11.5px;color:var(--muted);display:flex;flex-wrap:wrap;gap:8px}
.qmeta .done-tag{color:var(--ok)}
.ansbtn{margin-left:8px;font-size:12px;line-height:1.6;padding:1px 9px;border:1px solid var(--line);background:var(--chip);color:#4a4a52;border-radius:999px;cursor:pointer;vertical-align:1px;font-family:inherit}
.ansbtn:hover{border-color:var(--accent);color:var(--accent)}
.ansbtn.on{background:var(--accent);border-color:var(--accent);color:#fff}
.ansbtn.busy{opacity:.55;cursor:progress}
.ansbox{margin-top:12px;padding:14px 16px;background:#fdfcfa;border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:10px;font-size:14px}
@media (prefers-color-scheme: dark){.ansbox{background:#191920}}
.ansbox p{margin:0 0 10px;line-height:1.78}.ansbox p:last-child{margin:0}
.ansbox .a-lead{font-weight:600}
.ansbox .a-h{font-size:12.5px;font-weight:600;color:var(--accent);letter-spacing:.04em;margin:14px 0 6px}
.ansbox ol,.ansbox ul{margin:0;padding-left:20px}
.ansbox li{margin:0 0 7px;line-height:1.72}
.ansbox .a-meta{font-size:12px;color:var(--muted);margin:12px 0 0}
.bar{display:flex;flex-wrap:wrap;align-items:center;gap:14px;margin:26px 0 0;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 18px;box-shadow:var(--shadow)}
.bar .big{font-size:13px;color:var(--muted)}
.bar .big b{color:var(--ink);font-size:17px}
.bar .sp{flex:1}
.btn{font:inherit;font-size:12.5px;padding:6px 14px;border-radius:999px;border:1px solid var(--line);background:var(--panel);color:var(--ink);cursor:pointer}
.btn:hover{border-color:var(--accent);color:var(--accent)}
footer{margin:52px 0 0;padding-top:18px;border-top:1px solid var(--line);font-size:12.5px;color:var(--muted);line-height:1.9}
"""

JS = """
(function () {
  var KEY = 'prep4:v1';
  var state = {q: {}, c: {}};
  try { var raw = localStorage.getItem(KEY); if (raw) { var p = JSON.parse(raw); state.q = p.q || {}; state.c = p.c || {}; } } catch (e) {}
  function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} }

  function refresh() {
    var tot = 0, hit = 0;
    document.querySelectorAll('section.mod').forEach(function (sec) {
      var qs = sec.querySelectorAll('li.q'), n = qs.length, h = 0;
      qs.forEach(function (li) {
        var on = !!state.q[li.dataset.qid];
        li.classList.toggle('done', on);
        var cb = li.querySelector('.qchk input');
        if (cb) cb.checked = on;
        var tag = li.querySelector('.done-tag');
        if (on && !tag) {
          var m = li.querySelector('.qmeta');
          if (m) { var t = document.createElement('span'); t.className = 'done-tag'; t.textContent = '✓ 能讲了'; m.appendChild(t); }
        } else if (!on && tag) { tag.remove(); }
        if (on) h++;
      });
      tot += n; hit += h;
      var bar = sec.querySelector('.track i');
      if (bar) bar.style.width = (n ? Math.round(h / n * 100) : 0) + '%';
      var lab = sec.querySelector('.modcount');
      if (lab) lab.textContent = h + ' / ' + n;
      var ov = document.querySelector('.ovc[href="#' + sec.id + '"] .track i');
      if (ov) ov.style.width = (n ? Math.round(h / n * 100) : 0) + '%';
      var ovl = document.querySelector('.ovc[href="#' + sec.id + '"] .ovq');
      if (ovl) ovl.textContent = h + ' / ' + n;
    });
    var gt = document.querySelector('#gtotal'); if (gt) gt.textContent = hit;
    var gt2 = document.querySelector('#gtotal2'); if (gt2) gt2.textContent = hit;
    var gp = document.querySelector('#gprog i'); if (gp) gp.style.width = (tot ? Math.round(hit / tot * 100) : 0) + '%';
    var gl = document.querySelector('#gpercent'); if (gl) gl.textContent = (tot ? Math.round(hit / tot * 100) : 0) + '%';
    document.querySelectorAll('.checks input').forEach(function (c) {
      c.checked = !!state.c[c.dataset.k];
      c.closest('label').style.opacity = c.checked ? '.55' : '1';
    });
  }

  document.addEventListener('change', function (e) {
    var t = e.target;
    if (t.matches('li.q .qchk input')) {
      var qid = t.closest('li.q').dataset.qid;
      if (t.checked) state.q[qid] = 1; else delete state.q[qid];
      save(); refresh();
    } else if (t.matches('.checks input')) {
      if (t.checked) state.c[t.dataset.k] = 1; else delete state.c[t.dataset.k];
      save(); refresh();
    }
  });

  var rst = document.querySelector('#reset');
  if (rst) rst.addEventListener('click', function () {
    if (!confirm('清空四个模块的全部勾选进度？')) return;
    state = {q: {}, c: {}}; save(); refresh();
  });

  refresh();
})();
"""


# 题库里有一批「AI 平台 / 推理服务 / Agent 工程」的题被归进了这四个分类（源数据按笔记分类落表，
# 不是按题目主题）。这个模块的承诺是「剔除 AI」，所以按题干人工筛一遍：只剔「主题就是 AI 工程」的，
# 保留那些只是拿大模型举例子、考的仍是 gRPC / 限流 / 一致性 / 熔断 / 手撕的题。
AI_EXCLUDE = [
    "菜鸟大模型后端，不考纯算法", "GPU节点心跳", "GPU节点失联", "UniAgentOS",
    "多模型调度：平台同时接入", "高并发 Agent 平台", "Agent 调用路线服务之后",
    "大量 Agent 长任务", "多Agent架构设计", "GPU算力平台后端", "GPU任务的优先级抢占",
    "Agent平台拆成哪些服务", "Agent评测平台", "生产可用RAG后端架构", "总觉得要学一堆高深算法",
    "抢占普通租户GPU资源", "LLM流式网关", "降Token成本的实战方案", "聊MoE只说理论",
    "Harness评测框架", "Agent Skill调用审计", "MoE大模型全链路优化", "什么是Agent Harness",
    "吃透 Agent 长任务", "RAG的分块策略", "设计一个多轮对话Agent", "考察重点：系统架构设计、多租户",
    "接着深挖 Agent 系统设计", "电商场景RAG知识库", "面飞书AI Agent", "多租户大模型推理平台的限流",
    "Higress", "智能客服工单系统", "物流地址结构化服务", "U2山海大模型",
    "模型API网关设计", "Agent系统熔断", "会考很深大模型算法原理", "Agent工具调用：大量不同类型工具",
    "你RAG项目完整架构", "Agent长任务场景", "难点主要在大模型场景", "RAG的完整链路",
    "推理服务架构、GPU资源优化", "系统设计抓三个核心", "考察：系统架构设计、分布式问题",
    "推理服务怎么做扩容缩容", "携程行程规划Agent后端服务", "Tool-Calling工具注册中心",
    "设计一个大模型推理在线服务", "多轮对话上下文越来越长", "大模型推理服务如何做流量削峰",
    "AI能力网关、多模型路由", "推理服务平台、多模型路由", "PAI-EAS", "技术三面：推理服务架构设计",
    # 其余 OCR 碎片 / AI 联调 / HR 噪声
    "Runtime，最大挑战是什么", "定价引擎 Go 服务和算法模型是怎么联调的",
    # 混进「算法 / 手撕」分类里的 HR 题
    "绩效、年终奖的发放规则", "现在的薪资结构", "你期望的薪资是多少",
    "能不能接受和算法、产品、客户一起联调", "你觉得你最大的短板是什么",
]


def is_ai_leak(text):
    t = text or ""
    return any(k in t for k in AI_EXCLUDE)


def main():
    meta, rows = B.load_bank()
    answers, skipped = B.load_answers()

    # 只取四个模块，且剔掉 AI 相关分类（本题库里 AI 不在四模块内，双保险）
    AI_CATS = {"Agent / 工具调用 / 编排", "RAG / 向量检索", "大模型 / LLM 基础",
               "AI 工程落地 / 可观测 / 成本"}
    keep = [m["cat"] for m in MODULES]
    rows = [r for r in rows if r.get("cat") in keep and r.get("cat") not in AI_CATS]
    ai_dropped = {B.dedupe_key(r["q"]) for r in rows if is_ai_leak(r["q"])}
    rows = [r for r in rows if not is_ai_leak(r["q"])]
    print("dropped as AI leak:", len(ai_dropped))

    for r in rows:
        r["company"] = B.find_company(r.get("title"), B.COMPANIES)

    # 去重（同题干合并，保留出现次数与来源）
    groups = {}
    order = []
    for r in rows:
        k = B.dedupe_key(r["q"])
        g = groups.get(k)
        if not g:
            g = groups[k] = {"q": r["q"], "cat": r["cat"], "count": 0, "sources": []}
            order.append(k)
        g["count"] += 1
        if len(g["sources"]) < 6:
            g["sources"].append({"company": r["company"], "title": r.get("title") or ""})

    # 只收「有真实答案」的题：没有答案的是面经正文碎片（ocr 噪声），放进来只是干扰
    frag = [k for k, g in groups.items() if B.qid_of(g["q"]) not in answers]
    for k in frag:
        groups.pop(k)
    print("dropped as fragment (no answer):", len(frag))

    by_cat = {}
    for g in groups.values():
        by_cat.setdefault(g["cat"], []).append(g)

    # 答案按模块拆文件
    if OUT_DIR.exists():
        for stale in OUT_DIR.glob("answers-*.js"):
            stale.unlink()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ans_files, shard_bytes = {}, 0
    for i, m in enumerate(MODULES, 1):
        cat = m["cat"]
        # 按「本模块页面上的题」装分片，而不是按答案记录里的 cat 装：
        # 个别题在题库里跨分类出现，如果按 cat 装会落到别的分片，点开就查不到。
        recs = {}
        for g in by_cat.get(cat, []):
            qid = B.qid_of(g["q"])
            a = answers.get(qid)
            if a is not None:
                recs[qid] = {"skip": False,
                             **{k: a.get(k) for k in ("lead", "body", "steps", "mistakes", "fu", "tags")}}
            elif qid in skipped:
                recs[qid] = {"skip": True, "reason": skipped[qid].get("reason", "")}
        name = f"answers-{i:02d}.js"
        ans_files[cat] = name
        p = OUT_DIR / name
        p.write_text("Object.assign(window.BANK_ANS||(window.BANK_ANS={})," +
                     json.dumps(recs, ensure_ascii=False, separators=(",", ":")) + ");\n",
                     encoding="utf-8")
        shard_bytes += p.stat().st_size
    print("written", len(ans_files), "shards,", shard_bytes, "bytes")

    total = sum(len(v) for v in by_cat.values())
    with_ans = sum(1 for g in groups.values() if B.qid_of(g["q"]) in answers)

    # ---- 概览卡 ----
    ov = []
    for i, m in enumerate(MODULES, 1):
        n = len(by_cat.get(m["cat"], []))
        ov.append(
            f'<a class="ovc" href="#mod-{m["id"]}">'
            f'<span class="ovt"><span class="ovn">{"①②③④"[i-1]}</span>{B.esc(m["name"])}'
            f'<span class="ovq">0 / {n}</span></span>'
            f'<div class="ovd">{len(m["checks"])} 条达标线 · {n} 题</div>'
            f'<div class="prog"><span class="track"><i></i></span><span>0%</span></div></a>')

    # ---- 模块正文 ----
    secs = []
    for i, m in enumerate(MODULES, 1):
        items = by_cat.get(m["cat"], [])
        items = sorted(items, key=lambda g: (-g["count"], len(g["q"])))
        checks = "".join(
            f'<label><input type="checkbox" data-k="{m["id"]}-{j}"><span>{B.esc(c)}</span></label>'
            for j, c in enumerate(m["checks"]))
        lis = []
        for g in items:
            qid = B.qid_of(g["q"])
            badge = "ans" if qid in answers else ("skip" if qid in skipped else "none")
            btn = ('<button class="ansbtn" type="button">答案</button>' if badge != "none" else "")
            cnt = f'<span class="cnt"> ×{g["count"]}</span>' if g["count"] > 1 else ""
            comps = " · ".join(dict.fromkeys(
                s["company"] for s in g["sources"] if s["company"] and s["company"] != "未标注"))
            meta_line = f'<div class="qmeta"><span>{B.esc(comps)}</span></div>' if comps else ""
            lis.append(
                f'<li class="q" data-qid="{qid}" data-ans="{badge}">'
                f'<div class="qchk"><input type="checkbox" aria-label="标记为已能讲 3 分钟"></div>'
                f'<div class="qbody"><div class="qtext">{B.esc(g["q"])}{cnt}{btn}</div>'
                f'{meta_line}<div class="ansbox" hidden></div></div></li>')
        secs.append(
            f'<section class="mod cat" id="mod-{m["id"]}" data-cat="{B.esc(m["cat"])}">'
            f'<div class="modhead"><span class="modn">MODULE {"①②③④"[i-1]}</span>'
            f'<h2>{B.esc(m["name"])}<em>{len(items)} 题</em></h2>'
            f'<span class="modcount">0 / {len(items)}</span></div>'
            f'<div class="prog" style="max-width:340px;margin:0 0 14px"><span class="track"><i></i></span></div>'
            f'<p class="modlead">{m["why"]}</p>'
            f'<div class="facts">'
            f'<div class="fact"><h3>你的基线</h3><p>{m["baseline"]}</p></div>'
            f'<div class="fact"><h3>达标线</h3><p>{B.esc(m["target"])}</p></div>'
            f'<div class="fact"><h3>判据</h3><p>不看稿讲满 3 分钟；被追问两层仍能给出取舍。'
            f'勾选后本题置灰，进度存本地。</p></div></div>'
            f'<div class="checks"><p>会了就打勾（{len(m["checks"])} 条）</p>{checks}</div>'
            f'<p class="trap">{B.esc(m["trap"])}</p>'
            f'<ol class="qlist">{"".join(lis)}</ol></section>')

    ANS_FILES = json.dumps(ans_files, ensure_ascii=False, separators=(",", ":"))
    doc = (TEMPLATE
           .replace("/*__CSS__*/", CSS)
           .replace("/*__JS__*/", JS)
           .replace("/*__ANSJS__*/", B.ANS_JS)
           .replace("__TOTAL__", str(total))
           .replace("__WITHANS__", str(with_ans))
           .replace("__MODS__", str(len(MODULES)))
           .replace("__OV__", "".join(ov))
           .replace("__SECS__", "".join(secs))
           .replace("__AIDROP__", str(len(ai_dropped)))
           .replace("__ANSFILES__", ANS_FILES))
    OUT.write_text(doc, encoding="utf-8")
    print("written", OUT, len(doc), "bytes |", total, "questions |", with_ans, "with answers")


TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>非 AI · 四模块备考</title>
<style>/*__CSS__*/</style>
</head>
<body>
<div class="wrap">
<header class="hero">
  <span class="kicker">剔除 AI 后的可刷池</span>
  <h1>非 AI · 四模块
    <small>从 2055 题里砍掉 911 道 AI 方向，只留四个真正决定社招结果的模块。
    不背原文，按「能不能不看稿讲满 3 分钟」打勾。</small>
  </h1>
  <div class="nav">
    <a href="../index.html">← 岗位池首页</a>
    <a href="../interview-bank/index.html">完整面经题库（含 AI 方向）</a>
    <a href="../interview-bank/mianshidashi.html">面经精选 531 题</a>
  </div>
  <div class="stats">
    <div class="stat"><b>__MODS__</b><span>模块</span></div>
    <div class="stat"><b>__TOTAL__</b><span>题（已去重）</span></div>
    <div class="stat"><b>__WITHANS__</b><span>带答案</span></div>
    <div class="stat"><b id="gtotal">0</b><span>已能讲</span></div>
    <div class="stat"><b id="gpercent">0%</b><span>总进度</span></div>
  </div>
  <div class="bar">
    <span class="big">总进度 <b id="gtotal2">0</b> / __TOTAL__ 题</span>
    <span class="prog" style="flex:1;min-width:160px"><span class="track" id="gprog"><i></i></span></span>
    <span class="sp"></span>
    <button class="btn" id="reset" type="button">重置进度</button>
  </div>
</header>

<section class="note">
  <h2>为什么把 AI 整块剔掉</h2>
  <p>题库 2055 题里，<b>911 题（44%）</b>是 Agent / RAG / LLM / AI 落地，而你的基线里
  <b>LLM 与 Agent 工程化是 0（无落地项目）</b>。背这一堆的收益在第二层追问就归零——
  面试官问「你那个召回率怎么评的」，背出来的答案反而扣分。</p>
  <p>这道门要跨，先做一个能演示的 Agent demo，再回来刷；题没删，只是不在这个模块里。</p>
  <p class="muted">口径：数据来自 <code>data/interview-bank.json</code>，按分类过滤后按题干去重；
  Java / JVM / 并发那一类本来就是排除项，不在此列；另有 __AIDROP__ 道主题是 AI 工程的题
  混在这四个分类里（源数据按笔记分类落表），已人工剔除。答案来自 <code>data/interview-bank-answers.json</code>，
  个别题在面经原文里只是正文碎片，会显示为「没有可回答的问题」。</p>
</section>

<div class="overview">__OV__</div>

__SECS__

<footer>
  __MODS__ 个模块 · __TOTAL__ 题（__WITHANS__ 题带答案）· 进度存在浏览器本地（key <code>prep4:v1</code>）<br>
  由 <code>scripts/build_prep4.py</code> 生成，请勿手改；题库源 <code>data/interview-bank.json</code>
</footer>
</div>
<script>var ANS_FILES = __ANSFILES__;</script>
<script>/*__ANSJS__*/</script>
<script>/*__JS__*/</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
