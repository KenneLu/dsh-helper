# -*- coding: utf-8 -*-
"""temp_kit 标准件回归：四层清理 / 崩溃日志 / update 暂存例外 / 边界。

对应执行文档【五】回归测试用例 4-9（硬崩溃残留、N=3、年龄上限、并发边界、误删边界、
update 暂存不被误删）。用例 1-3 由 build.bat 的门禁覆盖（跑测试前后扫新增）。
"""
import atexit
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _cleanup import rmtree_cleanup  # noqa: E402

_ISOLATED_SCRATCH = None
if not os.environ.get("DSH_HELPER_SCRATCH_DIR"):
    _ISOLATED_SCRATCH = tempfile.mkdtemp(prefix="dsh-tempkit-test-")
    os.environ["DSH_HELPER_SCRATCH_DIR"] = _ISOLATED_SCRATCH
    atexit.register(lambda p=_ISOLATED_SCRATCH: rmtree_cleanup(p))

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
from template import temp_kit   # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("  ok  " if ok else "  FAIL") + " " + name + ("  " + str(detail) if not ok else ""),
          flush=True)
    if not ok:
        FAILS.append(name)


def _dirs():
    root = temp_kit.temp_root()
    return [p for p in root.iterdir() if p.is_dir()] if root.is_dir() else []


# 用例从干净状态开始：清掉本工具临时根的既有内容（否则上一条用例的残留会让计数漂移）。
_root = temp_kit.temp_root()
if _root.is_dir():
    for _p in list(_root.iterdir()):
        rmtree_cleanup(_p)
    rmtree_cleanup(_root)


# ---- 用例 5：N=3 触发（建第 4 个时最旧的被删）----
# 显式给每个目录递增的 mtime：同一秒建的目录 mtime 相同，sweep 的「最近 N 个」
# 顺序会不确定（真实使用里目录相差数秒，不会有这个问题）。
built = []
for index in range(5):
    path = temp_kit.scratch_dir("gate-test")
    stamp = time.time() - (5 - index) * 10
    os.utime(path, (stamp, stamp))
    built.append(path)
check("scratch_dir lands under %TEMP%/<APP_ID>/", built[0].parent == temp_kit.temp_root(),
      str(built[0]))
check("scratch_dir name = <scene>-<ts>-<rand>",
      len(built[0].name.split("-")) >= 4, built[0].name)
removed = temp_kit.sweep(keep=3, max_age=10 ** 9)
check("sweep keeps newest 3 (5 built -> 2 removed)", removed == 2, removed)
remaining = {p.name for p in _dirs()}
check("the 3 newest remain, the 2 oldest are gone",
      {p.name for p in built[2:]} <= remaining and not ({p.name for p in built[:2]} & remaining),
      sorted(remaining))

# ---- 用例 6：年龄上限触发（>24h 删，未超保留）----
old = temp_kit.scratch_dir("gate-old")
ancient = time.time() - 2 * 24 * 60 * 60
os.utime(old, (ancient, ancient))
fresh = temp_kit.scratch_dir("gate-fresh")
removed = temp_kit.sweep(keep=100, max_age=24 * 60 * 60)
check("sweep removes >24h only", removed == 1 and not old.exists() and fresh.exists(),
      (removed, old.exists(), fresh.exists()))

# ---- 用例 8：误删边界（非标准命名不动；%TEMP% 根下其他内容不动）----
staging = temp_kit.temp_root() / "dsh-helper-update-abc123"
staging.mkdir(parents=True, exist_ok=True)
temp_kit.sweep(keep=0, max_age=0)
check("update staging (<APP_ID>-update-*) NOT swept", staging.is_dir(), "was deleted")
stray = temp_kit.temp_root() / "not-a-scratch-dir"
stray.mkdir(parents=True, exist_ok=True)
temp_kit.sweep(keep=0, max_age=0)
check("non-standard entry NOT swept", stray.is_dir(), "was deleted")

# ---- 用例 4：硬崩溃残留被下次 sweep 清（进程被杀，退出钩子没跑）----
crashed = temp_kit.scratch_dir("gate-crash")
os.utime(crashed, (ancient, ancient))
removed = temp_kit.sweep(keep=0, max_age=24 * 60 * 60)
check("hard-crash residue swept on next sweep", removed >= 1 and not crashed.exists(),
      (removed, crashed.exists()))

