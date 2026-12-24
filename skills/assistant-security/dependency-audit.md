# Dependency Audit

Check a package before it is added or updated, and analyze project dependencies for known vulnerabilities and supply chain risks.

## Before a package is added or updated

A new release that was hijacked has no CVE yet, so a clean scan does not clear it. Do these steps in this order, before any package code runs. The setting names were checked on 2026-12-24 for the versions given; confirm them for the installed version.

1. **Read the version's age.** Get the publish date of the version that would be installed, for example with `npm view <package> time --json`. The waiting time is the one in the project's configuration, otherwise three days; a tool's built-in default is not a project setting.
   - Below the waiting time, take the newest older version that fits, and tell the user both versions and the date. Comparing the new code with the previous release does not replace the wait.
   - A version that fixes a vulnerability affecting this project may skip the wait. The answer then says that the version is new and that the wait was skipped because of that fix.
2. **Resolve without running package code.**
   - npm: `npm install --package-lock-only`, or `--ignore-scripts`.
   - Python: allow wheels only, as with pip's `--only-binary :all:` or uv's `--no-build`. Without that, even `pip download` can run the build code of a source distribution. For a package that has no wheel, fetch the archive with a plain download and read its build files (`pyproject.toml`, `setup.py`, an in-tree build backend) first.
   - Without a lock file, compare the resolved list before and after, and say that nothing fixes the versions.
3. **Check every new entry, the transitive ones included.**
   - **Age:** the same waiting time applies. Where an entry is too new, pin an older version if the tool allows it (npm and pnpm `overrides`, a pip or uv constraint). An age setting for the command can cover all entries at once: npm 11.14 `min-release-age` (days), pnpm `minimumReleaseAge` (minutes), pip `--uploaded-prior-to`, uv `exclude-newer`. NuGet's `minPublishAgeHours` does not cover a restore, so check transitive packages there yourself. Name what was not checked.
   - **Code that runs at install or build:** npm lifecycle scripts (`hasInstallScript` in the lock file), a Python source distribution, `.props` and `.targets` files in a NuGet package. Read it, then allow it for that package only: in npm 11, install with `--ignore-scripts` and then run `npm rebuild <package>`; in npm 12, `npm approve-scripts <package>`; in pnpm, `allowBuilds`. In npm 11 a plain `npm install` or `npm ci` runs the scripts of every package, also when it is only a check afterwards.
   - **Source:** a dependency from Git, a URL or an unexpected registry skips the project's registry and its checks. Tell the user that this source is unusual and why it is acceptable, or ask, and fix it to a full commit or a checksum. A private package name must not be resolvable from a public registry.
   - **Lock file:** the difference contains only what this change explains.
4. **Install, and check how CI installs.** CI should use the mode that fails when the lock file and the manifest disagree (listed under "Check lock files" below). If a workflow runs `npm install` instead of `npm ci`, or the equivalent, tell the user.
5. **Report briefly.** Name the version, its date, any code that ran at install, and anything unusual. When every check passed, that is one line in the answer, with no audit report.

## When to audit
- Before a release
- After adding new packages
- Periodically (monthly recommended)
- When a major CVE is announced in your ecosystem

## Audit process

### Step 1: Use available relevant checks

Choose installed/repo-native tools for the dependency scope. The examples below are alternatives, not required installs. Network access or a lock-file install must stay within authorization; without it, use evidence already at hand, such as CI audit output, and report the check as not run.

**.NET:**
```bash
dotnet list package --vulnerable
dotnet list package --deprecated
dotnet list package --outdated
```

**Node.js:**
```bash
npm audit
npm outdated
```

**Python:**
```bash
pip-audit -r requirements.txt
pip list --outdated
```

`pip-audit` is a separate tool, not a pip command. Without `-r` or a project path it audits the active environment, not the project. It queries a vulnerability service, and resolving a requirements file is like installing it, so run it only within network authorization and only on requirements you would install.

### Step 2: Analyze each vulnerability

For each finding:
- **CVE ID**: The specific vulnerability
- **Package**: Which dependency
- **Severity**: CRITICAL / HIGH / MEDIUM / LOW
- **Exploitable in our context?**: Not all CVEs apply to every usage
- **Fix available?**: Is there a patched version?
- **Breaking changes?**: Will upgrading break anything?

### Step 3: Assess supply chain risk

For dependencies whose supply chain exposure matters to this scope:
- **Maintainer activity**: Last commit, release frequency
- **Bus factor**: How many active maintainers?
- **Download trend**: Growing, stable, or declining?
- **License**: Compatible with your project?
- **Alternatives**: If this dies, what's the replacement?

### Step 4: Check lock files
- Is the lock file committed? (package-lock.json, packages.lock.json, etc.)
- Does the lock file match the manifest? With authorization, run the package manager's own check, preferably in a disposable copy, because each one downloads packages and may run install scripts or package build logic:
  - npm: `npm ci` (deletes an existing `node_modules` first)
  - pnpm: `pnpm install --frozen-lockfile`
  - Yarn 2 and later: `yarn install --immutable`; Yarn 1: `yarn install --frozen-lockfile`
  - .NET with `packages.lock.json`: `dotnet restore --locked-mode`

  Without that authorization, compare the manifest and the lock file by reading them, and report the check as not run.
- Any unexpected changes in the lock file?

## Output format

```
DEPENDENCY AUDIT: [project name]
Date: [YYYY-MM-DD]
Ecosystem: [.NET / Node / Python]

VULNERABILITIES
| Package | Version | CVE | Severity | Exploitable? | Fix |
|---------|---------|-----|----------|-------------|-----|
| ...     | ...     | ... | ...      | ...         | ... |

DEPRECATED
- [package] — deprecated since [date], replace with [alternative]

SUPPLY CHAIN RISKS
- [package]: [concern — e.g., single maintainer, no releases in 2 years]

ACTIONS
- [ ] Upgrade [package] to [version] (fixes CVE-XXXX)
- [ ] Replace [deprecated package] with [alternative]
- [ ] Monitor [risky package] for maintainer changes
```
