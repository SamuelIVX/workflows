#!/usr/bin/env bash
# Exercise the real runner in a disposable consumer with a known surviving mutant.
set -euo pipefail
runner="$PWD/actions/stryker/run.mjs"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
git init -q
git config user.name fixture
git config user.email fixture@example.invalid
printf '{"private":true}\n' > package.json
npm install --ignore-scripts --no-audit --no-fund @stryker-mutator/core@10.2.0
printf 'node_modules/\nreports/\n.stryker-tmp/\n' > .gitignore
cat > stryker.config.mjs <<'JS'
export default {
  mutate: ["./src/**/*.js", "!./src/**/*.test.js"],
  testRunner: "command", commandRunner: { command: "node test.cjs" },
  coverageAnalysis: "off", concurrency: 1, reporters: ["json"],
  thresholds: { high: 100, low: 90, break: 80 }
};
JS
mkdir -p 'src/[id]'
echo 'module.exports = 42 + 1;' > src/old.js
echo 'require("node:assert").equal(require("./src/old.js"), 43);' > test.cjs
git add .
git commit -qm base
export GITHUB_EVENT_NAME=pull_request
PR_BASE=$(git rev-parse HEAD)
export PR_BASE
git mv src/old.js src/renamed.js
echo 'require("node:assert").equal(require("./src/renamed.js"), 43);' > test.cjs
echo 'module.exports = 1 + 1;' > src/example.test.js
git add .
git commit -qm rename
PR_HEAD=$(git rev-parse HEAD)
export PR_HEAD
node "$runner"
node -e 'require("node:assert").deepEqual(Object.keys(require("./reports/mutation/mutation.json").files), ["src/renamed.js"])'
PR_BASE=$PR_HEAD node "$runner" | grep 'No changed files'
if PR_BASE=bad node "$runner" >invalid.log 2>&1; then exit 1; fi
PR_BASE=$PR_HEAD
echo 'module.exports = 2 + 2;' > 'src/[id]/new file.js'
git add src
git commit -qm uncovered
PR_HEAD=$(git rev-parse HEAD)
if node "$runner"; then exit 1; fi
node -e 'require("node:assert").deepEqual(Object.keys(require("./reports/mutation/mutation.json").files), ["src/[id]/new file.js"])'
if GITHUB_EVENT_NAME=schedule node "$runner"; then exit 1; fi
node -e 'require("node:assert").equal(Object.keys(require("./reports/mutation/mutation.json").files).length, 2)'

PR_BASE=$PR_HEAD
echo 'module.exports = 1;' > 'src/{a,b}.js'
git add src
git commit -qm ambiguous
PR_HEAD=$(git rev-parse HEAD)
if node "$runner" > ambiguous.log 2>&1; then exit 1; fi
grep 'Cannot safely target' ambiguous.log
