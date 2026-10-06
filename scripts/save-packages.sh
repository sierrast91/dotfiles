#!/usr/bin/env bash
# Snapshot the explicitly installed packages on THIS machine into packages/.
# Run before wiping/reinstalling, then commit + push.
set -euo pipefail
cd "$(dirname "$0")/.."

pacman -Qqen > packages/pacman.txt   # official repos
pacman -Qqem > packages/aur.txt      # AUR / foreign

echo "Saved $(wc -l < packages/pacman.txt) repo and $(wc -l < packages/aur.txt) AUR packages."
echo "Now: git add packages && git commit -m 'Update package list' && git push"
