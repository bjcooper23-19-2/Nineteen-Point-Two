# Next steps

## Before owner approval

- Review the founder-led pages at 320, 390, 768, 1024, 1440 and 1920 CSS px and at 200% zoom with the local Gloock and Libre Franklin files loaded.
- Confirm keyboard access, contrast, focus, internal links, external product destinations, legal readability and static redirects.
- Run `python3 scripts/validate_site.py`, CI and `git diff --check`. Treat any unavailable browser or network check as an explicit PR limitation.
- Review the PR's supporting page defaults and legal-page visual treatment. Do not merge until owner approval.

## After an approved release

- Verify deployed pages, fonts, portrait, analytics, sitemap, legal routes and legacy redirects. Static redirects are not HTTP 301s.
- Submit the updated sitemap to Search Console and request indexing of the new pages. Check the old routes for expected redirects.
- Recheck field performance after enough traffic is available. Continue the separate WAIA seller/operator collateral work and product-specific backlogs in their own scopes.

After publishing on Substack, follow the manual update in the README. Check the article PR, the resulting Pages build and the newest article on Home and Writing. Confirm the article, archive and subscription destinations. Check the five main pages' social images.
