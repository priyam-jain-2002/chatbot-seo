#!/usr/bin/env python3
"""Generate JSON-LD structured data from a JSON input file (or --set pairs).

Types: organization, website, localbusiness, product, service, article,
person, breadcrumb, video, faq, event, software

Every value must be true and visible on the page (Google structured-data
policy). Empty fields are dropped, never invented. See
references/schema-catalog.md for field meanings and current Google support.

Usage:
  python scripts/schema_generator.py product --json product.json
  python scripts/schema_generator.py organization --set name="Acme" --set url=https://acme.example/ --set logo=https://acme.example/logo.png
  python scripts/schema_generator.py --example product      # print an example input
  python scripts/schema_generator.py product --json p.json --raw   # JSON only, no <script> wrapper
Validate the result with scripts/schema_validate.py and Google's Rich Results Test.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CTX = "https://schema.org"
AVAIL = {"instock": "InStock", "in_stock": "InStock", "outofstock": "OutOfStock", "out_of_stock": "OutOfStock",
         "preorder": "PreOrder", "backorder": "BackOrder", "discontinued": "Discontinued", "limited": "LimitedAvailability",
         "madetoorder": "MadeToOrder"}


def clean(o):
    """Recursively drop None / '' / [] / {}."""
    if isinstance(o, dict):
        d = {k: clean(v) for k, v in o.items()}
        return {k: v for k, v in d.items() if v not in (None, "", [], {})}
    if isinstance(o, list):
        return [x for x in (clean(v) for v in o) if x not in (None, "", [], {})]
    return o


def ref(id_: str | None):
    return {"@id": id_} if id_ else None


def enum(v: str | None, mapping: dict | None = None):
    if not v:
        return None
    if v.startswith("http"):
        return v
    key = v.replace(" ", "").lower()
    return f"{CTX}/{(mapping or {}).get(key, v)}"


def address(a):
    if not a:
        return None
    if isinstance(a, str):
        return a
    return {"@type": "PostalAddress", "streetAddress": a.get("street"), "addressLocality": a.get("city"),
            "addressRegion": a.get("region"), "postalCode": a.get("postal_code"), "addressCountry": a.get("country")}


def organization(d):
    return {"@context": CTX, "@type": d.get("type", "Organization"), "@id": d.get("id") or (d.get("url", "").rstrip("/") + "/#organization" if d.get("url") else None),
            "name": d.get("name"), "alternateName": d.get("alternate_name"), "url": d.get("url"), "logo": d.get("logo"),
            "description": d.get("description"), "email": d.get("email"), "telephone": d.get("telephone"),
            "address": address(d.get("address")), "sameAs": d.get("same_as"), "foundingDate": d.get("founding_date"),
            "vatID": d.get("vat_id"), "legalName": d.get("legal_name"),
            "contactPoint": [{"@type": "ContactPoint", "contactType": c.get("type", "customer service"), "telephone": c.get("telephone"),
                              "email": c.get("email"), "areaServed": c.get("area_served"), "availableLanguage": c.get("languages")}
                             for c in d.get("contact_points", [])],
            "hasMerchantReturnPolicy": return_policy(d.get("return_policy"))}


def website(d):
    return {"@context": CTX, "@type": "WebSite", "@id": (d.get("url", "").rstrip("/") + "/#website") if d.get("url") else None,
            "url": d.get("url"), "name": d.get("name"), "alternateName": d.get("alternate_name"),
            "inLanguage": d.get("language"), "publisher": ref(d.get("publisher_id"))}


def localbusiness(d):
    hours = [{"@type": "OpeningHoursSpecification", "dayOfWeek": h["days"], "opens": h["opens"], "closes": h["closes"]}
             for h in d.get("hours", [])]
    geo = {"@type": "GeoCoordinates", "latitude": d["lat"], "longitude": d["lng"]} if d.get("lat") is not None and d.get("lng") is not None else None
    return {"@context": CTX, "@type": d.get("type", "LocalBusiness"), "@id": d.get("id"), "name": d.get("name"),
            "parentOrganization": ref(d.get("parent_id")), "url": d.get("url"), "image": d.get("image"),
            "telephone": d.get("telephone"), "email": d.get("email"), "priceRange": d.get("price_range"),
            "address": address(d.get("address")), "geo": geo, "openingHoursSpecification": hours,
            "areaServed": [{"@type": "Place", "name": a} for a in d.get("area_served", [])], "hasMap": d.get("map_url"),
            "sameAs": d.get("same_as")}


def return_policy(r):
    if not r:
        return None
    return {"@type": "MerchantReturnPolicy", "applicableCountry": r.get("country"),
            "returnPolicyCategory": enum(r.get("category", "MerchantReturnFiniteReturnWindow")),
            "merchantReturnDays": r.get("days"), "returnMethod": enum(r.get("method")),
            "returnFees": enum(r.get("fees")), "merchantReturnLink": r.get("link")}


def shipping(s):
    if not s:
        return None
    return {"@type": "OfferShippingDetails",
            "shippingRate": {"@type": "MonetaryAmount", "value": s.get("rate"), "currency": s.get("currency")},
            "shippingDestination": {"@type": "DefinedRegion", "addressCountry": s.get("country"), "addressRegion": s.get("regions")},
            "deliveryTime": {"@type": "ShippingDeliveryTime",
                             "handlingTime": {"@type": "QuantitativeValue", "minValue": s.get("handling_min"), "maxValue": s.get("handling_max"), "unitCode": "DAY"},
                             "transitTime": {"@type": "QuantitativeValue", "minValue": s.get("transit_min"), "maxValue": s.get("transit_max"), "unitCode": "DAY"}}}


def offer(o, seller_id=None):
    if not o:
        return None
    price = o.get("price")
    if price is not None:
        price = str(price).replace(",", "")
    moq = {"@type": "QuantitativeValue", "minValue": o["min_quantity"]} if o.get("min_quantity") else None
    return {"@type": "Offer", "url": o.get("url"), "price": price, "priceCurrency": o.get("currency"),
            "priceValidUntil": o.get("valid_until"), "availability": enum(o.get("availability"), AVAIL),
            "itemCondition": enum(o.get("condition", "NewCondition")), "seller": ref(seller_id),
            "eligibleQuantity": moq, "shippingDetails": shipping(o.get("shipping")),
            "hasMerchantReturnPolicy": return_policy(o.get("return_policy"))}


def product(d):
    gtin = d.get("gtin")
    gkey = f"gtin{len(gtin)}" if gtin and len(gtin) in (8, 12, 13, 14) else "gtin"
    return {"@context": CTX, "@type": "Product", "@id": d.get("id"), "name": d.get("name"), "image": d.get("images"),
            "description": d.get("description"), "sku": d.get("sku"), gkey: gtin, "mpn": d.get("mpn"),
            "brand": {"@type": "Brand", "name": d["brand"]} if d.get("brand") else None, "category": d.get("category"),
            "offers": offer(d.get("offer"), d.get("seller_id")),
            "aggregateRating": {"@type": "AggregateRating", "ratingValue": d["rating"]["value"], "reviewCount": d["rating"]["count"]} if d.get("rating") else None}


def service(d):
    return {"@context": CTX, "@type": "Service", "name": d.get("name"), "serviceType": d.get("service_type"),
            "description": d.get("description"), "provider": ref(d.get("provider_id")),
            "areaServed": [{"@type": "Place", "name": a} for a in d.get("area_served", [])],
            "offers": {"@type": "Offer", "price": d.get("price"), "priceCurrency": d.get("currency"), "description": d.get("price_description")} if d.get("price") or d.get("price_description") else None}


def article(d):
    authors = [{"@type": "Person", "name": a["name"], "url": a.get("url")} for a in d.get("authors", [])]
    return {"@context": CTX, "@type": d.get("type", "Article"), "headline": d.get("headline"), "description": d.get("description"),
            "image": d.get("images"), "datePublished": d.get("date_published"), "dateModified": d.get("date_modified"),
            "author": authors, "publisher": ref(d.get("publisher_id")), "mainEntityOfPage": d.get("url")}


def person(d):
    p = {"@type": "Person", "@id": d.get("id"), "name": d.get("name"), "jobTitle": d.get("job_title"), "url": d.get("url"),
         "image": d.get("image"), "description": d.get("description"), "worksFor": ref(d.get("works_for_id")) or ({"@type": "Organization", "name": d["works_for"]} if d.get("works_for") else None),
         "knowsAbout": d.get("knows_about"), "sameAs": d.get("same_as")}
    if d.get("profile_page", True):
        return {"@context": CTX, "@type": "ProfilePage", "mainEntity": p}
    p["@context"] = CTX
    return p


def breadcrumb(d):
    items = d.get("items", [])
    return {"@context": CTX, "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": it["name"], "item": it.get("url") if i < len(items) else it.get("url")}
        for i, it in enumerate(items, 1)]}


def video(d):
    return {"@context": CTX, "@type": "VideoObject", "name": d.get("name"), "description": d.get("description"),
            "thumbnailUrl": d.get("thumbnails"), "uploadDate": d.get("upload_date"), "duration": d.get("duration"),
            "contentUrl": d.get("content_url"), "embedUrl": d.get("embed_url")}


def faq(d):
    return {"@context": CTX, "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q["q"], "acceptedAnswer": {"@type": "Answer", "text": q["a"]}} for q in d.get("questions", [])]}


def event(d):
    loc = d.get("location") or {}
    location = {"@type": "VirtualLocation", "url": loc.get("url")} if loc.get("virtual") else \
               {"@type": "Place", "name": loc.get("name"), "address": address(loc.get("address"))}
    return {"@context": CTX, "@type": "Event", "name": d.get("name"), "description": d.get("description"),
            "startDate": d.get("start"), "endDate": d.get("end"), "eventStatus": enum(d.get("status", "EventScheduled")),
            "eventAttendanceMode": enum(d.get("attendance_mode", "OfflineEventAttendanceMode")),
            "location": location, "image": d.get("images"), "organizer": ref(d.get("organizer_id")),
            "offers": offer(d.get("offer"))}


def software(d):
    return {"@context": CTX, "@type": "SoftwareApplication", "name": d.get("name"), "operatingSystem": d.get("os"),
            "applicationCategory": d.get("category"), "description": d.get("description"),
            "offers": {"@type": "Offer", "price": str(d.get("price", "0")), "priceCurrency": d.get("currency", "USD")},
            "aggregateRating": {"@type": "AggregateRating", "ratingValue": d["rating"]["value"], "ratingCount": d["rating"]["count"]} if d.get("rating") else None}


BUILDERS = {"organization": organization, "website": website, "localbusiness": localbusiness, "product": product,
            "service": service, "article": article, "person": person, "breadcrumb": breadcrumb, "video": video,
            "faq": faq, "event": event, "software": software}
REQUIRED = {"organization": ["name", "url"], "website": ["name", "url"], "localbusiness": ["name", "address"],
            "product": ["name"], "service": ["name"], "article": ["headline"], "person": ["name"],
            "breadcrumb": ["items"], "video": ["name", "thumbnails", "upload_date"], "faq": ["questions"],
            "event": ["name", "start", "location"], "software": ["name"]}
NOTES = {"faq": "Note: FAQ rich results no longer appear in Google Search (since 2026-05-07). Use only for visible Q&A.",
         "product": "Note: merchant listings need offer.price + offer.currency; omit offer for price-on-request (don't invent prices)."}

EXAMPLES = {
    "product": {"id": "https://www.example.com/p/gloves-m#product", "name": "Nitrile Gloves, Size M, Box of 100",
                "images": ["https://www.example.com/img/gloves-1x1.jpg"], "description": "Powder-free nitrile gloves, 4 mil.",
                "sku": "GLV-M-100", "gtin": "8900000000000", "brand": "ExampleBrand", "seller_id": "https://www.example.com/#organization",
                "offer": {"url": "https://www.example.com/p/gloves-m", "price": "499.00", "currency": "INR", "availability": "InStock",
                          "min_quantity": 1,
                          "shipping": {"rate": "0", "currency": "INR", "country": "IN", "handling_min": 0, "handling_max": 1, "transit_min": 2, "transit_max": 5},
                          "return_policy": {"country": "IN", "days": 7, "method": "ReturnByMail", "fees": "FreeReturn"}}},
    "organization": {"name": "Example Industrial", "url": "https://www.example.com/", "logo": "https://www.example.com/logo.png",
                     "telephone": "+91-22-0000-0000", "address": {"street": "1 Example Rd", "city": "Mumbai", "region": "MH", "postal_code": "400001", "country": "IN"},
                     "same_as": ["https://www.linkedin.com/company/example"]},
    "localbusiness": {"type": "HardwareStore", "name": "Example – Pune", "parent_id": "https://www.example.com/#organization",
                      "address": {"street": "2 Example St", "city": "Pune", "postal_code": "411001", "country": "IN"},
                      "telephone": "+91-20-0000-0000", "lat": 18.52, "lng": 73.85,
                      "hours": [{"days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "opens": "09:30", "closes": "18:30"}],
                      "area_served": ["Pune", "Pimpri-Chinchwad"]},
    "breadcrumb": {"items": [{"name": "Home", "url": "https://www.example.com/"}, {"name": "Gloves", "url": "https://www.example.com/c/gloves"}, {"name": "Nitrile M"}]},
}


def build(kind: str, data: dict) -> dict:
    if kind not in BUILDERS:
        raise SystemExit(f"unknown type {kind}; choose from {sorted(BUILDERS)}")
    missing = [k for k in REQUIRED[kind] if not data.get(k)]
    if missing:
        raise SystemExit(f"{kind}: missing required input keys {missing} (try --example {kind})")
    return clean(BUILDERS[kind](data))


def to_script(obj: dict) -> str:
    return '<script type="application/ld+json">\n' + json.dumps(obj, indent=2, ensure_ascii=False) + "\n</script>\n"


def parse_set(pairs: list[str]) -> dict:
    out = {}
    for p in pairs:
        if "=" not in p:
            raise SystemExit(f"--set expects key=value, got {p!r}")
        k, v = p.split("=", 1)
        try:
            out[k] = json.loads(v)
        except json.JSONDecodeError:
            out[k] = v
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("type", nargs="?", choices=sorted(BUILDERS))
    ap.add_argument("--json", help="Input JSON file")
    ap.add_argument("--set", action="append", default=[], help="key=value (JSON values allowed)")
    ap.add_argument("--raw", action="store_true", help="Print JSON only")
    ap.add_argument("--example", choices=sorted(BUILDERS), help="Print an example input for a type")
    a = ap.parse_args(argv)
    if a.example:
        print(json.dumps(EXAMPLES.get(a.example, {k: "..." for k in REQUIRED[a.example]}), indent=2, ensure_ascii=False))
        return 0
    if not a.type:
        ap.error("type is required (or use --example TYPE)")
    data = json.loads(Path(a.json).read_text()) if a.json else {}
    data.update(parse_set(a.set))
    obj = build(a.type, data)
    if a.type in NOTES:
        print(NOTES[a.type], file=sys.stderr)
    sys.stdout.write(json.dumps(obj, indent=2, ensure_ascii=False) + "\n" if a.raw else to_script(obj))
    return 0


if __name__ == "__main__":
    sys.exit(main())
