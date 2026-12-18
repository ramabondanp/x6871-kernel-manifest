---
# SPDX-License-Identifier: GPL-2.0-only
name: commit-message
description: >-
  Write, rewrite, or review commit messages for the X6871 kernel manifest and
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
Run `git commit` only on explicit request. Use a new commit for
follow-up corrections unless the user explicitly requests an amend.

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
- In all three repositories, include exactly one sign-off per new commit.
  `Signed-off-by: Rama Bondan Prakoso <ramanarubp@gmail.com>`
- Add `Reviewed-by:`, `Tested-by:` or `Acked-by:` only when explicitly
  supplied or authorized. Never add unverified or upstream mailing-list tags.
- Before pushing, run `checkpatch.pl` for each commit from its repository.
  Use the selected workspace's script, for example
  `perl "$ws/common/scripts/checkpatch.pl" --no-tree --git "$commit"`.
  Require zero commit-message errors. Follow the warning exceptions and
  push rules in [AGENTS.md](../../../AGENTS.md#4-commit-checkpatch-dan-push).
