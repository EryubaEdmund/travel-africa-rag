#!/usr/bin/env bash
# Publish GitHub Releases for v1.0.0, v1.1.0, and v2.0.0 from the drafted
# release notes in .github/release-notes/, using the GitHub CLI.
#
# Prerequisites:
#   - gh (GitHub CLI) installed: https://cli.github.com/
#   - gh auth login
#   - git remote "origin" pointing at your GitHub repo
#   - tags already pushed: git push origin --tags
#
# Usage:
#   bash scripts/publish_github_releases.sh
#
# Safe to re-run: skips any release that already exists.

set -euo pipefail

NOTES_DIR=".github/release-notes"

declare -A TITLES=(
  [v1.0.0]="v1.0.0 — Initial Release: Manually Curated Seed Dataset"
  [v1.1.0]="v1.1.0 — Real Hotels Added for Nairobi, Diani, Maasai Mara"
  [v2.0.0]="v2.0.0 — Live Scraping via OpenStreetMap Overpass API"
)

if ! command -v gh &> /dev/null; then
  echo "ERROR: GitHub CLI ('gh') not found. Install it from https://cli.github.com/" >&2
  exit 1
fi

for tag in v1.0.0 v1.1.0 v2.0.0; do
  notes_file="${NOTES_DIR}/${tag}.md"
  if [ ! -f "$notes_file" ]; then
    echo "WARNING: $notes_file not found, skipping $tag" >&2
    continue
  fi

  if gh release view "$tag" &> /dev/null; then
    echo "-> Release $tag already exists, skipping."
    continue
  fi

  echo "-> Creating release $tag ..."
  gh release create "$tag" \
    --title "${TITLES[$tag]}" \
    --notes-file "$notes_file" \
    $([ "$tag" = "v1.0.0" ] && echo --latest=false)
done

echo "Done. View releases with: gh release list"
