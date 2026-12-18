---
# SPDX-License-Identifier: GPL-2.0-only
name: find-siblings
description: >-
  Find other places in the out-of-tree X6871 kernel module repositories that
  have the same defect as a bug being fixed, and verify each candidate. Use
  after fixing or reviewing a bug fix, or when asked whether the same bug
  exists elsewhere.
---

<!--
Adapted from Sasha Levin's Linux kernel agents branch
(https://git.kernel.org/pub/scm/linux/kernel/git/sashal/linux.git,
commit a81384aff4a3). Modified for X6871 OOT kernel modules on 2026-11-27.
-->

# Find other instances of a bug

Inspect and report only. Leave sibling sites and shared interfaces
unchanged unless the user explicitly requests fixes. Preserve the
[GKI source rules](../../../AGENTS.md#sumber-dan-patch).

## Choose the search scope

- State the defect independently of local names. Examples include freeing
  `kvmalloc()` memory with `kfree()`, missing lock serialization or missing
  `v4l2_fh` cleanup.
- Identify the requested [kernel profile](../../../README.md#profil-kernel)
  and follow its [manifest and plan](../../../docs/README.md) for both
  `alps-kernel_device_modules` and `alps-vendor_mediatek_kernel_modules`.
  Record the pre-fix revisions in each repository. For a locked build,
  check the device and vendor commits and trees against its lock file.
  See [how to identify the affected history](../find-fixes/SKILL.md#select-the-affected-history).
- Search those revisions for sibling drivers, copied MediaTek, Transsion
  or OPPO donor code and other users of the same interface, field or lock.
  Check the introducing series and earlier fixes. Limit history searches
  to the relevant directories. Never propose changes to GKI `common` as
  workarounds for out-of-tree code.
- If `spatch --version` works, use a semantic patch as described in
  [the Coccinelle guide](references/coccinelle.md). Otherwise use `rg` or
  `git grep` and report that Coccinelle is unavailable.

## Verify each candidate

1. Read the site and its callers. Check locking, power and clock state,
   and object lifetimes. Classify each match as `confirmed`, `safe` or
   `undetermined` and explain why.
2. For each confirmed defect, check whether the affected path runs on
   X6871. Follow the selected profile's actual `DEFCONFIG_OVERLAYS` and
   the `TARGET_DEVICE` entry in `kernel/kleaf/devices/registry.bzl` to
   its module list. Check the packaged modules and relevant stock DTB
   and DTBO nodes. A source match or a disabled node alone cannot prove
   runtime use. State any gaps in the evidence.
3. Check whether the defect is already fixed on the
   [profile's module branch](../../../AGENTS.md#8-repo-cabang-dan-backup).
   Distinguish fixes at the branch tip from fixes present in the
   affected build. Keep results for different profiles separate.
4. If several active sites share the defect, check whether a common
   helper or interface contributes to it. Report the trade-off between
   fixing the shared code and fixing individual sites.

Return the searches run, revisions and scope, any semantic patch used,
and the classified sites. Leave the repair decision to the developer.
