#!/usr/bin/env python3
"""Generate aitvanhf.cv static pages + Cloudflare Worker from data.json.

Usage:
  python3 build.py            # write dist/ pages and worker.js
  python3 build.py --deploy   # also deploy worker.js via the Cloudflare connector

Adding content: append an entry to tools/deals in data.json (slug, name,
seo_title, desc, free/cond, warn, date, optional pain/url), then rebuild
and redeploy. Every entry must carry a check date; unverified points go in
"warn" — never present an official claim as hands-on tested.
"""
import html
import json
import os
import subprocess
import sys
from email.utils import format_datetime
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, "dist")
DATA = json.load(open(os.path.join(HERE, "data.json"), encoding="utf-8"))
BASE = DATA["site"]["base"]
SITE = DATA["site"]["name"]
SITE_DESC = DATA["site"]["description"]
DATA_EN = json.load(open(os.path.join(HERE, "data-en.json"), encoding="utf-8"))
SITE_EN = DATA_EN["site"]["name"]
SITE_DESC_EN = DATA_EN["site"]["description"]
EN_AUTHOR = "LaoE, the Fact-Checker"
# Cloudflare Web Analytics (free, no cookies). Auto-injection does not apply to
# Worker-served HTML (verified 2026-12-24: RUM on + auto_install true, yet no
# beacon in live pages), so build() injects the official snippet into every
# HTML page. Token is the public site token from the RUM site_info record.
CF_BEACON = ("<!-- Cloudflare Web Analytics -->"
             '<script type="module" src="https://static.cloudflareinsights.com/beacon.min.js" '
             "data-cf-beacon='{\"token\": \"2954543cbd174aa9bc771e16b3adf484\"}'></script>"
             "<!-- End Cloudflare Web Analytics -->")
# Chinese path -> English path, only for pages that have an English version.
EN_PAIRS = {"/": "/en", "/factcheck": "/en/factcheck",
            "/tools/gemini-api-free": "/en/tools/gemini-api-free",
            "/tools/keenable-free": "/en/tools/keenable-free",
            "/about": "/en/about", "/privacy": "/en/privacy"}
ZH_PAIRS = {v: k for k, v in EN_PAIRS.items()}

def switch_for(path):
    """Language-switch target: counterpart page if it exists, else other home."""
    if path in EN_PAIRS:
        return EN_PAIRS[path], "EN"
    if path in ZH_PAIRS:
        return ZH_PAIRS[path], "中文"
    if path.startswith("/en"):
        return "/", "中文"
    return "/en", "EN"


def topbar(path):
    href, label = switch_for(path)
    if path.startswith("/en"):
        return f"""<div class="topbar">
<a class="brand" href="/en">AITVANHF<i>.</i>CV</a>
<nav>
<a href="/en">Home</a>
<a href="/en/factcheck">Fact-Checking Tool</a>
<a href="/css-transitions">CSS Transition Generator (Chinese)</a>
<a href="/en/about">About</a>
<a href="/rss.xml">RSS</a>
<a href="{href}">{label}</a>
</nav>
</div>"""
    return f"""<div class="topbar">
<a class="brand" href="/">AITVANHF<i>.</i>CV</a>
<nav>
<a href="/">首页</a>
<a href="/factcheck">事实核查工具</a>
<a href="/css-transitions">CSS 过渡生成器</a>
<a href="/about">关于</a>
<a href="/rss.xml">RSS</a>
<a href="{href}">{label}</a>
</nav>
</div>"""


def footer(path):
    href, label = switch_for(path)
    if path.startswith("/en"):
        return f"""<footer>
<p>Content prepared with AI assistance; factual claims are checked against sources one by one. Prices and policies are as of the check date — try at small scale before installing. Spotted something outdated or wrong? Corrections welcome.</p>
<p>© 2026 aitvanhf.cv · Hosted on Cloudflare Workers (free plan) · <a href="/en/factcheck">Fact-Checking Tool (Beta)</a> · <a href="/en/about">About</a> · <a href="/en/privacy">Privacy Policy</a> · <a href="/rss.xml">RSS</a> · <a href="/sitemap.xml">Sitemap</a> · <a href="{href}">{label}</a></p>
</footer>"""
    return f"""<footer>
<p>内容由 AI 参与整理，事实部分逐条对过来源。价格与政策以核查日期为准，装之前先小范围试。发现信息过期或有误，欢迎指正。</p>
<p>© 2026 <a href="/">aitvanhf.cv 工具核查 羊毛雷达</a> · 托管于 Cloudflare Worker（免费版） · <a href="/factcheck">事实核查工具（内测）</a> · <a href="/about">关于本站</a> · <a href="/privacy">隐私政策</a> · <a href="/rss.xml">RSS</a> · <a href="/sitemap.xml">Sitemap</a> · <a href="{href}">{label}</a></p>
</footer>"""


def esc(s):
    return html.escape(str(s), quote=True)


def head(title, desc, path, jsonld):
    url = BASE + path
    en = path.startswith("/en")
    lang = "en" if en else "zh-CN"
    site = SITE_EN if en else SITE
    hreflang = ""
    if path in EN_PAIRS or path in ZH_PAIRS:
        zh = path if path in EN_PAIRS else ZH_PAIRS[path]
        enp = EN_PAIRS[zh]
        hreflang = (f'<link rel="alternate" hreflang="zh-CN" href="{BASE}{zh}">\n'
                    f'<link rel="alternate" hreflang="en" href="{BASE}{enp}">\n'
                    f'<link rel="alternate" hreflang="x-default" href="{BASE}{zh}">\n')
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
{hreflang}<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(site)}">
<meta property="og:locale" content="{'en_US' if en else 'zh_CN'}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{BASE}/og.svg">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{BASE}/og.svg">
<link rel="alternate" type="application/rss+xml" title="{esc(site)}" href="{BASE}/rss.xml">
<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>
<link rel="stylesheet" href="/style.css">
</head>
<body>
<div class="wrap">
{topbar(path)}"""


def card(it, kind):
    path = f"/{'tools' if kind == 'tool' else 'deals'}/{it['slug']}"
    if kind == "tool":
        tags = f'<span class="tag free">{esc(it["free"])}</span><span class="tag warn">⚠ {esc(it["warn"])}</span>'
        pain = f'<p class="meta">解决：<b>{esc(it["pain"])}</b></p>' if it.get("pain") else ""
    else:
        tags = f'<span class="tag deal">{esc(it["cond"])}</span><span class="tag warn">⚠ {esc(it["warn"])}</span>'
        pain = ""
    text = esc((it["name"] + it["desc"] + it.get("pain", "")).lower())
    return f"""<article class="card" data-kind="{kind}" data-text="{text}">
