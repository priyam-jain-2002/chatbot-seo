"""robots.txt semantics per RFC 9309 and Google's documented examples."""
from seo_lib import RobotsTxt


def test_longest_match_wins_and_allow_breaks_ties():
    r = RobotsTxt("User-agent: *\nDisallow: /shop\nAllow: /shop/public\nDisallow: /page\nAllow: /page\n")
    assert not r.can_fetch("Googlebot", "https://x.com/shop/cart")
    assert r.can_fetch("Googlebot", "https://x.com/shop/public/item")
    assert r.can_fetch("Googlebot", "https://x.com/page")  # tie -> allow


def test_wildcards_and_end_anchor():
    r = RobotsTxt("User-agent: *\nDisallow: /*.pdf$\nDisallow: /*?sort=\n")
    assert not r.can_fetch("bingbot", "https://x.com/docs/a.pdf")
    assert r.can_fetch("bingbot", "https://x.com/docs/a.pdf?x=1")
    assert not r.can_fetch("bingbot", "https://x.com/c/gloves?sort=price")
    assert r.can_fetch("bingbot", "https://x.com/c/gloves?page=2")


def test_specific_group_replaces_star_group():
    # Named group is used INSTEAD of '*', so /cart is allowed for GPTBot here (a common mistake)
    r = RobotsTxt("User-agent: *\nDisallow: /cart\n\nUser-agent: GPTBot\nDisallow: /private\n")
    assert r.can_fetch("GPTBot", "https://x.com/cart")
    assert not r.can_fetch("GPTBot", "https://x.com/private/x")
    assert not r.can_fetch("Googlebot", "https://x.com/cart")
    assert r.group_for("gptbot") == "gptbot" and r.group_for("Googlebot") == "*"


def test_grouped_user_agents_and_case_insensitive_tokens():
    r = RobotsTxt("User-agent: GPTBot\nUser-agent: ClaudeBot\nDisallow: /\n\nUser-agent: *\nAllow: /\n")
    assert not r.can_fetch("claudebot", "https://x.com/")
    assert not r.can_fetch("GPTBot", "https://x.com/a")
    assert r.can_fetch("OAI-SearchBot", "https://x.com/a")


def test_status_handling():
    assert RobotsTxt("", 404).can_fetch("Googlebot", "https://x.com/a")       # 4xx = allow all
    assert not RobotsTxt("", 503).can_fetch("Googlebot", "https://x.com/a")   # 5xx = disallow all
    assert not RobotsTxt("", None).can_fetch("Googlebot", "https://x.com/a")  # unreachable


def test_sitemaps_content_signals_and_crawl_delay():
    r = RobotsTxt("User-agent: ClaudeBot\nCrawl-delay: 2\nDisallow:\n\nUser-agent: *\nContent-Signal: search=yes, ai-train=no\nAllow: /\nSitemap: https://x.com/s.xml\n")
    assert r.sitemaps == ["https://x.com/s.xml"]
    assert r.content_signals == ["search=yes, ai-train=no"]
    assert r.crawl_delays["claudebot"] == "2"
    assert r.can_fetch("ClaudeBot", "https://x.com/anything")  # empty Disallow = allow


def test_googlebot_image_is_not_googlebot():
    r = RobotsTxt("User-agent: Googlebot-Image\nDisallow: /\n")
    assert r.can_fetch("Googlebot", "https://x.com/a")


def test_utf8_bom_does_not_hide_first_group():
    # FMEA #2: a BOM (common from Windows editors) glued to "User-agent" made the first group vanish -> false "allowed".
    r = RobotsTxt("﻿User-agent: *\nDisallow: /\n")
    assert not r.can_fetch("Googlebot", "https://x.com/page")
