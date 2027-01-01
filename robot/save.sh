#!/usr/bin/env bash
# Saves changes made by the robot back to the repository.
set -e
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add -A -- "${@:2}"
git diff --cached --quiet && exit 0
git commit -qm "$1"
for n in 1 2 3; do git pull -q --rebase --autostash && git push -q && exit 0; sleep 5; done
exit 1
