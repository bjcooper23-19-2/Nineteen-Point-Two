# Nineteen Point Two

Static GitHub Pages site for Nineteen Point Two Limited, an independent founder-led business by Ben Cooper. The current public direction is defined by [the operating doctrine](docs/19.2-operating-doctrine.md). The site connects the founder, [writing](https://thebiggerquestions.substack.com/) and the independent products [WAIA](https://waia.co.uk/), [Outside Clarity](https://outsideclarity.co.uk/) and [Orbit](https://myfamilyorbit.uk/).

## Site structure

Each route is a root or nested `index.html`. Shared presentation is in `assets/css/site.css`; Gloock and Libre Franklin are self-hosted in `assets/fonts/` with their OFL notices. The custom domain remains in `CNAME`. GitHub Pages serves the site without a build step.

The indexable routes are `/`, `/about/`, `/products/`, `/writing/`, `/contact/` and the seven legal routes listed in `sitemap.xml`. Former product and insight routes remain static, `noindex` redirect pages. In particular, `/revenue-review/` leads to `/products/`; it is no longer promoted. Static redirects do not send HTTP 301 responses.

The seven legal pages retain their existing substantive text and policy dates. Cloudflare Web Analytics remains the only website analytics script. Public product links lead to their own sites. No forms, CMS or backend run here.

## Working in this repository

Read [Codex instructions](docs/codex-instructions.md), [context](docs/context.md), [decisions](docs/decisions.md) and [next steps](docs/next-steps.md). Keep the parent site distinct from product repositories. Do not republish WAIA insights or obsolete WAIA legal text here.

Run `python3 scripts/validate_site.py` and `git diff --check` before a PR. A local static server such as `python3 -m http.server 8781` supports browser checks. `node scripts/measure-performance.mjs` can measure local Chromium timing when Chrome is installed. Merge and deployment require owner approval.

## Latest writing

The public [Substack RSS feed](https://thebiggerquestions.substack.com/feed) supplies the newest article on Home and up to six on Writing in reverse publication order. The publication and archive links work before the first successful refresh. Pages contain static HTML and local covers. Readers do not load Substack scripts or images.

The Latest writing workflow tests on relevant PRs without pushing. On merge of the workflow or generator, manual dispatch on main, and twice daily at 06:23 and 18:23 UTC it refreshes the two marked regions. A changed result is staged on automation/latest-writing for a protected pull request. Static validation and a merge are required to publish. Merge with a merge commit or delete the merged branch after squashing. No Substack login, API key or paid runner is required. Repository policy prohibits Actions from creating pull requests. Use the link in the job summary to open the PR, check the generated text and covers, wait for Static validation and merge. Pending branch changes are never overwritten. If protection or inactivity blocks it, check Actions and the latest Pages build before retrying. Scheduled times are approximate.

Keep hand edits outside the latest markers. Run these checks in a clean checkout:

```sh
python3 -m unittest discover -s scripts -p test_writing.py
python3 scripts/writing.py
python3 scripts/validate_site.py
git diff --check
```

A failed or empty feed leaves the published pages intact. A missing cover permits a text preview. Only article metadata and bounded excerpts are included. For a withdrawal, refresh the feed and check that the post and unused cover have disappeared from the current site. Like other commits, older revisions remain in Git history.
