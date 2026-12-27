/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef X6871_ARM64_BINDER_H
#define X6871_ARM64_BINDER_H

enum ipc_code { IPC_SYNC = 1, IPC_ASYNC, IPC_EXIT };
enum { IPC_COUNT = 16 };

/* The command stream packs a 32-bit command immediately before its argument. */
static void binder_write(int fd, unsigned int cmd, const void *arg)
{
	unsigned char buf[sizeof(cmd) + sizeof(struct binder_transaction_data)];
	struct binder_write_read wr = {
		.write_size = sizeof(cmd) + _IOC_SIZE(cmd),
		.write_buffer = (uintptr_t)buf,
	};

	CHECK(wr.write_size <= sizeof(buf));
	memcpy(buf, &cmd, sizeof(cmd));
	if (_IOC_SIZE(cmd))
		memcpy(buf + sizeof(cmd), arg, _IOC_SIZE(cmd));
	CHECK(ioctl(fd, BINDER_WRITE_READ, &wr) == 0);
	CHECK(wr.write_consumed == wr.write_size);
}

static void binder_send(int fd, unsigned int cmd, unsigned int code, unsigned int value)
{
	struct binder_transaction_data tx = {
		.target.handle = 0,
		.code = code,
		.flags = code == IPC_ASYNC ? TF_ONE_WAY : 0,
		.data_size = sizeof(value),
		.data.ptr.buffer = (uintptr_t)&value,
	};

	binder_write(fd, cmd, &tx);
}

static void binder_expect(int fd, unsigned int expected, unsigned int code, unsigned int value)
{
	for (;;) {
		unsigned char buf[256];
		struct binder_write_read wr = {
			.read_size = sizeof(buf),
			.read_buffer = (uintptr_t)buf,
		};

		CHECK(ioctl(fd, BINDER_WRITE_READ, &wr) == 0);
		CHECK(wr.read_consumed && wr.read_consumed <= sizeof(buf));
		for (size_t pos = 0; pos < wr.read_consumed;) {
			struct binder_transaction_data tx;
			unsigned int cmd, payload;

			CHECK(wr.read_consumed - pos >= sizeof(cmd));
			memcpy(&cmd, buf + pos, sizeof(cmd));
			pos += sizeof(cmd);
			if (cmd == BR_NOOP || cmd == BR_TRANSACTION_COMPLETE)
				continue;
			CHECK(cmd == expected);
			if (cmd == BR_DEAD_REPLY) {
				CHECK(pos == wr.read_consumed);
				return;
			}
			CHECK(wr.read_consumed - pos == sizeof(tx));
			memcpy(&tx, buf + pos, sizeof(tx));
			CHECK(tx.code == code && tx.data_size == sizeof(payload));
			CHECK(!tx.offsets_size && !(tx.flags & TF_STATUS_CODE));
			CHECK(!!(tx.flags & TF_ONE_WAY) == (code == IPC_ASYNC));
			if (cmd == BR_TRANSACTION && code != IPC_ASYNC)
				CHECK(tx.sender_pid == 1);
			memcpy(&payload, (void *)tx.data.ptr.buffer, sizeof(payload));
			CHECK(payload == value);
			binder_write(fd, BC_FREE_BUFFER, &tx.data.ptr.buffer);
			return;
		}
	}
}

static void binder_server(int fd, int ready)
{
	int zero = 0;

	CHECK(ioctl(fd, BINDER_SET_CONTEXT_MGR, &zero) == 0);
	binder_write(fd, BC_ENTER_LOOPER, NULL);
	CHECK(write(ready, "R", 1) == 1);
	for (int i = 1; i <= IPC_COUNT; i++) {
		binder_expect(fd, BR_TRANSACTION, IPC_SYNC, i);
		binder_send(fd, BC_REPLY, IPC_SYNC, i * 3);
	}
	for (int i = 1; i <= IPC_COUNT; i++)
		binder_expect(fd, BR_TRANSACTION, IPC_ASYNC, i);
	CHECK(write(ready, "A", 1) == 1);
	binder_expect(fd, BR_TRANSACTION, IPC_EXIT, 0);
	_exit(0); /* Leave a synchronous request unanswered. */
}

static void binder_ipc(void)
{
	int ready[2], pid, fd, status;
	char ack;
	void *map;

	CHECK(pipe(ready) == 0);
	pid = fork();
	CHECK(pid >= 0);
	/* Open independently after fork so each process has its own Binder state. */
	fd = open("/binderfs/binder", O_RDWR);
	CHECK(fd >= 0);
	map = mmap(NULL, MIB, PROT_READ, MAP_PRIVATE, fd, 0);
	CHECK(map != MAP_FAILED);
	if (!pid) {
		close(ready[0]);
		binder_server(fd, ready[1]);
	}
	close(ready[1]);
	CHECK(read(ready[0], &ack, 1) == 1 && ack == 'R');
	for (int i = 1; i <= IPC_COUNT; i++) {
		binder_send(fd, BC_TRANSACTION, IPC_SYNC, i);
		binder_expect(fd, BR_REPLY, IPC_SYNC, i * 3);
	}
	for (int i = 1; i <= IPC_COUNT; i++)
		binder_send(fd, BC_TRANSACTION, IPC_ASYNC, i);
	CHECK(read(ready[0], &ack, 1) == 1 && ack == 'A');
	close(ready[0]);
	binder_send(fd, BC_TRANSACTION, IPC_EXIT, 0);
	binder_expect(fd, BR_DEAD_REPLY, 0, 0);
	CHECK(waitpid(pid, &status, 0) == pid && status == 0);
	CHECK(munmap(map, MIB) == 0);
	close(fd);
	report("X6871 BINDER sync=%d oneway=%d dead_reply=1\n", IPC_COUNT, IPC_COUNT);
}

#endif
