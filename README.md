# .github
Organization profile and reusable workflows

## 📚 Available Reusable Workflows

This repository contains shared workflows that can be used across all `devops-actions` repositories:

### 🚀 Release Automation
**Workflow**: `time-for-new-release.yml`  
**Purpose**: Automatically detect when it's time to release a new version and create a detailed issue

**Features**:
- Detects changes to the action since the last release, and ignores docs, tests, workflows and (for Node actions) `package.json` and lockfile changes that are not shipped
- Generates categorized changelog
- Keeps one open GitHub issue with release information: updates it on every run and closes older duplicates
- Generates SBOM files for security
- Supports configurable commit thresholds

📖 **Documentation**: [Release Automation Guide](./docs/RELEASE-AUTOMATION.md)  
⚡ **Quick Start**: [5-Minute Setup](./docs/RELEASE-AUTOMATION-QUICKSTART.md)

### 🔏 Release with SBOM and attestations
**Workflow**: `rw-release-attestation.yml`  
**Purpose**: Publish an action's GitHub release with SBOMs and [artifact attestations](https://docs.github.com/en/actions/security-for-github-actions/using-artifact-attestations)

**Features**:
- Runs on the pushed tag; creates the release as a draft, uploads the files, verifies them and then publishes (works with immutable releases)
- Attaches a `git archive` of the tag, `action.yml` and the files the action runs from (`runs.main`/`pre`/`post` or the `Dockerfile`)
- Attaches SPDX and CycloneDX SBOMs (Syft) of the tagged source
- Build provenance attestation for every asset, SBOM attestation for the archive and action files
- Verifies all attestations, and the downloaded release assets, before publishing

**Usage** (in a workflow triggered by `push: tags: ['v*']`):
```yaml
jobs:
  release:
    permissions:
      contents: write       # create the release and upload its assets
      id-token: write       # Sigstore keyless signing for the attestations
      attestations: write   # store the attestations
    uses: devops-actions/.github/.github/workflows/rw-release-attestation.yml@<sha> # main
    # with:
    #   extra-files: |       # optional extra committed files to attach and attest
    #     dist/licenses.txt
```

**Verifying a release file** (the signer is this reusable workflow, so pass `--signer-workflow`):
```shell
gh attestation verify <file> --repo devops-actions/<repo> \
  --signer-workflow devops-actions/.github/.github/workflows/rw-release-attestation.yml
```

### 🔢 Version check
**Workflow**: `rw-version-check.yml`  
**Purpose**: Check that a repo only uses full version tags, after a release is published

**Features**:
- Every version tag is a full version like `v1.2.3`. Moving tags like `v1` or `v1.2` are reported
- Every version has a published, immutable release
- The highest version is marked as the latest release
- `first-major` skips older major versions, for example from before immutable releases were turned on

**Usage** (in the workflow that publishes the release):
```yaml
jobs:
  version-check:
    needs: release
    permissions:
      contents: read
    uses: devops-actions/.github/.github/workflows/rw-version-check.yml@<sha> # vX.Y.Z
    with:
      first-major: 3
```

### 🛡️ Secure inputs scan
**Workflow**: `secure-inputs.yml`  
**Purpose**: Scan the event payload for hidden Unicode, injection patterns and other attack vectors with [secure-action-inputs](https://github.com/devops-actions/secure-action-inputs)

**Usage** (in a workflow triggered by `pull_request`, `issues` and `issue_comment`):
```yaml
jobs:
  scan:
    permissions:
      contents: read
      issues: write          # post the result as a comment
      pull-requests: write   # post the result as a comment
    uses: devops-actions/.github/.github/workflows/secure-inputs.yml@<sha> # vX.Y.Z
    # with:
    #   ignore: |            # optional, for known false positives
    #     rule:homoglyph field:pull_request.title
```

| Input | Default | Description |
|-------|---------|-------------|
| `ignore` | _(empty)_ | Findings to ignore, one entry per line: `rule:<name>`, `field:<path>`, or both. See [Ignoring findings](https://github.com/devops-actions/secure-action-inputs#ignoring-findings). Never build this value from event data |

| Output | Description |
|--------|-------------|
| `findings-count` | Total number of findings: blocking plus warning, without ignored findings |
| `blocking-count` | Number of blocking findings. The scan fails when this is higher than 0 |
| `warning-count` | Number of warnings |
| `ignored-count` | Number of findings suppressed by `ignore` |
| `highest-severity` | `blocking`, `warning`, `none`, or `unknown` when the payload could not be scanned |

The outputs are also set when the scan fails. Use `if: always()` on the job that reads them, for example with `needs.scan.outputs.blocking-count`.

### 🏷️ Issue/PR Tagging
**Workflow**: `issue-pr-tag.yml`  
**Purpose**: Automatically tag team members in issues or pull requests

### 🔍 OpenSSF Scorecard
**Workflow**: `rw-ossf-scorecard.yml`  
**Purpose**: Run security scorecards on repositories

### ✅ Dependency Review
**Workflow**: `dependency-review.yml`  
**Purpose**: Review dependency changes in pull requests

### 🤖 Dependabot Auto-Approve
**Workflow**: `approve-dependabot-pr.yml`  
**Purpose**: Automatically approve Dependabot PRs

### 🔎 Action Linting
**Workflow**: `actionlint.yml`  
**Purpose**: Lint GitHub Actions workflow files

### 📦 Actions Dependencies
**Workflow**: `actions-dependencies.yml`  
**Purpose**: Track and manage action dependencies

## 🤝 Contributing

To add or modify reusable workflows:
1. Create/edit the workflow in `.github/workflows/`
2. Add appropriate documentation
3. Update this README
4. Test in a repository before rolling out

## 📄 License

See [LICENSE.md](LICENSE.md)
