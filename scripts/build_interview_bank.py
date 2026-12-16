#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 data/interview-bank.json + data/jobs.json 渲染成 interview-bank/index.html。

用法：
    python3 scripts/build_interview_bank.py

产物是自包含 HTML（内联 CSS/JS，无外部依赖），双击即可打开。
题库数据来自小红书 @程序员明哥 的公开面经（正文 + 图片 OCR），
再按目标岗位（data/jobs.json 的 主投 / 冲刺）做题型匹配。
"""

import hashlib
import html
import json
import pathlib
import re
from collections import Counter, OrderedDict

ROOT = pathlib.Path(__file__).resolve().parent.parent
BANK = ROOT / "data" / "interview-bank.json"
JOBS = ROOT / "data" / "jobs.json"
ANSWERS = ROOT / "data" / "interview-bank-answers.json"
OUT = ROOT / "interview-bank" / "index.html"
OUT_JS = ROOT / "interview-bank" / "answers.js"

GROUPS = [
    ("AI 应用 / Agent 方向",
     ["Agent / 工具调用 / 编排", "RAG / 向量检索", "大模型 / LLM 基础", "AI 工程落地 / 可观测 / 成本"],
     "账号里最核心的部分：Agent 工程、RAG 链路、大模型原理与 AI 线上落地。"),
    ("后端基本功",
     ["Go 语言 / 运行时", "Python / 框架", "MySQL / 数据库", "Redis / 缓存", "消息队列",
      "分布式 / 微服务", "网络 / 操作系统 / Linux", "K8s / 云原生", "系统设计 / 场景题", "支付 / 风控 / 安全"],
     "不管投 Agent 岗还是普通后端岗，这一组都是硬门槛，且几乎必追「你线上怎么做的」。"),
    ("通用面试题",
     ["算法 / 手撕", "项目 / 简历 / 软素质", "HR / 动机 / 反问"],
     "算法、项目深挖、动机与反问——与岗位方向无关，每场都会遇到。"),
]

HINTS = {
    "Agent / 工具调用 / 编排": "工具调用链路、ReAct 与 Plan-Execute 取舍、多智能体编排、记忆与上下文；高频追问「工具调用失败怎么兜底」。",
    "RAG / 向量检索": "切分、双路召回、重排、评测闭环；高频追问「召回不准 / 效果怎么量化」。",
    "大模型 / LLM 基础": "Transformer、微调与 LoRA、推理加速与 KV Cache、模型选型与成本；多考工程取舍而非公式推导。",
    "AI 工程落地 / 可观测 / 成本": "降级兜底、超时重试、幂等、监控告警、Token 成本；本质是「模型挂了系统怎么活」。",
    "Go 语言 / 运行时": "GMP 调度、channel、context、pprof；常与高并发、长连接场景一起问。",
    "Python / 框架": "FastAPI 原理、装饰器/生成器、GIL 与异步；偏 AI 应用后端。",
    "MySQL / 数据库": "索引与执行计划、事务与 MVCC、锁、分库分表、慢 SQL 优化。",
    "Redis / 缓存": "数据结构、持久化、击穿雪崩穿透、分布式锁、集群与热 key。",
    "消息队列": "消息可靠性、重复消费与幂等、积压排查、顺序消息与事务消息。",
    "分布式 / 微服务": "RPC、注册中心、限流熔断降级、分布式事务与一致性。",
    "网络 / 操作系统 / Linux": "TCP/HTTP、epoll 与 IO 模型、零拷贝、Linux 排查命令。",
    "K8s / 云原生": "Pod/Deployment、资源与调度、探针、多租户隔离、镜像优化。",
    "系统设计 / 场景题": "容量估算、模块拆分、异常边界、trade-off；主管面常考。",
    "算法 / 手撕": "多为中等题：链表、二叉树、堆/TopK、LRU、DP；重边界与复杂度。",
    "支付 / 风控 / 安全": "资金一致性、对账与防重、降级兜底、提示注入与内容安全。",
    "项目 / 简历 / 软素质": "项目深挖、难点与指标、技术选型、跨团队协作。",
    "HR / 动机 / 反问": "离职原因、稳定性、期望与反问；常出现「能不能接受值班」。",
}

# 岗位 JD 关键词 → 对应考点（用于「这个岗位该刷什么」）
JOB_KW = [
    ("大模型", "大模型 / LLM 基础"), ("推理", "大模型 / LLM 基础"), ("LLM", "大模型 / LLM 基础"),
    ("模型", "大模型 / LLM 基础"), ("微调", "大模型 / LLM 基础"), ("vLLM", "大模型 / LLM 基础"),
    ("RAG", "RAG / 向量检索"), ("检索", "RAG / 向量检索"), ("向量", "RAG / 向量检索"),
    ("Agent", "Agent / 工具调用 / 编排"), ("智能体", "Agent / 工具调用 / 编排"), ("MCP", "Agent / 工具调用 / 编排"),
    ("编排", "Agent / 工具调用 / 编排"), ("工具调用", "Agent / 工具调用 / 编排"),
    ("GPU", "AI 工程落地 / 可观测 / 成本"), ("算力", "AI 工程落地 / 可观测 / 成本"),
    ("监控", "AI 工程落地 / 可观测 / 成本"), ("可观测", "AI 工程落地 / 可观测 / 成本"),
    ("Go", "Go 语言 / 运行时"), ("Golang", "Go 语言 / 运行时"), ("Python", "Python / 框架"),
    ("Kubernetes", "K8s / 云原生"), ("K8s", "K8s / 云原生"), ("容器", "K8s / 云原生"),
    ("Docker", "K8s / 云原生"), ("调度", "K8s / 云原生"),
    ("分布式", "分布式 / 微服务"), ("微服务", "分布式 / 微服务"), ("RPC", "分布式 / 微服务"),
    ("网关", "分布式 / 微服务"), ("服务治理", "分布式 / 微服务"), ("限流", "分布式 / 微服务"),
    ("高并发", "系统设计 / 场景题"), ("高可用", "系统设计 / 场景题"), ("架构", "系统设计 / 场景题"),
    ("MySQL", "MySQL / 数据库"), ("数据库", "MySQL / 数据库"), ("存储", "MySQL / 数据库"),
    ("Redis", "Redis / 缓存"), ("缓存", "Redis / 缓存"),
    ("Kafka", "消息队列"), ("消息队列", "消息队列"), ("MQ", "消息队列"),
    ("TCP", "网络 / 操作系统 / Linux"), ("网络", "网络 / 操作系统 / Linux"), ("Linux", "网络 / 操作系统 / Linux"),
    ("支付", "支付 / 风控 / 安全"), ("风控", "支付 / 风控 / 安全"), ("安全", "支付 / 风控 / 安全"),
    ("算法", "算法 / 手撕"), ("数据结构", "算法 / 手撕"),
]

COMPANIES = ["字节跳动", "字节", "抖音", "今日头条", "头条", "腾讯 CSIG", "腾讯云智", "腾讯云", "腾讯", "微信支付",
             "天美", "阿里云", "阿里巴巴", "阿里", "蚂蚁", "菜鸟", "飞猪", "淘天", "高德", "京东金融", "京东",
             "百度", "文心", "美团", "小象", "快手", "拼多多", "小红书", "哔哩哔哩", "B站", "滴滴", "网易云",
             "网易", "华为云", "华为", "荣耀", "小米", "OPPO", "vivo", "携程", "去哪儿", "贝壳", "瓜子", "唯品会",
             "得物", "SHEIN", "货拉拉", "满帮", "顺丰", "中通", "圆通", "极兔", "理想", "蔚来", "小鹏", "比亚迪",
             "吉利", "极氪", "零跑", "宁德时代", "美的", "海尔", "卡奥斯", "格力", "TCL", "中国移动", "中国电信",
             "招商银行", "平安", "众安", "微众", "度小满", "东方财富", "同花顺", "恒生", "金蝶", "用友",
             "月之暗面", "Kimi", "MiniMax", "minimax", "智谱", "百川", "阶跃星辰", "商汤", "旷视", "云知声",
             "壁仞", "摩尔线程", "沐曦", "寒武纪", "智元", "优必选", "宇树", "Pacvue", "作业帮", "好未来",
             "新东方", "猿辅导", "红果", "番茄", "咪咕", "盛趣", "莉莉丝", "米哈游", "叠纸", "鹰角", "三七",
             "完美世界", "知乎", "微博", "Soul", "脉脉", "BOSS直聘", "猎聘", "58同城", "传音", "大疆", "影石",
             "科大讯飞", "讯飞", "奇虎360", "360", "软通动力", "金山", "WPS", "钉钉", "飞书", "汇丰", "Coupang",
             "Shopee", "虾皮", "Lazada", "TikTok", "Meta", "Amazon", "微软", "Google", "Apple", "奇瑞",
             "爱奇艺", "喜马拉雅", "币安", "BIGO", "货拉拉", "奈雪", "海尔卡奥斯"]

KWS = ["幂等", "降级", "兜底", "重试", "一致", "对账", "RAG", "召回", "重排", "向量", "切分",
       "Agent", "工具调用", "Function Calling", "上下文", "幻觉", "评测", "成本", "并发", "性能",
       "索引", "事务", "MVCC", "分库分表", "Redis", "雪崩", "击穿",
       "分布式锁", "Kafka", "消息积压", "限流", "熔断", "RPC", "K8s", "手撕", "多租户", "SSE", "流式"]

TIER_ORDER = ["主投", "冲刺"]

# 答案面板样式（放在 f-string 外面，避免 {{ }} 转义地狱）
ANS_CSS = """
.ansbtn{margin-left:8px;font-size:12px;line-height:1.6;padding:1px 9px;border:1px solid var(--line);
  background:var(--chip);color:#4a4a52;border-radius:999px;cursor:pointer;vertical-align:1px;font-family:inherit}
.ansbtn:hover{border-color:var(--accent);color:var(--accent)}
.ansbtn.on{background:var(--accent);border-color:var(--accent);color:#fff}
.ansbtn.busy{opacity:.55;cursor:progress}
.ansbox{margin-top:12px;padding:14px 16px;background:#fdfcfa;border:1px solid var(--line);
  border-left:3px solid var(--accent);border-radius:10px;font-size:14px}
.ansbox p{margin:0 0 10px;line-height:1.78}
.ansbox .a-lead{font-weight:600;color:#20201f}
.ansbox .a-h{font-size:12.5px;font-weight:600;color:var(--accent);letter-spacing:.04em;margin:14px 0 6px}
.ansbox ol,.ansbox ul{margin:0;padding-left:20px}
.ansbox li{margin:0 0 7px;line-height:1.72}
.ansbox .a-meta{font-size:12px;color:var(--muted);margin:12px 0 0}
"""

# 答案面板交互（懒加载 answers.js）
ANS_JS = """
const ansPromises = {};
function loadAns(cat) {
  const file = (typeof ANS_FILES !== 'undefined') ? ANS_FILES[cat] : null;
  if (!file) return Promise.reject(new Error('no shard for ' + cat));
  if (ansPromises[cat]) return ansPromises[cat];
  ansPromises[cat] = new Promise((res, rej) => {
    const s = document.createElement('script');
    s.src = file;
    s.onload = () => res(window.BANK_ANS || {});
    s.onerror = () => rej(new Error(file + ' load failed'));
    document.head.appendChild(s);
  });
  return ansPromises[cat];
}
function mk(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}
function renderAns(box, a) {
  box.textContent = '';
  if (a.skip) {
    box.appendChild(mk('p', 'a-lead', '这道在面经原文里只是正文碎片，没有可回答的问题。'));
    if (a.reason) box.appendChild(mk('p', 'a-meta', '原文：' + a.reason));
    return;
  }
  if (a.lead) box.appendChild(mk('p', 'a-lead', a.lead));
  (a.body || []).forEach(t => box.appendChild(mk('p', null, t)));
  if ((a.steps || []).length) {
    box.appendChild(mk('div', 'a-h', '怎么做'));
    const ol = document.createElement('ol');
    a.steps.forEach(s => {
      const li = document.createElement('li');
      li.appendChild(mk('b', null, (s.h || '') + '：'));
      li.appendChild(document.createTextNode(s.p || ''));
      ol.appendChild(li);
    });
    box.appendChild(ol);
  }
  if ((a.mistakes || []).length) {
    box.appendChild(mk('div', 'a-h', '常见错答'));
    const ul = document.createElement('ul');
    a.mistakes.forEach(m => ul.appendChild(mk('li', null, m)));
    box.appendChild(ul);
  }
  if ((a.fu || []).length) {
    box.appendChild(mk('div', 'a-h', '可能追问'));
    const ol = document.createElement('ol');
    a.fu.forEach(f => {
      const li = document.createElement('li');
      li.appendChild(mk('b', null, '问：'));
      li.appendChild(document.createTextNode(f.q || ''));
      li.appendChild(document.createElement('br'));
      li.appendChild(mk('b', null, '答：'));
      li.appendChild(document.createTextNode(f.a || ''));
      ol.appendChild(li);
    });
    box.appendChild(ol);
  }
  if ((a.tags || []).length) box.appendChild(mk('p', 'a-meta', a.tags.join(' · ')));
}
document.addEventListener('click', async e => {
  const btn = e.target.closest('.ansbtn');
  if (!btn) return;
  const li = btn.closest('li.q');
  const box = li.querySelector('.ansbox');
  if (!box.hidden) {
    box.hidden = true;
    btn.classList.remove('on');
    btn.textContent = '答案';
    return;
  }
  btn.classList.add('busy');
  const sec = li.closest('section.cat');
  let data;
  try {
    data = await loadAns(sec ? sec.dataset.cat : '');
  } catch (err) {
    box.hidden = false;
    box.textContent = '';
    box.appendChild(mk('p', 'a-meta', '答案文件加载失败：本地用 file:// 打开会被浏览器拦截，请用 http 服务访问。'));
    btn.classList.remove('busy');
    return;
  }
  btn.classList.remove('busy');
  const a = data[li.dataset.qid];
  if (!a) {
    box.hidden = false;
    box.textContent = '';
    box.appendChild(mk('p', 'a-meta', '这道题暂时没有答案。'));
    return;
  }
  box.hidden = false;
  btn.classList.add('on');
  btn.textContent = '收起';
  renderAns(box, a);
});
"""

# JD 里的写法 → 题库里的说法（只影响统计口径与展示，不影响分类）
KW_ALIAS = {"Golang": "Go", "golang": "Go", "Kubernetes": "K8s", "k8s": "K8s",
            "Docker": "容器", "LLM": "大模型", "Agent": "Agent", "MCP": "MCP"}


def esc(s):
    return html.escape(str(s), quote=True)


def find_company(title, note_companies):
    t = title or ""
    best = ""
    for c in note_companies:
        if c in t and len(c) > len(best):
            best = c
    return best or "未标注"


def short_title(t, n=24):
    t = (t or "").strip()
    return t if len(t) <= n else t[:n] + "…"


def dedupe_key(q):
    return re.sub(r"[\s，。,.？?！!、（）：:；;“”\"'’]", "", q).lower()[:48]


def qid_of(q):
    """与 scripts/make_answer_tasks.py 完全一致的稳定 id。"""
    return "a" + hashlib.sha1(dedupe_key(q).encode()).hexdigest()[:10]


def load_answers():
    if not ANSWERS.exists():
        return {}, {}
    d = json.loads(ANSWERS.read_text())
    return d.get("answers") or {}, d.get("skipped") or {}


def load_bank():
    bank = json.loads(BANK.read_text())
    exclude = set(bank.get("exclude_cats") or [])
    rows = [r for r in bank["questions"] if r.get("cat") not in exclude]
    return bank.get("meta", {}), rows


def load_jobs():
    data = json.loads(JOBS.read_text())
    return data.get("jobs", [])


def company_of(job_company, question_companies):
    """把岗位公司名映射到题库里出现过的公司标签。"""
    jc = job_company or ""
    best = ""
    for c in question_companies:
        if c == "未标注":
            continue
        if c in jc and len(c) > len(best):
            best = c
    return best


def main():
    meta, rows = load_bank()
    answers, skipped = load_answers()

    payload, cat_of = {}, {}
    for qid, a in answers.items():
        payload[qid] = {"skip": False,
                        **{k: a.get(k) for k in ("lead", "body", "steps", "mistakes", "fu", "tags")}}
        cat_of[qid] = a.get("cat") or "未分类"
    for qid, s in skipped.items():
        payload[qid] = {"skip": True, "reason": s.get("reason", "")}
        cat_of[qid] = s.get("cat") or "未分类"

    # 答案按分类拆文件：点开某分类第一道题时才下载那一份，避免首屏拖 10MB
    by_cat = {}
    for qid, rec in payload.items():
        by_cat.setdefault(cat_of[qid], {})[qid] = rec
    files = {}
    for stale in OUT.parent.glob("answers-*.js"):
        stale.unlink()
    for i, (cat, recs) in enumerate(sorted(by_cat.items()), 1):
        name = f"answers-{i:02d}.js"
        files[cat] = name
        (OUT.parent / name).write_text(
            "Object.assign(window.BANK_ANS||(window.BANK_ANS={})," +
            json.dumps(recs, ensure_ascii=False, separators=(",", ":")) + ");\n",
            encoding="utf-8")
    if OUT_JS.exists():
        OUT_JS.unlink()
    total_bytes = sum((OUT.parent / n).stat().st_size for n in files.values())
    print("written", len(files), "answer shards,", total_bytes, "bytes |",
          "answers", len(answers), "| skipped", len(skipped))
    jobs = load_jobs()

    # 公司识别
    for r in rows:
        r["company"] = find_company(r.get("title"), COMPANIES)

    # 去重
    groups = OrderedDict()
    for r in rows:
        k = dedupe_key(r["q"])
        g = groups.get(k)
        if not g:
            g = groups[k] = {"q": r["q"], "cat": r["cat"], "count": 0, "sources": []}
        g["count"] += 1
        if len(g["sources"]) < 10:
            g["sources"].append({"company": r["company"], "title": r["title"], "note_id": r["note_id"]})

    cats = OrderedDict()
    for g in groups.values():
        cats.setdefault(g["cat"], []).append(g)

    total_q = len(groups)
    total_raw = len(rows)
    cat_counts = {c: len(v) for c, v in cats.items()}
    maxc = max(cat_counts.values()) if cat_counts else 1
    notes_with_q = len({r["note_id"] for r in rows})
    notes_total = meta.get("notes_total", notes_with_q)

    comp_counter = Counter()
    for g in groups.values():
        for s in g["sources"]:
            if s["company"] != "未标注":
                comp_counter[s["company"]] += 1
    q_companies = list(comp_counter)

    # ---- 岗位 × 题库匹配 ----
    job_cards = []
    for tier in TIER_ORDER:
        tier_jobs = [j for j in jobs if j.get("tier") == tier]
        if not tier_jobs:
            continue
        cards = []
        for j in tier_jobs:
            jtext = " ".join(str(x) for x in [j.get("title", ""), j.get("band", ""),
                                              j.get("languages", ""), " ".join(j.get("must") or [])])
            jlow = jtext.lower()
            hits = OrderedDict()
            for kw, cat in JOB_KW:
                if kw.lower() not in jlow:
                    continue
                label = KW_ALIAS.get(kw, kw)
                if label in hits:
                    continue
                term = "Go" if label == "Go" else label
                n = sum(1 for g in groups.values() if term.lower() in g["q"].lower())
                if n:
                    hits[label] = (n, cat)
            top_kw = sorted(hits.items(), key=lambda kv: -kv[1][0])[:6]
            focus = Counter()
            for _, (n, cat) in hits.items():
                focus[cat] += n
            top_cats = [c for c, _ in focus.most_common(3)]
            comp = company_of(j.get("company", ""), q_companies)
            comp_n = sum(1 for g in groups.values()
                         if any(s["company"] == comp for s in g["sources"])) if comp else 0
            kw_html = "".join(
                f'<button class="jchip" data-kw="{esc(kw)}">{esc(kw)}<em>{n}</em></button>'
                for kw, (n, _) in top_kw) or '<span class="jnone">JD 里没有可匹配的技术关键词</span>'
            cat_html = "".join(
                f'<button class="jchip cat" data-cat="{esc(c)}">{esc(c)}</button>' for c in top_cats)
            comp_html = (f'<button class="jchip comp" data-comp="{esc(comp)}">{esc(comp)} 真题<em>{comp_n}</em></button>'
                         if comp and comp_n else '')
            cards.append(
                f'<article class="jcard">'
                f'<div class="jhead"><span class="jtitle">{esc(j.get("title"))}</span></div>'
                f'<div class="jmeta"><span class="jco">{esc(j.get("company"))}</span>'
                f'<span class="jband">{esc(j.get("band"))}</span>'
                f'<span class="jlang">{esc(j.get("languages"))}</span></div>'
                f'<div class="jrow">{comp_html}{kw_html}</div>'
                f'<div class="jrow">{cat_html}</div>'
                f'</article>')
        job_cards.append(
            f'<div class="jgroup"><h3>{esc(tier)}<em>{len(tier_jobs)} 个岗位</em></h3>'
            f'<div class="jgrid">{"".join(cards)}</div></div>')

    # ---- 导航 / 分区 ----
    nav_parts = []
    for gname, gcats, gdesc in GROUPS:
        present = [c for c in gcats if cats.get(c)]
        if not present:
            continue
        nav_parts.append(f'<p class="navgroup">{esc(gname)}<em>{sum(len(cats[c]) for c in present)}</em></p>')
        for c in present:
            nav_parts.append(
                f'<button class="navbtn" data-cat="{esc(c)}"><span class="navname">{esc(c)}</span>'
                f'<span class="navcount">{len(cats[c])}</span></button>')
    nav_items = "".join(nav_parts)

    def card_html(items):
        out = []
        for i, g in enumerate(items, 1):
            comps, seen = [], set()
            for s in g["sources"]:
                if s["company"] in seen:
                    continue
                seen.add(s["company"])
                comps.append(f'<span class="src">{esc(s["company"])}</span>')
            cnt = f'<span class="cnt">×{g["count"]}</span>' if g["count"] > 1 else ""
            titles = " ｜ ".join(short_title(s["title"]) for s in g["sources"][:3])
            qid = qid_of(g["q"])
            badge = ("ans" if qid in answers else ("skip" if qid in skipped else "none"))
            btn = ('<button class="ansbtn" type="button">答案</button>'
                   if badge != "none" else "")
            out.append(
                f'<li class="q" data-qid="{qid}" data-ans="{badge}" data-text="{esc(g["q"])}" '
                f'data-comp="{esc(" ".join(s["company"] for s in g["sources"]))}">'
                f'<div class="qnum">{i}</div>'
                f'<div class="qbody"><div class="qtext">{esc(g["q"])}{cnt}{btn}</div>'
                f'<div class="qmeta">{"".join(comps)}<span class="srctitle">{esc(titles)}</span></div>'
                f'<div class="ansbox" hidden></div>'
                f"</div></li>")
        return "".join(out)

    def section_html(c):
        items = cats.get(c) or []
        if not items:
            return ""
        items = sorted(items, key=lambda g: -g["count"])
        return (
            f'<section class="cat" data-cat="{esc(c)}">'
            f'<h2><span>{esc(c)}</span><em>{len(items)} 题</em></h2>'
            f'<p class="hint">{esc(HINTS.get(c, ""))}</p>'
            f'<ol class="qlist">{card_html(items)}</ol></section>')

    sections = []
    for gname, gcats, gdesc in GROUPS:
        present = [c for c in gcats if cats.get(c)]
        if not present:
            continue
        sections.append(
            f'<div class="grouphead"><h2>{esc(gname)}</h2><p>{esc(gdesc)}</p>'
            f'<span class="gcount">{sum(len(cats[c]) for c in present)} 题 · {len(present)} 类</span></div>')
        sections.extend(section_html(c) for c in present)

    bars_parts = []
    for gname, gcats, gdesc in GROUPS:
        present = [c for c in gcats if cat_counts.get(c)]
        if not present:
            continue
        bars_parts.append(f'<p class="barhead">{esc(gname)}</p>')
        for c in present:
            bars_parts.append(
                f'<button class="bar" data-cat="{esc(c)}">'
                f'<span class="barlabel">{esc(c)}</span>'
                f'<span class="bartrack"><i style="width:{int(cat_counts[c] / maxc * 100)}%"></i></span>'
                f'<span class="barval">{cat_counts[c]}</span></button>')

    kw_counts = []
    for k in KWS:
        c = sum(1 for g in groups.values() if k.lower() in g["q"].lower())
        if c >= 4:
            kw_counts.append((k, c))
    kw_counts.sort(key=lambda x: -x[1])
    kw_html = "".join(f'<button class="kw" data-kw="{esc(k)}">{esc(k)}<em>{c}</em></button>'
                      for k, c in kw_counts[:18])

    group_line = "分组口径：" + " · ".join(
        f"<b>{esc(g)}</b> {sum(len(cats[c]) for c in gc if cats.get(c))} 题"
        for g, gc, _ in GROUPS if any(cats.get(c) for c in gc))
    top_comps = "，".join(f"{k} {v}" for k, v in comp_counter.most_common(12))

    ANS_FILES_JSON = json.dumps(files, ensure_ascii=False, separators=(",", ":"))

    doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>面经题库 · 岗位匹配版</title>
<style>
:root{{--bg:#fbfaf8;--panel:#fff;--ink:#1b1b1f;--muted:#6b6b76;--line:#e8e5df;--accent:#ff2e4d;--accent-soft:#ffe9ec;--chip:#f3f1ec;--shadow:0 1px 2px rgba(20,18,15,.05),0 8px 24px rgba(20,18,15,.05)}}
*{{box-sizing:border-box}}html,body{{margin:0;padding:0}}
body{{background:var(--bg);color:var(--ink);font:15px/1.75 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}}
.wrap{{max-width:1180px;margin:0 auto;padding:0 20px 80px}}
header.hero{{padding:52px 0 24px;border-bottom:1px solid var(--line)}}
.kicker{{display:inline-flex;align-items:center;gap:8px;font-size:12.5px;letter-spacing:.08em;color:var(--accent);font-weight:600;text-transform:uppercase}}
.kicker:before{{content:"";width:22px;height:2px;background:var(--accent);display:block}}
h1{{font-size:33px;line-height:1.3;margin:14px 0 10px;letter-spacing:-.01em}}
h1 small{{display:block;font-size:15px;font-weight:400;color:var(--muted);letter-spacing:0;margin-top:8px}}
.back{{display:inline-block;margin-top:14px;font-size:13px;color:var(--muted);text-decoration:none;border-bottom:1px dashed var(--line)}}
.back:hover{{color:var(--accent);border-color:var(--accent)}}
.stats{{display:flex;flex-wrap:wrap;gap:10px;margin-top:20px}}
.stat{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 16px;min-width:112px;box-shadow:var(--shadow)}}
.stat b{{display:block;font-size:22px;line-height:1.2}}.stat span{{font-size:12px;color:var(--muted)}}
.summary{{margin:30px 0 8px;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:24px 26px;box-shadow:var(--shadow)}}
.summary h2{{margin:0 0 12px;font-size:18px}}
.summary p{{margin:0 0 12px;color:#3a3a42}}.summary ul{{margin:6px 0 0;padding-left:20px;color:#3a3a42}}
.summary li{{margin:4px 0}}.summary b{{color:var(--ink)}}
.jobs{{margin:26px 0 0;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:22px 24px 8px;box-shadow:var(--shadow)}}
.jobs>h2{{margin:0 0 4px;font-size:18px}}.jobs>.lead{{margin:0 0 16px;font-size:13px;color:var(--muted)}}
.jgroup{{margin:0 0 22px}}.jgroup h3{{margin:0 0 10px;font-size:14.5px;display:flex;align-items:baseline;gap:8px}}
.jgroup h3 em{{font-style:normal;font-weight:400;font-size:12px;color:var(--muted)}}
.jgrid{{display:grid;grid-template-columns:1fr 1fr;gap:10px}}
.jcard{{border:1px solid var(--line);border-radius:12px;padding:12px 14px;background:#fff}}
.jtitle{{font-size:13.5px;font-weight:600;line-height:1.5;display:block}}
.jmeta{{display:flex;flex-wrap:wrap;gap:6px;margin:7px 0 8px;font-size:11.5px;color:var(--muted)}}
.jco{{color:var(--accent);font-weight:600}}
.jrow{{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:6px}}
.jchip{{border:1px solid var(--line);background:#fff;border-radius:20px;padding:3px 10px;font-size:12px;color:#3a3a42;cursor:pointer}}
.jchip:hover{{border-color:var(--accent);color:var(--accent)}}
.jchip em{{font-style:normal;font-size:10.5px;color:var(--muted);margin-left:5px}}
.jchip.cat{{background:var(--accent-soft);border-color:transparent;color:var(--accent)}}
.jchip.comp{{background:var(--chip);border-color:transparent}}
.jnone{{font-size:12px;color:#b3aea6}}
.kwrow{{display:flex;flex-wrap:wrap;gap:8px;margin-top:4px}}
button.kw{{border:1px solid var(--line);background:#fff;border-radius:20px;padding:5px 12px;font-size:13px;color:#3a3a42;cursor:pointer}}
button.kw:hover{{border-color:var(--accent);color:var(--accent)}}
button.kw em{{font-style:normal;font-size:11px;color:var(--muted);margin-left:6px}}
.toolbar{{position:sticky;top:0;z-index:30;background:rgba(251,250,248,.94);backdrop-filter:saturate(180%) blur(10px);border-bottom:1px solid var(--line);margin-top:24px;padding:12px 0}}
.toolbar .inner{{max-width:1180px;margin:0 auto;padding:0 20px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}}
#search{{flex:1 1 260px;min-width:180px;border:1px solid var(--line);background:var(--panel);border-radius:10px;padding:10px 14px;font-size:14px;outline:none}}
#search:focus{{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-soft)}}
#comp{{border:1px solid var(--line);background:var(--panel);border-radius:10px;padding:9px 10px;font-size:13.5px;color:#3a3a42;max-width:190px}}
.tbtn{{border:1px solid var(--line);background:var(--panel);border-radius:10px;padding:9px 14px;font-size:13.5px;cursor:pointer;color:#3a3a42}}
.tbtn.on{{background:var(--ink);color:#fff;border-color:var(--ink)}}
#hits{{font-size:12.5px;color:var(--muted)}}
.layout{{display:grid;grid-template-columns:230px 1fr;gap:34px;margin-top:26px}}
aside{{position:sticky;top:76px;align-self:start;max-height:calc(100vh - 96px);overflow:auto}}
aside .navtitle{{font-size:11.5px;letter-spacing:.1em;color:var(--muted);margin:0 0 8px 6px;text-transform:uppercase}}
.navgroup{{display:flex;justify-content:space-between;align-items:center;font-size:11px;letter-spacing:.06em;color:#a49e95;margin:16px 0 5px 6px}}
.navgroup em{{font-style:normal;font-variant-numeric:tabular-nums;color:#c0bab1}}
.navbtn{{display:flex;justify-content:space-between;align-items:center;gap:8px;width:100%;text-align:left;background:none;border:0;border-radius:8px;padding:7px 10px;font-size:13.5px;color:#3a3a42;cursor:pointer}}
.navbtn:hover{{background:var(--chip)}}.navbtn.active{{background:var(--accent-soft);color:var(--accent);font-weight:600}}
.navcount{{font-size:11.5px;color:var(--muted);font-variant-numeric:tabular-nums}}
.navbtn.active .navcount{{color:var(--accent)}}
.chart{{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px 18px;margin:0 0 20px;box-shadow:var(--shadow)}}
.chart h3{{margin:0 0 12px;font-size:14px;font-weight:600}}
.barhead{{margin:10px 0 4px;font-size:11.5px;letter-spacing:.06em;color:#a49e95}}
.bar{{display:grid;grid-template-columns:150px 1fr 40px;gap:10px;align-items:center;width:100%;background:none;border:0;padding:3px 0;cursor:pointer;font-size:12.5px;color:#3a3a42;text-align:left}}
.barlabel{{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.bartrack{{background:var(--chip);border-radius:5px;height:9px;overflow:hidden}}
.bartrack i{{display:block;height:100%;background:linear-gradient(90deg,#ff5a6e,#ff2e4d);border-radius:5px}}
.barval{{text-align:right;color:var(--muted);font-variant-numeric:tabular-nums}}
.grouphead{{margin:40px 0 20px;padding:16px 20px 14px;background:var(--panel);border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:12px;scroll-margin-top:82px;box-shadow:var(--shadow)}}
.grouphead h2{{margin:0 0 5px;font-size:21px;letter-spacing:-.01em}}
.grouphead p{{margin:0;color:#5b5b64;font-size:13.2px;line-height:1.6}}
.grouphead .gcount{{display:inline-block;margin-top:7px;font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}}
section.cat{{margin:0 0 32px;scroll-margin-top:86px}}
section.cat h2{{display:flex;align-items:baseline;gap:10px;font-size:19px;margin:0 0 12px;padding-bottom:8px;border-bottom:1px solid var(--line)}}
section.cat h2 em{{font-style:normal;font-size:12.5px;color:var(--muted);font-weight:400}}
.hint{{margin:-4px 0 14px;font-size:12.5px;color:#8b867e;line-height:1.65}}
ol.qlist{{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px}}
li.q{{display:grid;grid-template-columns:38px 1fr;gap:12px;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:13px 16px;box-shadow:var(--shadow)}}
li.q:hover{{border-color:#d9d4cb}}
.qnum{{font-size:12px;color:#b3aea6;font-variant-numeric:tabular-nums;padding-top:3px;text-align:right}}
.qtext{{font-size:14.5px;line-height:1.7}}
.cnt{{display:inline-block;margin-left:8px;font-size:11px;color:var(--accent);background:var(--accent-soft);border-radius:20px;padding:1px 8px;vertical-align:1px}}
.qmeta{{margin-top:6px;display:flex;flex-wrap:wrap;gap:6px;align-items:center}}
.src{{font-size:11.5px;background:var(--chip);border-radius:6px;padding:1.5px 8px;color:#5b5b64}}
.srctitle{{font-size:11.5px;color:#a7a29a;margin-left:2px}}
.hidden{{display:none !important}}
footer{{border-top:1px solid var(--line);margin-top:20px;padding-top:18px;font-size:12.5px;color:var(--muted);line-height:1.8}}
@media (max-width:900px){{.layout{{grid-template-columns:1fr}}aside{{display:none}}.jgrid{{grid-template-columns:1fr}}h1{{font-size:26px}}}}
{ANS_CSS}
@media print{{.toolbar,aside,.chart,.jobs{{display:none}}body{{background:#fff}}li.q{{break-inside:avoid;box-shadow:none}}}}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div class="kicker">Interview Bank · Matched to Jobs</div>
    <h1>面经题库 · 岗位匹配版
      <small>题库来自小红书 @程序员明哥 的公开面经（{notes_total} 篇笔记，正文 + 图片 OCR 提取）；<br>
      右下按考点分类，右上按目标岗位（主投 / 冲刺）做题型匹配。</small>
    </h1>
    <div class="stats">
      <div class="stat"><b>{total_raw}</b><span>原始题目</span></div>
      <div class="stat"><b>{total_q}</b><span>去重后题目</span></div>
      <div class="stat"><b>{len(cat_counts)}</b><span>考点分类</span></div>
      <div class="stat"><b>{notes_with_q}</b><span>含题笔记</span></div>
      <div class="stat"><b>{len(answers)}</b><span>带答案</span></div>
      <div class="stat"><b>{len([j for j in jobs if j.get('tier') in TIER_ORDER])}</b><span>匹配岗位</span></div>
    </div>
    <a class="back" href="../index.html">← 返回岗位池首页</a>
    <a class="back" href="../prep/index.html">非 AI · 四模块备考 →</a>
  </header>

  <div class="summary">
    <h2>一页总结</h2>
    <p>这批面经集中在 <b>「后端 + 大模型应用」</b> 这个复合岗位：不是算法岗，也不是纯业务后端，而是「把 LLM / Agent 塞进线上系统」的工程岗。题目结构稳定 —— <b>一半传统后端八股（Go、MySQL、Redis、MQ、分布式），一半 AI 应用工程（RAG 链路、Agent 工具调用、上下文与成本治理）</b>。</p>
    <p style="margin:2px 0 12px">{group_line}</p>
    <ul>
      <li><b>八股仍是硬门槛</b>：MySQL {cat_counts.get('MySQL / 数据库', 0)}、Redis {cat_counts.get('Redis / 缓存', 0)}、分布式 {cat_counts.get('分布式 / 微服务', 0)}、网络 {cat_counts.get('网络 / 操作系统 / Linux', 0)}、消息队列 {cat_counts.get('消息队列', 0)}、Go {cat_counts.get('Go 语言 / 运行时', 0)}，且几乎必追「你线上怎么配置、怎么排查」。</li>
      <li><b>AI 侧考链路不考名词</b>：RAG 从切分、双路召回、重排到幻觉兜底；Agent 考 Function Calling 异常兜底、ReAct 与 Plan-Execute 取舍、记忆与上下文膨胀。</li>
      <li><b>最高频的杀手锏是「模型挂了怎么办」</b>：降级、兜底、幂等、对账、可观测、成本控制，在支付/电商类面经里被反复追问。</li>
      <li><b>手撕难度中等</b>：链表 / 二叉树 / 堆 TopK / LRU / DP，重边界与复杂度，很少 hard。</li>
    </ul>
    <p style="margin-top:14px;color:#6b6b76;font-size:13px">出现频次较高的公司：{esc(top_comps)}</p>
  </div>

  <div class="jobs">
    <h2>目标岗位 × 题库</h2>
    <p class="lead">按 <b>data/jobs.json</b> 里的主投 / 冲刺岗位，用 JD 关键词匹配题库。点关键词筛题，点分类直接跳到对应章节，点公司看该公司的真题。</p>
    {''.join(job_cards)}
  </div>

  <div class="summary" style="margin-top:20px">
    <h2>高频考点词（点一下直接筛题）</h2>
    <div class="kwrow">{kw_html}</div>
  </div>

  <div class="toolbar">
    <div class="inner">
      <input id="search" type="search" placeholder="搜索题目关键词，例如：Redis / RAG / 幂等 / 一致性">
      <button class="tbtn" id="btnAll">全部</button>
      <select id="comp"><option value="">全部公司/岗位</option></select>
      <button class="tbtn" id="btnFreq">只看高频（≥2 次）</button>
      <button class="tbtn" id="btnAns">只看有答案</button>
      <span id="hits"></span>
    </div>
  </div>

  <div class="layout">
    <aside>
      <p class="navtitle">考点分类</p>
      {nav_items}
    </aside>
    <main>
      <div class="chart">
        <h3>各考点题目分布</h3>
        {''.join(bars_parts)}
      </div>
      {''.join(sections)}
    </main>
  </div>

  <footer>
    数据来源：小红书 @程序员明哥 公开笔记（抓取于 {esc(meta.get('captured_at', ''))}，共 {notes_total} 篇），仅用于个人复习整理；题目保留原作者表述，图片 OCR 部分已做噪声过滤，个别措辞可能有识别误差。<br>
    覆盖口径：{notes_with_q} 篇笔记可提取出题目，原始 {total_raw} 条，按措辞去重后 {total_q} 条；岗位匹配基于 data/jobs.json 的 JD 关键词，仅供参考。
  </footer>
</div>

<script>
const qs = [...document.querySelectorAll('li.q')];
const cats = [...document.querySelectorAll('section.cat')];
const search = document.getElementById('search');
const compSel = document.getElementById('comp');
const hits = document.getElementById('hits');
let freqOnly = false;
let ansOnly = false;

[...new Set(qs.flatMap(el => (el.dataset.comp || '').split(' ').filter(c => c && c !== '未标注')))].sort()
  .forEach(c => {{ const o = document.createElement('option'); o.value = c; o.textContent = c; compSel.appendChild(o); }});

function apply() {{
  const kw = search.value.trim().toLowerCase();
  let shown = 0;
  qs.forEach(el => {{
    const txt = (el.dataset.text || '').toLowerCase() + ' ' + (el.dataset.comp || '').toLowerCase();
    const freqOk = !freqOnly || !!el.querySelector('.cnt');
    const ansOk = !ansOnly || el.dataset.ans === 'ans';
    const compOk = !compSel.value || (el.dataset.comp || '').split(' ').includes(compSel.value);
    const ok = (!kw || txt.includes(kw)) && freqOk && compOk && ansOk;
    el.classList.toggle('hidden', !ok);
    if (ok) shown++;
  }});
  cats.forEach(sec => {{
    const any = [...sec.querySelectorAll('li.q')].some(el => !el.classList.contains('hidden'));
    sec.classList.toggle('hidden', !any);
  }});
  hits.textContent = (kw || freqOnly || ansOnly || compSel.value)
    ? `命中 ${{shown}} 题` : `共 ${{qs.length}} 题`;
}}

function jumpToCat(name) {{
  const sec = cats.find(s => s.dataset.cat === name);
  if (!sec) return;
  sec.classList.remove('hidden');
  sec.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
  document.querySelectorAll('.navbtn').forEach(b => b.classList.toggle('active', b.dataset.cat === name));
}}

search.addEventListener('input', apply);
compSel.addEventListener('change', apply);
document.getElementById('btnFreq').addEventListener('click', e => {{
  freqOnly = !freqOnly; e.target.classList.toggle('on', freqOnly); apply();
}});
document.getElementById('btnAns').addEventListener('click', e => {{
  ansOnly = !ansOnly; e.target.classList.toggle('on', ansOnly); apply();
}});
document.getElementById('btnAll').addEventListener('click', () => {{
  search.value = ''; freqOnly = false; ansOnly = false; compSel.value = '';
  document.getElementById('btnFreq').classList.remove('on');
  document.getElementById('btnAns').classList.remove('on');
  apply();
  document.querySelectorAll('.navbtn').forEach(b => b.classList.remove('active'));
}});
document.querySelectorAll('.navbtn').forEach(btn => btn.addEventListener('click', () => jumpToCat(btn.dataset.cat)));
document.querySelectorAll('.bar').forEach(b => b.addEventListener('click', () => jumpToCat(b.dataset.cat)));
document.querySelectorAll('button.kw').forEach(b => b.addEventListener('click', () => {{
  search.value = b.dataset.kw; compSel.value = ''; apply();
  const first = document.querySelector('section.cat:not(.hidden)');
  if (first) first.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
}}));
document.querySelectorAll('.jchip').forEach(b => b.addEventListener('click', () => {{
  if (b.dataset.kw) {{ search.value = b.dataset.kw; compSel.value = ''; }}
  if (b.dataset.comp) {{ compSel.value = b.dataset.comp; search.value = ''; }}
  if (b.dataset.cat) {{ search.value = ''; compSel.value = ''; apply(); jumpToCat(b.dataset.cat); return; }}
  apply();
  const first = document.querySelector('section.cat:not(.hidden)');
  if (first) first.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
}}));
apply();
</script>
<script>
const ANS_FILES = {ANS_FILES_JSON};
{ANS_JS}
</script>
</body>
</html>"""

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(doc, encoding="utf-8")
    print("written", OUT, OUT.stat().st_size, "bytes")

    print("questions", total_q, "| categories", len(cat_counts),
          "| jobs matched", len([j for j in jobs if j.get("tier") in TIER_ORDER]))


if __name__ == "__main__":
    main()