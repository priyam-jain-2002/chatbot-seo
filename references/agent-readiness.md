# Agent readiness: letting AI agents use your site

AI agents are moving from *reading* the web to *acting* on it: comparing products, booking, filling forms, checking out. Google's AI guide now has an agentic-experiences section. It says browser agents may analyse screenshots, inspect the DOM and read the accessibility tree, and it points to web.dev's agent-friendly guidance and the Universal Commerce Protocol. This is an emerging area. Treat these items as **low-cost hygiene now, protocols later**.

Verified 2026-11-29.

## 1. How agents see a page

Per web.dev, agents perceive a site three ways: **screenshots** (vision models), **raw HTML** and the **accessibility tree**. Clean signals in all three help agents and human users alike, since nearly every item below is also an accessibility best practice.

## 2. Checklist (works today, no new standards)

- **Semantic, native controls:** `<button>`, `<a href>`, `<select>`, `<input type>`, `<form>`. Avoid clickable `<div>`s and custom widgets that have no ARIA roles.
- **Every input has a visible `<label>`** (or `aria-label`), the right `type` (`email`, `tel`, `number`, `date`) and the right `autocomplete` token (`name`, `email`, `postal-code`, `organization`…).
- **Stable, descriptive names:** button text says what it does ("Add to cart", "Request quote"), not "Submit" or an icon with no accessible name.
- **State in the DOM:** selected variant, price, stock status, cart count, errors. Use text and ARIA (`aria-live` for updates), not just colour or images.
- **No surprises:** avoid hover-only menus, modals that trap focus, auto-advancing carousels, infinite scroll without URLs, and CAPTCHAs on non-sensitive flows (keep them where abuse prevention needs them).
- **Deep-linkable states:** product variants, filters and search results reachable by URL.
- **Predictable flows:** a short checkout or quote path with clear steps, visible totals including tax and shipping before the final step, and clear error messages next to fields.
- **Machine-readable facts on the page:** price, currency, availability, MOQ, delivery areas and lead times in text plus `Product`/`Offer` JSON-LD (see `schema-catalog.md`).
- **Policies as pages:** shipping, returns, warranty, terms and privacy, each linked from the footer and marked up where supported.
- **Bot management:** don't hard-block user-triggered agents (`Google-Agent`, `ChatGPT-User`, `Claude-User`, `Perplexity-User`) on public browsing paths if you want agent-driven customers. Rate-limit instead of blocking. Keep authentication, payment and account actions behind normal user confirmation.
- **Audit:** Lighthouse accessibility, an axe scan, Chrome DevTools' accessibility tree, and Chrome's agent-readiness tooling ("Chrome DevTools for agents", experimental Lighthouse agentic audits).

## 3. Emerging protocols (watch, adopt when relevant)

| Protocol | What | Status (Nov 2026) | Who should care |
|---|---|---|---|
| **WebMCP** | Proposed web standard: a page declares "tools" (functions with schemas) that in-browser agents can call instead of clicking around | Chrome early preview | Web apps with complex flows (booking, configurators, dashboards) |
| **UCP (Universal Commerce Protocol)** | Google-led open standard for agentic commerce: product discovery, checkout, discounts, fulfilment, identity linking. Works with A2A, AP2 and MCP. | UCP-powered checkout available to select US merchants in AI Mode and Gemini | Ecommerce. Watch Merchant Center for eligibility in your country. |
| **AP2 (Agent Payments Protocol)** | Secure agent-initiated payments | Early | Payments and checkout owners |
| **MCP server for your data** | Expose catalogue, availability or docs as an MCP server for assistants that support connectors | Mature in developer tooling | SaaS, docs, B2B catalogues |
| **NLWeb** (Microsoft) | Natural-language query endpoint over your schema.org data | Open source, early | Content-heavy and catalogue sites |
| **llms.txt** | Markdown index for LLM tools | Read mainly by coding agents (see `ai-crawlers.md` §6) | Docs and developer sites |
| **web-bot-auth** | Cryptographic signatures that identify agent traffic (Google-Agent is experimenting with it) | Draft | Bot-management configuration |

Record each adoption decision as an ADR. **Don't block launch on these.** The checklist in §2 delivers most of the value.

## 4. Safety for site owners

- Agents act for users, but your site still owns consent, authentication, payment confirmation and fraud controls. Never let an agent bypass the explicit confirmation of an order or payment.
- Log and monitor agent traffic separately (user-agent plus verified IP ranges).
- Price and availability shown to agents must equal what humans see. Anything else is cloaking.

## Sources

- Generative AI optimization guide (agentic experiences): https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
- Build agent-friendly websites (web.dev): https://web.dev/articles/ai-agent-site-ux
- Introduction to agents (web.dev): https://web.dev/articles/ai-agents
- Chrome agent-ready toolkit (Jun 2026): https://developer.chrome.com/blog/agent-ready-toolkit
- WebMCP: https://developer.chrome.com/docs/ai/webmcp
- Universal Commerce Protocol: https://developers.google.com/universal-commerce-protocol, https://support.google.com/merchants/answer/16837055
- Google user-triggered fetchers (Google-Agent): https://developers.google.com/crawling/docs/crawlers-fetchers/google-user-triggered-fetchers
- HTML autocomplete tokens: https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#autofill
