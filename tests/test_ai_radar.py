"""가짜 피드로 AI 학습 레이더를 시험해요. 네트워크를 쓰지 않아요.

  python tests/test_ai_radar.py
"""
import datetime as dt
import json
import shutil
import sys
import tempfile
import urllib.error
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SRC))
import ai_radar  # noqa: E402

now = ai_radar.now()
d = lambda days: now - dt.timedelta(days=days)

RSS = f"""<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>
<item><title>Introducing a new agent SDK for enterprise workflows</title><link>https://a.example/1</link>
<pubDate>{d(2).strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate><description>&lt;p&gt;Build agents with MCP tools.&lt;/p&gt;</description></item>
<item><title>Old model release</title><link>https://a.example/old</link>
<pubDate>{d(200).strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate><description>old</description></item>
</channel></rss>""".encode()

ATOM = f"""<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>g</title>
<entry><title>Claude로 사내 RAG 평가 자동화 사례</title><link href="https://b.example/1"/>
<published>{d(1).isoformat()}</published><summary>기업 도입 사례와 평가 방법</summary></entry>
<entry><title>Rust 1.90 released</title><link href="https://b.example/2"/>
<published>{d(1).isoformat()}</published><summary>He said the compiler is faster</summary></entry>
</feed>""".encode()

RDF = f"""<?xml version="1.0"?><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns="http://purl.org/rss/1.0/" xmlns:dc="http://purl.org/dc/elements/1.1/">
<item><title>Reasoning benchmarks for LLM agents</title><link>https://c.example/1</link><dc:date>{d(3).isoformat()}</dc:date><description>paper</description></item>
</rdf:RDF>""".encode()

FEEDS = {"https://a.example/rss": RSS, "https://b.example/atom": ATOM, "https://c.example/rdf": RDF}


def fake_fetch(url):
    if url not in FEEDS:
        raise urllib.error.URLError("404")
    return FEEDS[url]


