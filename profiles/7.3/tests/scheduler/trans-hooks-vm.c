// SPDX-License-Identifier: GPL-2.0-only
/* The test kernel has no Rust Binder, so define its tracepoints here. */
#include <linux/export.h>

#define CREATE_TRACE_POINTS
#include <trace/hooks/vendor_hooks.h>
#include <linux/tracepoint.h>
#include <trace/hooks/rust_binder.h>

EXPORT_TRACEPOINT_SYMBOL_GPL(android_vh_rust_binder_oneway);
EXPORT_TRACEPOINT_SYMBOL_GPL(android_vh_rust_binder_inherit_priority);
EXPORT_TRACEPOINT_SYMBOL_GPL(android_vh_rust_binder_release_priority);
