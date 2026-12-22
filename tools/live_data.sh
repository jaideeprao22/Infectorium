#!/usr/bin/env bash
# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
# Data that refreshes several times a day lives on the live-data branch, so saving it does not redeploy the website.
#   live_data.sh restore              put the newest live files into this checkout
#   live_data.sh save "message" path  save the given files or folders to the live-data branch
set -euo pipefail
B=live-data
git fetch -q --depth=1 origin "+refs/heads/$B:refs/remotes/origin/$B"
if [ "$1" = restore ]; then
  git ls-tree -r --name-only "origin/$B" | grep -E '^(site/data|countries)/' | while read -r f; do
    mkdir -p "$(dirname "$f")"; git show "origin/$B:$f" > "$f"; done
  exit 0
fi
msg="$2"; shift 2
D=$(mktemp -d)
for try in 1 2 3 4 5; do
  git fetch -q --depth=1 origin "+refs/heads/$B:refs/remotes/origin/$B"
  git worktree add -q -f --detach "$D/w" "origin/$B"
  for p in "$@"; do if [ -e "$p" ]; then cp -r --parents "$p" "$D/w/"; fi; done
  git -C "$D/w" add -A
  if git -C "$D/w" diff --cached --quiet; then echo "No change"; git worktree remove --force "$D/w"; exit 0; fi
  git -C "$D/w" commit -q -m "$msg"
  if git -C "$D/w" push -q origin "HEAD:refs/heads/$B"; then echo "Saved to $B"; git worktree remove --force "$D/w"; exit 0; fi
  git worktree remove --force "$D/w"; sleep $((try * 5))
done
echo "Could not save to $B"; exit 1