def main():
    tmp = Path(tempfile.mkdtemp())
    for name in ["config.toml", "dashboard_template.html"]:
        shutil.copy(SRC / name, tmp / name)
    (tmp / "learning_log.csv").write_text(
        "date,topic,source_link,what_i_tried,result,takeaway_for_customers,time_min\n"
        f"{now.date()},RAG·평가,https://b.example/1,\"루브릭 채점, 코드 채점 분리\",일치율 확인,평가 기준부터 합의,40\n", encoding="utf-8")
    (tmp / "digests").mkdir()
    (tmp / "digests" / "2026-W49.md").write_text("# 2026-W49 AI 주간 요약\n\n## 이번 주 핵심\n- **에이전트 SDK** ([출처](https://a.example/1)): 요약\n<script>alert(1)</script>\n", encoding="utf-8")
    for attr in ["ROOT"]:
        setattr(ai_radar, attr, tmp)
    ai_radar.DATA = tmp / "data"; ai_radar.ITEMS = tmp / "data/items.json"; ai_radar.RUNS = tmp / "data/runs.json"
    ai_radar.LOG = tmp / "learning_log.csv"; ai_radar.DIGESTS = tmp / "digests"
    ai_radar.PRIVATE_LOG = tmp / "learning_log_private.csv"; ai_radar.PRIVATE_SUMMARY = tmp / "data/private_summary.json"
    ai_radar.TEMPLATE = tmp / "dashboard_template.html"; ai_radar.OUTPUT = tmp / "dashboard.html"
    ai_radar.fetch = fake_fetch

    cfg = ai_radar.load_config()
    cfg["feeds"] = [{"name": "A", "url": "https://a.example/rss", "filter": False},
                    {"name": "B", "url": "https://b.example/atom", "filter": True},
                    {"name": "C", "url": "https://c.example/rdf", "filter": True},
                    {"name": "깨진 피드", "url": "https://broken.example/rss", "filter": False}]
    store, log = {}, {"at": "x", "new": 0, "errors": []}
    ai_radar.collect(cfg, store, log)

    assert "https://a.example/1" in store, "RSS 2.0 읽기"
    assert "https://b.example/1" in store, "Atom 읽기"
    assert "https://c.example/1" in store, "RSS 1.0(RDF) 읽기"
    assert "https://b.example/2" not in store, "키워드 필터: 'said'의 ai로 통과하면 안 됨"
    assert len(log["errors"]) == 1 and "깨진 피드" in log["errors"][0], "실패 피드 기록"
    assert "<" not in store["https://a.example/1"]["summary"], "HTML 제거"
    t = store["https://a.example/1"]["topics"]
    assert "에이전트·개발 도구" in t and "기업 도입·AX" in t, f"주제 분류 {t}"
    assert "RAG·평가" in store["https://b.example/1"]["topics"]

    # 다시 수집해도 중복 없음
    log2 = {"at": "x", "new": 0, "errors": []}
    ai_radar.collect(cfg, store, log2)
    assert log2["new"] == 0, "재수집 시 새 글 0"

    pruned = ai_radar.prune(store, 120)
    assert pruned == 1 and "https://a.example/old" not in store, "오래된 글 정리"

    ai_radar.save_json(ai_radar.ITEMS, store)
    ai_radar.build(cfg, store, [dict(log, total=len(store))])
    out = (tmp / "dashboard.html").read_text(encoding="utf-8")
    payload = json.loads(out.split("const DATA = ")[1].split(";\nconst $")[0])
    assert len(payload["items"]) == 3 and len(payload["log"]) == 1 and len(payload["digests"]) == 1
    assert "</script>" not in out.split("const DATA = ")[1].split(";\nconst $")[0], "스크립트 탈출 방지"
    assert payload["private_summary"]["total"] == 0 and not payload["private_included"], "비공개 파일 없으면 0건"

    # PC: 비공개 원본이 있으면 요약 파일을 쓰고, 화면에는 합쳐서 보여줌
    secret = "비밀원문-절대공개금지"
    ai_radar.PRIVATE_LOG.write_text(
        "date,topic,source_link,what_i_tried,result,takeaway_for_customers,time_min,private_reason\n"
        f"{now.date()},연구,,{secret} 1,결과,시사점,10,제3자 저작물\n"
        f"{now.date()},연구,,{secret} 2,결과,시사점,10,제3자 저작물\n"
        f"{now.date()},연구,,{secret} 3,결과,시사점,10,\n", encoding="utf-8")
    ai_radar.build(cfg, store, [])
    summary = json.loads(ai_radar.PRIVATE_SUMMARY.read_text(encoding="utf-8"))
    assert summary == {"total": 3, "reasons": [{"reason": "제3자 저작물", "count": 2}, {"reason": "사유 미기재", "count": 1}]}, summary
    assert secret not in ai_radar.PRIVATE_SUMMARY.read_text(encoding="utf-8"), "요약 파일에 원문 없음"
    local = json.loads((tmp / "dashboard.html").read_text(encoding="utf-8").split("const DATA = ")[1].split(";\nconst $")[0])
    assert len(local["log"]) == 4 and local["private_included"] and sum(bool(r.get("private")) for r in local["log"]) == 3, "PC 화면은 합쳐 보기"
    assert local["public_log_count"] == 1

    # GitHub Actions: 비공개 원본이 없으면 요약 파일의 개수·사유만
    ai_radar.PRIVATE_LOG.unlink()
    ai_radar.build(cfg, store, [])
    out = (tmp / "dashboard.html").read_text(encoding="utf-8")
    pub = json.loads(out.split("const DATA = ")[1].split(";\nconst $")[0])
    assert secret not in out, "공개 화면에 비공개 원문 없음"
    assert len(pub["log"]) == 1 and pub["private_summary"]["total"] == 3 and not pub["private_included"], "공개 화면은 개수만"
    print("저장된 글:", len(store), "| 대시보드 글:", len(payload["items"]), "| 실패 피드:", log["errors"])
    print("대시보드:", tmp / "dashboard.html")
    print("모든 테스트 통과")


if __name__ == "__main__":
    main()
