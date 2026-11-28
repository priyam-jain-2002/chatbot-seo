# Images and video

Google's AI guide notes that generative AI search features "can bring in relevant images and video". Following image and video SEO best practice already optimizes for those features. Media is also a separate discovery surface (Google Images, Lens, YouTube, video results).

Verified 2026-11-29.

## Images

| Do | Why |
|---|---|
| Use `<img src>` or `<picture>` in HTML. Never put important images only in CSS backgrounds. | Crawlers index `img` elements |
| Write descriptive `alt` text: say what the image shows, in context. Use empty `alt=""` for purely decorative images. | Accessibility, image search, AI understanding |
| Use descriptive file names (`nitrile-gloves-blue-box-100.jpg`) | A weak but real signal |
| Put the image near the relevant text, with a caption where useful | Context for understanding |
| Use modern formats (AVIF/WebP with fallback), responsive `srcset`/`sizes`, explicit `width`/`height` | Core Web Vitals (LCP, CLS) |
| Lazy-load below-the-fold images only. Give the LCP image `fetchpriority="high"`. | Speed |
| Use high-resolution product images: multiple angles, 1:1, 4:3 and 16:9 crops in Product schema | Merchant listings, Google Images |
| Set `max-image-preview:large` (meta robots) unless you have a reason not to | Large previews in Discover and results |
| Use an image sitemap (`image:image`) for images on JS-heavy pages or CDN hosts | Discovery |
| Keep images crawlable: don't block the image CDN in robots.txt, and use a stable URL per image | Indexing |
| Set `og:image` per page (1200×630) | Link previews in chat apps and social networks |

Original photography beats stock. It's distinctive and can be used as evidence (product in use, facility, team), which supports trust signals.

## Video

1. **One main video per page**, placed prominently, on a page dedicated to it (a watch page) if you want video results.
2. **Crawlable embed:** `<video>`, `<iframe>` or `<object>` in the HTML. Don't require a click before the player loads its metadata.
3. Add **`VideoObject` JSON-LD** (name, description, thumbnailUrl, uploadDate, duration, contentUrl or embedUrl) or a video sitemap. Use `Clip` or `SeekToAction` markup for key moments.
4. **Thumbnail:** a stable URL in a crawlable format.
5. **Transcript or captions** on the page. Text is what AI systems can quote.
6. **YouTube:** keyword-informed title and description, chapters (timestamps), captions, a link to the page, and an end screen. YouTube videos appear in Google results and AI answers on their own.
7. Self-hosted: allow `Googlebot-Video` and don't block the media host.

## Sources

- Image SEO best practices: https://developers.google.com/search/docs/appearance/google-images
- Image sitemaps: https://developers.google.com/search/docs/crawling-indexing/sitemaps/image-sitemaps
- Video SEO best practices: https://developers.google.com/search/docs/appearance/video
- Video structured data: https://developers.google.com/search/docs/appearance/structured-data/video
- Generative AI optimization guide (images and video section): https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