<h3><a href="{path}">{esc(it['name'])}</a></h3>{pain}<p>{esc(it['desc'])}</p>{tags}
<p class="meta">核查日期 {esc(it['date'])} · <a href="{path}">查看核查详情 →</a></p></article>"""


def homepage():
    tools = "\n".join(card(t, "tool") for t in DATA["tools"])
    deals = "\n".join(card(d, "deal") for d in DATA["deals"])
    latest = max(i["date"] for i in DATA["tools"] + DATA["deals"])
    home_title = "工具核查 羊毛雷达｜aitvanhf.cv"
    home_desc = "工具核查 羊毛雷达（aitvanhf.cv）：逐个核查国外免费工具的免费范围、要不要绑卡、中文支持与国内可用性，并汇总每日免费资源与限时福利。没核实到的，明确标出来。"
    jsonld = {"@context": "https://schema.org", "@type": "WebSite", "name": SITE,
              "alternateName": "工具核查 羊毛雷达",
              "url": BASE + "/", "description": home_desc, "inLanguage": "zh-CN"}
    return head(home_title, home_desc, "/", jsonld) + f"""
<header>
<p class="eyebrow">aitvanhf.cv — Tool checks — Deals radar — No sign-up</p>
<h1>工具核查<span class="dot">+</span>羊毛雷达</h1>
<p class="sub">aitvanhf.cv —— 一个普通人用 AI 核查信息差。</p>
<p class="rule"><b>什么是工具核查：</b>把国外免费工具逐个查清楚——免费范围、要不要绑卡、中文支持和国内可用性，查到哪写到哪。<b>什么是羊毛雷达：</b>每日巡逻免费资源与限时福利，领取条件和截止时间逐条标注，过期就下线。</p>
<p class="rule">本站规矩：没核实到的明确标注，绝不把「官方声称」写成「实测」。价格与政策以核查日期为准，装之前先小范围试。</p>
</header>
<div class="toolbar">
<div class="seg">
<button class="on" data-f="all">全部</button>
<button data-f="tool">工具核查</button>
<button data-f="deal">羊毛福利</button>
</div>
<input type="search" id="q" placeholder="搜索工具或福利，比如：PDF、会议、免费域名…">
</div>
<a class="feature" href="/css-transitions">
<p class="kicker">Free tool</p>
<h3>CSS 过渡动画生成器</h3>
<p>入场、悬停、展开切换等 24 种常用过渡，实时预览，调时长/缓动/延迟，一键复制 CSS。纯前端，免登录。<span class="go">免费使用 →</span></p>
</a>
<a class="feature" href="/factcheck">
<p class="kicker">Beta</p>
<h3>事实核查工具（内测）</h3>
<p>AI 写稿发布前，先把数字和引用查一遍。粘贴稿子，自动标出数字、日期、引用等可核查断言，逐条给风险等级。演示版在浏览器里跑，文本不上传。<span class="go">免费试用 →</span></p>
</a>
<h2>工具核查 <small>最近核查 {latest}</small></h2>
<div class="grid" id="tools">
{tools}
</div>
<h2>羊毛福利 <small>每日巡逻更新 · 领取条件与截止时间逐条标注</small></h2>
<div class="grid" id="deals">
{deals}
</div>
{footer("/")}
</div>
<script>
let filter="all";
document.querySelectorAll(".seg button").forEach(b=>b.onclick=()=>{{
  document.querySelectorAll(".seg button").forEach(x=>x.classList.remove("on"));
  b.classList.add("on");filter=b.dataset.f;apply();
}});
document.getElementById("q").oninput=apply;
function apply(){{
  const q=document.getElementById("q").value.trim().toLowerCase();
  document.querySelectorAll(".card").forEach(c=>{{
    const okF=filter==="all"||c.dataset.kind===filter;
    const okQ=!q||c.dataset.text.includes(q);
    c.classList.toggle("hidden",!(okF&&okQ));
  }});
}}
</script>
</body>
</html>"""


def detail(it, kind):
    section = "tools" if kind == "tool" else "deals"
    label = "工具核查" if kind == "tool" else "羊毛福利"
    path = f"/{section}/{it['slug']}"
    title = it["seo_title"]
    desc = f"{it['desc']} 免费/条件：{it.get('free') or it.get('cond')}。未核实项：{it['warn']}。核查日期 {it['date']}。"
    free_label = "免费范围" if kind == "tool" else "领取条件"
    free_val = it.get("free") or it.get("cond")
    pain = f'<p class="meta">解决的麻烦：<b>{esc(it["pain"])}</b></p>' if it.get("pain") else ""
    source = (f'<p><a href="{esc(it["url"])}" target="_blank" rel="noopener">核查来源 / 官方入口 →</a></p>'
              if it.get("url") else "")
    same = [(x, section) for x in (DATA["tools"] if kind == "tool" else DATA["deals"]) if x["slug"] != it["slug"]]
    other_section = "deals" if kind == "tool" else "tools"
    cross = [(x, other_section) for x in (DATA["deals"] if kind == "tool" else DATA["tools"])]
    related = "\n".join(
        f'<li><a href="/{sec}/{o["slug"]}">{esc(o["seo_title"])}</a></li>'
        for o, sec in (same[:3] + cross[:2]))
    long = it.get("long")
    if long:
        faq = [{"@type": "Question", "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in long["faq"]]
    else:
        faq = [
            {"@type": "Question", "name": f"{it['name']} 免费吗？要绑卡吗？",
             "acceptedAnswer": {"@type": "Answer", "text": f"核查结论（{it['date']}）：{free_val}。{it['desc']}"}},
            {"@type": "Question", "name": f"{it['name']} 有什么没核实到的？",
             "acceptedAnswer": {"@type": "Answer", "text": f"未核实项：{it['warn']}。本站不把官方声称写成实测，装之前先小范围试。"}},
        ]
    author = it.get("author")
    article = {"@type": "Article", "headline": title, "description": desc,
               "datePublished": it["date"], "dateModified": it.get("updated", it["date"]),
               "inLanguage": "zh-CN", "mainEntityOfPage": BASE + path,
               "publisher": {"@type": "Organization", "name": SITE, "url": BASE + "/"}}
    if author:
        article["author"] = {"@type": "Person", "name": author}
    jsonld = {"@context": "https://schema.org", "@graph": [
        article,
        {"@type": "FAQPage", "mainEntity": faq},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "首页", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": label, "item": BASE + "/"},
            {"@type": "ListItem", "position": 3, "name": it["name"], "item": BASE + path}]},
    ]}
    long_html = ""
    if long:
        def bullets(items):
            return "".join(f"<p>· {esc(x)}</p>" for x in items)
        steps = "".join(f"<p><b>{i}.</b> {esc(x)}</p>" for i, x in enumerate(long["steps"], 1))
        faq_html = "".join(f"<p><b>{esc(q)}</b><br>{esc(a)}</p>" for q, a in long["faq"])
        byline = (f"核查人：{esc(author)} · " if author else "") + \
                 f"核查日期 {esc(it.get('updated', it['date']))}"
        long_html = f"""
