# -*- coding: utf-8 -*-
"""配置持久化（UTF-8 编码、语言键与扩展键保活、原子写）与 Launch Token 全链路脱敏回归测试。"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cleanup import rmtree_cleanup, scratch_dir  # noqa: E402

_TMP = scratch_dir("dsh-cfg-token-")
os.environ["DSH_HELPER_DATA_DIR"] = _TMP

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
import main  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("  ok  " if ok else "  FAIL") + " " + name + ("  " + str(detail) if not ok else ""),
          flush=True)
    if not ok:
        FAILS.append(name)


try:
    # ---- 1. 出厂 config.json 不含废弃的 autostart 键 ----
    factory_cfg = json.loads((REPO / "config.json").read_text(encoding="utf-8-sig"))
    check("factory config.json omits legacy autostart key",
          "autostart" not in factory_cfg, sorted(factory_cfg))

    # ---- 2. save_config UTF-8 原子写：中文 dsh_cmd 往返 + 保留 language 与未知扩展键 + 剥离 autostart ----
    saved_cfg_path = main.CONFIG_PATH
    saved_cfg = dict(main.CFG)
    try:
        nested_cfg = Path(_TMP) / "nested" / "config.json"
        main.CONFIG_PATH = nested_cfg
        # 先写入带 language、自定义扩展键和旧 autostart 键的初始配置
        nested_cfg.parent.mkdir(parents=True, exist_ok=True)
        nested_cfg.write_text(
            json.dumps({"language": "en", "custom_ext": "keep-me", "autostart": True}, ensure_ascii=False),
            encoding="utf-8",
        )
        cn_cmd = r"C:\工具目录\测试路径\dsh.cmd"
        main.CFG["dsh_cmd"] = cn_cmd
        main.CFG["start_on_launch"] = True
        main.CFG["quit_stop_dsh"] = True
        main.save_config()

        check("atomic save leaves no .tmp leftovers",
              not list(nested_cfg.parent.glob("*.tmp")), list(nested_cfg.parent.glob("*.tmp")))
        raw_bytes = nested_cfg.read_bytes()
        decoded = json.loads(raw_bytes.decode("utf-8"))
        check("save_config writes valid UTF-8 JSON with Chinese dsh_cmd",
              decoded.get("dsh_cmd") == cn_cmd, repr(decoded.get("dsh_cmd")))
        check("save_config preserves disk language key across saves",
              decoded.get("language") == "en", repr(decoded.get("language")))
        check("save_config preserves unknown extension keys",
              decoded.get("custom_ext") == "keep-me", repr(decoded.get("custom_ext")))
        check("save_config strips obsolete autostart key",
              "autostart" not in decoded, sorted(decoded))

        reloaded = main.load_config()
        check("load_config round-trips Chinese dsh_cmd cleanly",
              reloaded.get("dsh_cmd") == cn_cmd, repr(reloaded.get("dsh_cmd")))
        check("i18n.load_language_from_config still sees 'en' after save_config",
              main.i18n.load_language_from_config(nested_cfg) == "en",
              main.i18n.load_language_from_config(nested_cfg))

        # 父目录不存在时自动建父目录（save_config 与 toggle_language 均成立）
        fresh_cfg = Path(_TMP) / "brand-new" / "deep" / "config.json"
        main.CONFIG_PATH = fresh_cfg
        main.CFG["language"] = "zh"
        main.save_config()
        check("save_config auto-creates missing parent directories",
              fresh_cfg.is_file() and json.loads(fresh_cfg.read_text(encoding="utf-8")).get("language") == "zh",
              str(fresh_cfg))

        lang_cfg = Path(_TMP) / "lang-new" / "nested" / "config.json"
        main.CONFIG_PATH = lang_cfg
        saved_notify_tl = main.notify
        saved_update_tl = main.update_menu
        saved_flush_tl = main.MENU_SIG.flush_deferred
        saved_lang_tl = main.i18n.current_lang()
        try:
            main.notify = lambda *_a, **_k: None
            main.update_menu = lambda: None
            main.MENU_SIG.flush_deferred = lambda: None
            main.i18n.init("zh")
            main.toggle_language(None, None)
            check("toggle_language auto-creates missing parent directories",
                  lang_cfg.is_file() and json.loads(lang_cfg.read_text(encoding="utf-8")).get("language") == "en",
                  str(lang_cfg))
        finally:
            main.i18n.init(saved_lang_tl)
            main.notify = saved_notify_tl
            main.update_menu = saved_update_tl
            main.MENU_SIG.flush_deferred = saved_flush_tl
    finally:
        main.CONFIG_PATH = saved_cfg_path
        main.CFG.clear()
        main.CFG.update(saved_cfg)

    # ---- 3. Launch Token 全链路脱敏：日志/通知/last_output 掩码，内存/浏览器/复制保留真值 ----
    secret_token = "tok-secret-9988776655"
    full_url = f"http://127.0.0.1:3080/?token={secret_token}"
    masked_url = main.tray_kit.mask_token(full_url)

    logs = []
    notifies = []
    opened_urls = []
    copied_urls = []

    saved_log = main.log
    saved_notify = main.notify
    saved_open = main.webbrowser.open
    saved_refresh = main.refresh_state
    saved_update_menu = main.update_menu
    saved_ui_post = main.ui_post
    saved_copy = main.copy_to_clipboard
    saved_build_cmd = main.build_dsh_command
    saved_spawn = main.spawn_managed_dsh
    saved_tail = main.tail_process_output
    saved_probe = main.probe_url
    saved_managed = main.MANAGED_PROCESS
    saved_state = main.state_copy()
    try:
        main.log = lambda *parts: logs.append(" ".join(str(p) for p in parts))
        main.notify = lambda msg: notifies.append(str(msg))
        main.webbrowser.open = lambda url: opened_urls.append(url) or True
        main.refresh_state = lambda: None
        main.update_menu = lambda: None
        main.ui_post = lambda fn: fn()
        main.copy_to_clipboard = lambda text, **_kw: copied_urls.append(text)

        # (a) append_output：日志与 last_output 脱敏，STATE["url"] 保留完整带 token 地址
        main.set_state(phase="starting", url="", last_output=[])
        main.append_output(f"Web UI listening on {full_url}")
        check("append_output masks token in log",
              any(masked_url in line for line in logs) and all(secret_token not in line for line in logs),
              logs)
        last_out = main.state_copy().get("last_output", [])
        check("append_output masks token in STATE['last_output']",
              any(masked_url in line for line in last_out) and all(secret_token not in line for line in last_out),
              last_out)
        check("append_output keeps raw token URL in STATE['url']",
              main.state_copy().get("url") == full_url, main.state_copy().get("url"))

        # (b) open_panel：日志脱敏，webbrowser.open 收到完整带 token 地址
        logs.clear()
        main.open_panel(None, None)
        check("open_panel logs masked URL (no plaintext token)",
              any(masked_url in line for line in logs) and all(secret_token not in line for line in logs),
              logs)
        check("open_panel passes full URL with token to webbrowser.open",
              opened_urls == [full_url], opened_urls)

        # (c) copy_panel_url：显式复制保留完整带 token 地址
        main.copy_panel_url(None, None)
        check("copy_panel_url copies full URL with token",
              copied_urls == [full_url], copied_urls)

        # (d) start_impl 已运行提示：通知气泡脱敏
        notifies.clear()
        main.set_state(phase="running", url=full_url)
        main.start_impl()
        check("start_impl already-running notification masks token",
              notifies and masked_url in notifies[-1] and secret_token not in notifies[-1],
              notifies)

        # (e) start_impl 启动成功通知：通知气泡脱敏，open_panel 打开完整地址
        notifies.clear()
        logs.clear()
        opened_urls.clear()
        main.set_state(phase="stopped", url="", pid=None, managed=False, last_output=[])

        class _FakeProc:
            pid = 42424

            def poll(self):
                return None

        main.build_dsh_command = lambda: ["dsh.cmd", "web"]
        main.spawn_managed_dsh = lambda _cmd: (_FakeProc(), Path(_TMP) / "dsh-out.log", 0)
        main.tail_process_output = lambda _path, _proc, start_offset=None: main.append_output(f"Ready: {full_url}")
        main.probe_url = lambda url: url == full_url

        started_ok = main.start_impl()
        check("start_impl succeeds with masked notification",
              started_ok and notifies and masked_url in notifies[-1] and secret_token not in notifies[-1],
              (started_ok, notifies))
        check("start_impl logs remain free of plaintext token",
              all(secret_token not in line for line in logs), logs)
        check("start_impl still opens browser with full token URL",
              opened_urls == [full_url], opened_urls)
    finally:
        main.log = saved_log
        main.notify = saved_notify
        main.webbrowser.open = saved_open
        main.refresh_state = saved_refresh
        main.update_menu = saved_update_menu
        main.ui_post = saved_ui_post
        main.copy_to_clipboard = saved_copy
        main.build_dsh_command = saved_build_cmd
        main.spawn_managed_dsh = saved_spawn
        main.tail_process_output = saved_tail
        main.probe_url = saved_probe
        main.MANAGED_PROCESS = saved_managed
        main.set_state(**saved_state)
finally:
    check("temp dir cleaned up", rmtree_cleanup(_TMP), _TMP)

print("CONFIG AND TOKEN TEST " + ("FAILED: " + ",".join(FAILS) if FAILS else "OK"), flush=True)
sys.exit(1 if FAILS else 0)
