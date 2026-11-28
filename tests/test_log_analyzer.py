import gzip
import json

import log_analyzer

LINES = [
    '66.249.66.1 - - [28/Nov/2026:10:00:00 +0000] "GET /products/gloves HTTP/1.1" 200 5120 "-" "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"',
    '20.1.1.1 - - [28/Nov/2026:10:00:01 +0000] "GET / HTTP/1.1" 200 4000 "-" "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.3; +https://openai.com/searchbot"',
    '20.1.1.2 - - [28/Nov/2026:10:00:02 +0000] "GET /p?x=1 HTTP/1.1" 200 4000 "-" "Mozilla/5.0 ...; compatible; GPTBot/1.2; +https://openai.com/gptbot"',
    '1.2.3.4 - - [28/Nov/2026:10:00:03 +0000] "GET /products/gloves HTTP/1.1" 200 4000 "https://chatgpt.com/" "Mozilla/5.0 (iPhone) Safari"',
    '1.2.3.5 - - [28/Nov/2026:10:00:04 +0000] "GET /about HTTP/1.1" 200 4000 "https://www.perplexity.ai/search?q=x" "Mozilla/5.0 Chrome"',
    'garbage line that should be ignored',
] + ['3.3.3.3 - - [28/Nov/2026:10:01:00 +0000] "GET /products/gloves HTTP/1.1" 403 100 "-" "Mozilla/5.0 (compatible; Claude-SearchBot/1.0; +https://www.anthropic.com)"'] * 12


def test_combined_log_classification(tmp_path):
    p = tmp_path / "access.log.gz"
    with gzip.open(p, "wt") as fh:
        fh.write("\n".join(LINES) + "\n")
    rep = log_analyzer.analyse([str(p)], priority=["/products/gloves", "/contact"])
    assert rep["lines"] == len(LINES) - 1
    assert rep["bots"]["Googlebot"]["role"] == "search"
    assert rep["bots"]["GPTBot"]["role"] == "training"
    assert rep["bots"]["Claude-SearchBot"]["error_share"] == 1.0
    assert any("Claude-SearchBot" in f and "WAF" in f for f in rep["findings"])
    assert any("No PerplexityBot hits" in f for f in rep["findings"])
    assert rep["ai_referrals"] == {"chatgpt.com": 1, "www.perplexity.ai": 1}
    assert rep["priority_never_crawled"] == ["/contact"]
    assert rep["bots"]["GPTBot"]["top_paths"][0][0] == "/p"  # query stripped


def test_cloudflare_jsonl(tmp_path):
    p = tmp_path / "cf.jsonl"
    p.write_text(json.dumps({"ClientIP": "1.1.1.1", "ClientRequestURI": "/x", "EdgeResponseStatus": 200,
                             "ClientRequestUserAgent": "Mozilla/5.0 (compatible; PerplexityBot/1.0)", "ClientRequestReferer": ""}) + "\n")
    rep = log_analyzer.analyse([str(p)])
    assert rep["bots"]["PerplexityBot"]["hits"] == 1


def test_specific_tokens_beat_generic():
    assert log_analyzer.classify("Googlebot-Image/1.0")[0] == "Googlebot-Image"
    assert log_analyzer.classify("compatible; Claude-User/1.0")[0] == "Claude-User"
    assert log_analyzer.classify("Mozilla/5.0 Chrome") is None
