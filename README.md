# Shared GitHub Actions

Use a release SHA and a version comment for every external reference.
The library provides reusable jobs, composite setup actions and caller
templates. The caller owns trigger selection, permissions and deployments.
See the [contract](docs/specs/active/ci/01-library.md).

## Installation

Use a trusted local checkout of this project. Keep a private JSON mapping
of approved repository names to numeric IDs outside consumer repositories.
Review the repository's origin, authorship, required checks, existing workflows
and deployment dependencies before enrolling it. Select a clean feature
branch based on the latest default branch. From the consumer root, run

```sh
python3 "$LIB/scripts/workflows.py" plan --inventory "$INVENTORY" --repo "$REPO" --version "$VERSION"
python3 "$LIB/scripts/workflows.py" install --inventory "$INVENTORY" --repo "$REPO" --version "$VERSION" --apply
```

Supply a published vX.Y.Z release. Optional --stack values are java-gradle
(Temurin 25), python-django (Python 3.13, requirements.txt) and node-ci
(Node 22 with npm ci, typecheck, lint, test and build scripts). Compare
these assumptions against the actual project. Keep custom triggers local.

Additional opt-in stacks require a release containing these templates.
Detection is a hint only. Choose one profile with `--stack` after checking its requirements.
The Python profiles install no third-party dependencies. The shell check assumes Bash.

| Stack | Requirements and behavior |
|---|---|
| `node-test` | Node 24, npm ci and npm test |
| `node-build` | Node 24, npm ci and npm run build |
| `python-unittest` | Python 3.13 standard library tests under tests/ |
| `python-compile` | Python 3.13 syntax check of tracked Python files |
| `java-maven` | Temurin 21 and ./mvnw --batch-mode verify |
| `shell-syntax` | Bash syntax check of tracked .sh files |
| `docs-links` | Advisory Markdown and HTML link report |

Templates use GitHub's template format with an extra release placeholder.
Only the installer resolves that placeholder on personal accounts.

Audit and plan print managed diffs. Verify and drift also fail on drift.
Update and rollback change existing managed pins to the specified release
with --apply. Review custom callers separately. To remove initial adoption,
revert its merge in a reviewed PR. The CLI never pushes or merges.
Enable one GitHub Actions updater per repository. Confirm hosted job names
and check failures before retiring previous checks.

## Development

Run actionlint, ruby actions/validate/pins.rb, ruby tests/test_pins.rb,
python3 -m unittest discover -s tests and gitleaks git --redact.
Test setup action changes at a published commit before updating workflow
references. Avoid self-referential release pins. Do not move published tags.
Review permission changes manually. Do not pass credentials to untrusted jobs.
Use full-history and current-tree scans before releasing. Use narrowly
reviewed historical fingerprints for confirmed synthetic fixtures only.

Dependency review preserves the existing high-severity and license policy.
Review compound SPDX expressions manually because upstream deny-list matching may miss them.

## Security review before adoption

The baseline uses built-in Gitleaks rules and ignores inline suppressions. PR
exceptions come from the base commit. Push and scheduled jobs use the committed
fingerprints at HEAD. Keep stricter project-specific scans alongside this job.
Review changes to callers and exceptions as security-sensitive. A PR can edit
its own caller, so the check alone cannot enforce review of that caller.

Record and compare triggers, jobs, commands, runtime versions, thresholds,
artifacts, required check names and app IDs before and after adoption. Also
compare each deployment's event guards, environment approvals, credential
references, OIDC claims and token permissions. Stop on an unexplained change.
Keep privileged steps in the consumer. Do not inherit secrets. Do not run
untrusted PR code in jobs with deployment credentials or write permissions.
Check badges and links, review summaries and inline threads. Verify deployments
on an approved event without printing credentials or publishing a test release.

## Web quality jobs

Call diff-coverage.yml and new-code-standards.yml on pull requests with the
project's Node version as a string input named `version`. Both need a root
npm lockfile. The coverage job runs Vitest and scripts/check-diff-coverage.mjs
with an 80% new-file threshold. Standards runs scripts/check-new-code.mjs on
the PR head. Both pass the actual base and head SHAs to the project scripts.
Link checking stays advisory. validate-renovate.yml checks the repository
configuration at .github/renovate.json in strict mode without a global config.
These jobs need only read access to repository contents.

## Stryker

Use `actions/stryker` after a full-history checkout and npm ci on Node 24+
with StrykerJS 10. Keep the project thresholds and ordered production globs
in stryker.config.mjs. The action tests entire changed files on pull requests,
including additions and rename destinations. Deleted files and excluded paths
have no targets. Scheduled and manual runs exercise the full configured scope.
Keep report upload in the caller. Use a read-only job without secrets.

### PR size labels

Call `.github/workflows/pr-size.yml` from `pull_request` with only
`pull-requests: write`. Restrict the caller to same-repository branches and
exclude Dependabot. No checkout or inherited secrets are needed. GitHub may
suppress runs on conflicting PRs. Treat labels as advisory.

The workflow counts additions plus deletions across the whole PR. The lower
bounds for XS, S, M, L and XL are 0, 20, 100, 400 and 1,000 lines. Only these
five size labels are managed. Large changes emit a warning.
