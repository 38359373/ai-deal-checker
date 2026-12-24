#!/usr/bin/env python3
"""AI Deal Checker — 核查 AI 工具/云服务「羊毛」帖子的真假。

给一条 X 帖子链接（或一段文本），工具会：
1. 抓取帖子原文（FxTwitter 公开 API，无需 key）；
2. 提取关键宣称：金额、时长、免费字眼；
3. 检查帖子里的链接域名是否官方，标记非官方落地页；
4. 按红旗规则打分，生成一份结构化核查报告骨架：
   真假 / 真实成本 / 到期日 / 坑 —— 人工补上官方来源核对后即可发布。

零第三方依赖，Python 3.9+ 即可运行。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from dataclasses import dataclass, field
from urllib.parse import urlparse

# 已知官方域名（子域名也算官方）
OFFICIAL_DOMAINS = {
    "grok.com", "x.ai", "x.com", "anthropic.com", "claude.ai", "claude.com",
    "openai.com", "chatgpt.com", "google.com", "google.dev", "microsoft.com",
    "github.com", "aws.amazon.com", "amazon.com", "apple.com", "cursor.com",
    "vercel.com", "cloudflare.com", "manus.im", "macstadium.com",
}

# 常见的免费托管/个人站后缀，出现在「官方活动」帖子里要多留个心眼
UNOFFICIAL_SUFFIXES = (".web.app", ".pages.dev", ".vercel.app", ".netlify.app",
                       ".github.io", ".workers.dev", ".firebaseapp.com")

FREE_WORDS = ["free", "免费", "$0", "no pay", "nopay", "completely free", "白嫖", "羊毛"]
PRESSURE_WORDS = ["countdown", "倒计时", "limited time", "hurry", "last chance",
                  "only today", "save for later", "先到先得", "名额有限", "手慢无"]


@dataclass
class Claim:
    kind: str          # money / duration / free
    text: str


@dataclass
class LinkCheck:
    url: str
    domain: str
    official: bool
    note: str = ""


@dataclass
class Report:
    source: str
    text: str
    claims: list = field(default_factory=list)
    links: list = field(default_factory=list)
    red_flags: list = field(default_factory=list)
    score: int = 100   # 100 = 没发现红旗；越低越可疑


def parse_x_status_id(url: str) -> str | None:
    m = re.search(r"(?:x\.com|twitter\.com)/[^/]+/status/(\d+)", url)
    return m.group(1) if m else None


def fetch_x_post(status_id: str) -> dict:
    """通过 FxTwitter 公开 API 读取帖子。返回 {text, author, likes, ...}"""
    req = urllib.request.Request(
        f"https://api.fxtwitter.com/2/status/{status_id}",
        headers={"User-Agent": "ai-deal-checker/0.1 (+https://github.com/38359373)"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if data.get("code") != 200:
        raise RuntimeError(f"FxTwitter 返回 code={data.get('code')}")
    s = data["status"]
    return {
        "text": s.get("text", ""),
        "author": (s.get("author") or {}).get("screen_name", ""),
        "likes": s.get("likes"),
        "reposts": s.get("reposts"),
        "views": s.get("views"),
        "created_at": s.get("created_at", ""),
    }


def extract_claims(text: str) -> list[Claim]:
    claims: list[Claim] = []
    for m in re.finditer(r"\$\s?[\d,]+(?:\.\d+)?\s?(?:k|K|万|美元|/mo|/month|/月)?", text):
        claims.append(Claim("money", m.group(0).strip()))
    for m in re.finditer(r"\d+\s?(?:months?|weeks?|days?|years?|个月|周|天|年)", text, re.I):
        claims.append(Claim("duration", m.group(0).strip()))
    low = text.lower()
    for w in FREE_WORDS:
        if w in low:
            claims.append(Claim("free", w))
    return claims


def extract_urls(text: str) -> list[str]:
    urls = re.findall(r"https?://[^\s)\"'<>]+", text)
    # 裸域名如 nopayai.web.app/grokbot
    for m in re.finditer(r"(?<![\w/.-])((?:[a-z0-9-]+\.)+(?:com|ai|io|app|dev|im|co)(?:/[^\s)\"'<>]*)?)", text, re.I):
        candidate = m.group(1)
        if not any(candidate in u for u in urls):
            urls.append("https://" + candidate)
    return urls


def check_link(url: str) -> LinkCheck:
    domain = (urlparse(url).hostname or "").lower()
    official = any(domain == d or domain.endswith("." + d) for d in OFFICIAL_DOMAINS)
    note = ""
    if not official and domain.endswith(UNOFFICIAL_SUFFIXES):
        note = "免费托管的个人站后缀，不是官方域名"
    elif not official:
        note = "不在已知官方域名名单里，需核实归属"
    return LinkCheck(url=url, domain=domain, official=official, note=note)


def analyze(source: str, text: str) -> Report:
    report = Report(source=source, text=text)
    report.claims = extract_claims(text)
    report.links = [check_link(u) for u in extract_urls(text)]

    low = text.lower()
    has_free = any(c.kind == "free" for c in report.claims)
    money = [c.text for c in report.claims if c.kind == "money"]
    durations = [c.text for c in report.claims if c.kind == "duration"]

    if has_free and money:
        report.red_flags.append(f"「免费」与大额金额（{', '.join(money)}）同时出现，先核对金额是标价、营收还是真到手")
        report.score -= 15
    if has_free and durations:
        report.red_flags.append(f"宣称免费时长 {', '.join(durations)}，需核对该时长到底对应哪个活动/额度，别被拼凑标题带偏")
        report.score -= 15
    for link in report.links:
        if not link.official:
            report.red_flags.append(f"链接 {link.domain} 非官方域名：{link.note}")
            report.score -= 25
    for w in PRESSURE_WORDS:
        if w in low:
            report.red_flags.append(f"含催促话术「{w}」，倒计时/名额话术常是引流设计而非官方截止")
            report.score -= 10
            break
    if has_free and not report.links:
        report.red_flags.append("只喊免费、不给官方链接，无法溯源")
        report.score -= 10
    report.score = max(report.score, 0)
    return report


def verdict(score: int) -> str:
    if score >= 85:
        return "红旗较少，仍需对官方来源核实"
    if score >= 60:
        return "有夸大嫌疑，逐项核对后再转发/申请"
    return "红旗密集，大概率拼凑夸大或引流，先别动手"


def render_markdown(report: Report) -> str:
    lines = [
        "# AI 羊毛核查报告",
        "",
        f"- 来源：{report.source}",
        f"- 红旗评分：{report.score}/100 — {verdict(report.score)}",
        "",
        "## 原帖",
        "",
        "> " + report.text.replace("\n", "\n> "),
        "",
        "## 提取到的宣称",
        "",
    ]
    if report.claims:
        for c in report.claims:
            lines.append(f"- [{c.kind}] {c.text}")
    else:
        lines.append("- （未提取到金额/时长/免费宣称）")
    lines += ["", "## 链接核查", ""]
    if report.links:
        for link in report.links:
            mark = "官方" if link.official else "非官方 ⚠️"
            lines.append(f"- {link.url} — {mark}" + (f"（{link.note}）" if link.note else ""))
    else:
        lines.append("- （帖子无链接）")
    lines += ["", "## 红旗", ""]
    if report.red_flags:
        lines += [f"- ⚠️ {f}" for f in report.red_flags]
    else:
        lines.append("- 未发现明显红旗")
    lines += [
        "",
        "## 核查结论（人工补全）",
        "",
        "- **真假**：",
        "- **真实成本**：",
        "- **到期日**：",
        "- **坑**：",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="核查 AI 羊毛帖子：真假 / 真实成本 / 到期日 / 坑")
    parser.add_argument("target", help="X 帖子链接，或配合 --text 传一段文本")
    parser.add_argument("--text", action="store_true", help="把 target 当作帖子文本而不是链接")
    parser.add_argument("--json", action="store_true", help="输出 JSON 而不是 Markdown")
    args = parser.parse_args(argv)

    if args.text:
        source, text = "（手动文本）", args.target
    else:
        status_id = parse_x_status_id(args.target)
        if not status_id:
            print("无法从链接解析帖子 ID，请传 x.com/<user>/status/<id> 形式的链接", file=sys.stderr)
            return 2
        post = fetch_x_post(status_id)
        source, text = args.target, post["text"]

    report = analyze(source, text)
    if args.json:
        print(json.dumps({
            "source": report.source, "text": report.text, "score": report.score,
            "verdict": verdict(report.score),
            "claims": [vars(c) for c in report.claims],
            "links": [vars(l) for l in report.links],
            "red_flags": report.red_flags,
        }, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
