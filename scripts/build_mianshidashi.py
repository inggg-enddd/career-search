#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 data/mianshidashi/questions.json 渲染成 interview-bank/mianshidashi.html。

用法：
    python3 scripts/build_mianshidashi.py

产物是自包含 HTML（内联 CSS/JS/数据，无外部依赖），双击即可打开。
数据来源：面试大师 mianshidashi.cn 面经题库（1590 道题逐题抓取），
按「后端技术 / Go / Agent」口径筛选，保留题目 + 60 秒回答 + 深入解析 + 易错点 + 追问。
"""

import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "mianshidashi" / "questions.json"
OUT = ROOT / "interview-bank" / "mianshidashi.html"

COMPANY_CN = {
    "kuaishou": "快手", "bytedance": "字节跳动", "meituan": "美团", "tencent": "腾讯", "xiaomi": "小米",
    "ningbo-bank": "宁波银行", "baidu": "百度", "didi": "滴滴", "pdd": "拼多多", "jd": "京东",
    "huawei": "华为", "bilibili": "哔哩哔哩", "alibaba": "阿里巴巴", "antgroup": "蚂蚁集团",
    "netease": "网易", "qihoo360": "360", "xiaohongshu": "小红书", "xiecheng": "携程",
    "tal": "好未来", "shopee": "Shopee", "moonshot": "月之暗面", "minimax": "MiniMax",
    "cider": "Cider", "lenovo": "联想", "yaowang": "遥望科技", "sensetime": "商汤科技",
    "vivo": "vivo", "sohu-changyou": "搜狐畅游", "weibo": "微博", "kingsoft": "金山办公",
    "moorethreads": "摩尔线程", "iflytek": "科大讯飞", "hikvision": "海康威视", "megvii": "旷视",
    "huya": "虎牙", "wenge": "中科闻歌", "zuoyebang": "作业帮", "lixiang-auto": "理想汽车",
    "nio": "蔚来", "agibot": "智元机器人", "allwinner": "全志科技", "amlogic": "晶晨半导体",
    "arcsoft": "虹软", "arm-china": "Arm China", "bestechnic": "恒玄科技", "bosch": "博世",
    "changan-auto": "长安汽车", "changg uang-chenxin": "长光辰芯", "changsha-feiteng-info": "长沙飞腾信息",
    "chipsea": "芯海科技", "cvte": "CVTE", "dahua": "大华", "dji": "大疆", "espressif": "乐鑫科技",
    "goodix": "汇顶科技", "hirain": "经纬恒润", "honor": "荣耀", "innosilicon": "芯动科技",
    "insta360": "影石 Insta360", "jingjia-micro": "景嘉微", "momenta": "Momenta",
    "netease-fuxi": "网易伏羲", "novastar": "诺瓦星云", "oppo": "OPPO", "qualcomm": "高通 Qualcomm",
    "ruilong-surgical": "瑞龙外科", "sigmastar": "星宸科技", "sinovatio": "中新赛克", "t-head": "平头哥",
    "ti": "TI", "tp-link": "TP-Link", "xpeng": "小鹏汽车", "zeku": "ZEKU", "zhuoyu": "卓驭",
    "ziguang-tongchuang": "紫光同创", "zte": "中兴", "changguang-chenxin": "长光辰芯",
}

CAT_HINT = {
    "Agent / RAG / 大模型应用": "Agent 编排、工具调用、MCP、Memory、RAG 检索与重排、Prompt、LLM 应用落地。",
    "Go / 并发": "goroutine 与线程、WaitGroup/channel/context、GMP；Go 岗必问的运行时细节。",
    "并发 / 多线程": "Java 并发包、锁与线程池、AQS、内存模型；后端面试高频。",
    "数据库 / 存储": "索引与执行计划、事务与隔离级别、MVCC、分库分表、慢查询。",
    "Redis / 缓存": "数据结构与底层编码、持久化、高可用、击穿雪崩、缓存一致性。",
    "消息队列": "可靠性、顺序、幂等、积压排查、Kafka/RabbitMQ/RocketMQ 对比。",
    "分布式 / 系统设计": "分布式锁、注册中心、限流熔断、一致性、容量与稳定性设计。",
    "网络 / HTTP / Linux": "TCP/HTTP/HTTPS、epoll 与 IO 模型、零拷贝、进程线程、Linux 排查。",
    "语言基础 / JVM": "Java 基础与 JVM、设计模式；后端通用语言功底。",
    "后端综合": "与后端工程强相关、但主题较综合的题。",
    "算法 / 手撕": "链表、树、排序、二分、DP、TopK、大文件处理；按题目给思路 + 复杂度 + 边界。",
}

def esc(s):
    return html.escape(s or "", quote=True)

def main():
    data = json.load(open(DATA, encoding="utf-8"))
    meta = data["meta"]
    qs = data["questions"]

    for q in qs:
        q["company_cn"] = COMPANY_CN.get(q["company"], q["company"])
        for o in q["occurrences"]:
            o["company_cn"] = COMPANY_CN.get(o["company"], o["company"])

    cats = []
    for q in qs:
        if q["cat"] not in cats:
            cats.append(q["cat"])

    cat_counts = {c: sum(1 for q in qs if q["cat"] == c) for c in cats}
    company_counts = {}
    for q in qs:
        company_counts[q["company_cn"]] = company_counts.get(q["company_cn"], 0) + 1
    company_counts = dict(sorted(company_counts.items(), key=lambda kv: (-kv[1], kv[0])))

    payload = {
        "meta": meta,
        "cats": [{"name": c, "count": cat_counts[c]} for c in cats],
        "companies": [{"name": k, "count": v} for k, v in company_counts.items()],
        "questions": [{
            "t": q["title"],
            "alt": q["title_alt"],
            "cat": q["cat"],
            "co": q["company_cn"],
            "role": q["role_cn"],
            "occ": [{"c": o["company_cn"], "r": o["role_cn"], "u": o["url"]} for o in q["occurrences"]],
            "tags": q["tags"],
            "lead": q["answer_lead"],
            "body": q["answer_body"],
            "steps": q["steps"],
            "mistakes": q["mistakes"],
            "fu": q["followups"],
            "url": q["url"],
        } for q in qs],
    }
    blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    stats = [
        (f'{meta["pages_total"]}', "逐题读完"),
        (f'{meta["pages_kept"]}', "命中口径"),
        (f'{meta["unique_kept"]}', "去重后收录"),
        (f'{meta["pages_discarded"]}', "舍弃"),
        (f'{meta["companies"]}', "覆盖公司"),
        (f'{len(cats)}', "知识分类"),
    ]
    stats_html = "".join(
        f'<div class="stat"><b>{esc(n)}</b><span>{esc(l)}</span></div>' for n, l in stats
    )

    disc_rows = "".join(
        f'<tr><td class="dname">{esc(d["reason"])}</td><td class="dnum">{d["count"]}</td>'
        f'<td class="dsamples">{esc("；".join(d["samples"][:4]))}</td></tr>'
        for d in meta["discarded_breakdown"]
    )

    cat_cards = "".join(
        f'<div class="catcard"><b>{esc(c)}</b><span>{cat_counts[c]} 题</span><p>{esc(CAT_HINT.get(c, ""))}</p></div>'
        for c in cats
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>后端 · Go · Agent · 手撕 面经 {meta["unique_kept"]} 题 · 逐题带答案</title>
<style>
:root{{
  --bg:#fbfaf8;--panel:#fff;--ink:#1b1b1f;--muted:#6b6b76;--line:#e8e5df;--accent:#ff2e4d;
  --accent-soft:#ffe9ec;--chip:#f3f1ec;--ok:#0f766e;--warn:#b45309;
  --shadow:0 1px 2px rgba(20,18,15,.05),0 8px 24px rgba(20,18,15,.05);
}}
@media (prefers-color-scheme: dark){{
  :root{{--bg:#121013;--panel:#1a171b;--ink:#ece7e4;--muted:#a49d98;--line:#2d282c;--accent:#ff6178;
  --accent-soft:#3a1c24;--chip:#241f24;--ok:#5eead4;--warn:#fbbf24;
  --shadow:0 1px 2px rgba(0,0,0,.4),0 8px 24px rgba(0,0,0,.35);}}
}}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.75 -apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}}
.wrap{{max-width:1200px;margin:0 auto;padding:0 20px 90px}}
header.hero>.wrap{{padding-bottom:0}}
header.hero{{padding:54px 0 26px;border-bottom:1px solid var(--line)}}
.kicker{{display:inline-flex;align-items:center;gap:8px;font-size:12.5px;letter-spacing:.08em;color:var(--accent);font-weight:600;text-transform:uppercase}}
.kicker:before{{content:"";width:22px;height:2px;background:var(--accent);display:block}}
h1{{font-size:34px;line-height:1.3;margin:14px 0 10px;letter-spacing:-.01em}}
h1 small{{display:block;font-size:15px;font-weight:400;color:var(--muted);letter-spacing:0;margin-top:9px;line-height:1.7}}
.lede{{margin:8px 0 0;color:var(--muted);font-size:13.5px}}
.lede a{{color:var(--accent);text-decoration:none;border-bottom:1px dashed var(--accent)}}
.stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(112px,1fr));gap:10px;margin-top:22px}}
.stat{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 14px;box-shadow:var(--shadow)}}
.stat b{{display:block;font-size:24px;line-height:1.2;font-variant-numeric:tabular-nums}}
.stat span{{font-size:12px;color:var(--muted)}}
.summary{{margin:28px 0 0;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:22px 24px;box-shadow:var(--shadow)}}
.summary h2{{margin:0 0 10px;font-size:17px}}
.summary p{{margin:0 0 10px;color:#3a3a42}}
.summary ul{{margin:6px 0 0;padding-left:20px;color:#3a3a42}}
.summary li{{margin:4px 0}}
.summary b{{color:var(--ink)}}
.rule{{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:14px}}
.rule .box{{border:1px solid var(--line);border-radius:12px;padding:14px 16px;background:var(--bg)}}
.rule .box h3{{margin:0 0 8px;font-size:13.5px;display:flex;align-items:center;gap:6px}}
.rule .box h3 i{{font-style:normal;width:7px;height:7px;border-radius:50%;background:var(--accent);display:inline-block}}
.rule .box.keep h3 i{{background:var(--ok)}}
.rule .box.drop h3 i{{background:var(--warn)}}
.rule .box ul{{margin:0;padding-left:18px;font-size:13px;color:#3a3a42}}
.rule .box li{{margin:3px 0}}
.cats{{margin:26px 0 0;display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}}
.catcard{{border:1px solid var(--line);background:var(--panel);border-radius:12px;padding:12px 14px;box-shadow:var(--shadow)}}
.catcard b{{font-size:14px}}
.catcard span{{float:right;font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}}
.catcard p{{margin:6px 0 0;font-size:12.5px;color:var(--muted);line-height:1.6}}
.discard{{margin:26px 0 0;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:20px 24px;box-shadow:var(--shadow)}}
.discard h2{{margin:0 0 4px;font-size:17px}}
.discard .lead2{{margin:0 0 14px;font-size:12.5px;color:var(--muted)}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
th,td{{text-align:left;padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:top}}
th{{font-size:11.5px;letter-spacing:.06em;color:var(--muted);text-transform:uppercase;font-weight:600}}
td.dnum{{font-variant-numeric:tabular-nums;color:var(--accent);font-weight:600;white-space:nowrap}}
td.dsamples{{color:var(--muted);font-size:12.5px;line-height:1.6}}
.toolbar{{position:sticky;top:0;z-index:40;background:color-mix(in srgb,var(--bg) 92%,transparent);backdrop-filter:saturate(180%) blur(10px);border-bottom:1px solid var(--line);margin-top:28px;padding:12px 0}}
.toolbar .inner{{max-width:1200px;margin:0 auto;padding:0 20px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}}
#search{{flex:1 1 280px;min-width:180px;border:1px solid var(--line);background:var(--panel);border-radius:10px;padding:10px 14px;font-size:14px;outline:none;color:var(--ink)}}
#search:focus{{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-soft)}}
select{{border:1px solid var(--line);background:var(--panel);border-radius:10px;padding:9px 10px;font-size:13.5px;color:var(--ink);max-width:200px}}
.tbtn{{border:1px solid var(--line);background:var(--panel);border-radius:10px;padding:9px 13px;font-size:13.5px;cursor:pointer;color:#3a3a42}}
.tbtn:hover{{border-color:var(--accent);color:var(--accent)}}
#hits{{font-size:12.5px;color:var(--muted);font-variant-numeric:tabular-nums}}
.chips{{display:flex;gap:7px;overflow-x:auto;padding-bottom:2px;scrollbar-width:none}}
.chips::-webkit-scrollbar{{display:none}}
.chip{{border:1px solid var(--line);background:var(--panel);border-radius:999px;padding:5px 12px;font-size:12.5px;color:#3a3a42;cursor:pointer;white-space:nowrap}}
.chip:hover{{border-color:var(--accent);color:var(--accent)}}
.chip.on{{background:var(--ink);color:var(--bg);border-color:var(--ink)}}
.chip em{{font-style:normal;font-size:11px;color:var(--muted);margin-left:5px}}
.chip.on em{{color:var(--bg);opacity:.7}}
.layout{{display:grid;grid-template-columns:232px 1fr;gap:30px;margin-top:24px}}
aside{{position:sticky;top:108px;align-self:start;max-height:calc(100vh - 130px);overflow:auto;padding-right:4px}}
aside .navtitle{{font-size:11.5px;letter-spacing:.1em;color:var(--muted);margin:0 0 8px 8px;text-transform:uppercase}}
.navbtn{{display:flex;justify-content:space-between;gap:8px;width:100%;text-align:left;background:none;border:0;border-radius:8px;padding:7px 10px;font-size:13.5px;color:#3a3a42;cursor:pointer}}
.navbtn:hover{{background:var(--chip)}}
.navbtn.active{{background:var(--accent-soft);color:var(--accent);font-weight:600}}
.navbtn em{{font-style:normal;color:var(--muted);font-size:12px;font-variant-numeric:tabular-nums}}
.navwrap{{margin-bottom:18px}}
.q{{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:22px 24px;margin:0 0 16px;box-shadow:var(--shadow);break-inside:avoid}}
.qmeta{{display:flex;flex-wrap:wrap;align-items:center;gap:8px;font-size:12.5px;color:var(--muted)}}
.co{{color:var(--accent);font-weight:600}}
.occ{{border:1px solid var(--line);border-radius:999px;padding:1px 8px;font-size:11px;color:var(--muted)}}
h2.qt{{margin:8px 0 8px;font-size:19px;line-height:1.5;letter-spacing:-.005em}}
.tags{{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 14px}}
.tag{{font-size:11.5px;color:var(--muted);background:var(--chip);border-radius:999px;padding:2px 9px}}
.ans{{border-left:3px solid var(--accent);background:var(--accent-soft);border-radius:0 10px 10px 0;padding:12px 16px;margin:0 0 14px}}
.ans .cap{{font-size:11.5px;letter-spacing:.08em;color:var(--accent);font-weight:700;margin-bottom:4px}}
.ans p{{margin:0 0 8px;font-size:14.5px;line-height:1.75}}
.ans p:last-child{{margin-bottom:0}}
.ans .lead{{font-weight:600}}
h3.blk{{margin:16px 0 8px;font-size:13px;letter-spacing:.05em;color:var(--muted);font-weight:700;text-transform:uppercase}}
.steps{{margin:0;padding:0;list-style:none;counter-reset:st}}
.steps li{{position:relative;padding:0 0 10px 30px;font-size:14px;color:#333}}
.steps li:before{{counter-increment:st;content:counter(st,decimal-leading-zero);position:absolute;left:0;top:1px;font-size:11.5px;color:var(--accent);font-weight:700;font-variant-numeric:tabular-nums}}
.steps b{{display:block;font-size:13.5px;margin-bottom:2px}}
.steps p{{margin:0;color:#3a3a42}}
.pit{{margin:0;padding-left:20px;font-size:13.5px;color:#3a3a42}}
.pit li{{margin:3px 0}}
details.fu{{margin-top:14px;border-top:1px dashed var(--line);padding-top:10px}}
details.fu summary{{cursor:pointer;font-size:13px;color:var(--accent);font-weight:600;list-style:none}}
details.fu summary::-webkit-details-marker{{display:none}}
details.fu summary:before{{content:"+ ";font-weight:700}}
details.fu[open] summary:before{{content:"− "}}
.fu .pair{{margin:10px 0 0;padding:10px 12px;background:var(--bg);border:1px solid var(--line);border-radius:10px}}
.fu .pair b{{display:block;font-size:13.5px;margin-bottom:3px}}
.fu .pair p{{margin:0;font-size:13px;color:#3a3a42}}
.qfoot{{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:14px;font-size:12px;color:var(--muted);flex-wrap:wrap}}
.qfoot a{{color:var(--accent);text-decoration:none}}
.qfoot a:hover{{text-decoration:underline}}
#more{{display:block;width:100%;padding:14px;border:1px dashed var(--line);border-radius:12px;background:var(--panel);color:var(--accent);font-size:14px;font-weight:600;cursor:pointer}}
#more:hover{{border-color:var(--accent);background:var(--accent-soft)}}
#top{{position:fixed;right:22px;bottom:22px;width:44px;height:44px;border-radius:50%;border:1px solid var(--line);background:var(--panel);color:var(--accent);font-size:18px;cursor:pointer;box-shadow:var(--shadow);display:none}}
.empty{{padding:60px 20px;text-align:center;color:var(--muted);font-size:14px}}
footer.foot{{margin-top:40px;padding-top:18px;border-top:1px solid var(--line);font-size:12px;color:var(--muted);line-height:1.8}}
footer.foot a{{color:var(--accent);text-decoration:none}}
@media (max-width:900px){{
  .layout{{grid-template-columns:1fr}}aside{{display:none}}.rule{{grid-template-columns:1fr}}
  h1{{font-size:27px}}.q{{padding:18px 16px}}td.dsamples{{display:none}}th:nth-child(3){{display:none}}
}}
@media print{{
  .toolbar,aside,#more,#top,footer.foot{{display:none}}body{{background:#fff;font-size:12px}}
  .q{{box-shadow:none;border-color:#ddd}}details.fu{{display:block}}details.fu[open] summary{{display:none}}
  .layout{{grid-template-columns:1fr}}
}}
</style>
</head>
<body>
<header class="hero"><div class="wrap">
  <div class="kicker">面试大师 · 面经题库 · 逐题拆解</div>
  <h1>后端 · Go · Agent · 手撕 面经 {meta["unique_kept"]} 题
    <small>把 1590 道题逐条读完，只留下后端、Go、Agent 和算法手撕的；每道题都抄下了 60 秒回答、深入解析、易错点和追问。</small>
  </h1>
  <p class="lede">数据源：<a href="{esc(meta["source_url"])}" target="_blank" rel="noopener">mianshidashi.cn 面经题库</a> · 抓取于 {esc(meta["captured_at"])} · 共 {meta["pages_total"]} 道题 · 收录 {meta["pages_kept"]} 条（去重后 {meta["unique_kept"]} 道） · 舍弃 {meta["pages_discarded"]} 条</p>
  <div class="stats">{stats_html}</div>
</div></header>

<main class="wrap">
  <section class="summary">
    <h2>这份题库是怎么筛的</h2>
    <p>原站 1590 道题按公司、岗位、知识点铺开，一大半是 CV、推荐、大模型训练、硬件、产品和测试题，还有一批纯算法概念题。逐题读完标题、标签和正文后，按下面的口径做取舍——口径写在前面，避免“凭感觉挑题”。</p>
    <div class="rule">
      <div class="box keep"><h3><i></i>保留：后端技术 / Go / Agent</h3>
        <ul>
          <li>后端开发、Java 后端、AI 应用开发岗位的真题；</li>
          <li>Go、goroutine、并发与线程模型；</li>
          <li>Agent 编排、工具调用、MCP、Memory、上下文工程；</li>
          <li>RAG 检索、重排、向量库、Prompt 与 LLM 应用落地；</li>
          <li>数据库、Redis、消息队列、分布式、网络与 Linux、系统设计；</li>
          <li>Java 基础 / JVM 这类后端通用语言功底；</li>
          <li>算法手撕：链表、树、排序、DP、TopK、大文件、字符串类手写题。</li>
        </ul>
      </div>
      <div class="box drop"><h3><i></i>舍弃：与后端/Go/Agent 无关</h3>
        <ul>
          <li>前端、客户端、浏览器渲染与工程化；</li>
          <li>算法概念与 ML 理论题（Lora、DSIN、聚类、SVM 等，非手撕）；</li>
          <li>模型训练、微调、RLHF/SFT、CUDA 与 GPU 算子；</li>
          <li>CV、多模态、推荐系统与特征工程；</li>
          <li>硬件、IC 验证、嵌入式、Linux 驱动；</li>
          <li>产品、运营、数据、测试开发与商业分析。</li>
        </ul>
      </div>
    </div>
    <h2 style="margin-top:22px">每道题记了什么</h2>
    <ul>
      <li><b>60 秒回答</b>：能直接背下来开口的版本，先给结论再展开；</li>
      <li><b>深入解析</b>：5 步左右把机制、取舍、边界讲清楚；</li>
      <li><b>易错点</b>：面试官最爱抓的那几句话；</li>
      <li><b>面试官追问</b>：点开就是下一层答案，按“追问 → 答”成对记录；</li>
      <li><b>出处</b>：保留原题链接，同题多公司出现时合并为一条并标注。</li>
    </ul>
  </section>

  <section class="cats">{cat_cards}</section>

  <section class="discard">
    <h2>舍弃的 {meta["pages_discarded"]} 道是什么</h2>
    <p class="lead2">按主因归类，一道题只记一次；示例只列前几条，方便核对口径。</p>
    <table>
      <thead><tr><th>舍弃原因</th><th>数量</th><th>示例</th></tr></thead>
      <tbody>{disc_rows}</tbody>
    </table>
  </section>
</main>

<div class="toolbar"><div class="inner">
  <input id="search" type="search" placeholder="搜标题 / 标签 / 答案，按 / 聚焦" autocomplete="off">
  <div class="chips" id="catchips"></div>
  <select id="company"><option value="">全部公司</option></select>
  <span id="hits"></span>
</div></div>

<main class="wrap"><div class="layout">
  <aside>
    <p class="navtitle">分类</p>
    <div class="navwrap" id="catnav"></div>
    <p class="navtitle">公司</p>
    <div class="navwrap" id="conav"></div>
  </aside>
  <div>
    <div id="list"></div>
    <button id="more" hidden>加载更多</button>
    <div class="empty" id="empty" hidden>没有匹配的题目，换个关键词或清空筛选。</div>
  </div>
</div>

<footer class="foot">
  题目与解析整理自 <a href="{esc(meta["source_url"])}" target="_blank" rel="noopener">面试大师面经题库</a>，版权归原作者；本页只做筛选、去重与排版，供个人复习使用。<br>
  收录 {meta["pages_kept"]} 条 / 去重 {meta["unique_kept"]} 道 · 舍弃 {meta["pages_discarded"]} 条 · 生成于 {esc(meta["captured_at"])}
</footer>
</main>
<button id="top" aria-label="回到顶部">↑</button>

<script id="data" type="application/json">{blob}</script>
<script>
(function(){{
  var DATA = JSON.parse(document.getElementById('data').textContent);
  var QS = DATA.questions, CATS = DATA.cats, COS = DATA.companies;
  var state = {{cat:'', co:'', kw:'', shown:0}};
  var BATCH = 20;
  var listEl = document.getElementById('list'), moreEl = document.getElementById('more'),
      emptyEl = document.getElementById('empty'), hitsEl = document.getElementById('hits');
  var searchEl = document.getElementById('search'), coEl = document.getElementById('company');
  var chipsEl = document.getElementById('catchips'), catnav = document.getElementById('catnav'),
      conav = document.getElementById('conav');

  function norm(s){{return (s||'').toLowerCase();}}
  QS.forEach(function(q){{
    q._s = norm([q.t, q.cat, q.co, q.role, q.tags.join(' '), q.lead, (q.body||[]).join(' '),
      q.steps.map(function(s){{return s.h+' '+s.p;}}).join(' '),
      q.mistakes.join(' '), q.fu.map(function(f){{return f.q+' '+f.a;}}).join(' ')].join(' '));
  }});

  function filtered(){{
    return QS.filter(function(q){{
      if (state.cat && q.cat !== state.cat) return false;
      if (state.co && q.co !== state.co) return false;
      if (state.kw && q._s.indexOf(state.kw) === -1) return false;
      return true;
    }});
  }}

  function esc(s){{return String(s==null?'':s).replace(/[&<>"']/g, function(c){{
    return {{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c];
  }});}}

  function card(q){{
    var occ = q.occ.length > 1 ? '<span class="occ">同题 '+q.occ.length+' 处</span>' : '';
    var tags = q.tags.map(function(t){{return '<span class="tag">'+esc(t)+'</span>';}}).join('');
    var body = (q.body||[]).map(function(p){{return '<p>'+esc(p)+'</p>';}}).join('');
    var steps = q.steps.map(function(s){{
      return '<li><b>'+esc(s.h)+'</b><p>'+esc(s.p)+'</p></li>';
    }}).join('');
    var pit = q.mistakes.map(function(m){{return '<li>'+esc(m)+'</li>';}}).join('');
    var fu = q.fu.map(function(f){{
      return '<div class="pair"><b>'+esc(f.q)+'</b><p>'+esc(f.a)+'</p></div>';
    }}).join('');
    var alt = (q.alt && q.alt.length) ? ' <span class="occ">另：'+esc(q.alt.slice(0,2).join(' / '))+'</span>' : '';
    return '<article class="q">'
      + '<div class="qmeta"><span class="co">'+esc(q.co)+'</span><span>·</span><span>'+esc(q.role)+'</span>'
      + '<span>·</span><span>'+esc(q.cat)+'</span>'+occ+alt+'</div>'
      + '<h2 class="qt">'+esc(q.t)+'</h2>'
      + '<div class="tags">'+tags+'</div>'
      + '<div class="ans"><div class="cap">60 秒回答</div><p class="lead">'+esc(q.lead)+'</p>'+body+'</div>'
      + (steps ? '<h3 class="blk">深入解析</h3><ol class="steps">'+steps+'</ol>' : '')
      + (pit ? '<h3 class="blk">易错点</h3><ul class="pit">'+pit+'</ul>' : '')
      + (fu ? '<details class="fu"><summary>面试官追问 '+q.fu.length+' 问</summary>'+fu+'</details>' : '')
      + '<div class="qfoot"><span>出处：'+esc(q.co)+' · '+esc(q.role)+'</span>'
      + '<a href="'+esc(q.url)+'" target="_blank" rel="noopener">查看原题 →</a></div>'
      + '</article>';
  }}

  function render(reset){{
    var arr = filtered();
    if (reset){{ state.shown = 0; listEl.innerHTML = ''; }}
    var slice = arr.slice(state.shown, state.shown + BATCH);
    listEl.insertAdjacentHTML('beforeend', slice.map(card).join(''));
    state.shown += slice.length;
    hitsEl.textContent = arr.length + ' / ' + QS.length + ' 题';
    emptyEl.hidden = arr.length !== 0;
    moreEl.hidden = state.shown >= arr.length;
    moreEl.textContent = '加载更多（还有 ' + (arr.length - state.shown) + ' 题）';
  }}

  function setCat(name){{
    state.cat = name;
    Array.prototype.forEach.call(document.querySelectorAll('[data-cat]'), function(b){{
      b.classList.toggle('on', b.getAttribute('data-cat') === name);
      b.classList.toggle('active', b.getAttribute('data-cat') === name);
    }});
    render(true);
    window.scrollTo({{top: document.querySelector('.toolbar').offsetTop - 8, behavior:'smooth'}});
  }}
  function setCo(name){{
    state.co = name; coEl.value = name;
    Array.prototype.forEach.call(document.querySelectorAll('[data-co]'), function(b){{
      b.classList.toggle('active', b.getAttribute('data-co') === name);
    }});
    render(true);
  }}

  chipsEl.innerHTML = '<button class="chip on" data-cat="">全部<em>'+QS.length+'</em></button>'
    + CATS.map(function(c){{return '<button class="chip" data-cat="'+esc(c.name)+'">'+esc(c.name)+'<em>'+c.count+'</em></button>';}}).join('');
  chipsEl.addEventListener('click', function(e){{
    var b = e.target.closest('[data-cat]'); if(!b) return; setCat(b.getAttribute('data-cat'));
  }});

  catnav.innerHTML = '<button class="navbtn active" data-cat="">全部<em>'+QS.length+'</em></button>'
    + CATS.map(function(c){{return '<button class="navbtn" data-cat="'+esc(c.name)+'">'+esc(c.name)+'<em>'+c.count+'</em></button>';}}).join('');
  conav.innerHTML = '<button class="navbtn active" data-co="">全部公司<em>'+QS.length+'</em></button>'
    + COS.map(function(c){{return '<button class="navbtn" data-co="'+esc(c.name)+'">'+esc(c.name)+'<em>'+c.count+'</em></button>';}}).join('');
  conav.addEventListener('click', function(e){{
    var b = e.target.closest('[data-co]'); if(!b) return; setCo(b.getAttribute('data-co'));
  }});
  catnav.addEventListener('click', function(e){{
    var b = e.target.closest('[data-cat]'); if(!b) return; setCat(b.getAttribute('data-cat'));
  }});

  coEl.innerHTML = '<option value="">全部公司</option>' + COS.map(function(c){{
    return '<option value="'+esc(c.name)+'">'+esc(c.name)+'（'+c.count+'）</option>';
  }}).join('');
  coEl.addEventListener('change', function(){{ setCo(coEl.value); }});

  var timer;
  searchEl.addEventListener('input', function(){{
    clearTimeout(timer);
    timer = setTimeout(function(){{
      state.kw = norm(searchEl.value.trim()); render(true);
    }}, 120);
  }});
  document.addEventListener('keydown', function(e){{
    if (e.key === '/' && document.activeElement !== searchEl){{ e.preventDefault(); searchEl.focus(); }}
    if (e.key === 'Escape' && document.activeElement === searchEl){{ searchEl.value=''; state.kw=''; render(true); searchEl.blur(); }}
  }});

  moreEl.addEventListener('click', function(){{ render(false); }});

  var topEl = document.getElementById('top');
  window.addEventListener('scroll', function(){{ topEl.style.display = window.scrollY > 600 ? 'block' : 'none'; }});
  topEl.addEventListener('click', function(){{ window.scrollTo({{top:0, behavior:'smooth'}}); }});

  render(true);
}})();
</script>
</body>
</html>
"""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html_doc, encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size/1024:.0f} KB, {len(qs)} questions)")

if __name__ == "__main__":
    main()
