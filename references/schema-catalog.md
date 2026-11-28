# Structured data catalog

Structured data (JSON-LD with the schema.org vocabulary) helps search engines and AI systems tie a page to an **entity** (your organization, a product, a person, a place) and makes some pages eligible for rich results. It is **not** a ranking shortcut. Google's AI guide says you don't need special schema for generative AI features, and warns against over-focusing on structured data. It also says markup must match the visible page text.

Verified 2026-11-29.

## Golden rules

1. **Truthful and visible:** every value must be visible to users on that page (or be plainly implied, like the URL). Invented ratings, prices or certifications are spam.
2. **JSON-LD in the HTML response**, not injected late by client JS (Google can read injected JSON-LD, most AI fetchers can't).
3. **One graph, stable `@id`s:** give your Organization and WebSite fixed IDs (`https://www.example.com/#organization`) and reference them from every page so all pages point to the same entities.
4. **Validate:** Rich Results Test for Google-supported types, the Schema Markup Validator for vocabulary, and `scripts/schema_validate.py` for match-with-visible-content checks.
5. **Rich results ≠ structured data.** Google keeps retiring rich-result features while still reading the markup for understanding.

## Status of commonly used types (Google, Nov 2026)

| Type | Google rich result? | Still worth marking up? |
|---|---|---|
| Organization / OnlineStore / LocalBusiness | Knowledge panel signals, logo, merchant policies | **Yes, every site** |
| WebSite | Site name | Yes (home page) |
| BreadcrumbList | Yes | Yes, for hierarchical sites |
| Product + Offer (merchant listing) | Yes (shopping panels, price, availability, shipping, returns) | **Yes, every product page** |
| ProductGroup (variants) | Yes | Yes, when variants exist |
| Review / AggregateRating | Yes, but only for products, recipes and some other types. **Self-serving reviews of your own business in LocalBusiness/Organization markup aren't eligible.** | Only with real, visible reviews |
| Article / BlogPosting / NewsArticle | Better title, date and image handling | Yes, for editorial content |
| Person (ProfilePage) | Profile results on forums and creator pages | Yes for author pages and portfolios |
| VideoObject | Yes (video results, key moments) | Yes, for any page with a main video |
| Event | Yes | Yes, if you run events |
| JobPosting | Yes | Yes, if you hire |
| SoftwareApplication | Yes | Yes for apps and SaaS |
| Recipe, Course list, Dataset, Q&A, DiscussionForumPosting | Various | When the content type matches |
| **FAQPage** | **No.** FAQ rich results stopped appearing in Google Search on 7 May 2026, after being limited to authoritative government and health sites in 2023. | Optional. It's harmless and still parsed for understanding, but don't expect a SERP feature. |
| **HowTo** | **No.** Retired in 2023. | Optional, for understanding only |
| Course Info, Claim Review, Estimated Salary, Learning Video, Special Announcement, Vehicle Listing, Book Actions | Phased out (June 2025 announcement) | Not for rich results |
| Speakable | Beta, limited to news publishers | Rarely |

## Templates

Replace every value with real data from the page. Generate them with `python scripts/schema_generator.py <type> --json input.json`.

### Organization (site-wide, usually on the home page)

```json
{
  "@context": "https://schema.org",
  "@type": "Organization",
  "@id": "https://www.example.com/#organization",
  "name": "Example Industrial Supplies Pvt Ltd",
  "alternateName": "Example Industrial",
  "url": "https://www.example.com/",
  "logo": "https://www.example.com/logo-512.png",
  "description": "Distributor of industrial consumables in western India.",
  "email": "sales@example.com",
  "telephone": "+91-22-0000-0000",
  "address": {"@type": "PostalAddress", "streetAddress": "…", "addressLocality": "Mumbai", "addressRegion": "MH", "postalCode": "400001", "addressCountry": "IN"},
  "sameAs": [
    "https://www.linkedin.com/company/example",
    "https://www.wikidata.org/wiki/Q000000",
    "https://www.youtube.com/@example"
  ],
  "vatID": "…",
  "foundingDate": "2015"
}
```

`sameAs` is the main entity-linking signal. List only profiles you control or that are authoritative about you (see `offsite-entity.md`). Use a more specific subtype when it fits: `OnlineStore`, `LocalBusiness` (and its subtypes), `ProfessionalService`, `NGO`, `EducationalOrganization`.

### WebSite (home page)

```json
{"@context":"https://schema.org","@type":"WebSite","@id":"https://www.example.com/#website",
 "url":"https://www.example.com/","name":"Example Industrial","alternateName":["Example"],
 "publisher":{"@id":"https://www.example.com/#organization"}}
```

The Sitelinks search box was retired in 2024, so a `SearchAction` is no longer needed for Google.

### Product with Offer (merchant listing)

```json
{
  "@context": "https://schema.org",
  "@type": "Product",
  "@id": "https://www.example.com/p/nitrile-gloves-m#product",
  "name": "Nitrile Examination Gloves, Size M, Box of 100",
  "image": ["https://www.example.com/img/gloves-m-1x1.jpg","https://www.example.com/img/gloves-m-4x3.jpg"],
  "description": "Powder-free nitrile gloves, 4 mil, blue.",
  "sku": "GLV-NIT-M-100",
  "gtin13": "8900000000000",
  "mpn": "NX-100-M",
  "brand": {"@type": "Brand", "name": "ExampleBrand"},
  "offers": {
    "@type": "Offer",
    "url": "https://www.example.com/p/nitrile-gloves-m",
    "priceCurrency": "INR",
    "price": "499.00",
    "priceValidUntil": "2027-03-31",
    "availability": "https://schema.org/InStock",
    "itemCondition": "https://schema.org/NewCondition",
    "seller": {"@id": "https://www.example.com/#organization"},
    "shippingDetails": {
      "@type": "OfferShippingDetails",
      "shippingRate": {"@type": "MonetaryAmount", "value": "0", "currency": "INR"},
      "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "IN"},
      "deliveryTime": {"@type": "ShippingDeliveryTime",
        "handlingTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": 1, "unitCode": "DAY"},
        "transitTime": {"@type": "QuantitativeValue", "minValue": 2, "maxValue": 5, "unitCode": "DAY"}}
    },
    "hasMerchantReturnPolicy": {
      "@type": "MerchantReturnPolicy",
      "applicableCountry": "IN",
      "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
      "merchantReturnDays": 7,
      "returnMethod": "https://schema.org/ReturnByMail",
      "returnFees": "https://schema.org/FreeReturn"
    }
  }
}
```

- Required for merchant listings: `name`, `image`, and `offers` with `price` and `priceCurrency`. Strongly recommended: `availability`, identifiers (`gtin*`/`mpn`), `brand`, `shippingDetails`, `hasMerchantReturnPolicy`.
- **Organization-level** shipping and return policies are now supported: put `hasMerchantReturnPolicy` (and the ShippingService markup) on Organization once, and override per Offer only for exceptions. You can also set them in Search Console or Merchant Center.
- B2B with minimum order quantities: use `eligibleQuantity` (`QuantitativeValue` with `minValue`), or `priceSpecification` with `eligibleQuantity`, and state the MOQ visibly on the page.
- Price on request: omit `offers` rather than inventing a price. The page then won't get merchant listing rich results, but Product markup still helps understanding.
- Keep the structured data, the visible page and the Merchant Center feed **identical** for price and availability. Mismatches cause disapprovals.

### LocalBusiness (each physical location or service-area business)

```json
{
  "@context": "https://schema.org",
  "@type": "HardwareStore",
  "@id": "https://www.example.com/locations/pune#place",
  "name": "Example Industrial – Pune",
  "parentOrganization": {"@id": "https://www.example.com/#organization"},
  "url": "https://www.example.com/locations/pune",
  "telephone": "+91-20-0000-0000",
  "address": {"@type": "PostalAddress", "streetAddress": "…", "addressLocality": "Pune", "postalCode": "411001", "addressRegion": "MH", "addressCountry": "IN"},
  "geo": {"@type": "GeoCoordinates", "latitude": 18.52, "longitude": 73.85},
  "openingHoursSpecification": [{"@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"], "opens": "09:30", "closes": "18:30"}],
  "areaServed": [{"@type": "City", "name": "Pune"}, {"@type": "City", "name": "Pimpri-Chinchwad"}],
  "hasMap": "https://maps.google.com/?cid=…"
}
```

The name, address and phone (NAP) must match the Google Business Profile exactly.

### Service (service businesses)

```json
{"@context":"https://schema.org","@type":"Service","name":"Industrial pump repair",
 "serviceType":"Pump repair and maintenance","provider":{"@id":"https://www.example.com/#organization"},
 "areaServed":{"@type":"State","name":"Maharashtra"},
 "offers":{"@type":"Offer","priceCurrency":"INR","price":"2500","description":"Inspection visit"}}
```

There's no Google rich result for Service. It's used for understanding only.

### Article / BlogPosting

```json
{"@context":"https://schema.org","@type":"BlogPosting","headline":"How to choose nitrile glove thickness",
 "image":["https://www.example.com/img/glove-thickness.jpg"],
 "datePublished":"2026-10-02T09:00:00+05:30","dateModified":"2026-11-20T11:00:00+05:30",
 "author":[{"@type":"Person","name":"Priya Sharma","url":"https://www.example.com/team/priya-sharma"}],
 "publisher":{"@id":"https://www.example.com/#organization"},
 "mainEntityOfPage":"https://www.example.com/blog/nitrile-glove-thickness"}
```

Change `dateModified` only on substantive edits. The author `url` should point to a real author page with credentials (and a `ProfilePage` + `Person` there).

### Person + ProfilePage (author pages, portfolios)

```json
{"@context":"https://schema.org","@type":"ProfilePage","mainEntity":{
  "@type":"Person","@id":"https://www.example.com/about#person","name":"Priya Sharma",
  "jobTitle":"Procurement engineer","worksFor":{"@id":"https://www.example.com/#organization"},
  "knowsAbout":["industrial safety","PPE standards"],
  "sameAs":["https://www.linkedin.com/in/…","https://github.com/…"]}}
```

### BreadcrumbList

```json
{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
 {"@type":"ListItem","position":1,"name":"Home","item":"https://www.example.com/"},
 {"@type":"ListItem","position":2,"name":"Gloves","item":"https://www.example.com/c/gloves"},
 {"@type":"ListItem","position":3,"name":"Nitrile gloves M"}]}
```

### VideoObject

```json
{"@context":"https://schema.org","@type":"VideoObject","name":"Fitting a pump seal","description":"…",
 "thumbnailUrl":["https://www.example.com/v/seal-thumb.jpg"],"uploadDate":"2026-09-01T08:00:00+05:30",
 "duration":"PT4M12S","contentUrl":"https://www.example.com/v/seal.mp4","embedUrl":"https://www.youtube.com/embed/…"}
```

### SoftwareApplication

```json
{"@context":"https://schema.org","@type":"SoftwareApplication","name":"ExampleApp","operatingSystem":"Web, iOS, Android",
 "applicationCategory":"BusinessApplication","offers":{"@type":"Offer","price":"0","priceCurrency":"USD"}}
```

## Common mistakes

- Marking up content that isn't on the page (FAQs hidden from users, fake ratings, reviews of your own business).
- Using several conflicting Organization blocks with different names or logos across templates.
- Invalid enumerations (`"availability": "in stock"` instead of the `https://schema.org/InStock` URL).
- Prices without currency, or with a currency symbol inside `price`.
- `dateModified` bumped automatically on every build.
- Plugins outputting duplicate graphs. Audit with `scripts/site_audit.py`.

## Sources

- Intro to structured data and general guidelines: https://developers.google.com/search/docs/appearance/structured-data/intro-structured-data, https://developers.google.com/search/docs/appearance/structured-data/sd-policies
- Search gallery (supported types): https://developers.google.com/search/docs/appearance/structured-data/search-gallery
- Merchant listing: https://developers.google.com/search/docs/appearance/structured-data/merchant-listing
- Return policy: https://developers.google.com/search/docs/appearance/structured-data/return-policy
- Shipping policy (organization level, Nov 2025): https://developers.google.com/search/blog/2025/11/more-ways-to-share-shipping
- Organization: https://developers.google.com/search/docs/appearance/structured-data/organization
- Local business: https://developers.google.com/search/docs/appearance/structured-data/local-business
- Review snippet eligibility: https://developers.google.com/search/docs/appearance/structured-data/review-snippet
- FAQ deprecation notice: https://developers.google.com/search/docs/appearance/structured-data/faqpage
- Simplifying search results (June 2025 deprecations): https://developers.google.com/search/blog/2025/06/simplifying-search-results
- Schema Markup Validator: https://validator.schema.org/ — Rich Results Test: https://search.google.com/test/rich-results
