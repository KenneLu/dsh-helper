# Changelog

All notable changes to dsh-helper are documented here.
The tagging convention matches the versions in this file.

## Unreleased

- **公共模板升级至 `diy-tool-kit v1.1.1`（更新防限频抗勿扰 + 单源打包 + 本地真包 OTA 预演与预检）**：
  - 托盘与启动更新检查透传 `lang` 与 `log`（享受模板 `ETag` 304 免扣配额、限频冷却短路与公开页面兜底）；`check_update_menu` 接入 `update_ui 1.3.0` 单飞防重入与线程安全 `on_dialog` 兜底提示（限频/错误/勿扰下不再静默无反馈）；
  - 补齐标准 `release.bat` 预检发版脚本；`.github/workflows/release.yml` 切换为模板单源打包 `package_release.py`（`--layout nested`）并纳入第一档本地真包 OTA 预演与 PowerShell 退出码守卫；测试与构建注入 `DIY_TOOL_NO_DIALOG=1` 避免弹窗副作用。

## 1.8.16
- **配置保存编码与原子落盘加固**：`save_config()` 改接 `template.config_kit.save_json_config` 实现带锁 UTF-8 原子写（自动创建父目录、同目录临时文件 + `os.replace`），保留磁盘已有的 `language` 及扩展字段，并移除旧版遗留的 `autostart` 键（同时清理出厂 `config.json` 中的 `autostart`）。
- **Launch Token 全链路脱敏与地址保活**：`append_output()` 日志与 `STATE["last_output"]`、`start_impl()` 通知气泡以及 `open_panel()` 日志统一经过 `tray_kit.mask_token()` 掩码处理，完整带 token 地址仅用于内存、打开浏览器与显式复制；`refresh_state()` 在同端口瞬时探测失败回退发现时保留既有带 token 地址并避让启动过渡态。
- **进程生命周期、控制台信号与升级助手稳定性修复**：`spawn_managed_dsh()` 在 `Popen` 前记录文件尾偏移供 `tail_process_output()` 从准确起点读取，消除首屏输出被跳过竞态，并在停止、退出及异常检测路径显式关闭父端输出文件句柄；`perform_quit()` 补收监听端口对应进程并协调操作锁；`send_ctrl_c()` 加全局控制台互斥锁并在 `finally` 中恢复控制台信号处理器；升级目标版本输入框改用临时隐藏根窗并及时销毁，升级记录按调用批次传递独立路径并清洗非法文件名字符；退出确认、升级菜单、更新下载防重入及面板打开/复制动作均避免阻塞托盘回调线程。
- **模板能力接线、构建与测试整理**：参数卡补齐 `AUTOSTART_TARGET = "runtime"`；重复启动 `show.request` 与单实例名称探针改接模板 `tray_kit` 公共接口；启动清理向 `update_helper.sweep_stale_update_dirs()` 传入自定义更新暂存目录；发布包补充 `CHANGELOG.md` 与 `LICENSE`，`doc/` 仅保留面向用户的 `dsh-upgrade-guide.md`；补充 `requirements.txt` 与 CI 隔离环境变量，修复 `src/icons.py` 原始文档串转义告警与测试隔离问题。