<h2>结论</h2>
<div class="box"><p>{esc(long['conclusion'])}</p><p class="meta">{byline} · 价格与政策以核查日期为准，装之前先小范围试。</p></div>
<h2>领取 / 使用步骤</h2>
<div class="box">{steps}</div>
<h2>核查 / 实测情况</h2>
<div class="box">{bullets(long['tested'])}</div>
<h2>额度 / 限制明细</h2>
<div class="box">{bullets(long['limits'])}</div>
<h2>同类对比</h2>
<div class="box">{bullets(long['compare'])}</div>
<h2>未核实项</h2>
<div class="box">{bullets(long['unverified'])}<p class="meta">以上没核实到的明确标注，不把官方声称写成实测；有新实测结果会更新本页并记入更新日志。</p></div>
<h2>常见问题</h2>
<div class="box">{faq_html}</div>
<h2>更新日志</h2>
<div class="box">{bullets(long['changelog'])}</div>"""
    return head(title, desc, path, jsonld) + f"""
<p class="crumb"><a href="/">aitvanhf.cv</a> / {label}</p>
<main class="detail">
<h1>{esc(title)}</h1>
{pain}
<p>{esc(it['desc'])}</p>
<div class="box">
<p><b>{free_label}：</b>{esc(free_val)}</p>
<p><b>未核实项：</b>⚠ {esc(it['warn'])}</p>
<p class="meta">{(f"核查人：{esc(author)} · " if author else "")}核查日期 {esc(it.get('updated', it['date']))} · 价格与政策以核查日期为准，装之前先小范围试。</p>
{source}
</div>
{long_html}
<div class="box">
<p><b>这篇是怎么核查的：</b>免费范围、价格和未核实项逐条对过来源，没核实到的直接标注。如果你也写稿、怕数字和引用出错，发布前可以用本站的<a href="/factcheck">事实核查工具（内测）</a>把稿子里的数字、日期、引用抽成待核查清单——演示版免费，文本只在浏览器里处理、不上传。</p>
</div>
<h2>相关核查</h2>
<ul>
{related}
</ul>
<p><a href="/">← 回工具核查 羊毛雷达首页看全部工具与福利</a></p>
</main>
{footer(path)}
</div>
</body>
</html>"""


def about():
    title = "关于本站｜aitvanhf · 工具核查 + 羊毛雷达"
    desc = "aitvanhf.cv 是工具核查 + 羊毛雷达：逐个核查国外免费工具的免费范围、要不要绑卡、中文支持与国内可用性，并汇总每日免费资源与限时福利。没核实到的，明确标出来。"
    jsonld = {"@context": "https://schema.org", "@graph": [
        {"@type": "AboutPage", "name": title, "description": desc,
         "url": BASE + "/about", "inLanguage": "zh-CN",
         "publisher": {"@type": "Organization", "name": SITE, "url": BASE + "/",
                       "email": "hi@aitvanhf.cv"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "首页", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": "关于本站", "item": BASE + "/about"}]},
    ]}
    return head(title, desc, "/about", jsonld) + f"""
<p class="crumb"><a href="/">aitvanhf.cv</a> / 关于本站</p>
<main class="detail">
<h1>关于本站</h1>
<p class="sub">工具核查 + 羊毛雷达 —— 一个普通人用 AI 核查信息差。</p>
<p>网上每天都有人转发「免费神器」「限时福利」，但免费到什么程度、要不要绑卡、国内能不能用、中文支持如何，转发的人大多没查过。aitvanhf.cv 做的就是这一步核查：把每个工具、每条福利逐个查清楚再写出来，没核实到的明确标注，不把「官方声称」写成「实测」。</p>
<h2>核查方法</h2>
<div class="box">
<p><b>查官方来源：</b>免费范围、价格、领取条件先对官方定价页、帮助文档或公告，不以二手转发为准。</p>
<p><b>能实测的实测：</b>注册流程、要不要绑卡、免费额度等能亲自走一遍的，走一遍再写；走不了的，写明是官方声称、未实测。</p>
<p><b>标注核查日期：</b>每条内容都带核查日期。价格与政策以核查日期为准，之后可能变化，装之前先小范围试。</p>
<p><b>不确定标 warn：</b>没核实到的部分直接写进「未核实项」，不猜、不补、不把推测写成结论。</p>
</div>
<h2>更新机制</h2>
<p>本站每日巡检免费资源与限时福利，核实后再更新到站上；过期福利删除或标注已结束。工具核查随核查进度陆续追加，每条都带核查日期，可在<a href="/">首页</a>按关键词搜索，也可订阅 <a href="/rss.xml">RSS</a> 跟进更新。</p>
<h2>站内工具</h2>
<p><a href="/factcheck">事实核查工具（内测）</a>：AI 写稿发布前，把稿子里的数字、日期、引用抽成待核查清单，演示版在浏览器里跑、文本不上传。</p>
<p><a href="/css-transitions">CSS 过渡动画生成器</a>：常用过渡效果实时预览，调参数一键复制 CSS，纯前端免登录。</p>
<h2>联系方式</h2>
<p>发现信息过期或有误、想推荐值得核查的工具，欢迎邮件指正：<a href="mailto:hi@aitvanhf.cv">hi@aitvanhf.cv</a></p>
<p><a href="/">← 回工具核查 羊毛雷达首页看全部工具与福利</a></p>
</main>
{footer("/about")}
</div>
</body>
</html>"""


def privacy():
    title = "隐私政策｜aitvanhf · 工具核查 + 羊毛雷达"
    desc = "aitvanhf.cv 隐私政策：本站无注册登录系统，站内演示与生成器纯前端运行、输入文本不上传；已启用 Cloudflare Web Analytics 做无 Cookie 的聚合访问统计；托管于 Cloudflare；目前未投放广告，如未来启用 Google AdSense，Google 及第三方供应商会使用 Cookie 投放广告，可通过 Google 广告设置停用个性化广告。"
    jsonld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": title, "description": desc,
         "url": BASE + "/privacy", "inLanguage": "zh-CN",
         "author": {"@type": "Person", "name": "核查员老E"},
         "dateModified": "2026-12-24",
         "publisher": {"@type": "Organization", "name": SITE, "url": BASE + "/",
                       "email": "hi@aitvanhf.cv"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "首页", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": "隐私政策", "item": BASE + "/privacy"}]},
    ]}
    return head(title, desc, "/privacy", jsonld) + f"""
