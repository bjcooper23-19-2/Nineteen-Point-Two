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

Update the site on request after a post goes public on [The Bigger Questions?](https://thebiggerquestions.substack.com/). Home shows the newest post. Writing lists up to six in reverse date order. Both pages use static HTML and local covers. There is no scheduled refresh.

### Prepare an update

Start a branch from current `main`. Run the following commands in a clean checkout.

```sh
python3 -m unittest discover -s scripts -p test_writing.py
python3 scripts/writing.py
python3 scripts/validate_site.py
git add index.html writing/index.html assets/writing/
git diff --cached --check
git diff --cached --stat
```

If Substack challenges the request, save the [public RSS feed](https://thebiggerquestions.substack.com/feed) as XML in a browser outside the repository. Replace the second command with `python3 scripts/writing.py --feed-file /path/to/feed.xml`. Use a fresh, complete public feed. The generator still tries to download missing covers and allows text-only previews if unavailable. Never commit the feed.

Check the published link, dates, excerpts and covers on both pages, including any removals. Keep edits outside the generated markers. If anything changed, commit the staged files, push the branch and open a pull request. Wait for Static validation and owner approval before merging. Check the Pages build and both live pages afterwards.

### Optional GitHub refresh

In Actions, select **Latest writing**, then **Run workflow** on `main`. Only a manual run requests the feed. Pull requests run offline checks. A failed or empty feed leaves the existing site intact.

A changed result goes to `automation/latest-writing`. Use the link in the run summary to open the pull request. The job cannot open or merge it and will leave a pending update untouched. Use a merge commit or delete the merged branch after squashing so a later manual run can use the branch again.
