#!/bin/sh
# the sources of every part, each at its commit, laid in $STREET_WORK/src (nothing of the repository is changed)
set -e
cd "$(dirname "$0")"; repo=$(git rev-parse --show-toplevel); work=${STREET_WORK:-$HOME/street_work}
python3 -c "
from common import *
print('\n'.join(sorted({b + ' ' + c for b, c, *_ in list(PARTS.values()) + list(OTHERS.values())})))" | while read -r branch commit; do
  d=$work/src/$commit; [ -d "$d/tools" ] && continue
  git -C "$repo" cat-file -e "$commit" 2>/dev/null || git -C "$repo" fetch -q origin "claude/$branch"
  mkdir -p "$d"; git -C "$repo" archive "$commit" tools/world | tar x -C "$d"; ln -sfn "$repo/assets" "$d/assets"; echo "$branch $commit"
done
