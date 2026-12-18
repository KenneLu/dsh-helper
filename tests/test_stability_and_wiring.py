# -*- coding: utf-8 -*-
"""dsh-helper 稳定性与模板能力接线综合回归测试（完全隔离，不启动真实 dsh，不碰生产数据区）。"""
import atexit
import ctypes
import io
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cleanup import rmtree_cleanup, scratch_dir  # noqa: E402

_TMP = scratch_dir("dsh-stability-wiring-")
_SCRATCH_ROOT = tempfile.mkdtemp(prefix="dsh-stability-scratch-")
os.environ["DSH_HELPER_DATA_DIR"] = _TMP
os.environ["DSH_HELPER_SCRATCH_DIR"] = _SCRATCH_ROOT
os.environ["DSH_HOME"] = str(Path(_TMP) / "dshhome")
os.environ.pop("DSH_HELPER_CONFIG", None)
atexit.register(lambda p=_SCRATCH_ROOT: rmtree_cleanup(p))

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
import app_params  # noqa: E402
import main as M  # noqa: E402
from template import appconfig, temp_kit, tray_kit, update_helper  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("  ok  " if ok else "  FAIL") + " " + name + ("  " + str(detail) if not ok else ""),
          flush=True)
    if not ok:
        FAILS.append(name)


def wait_for(predicate, timeout=5.0, interval=0.02):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return predicate()


