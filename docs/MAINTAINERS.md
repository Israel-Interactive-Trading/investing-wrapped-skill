# Maintainers guide

## Set up the official repository (one time, by Inter-IL)

1. Create a GitHub organization owned by Inter-IL, for example `inter-il`, with a company email. Verify the domain `inter-il.com` in the organization settings, so GitHub shows the "Verified" badge.
2. Require two-factor authentication for every member (Organization settings > Authentication security).
3. Create the public repository `investing-wrapped-skill` and push this folder to it.
4. Protect the `main` branch: require a pull request, one approving review from a code owner, and the `tests` check to pass. Block force pushes and deletion.
5. Allow only tags that start with `v` to trigger releases, and restrict who can create them (Settings > Rules > Tag rulesets).
6. Keep GitHub Actions on "Allow only actions created by GitHub", because the workflows use only `actions/*`.
7. Turn on secret scanning and push protection, and Dependabot alerts for GitHub Actions.
8. Add the organization's brand: avatar from `skills/investing-wrapped/assets/brand/fav.png`, description, and a link to www.inter-il.com.

## Release a version

1. Update `CHANGELOG.md`.
2. Run `python3 tests/test_wrapped.py`.
3. Merge to `main`, then create a tag, for example `v1.0.0`. The `release` workflow runs the tests, builds `investing-wrapped.zip`, `investing-wrapped.skill` and `SHA256SUMS.txt`, and publishes them as a GitHub release with build provenance.
4. Link the website article to `https://github.com/Israel-Interactive-Trading/investing-wrapped-skill/releases/latest`.

The archive is reproducible: building the same commit twice gives the same SHA-256.

## Change contact details

Edit `skills/investing-wrapped/assets/brand/info.json`. `show_on_page` lists which fields appear on the page, as plain text.

## Rules

- Never commit real account data, screenshots of real pages or account numbers. Tests use the synthetic account in `tests/fake_ibkr.py`.
- Keep `scripts/wrapped.py` on the Python standard library only, Python 3.9 or later, so it runs in every assistant's sandbox.
- The page must stay self-contained: no external URLs in `src` or `href`, no network calls, no browser storage, and no JavaScript. The tests enforce this.
- Before a release, run `node tools/audit_nojs.js <page.html>` on a rendered page. It opens the page with JavaScript turned off, the way chat apps' file viewers show it, on a phone and a desktop size, and checks every scene, chart and tap.
- Legal text on the page (`LEGAL` in `wrapped.py`) changes only with legal approval.
