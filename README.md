# Nineteen Point Two

Static GitHub Pages site for Nineteen Point Two Limited, an independent founder-led business by Ben Cooper. The current public direction is defined by [the operating doctrine](docs/19.2-operating-doctrine.md). The site connects the founder, [writing](https://thebiggerquestions.substack.com/) and the independent products [WAIA](https://waia.co.uk/), [Outside Clarity](https://outsideclarity.co.uk/) and [Orbit](https://myfamilyorbit.uk/).

## Site structure

Each route is a root or nested `index.html`. Shared presentation is in `assets/css/site.css`; Gloock and Libre Franklin are self-hosted in `assets/fonts/` with their OFL notices. The custom domain remains in `CNAME`. GitHub Pages serves the site without a build step.

The indexable routes are `/`, `/about/`, `/products/`, `/writing/`, `/contact/` and the seven legal routes listed in `sitemap.xml`. Former product and insight routes remain static, `noindex` redirect pages. In particular, `/revenue-review/` leads to `/products/`; it is no longer promoted. Static redirects do not send HTTP 301 responses.

The seven legal pages retain their existing substantive text and policy dates. Cloudflare Web Analytics remains the only website analytics script. Public product links lead to their own sites. No forms, CMS or backend run here.

## Working in this repository

Read [Codex instructions](docs/codex-instructions.md), [context](docs/context.md), [decisions](docs/decisions.md) and [next steps](docs/next-steps.md). Keep the parent site distinct from product repositories. Do not republish WAIA insights or obsolete WAIA legal text here.

Run `python3 scripts/validate_site.py` and `git diff --check` before a PR. A local static server such as `python3 -m http.server 8781` supports browser checks. `node scripts/measure-performance.mjs` can measure local Chromium timing when Chrome is installed. Merge and deployment require owner approval.