try:
    # ---- 1. 模板参数卡、单实例探针与 show.request 接线 ----
    check("AUTOSTART_TARGET is 'runtime' in app_params",
          getattr(app_params, "AUTOSTART_TARGET", None) == "runtime",
          getattr(app_params, "AUTOSTART_TARGET", None))
    check("AUTOSTART_TARGET propagates to template.appconfig",
          getattr(appconfig, "AUTOSTART_TARGET", None) == "runtime",
          getattr(appconfig, "AUTOSTART_TARGET", None))
    check("private _mutex_name_is_valid removed from main",
          not hasattr(M, "_mutex_name_is_valid"))
    check("tray_kit.mutex_name_is_valid accepts APP_ID",
          tray_kit.mutex_name_is_valid(appconfig.APP_ID) is True)
    check("SHOW_REQUEST_PATH matches tray_kit.make_show_request_path",
          M.SHOW_REQUEST_PATH == tray_kit.make_show_request_path(M.USER_DATA_DIR),
          M.SHOW_REQUEST_PATH)

    # clear_stale_show_request 清理陈旧请求文件
    stale_dir = Path(_TMP) / "stale-show-dir"
    stale_dir.mkdir(parents=True, exist_ok=True)
    stale_file = tray_kit.make_show_request_path(stale_dir)
    stale_file.write_text("stale\n", encoding="utf-8")
    cleared = tray_kit.clear_stale_show_request(stale_dir, log=M.log)
    check("clear_stale_show_request removes leftover show.request",
          cleared is True and not stale_file.exists(), (cleared, stale_file.exists()))

    # ---- 2. temp_kit.sweep 清理旧临时目录后主日志仍能持续写入 ----
    expired_dir = temp_kit.scratch_dir("expired-probe")
    ancient = time.time() - 3 * 24 * 60 * 60
    os.utime(expired_dir, (ancient, ancient))
    swept_temp = temp_kit.sweep(keep=3, max_age=24 * 60 * 60, log=M.log)
    check("temp_kit.sweep removes expired scratch dir",
          swept_temp >= 1 and not expired_dir.exists(), (swept_temp, expired_dir.exists()))

    marker = f"log-still-alive-{time.time_ns()}"
    M.log(marker)
    log_text = M.LOG_PATH.read_text(encoding="utf-8", errors="replace") if M.LOG_PATH.is_file() else ""
    check("main.log keeps writing to LOG_PATH after temp_kit.sweep",
          marker in log_text, str(M.LOG_PATH))

    # ---- 3. sweep_stale_update_dirs 清理自定义暂存目录中的过期目录 ----
    custom_stage_root = Path(_TMP) / "custom-update-stage"
    stale_stage = custom_stage_root / "dsh-helper-update-stale"
    stale_stage.mkdir(parents=True, exist_ok=True)
    temp_kit.mark_staging(stale_stage)
    old_stamp = time.time() - 7200
    for child in stale_stage.iterdir():
        os.utime(child, (old_stamp, old_stamp))
    os.utime(stale_stage, (old_stamp, old_stamp))
    swept_upd = update_helper.sweep_stale_update_dirs(
        max_age=3600.0, extra_dirs=[custom_stage_root]
    )
    check("sweep_stale_update_dirs cleans expired custom UPDATE_DIR staging",
          swept_upd >= 1 and not stale_stage.exists(), (swept_upd, stale_stage.exists()))

    # ---- 4. stdout 重定向 start_offset 首屏 URL 捕获（即使子进程抢先输出并退出） + 句柄关闭 ----
    out_log = M.dsh_output_log_path()
    out_log.parent.mkdir(parents=True, exist_ok=True)
    out_log.write_text(
        "中文历史日志: http://127.0.0.1:19999/?token=stale-old\n",
        encoding="utf-8",
    )
    fast_url = "http://127.0.0.1:38888/?token=fast-first-screen"
    fast_script = f"print('Web UI ready: {fast_url}', flush=True)\n"
    M.set_state(phase="starting", url="", pid=None, managed=True, last_output=[])
    proc, log_path, start_offset = M.spawn_managed_dsh([sys.executable, "-u", "-c", fast_script])
    captured_handle = M._DSH_OUTPUT_FILE
    # 故意先等子进程彻底输出并退出，再启动 tail_process_output：旧 SEEK_END 逻辑必然漏掉该行
    rc = proc.wait(timeout=10)
    check("fast fake dsh exited cleanly before tail started", rc == 0, rc)
    M.tail_process_output(log_path, proc, start_offset=start_offset)
    check("tail_process_output with start_offset captures fast first-screen URL",
          M.state_copy().get("url") == fast_url, M.state_copy().get("url"))
    check("tail_process_output ignores historical lines before start_offset",
          all("19999" not in line for line in M.state_copy().get("last_output", [])),
          M.state_copy().get("last_output"))

    # refresh_state 检测到托管进程已退出时显式关闭 _DSH_OUTPUT_FILE
    saved_discover = M.discover_existing_dsh
    saved_update_menu = M.update_menu
    try:
        M.discover_existing_dsh = lambda: None
        M.update_menu = lambda: None
        M.MANAGED_PROCESS = proc
        M.set_state(phase="running", url=fast_url, pid=proc.pid, managed=True)
        M.refresh_state()
        check("refresh_state closes _DSH_OUTPUT_FILE when managed process exited",
              M._DSH_OUTPUT_FILE is None and captured_handle.closed is True,
              (M._DSH_OUTPUT_FILE, captured_handle.closed))
    finally:
        M.discover_existing_dsh = saved_discover
        M.update_menu = saved_update_menu

    # ---- 5. refresh_state 保护同端口带 Launch Token 的 URL，并避让 starting 阶段 ----
    saved_probe = M.probe_url
    saved_discover = M.discover_existing_dsh
    saved_update_menu = M.update_menu
    saved_managed = M.MANAGED_PROCESS
    try:
        M.update_menu = lambda: None

        class _AliveProc:
            pid = 77777

            def poll(self):
                return None

        token_url = "http://127.0.0.1:3080/?token=keep-this-token"
        M.MANAGED_PROCESS = _AliveProc()
        M.set_state(phase="running", url=token_url, pid=77777, managed=True, message="")
        M.probe_url = lambda _u: False  # 模拟瞬时超时
        M.discover_existing_dsh = lambda: (77777, "http://127.0.0.1:3080/", "dsh web")
        M.refresh_state()
        check("refresh_state preserves token-bearing URL on same port",
              M.state_copy().get("url") == token_url and M.state_copy().get("phase") == "running",
              M.state_copy())

        # 若发现不同端口的新实例，则正常更新 URL
        M.discover_existing_dsh = lambda: (77777, "http://127.0.0.1:3099/", "dsh web")
        M.refresh_state()
        check("refresh_state updates URL when discovered port differs",
              M.state_copy().get("url") == "http://127.0.0.1:3099/",
              M.state_copy().get("url"))

        # starting 阶段不抢写状态
        M.MANAGED_PROCESS = None
        M.set_state(phase="starting", url="", pid=None, managed=True, message="starting")
        M.discover_existing_dsh = lambda: (88888, "http://127.0.0.1:3080/", "dsh web")
        M.refresh_state()
        check("refresh_state skips overwriting starting phase",
              M.state_copy().get("phase") == "starting" and M.state_copy().get("url") == "",
              M.state_copy())
    finally:
        M.probe_url = saved_probe
        M.discover_existing_dsh = saved_discover
        M.update_menu = saved_update_menu
        M.MANAGED_PROCESS = saved_managed
        M.clear_state()

    # ---- 6. perform_quit 收集端口监听 PID、协调 ACTION_LOCK、关闭输出句柄，且 quit_menu 异步防重入 ----
    saved_stop_group = M.stop_process_group
    saved_listeners = M.listener_pids_for_port
    saved_update_menu = M.update_menu
    saved_pending = M.PENDING_UPDATE_CMD
    saved_confirm = M.tray_kit.confirm_quit_dialog
    saved_ui_post = M.ui_post
    try:
        M.update_menu = lambda: None
        M.PENDING_UPDATE_CMD = None
        M.STOP_EVENT.clear()

        class _DummyIcon:
            def __init__(self):
                self.stopped = False

            def stop(self):
                self.stopped = True

        stopped_batches = []
        stop_order = []
        M.stop_process_group = lambda pids, graceful=True: (
            stopped_batches.append((set(pids), graceful)),
            stop_order.append("stop_process_group"),
        )
        M.listener_pids_for_port = lambda port: {2222} if port == 3080 else set()
        dummy_handle = io.StringIO()
        M._DSH_OUTPUT_FILE = dummy_handle
        M.set_state(phase="running", url="http://127.0.0.1:3080/?token=abc", pid=1111, managed=True)

        # 占住 ACTION_LOCK 0.15s，验证 perform_quit 等待锁释放后再停进程
        M.ACTION_LOCK.acquire()

        def _release_action():
            time.sleep(0.15)
            stop_order.append("action_released")
            M.ACTION_LOCK.release()

        releaser = threading.Thread(target=_release_action, daemon=True)
        releaser.start()
        ic = _DummyIcon()
        M.perform_quit(stop_dsh=True, icon=ic)
        releaser.join(timeout=2.0)

        check("perform_quit stops both wrapper pid and port listener pid",
              stopped_batches == [({1111, 2222}, True)], repr(stopped_batches))
        check("perform_quit waits for ACTION_LOCK before stopping",
              stop_order == ["action_released", "stop_process_group"], repr(stop_order))
        check("perform_quit closes _DSH_OUTPUT_FILE",
              M._DSH_OUTPUT_FILE is None and dummy_handle.closed is True,
              (M._DSH_OUTPUT_FILE, dummy_handle.closed))
        check("perform_quit stops tray icon", ic.stopped is True)

        # quit_menu 异步执行且防重复点击重入
        M.STOP_EVENT.clear()
        dialog_entered = threading.Event()
        dialog_release = threading.Event()
        dialog_calls = []

        def _blocking_confirm(*_a, **_k):
            dialog_calls.append(1)
            dialog_entered.set()
            dialog_release.wait(timeout=3.0)
            return {"go": False, "stop_service": False}

        M.ui_post = lambda fn: fn()
        M.tray_kit.confirm_quit_dialog = _blocking_confirm
        t0 = time.monotonic()
        t_first = M.quit_menu(_DummyIcon(), None)
        elapsed_call = time.monotonic() - t0
        check("quit_menu returns promptly off callback thread",
              t_first is not None and elapsed_call < 0.2, (t_first, elapsed_call))
        check("quit_menu dialog started in background", dialog_entered.wait(timeout=2.0))
        t_second = M.quit_menu(_DummyIcon(), None)
        check("quit_menu rejects re-entry while confirm dialog is active", t_second is None)
        dialog_release.set()
        t_first.join(timeout=3.0)
        check("only one confirm dialog ran", len(dialog_calls) == 1, dialog_calls)
    finally:
        M.stop_process_group = saved_stop_group
        M.listener_pids_for_port = saved_listeners
        M.update_menu = saved_update_menu
        M.PENDING_UPDATE_CMD = saved_pending
        M.tray_kit.confirm_quit_dialog = saved_confirm
        M.ui_post = saved_ui_post
        M.STOP_EVENT.clear()
        M.clear_state()

    # ---- 7. send_ctrl_c 在异常时仍恢复 SetConsoleCtrlHandler 且受 _CONSOLE_LOCK 串行保护 ----
    ctrl_events = []
    console_stats = {"active": 0, "max": 0}
    count_lock = threading.Lock()

    class _FakeK32:
        class _Fn:
            def __init__(self, impl):
                self._impl = impl
                self.argtypes = None
                self.restype = None

            def __call__(self, *args):
                return self._impl(*args)

        def __init__(self, raise_on_gen=False):
            self._raise_on_gen = raise_on_gen
            self.GetStdHandle = self._Fn(lambda hid: hid + 1000)
            self.SetStdHandle = self._Fn(lambda hid, val: ctrl_events.append(("set_std", hid, val)) or 1)
            self.FreeConsole = self._Fn(lambda: ctrl_events.append(("free",)) or 1)
            self.AttachConsole = self._Fn(self._attach)
            self.SetConsoleCtrlHandler = self._Fn(
                lambda handler, add: ctrl_events.append(("ctrl_handler", bool(add))) or 1
            )
            self.GenerateConsoleCtrlEvent = self._Fn(self._gen)

        def _attach(self, pid):
            with count_lock:
                console_stats["active"] += 1
                if console_stats["active"] > console_stats["max"]:
                    console_stats["max"] = console_stats["active"]
            ctrl_events.append(("attach", pid))
            return 1

        def _gen(self, ev, group):
            ctrl_events.append(("gen", ev, group))
            try:
                if self._raise_on_gen:
                    raise RuntimeError("injected ctrl event failure")
                return 1
            finally:
                with count_lock:
                    console_stats["active"] -= 1

    saved_windll = ctypes.WinDLL
    try:
        # (a) 异常路径也必须恢复 SetConsoleCtrlHandler(None, False) 和标准句柄
        fake_boom = _FakeK32(raise_on_gen=True)
        ctypes.WinDLL = lambda *_a, **_k: fake_boom
        res_boom = M.send_ctrl_c(4321)
        check("send_ctrl_c returns False on GenerateConsoleCtrlEvent exception", res_boom is False)
        handler_calls = [e for e in ctrl_events if e[0] == "ctrl_handler"]
        check("send_ctrl_c restores SetConsoleCtrlHandler(None, False) in finally",
              handler_calls == [("ctrl_handler", True), ("ctrl_handler", False)],
              repr(handler_calls))
        restored_handles = [e[1] for e in ctrl_events if e[0] == "set_std"]
        check("send_ctrl_c restores all three std handles in finally",
              restored_handles == [-10, -11, -12], repr(restored_handles))

        # (b) 并发调用受 _CONSOLE_LOCK 串行化
        ctrl_events.clear()
        console_stats["active"] = 0
        console_stats["max"] = 0
        fake_ok = _FakeK32(raise_on_gen=False)
        ctypes.WinDLL = lambda *_a, **_k: fake_ok
        threads = [threading.Thread(target=M.send_ctrl_c, args=(5000 + i,)) for i in range(3)]
        for th in threads:
            th.start()
        for th in threads:
            th.join(timeout=5.0)
        check("send_ctrl_c serializes console attach across threads",
              console_stats["max"] == 1, console_stats["max"])
    finally:
        ctypes.WinDLL = saved_windll

    # ---- 8. 升级弹窗临时根销毁、非法字符清洗、并发批次记录隔离与菜单异步化 ----
    root_events = []
    saved_tk_cls = M.tk.Tk
    saved_askstring = M.simpledialog.askstring
    try:
        class _FakeTkRoot:
            def withdraw(self):
                root_events.append("withdraw")

            def attributes(self, *args):
                root_events.append(("attributes", args))

            def destroy(self):
                root_events.append("destroy")

        def _fake_askstring(*_a, **kw):
            root_events.append(("parent_ok", isinstance(kw.get("parent"), _FakeTkRoot)))
            return "0.2.3"

        M.tk.Tk = _FakeTkRoot
        M.simpledialog.askstring = _fake_askstring
        ans = M._ask_target_version_dialog("0.2.2")
        check("_ask_target_version_dialog withdraws, sets parent, and destroys temp root",
              ans == "0.2.3" and "withdraw" in root_events and ("parent_ok", True) in root_events
              and root_events[-1] == "destroy", (ans, root_events))
    finally:
        M.tk.Tk = saved_tk_cls
        M.simpledialog.askstring = saved_askstring

    dirty_path = M._record_path_for('0.2.1/bad:ver', '0.2.2*?<>|')
    illegal_chars = set('<>:"/\\|?*')
    check("_record_path_for sanitizes Windows illegal filename chars",
          not (illegal_chars & set(dirty_path.name)), dirty_path.name)

    rec_a = M.start_upgrade_record("0.2.1", "0.2.2")
    rec_b = M.start_upgrade_record("0.2.1", "0.2.2")
    check("same-second concurrent batches receive distinct record paths",
          rec_a != rec_b and rec_a.is_file() and rec_b.is_file(), (rec_a.name, rec_b.name))
    M.append_record("BatchA", "only-in-A", record_path=rec_a)
    M.append_record("BatchB", "only-in-B", record_path=rec_b)
    text_a = rec_a.read_text(encoding="utf-8")
    text_b = rec_b.read_text(encoding="utf-8")
    check("local record_path prevents cross-batch writes",
          "only-in-A" in text_a and "only-in-B" not in text_a
          and "only-in-B" in text_b and "only-in-A" not in text_b,
          (text_a[-80:], text_b[-80:]))

    # 菜单回调异步返回，不阻塞托盘线程
    saved_ui_post = M.ui_post
    try:
        M.ui_post = lambda _fn: None  # 模拟取消输入
        t_compat = M.check_upgrade_compatibility_menu()
        t_copy = M.copy_upgrade_command_menu()
        check("upgrade menus offload to background threads",
              isinstance(t_compat, threading.Thread) and isinstance(t_copy, threading.Thread))
        t_compat.join(timeout=3.0)
        t_copy.join(timeout=3.0)
    finally:
        M.ui_post = saved_ui_post

    # ---- 9. download_update_menu 防重入锁 & open_panel/copy_panel_url 不阻塞慢刷新 ----
    saved_frozen = getattr(sys, "frozen", None)
    saved_latest = M.LATEST_VERSION
    saved_worker = M._download_update_worker
    try:
        sys.frozen = True
        M.LATEST_VERSION = "9.9.9"
        dl_started = threading.Event()
        dl_release = threading.Event()
        dl_calls = []

        def _slow_worker(ver):
            dl_calls.append(ver)
            dl_started.set()
            dl_release.wait(timeout=3.0)

        M._download_update_worker = _slow_worker
        t1 = M.download_update_menu()
        check("first download_update_menu starts worker", t1 is not None and dl_started.wait(timeout=2.0))
        t2 = M.download_update_menu()
        check("concurrent download_update_menu is rejected by lock", t2 is None)
        dl_release.set()
        t1.join(timeout=3.0)
        check("download worker ran exactly once", dl_calls == ["9.9.9"], dl_calls)
    finally:
        M._download_update_worker = saved_worker
        M.LATEST_VERSION = saved_latest
        if saved_frozen is None:
            del sys.frozen
        else:
            sys.frozen = saved_frozen

    saved_refresh = M.refresh_state
    saved_open = M.webbrowser.open
    saved_ui_post = M.ui_post
    saved_copy = M.copy_to_clipboard
    saved_notify = M.notify
    try:
        refresh_calls = []
        opened = []
        copied = []
        M.refresh_state = lambda: refresh_calls.append(1)
        M.webbrowser.open = lambda u: opened.append(u) or True
        M.ui_post = lambda fn: fn()
        M.copy_to_clipboard = lambda u: copied.append(u)
        M.notify = lambda _m: None

        # URL 已就绪时直接执行，不触发慢 refresh_state
        M.set_state(phase="running", url="http://127.0.0.1:3080/?token=fast-open")
        M.open_panel(None, None)
        M.copy_panel_url(None, None)
        check("open_panel and copy_panel_url skip slow refresh_state when URL is present",
              refresh_calls == [] and opened == ["http://127.0.0.1:3080/?token=fast-open"]
              and copied == ["http://127.0.0.1:3080/?token=fast-open"],
              (refresh_calls, opened, copied))

        # URL 为空时，open_panel 立即返回并把慢 refresh_state 放进后台线程
        slow_refresh_done = threading.Event()

        def _slow_refresh():
            time.sleep(0.15)
            M.set_state(phase="running", url="http://127.0.0.1:3080/?token=bg-found")
            slow_refresh_done.set()

        M.refresh_state = _slow_refresh
        M.set_state(phase="stopped", url="")
        t0 = time.monotonic()
        M.open_panel(None, None)
        elapsed = time.monotonic() - t0
        check("open_panel does not block caller when URL is empty", elapsed < 0.1, elapsed)
        check("background refresh eventually opens discovered URL",
              wait_for(lambda: "http://127.0.0.1:3080/?token=bg-found" in opened), opened)
    finally:
        M.refresh_state = saved_refresh
        M.webbrowser.open = saved_open
        M.ui_post = saved_ui_post
        M.copy_to_clipboard = saved_copy
        M.notify = saved_notify
        M.clear_state()

finally:
    check("temp dir cleaned up", rmtree_cleanup(_TMP), _TMP)
    check("scratch root cleaned up", rmtree_cleanup(_SCRATCH_ROOT), _SCRATCH_ROOT)

print("DSH STABILITY AND WIRING TEST " + ("FAILED: " + ",".join(FAILS) if FAILS else "OK"), flush=True)
sys.exit(1 if FAILS else 0)
