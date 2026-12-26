#!/usr/bin/env bash
# Test the scanner's real commit range behavior with synthetic values.
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
git init -q -b main
git config user.name Test
git config user.email test@example.invalid
git commit --allow-empty -qm initial
base=$(git rev-parse HEAD)
git switch -qc feature
printf 'token = "ghp_%s"\n' "$(openssl rand -hex 18)" > sample
git add sample
git commit -qm fixture
git switch -q main
git merge -q --no-ff feature -m merge
for range in HEAD "$base..HEAD"; do
  result=0
  gitleaks git --redact --log-opts="--diff-merges=combined $range" . || result=$?
  test "$result" = 1
done
git checkout -q "$base"
gitleaks git --redact --log-opts="--diff-merges=combined HEAD" .
