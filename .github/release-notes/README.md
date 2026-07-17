# GitHub Release Notes (drafts)

These files are ready-to-use bodies for this repo's GitHub Releases page,
one per tagged version — sourced from [`CHANGELOG.md`](../../CHANGELOG.md)
but written in GitHub's release-notes style (concise, link-friendly,
no version headers since GitHub shows those separately).

| File | Tag | Use for |
|---|---|---|
| `v1.0.0.md` | `v1.0.0` | Initial release — synthetic seed dataset only |
| `v1.1.0.md` | `v1.1.0` | Real hotels added for Nairobi, Diani, Maasai Mara |
| `v2.0.0.md` | `v2.0.0` | Live scraping via Overpass API + optional Geoapify |

## Option A — paste manually

1. Push the tags: `git push origin --tags`
2. On GitHub: **Releases → Draft a new release → choose an existing tag**
3. Paste the matching file's contents into the description box
4. Replace `<org>/<repo>` in the "Full Changelog" link with your actual repo path

## Option B — publish with the GitHub CLI

Requires [`gh`](https://cli.github.com/) installed and authenticated
(`gh auth login`), and the tags already pushed:

```bash
git push origin --tags
bash scripts/publish_github_releases.sh
```

This creates all three releases in order from the files in this folder.
