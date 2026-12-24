---
# SPDX-License-Identifier: GPL-2.0-only
name: commit-message
description: >-
  Write, rewrite, or review commit messages for the X6871 kernel manifest, common fork and
  out-of-tree module repositories following project conventions. Use when
  committing changes, drafting patch descriptions, or checking commit message
  style and checkpatch compliance.
---

<!--
Adapted from Sasha Levin's Linux kernel agents branch
(https://git.kernel.org/pub/scm/linux/kernel/git/sashal/linux.git,
commit d19a42b5d636). Modified for X6871 manifest and OOT modules on 2026-11-27.
-->

# Write a commit message

Follow the [commit rules](../../../AGENTS.md#4-commit-checkpatch-dan-push).
Commit the changes the user asked for once their checks pass. Do not
commit when asked only to draft, review or analyze. Use a new commit for
follow-up corrections. Amend pushed commits only on explicit request.
Local commits that have not been pushed may be corrected.

## Choose the format

Use the repository receiving the change and the scope of the diff. Check
the [profile and branch rules](../../../AGENTS.md#8-repo-cabang-dan-backup)
when working across repositories. Wrap the subject and body at about
72 columns.

- **Manifest (`x6871-kernel-manifest`)** — Write in Indonesian. Use
  `<version>:` only for changes specific to that kernel version. Mention
  the version at most once in the subject. For shared topics, use a
  prefix such as `docs:`, `tools:`, `manifest:` or `agents:`.
- **Device and vendor modules (`alps-kernel_device_modules` and
  `alps-vendor_mediatek_kernel_modules`)** — Write in English using Linux
  kernel style (`subsystem: summary`). Omit port version prefixes and
  suffixes. Keep build and test status, including pending checks, out of
  both module repositories' commit messages. Record it in the manifest's
  `docs/<version>/STATUS.md` and the final report.

## Android Common Kernel

For the common fork, read the target kernel's README.md first. Write in
English. Preserve the original subject after the prefix, author, author
date, message and verified trailers. Prefer the corresponding LTS commit
when applicable. Check mainline membership and inspect the actual diff.
A matching stable patch ID alone can miss whitespace changes.

| Source | Unchanged | Adapted |
|---|---|---|
| Linux mainline | `UPSTREAM:` | `BACKPORT:` |
| Non-rebasing maintainer branch pending mainline | `FROMGIT:` | `BACKPORT: FROMGIT:` |
| Pending LKML submission | `FROMLIST:` | `BACKPORT: FROMLIST:` |
| Local Android policy or feature | `ANDROID:` | `ANDROID:` |

- Keep `(cherry picked from commit <full-sha>)` for mainline. For
  FROMGIT include the source URL and branch after the SHA inside the
  parentheses. Describe adaptations in brackets below the origin.
- FROMLIST needs a lore.kernel.org Link and an Android Bug. Never use
  it for rejected patches. Explain adaptations for list patches too.
- Keep the original ACK classification on ACK imports. Use one valid
  Gerrit Change-Id per change. Keep it for revisions of the same review.
  Retain a prior ID as Original-Change-Id for a distinct review.
- Include assigned Android bugs. ACK requires a Bug for new Android
  features. A fork-only ANDROID change with no assigned ticket may omit
  Bug locally. Flag this exception before Gerrit submission. Never
  invent IDs. Use verified Fixes for Android-specific bug fixes.
- Preserve generated revert text and explain the reason and adjustments.
  Review reverts and merges separately from linear patch series.

Before pushing each new linear series, run from the manifest root:

```bash
python3 tools/check-common-commits.py "$common" "$base" "$tip"
```

Use the parent of the first new patch as base, including after a rewrite.
For shallow history add `--sources DIR` with trusted Git format-patch files
named `<full-sha>.patch` for unchanged imports. The checker compares stable
patch IDs and checks metadata. Verify ancestry, sign-offs, Bug requirements
and adaptation notes against the source separately. Run checkpatch on
each common commit with `--ignore GERRIT_CHANGE_ID` only for ACK. Keep all
other checks. This exception never applies to Linux upstream submissions.

## Explain one change

- Keep one logical change per commit. Separate unrelated fixes and split
  pure moves from behavior changes. Avoid formatting-only commits on
  legacy vendor code.
- Explain the problem, its impact and the solution. Use only evidence
  supported by the diff or verified sources. If the reason is unknown,
  explain what is missing and return no draft.
- Use the imperative mood. Omit Markdown, boilerplate labels, intensifiers,
  restatements of the subject and a narrative of the investigation.
- Quote relevant log lines. Trim kernel backtraces to the essential error
  and call trace. Omit timestamps, module lists, raw register and stack
  dumps, local log filenames, machine paths and temporary download URLs.
- Cite a commit with at least 12 characters of its SHA and its actual
  subject in the form `Commit 1234567890ab ("summary")`.
- Name the tool that detected or verified the issue. If a Coccinelle
  semantic patch found the bug, include it between `// <smpl>` and
  `// </smpl>` or give its path under `common/scripts/coccinelle/`.

## Check the trailers and each commit

- Use only verified `Fixes:` lines from [find-fixes](../find-fixes/SKILL.md).
  Keep each line intact even when it exceeds the wrap limit.
- In every repository, include the following local sign-off exactly once.
  `Signed-off-by: Rama Bondan Prakoso <ramanarubp@gmail.com>`
- Use that identity as the author of new commits and the committer of all
  commits. Keep the original author on imports. Add no `Co-Authored-By`,
  session link or tool attribution of your own. Leave commits unsigned.
- Add `Reviewed-by:`, `Tested-by:` or `Acked-by:` only when explicitly
  supplied or authorized. Preserve verified upstream trailers on imports. Never invent tags.
- Before pushing, run `checkpatch.pl` for each commit from its repository.
  Use the selected workspace's script, for example
  `perl "$ws/common/scripts/checkpatch.pl" --no-tree --git "$commit"`.
  Require zero commit-message errors. Follow the warning exceptions and
  push rules in [AGENTS.md](../../../AGENTS.md#4-commit-checkpatch-dan-push).
