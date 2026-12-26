#!/usr/bin/env bash
# Test the scanner's real commit range behavior with synthetic values.
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
scan="$work/scan.sh"
ruby -ryaml -e 'puts YAML.safe_load(File.read(".github/workflows/gitleaks.yml")).fetch("jobs").fetch("check").fetch("steps").last.fetch("run").split(%q{cd "$GITHUB_WORKSPACE"}).fetch(1)' > "$scan"
mkdir "$work/checkout"
cd "$work/checkout"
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

# Exercise the actual reusable workflow body after the verified tool download.
git checkout -q main
export RUNNER_TEMP="$work/tools" GITHUB_WORKSPACE="$PWD" EVENT=pull_request BASE="$base"
mkdir "$RUNNER_TEMP"
ln -s "$(command -v gitleaks)" "$RUNNER_TEMP/gitleaks"
printf '[extend]\nuseDefault = true\ndisabledRules = ["github-pat", "generic-api-key"]\n' > .gitleaks.toml

git add .gitleaks.toml
git commit -qm policy
expect_finding() {
  local result=0
  bash -eo pipefail "$scan" > "$RUNNER_TEMP/log" 2>&1 || result=$?
  test "$result" = 1
  grep -Eq 'leaks found: [1-9][0-9]*' "$RUNNER_TEMP/log"
}
export HEAD
HEAD=$(git rev-parse HEAD)
expect_finding

# A PR cannot exempt a historical finding or silence a working-tree finding.
printf '%s:sample:github-pat:1\n' "$(git rev-list --reverse HEAD -- sample | head -1)" > .gitleaksignore
echo 'sample:github-pat:1' >> .gitleaksignore
git add .gitleaksignore
git commit -qm exceptions
HEAD=$(git rev-parse HEAD)
expect_finding
# Once approved, both history and working tree honor these fingerprints.
BASE="$HEAD"
bash -eo pipefail "$scan" > "$RUNNER_TEMP/log" 2>&1
git checkout -q "$base"
BASE="$base"
printf 'token = "ghp_%s" # gitleaks:allow\n' "$(openssl rand -hex 18)" > sample
printf 'sample:github-pat:1\n' > .gitleaksignore
HEAD="$base"
expect_finding

# A clean PR with no changed commits still passes both scans.
printf 'clean\n' > sample
bash -eo pipefail "$scan" > "$RUNNER_TEMP/log" 2>&1
