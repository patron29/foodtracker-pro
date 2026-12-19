---
name: dependency-upgrade
description: Upgrades third-party dependencies safely, one risk level at a time, including security patches, major-version migrations and lockfile repair. Use when asked to update, upgrade or bump packages, fix audit or vulnerability warnings, or respond to a dependency security advisory.
---

# Upgrade dependencies

An upgrade changes code you did not write and cannot fully read. The method
is to change little at a time, so that when something breaks you know which
upgrade did it.

## Steps

1. **Start clean.** Create a branch from the default branch. Run every gate
   first and record the results: you need to know what was already failing
   before you change anything (rule AC-13).
2. **See what is outdated and what is vulnerable.** Use the package
   manager's own commands for listing outdated packages and for auditing.
   Read the output; note each advisory's severity and whether the vulnerable
   code is actually reachable in this project.
3. **Sort the upgrades into three groups** and do them in this order, each
   as its own commit:
   - **Security fixes.** Take the smallest version that fixes the advisory.
   - **Patch and minor updates.** These should be compatible; do them
     together, but separately from the first group.
   - **Major updates.** One package per commit. Each is a small project.
4. **For every major update, read before upgrading.** Open the package's
   changelog and migration guide for every version between the one
   installed and the one you are moving to. List the breaking changes that
   touch code in this repository by searching for each affected API.
5. **Upgrade with the package manager**, never by editing the lockfile by
   hand. Commit the manifest and the lockfile together.
6. **Read the lockfile diff.** Look for anything you did not ask for: a new
   package, a changed source, a package that jumped several major versions
   as a side effect. A surprising new dependency is a reason to stop.
7. **Run every gate after each group**, with the `verify-change` skill. A
   passing test suite is necessary but not sufficient: also exercise the
   code paths that use the upgraded package.
8. **If something breaks**, fix the calling code to match the new version.
   Do not pin back silently, do not delete the failing test, and do not add
   a type suppression to get past it (rule AC-12). If it cannot be fixed
   now, revert that one upgrade and record why.
9. **Audit again** and record what is left, with the reason each remaining
   advisory is not fixed (no patch exists, a fix needs a major upgrade
   planned separately, the vulnerable path is not used).
10. **Add a changelog line** for anything an operator would notice: a raised
    minimum runtime version, a security fix, a changed behaviour (DOC-09).

## What to be suspicious of

- **A package you have never heard of** appearing in the lockfile, or one
  whose name is a near-miss of a popular package.
- **Install scripts.** A package that runs code at install time can do
  anything your account can. Check before allowing a new one.
- **A very recent release** of a widely used package, hours old. Waiting a
  few days costs little unless it fixes a vulnerability that is being
  exploited.
- **Force flags.** An option that overrides the package manager's refusal
  (peer dependency conflicts, integrity mismatches) hides a real problem.
- **Version ranges in CI.** Actions and base images are pinned to an exact
  commit or digest, with the version in a comment (SEC-15).

## Report

```text
Before: <gate results> ; <n> advisories (<by severity>)

Upgraded
- security: <package> a.b.c -> a.b.d (<advisory id>)
- minor/patch: <n> packages
- major: <package> a -> b — breaking changes handled: <list>

Not upgraded, and why: <package — reason> | none
Lockfile: <anything unexpected> | only what was asked for
After: <gate results> ; <n> advisories remaining (<why each remains>)
```

## Do not

- Do not upgrade everything in one commit.
- Do not edit a lockfile by hand or delete it to make an error go away.
- Do not add an override or resolution that forces a version without a
  comment saying which advisory it answers and when it can be removed.
- Do not merge or deploy the upgrade without the owner's go-ahead.