<p class="crumb"><a href="/">aitvanhf.cv</a> / 隐私政策</p>
<main class="detail">
<h1>隐私政策</h1>
<p class="meta">运营者：核查员老E · 生效 / 更新日期：2026-12-24 · 联系邮箱：<a href="mailto:hi@aitvanhf.cv">hi@aitvanhf.cv</a></p>
<p>本页说明 aitvanhf.cv（下称「本站」）如何处理访问者的信息。本站是工具核查 + 羊毛雷达内容站，规模很小，原则是能不收集就不收集；下面写的是本站现状，不写没有的功能。</p>
<h2>本站不收集什么</h2>
<div class="box">
<p><b>无账号系统：</b>本站没有注册、登录功能，不收集用户名、密码等账号信息，也没有支付、订阅功能。</p>
<p><b>站内工具纯前端运行：</b><a href="/factcheck">事实核查工具</a>的断言抽取演示和 <a href="/css-transitions">CSS 过渡生成器</a>都在你的浏览器里运行，你输入、粘贴的文本和参数不会上传到服务器，本站也无从看到。</p>
<p><b>访问统计（Cloudflare Web Analytics）：</b>本站自 2026-12-24 起启用 Cloudflare Web Analytics 统计页面浏览等聚合访问数据，用于判断哪些内容有人看、站内工具是否值得继续做。按 Cloudflare 官方说明，该服务不使用 Cookie 或 localStorage、不做跨站追踪、不对访客做指纹识别；本站看到的是页面浏览量、来源、国家/地区、浏览器与设备类型等聚合数字，不含你在站内工具里输入的文本。除此之外，本站不加载广告或第三方追踪脚本，也不主动设置 Cookie。</p>
</div>
<h2>你主动提供的信息</h2>
<p>只有当你主动发邮件到 <a href="mailto:hi@aitvanhf.cv">hi@aitvanhf.cv</a>（例如申请事实核查工具内测、指正内容错误）时，本站才会收到你的邮箱地址和邮件内容。这些信息仅用于回复你的邮件、处理内测申请，不会出售或用于其他用途。</p>
<h2>托管与技术日志</h2>
<p>本站托管于 Cloudflare（Worker）。Cloudflare 作为基础设施服务商，为交付页面、缓存与安全防护，可能处理你的 IP 地址、访问时间、浏览器类型等技术信息并保留访问日志。这部分处理由 Cloudflare 按其自身的隐私政策进行，本站不另行导出或利用这些日志做用户画像。</p>
<h2>Cookie 与广告</h2>
<div class="box">
<p><b>现状：本站目前尚未投放任何广告</b>，页面中没有广告代码。</p>
<p><b>未来如启用广告：</b>如本站未来启用 Google AdSense 等第三方广告服务，Google 及第三方供应商会使用 Cookie（包括 DoubleClick Cookie），根据你访问本站及互联网上其他网站的情况投放广告。</p>
<p><b>如何停用：</b>你可以通过 <a href="https://adssettings.google.com" target="_blank" rel="noopener">Google 广告设置（adssettings.google.com）</a>停用个性化广告，也可以通过 <a href="https://www.aboutads.info" target="_blank" rel="noopener">aboutads.info</a> 停用部分第三方供应商的 Cookie。届时本页会同步更新说明。</p>
</div>
<h2>第三方链接</h2>
<p>本站工具核查与羊毛福利页面包含指向第三方网站的链接（例如被核查工具的官方入口）。你点击离开本站后，对方网站如何收集和使用信息由其自身的隐私政策负责，本站无法控制，建议在注册或付费前先查看对方的政策。</p>
<h2>你的权利</h2>
<p>如需查询、更正或删除你通过邮件提供给本站的信息，发邮件到 <a href="mailto:hi@aitvanhf.cv">hi@aitvanhf.cv</a> 即可，本站会在合理时间内处理并回复。</p>
<h2>政策变更</h2>
<p>本站功能或第三方服务发生变化时（例如启用广告），会更新本页内容并修改页首的更新日期；重大变化会在站内说明。</p>
<p><a href="/">← 回工具核查 羊毛雷达首页看全部工具与福利</a></p>
</main>
{footer("/privacy")}
</div>
</body>
</html>"""


def card_en(it, kind):
    c = DATA_EN["cards"][it["slug"]]
    en_path = EN_PAIRS.get(f"/{'tools' if kind == 'tool' else 'deals'}/{it['slug']}")
    path = en_path or f"/{'tools' if kind == 'tool' else 'deals'}/{it['slug']}"
    suffix = "" if en_path else " (Chinese)"
    if kind == "tool":
        tags = f'<span class="tag free">{esc(c["free"])}</span><span class="tag warn">⚠ {esc(c["warn"])}</span>'
        pain = f'<p class="meta">Solves: <b>{esc(c["pain"])}</b></p>' if c.get("pain") else ""
    else:
        tags = f'<span class="tag deal">{esc(c["cond"])}</span><span class="tag warn">⚠ {esc(c["warn"])}</span>'
        pain = ""
    text = esc((c["name"] + c["desc"] + c.get("pain", "")).lower())
    return f"""<article class="card" data-kind="{kind}" data-text="{text}">
<h3><a href="{path}">{esc(c['name'])}{suffix}</a></h3>{pain}<p>{esc(c['desc'])}</p>{tags}
<p class="meta">Checked {esc(it['date'])} · <a href="{path}">Read the check{suffix} →</a></p></article>"""


def homepage_en():
    tools = "\n".join(card_en(t, "tool") for t in DATA["tools"])
    deals = "\n".join(card_en(d, "deal") for d in DATA["deals"])
    latest = max(i["date"] for i in DATA["tools"] + DATA["deals"])
    title = "aitvanhf.cv — Free Tool Checks: What's Really Free, No Card Required?"
    jsonld = {"@context": "https://schema.org", "@type": "WebSite", "name": SITE_EN,
              "url": BASE + "/en", "description": SITE_DESC_EN, "inLanguage": "en"}
    return head(title, SITE_DESC_EN, "/en", jsonld) + f"""
