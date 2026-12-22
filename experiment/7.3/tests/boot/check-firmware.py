#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji parameter dan urutan pencarian firmware dari salinan common 7.3."""
from pathlib import Path
import subprocess
import sys
import tempfile

source = (Path(sys.argv[1]) / "drivers/base/firmware_loader/main.c").read_text()
params = source[source.index("#define CUSTOM_FW_PATH_COUNT"):
                source.index("static const struct kernel_param_ops firmware_param_ops")]
start = source.index("for (i = 0; i < ARRAY_SIZE(fw_path);")
search = source[start:source.index("fw_priv->size = 0;", start)]

program = r"""
#include <assert.h>
#include <ctype.h>
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <string.h>
#define PAGE_SIZE 4096
#define UTS_RELEASE "test"
#define ARRAY_SIZE(a) (sizeof(a) / sizeof((a)[0]))
#define scnprintf snprintf
struct kernel_param;
static int strscpy(char *dst, const char *src, size_t size)
{
    int n = snprintf(dst, size, "%s", src);
    return n >= (int)size ? -E2BIG : n;
}
static char *strim(char *s)
{
    char *end = s + strlen(s);
    while (end > s && isspace((unsigned char)end[-1]))
        *--end = 0;
    while (isspace((unsigned char)*s))
        ++s;
    return s;
}
""" + params + r"""
static int lookup(const char *target)
{
    struct { const char *fw_name; } fw = { "goodix_firmware.bin" }, *fw_priv = &fw;
    const char *suffix = "";
    int rc = -ENOENT, len, maxlen, attempts = 0;
    size_t i;
    char path[PATH_MAX], *nt;
""" + search + r"""
        (void)file_size;
        (void)file_size_ptr;
        attempts++;
        if (!strcmp(target, path))
            return attempts;
    }
    return rc;
}
#define set(s) firmware_param_path_set(s, NULL)
int main(void)
{
    const char *stock = "/odm/firmware,/vendor/firmware";
    char buf[PAGE_SIZE] = {0}, longdir[257];
    assert(!set(stock));
    assert(lookup("/odm/firmware/goodix_firmware.bin") == 1);
    assert(lookup("/vendor/firmware/goodix_firmware.bin") == 2);
    assert(lookup("/lib/firmware/goodix_firmware.bin") == 6);
    assert(lookup("/missing") == -ENOENT);
    assert(!set(" , /odm/firmware, , /vendor/firmware, \n"));
    assert(firmware_param_path_get(buf, NULL) == (int)strlen(stock));
    assert(!strcmp(buf, stock));
    assert(!set("/custom"));
    assert(lookup("/vendor/firmware/goodix_firmware.bin") == -ENOENT);
    assert(!set("a,b,c,d,e,f,g,h,i,j"));
    assert(set("x,b,c,d,e,f,g,h,i,j,k") == -E2BIG);
    memset(longdir, 'x', 256);
    longdir[256] = 0;
    assert(set(longdir) == -ENAMETOOLONG);
    assert(lookup("a/goodix_firmware.bin") == 1);
    assert(lookup("j/goodix_firmware.bin") == 10);
    longdir[255] = 0;
    assert(!set(longdir));
    assert(firmware_param_path_get(buf, NULL) == 255);
    assert(!strcmp(buf, longdir));
    assert(!set(""));
    assert(firmware_param_path_get(buf, NULL) == 0);
    assert(lookup("/lib/firmware/goodix_firmware.bin") == 4);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / "check-fw"
    subprocess.run(["cc", "-Wall", "-Werror", "-x", "c", "-", "-o", exe],
                   input=program, text=True, check=True)
    subprocess.run([exe], check=True)
print("PASS urutan ODM, vendor, bawaan, penggantian, batas dan penolakan")
