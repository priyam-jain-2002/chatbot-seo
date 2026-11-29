"""Plant six realistic SEO/GEO defects into a copy of the e2e Astro shop (the "before" state)."""
import sys
from pathlib import Path

DEFECTS = {
    # 1. sitemap integration removed -> robots points at a sitemap that doesn't exist
    "astro.config.mjs": [('  integrations: [sitemap()],\n', '  integrations: [],\n')],
    # 2. robots.txt blocks ChatGPT search and drops the Sitemap line
    "public/robots.txt": [("Allow: /\n\nSitemap: https://www.example-shop.test/sitemap-index.xml\n",
                           "Allow: /\n\nUser-agent: OAI-SearchBot\nDisallow: /\n")],
    # 3. product JSON-LD without currency or image (seen on a real store)
    "src/components/productSchema.js": [("    image: [new URL(p.image, site).href],\n", ""), ('      priceCurrency: "INR",\n', "")],
    # 4. every product page shares one title
    "src/pages/products/[slug].astro": [("title={`${p.name} | Example Shop`}", 'title="Product | Example Shop"')],
    # 5. stray noindex on the shop page
    "src/pages/shop.astro": [('<Base title="Shop Facility', '<Base robots="noindex" title="Shop Facility')],
    # 6. About content rendered client-side only
    "src/pages/about.astro": [("  <h1>About Example Shop</h1>\n", '  <div id="app"></div>\n  <script>document.getElementById("app").innerHTML = "<h1>About Example Shop</h1>";</script>\n  <!--\n'),
                              ("predictable delivery windows across Gurugram, Delhi and Noida.</p>\n", "predictable delivery windows across Gurugram, Delhi and Noida.</p>\n  -->\n")],
}


def break_site(root: Path) -> None:
    for rel, edits in DEFECTS.items():
        f = root / rel
        s = f.read_text(encoding="utf-8")
        for old, new in edits:
            if s.count(old) != 1:
                raise SystemExit(f"defect anchor not found once in {rel}: {old[:50]!r}")
            s = s.replace(old, new)
        f.write_text(s, encoding="utf-8")


if __name__ == "__main__":
    break_site(Path(sys.argv[1]))
