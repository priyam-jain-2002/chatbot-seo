#!/usr/bin/env python3
"""Validate JSON-LD on pages against Google's documented requirements and
check that key values actually appear in the visible page text.

This complements (does not replace) Google's Rich Results Test and the
Schema.org validator. Rules reflect Google Search Central docs as of
2026-11-29 (see references/schema-catalog.md).

Usage:
  python scripts/schema_validate.py https://www.example.com/product/x
  python scripts/schema_validate.py page.html --base-url https://www.example.com/p
  python scripts/schema_validate.py --urls urls.txt --json out.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from seo_lib import fetch, iter_jsonld_nodes, parse_page  # noqa: E402

# required / recommended per Google feature docs (subset that matters most)
RULES = {
    "Product": {"required": ["name"], "one_of": [["offers", "review", "aggregateRating"]],
                "recommended": ["image", "description", "brand", "sku", "gtin|gtin8|gtin12|gtin13|gtin14|mpn"]},
    "Offer": {"required": ["price|priceSpecification", "priceCurrency|priceSpecification"],
              "recommended": ["availability", "url", "itemCondition", "shippingDetails", "hasMerchantReturnPolicy"]},
    "AggregateOffer": {"required": ["lowPrice", "priceCurrency"], "recommended": ["highPrice", "offerCount"]},
    "Organization": {"required": ["name"], "recommended": ["url", "logo", "sameAs", "address|location", "contactPoint|telephone|email"]},
    "LocalBusiness": {"required": ["name", "address"], "recommended": ["telephone", "url", "openingHoursSpecification|openingHours", "geo", "image", "priceRange"]},
    "Article": {"required": [], "recommended": ["headline", "image", "datePublished", "dateModified", "author"]},
    "BreadcrumbList": {"required": ["itemListElement"], "recommended": []},
    "VideoObject": {"required": ["name", "thumbnailUrl", "uploadDate"], "recommended": ["description", "duration", "contentUrl|embedUrl"]},
    "Event": {"required": ["name", "startDate", "location"], "recommended": ["endDate", "eventStatus", "image", "offers", "organizer", "description"]},
    "JobPosting": {"required": ["title", "description", "datePosted", "hiringOrganization", "jobLocation|jobLocationType"], "recommended": ["validThrough", "employmentType", "baseSalary"]},
    "SoftwareApplication": {"required": ["name", "offers"], "one_of": [["aggregateRating", "review"]], "recommended": ["operatingSystem", "applicationCategory"]},
    "Person": {"required": ["name"], "recommended": ["url", "sameAs", "jobTitle"]},
    "WebSite": {"required": ["name", "url"], "recommended": ["alternateName"]},
    "MerchantReturnPolicy": {"required": ["applicableCountry|merchantReturnLink", "returnPolicyCategory|merchantReturnLink"], "recommended": ["merchantReturnDays", "returnMethod", "returnFees"]},
    "Review": {"required": ["author", "itemReviewed|reviewRating"], "recommended": ["reviewRating", "datePublished"]},
    "AggregateRating": {"required": ["ratingValue", "ratingCount|reviewCount"], "recommended": ["bestRating"]},
}
ARTICLE_TYPES = {"Article", "NewsArticle", "BlogPosting", "TechArticle", "Report"}
LOCAL_TYPES_HINT = {"LocalBusiness", "Store", "HardwareStore", "Restaurant", "ProfessionalService", "MedicalBusiness",
                    "HomeAndConstructionBusiness", "AutomotiveBusiness", "FinancialService", "LegalService", "LodgingBusiness",
                    "ShoppingCenter", "SportsActivityLocation", "FoodEstablishment", "HealthAndBeautyBusiness"}
ORG_TYPES = {"Organization", "Corporation", "OnlineStore", "OnlineBusiness", "NGO", "EducationalOrganization", "GovernmentOrganization"}
DEPRECATED = {"FAQPage": "FAQ rich results no longer appear in Google Search (since 2026-05-07). Keep only if the Q&A is visible; no SERP feature.",
              "HowTo": "HowTo rich results retired (2023).",
              "SpecialAnnouncement": "Phased out (2025).", "ClaimReview": "Phased out of rich results (2025).",
              "EstimatedSalary": "Phased out (2025).", "VehicleListing": "Phased out (2025).",
              "Course": "Course Info rich result phased out (2025); Course list may still apply."}
SCHEMA_ENUM = re.compile(r"^https?://schema\.org/[A-Za-z]+$")
AVAILABILITY = {"InStock", "OutOfStock", "PreOrder", "BackOrder", "Discontinued", "InStoreOnly", "LimitedAvailability",
                "OnlineOnly", "PreSale", "SoldOut", "MadeToOrder", "Reserved"}


def walk(data, parent: str | None = None, key: str | None = None):
    """Yield (node, parent_type, key_in_parent) for every typed node."""
    if isinstance(data, list):
        for x in data:
            yield from walk(x, parent, key)
    elif isinstance(data, dict):
        t = data.get("@type")
        here = parent
        if t:
            yield data, parent, key
            here = (t[0] if isinstance(t, list) else t)
        for k, v in data.items():
            if k == "@graph":
                yield from walk(v, None, None)
            elif isinstance(v, (dict, list)):
                yield from walk(v, here, k)


# Nested entities that are just references/attributes (founder, author, seller, address...) are not
# standalone rich-result candidates: check required props only, skip "recommended" noise.
STANDALONE_WHEN_NESTED = {"Offer", "AggregateOffer", "AggregateRating", "MerchantReturnPolicy", "Review"}


def types_of(node) -> list[str]:
    t = node.get("@type", [])
    return t if isinstance(t, list) else [t]


def has(node, spec: str) -> bool:
    return any(node.get(k) not in (None, "", [], {}) for k in spec.split("|"))


def rule_key(t: str) -> str | None:
    if t in RULES:
        return t
    if t in ARTICLE_TYPES:
        return "Article"
    if t in LOCAL_TYPES_HINT:
        return "LocalBusiness"
    if t in ORG_TYPES:
        return "Organization"
    if t == "ProfilePage":
        return None
    return None


def norm_text(s: str) -> str:
    return re.sub(r"\s+", " ", str(s)).strip().lower()


def validate(url: str, html: str, headers: dict | None = None) -> dict:
    p = parse_page(url, html, headers)
    text = norm_text(p.text)
    findings: list[dict] = []
    add = lambda sev, t, msg: findings.append({"severity": sev, "type": t, "message": msg})
    for e in p.jsonld_errors:
        add("error", "-", e)
    walked = list(walk(p.jsonld))
    nodes = [n for n, _, _ in walked]
    nested = {id(n): par for n, par, _ in walked}
    if not nodes and not p.jsonld_errors:
        if p.microdata_types:
            add("info", "-", f"Microdata/RDFa found ({', '.join(sorted(set(p.microdata_types)))}) - not validated by this tool; "
                "check with Google's Rich Results Test / Schema Markup Validator")
        else:
            add("info", "-", "No JSON-LD found in raw HTML (JS-injected markup is invisible to most AI fetchers)")
    type_counts: dict[str, int] = {}
    org_names = set()
    for n in nodes:
        for t in types_of(n):
            type_counts[t] = type_counts.get(t, 0) + 1
            if t in DEPRECATED:
                add("warning", t, DEPRECATED[t])
            if t in ORG_TYPES and n.get("name"):
                org_names.add(str(n["name"]).strip())
            rk = rule_key(t)
            if not rk:
                continue
            r = RULES[rk]
            for req in r["required"]:
                if not has(n, req):
                    add("error", t, f"missing required '{req}'")
            for group in r.get("one_of", []):
                if not any(has(n, g) for g in group):
                    add("error", t, f"needs one of {group}")
            is_nested = nested.get(id(n)) is not None and rk not in STANDALONE_WHEN_NESTED
            if not is_nested:
                for rec in r["recommended"]:
                    if rk == "Product" and rec == "image" and n.get("offers"):
                        continue  # reported as an error below
                    if not has(n, rec):
                        add("warning", t, f"missing recommended '{rec}'")
            if rk == "Product" and n.get("offers") and not has(n, "image"):
                add("error", t, "missing 'image' - required for Google merchant listings when offers are present")
            # value checks
            if rk == "Offer":
                price = n.get("price")
                if isinstance(price, str) and re.search(r"[^\d.]", price):
                    add("error", t, f"price must be numeric without symbols/commas: {price!r}")
                cur = n.get("priceCurrency")
                if cur and not re.fullmatch(r"[A-Z]{3}", str(cur)):
                    add("error", t, f"priceCurrency must be ISO 4217 (e.g. INR, USD): {cur!r}")
                av = n.get("availability")
                if av:
                    short = str(av).rsplit("/", 1)[-1]
                    if not SCHEMA_ENUM.match(str(av)) and short not in AVAILABILITY:
                        add("error", t, f"availability should be a schema.org URL like https://schema.org/InStock: {av!r}")
                if price not in (None, "") and text and norm_text(price).rstrip("0").rstrip(".") not in text.replace(",", ""):
                    add("warning", t, f"price {price} not found in visible text - structured data must match the page")
            if rk == "Product" and n.get("name") and norm_text(n["name"])[:40] not in text:
                add("warning", t, f"name '{str(n['name'])[:60]}' not found verbatim in visible text")
            if rk == "Article":
                for dk in ("datePublished", "dateModified"):
                    v = n.get(dk)
                    if v and not re.match(r"\d{4}-\d{2}-\d{2}", str(v)):
                        add("error", t, f"{dk} must be ISO 8601: {v!r}")
            if rk == "AggregateRating" or (t in ORG_TYPES | LOCAL_TYPES_HINT and (n.get("aggregateRating") or n.get("review"))):
                if t in ORG_TYPES | LOCAL_TYPES_HINT:
                    add("warning", t, "Self-serving reviews/ratings on your own Organization/LocalBusiness are not eligible for review rich results")
            if rk == "BreadcrumbList":
                items = n.get("itemListElement") or []
                positions = [i.get("position") for i in items if isinstance(i, dict)]
                if positions and positions != list(range(1, len(positions) + 1)):
                    add("error", t, f"positions must be 1..n in order: {positions}")
    if len(org_names) > 1:
        add("warning", "Organization", f"Conflicting organization names on one page: {sorted(org_names)}")
    for t, c in type_counts.items():
        if t in ("Product", "BreadcrumbList", "Organization", "WebSite") and c > 1 and t != "Organization":
            add("warning", t, f"{c} separate {t} nodes - often duplicate plugin/theme output")
    return {"url": url, "types": type_counts, "findings": findings,
            "errors": sum(f["severity"] == "error" for f in findings),
            "warnings": sum(f["severity"] == "warning" for f in findings)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("targets", nargs="*", help="URLs or local .html files")
    ap.add_argument("--urls", help="File with URLs, one per line")
    ap.add_argument("--base-url", default="https://example.invalid/", help="Base URL for local files")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    targets = list(a.targets)
    if a.urls:
        targets += [l.strip() for l in Path(a.urls).read_text().splitlines() if l.strip()]
    if not targets:
        ap.error("give a URL or file")
    results = []
    for t in targets:
        if re.match(r"https?://", t):
            f = fetch(t)
            if not f.status or f.status >= 400:
                print(f"{t}: fetch failed ({f.status or f.error})")
                continue
            res = validate(f.final_url, f.text, f.headers)
        else:
            res = validate(a.base_url, Path(t).read_text(encoding="utf-8", errors="replace"))
            res["url"] = t
        results.append(res)
        print(f"\n{res['url']}\n  types: {res['types'] or 'none'}  errors: {res['errors']}  warnings: {res['warnings']}")
        for f in res["findings"]:
            print(f"  [{f['severity']}] {f['type']}: {f['message']}")
    if a.json:
        Path(a.json).write_text(json.dumps(results, indent=2))
    return 1 if any(r["errors"] for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