## 1.8.15
- **托管 dsh 输出改为文件重定向 + 异步追踪**：托管 `dsh web` 的 stdout/stderr 重定向至 `logs/dsh-output.log` 并由后台线程追踪，消除退出 `dsh-helper` 时因管道关闭引发 Node `EPIPE` 崩溃的问题。
- **临时目录与崩溃日志规范接入**：接入 `temp_kit`（临时目录统一归位至 `%TEMP%\dsh-helper\` 并启用四层清理；崩溃日志首选 `logs\crash\`，不可写时兜底 `%TEMP%\dsh-helper\crash\` 并排除在清扫之外）；日志目录支持旧 `log\` 自动迁移至 `logs\`。

## 1.8.14
- **dsh 版本展示与升级助手**：托盘菜单新增当前 `dsh` 版本显示；新增目标版本插件兼容性离线检查（基于 `engines.dsh` 与 `peerDependencies` semver 范围）、升级核对报告生成以及本地升级指南入口（`doc/dsh-upgrade-guide.md`）。

## 1.8.13
- **更新模板引用到 diy-tool-kit `55f627e`**（2026-11-05）：模板 `update_ui` 确立模态下载对话框约定——调用方不得加固定业务超时；`ota_test` 断言加固（防 `**kwargs` 绕过、改用 `VAR_KEYWORD` 判定）。无运行时功能变更。VERSION 1.8.12 -> 1.8.13。

## 1.8.12
- **检查更新统一为消息流程（模板 update_ui 1.1.0）**（2026-10-26）：点「检查 dsh-helper 更新」先提示「正在检查更新…」，1 秒后真正查询，再按结果发「已是最新 / 发现新版本 / 检查失败」气泡；下载仍走统一进度弹窗。四个工具检查交互一致。

## 1.8.11
- **OTA 替换链收尾修复（模板 update_helper 1.5.3）**（2026-10-26）：1.8.10 实机 OTA 暴露 Robocopy 黑窗与 30 秒等待：旧进程刚退出时 Windows 仍短暂持有 exe 句柄，替换脚本周立刻 Robocopy 撞 ERROR 32，按默认 `/W:30` 等 30 秒；且 `DETACHED_PROCESS` 让 robocopy 自建可见 console。模板 1.5.3：等待后静置 1.5s 再复制、robocopy 改 `/R:5 /W:1`、`launch_pending_cmd` 只用 `CREATE_NO_WINDOW`；`ota_test` 增加 settled/`/R` 静态断言。本版同时把托盘「下载并更新」的弹窗标题栏换成 app 图标（1.8.9 已有）。

## 1.8.10
- **验证版（仅版本号，无功能变更）**（2026-10-26）：1.8.9 已实装统一更新弹窗，但「下载并更新」由**当前运行版本**执行——1.8.8 用户 OTA 到 1.8.9 时看到的仍是旧交互。本版只为让 1.8.9 用户能真实点一次「检查更新 → 下载并更新」，验证「进度弹窗 → 已完成 → 立即更新/稍后更新」全流程；功能与 1.8.9 完全一致。

## 1.8.9
- **统一「下载更新」交互（模板 `update_ui` 1.0.0 + `update_helper` 1.5.2）**（2026-10-26）：点击「下载并更新」后**立即弹窗**「正在下载更新…」并显示进度条（有 Content-Length 时显示百分比与已下载/总大小）；下载完成弹窗刷新为「更新已下载完成」、进度条满格，出现「立即更新 / 稍后更新」两个按钮，并明确说明**更新需要退出本软件后才能应用**（立即更新=退出并自动替换重启；稍后更新=保留更新包，下次退出时自动执行）。下载失败在同一弹窗内显示错误。此前是后台静默下载 + 完成/失败气泡（点了像没反应），且四个工具各写一套；现由模板统一实现与文案，dsh 只做接线。新增本地视觉验收 demo（`python src\template\update_ui\demo.py`）与 `ota_test --ui-demo`；`ota_test` 增加 update_ui 无窗口静态断言（中英词表对齐、进度文案、退出说明）。

## 1.8.8
- **修复托盘图标停在灰色 stopped（菜单却显示运行中）**（2026-10-26）：启动顺序是 `refresh_state()` → 建托盘；若 dsh Web 已在运行（接管路径），`refresh_state()` 会在托盘创建前把 `phase` 置为 running，并把 running 签名记进 `MENU_SIG`。之后状态不再变化 ⇒ `rebuild_menu()` 不会再触发，而托盘初态被硬编码成 `stopped` ⇒ 图标永久停在灰鲸，菜单（lambda 实时求值）仍显示「运行中」。修法：新增 `initial_tray_state()`，按当前 `phase` 计算初态（running 才用蓝鲸，其余 stopped），并用同一值 `get()` + `bind()`；新增 `tests/test_tray_initial_state.py` 回归钉（挂进 build.bat 与 CI）。模板 `tray_icons/README.md` / 托盘工具规范同步写入「初态必须来自当前业务状态，禁止硬编码默认图」规则。1.8.5–1.8.7 均受此问题影响。

## 1.8.7
- **在线更新修复 + 命名规则（模板 update_helper 1.5.1）**（2026-10-26）：模板修复包根解析（按内容判定，目录名/版本号不作判据），并确立“安装目录、exe、发布 zip 内层都不携带版本号”的规则——版本写进 exe 的 PE 文件属性（FileVersion/ProductVersion），发布 zip 采用稳定 `dsh-helper/` 目录；发布前新增 OTA 布局门禁与 PE 版本门禁，新增模板自带本地 OTA 验收（已挂进 build.bat 与 CI）。旧版更新器无法自救，本版需手动替换一次。

## 1.8.6
- Template pointer upgraded to diy-tool-kit v1.0.0 (docs split + CLI/tray guidance).

## 1.8.4
- **Template modules migrated from copied files to a git submodule**: `src/template/` switched to the shared template git submodule, with tool-specific parameters kept in `src/app_params.py`.
- **Startup hardening** (2026-10-20): the module-level log init is now fail-open (no-op logger + `log init failed` on stderr) so a blocked/unwritable log path cannot crash startup; duplicate launches are silent (the second instance writes `show.request` and returns 0, the resident instance consumes it and shows an "already running" balloon; `warn_duplicate_instance` is kept as an exception fallback only); a denied tray creation (`TRAY_ICON.run()` raising, e.g. PermissionError in a restricted terminal/sandbox/remote session) now produces a readable MessageBoxW (start from File Explorer / restart Explorer), a best-effort crash log (log dir -> program dir -> %TEMP%) and exit code 2 instead of a raw traceback, and the top-level handler does the same for any other startup exception; headless entries (`--smoke`, `--lang-audit`) never show dialogs. Added tests: `test_log_failopen.py`, `test_show_request.py`, `test_startup_guard.py`. Unicode spacing audit: 0 violations in main.py; the 7 zh.json matches are number+unit (5秒/1分钟) or placeholders/commands and are left unchanged by the rule. VERSION 1.8.3 -> 1.8.4.

## 1.8.5
- **CI-only hotfix for the 1.8.4 release gate** (2026-10-20): `tests/test_startup_guard.py` asserted the Chinese readable-startup text, but GitHub Actions runners detect the UI language as English, so the localized message was English and the test failed on the tag build (the same test passes on a zh-CN machine). The test now pins the interface language to `zh` explicitly before asserting; product localization itself remains covered by `test_i18n`. No runtime behavior change. VERSION 1.8.4 -> 1.8.5.

## 1.8.3
- **Semantic IDs across docs, comments and bat annotations** (2026-10-08, W9): single-letter reference codes (criterion IDs, spec section anchors, checklist entry IDs, bat step tags) replaced with semantic names throughout; machine-facing checker interface now uses kebab-case slugs. Documentation/comment/naming layer only - no runtime behavior change; gate re-run green (conformance 0 FAIL, sync 0 drift, full-suite compile pass).

## 1.8.2
- **Startup self-identification** (2026-09-20, 判据·启动自证): the `startup` line is now followed by the
  **resolved** data root and config path - `data root: <USER_DATA_DIR>` / `config   : <CONFIG_PATH>`,
  the canonical form given by CONFORMANCE §4.1.38. Why it earns a log line: probes launched via
  `python -c` or a heredoc **never touch disk**, so no source-code scan can attribute the artefacts
  they leave behind; the only evidence tying a run to a data root is the log the product itself
  writes. Placed right after the single-instance guard (the point where "this startup succeeded")
  and before the C-2 delete-guard, so that guard's "only legal window" constraint is not moved.
- **English mode: the quit dialog and the duplicate-launch popup still showed Chinese** (2026-09-19
  defect, found by extending the 回归·i18n覆盖 scan surface to the call sites). `tray_kit.confirm_quit_dialog`
  and `warn_duplicate_instance` are **pure-mechanism** helpers - their docstring (2.0.2 / )
  states that an i18n-enabled tool must pass `title`/`body_text`/`confirm_text`/`cancel_text` as
  `t()` entries and that the built-in Chinese wording is only a compatibility default for old call
  sites. Both of our call sites passed **no text argument at all**, so the defaults leaked: in
  English mode the quit dialog body and its buttons - and the duplicate-launch popup body - were
  still Chinese. The rich dialog was the worse half: the **native fallback** used a translated
  `quit_native_text`, i.e. the degraded path was localised while the normal path was not.
  Fix: pass `body_text`/`confirm_text`/`cancel_text`, and `message=` on the popup. The dialog body
  **reuses the existing `quit_native_text`** (it is already control-agnostic and carries the app
  name) instead of adding a same-text `quit_confirm_body` - one sentence must not have two sources.
  Three keys added (`quit_confirm_yes`/`quit_confirm_no`/`dup_running`); `title` is deliberately
  **not** passed, because the template falls back to `app_name`, which is already correct in both
  languages.
  Regression: `tests/test_i18n_keys.py` (new) - a static assertion that every `i18n.t("<literal>")`
  key exists in **both** tables, with three self-checks (non-empty scan surface / a known-bad key is
  caught / a known-good key is not), because `t()` returns the **key name itself** for a missing key
  and the build's i18n gate only covers 9 core keys - so a forgotten key ships as visible key text
  with every gate green. `build.bat` picks the suite up automatically (`for %%t in (tests\test_*.py)`).
- **Module-copy hygiene in the same batch: six `__init__.py` carried the template's own header form**
  (raw byte copies, including the template's `# TEMPLATE-MODULE:` line and its stale-looking
  `TEMPLATE-VER`), so the provenance link back to the template path was missing - and 判据·派发头齐 accepts
  both header forms, so no gate would have reported it. Translated to `# TEMPLATE-FROM: ...`, first
  line only, each copy keeping **its own file's** version (not the sibling module's).
  `update_helper.py` was re-copied from the template byte-exactly as well (the 1.4.4 change was
  docstring prose only, zero code).
