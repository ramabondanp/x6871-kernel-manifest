---
# SPDX-License-Identifier: GPL-2.0-only
name: find-fixes
description: >-
  Determine the bug-introducing commit and return a verified Fixes tag for
  an out-of-tree X6871 kernel module fix. Use when preparing or reviewing
  bug-fix patches, drafting their commit messages, or checking an existing
  Fixes tag.
---

<!--
Adapted from Sasha Levin's Linux kernel agents branch
(https://git.kernel.org/pub/scm/linux/kernel/git/sashal/linux.git,
commit afe85438baf9). Modified for X6871 OOT kernel modules on 2026-11-27.
-->

# Determine a Fixes tag

Inspect and report only. Do not edit files or create commits. Identify
the failure, its trigger and the affected code. Trace that defect alone.

## Select the affected history

1. Use the requested [kernel profile](../../../README.md#profil-kernel)
   and its [documentation](../../../docs/README.md). Follow the
   [branch rules](../../../AGENTS.md#8-repo-cabang-dan-backup) for the
   device or vendor repository receiving the fix. Keep frozen profiles
   read-only.
2. Read the module project's `revision` in the profile manifest. If it
   names a branch, check that branch against the profile plan. For a
   pinned SHA, check `dest-branch` for the target branch and `upstream`
   for the source ref. A detached checkout alone cannot identify the
   target branch.
3. For a reported build, identify the actual module commit from its build
   records. If the selected variant uses a lock file such as `full.lock`,
   check the commit and tree for the affected repository. The minimum
   manifest pin, a locked build and the current branch tip can differ.

## Verify the introduction

- Check `git rev-parse --is-shallow-repository`. A shallow boundary cannot
  establish the origin. Report missing history when it prevents verification.
- Treat `git blame`, existing `Fixes:` tags and bisection as leads. Follow
  renames, moves, file splits, mechanical porting changes and refactors.
- Verify that each candidate belongs to the target branch in the same
  module repository with `git merge-base --is-ancestor <candidate> <target>`.
  For a specific build, also check ancestry against its module commit.
  Exclude commits found only on another branch, in a donor repository or
  in GKI `common`. Mention relevant upstream context in the body.
- Compare the candidate with each parent, including every parent of a
  merge. Explain what worked before and what broke afterward. Check for
  reverts and reintroductions.
- Distinguish the import, the defect's introduction and a later change
  that made it reachable. Give a reachability change its own tag only
  when independently justified. If the defect was already present in the
  initial donor import, say so without inventing a mainline anchor.

## Report the result

Extract the ID and subject directly from each verified commit in the
affected module repository.

    git log -1 --abbrev=12 --format='Fixes: %h ("%s")' <commit>

Return the verified `Fixes:` lines, the supporting evidence and the
candidates rejected. If the origin is uncertain, return no tag and
explain which evidence is missing.