# ---- 用例 4b：硬杀留的「新鲜」残留——下次 sweep 在 keep=3 内**保留** ----
# 口径：新鲜残留不因为「进程被硬杀」就被删；只有超过 keep=3 或超过 24h 才删。
for p in _dirs():
    rmtree_cleanup(p)
base_ts = time.time() - 60
fresh = temp_kit.scratch_dir("gate-fresh")
os.utime(fresh, (base_ts, base_ts))
removed = temp_kit.sweep(keep=3, max_age=24 * 60 * 60)
check("fresh residue within keep=3 is kept", removed == 0 and fresh.exists(),
      (removed, fresh.exists()))
# 第 4 个新鲜残留进来时，最旧的那个才被删（keep=3）；显式递进 mtime 避免 Windows 时钟分辨率并列。
more = []
for idx in range(3):
    entry = temp_kit.scratch_dir("gate-fresh")
    stamp = base_ts + (idx + 1) * 10
    os.utime(entry, (stamp, stamp))
    more.append(entry)
removed = temp_kit.sweep(keep=3, max_age=24 * 60 * 60)
check("4th fresh residue evicts the oldest (keep=3)",
      removed == 1 and not fresh.exists() and all(p.exists() for p in more),
      (removed, fresh.exists(), [p.exists() for p in more]))

# ---- 崩溃日志：一件一文件 + 保留 10 份 ----
crash_dir = temp_kit.temp_root() / "crash-test"
crash_base = time.time() - 200
written = []
for i in range(12):
    item = temp_kit.write_crash_log("gate-test", "boom-%d" % i, directory=crash_dir)
    if item is not None:
        stamp = crash_base + i * 10
        os.utime(item, (stamp, stamp))
    written.append(item)
check("crash log one-file-per-incident", all(w is not None for w in written), written[:2])
check("crash log keeps 10", len(list(crash_dir.iterdir())) == 10,
      len(list(crash_dir.iterdir())))
check("crash log name = <scene>-<ts>-<rand>.log",
      all(w.name.startswith("gate-test-") and w.name.endswith(".log") for w in written),
      written[0].name)
check("crash log content readable (rotated-out files are gone)",
      all("boom-" in w.read_text(encoding="utf-8") for w in written[-3:])
      and not written[0].exists(), "")

# ---- 崩溃日志兜底：首选不可写 → %TEMP%\<APP_ID>\crash\ + 警告；兜底目录不被 sweep 删 ----
# 用「父路径是普通文件」的目录触发首选写失败（mkdir 必失败，OSError）。
_blocker = temp_kit.temp_root() / "gate-blocker"
_blocker.write_text("x", encoding="utf-8")
_warns = []
_fallback = temp_kit.write_crash_log(
    "gate-fallback", "boom-fallback", directory=_blocker / "logs", warn=_warns.append)
check("unwritable preferred dir -> falls back to %TEMP%\\<APP_ID>\\crash\\",
      _fallback is not None and _fallback.parent == temp_kit.temp_root() / "crash",
      str(_fallback))
check("fallback prints a warning (silent fallback is as good as none)",
      any("用户数据区不可写" in w for w in _warns), _warns)
# 兜底目录**显式排除在 sweep 之外**：把它的 mtime 造到 3 天前（超过 24h），sweep 也不删。
os.utime(_fallback.parent, (ancient, ancient))
temp_kit.sweep(keep=0, max_age=24 * 60 * 60)
check("fallback dir is NOT swept (evidence must survive)",
      _fallback.parent.is_dir() and _fallback.exists(), str(_fallback.parent))

# ---- 清理 ----
for p in list(temp_kit.temp_root().iterdir()):
    if p.is_dir():
        rmtree_cleanup(p)
rmtree_cleanup(temp_kit.temp_root())
check("temp root cleaned up", not temp_kit.temp_root().exists(), str(temp_kit.temp_root()))
if _ISOLATED_SCRATCH:
    rmtree_cleanup(_ISOLATED_SCRATCH)

print("TEMP KIT TEST " + ("FAILED: " + ",".join(FAILS) if FAILS else "OK"), flush=True)
sys.exit(1 if FAILS else 0)