<header>
<p class="eyebrow">Tool checks — Deals radar — No sign-up</p>
<h1>aitvanhf<span class="dot">.</span>cv</h1>
<p class="sub">Tool checks + deals radar — one ordinary person using AI to fact-check information gaps.</p>
<p class="rule">House rules: every tool is checked one by one for what's actually free, whether a card is required, Chinese-language support and availability in China. Anything we couldn't verify is labeled as unverified — we never present a vendor's claim as hands-on tested. Prices and policies are as of the check date; try at small scale before installing.</p>
</header>
<div class="toolbar">
<div class="seg">
<button class="on" data-f="all">All</button>
<button data-f="tool">Tool checks</button>
<button data-f="deal">Deals</button>
</div>
<input type="search" id="q" placeholder="Search tools or deals, e.g. PDF, meetings, free domain…">
</div>
<a class="feature" href="/css-transitions">
<p class="kicker">Free tool</p>
<h3>CSS Transition Generator (Chinese)</h3>
<p>24 common transitions — entrances, hovers, expand/collapse and more — with live preview; adjust duration, easing and delay, copy the CSS in one click. Runs entirely in your browser, no sign-up.<span class="go">Use it free →</span></p>
</a>
<a class="feature" href="/en/factcheck">
<p class="kicker">Beta</p>
<h3>Fact-Checking Tool (Beta)</h3>
<p>Before publishing an AI-written draft, check its numbers and citations. Paste the draft and it extracts numbers, dates and citations into a per-claim checklist with risk ratings. The demo runs in your browser; your text is never uploaded.<span class="go">Try it free →</span></p>
</a>
<h2>Tool checks <small>Latest check {latest}</small></h2>
<div class="grid" id="tools">
{tools}
</div>
<h2>Deals <small>Daily patrol · Conditions and deadlines labeled per item</small></h2>
<div class="grid" id="deals">
{deals}
</div>
<p class="meta">English pages are a pilot: the two checks above with English write-ups link to English pages; items marked (Chinese) link to the Chinese originals.</p>
{footer("/en")}
</div>
<script>
let filter="all";
document.querySelectorAll(".seg button").forEach(b=>b.onclick=()=>{{
  document.querySelectorAll(".seg button").forEach(x=>x.classList.remove("on"));
  b.classList.add("on");filter=b.dataset.f;apply();
}});
document.getElementById("q").oninput=apply;
function apply(){{
  const q=document.getElementById("q").value.trim().toLowerCase();
  document.querySelectorAll(".card").forEach(c=>{{
    const okF=filter==="all"||c.dataset.kind===filter;
    const okQ=!q||c.dataset.text.includes(q);
    c.classList.toggle("hidden",!(okF&&okQ));
  }});
}}
</script>
</body>
</html>"""


def detail_en(it):
    slug = it["slug"]
    c = DATA_EN["cards"][slug]
    en = DATA_EN["tools"][slug]
    long = en["long"]
    path = f"/en/tools/{slug}"
    title = en["seo_title"]
    desc = f"{c['desc']} Free tier: {c['free']}. Unverified: {c['warn']}. Checked {it.get('updated', it['date'])} by {EN_AUTHOR}."
    pain = f'<p class="meta">The problem it solves: <b>{esc(c["pain"])}</b></p>' if c.get("pain") else ""
    source = (f'<p><a href="{esc(it["url"])}" target="_blank" rel="noopener">Check source / official site →</a></p>'
              if it.get("url") else "")
    others = [x for x in DATA["tools"] if x["slug"] != slug]
    related = "\n".join(
        f'<li><a href="{EN_PAIRS.get("/tools/" + o["slug"], "/tools/" + o["slug"])}">'
        f'{esc(DATA_EN["tools"][o["slug"]]["seo_title"]) if o["slug"] in DATA_EN["tools"] else esc(DATA_EN["cards"][o["slug"]]["name"]) + " (Chinese)"}</a></li>'
        for o in others[:3])
    faq = [{"@type": "Question", "name": q,
            "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in long["faq"]]
    article = {"@type": "Article", "headline": title, "description": desc,
               "datePublished": it["date"], "dateModified": it.get("updated", it["date"]),
               "inLanguage": "en", "mainEntityOfPage": BASE + path,
               "author": {"@type": "Person", "name": EN_AUTHOR},
               "publisher": {"@type": "Organization", "name": SITE_EN, "url": BASE + "/en"}}
    jsonld = {"@context": "https://schema.org", "@graph": [
        article,
        {"@type": "FAQPage", "mainEntity": faq},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/en"},
            {"@type": "ListItem", "position": 2, "name": "Tool checks", "item": BASE + "/en"},
            {"@type": "ListItem", "position": 3, "name": c["name"], "item": BASE + path}]},
    ]}

    def bullets(items):
        return "".join(f"<p>· {esc(x)}</p>" for x in items)
    steps = "".join(f"<p><b>{i}.</b> {esc(x)}</p>" for i, x in enumerate(long["steps"], 1))
    faq_html = "".join(f"<p><b>{esc(q)}</b><br>{esc(a)}</p>" for q, a in long["faq"])
    byline = f"Checked by {EN_AUTHOR} · Check date {esc(it.get('updated', it['date']))}"
    long_html = f"""
<h2>Conclusion</h2>
<div class="box"><p>{esc(long['conclusion'])}</p><p class="meta">{byline} · Prices and policies are as of the check date — try at small scale before installing.</p></div>
<h2>How to claim / use it</h2>
<div class="box">{steps}</div>
<h2>What we checked / tested</h2>
<div class="box">{bullets(long['tested'])}</div>
<h2>Quota / limits in detail</h2>
<div class="box">{bullets(long['limits'])}</div>
<h2>How it compares</h2>
<div class="box">{bullets(long['compare'])}</div>
<h2>Unverified items</h2>
<div class="box">{bullets(long['unverified'])}<p class="meta">Anything we couldn't verify is labeled as unverified above — we never present a vendor's claim as hands-on tested. New test results will update this page and its changelog.</p></div>
<h2>FAQ</h2>
<div class="box">{faq_html}</div>
<h2>Changelog</h2>
<div class="box">{bullets(long['changelog'])}</div>"""
    return head(title, desc, path, jsonld) + f"""
<p class="crumb"><a href="/en">aitvanhf.cv</a> / Tool checks</p>
<main class="detail">
<h1>{esc(title)}</h1>
{pain}
<p>{esc(c['desc'])}</p>
<div class="box">
<p><b>Free tier:</b> {esc(c['free'])}</p>
<p><b>Unverified:</b> ⚠ {esc(c['warn'])}</p>
<p class="meta">{byline} · Prices and policies are as of the check date — try at small scale before installing.</p>
{source}
</div>
{long_html}
<div class="box">
<p><b>How this check was done:</b> the free tier, pricing and unverified items were each checked against sources, and anything unverified is labeled as such. If you write drafts and worry about wrong numbers and citations, run them through our <a href="/en/factcheck">Fact-Checking Tool (Beta)</a> before publishing — it extracts numbers, dates and citations into a verification checklist. The demo is free and your text is processed in your browser only, never uploaded.</p>
</div>
<h2>Related checks</h2>
<ul>
{related}
</ul>
<p><a href="/en">← Back to all tool checks and deals</a></p>
</main>
{footer(path)}
</div>
</body>
</html>"""


def about_en():
    title = "About aitvanhf.cv — How We Check Free Tools and Deals"
    desc = "aitvanhf.cv is a tool-check and deals-radar site: we check foreign free tools one by one — what's actually free, whether a card is required, Chinese-language support and availability in China — and round up daily freebies and limited-time deals. Anything unverified is labeled as such."
    jsonld = {"@context": "https://schema.org", "@graph": [
        {"@type": "AboutPage", "name": title, "description": desc,
         "url": BASE + "/en/about", "inLanguage": "en",
         "author": {"@type": "Person", "name": EN_AUTHOR},
         "dateModified": "2026-12-24",
         "publisher": {"@type": "Organization", "name": SITE_EN, "url": BASE + "/en",
                       "email": "hi@aitvanhf.cv"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/en"},
            {"@type": "ListItem", "position": 2, "name": "About", "item": BASE + "/en/about"}]},
    ]}
    return head(title, desc, "/en/about", jsonld) + f"""