- **Quit no longer fails closed when the dialog chain is unavailable** (2026-09-19 defect: the
  tool could not be exited at all, only killed from Task Manager). `tkinter.Tk()` raising
  `TclError` - a hollowed `_internal/`, i.e. no usable `init.tcl` - made both the rich dialog and
  the native `askyesno` fallback fail, and the old code folded "chain unavailable" (`None`) and
  "user cancelled" (`{"go": False}`) into a single `return`: a broken dialog chain therefore
  silently cancelled the quit. The decision is now three-way - user said yes / user cancelled /
  chain unavailable - and the third one logs one line and **quits normally with the dsh service
  left running**. This is not a default-yes: the confirmation dialog is untouched and an explicit
  cancel still does not quit. Regression: `tests/test_quit_fail_open.py`, verified red against the
  pre-fix code, gated by `build.bat`.
  **Absorption obligation (a registration, not an exemption):** this is a local, inline fix; once
  `tray_kit` ships a unified fail-open quit form, switch to calling the shared module (per B4
  principle 3).
- **Registered: `modules/service_link` is an evaluated, inline-equivalent difference - a form gap, not a capability gap**
  (lead ruling: keep the inline form now, evaluate adoption next round). The template module is a
  single-object ownership state machine (`refresh` / `can_start` / `start` / `stop` / `state` /
  `spectators`) over `NONE -> ADOPTED -> OWNED`. This tool's equivalent exists, but inline and spread
  across `main.py`: `probe_url:354` (probe), `is_dsh_web_process:378` + `existing_dsh_processes:391`
  (adoption candidates), the `managed` flag `:715`, `force_terminate_process_tree:585` and
  `stop_process_group:612` (graceful stop, then `taskkill /F` fallback). What is missing is the
  *shape* - one object, one state - not the behaviour; and the template README itself names this
  tool's "adopt an already-running service" design as one of the module's blueprints, so this is
  provenance rather than a missed copy. Adopting the module means editing the start/stop/quit paths,
  which the user can see, so it is deliberately kept out of the current GUI-verification window.
  **Follow-up obligation (a registration, not an exemption):** next round, either adopt `service_link`
  (copy the file, inject the `probe` / `launch` / `terminate` / `graceful` / `adopt_pid` callbacks) or
  record a verifiable reason why the inline form is better - per B4 principle 3 and the two
  allowed-difference premises.
