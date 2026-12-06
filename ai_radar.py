#!/usr/bin/env python3
"""AI 학습 레이더 (개인용)

공식 RSS/Atom 피드에서 AI 소식을 모아 주제별로 분류하고,
내가 직접 해본 실험 기록(learning_log.csv)과 주간 요약(digests/)을 한 대시보드로 보여줘요.

  수집: 공식 피드만. 글 본문은 저장하지 않고 제목, 링크, 짧은 요약(300자)만 저장해요.
  요약: Claude Code에서 /ai-weekly 를 실행하면 이번 주 핵심과 해볼 실험을 정리해요.
  기록: /ai-log 로 직접 해본 실험을 남겨요.
        비공개 기록(learning_log_private.csv, PC에만)은 공개 화면에 사유별 개수만 나가요.

필요한 것: Python 3.11 이상 (외부 패키지 없음). API 키 필요 없어요.

사용법:
  python ai_radar.py                 # 피드 수집 + 대시보드
  python ai_radar.py --dashboard-only
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import email.utils
import html
import json
import re
import sys
import tomllib
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
ITEMS = DATA / "items.json"
RUNS = DATA / "runs.json"
LOG = ROOT / "learning_log.csv"
# 비공개 기록: .gitignore 에 있어서 PC에만 있어요. 공개 화면에는 개수와 사유(PRIVATE_SUMMARY)만 나가요.
PRIVATE_LOG = ROOT / "learning_log_private.csv"
PRIVATE_SUMMARY = DATA / "private_summary.json"
DIGESTS = ROOT / "digests"
TEMPLATE = ROOT / "dashboard_template.html"
OUTPUT = ROOT / "dashboard.html"
KST = dt.timezone(dt.timedelta(hours=9))
UA = "ai-learning-radar/1.0 (personal RSS reader)"
ATOM = "{http://www.w3.org/2005/Atom}"


def now() -> dt.datetime:
    return dt.datetime.now(KST)


def load_config() -> dict:
    with open(ROOT / "config.toml", "rb") as f:
        return tomllib.load(f)


def load_json(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def save_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def clean_text(raw: str | None, limit: int = 300) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


def parse_when(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    value = value.strip()
    try:
        d = email.utils.parsedate_to_datetime(value)  # RSS (RFC 822)
    except (TypeError, ValueError):
        try:
            d = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))  # Atom (ISO 8601)
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(KST)


def parse_feed(data: bytes) -> list[dict]:
    """RSS 2.0, RSS 1.0(RDF), Atom을 모두 읽어요."""
    root = ET.fromstring(data)
    out = []
    if root.tag == f"{ATOM}feed":
        for e in root.findall(f"{ATOM}entry"):
            link = ""
            for l in e.findall(f"{ATOM}link"):
                if l.get("rel", "alternate") == "alternate":
                    link = l.get("href", "")
                    break
            out.append({"title": (e.findtext(f"{ATOM}title") or "").strip(), "link": link,
                        "published": e.findtext(f"{ATOM}published") or e.findtext(f"{ATOM}updated"),
                        "summary": e.findtext(f"{ATOM}summary") or e.findtext(f"{ATOM}content")})
        return out
    # RSS 2.0 (channel/item) 또는 RSS 1.0 (item이 루트 바로 아래)
    items = root.findall("./channel/item") or [el for el in root.iter() if el.tag.endswith("item")]
    for it in items:
        def child(name):
            for c in it:
                if c.tag == name or c.tag.endswith("}" + name):
                    return c.text
            return None
        out.append({"title": (child("title") or "").strip(), "link": (child("link") or "").strip(),
                    "published": child("pubDate") or child("date") or child("updated"),
                    "summary": child("description") or child("summary")})
    return out


def tag_topics(text: str, topics: dict[str, list[str]]) -> list[str]:
    low = text.lower()
    return [name for name, words in topics.items() if any(w.lower() in low for w in words)]


def passes_filter(text: str, keywords: list[str]) -> bool:
    low = text.lower()
    for k in keywords:
        k_low = k.lower()
        if len(k_low) <= 3 and k_low.isascii():
            # 짧은 영어 단어(AI, RAG 등)는 단어 경계로 비교해서 'said'의 'ai' 같은 오탐을 막아요
            if re.search(rf"(?<![a-z]){re.escape(k_low)}(?![a-z])", low):
                return True
        elif k_low in low:
            return True
    return False


def collect(cfg: dict, store: dict, log: dict) -> None:
    today = now()
    topics = cfg.get("topics", {})
    keywords = cfg.get("filter", {}).get("keywords", [])
    default_max = int(cfg["settings"]["max_items_per_feed"])
    for feed in cfg["feeds"]:
        name = feed["name"]
        try:
            entries = parse_feed(fetch(feed["url"]))
        except (urllib.error.URLError, ET.ParseError, TimeoutError, OSError) as e:
            print(f"  [{name}] 실패: {e}")
            log["errors"].append(f"{name}: {e}")
            continue
        new = kept = 0
        for e in entries[: int(feed.get("max_items", default_max))]:
            link = e.get("link") or ""
            if not link or not e.get("title"):
                continue
            summary = clean_text(e.get("summary"))
            text = f"{e['title']} {summary}"
            if feed.get("filter") and not passes_filter(text, keywords):
                continue
            kept += 1
            when = parse_when(e.get("published"))
            if link not in store:
                new += 1
                store[link] = {"link": link, "source": name, "first_seen": today.date().isoformat()}
            store[link].update({"title": clean_text(e["title"], 200), "summary": summary,
                                "published": when.isoformat(timespec="minutes") if when else None,
                                "topics": tag_topics(text, topics)})
        print(f"  [{name}] {kept}건 (새 글 {new}건)")
        log["new"] += new


def prune(store: dict, keep_days: int) -> int:
    cutoff = now() - dt.timedelta(days=keep_days)
    old = [k for k, v in store.items()
           if (v.get("published") and dt.datetime.fromisoformat(v["published"]) < cutoff)]
    for k in old:
        del store[k]
    return len(old)


def read_log(path: Path | None = None) -> list[dict]:
    path = path or LOG
    if not path.exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f) if (r.get("date") or "").strip()]


def summarize_private(rows: list[dict]) -> dict:
    """비공개 기록에서 개수와 사유만 뽑아요. 날짜·내용은 넣지 않아요."""
    counts: dict[str, int] = {}
    for r in rows:
        reason = (r.get("private_reason") or "").strip() or "사유 미기재"
        counts[reason] = counts.get(reason, 0) + 1
    reasons = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return {"total": len(rows), "reasons": [{"reason": k, "count": v} for k, v in reasons]}


def private_part() -> tuple[list[dict], dict]:
    """PC에서는 비공개 원본을 읽어 요약 파일을 갱신하고, 원본이 없으면(GitHub Actions) 요약 파일만 읽어요."""
    if not PRIVATE_LOG.exists():
        return [], load_json(PRIVATE_SUMMARY, {"total": 0, "reasons": []})
    rows = read_log(PRIVATE_LOG)
    summary = summarize_private(rows)
    if load_json(PRIVATE_SUMMARY, None) != summary:
        save_json(PRIVATE_SUMMARY, summary)
        print(f"  비공개 기록 요약 갱신: {PRIVATE_SUMMARY} ({summary['total']}건)")
    return [dict(r, private=True) for r in rows], summary


def read_digests() -> list[dict]:
    if not DIGESTS.exists():
        return []
    out = []
    for f in sorted(DIGESTS.glob("*.md"), reverse=True)[:12]:
        out.append({"name": f.stem, "markdown": f.read_text(encoding="utf-8")})
    return out


def week_key(d: dt.date) -> str:
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def build(cfg: dict, store: dict, runs: list) -> None:
    window = int(cfg["settings"]["window_days"])
    cutoff = now() - dt.timedelta(days=window)

    def when(v):
        return dt.datetime.fromisoformat(v["published"]) if v.get("published") else dt.datetime.fromisoformat(v["first_seen"] + "T00:00+09:00")

    recent = sorted((v for v in store.values() if when(v) >= cutoff), key=when, reverse=True)
    public_log = read_log()
    private_rows, private_summary = private_part()
    log = public_log + private_rows  # 공개 빌드에서는 private_rows 가 비어 있어요
    weeks: dict[str, dict] = {}
    for v in store.values():
        wk = week_key(when(v).date())
        weeks.setdefault(wk, {"items": 0, "experiments": 0})["items"] += 1
    for r in log:
        try:
            wk = week_key(dt.date.fromisoformat(r["date"].strip()))
        except ValueError:
            continue
        weeks.setdefault(wk, {"items": 0, "experiments": 0})["experiments"] += 1
    payload = {
        "generated_at": now().strftime("%Y-%m-%d %H:%M"),
        "window_days": window,
        "items": recent,
        "topics": list(cfg.get("topics", {}).keys()),
        "log": sorted(log, key=lambda r: r["date"], reverse=True),
        "public_log_count": len(public_log),
        "private_summary": private_summary,
        "private_included": bool(private_rows),
        "digests": read_digests(),
        "weeks": [{"week": k, **v} for k, v in sorted(weeks.items())][-12:],
        "runs": runs[-5:],
    }
    tpl = TEMPLATE.read_text(encoding="utf-8")
    OUTPUT.write_text(tpl.replace("/*__DATA__*/null", json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")),
                      encoding="utf-8")
    print(f"  대시보드: {OUTPUT}")


def main() -> int:
    ap = argparse.ArgumentParser(description="AI 학습 레이더")
    ap.add_argument("--dashboard-only", action="store_true")
    args = ap.parse_args()
    cfg = load_config()
    store = load_json(ITEMS, {})
    runs = load_json(RUNS, [])
    if not args.dashboard_only:
        log = {"at": now().isoformat(timespec="minutes"), "new": 0, "errors": []}
        print("1) 피드 수집")
        collect(cfg, store, log)
        log["pruned"] = prune(store, int(cfg["settings"]["keep_days"]))
        log["total"] = len(store)
        runs.append(log)
        save_json(ITEMS, store)
        save_json(RUNS, runs)
        print(f"  새 글 {log['new']}건, 전체 {len(store)}건" + (f", 실패 {len(log['errors'])}개 피드" if log["errors"] else ""))
    print("2) 대시보드")
    build(cfg, store, runs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