<p class="crumb"><a href="/en">aitvanhf.cv</a> / About</p>
<main class="detail">
<h1>About this site</h1>
<p class="sub">Tool checks + deals radar — one ordinary person using AI to fact-check information gaps.</p>
<p class="meta">By {EN_AUTHOR} · Updated 2026-12-23</p>
<p>Every day someone reposts a "free must-have tool" or a "limited-time deal" — but how free is it really, does it need a card, does it work in China, how good is the Chinese support? Most reposters never checked. aitvanhf.cv does that checking step: every tool and every deal is verified before it's written up, anything unverified is labeled as unverified, and a vendor's claim is never presented as hands-on tested.</p>
<h2>How we check</h2>
<div class="box">
<p><b>Official sources first:</b> free tiers, pricing and claim conditions are checked against official pricing pages, help docs or announcements — never against second-hand reposts.</p>
<p><b>Hands-on where possible:</b> signup flows, card requirements and free quotas that we can walk through ourselves, we walk through before writing. What we can't test is written up as a vendor claim, untested.</p>
<p><b>Check dates on everything:</b> every item carries its check date. Prices and policies are as of that date and may change afterwards — try at small scale before installing.</p>
<p><b>Uncertainty gets a warning label:</b> anything unverified goes straight into the "Unverified items" section. No guessing, no filling gaps, no presenting speculation as conclusions.</p>
</div>
<h2>How updates work</h2>
<p>We patrol free resources and limited-time deals daily and update the site after verifying them; expired deals are removed or marked ended. Tool checks are added as checking progresses, each with its check date. Search by keyword on the <a href="/en">home page</a> or subscribe via <a href="/rss.xml">RSS</a>.</p>
<h2>Tools on this site</h2>
<p><a href="/en/factcheck">Fact-Checking Tool (Beta)</a>: before publishing an AI-written draft, extract its numbers, dates and citations into a verification checklist. The demo runs in your browser; your text is never uploaded.</p>
<p><a href="/css-transitions">CSS Transition Generator (Chinese)</a>: live-preview common transition effects, adjust parameters and copy the CSS in one click. Runs entirely in your browser, no sign-up.</p>
<h2>Contact</h2>
<p>Spotted something outdated or wrong, or know a tool worth checking? Email corrections to <a href="mailto:hi@aitvanhf.cv">hi@aitvanhf.cv</a>.</p>
<p><a href="/en">← Back to all tool checks and deals</a></p>
</main>
{footer("/en/about")}
</div>
</body>
</html>"""


def privacy_en():
    title = "Privacy Policy | aitvanhf.cv — Tool Checks + Deals Radar"
    desc = "aitvanhf.cv privacy policy: no accounts or sign-up, the on-site demo and generator run entirely in your browser and your input is never uploaded; Cloudflare Web Analytics provides cookie-free aggregate traffic statistics; hosted on Cloudflare; no ads are currently served — if Google AdSense is enabled in the future, Google and third-party vendors will use cookies to serve ads, and you can opt out of personalized ads in Google Ads Settings."
    jsonld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": title, "description": desc,
         "url": BASE + "/en/privacy", "inLanguage": "en",
         "author": {"@type": "Person", "name": EN_AUTHOR},
         "dateModified": "2026-12-24",
         "publisher": {"@type": "Organization", "name": SITE_EN, "url": BASE + "/en",
                       "email": "hi@aitvanhf.cv"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/en"},
            {"@type": "ListItem", "position": 2, "name": "Privacy Policy", "item": BASE + "/en/privacy"}]},
    ]}
    return head(title, desc, "/en/privacy", jsonld) + f"""
<p class="crumb"><a href="/en">aitvanhf.cv</a> / Privacy Policy</p>
<main class="detail">
<h1>Privacy Policy</h1>
<p class="meta">Operator: {EN_AUTHOR} · Effective / updated: 2026-12-24 · Contact: <a href="mailto:hi@aitvanhf.cv">hi@aitvanhf.cv</a></p>
<p>This page explains how aitvanhf.cv ("this site") handles visitor information. This is a small tool-check and deals-radar content site, and the principle is simple: don't collect what we don't need. What follows describes the site as it actually is — no features we don't have.</p>
<h2>What this site does not collect</h2>
<div class="box">
<p><b>No accounts:</b> this site has no registration or login, collects no usernames or passwords, and has no payment or subscription features.</p>
<p><b>On-site tools run in your browser:</b> the <a href="/en/factcheck">Fact-Checking Tool</a> claim-extraction demo and the <a href="/css-transitions">CSS Transition Generator (Chinese)</a> run entirely in your browser. Text and parameters you type or paste are never uploaded to a server, and we cannot see them.</p>
<p><b>Traffic statistics (Cloudflare Web Analytics):</b> since 2026-12-24 this site uses Cloudflare Web Analytics to count page views and similar aggregate traffic data, so we can tell which content people actually read and whether the on-site tools are worth continuing. According to Cloudflare, the service uses no cookies or localStorage, does no cross-site tracking and does not fingerprint visitors; what we see is aggregate numbers such as page views, referrers, country/region, browser and device type — never the text you type into the on-site tools. Beyond that, this site loads no advertising or third-party tracking scripts and sets no cookies of its own.</p>
</div>
<h2>Information you provide voluntarily</h2>
<p>Only when you email <a href="mailto:hi@aitvanhf.cv">hi@aitvanhf.cv</a> yourself (for example to apply for the fact-checking tool beta or to correct an error) do we receive your email address and the contents of your message. That information is used only to reply and to handle beta applications; it is never sold or used for anything else.</p>
<h2>Hosting and technical logs</h2>
<p>This site is hosted on Cloudflare (Workers). As the infrastructure provider, Cloudflare may process technical information such as your IP address, access times and browser type, and retain access logs, in order to deliver pages, cache content and provide security. That processing is governed by Cloudflare's own privacy policy; we do not export those logs or use them to profile users.</p>
<h2>Cookies and advertising</h2>
<div class="box">
<p><b>Current state: this site does not currently serve any advertising</b>, and its pages contain no ad code.</p>
<p><b>If advertising is enabled in the future:</b> if this site enables Google AdSense or similar third-party advertising in the future, Google and third-party vendors will use cookies (including the DoubleClick cookie) to serve ads based on your visits to this site and other sites on the internet.</p>
<p><b>How to opt out:</b> you can opt out of personalized advertising through <a href="https://adssettings.google.com" target="_blank" rel="noopener">Google Ads Settings (adssettings.google.com)</a>, and opt out of some third-party vendors' cookies through <a href="https://www.aboutads.info" target="_blank" rel="noopener">aboutads.info</a>. This page will be updated if that changes.</p>
</div>
<h2>Third-party links</h2>
<p>Tool-check and deal pages on this site link to third-party websites (for example, the official site of a tool we checked). Once you leave this site, how the destination collects and uses information is governed by its own privacy policy, which we cannot control. We recommend reading it before signing up or paying.</p>
<h2>Your rights</h2>
<p>To access, correct or delete information you provided to this site by email, write to <a href="mailto:hi@aitvanhf.cv">hi@aitvanhf.cv</a> and we will handle it and reply within a reasonable time.</p>
<h2>Changes to this policy</h2>
<p>When this site's features or third-party services change (for example, if advertising is enabled), this page will be updated and the date at the top changed; major changes will be noted on the site.</p>
<p><a href="/en">← Back to all tool checks and deals</a></p>
</main>
{footer("/en/privacy")}
</div>
</body>
</html>"""


def llms_txt():
    tools = "\n".join(f"- [{t['name']}]({BASE}/tools/{t['slug']}): {t['desc']}（核查日期 {t['date']}）" for t in DATA["tools"])
    deals = "\n".join(f"- [{d['name']}]({BASE}/deals/{d['slug']}): {d['desc']}（核查日期 {d['date']}）" for d in DATA["deals"])
    return f"""# aitvanhf.cv

