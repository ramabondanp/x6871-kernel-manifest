#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Uji antrean reply Rust Binder dengan payload dan lock pengganti di host."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def extract(text, pattern):
    found = re.search(pattern, text, re.S | re.M)
    if not found:
        raise ValueError(pattern)
    return found[0]


common = Path(sys.argv[1]) / "common"
source = (common / "drivers/android/binder/thread.rs").read_text()
version = extract(Path("common/bazel/constants.scl").read_text(), r'^RUSTC_VERSION="[^"]+"')
rust = Path("prebuilts/rust-toolchain/linux-musl-x86") / version.split('"')[1] / "bin/rustc"
methods = [extract(source, r"^    fn " + name + r"\(&mut self.*?^    \}")
           for name in ("push_work", "push_work_deferred", "pop_work")]
methods.append(extract(source, r"^    pub\(crate\) fn pop_work_even_if_deferred.*?^    \}"))
reply = extract(source, r"if info.flags.contains\(TransactionFlag::DeferComplete\).*?^            \}\n(?=            orig.from.deliver_reply)")
extract(source, r"while let Some\(work\) = self.pop_work_even_if_deferred\(\) \{\s*work.into_arc\(\).cancel\(\);")
get_work = extract(source, r"^    fn get_work\(self: &Arc<Self>, wait: bool\).*?^    \}")
process = (common / "drivers/android/binder/process.rs").read_text()
take = extract(process, r"if thread_has_deferred_work .*?^        // Register the thread as ready\.")
template = """
use std::{cell::{Cell, RefCell}, collections::VecDeque};
#[derive(Default)]
struct Queue {
    work_list: VecDeque<u32>, process_work_list: bool, looper_need_return: bool, is_dead: bool, looper_flags: Flags,
}
#[derive(Default)]
struct Flags(u32);
impl Flags { fn contains(&self, flag: u32) -> bool { self.0 & flag != 0 } }
struct Info { flags: Flags }
mod transaction_flag { pub const DEFER_COMPLETE: u32 = 0x80; }
mod looper_flag { pub const POLL: u32 = 1; }
#[allow(dead_code)]
enum PushWorkRes { FailedDead(u32), OkNotifyPoll, Ok }
impl Queue {
    QUEUE_METHODS
}
#[derive(Default)]
struct Thread { inner: RefCell<Queue>, process: Process }
#[derive(Default)]
struct Process { work: RefCell<VecDeque<u32>>, polls: Cell<u32> }
enum GetWorkOrRegister { Work(u32), Register(Registration) }
struct Registration;
const EAGAIN: i32 = 11;
const EINTR: i32 = 4;
impl Process {
    fn notify_poll(&self, sync: bool) {
        assert!(!sync);
        self.polls.set(self.polls.get() + 1);
    }
    fn get_work(&self) -> Option<u32> { self.work.borrow_mut().pop_front() }
    fn get_work_or_register(&self, thread: &Thread, thread_has_deferred_work: bool)
        -> GetWorkOrRegister {
        let mut queue = self.work.borrow_mut();
        TAKE_WORK
        GetWorkOrRegister::Register(Registration)
    }
}
impl Thread {
    GET_WORK
    POP_DEFERRED
    fn reply(&self, flags: u32, completion: u32) {
        let info = Info { flags: Flags(flags) };
        REPLY
    }
}
fn main() {
    let thread = Thread::default();
    for flags in [0, 0x10, 0x40] {
        thread.reply(flags, 1);
        assert_eq!(thread.inner.borrow_mut().pop_work(), Some(1));
    }
    thread.reply(0x80, 2);
    thread.reply(0x90, 3);
    assert_eq!(thread.inner.borrow_mut().pop_work(), None);
    thread.reply(0, 4);
    for code in 2..=4 {
        assert_eq!(thread.inner.borrow_mut().pop_work(), Some(code));
    }
    thread.reply(0x80, 5);
    assert_eq!(thread.pop_work_even_if_deferred(), Some(5));
    assert_eq!(thread.pop_work_even_if_deferred(), None);
    thread.reply(0x80, 6);
    assert_eq!(thread.get_work(false), Ok(Some(6)));
    assert_eq!(thread.get_work(false), Err(EAGAIN));
    thread.reply(0x80, 7);
    thread.process.work.borrow_mut().push_back(8);
    assert_eq!(thread.get_work(true), Ok(Some(7)));
    assert_eq!(thread.get_work(true), Ok(Some(8)));
    thread.reply(0x80, 9);
    assert_eq!(thread.get_work(true), Ok(Some(9)));
    assert_eq!(thread.get_work(true), Err(EINTR));
    thread.reply(0x80, 10);
    thread.inner.borrow_mut().looper_need_return = true;
    assert_eq!(thread.get_work(true), Ok(Some(10)));
    assert_eq!(thread.process.polls.get(), 0);
    thread.inner.borrow_mut().looper_flags = Flags(looper_flag::POLL);
    thread.reply(0x80, 11);
    assert_eq!(thread.process.polls.get(), 0);
    thread.reply(0, 12);
    assert_eq!(thread.process.polls.get(), 1);
    assert_eq!(thread.inner.borrow_mut().pop_work(), Some(11));
    assert_eq!(thread.inner.borrow_mut().pop_work(), Some(12));
}
"""
# Simulasikan sinyal saat menunggu. Pertahankan pemeriksaan ulang setelah drop(reg).
get_work = re.sub(r"inner.looper_flags \|=.*?if signal_pending", "let signal_pending = true;\n            if signal_pending", get_work, flags=re.S)
get_work = (get_work.replace("self: &Arc<Self>", "&self")
            .replace("Result<Option<DLArc<dyn DeliverToRead>>>", "Result<Option<u32>, i32>")
            .replace("self.restore_priority(&self.process.default_priority);", ""))
code = (template.replace("GET_WORK", get_work).replace("TAKE_WORK", take.replace("inner.work", "queue")).replace("QUEUE_METHODS", "\n".join(methods[:3]))
        .replace("POP_DEFERRED", methods[3]).replace("REPLY", reply)
        .replace("DLArc<dyn DeliverToRead>", "u32").replace(".lock()", ".borrow_mut()")
        .replace("TransactionFlag::DeferComplete", "transaction_flag::DEFER_COMPLETE")
        .replace("LooperFlag::Poll", "looper_flag::POLL"))
with tempfile.TemporaryDirectory() as tmp:
    test = Path(tmp) / "defer.rs"
    test.write_text(code)
    subprocess.run([rust, "--edition=2021", test, "-o", test.with_suffix("")], check=True)
    subprocess.run([test.with_suffix("")], check=True)
print("PASS reply langsung, tunda, FIFO, nonblocking, proses, sinyal, looper dan keluar")
