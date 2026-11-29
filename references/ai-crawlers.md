# AI crawlers, fetchers and access policy

Being visible in AI answers starts with letting the right bots in. Every major vendor now separates **training** crawlers from **search/index** crawlers and **user-triggered** fetchers. Blocking one does not block the others, and blocking a search bot removes you from that assistant's answers.

Verified against vendor documentation on 2026-11-29. User-agent names change, so re-check the sources before you ship a policy.

## 1. Who's who

| Vendor | Token (robots.txt) | Role | Honours robots.txt? | If you block it |
|---|---|---|---|---|
| Google | `Googlebot` | Search index. AI Overviews and AI Mode are built on it. | Yes | You disappear from Google Search **and** Google's AI features |
| Google | `Google-Extended` | Token only (no crawler of its own). Controls Gemini training and grounding in some non-Search Google systems. | Yes | No effect on Google Search or AI Overviews |
| Google | `Google-Agent` | User-triggered agent browsing on a person's behalf | Generally **no** (user-triggered) | — |
| OpenAI | `OAI-SearchBot` | ChatGPT search index | Yes | Not shown in ChatGPT search answers. Navigational links may still appear. |
| OpenAI | `GPTBot` | Model training | Yes | Excluded from future training only |
| OpenAI | `ChatGPT-User` | Fetches a page when a user's chat needs it | **May not apply**. OpenAI says robots.txt rules may not apply to user-initiated actions. | Unreliable as a control |
| Anthropic | `Claude-SearchBot` | Claude search index | Yes | Lower visibility and accuracy in Claude search results |
| Anthropic | `ClaudeBot` | Model training | Yes (also honours `Crawl-delay`) | Excluded from future training |
| Anthropic | `Claude-User` | Fetches a page when a Claude user asks | Yes | Claude can't fetch your pages for users |
| Perplexity | `PerplexityBot` | Perplexity search index (Perplexity says it isn't used for training) | Yes | Not surfaced in Perplexity search |
| Perplexity | `Perplexity-User` | User-requested fetches | Generally **no** | — |
| Microsoft | `bingbot` | Bing index, which also grounds Copilot and several partner AI products | Yes | Lost from Bing, Copilot and Bing-grounded assistants |
| Apple | `Applebot` | Siri, Spotlight and Safari suggestions | Yes | Lost from Apple surfaces |
| Apple | `Applebot-Extended` | Token only. Controls Apple AI training on Applebot data. | Yes | Training opt-out only |
| Meta | `meta-externalagent` | Training plus AI indexing for Meta AI | Yes | — |
| Meta | `meta-externalfetcher` | User-requested fetches | May not | — |
| Amazon | `Amazonbot` | Alexa / Amazon AI answers and training | Yes | — |
| Common Crawl | `CCBot` | Open dataset used by many AI labs for training | Yes | Training opt-out across many downstream models |
| ByteDance | `Bytespider` | Training | Poorly documented | — |

**Key point:** for visibility, the bots that matter are **Googlebot, bingbot, OAI-SearchBot, Claude-SearchBot, Claude-User, PerplexityBot and Applebot**. Training bots (GPTBot, ClaudeBot, Google-Extended, Applebot-Extended, CCBot, meta-externalagent) are a separate **business/licensing decision**. Blocking them does not remove you from AI search today.

## 2. Choose a policy (record it as an ADR)

| Policy | When | Search bots | Training bots |
|---|---|---|---|
| **A. Maximum visibility** (default for businesses that want to be found) | Commerce, services, portfolios, docs, SaaS | Allow | Allow |
| **B. Visible but not trained on** | Publishers, original research, paid content, IP-sensitive work | Allow | Disallow |
| **C. Private / staging** | Staging, intranets, gated apps | Disallow all, and also use auth plus `noindex` | Disallow |

Templates (or generate with `python scripts/generate.py robots --policy visible-no-training --sitemap https://www.example.com/sitemap.xml`):

**A. Maximum visibility**

```txt
User-agent: *
Disallow: /cart
Disallow: /checkout
Disallow: /account
Disallow: /search
Allow: /

Sitemap: https://www.example.com/sitemap.xml
```

**B. Visible in AI search, opted out of training**

```txt
# Search / answer engines: allowed
User-agent: Googlebot
User-agent: bingbot
User-agent: OAI-SearchBot
User-agent: Claude-SearchBot
User-agent: Claude-User
User-agent: PerplexityBot
User-agent: Applebot
User-agent: DuckDuckBot
Disallow: /cart
Disallow: /checkout
Disallow: /account
Allow: /

# Training: disallowed
User-agent: GPTBot
User-agent: ClaudeBot
User-agent: Google-Extended
User-agent: Applebot-Extended
User-agent: CCBot
User-agent: meta-externalagent
User-agent: Bytespider
User-agent: Amazonbot
Disallow: /

# Everyone else
User-agent: *
Disallow: /cart
Disallow: /checkout
Disallow: /account
Allow: /

Sitemap: https://www.example.com/sitemap.xml
```

Remember: a crawler obeys only the most specific group that names it, so **repeat shared Disallow lines in every group**. Several `User-agent` lines may share one group.

## 3. The silent killers (check every time)

1. **CDN / WAF bot blocking.** Cloudflare, Akamai, Vercel, Netlify, Wix, Shopify and security plugins can block or challenge bots *regardless of robots.txt*. Cloudflare offers one-click AI-bot blocking and a managed robots.txt that **prepends Disallow rules** to yours. Since 15 Sep 2026, new Cloudflare domains block Training and Agent crawlers by default on pages that show ads, while Search crawlers stay allowed. Check the dashboard (Security → Bots / AI Crawl Control) and fetch `/robots.txt` from outside to see what is actually served.
2. **JS-only content.** Most AI fetchers don't run JavaScript. Use SSR/SSG for anything you want quoted (see `technical-seo.md` §6).
3. **Geo or cookie walls, interstitials and login gates** in front of public content.
4. **Rate limiting** that returns 429/403 to bursts from bot IP ranges.
5. **robots.txt 5xx**, which makes some bots treat the site as fully disallowed.
6. **`nosnippet`, `max-snippet:0` or `data-nosnippet`** set too broadly. In Google these restrict what AI features can show.

**Auditing from cloud IPs gets rate-limited.** Live testing on a Wix site behind Cloudflare (Nov 2026) showed a GitHub Actions runner getting HTTP 429 after roughly 5–10 quick requests, including for a normal browser user agent. That says something about the *auditor's* IP reputation, not about how verified Googlebot or OAI-SearchBot IPs are treated. The tools mark such runs **INCONCLUSIVE** instead of reporting defects. Crawl slowly (`--delay 8`), run bot checks before a crawl, and confirm real bot access in logs or in Search Console / Bing URL Inspection.

Test with `python scripts/bot_access.py https://www.example.com/key-page`. It fetches the page as each AI user agent and compares the status, final URL, size and whether the H1 and JSON-LD are present against a normal browser fetch. **User-agent spoofing can't prove that the real bot's IPs get through your WAF.** For that, check server or CDN logs for verified bot hits.

## 4. Verifying real bots in logs

Anyone can spoof a user-agent string. Verify by IP:

- Google: reverse DNS to `googlebot.com` / `google.com`, or match the published JSON ranges (common crawlers, special crawlers, user-triggered fetchers, user-triggered agents).
- OpenAI: `https://openai.com/searchbot.json`, `https://openai.com/gptbot.json`, and the ChatGPT-User list.
- Anthropic: `https://claude.com/crawling/bots.json`. Anthropic notes that **IP blocking may not reliably opt you out**, because a blocked bot can't read robots.txt.
- Perplexity: `https://www.perplexity.ai/perplexitybot.json`, `https://www.perplexity.ai/perplexity-user.json`.
- Bing: reverse DNS to `search.msn.com`.

`scripts/log_analyzer.py` (PR C) classifies AI-bot hits from access logs.

## 5. Preference signals beyond robots.txt (emerging)

- **Content Signals** (Cloudflare): `Content-Signal: search=yes, ai-input=yes, ai-train=no` lines in robots.txt. It's a declaration of preference, not enforcement, and adoption by AI vendors varies.
- **IETF aipref**: Anthropic says that from 30 Oct 2026 it recognises a machine-readable "no AI training" preference based on the IETF aipref draft. A ClaudeBot rule in robots.txt still takes priority for its path.
- **TDMRep / EU TDM opt-out**: a rights reservation for EU text-and-data-mining law. This is a legal question, so involve counsel.

Treat these as additions to robots.txt, never replacements.

## 6. llms.txt, Markdown copies and "AI files"

- **Google Search ignores them.** Its generative-AI optimization guide lists llms.txt and other "special" markup or Markdown files as things you don't need. They won't help or hurt your Search visibility.
- **Observed usage is near zero for AI search.** Ahrefs' study of 137k domains found 97% of llms.txt files got no requests in May 2026.
- **Where it can help:** documentation and developer-facing sites, where coding agents and IDE tools do read `/llms.txt`, and Lighthouse runs an experimental agent-readiness audit for it.
- **Policy:** optional, cheap, low priority. Ship it for docs and developer sites (generate with `scripts/generate.py llms-txt`). For everything else, spend the time on HTML, internal links, sitemaps and content. Never put information in it that isn't also on the public HTML page.

## 7. Google-specific controls

- AI Overviews and AI Mode are controlled by **Googlebot** directives. There is no separate opt-out bot. To limit what is shown, use `nosnippet`, `data-nosnippet`, `max-snippet` or `noindex`.
- Google-Extended does **not** remove you from AI Overviews.
- Google is rolling out a **Search Console toggle** that lets site owners choose whether their site appears in and grounds generative AI features (AI Overviews, AI Mode, AI Overviews in Discover). It started with a subset of UK sites in June 2026. Check whether it has reached your property and record the setting in the ADR.

## Sources

- OpenAI crawlers: https://developers.openai.com/api/docs/bots
- Anthropic crawlers: https://support.claude.com/en/articles/8896518
- Perplexity crawlers: https://docs.perplexity.ai/guides/bots
- Google crawlers and user-triggered fetchers: https://developers.google.com/crawling/docs/crawlers-fetchers/google-user-triggered-fetchers
- Google AI features: https://developers.google.com/search/docs/appearance/ai-features
- Google generative AI optimization guide: https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
- Google Search Console AI control announcement (3 Jun 2026): https://blog.google/products-and-platforms/products/search/new-opportunities-control-and-insights-for-website-owners/
- Cloudflare managed robots.txt and Content Signals: https://developers.cloudflare.com/bots/additional-configurations/managed-robots-txt/
- Cloudflare default change (15 Sep 2026): https://www.helpnetsecurity.com/2026/07/02/cloudflare-ai-crawler-controls/
- Apple: https://support.apple.com/en-us/119829
- Meta: https://developers.facebook.com/docs/sharing/webmasters/web-crawlers
- llms.txt usage study (Ahrefs, 2026): https://ahrefs.com/blog/llmstxt-study/