> 工具核查 + 羊毛雷达：逐个核查国外免费工具的免费范围、要不要绑卡、中文支持与国内可用性，并汇总每日免费资源与限时福利。每条内容带核查日期，没核实到的明确标注，不把官方声称写成实测。

## 主要页面

- [首页]({BASE}/): 全部工具核查与羊毛福利，可按关键词搜索
- [关于本站]({BASE}/about): 定位、核查方法与更新机制
- [隐私政策]({BASE}/privacy): 无账号系统、站内工具纯前端运行、Cookie 与广告披露
- [事实核查工具（内测）]({BASE}/factcheck): AI 写稿发布前抽取数字、日期、引用生成待核查清单，演示版纯前端、文本不上传
- [CSS 过渡动画生成器]({BASE}/css-transitions): 常用过渡效果实时预览，调参数一键复制 CSS，纯前端免登录

## 工具核查

{tools}

## 羊毛福利

{deals}

## 联系

- 邮箱: hi@aitvanhf.cv

## English (pilot)

- [Home]({BASE}/en): All tool checks and deals in English (items without an English page link to the Chinese originals)
- [Fact-Checking Tool (Beta)]({BASE}/en/factcheck): Extract numbers, dates and citations from a Chinese draft into a verification checklist; demo runs in-browser, text never uploaded
- [Is the Gemini API Free? Do You Need a Credit Card?]({BASE}/en/tools/gemini-api-free): Free-tier check with test record and unverified items labeled
- [Is Keenable Really Free for 100,000 Requests a Month?]({BASE}/en/tools/keenable-free): Free-tier check with test record and unverified items labeled
- [About]({BASE}/en/about): Positioning, checking method and update process
- [Privacy Policy]({BASE}/en/privacy): No accounts, on-site tools run in-browser, cookie and advertising disclosure
"""


def not_found():
    jsonld = {"@context": "https://schema.org", "@type": "WebPage", "name": "404", "url": BASE + "/404"}
    return head("页面不存在｜" + SITE, "这个页面不存在，可能已下线或链接写错了。", "/404", jsonld) + f"""
<header><h1>404<span class="dot">.</span></h1>
<p class="sub">这个页面不存在，可能已下线或链接写错了。</p>
<p><a href="/">← 回首页</a></p></header>
{footer("/404")}
</div>
</body>
</html>"""


OG_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630">
<rect width="1200" height="630" fill="#fafafa"/>
<text x="80" y="260" font-family="sans-serif" font-size="92" font-weight="bold" fill="#141414">aitvanhf<tspan fill="#002fa7">.</tspan>cv</text>
<text x="80" y="360" font-family="sans-serif" font-size="44" fill="#5c5c5c">工具核查 + 羊毛雷达</text>
<text x="80" y="440" font-family="sans-serif" font-size="34" fill="#5c5c5c">逐个核查免费范围 · 未核实明确标注</text>
</svg>"""