- **The tray menu is now rebuilt only when something it displays actually changed**
  (). Every state change used to call `icon.update_menu()` unconditionally, and
  pystray rebuilds by `DestroyMenu` + `CreatePopupMenu` - so a rebuild while the menu
  was open yanked it out from under the cursor (the "loses focus while you slide down
  it" symptom). The tool now feeds a tuple of everything the menu shows into
  `tray_kit.MenuSignature`; the rebuild only happens on a signature change, and when
  the menu is open it is **deferred** to a 1.5 s catch-up thread (`menu_refresh_loop`).
  A `menu_is_open()` probe (the `GUI_INMENUMODE` flag scanned across this process's
  threads, with the `#32768` system-menu window class as a fallback) answers "is it
  open". The signature is written against `build_menu()` item by item - language,
  status/URL text, every `enabled`/`checked` driver - because **a field missing from
  the signature means that field changing never refreshes the menu**.
- Template resync: `modules/log_kit` -> 1.0.3 (`log` is now print-shaped, `def
  log(*parts)`, which is the contract `update_helper`/`tray_kit` have always called it
  with) and `modules/paths/README.md` copied byte-for-byte (the `process_pending_update`
  deprecation notice).
- **All Tk work now goes through one dedicated thread** (/落地·入口骨架). The dialogs were
  opened from `threading.Thread` workers (so the tray stays responsive while the user
  types), which meant building and destroying a Tk interpreter **on a worker thread** -
  that works only by accident on some `_tkinter` builds and breaks on others. `ui_post()`
  marshals a callable onto a single long-lived Tk thread and blocks for its result, so
  the only thing crossing a thread boundary is a plain Python object. `tk.Tk()` is now
  reached from exactly one thread in the whole process: the dsh.cmd picker, the quit
  confirm (both the rich dialog and the native fallback), and clipboard access.
  The thread is **started on demand**, not from `main()` - the first version started it
  only in `main()`, and `test_update_chain` (which calls `quit_menu()` without ever
  running `main()`) then **hung forever** on `done.wait()`. `ui_post` also runs inline
  when it is already on the Tk thread, so a re-entrant post cannot self-deadlock.
- Tests: new `tests/test_ui_marshal.py` pins all of that - the result comes back, an
  exception reaches the caller, every call lands on the **same** dedicated thread, a
  re-entrant post resolves, and the thread exists without `main()` ever running. Each
  case runs under a watchdog so a deadlock is reported as a red assertion instead of
  hanging the gate.
- **Test scratch roots moved out of `%TEMP%`; cleanup is now asserted, not assumed**
  (lead rulings R1/R2, after 15 modal Windows Script Host dialogs landed on the
  user's desktop). Two separate things were wrong here:
  * **R2**: all five suites used `tempfile.mkdtemp(prefix="dsh-...")`, so every gate run
    left a directory behind - 36 had accumulated. The cause is the same one l-s2t
    measured: `log_kit`'s `RotatingFileHandler` holds the log file open and Windows
    will not delete a file opened without `FILE_SHARE_DELETE`, while
    `shutil.rmtree(..., ignore_errors=True)` reports that failure as success. Suites now
    use `tests/_cleanup.py` (ported from l-s2t): `scratch_dir()` puts the root under
    `H:\Tools\_verify-scratch\` (env override `DSH_HELPER_SCRATCH_DIR`), and
    `rmtree_cleanup()` drops the log handlers, retries, and **returns False unless the
    directory is really gone** - each suite asserts it, so a future leak turns the gate
    red instead of accumulating silently. Existing leftovers were removed.
  * **R1**: the one place a test really launches an external script now says so
    explicitly - the stand-in `probe.cmd` is created **before** the launch and always
    exists ("was it started" is judged by the **side effect**, a marker file, never by
    the target being absent: `start` on a missing target pops a *modal* box), and the
    wait is bounded with the elapsed time reported. A timeout gets its own red
    assertion naming the first suspect - **a modal box**, not a slow script.
- **The `dsh.cmd` validation timeout now has real headroom, measured rather than guessed**
  (lead ruling: sweep the family for "run a Node CLI to probe capability" paths and adjust
  anything with less than 3x headroom). Eight consecutive timings of `dsh.cmd web --help`
  on this machine: **9.2 / 9.8 / 9.8 / 10.6 / 10.8 / 10.9 / 10.9 / 11.7 s** (median ~10.7 s).
  The 10 s it used to have sat *inside* that spread, which is why the frozen smoke flickered;
  the 30 s it was briefly raised to is only 2.6x the worst case. Now **45 s** (3.9x), which
  also covers the cold-boot branch we cannot measure warm.
- **The family sweep result: dsh is the only tool with that shape.** `opencodex-helper`
  resolves `ocx.cmd` but never runs a capability probe (`run_ocx` calls `start`/`stop`/
  `restart` with 90/60/180 s); `local-speak2text` and `reme-helper` have no Node CLI at all -
  their timeouts are on HTTP or long-running service ops, a different class.
- **Test stand-ins now copy the production signature exactly** (lead ruling J-坑: a
  stand-in more permissive than the real thing manufactures a false green). Two stubs in
  `test_startup_path.py` were written `lambda *a, **k: ...` while the templates declare
  `sweep_stale_update_dirs(max_age=3600.0)` and `pop_failed_update_note(update_dir,
  log=...)` - so a call with the *wrong* arguments would have been silently accepted, the
  exact shape that hid the whole `log` contract conflict. They now spell the real
  parameters out; strictness may cost a false red, which is safe.

Version number is intentionally NOT bumped: as of 2026-09-19 the owner ruled
that dev work lands as local commits only and the version changes only when a
release is cut (STANDARDS "发版节奏" clause 7). The 1.8.2 bump made earlier in
this batch was rolled back to 1.8.1.

- **`ICON_ASSET` had a second source here as well.** `main.py` re-typed the resource
  literal (`resource_path("resources/img/dsh-helper-icon.png")`) while
  `appconfig.ICON_ASSET` already declares that same relative path - and `icons.py` reads
  the *appconfig* one at build time. Two copies of one fact means renaming the asset in
  `appconfig.py` would move the build-time `.ico` while the runtime tray icon kept
  looking for the old name, silently, in both dev and frozen builds. `main.py` now
  resolves `appconfig.ICON_ASSET` instead of repeating it, and the test asserts the
  derivation (`ICON_ASSET.endswith(appconfig.ICON_ASSET)`).
  (Same family as the `APP_DIR` fix below: one derived quantity, one source.)
- **The `log` contract mismatch that made the whole update path unusable.** Found by
  the real failed-marker end-to-end run below, not by reading: the template modules call
  `log` in **print form** - `update_helper` does it in six places, up to five arguments
  (`log("update staged:", staged, "->", target, ...)`) - while this tool's `log()` took
  exactly one. Passing it in as `log=log` therefore raised `TypeError` on the first log
  line of every real path: "downloading" (every download), "pending update launched"
  (every successful stage-and-quit), and "previous update failed" (whenever a failure
  marker exists). Stubs hid it completely - `test_update_chain.py` stubs
  `download_and_prepare`, and the one place that called `launch_pending_cmd` for real
  passed its own `lambda *a: None`. `log()` now takes `*parts` and joins them, matching
  the contract the modules are written against.
  The same mismatch exists in the template's own `log_kit.make_logger` (it returns
  `log(message)`), which is why l-s2t/reme have the same latent shape - reported for
  the template to settle, since that file is not ours.
- Tests: `test_update_chain.py` pins the arity contract directly
  (`log("contract", "check", "with", "five", "args")` must not raise), and
  `test_startup_path.py` now finishes with a **real** `update.failed` marker and the
  **real** `pop_failed_update_note`: it asserts the user is notified, the marker is
  consumed, and a second start stays silent. That run is what caught the defect.

- **Quitting with an update staged no longer flashes a console window.** The exit path
  used `os.system('start "" /min "<script>"')`, which goes through `cmd` and creates a
  console for a GUI process that has none - a black box blinks on the desktop as the
  tray exits - and interpolated the path into a shell string. It now calls
  `update_helper.launch_pending_cmd()`, which launches `cmd /c <script>` with
  `CREATE_NO_WINDOW | DETACHED_PROCESS` so the script outlives the parent and completes
  the swap invisibly (the reme form). This was also the last `MUST-WIRE` symbol the
  module README declared, so conformance **module-wiring-referenced** ("adoption = copy + wire", new
  template check) now reports 3/3 instead of failing on this repo.
- Tests: `test_update_chain.py` pins the new form and would go red if the old one came
  back - it asserts `launch_pending_cmd` receives the stored path, asserts `os.system`
  is **not** called, reads the `creationflags` actually handed to the kernel
  (`134217736` = `CREATE_NO_WINDOW | DETACHED_PROCESS`), and finally runs a real
  throwaway `.cmd` to prove the child survives the parent and writes its marker.
- Template resync: `modules/i18n` -> 2.2.0 (`LANG` is no longer a rebindable module
  global; it is derived from an internal `_STATE`, so `from .i18n import *` cannot copy
  it - the shape behind the stale-menu bug is now structurally impossible). The call
  sites already used `current_lang()`, so nothing changed.

- **`APP_DIR` now has exactly one source** (`paths.APP_DIR`). `main.py` used to derive
  its own copy - right when frozen (the exe dir) but `src/` in dev, where `paths` says
  the repo root. The two only had to agree in the packaged build, so the split stayed
  invisible: in dev `ICON_ASSET` resolved to `src/resources/img/...`, which does not
  exist, and `_load_icon_base()` silently fell back to the hand-drawn placeholder while
  every gate stayed green. The local definition is gone and `APP_DIR` is imported from
  `modules.paths` with the rest of the paths; `resources/` lives at the repo root, which
  is also what `--add-data` bundles.
- **The frozen smoke's `dsh.cmd` validation no longer flips on timing.**
  `validate_dsh_command` allowed 10 s for `dsh.cmd web --help`, but a Node cold start
  with its plugins takes **7.7-11.0 s** on this machine (three consecutive
  measurements), so the gate landed mid-range and went red at random while reporting
  only "validation failed" - which reads as a broken environment rather than a tight
  timeout. Now a named `DSH_CMD_VALIDATE_TIMEOUT_SEC = 30`. Validation already runs on a
  background thread behind a "validating..." notification, so the extra headroom costs
  only patience.
- Tests: `test_startup_path.py` pins both halves of the `APP_DIR` fix - it is the same
  object as `modules.paths.APP_DIR`, and the icon asset really is a file in dev mode.
- Template resync: `modules/update_helper` -> 1.4.2 (1.4.1 made `:stage_invalid` preserve
  the scene like `:install_failed`; 1.4.2 guards the third `start` - the one after a
  restore - because "the restore did not error" is not "the exe is back"). `.py` and
  `README.md` copied; the `.py` header re-stamped with the new TEMPLATE-VER.

- Update housekeeping is now actually wired in (T4 收尾): `sweep_stale_update_dirs()`
  runs at startup and removes `<APP_ID>-update-*` staging dirs that an interrupted
  updater left in %TEMP% (only those older than 1 h, so an in-flight update is never
  touched - ~50 MB per run otherwise accumulates forever); `pop_failed_update_note(
  UPDATE_DIR)` then consumes the failed-update marker **once** and, when it was set,
  the tray raises `notify_update_failed_prev` the moment it becomes visible. Both were
  dead template code before (0 call sites in `src/*.py`). The string the module returns
  is Chinese, so only its truthiness is used and the user-visible sentence comes from
  the locale table (T1); the detail is already in `update.log`. `--smoke` returns before
  `main()`, so the probe stays read-only (D3-03).
- Tests: `test_startup_path.py` now covers all three acceptance points - the **real**
  sweep deletes an aged dir while keeping a fresh one and an unrelated one (with
  `tempfile.tempdir` redirected to a throwaway root), the **real** marker is reported
  once and is silently gone on a second start, and `main()` calls sweep-then-note and
  surfaces the i18n message.
- Template resync: `modules/tray_kit` -> 2.2.0 - `mutex_name_ok()` is now the single
  shape predicate shared by the guard, the probe and `single_instance_free()`; the
  guard passes an illegal name **through** with a log line instead of failing closed
  (D3.2), leaving the "go red" job to the build-time probe (D3.3). Call sites unchanged;
  the module `README.md` was resynced byte-for-byte as well.

- Updates (T4): the update path no longer reads `update_helper`'s mutable
  globals. The discovered version is cached in `LATEST_VERSION` (taken from
  `check_update()`'s return value), `download_and_prepare()`'s returned script
  path is stored in `PENDING_UPDATE_CMD`, the "Download and update" item is
  enabled from that cache, and the quit path launches the stored script. The
  template package's `import *` had copied `PENDING_CMD` (so `apply.cmd` was
  never launched) and `UPDATE_READY` was never assigned (item grey forever);
  keying off return values instead makes this tool independent of that state
  (verified: `grep update_helper.(PENDING_CMD|UPDATE_READY)` is empty).
  Also resynced `modules/update_helper` to template 1.3.0.
- **A real bug the new tests caught on their first run** (not a fix prepared in
  advance): `check_update_menu` declared `global LATEST_VERSION`, but the
  assignment lives in the nested `worker()` - a `global` in the enclosing
  function does not reach into a nested one, so the write bound a local and the
  module cache stayed `None`. The "Download and update" item would have stayed
  grey forever even when a newer version was found. The declaration was moved
  into `worker()`. This is the concrete payoff of the "run a real execution"
  rule: the defect is invisible to reading, and neither the update-path review
  nor the frozen smoke would have caught it - `test_update_chain.py` caught it
  on its first run.
- Tests (D1 1.4/1.5): added `tests/` with four suites, all isolated (each pins
  its own `DSH_HELPER_DATA_DIR` before importing main; no mutex, no registry,
  no network) and wired into build.bat as a gate:
  - `test_single_instance.py` - mutex name matches the family derivation, the
    kernel accepts it, the old illegal name still fails, acquire/refuse uses a
    test-only name (单实例·内核对象隔离), and the guard fails open.
  - `test_startup_path.py` - runs the real `main()` with heavy stubs and asserts
    the startup sequence is reached (log `startup`, `migrate_autostart`, command
    detection).
  - `test_i18n_menu.py` - switching language reads via the package namespace and
    really rebuilds the menu into English (the 2.1.1 regression).
  - `test_update_chain.py` - stubbed update chain: the discovered version is
    cached, the returned apply-script path is stored, and quit launches it.
- Frozen smoke now **dual-pins** `DSH_HELPER_DATA_DIR` + `DSH_HELPER_CONFIG`
  (the config is a throwaway copy inside smoke-data, so the shipped config is
  never rewritten) - D1 unified convention.
- Single-instance guard probe (D3.1/判据·smoke不绕): `--smoke` now calls
  `tray_kit.mutex_name_is_valid(APP_ID)`, so an illegal mutex name fails the
  build loudly - that silent failure once kept a sibling tool dead for months
  while every gate stayed green. `tests/test_single_instance.py` asserts the
  probe both ways. Resynced `modules/tray_kit` to 2.1.0, and `build.bat`'s
  VERSION parse switched to the D1 two-step form (a trailing comment can no
  longer leak into the release path).
- i18n / T1 (bilingual UI): adopted the template `modules/i18n` 2.1.1
  (light form) - `locales/zh.json` (base) + `locales/en.json`, flat KV,
  en falls back to zh. Every tray menu label, notification, dialog, status
  line and validation/error message goes through `i18n.t()`; data (paths,
  service name, `dsh.cmd`) is not translated. A "Language / 语言" item sits in
  the preferences section; switching re-inits the language, persists it to
  `config.json` (`language`), and **rebuilds the menu explicitly** - reading
  the current language via `i18n.current_lang()` (not `i18n.LANG`, whose
  package re-export was a stale-copy trap fixed in 2.1.1).
- Build gate: `py_compile` list now includes `modules/i18n/i18n.py`; a new
  gate asserts the zh/en tables both answer the core keys (D1-04); a new
  `--lang-audit` gate statically scans `src/main.py` for Chinese literals
  that are outside the zh table (AST-based, docstrings excluded) - currently
  **0 untranslated**. PyInstaller bundles `locales` via `--add-data`.
- Autostart (G4.1): the inline Run-key code was replaced by the family
  template module `modules/autostart` (T3, template 1.1.1, byte-identical
  copy; sync_check gates it). Packaged builds now prefer the stable install
  location (`%LOCALAPPDATA%\dsh-helper\app\dsh-helper.exe`) when it exists
  and fall back to the current exe otherwise.
- Autostart self-heal (G4.1-3/5): `migrate_autostart()` runs at startup and
  silently rewrites a Run value whose exe no longer exists (old package
  folder deleted) - verified against a seeded dead link on the frozen build.
  When the value is absent the call is a strict no-op: it never creates a
  new autostart entry.
- Single source of truth (F2-01): the `autostart` key was removed from
  `config.json`; the registry value is now the only state, so the config and
  the Run key can no longer disagree.
- Build gate: `src\modules\autostart\autostart.py` added to the py_compile
  step; `paths.py`/`tray_kit.py` copies resynced to template 1.1.3 / 2.0.2
  (mechanism-only, call sites unchanged).
- Honest limitation: **the full stable-install mechanism (G4.1-1) is still
  not implemented** - nothing installs a build into `...\app\`, so on a
  machine without that folder autostart falls back to the versioned
  `release\dsh-helper-<version>\` path and a folder change can still strand
  it. Tracked in the README "known gaps" section.

## 1.8.1

- Internal structure: family template modules now live under
  `modules/` (imports via `from modules import ...`); sync_check and CI
  compile lists updated.
- Icons (G5): tray/taskbar/exe icons are now derived at build time from
  `resources/img/dsh-helper-icon.png` via `src/icons.py` (dual ico, 15-frame
  taskbar table for 100%-200% DPI) - the exe no longer ships the default
  PyInstaller icon.
- Quit (G4.1-4/G4.2-5): exiting the tray now asks for confirmation (red
  confirm button, cancel has default focus, Esc/close = cancel). A persistent
  "also stop the dsh service" checkbox (default off - dsh is released and
  keeps running) is saved the moment it is toggled. Previously quit silently
  killed the managed dsh.
- Build: release layout is now `release\dsh-helper-<ver>\` (exe carries no
  version); frozen smoke + deliverable checks are part of the gate; the CI
  release workflow runs the same build.bat chain (smoke skipped on CI - no
  dsh.cmd on runners); the smoke run's data root is redirected so builds
  never touch the developer's live config/log.

## 1.8.0

- Internal refactor (no behavior change): config/log/update paths now come from
  a `paths.py` module, rotating logging via `log_kit.py`, and the single-instance
  guard / URL masking via `tray_kit.py` - all byte-identical copies of the family
  template modules (my-diy-tool-template), verified by the build's sync_check gate.
- Bilingual README (baseline 8): `README.md` is now the English canonical
  version with `README.zh-CN.md` as the Chinese one, language switch lines on
  top of both; stale 1.6-era menu names and packaging paths refreshed. Both
  files now ship inside the release zip.

## 1.7.0

- Online update: "检查 dsh-helper 更新 / 下载并更新 dsh-helper" tray items backed
  by GitHub Releases (startup auto-check + 24h throttle, zip + sha256 verified,
  applied after tray quit via a one-shot robocopy script that restarts the exe).
- User data moved to `%LOCALAPPDATA%\dsh-helper\` (config.json + log\); the old
  exe-side config.json is migrated once on first run. The exe directory can now
  be replaced wholesale by the updater.
- Rotating log (1 MB × 3 backups, ~4 MB ceiling) instead of an unbounded file.
- Panel URL in the tray menu now masks the token (`token=••••••`); "复制面板地址"
  sits directly under the URL line and copies the full URL - the only way to get
  the token.
- Tray menu restructured to the house standard (read-only info header, updates,
  default entry = open panel, service control, business, open, preferences,
  quit last).
- Repository baseline: git/CI (tests + tag-triggered release), LICENSE,
  CHANGELOG, .gitignore; version now follows semver (single source in main.py).

## 1.6

- Initial public state: tray management for `dsh web` (start/stop/restart,
  panel, URL copy, status refresh), single-instance mutex, autostart with
  command-line match display, timestamped PyInstaller packages.
