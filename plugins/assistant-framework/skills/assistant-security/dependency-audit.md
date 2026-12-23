# Dependency Audit

Analyze project dependencies for known vulnerabilities and supply chain risks.

## When to use
- Before a release
- After adding new packages
- Periodically (monthly recommended)
- When a major CVE is announced in your ecosystem

## Process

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