def build():
    pages = {}  # path -> (content_type, body)
    pages["/"] = ("text/html; charset=utf-8", homepage())
    for t in DATA["tools"]:
        pages[f"/tools/{t['slug']}"] = ("text/html; charset=utf-8", detail(t, "tool"))
    for d in DATA["deals"]:
        pages[f"/deals/{d['slug']}"] = ("text/html; charset=utf-8", detail(d, "deal"))
    pages["/about"] = ("text/html; charset=utf-8", about())
    pages["/privacy"] = ("text/html; charset=utf-8", privacy())
    pages["/en"] = ("text/html; charset=utf-8", homepage_en())
    for t in DATA["tools"]:
        if t["slug"] in DATA_EN["tools"]:
            pages[f"/en/tools/{t['slug']}"] = ("text/html; charset=utf-8", detail_en(t))
    pages["/en/about"] = ("text/html; charset=utf-8", about_en())
    pages["/en/privacy"] = ("text/html; charset=utf-8", privacy_en())
    pages["/llms.txt"] = ("text/plain; charset=utf-8", llms_txt())
    pages["/404"] = ("text/html; charset=utf-8", not_found())
    with open(os.path.join(HERE, "factcheck.html"), encoding="utf-8") as f:
        pages["/factcheck"] = ("text/html; charset=utf-8", f.read())
    with open(os.path.join(HERE, "factcheck-en.html"), encoding="utf-8") as f:
        pages["/en/factcheck"] = ("text/html; charset=utf-8", f.read())
    with open(os.path.join(HERE, "css-transitions.html"), encoding="utf-8") as f:
        pages["/css-transitions"] = ("text/html; charset=utf-8", f.read())
    with open(os.path.join(HERE, "style.css"), encoding="utf-8") as f:
        pages["/style.css"] = ("text/css; charset=utf-8", f.read())
    pages["/og.svg"] = ("image/svg+xml", OG_SVG)
    pages["/robots.txt"] = ("text/plain; charset=utf-8",
                            f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")
    # IndexNow key file (public verification file, not a secret)
    pages["/d6f1b15ed6a94bcd373a357b85203afe.txt"] = (
        "text/plain; charset=utf-8", "d6f1b15ed6a94bcd373a357b85203afe")
    urls = ["/", "/about", "/privacy", "/factcheck", "/css-transitions"] + [f"/tools/{t['slug']}" for t in DATA["tools"]] + \
           [f"/deals/{d['slug']}" for d in DATA["deals"]] + \
           ["/en", "/en/factcheck", "/en/tools/gemini-api-free", "/en/tools/keenable-free", "/en/about", "/en/privacy"]
    dates = {"/": max(max(i["date"] for i in DATA["tools"] + DATA["deals"]), "2026-12-24"),
             "/about": "2026-12-23", "/privacy": "2026-12-24", "/factcheck": "2026-12-23", "/css-transitions": "2026-12-23",
             "/en": "2026-12-23", "/en/factcheck": "2026-12-23", "/en/tools/gemini-api-free": "2026-12-23",
             "/en/tools/keenable-free": "2026-12-23", "/en/about": "2026-12-23", "/en/privacy": "2026-12-24"}
    for i in DATA["tools"]:
        dates[f"/tools/{i['slug']}"] = i.get("updated", i["date"])
    for i in DATA["deals"]:
        dates[f"/deals/{i['slug']}"] = i.get("updated", i["date"])
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for u in urls:
        alts = ""
        if u in EN_PAIRS or u in ZH_PAIRS:
            zh = u if u in EN_PAIRS else ZH_PAIRS[u]
            enp = EN_PAIRS[zh]
            alts = (f'<xhtml:link rel="alternate" hreflang="zh-CN" href="{BASE}{zh}"/>'
                    f'<xhtml:link rel="alternate" hreflang="en" href="{BASE}{enp}"/>'
                    f'<xhtml:link rel="alternate" hreflang="x-default" href="{BASE}{zh}"/>')
        sitemap.append(f"<url><loc>{BASE}{u}</loc><lastmod>{dates[u]}</lastmod>{alts}</url>")
    sitemap.append("</urlset>")
    pages["/sitemap.xml"] = ("application/xml; charset=utf-8", "\n".join(sitemap))

    items = []
    all_items = [(t, "tools") for t in DATA["tools"]] + [(d, "deals") for d in DATA["deals"]]
    for it, section in sorted(all_items, key=lambda x: x[0]["date"], reverse=True):
        link = f"{BASE}/{section}/{it['slug']}"
        pub = format_datetime(datetime.fromisoformat(it["date"]).replace(tzinfo=timezone.utc))
        items.append(f"""<item><title>{esc(it['seo_title'])}</title><link>{link}</link>
<guid isPermaLink="true">{link}</guid><pubDate>{pub}</pubDate>
<description>{esc(it['desc'])} 未核实项：{esc(it['warn'])}</description></item>""")
    rss = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>{esc(SITE)}</title><link>{BASE}/</link>
<description>{esc(SITE_DESC)}</description><language>zh-CN</language>
{chr(10).join(items)}
</channel></rss>"""
    pages["/rss.xml"] = ("application/rss+xml; charset=utf-8", rss)

    # Inject Cloudflare Web Analytics beacon into every HTML page.
    for path, (ctype, body) in list(pages.items()):
        if ctype.startswith("text/html") and "cloudflareinsights" not in body:
            pages[path] = (ctype, body.replace("</body>", CF_BEACON + "\n</body>", 1))

    # Write dist/ for inspection / static hosting fallback.
    os.makedirs(DIST, exist_ok=True)
    for path, (ctype, body) in pages.items():
        if path == "/":
            rel = "index.html"
        elif path.endswith((".txt", ".xml", ".svg", ".css")):
            rel = path.lstrip("/")
        else:
            rel = path.lstrip("/") + "/index.html"
        dest = os.path.join(DIST, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(body)

    worker = """// Generated by build.py from data.json — do not edit by hand.
const PAGES = %s;
export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (url.hostname === "www.aitvanhf.cv") {
      url.hostname = "aitvanhf.cv";
      return Response.redirect(url.toString(), 301);
    }
    let path = url.pathname;
    if (path.length > 1 && path.endsWith("/")) {
      url.pathname = path.slice(0, -1);
      return Response.redirect(url.toString(), 301);
    }
    const cache = caches.default;
    const cacheKey = new Request(url.toString(), { method: "GET" });
    if (request.method === "GET") {
      const hit = await cache.match(cacheKey);
      if (hit) return hit;
    }
    const page = PAGES[path];
    if (!page) {
      const nf = PAGES["/404"];
      return new Response(request.method === "HEAD" ? null : nf[1], {
        status: 404,
        headers: { "content-type": nf[0], "cache-control": "public, max-age=300" },
      });
    }
    const isHtml = page[0].startsWith("text/html");
    const res = new Response(request.method === "HEAD" ? null : page[1], {
      headers: {
        "content-type": page[0],
        "cache-control": isHtml
          ? "public, max-age=300, s-maxage=3600, stale-while-revalidate=86400"
          : "public, max-age=3600, s-maxage=86400, stale-while-revalidate=86400",
        "x-content-type-options": "nosniff",
      },
    });
    if (request.method === "GET" && ctx) ctx.waitUntil(cache.put(cacheKey, res.clone()));
    return res;
  },
};
""" % json.dumps({p: [c, b] for p, (c, b) in pages.items()}, ensure_ascii=False)
    with open(os.path.join(HERE, "worker.js"), "w", encoding="utf-8") as f:
        f.write(worker)
    print(f"built {len(pages)} routes, worker.js {len(worker)} bytes")
    return worker


def deploy(worker):
    import base64
    import gzip
    packed = base64.b64encode(gzip.compress(worker.encode("utf-8"))).decode()
    code = """async () => {
  const packed = %s;
  const bytes = Uint8Array.from(atob(packed), c => c.charCodeAt(0));
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
  const workerCode = await new Response(stream).text();
  const metadata = { main_module: "worker.js", compatibility_date: "2026-12-01" };
  const form = new FormData();
  form.append("metadata", new Blob([JSON.stringify(metadata)], { type: "application/json" }));
  form.append("worker.js", new Blob([workerCode], { type: "application/javascript+module" }), "worker.js");
  const res = await cloudflare.request({ method: "PUT", path: `/accounts/${accountId}/workers/scripts/aitvanhf-site`, body: form });
  return { success: res.success, id: res.result && res.result.id, modified_on: res.result && res.result.modified_on, errors: res.errors };
}""" % json.dumps(packed)
    arg = json.dumps({"code": code})
    out = subprocess.run(["/opt/hatch/bin/cloudflare", "execute", "--arguments-json", arg],
                         capture_output=True, text=True, timeout=180)
    print(out.stdout)
    if out.returncode != 0:
        print(out.stderr, file=sys.stderr)
        sys.exit(out.returncode)


if __name__ == "__main__":
    w = build()
    if "--deploy" in sys.argv:
        deploy(w)
