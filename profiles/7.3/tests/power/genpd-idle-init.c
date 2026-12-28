// SPDX-License-Identifier: GPL-2.0-only
/* PID 1 for QEMU virt only: load the module, then power off. */
#include <nolibc.h>

int main(void)
{
	int fd = open("/genpd-idle.ko", O_RDONLY);

	syscall(__NR_finit_module, fd, "", 0);
	reboot(LINUX_REBOOT_CMD_POWER_OFF);
	return 0;
}
