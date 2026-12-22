# -*- coding: utf-8 -*-
"""Menyoo DX12 安装程序 —— 独立后端核心（仅 Python 标准库）。
所有写入操作真实调用 Menyoo 发行包内 scripts/install.ps1 或官方 GitHub Release。"""
import os, sys, re, json, time, shutil, zipfile, hashlib, tempfile, threading, subprocess, ctypes
from pathlib import Path
from datetime import datetime
from urllib import request as urlreq, error as urlerr

GH_REPO = 'joeplenty/menyoo-dx12'
GH_API = f'https://api.github.com/repos/{GH_REPO}/releases/latest'
MIRROR_PRESETS = {
    'gh-proxy': 'https://gh-proxy.com/',
    'ghfast': 'https://ghfast.top/',
    'ghproxy': 'https://mirror.ghproxy.com/',
}
FW_RULE = 'Menyoo DX12 Co-Op UDP'
APP_VERSION = '1.0.0'
RUNNER_RE = re.compile(r'^(vodka|larp|larpcity|gimzzy[^\\/]*|larp-amd|darner|mandy|victory|revictory|vesper)\.exe$', re.I)
EXE_LABELS = {
    'vodka.exe': 'Vodka', 'larp.exe': 'LARP / LarpCity', 'larpcity.exe': 'LarpCity',
    'larp-amd.exe': 'larp-amd', 'darner.exe': 'Darner', 'mandy.exe': 'Mandy',
    'victory.exe': 'VIctory', 'revictory.exe': 'ReVIctory', 'vesper.exe': 'Vesper',
}
OPENKEY_VK = {'F7': 118, 'F4': 115, 'F5': 116, 'F6': 117, 'F8': 119, 'F10': 121, 'Insert': 45}
LANGS = [('zh-CN', '简体中文'), ('en-US', 'English'), ('de-DE', 'Deutsch'), ('es-ES', 'Español'), ('fr-FR', 'Français'),
         ('it-IT', 'Italiano'), ('pt-BR', 'Português (BR)'), ('ru-RU', 'Русский'), ('tr-TR', 'Türkçe')]
OPENKEYS = ['F7', 'F4', 'F5', 'F6', 'F8', 'F10', 'Insert']
MODE_LABEL = {'trainer': 'Trainer（纯单机修改器）', 'online': 'Online Co-Op（纯共享世界联机）', 'both': 'Both（Trainer + Online Co-Op）'}
MODE_SHORT = {'trainer': 'Trainer', 'online': 'Online Co-Op', 'both': 'Both'}
NO_WINDOW = 0x08000000 if os.name == 'nt' else 0


def base_dir() -> Path:
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


BASE_DIR = base_dir()
CACHE_DIR = BASE_DIR / 'MenyooDX12InstallerData'
CACHE_DIR.mkdir(parents=True, exist_ok=True)
SETTINGS_FILE = CACHE_DIR / 'settings.json'


def log_line(text):
    try:
        with open(CACHE_DIR / 'installer.log', 'a', encoding='utf-8') as f:
            f.write(f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] {text}\n')
    except Exception:
        pass


def stamp():
    return datetime.now().strftime('%Y%m%d-%H%M%S')


def now_time():
    return datetime.now().strftime('%H:%M:%S')


def load_settings() -> dict:
    try:
        d = json.loads(SETTINGS_FILE.read_text(encoding='utf-8'))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def save_settings(d: dict) -> None:
    try:
        tmp = SETTINGS_FILE.with_name(SETTINGS_FILE.name + f'.tmp-{os.getpid()}')
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
        os.replace(tmp, SETTINGS_FILE)
    except Exception as e:
        log_line(f'settings save error: {e}')


def is_package_dir(p) -> bool:
    """是否为 Menyoo 发行包目录（安装源）：含 scripts\\install.ps1 与 dxgi.dll。"""
    try:
        d = Path(p)
        return (d / 'scripts' / 'install.ps1').is_file() and (d / 'dxgi.dll').is_file()
    except Exception:
        return False


_PKG_SKIP = re.compile(r'^(windows|program files|program files \(x86\)|programdata|\$recycle\.bin|system volume information|recovery|perflogs|msocache|config\.msi|users|node_modules|\.git|appdata|application data|local settings|templates|start menu|python[0-9.]*|nvidia|intel|amd|windowsapps|microsoft|packages|temp|tmp|cache|menyoodx12installerdata|menyoodx12|\.?vscode|\.?cache|android|ios)$', re.I)


def _nearby_package_dirs() -> list:
    """在 exe 同目录、父目录、子目录与祖父级邻目录中查找 Menyoo 包目录。"""
    out = []

    def add(p):
        try:
            if p and is_package_dir(p):
                r = str(Path(p).resolve())
                if r not in out:
                    out.append(r)
        except Exception:
            pass

    add(BASE_DIR)
    for base in (BASE_DIR.parent, BASE_DIR):
        try:
            add(base)
            for e in sorted(os.scandir(base), key=lambda x: x.name.lower()):
                if e.is_dir(follow_symlinks=False) and not _PKG_SKIP.match(e.name):
                    add(e.path)
        except Exception:
            pass
    try:
        gp = BASE_DIR.parent.parent
        for e in os.scandir(gp):
            if e.is_dir(follow_symlinks=False) and not _PKG_SKIP.match(e.name):
                add(e.path)
                try:
                    for e2 in os.scandir(e.path):
                        if e2.is_dir(follow_symlinks=False) and not _PKG_SKIP.match(e2.name):
                            add(e2.path)
                except Exception:
                    pass
    except Exception:
        pass
    return out


def _drive_scan_package_dirs() -> list:
    """浅层扫描 D/E/F/G（深度 ≤3、1.5s 超时），查找含 scripts\\install.ps1 与 dxgi.dll 的目录。"""
    out, visited = [], 0
    deadline = time.time() + 1.5

    def walk(root: Path, depth: int):
        nonlocal visited
        if depth > 3 or visited > 2500 or time.time() > deadline:
            return
        try:
            entries = [e for e in os.scandir(root) if e.is_dir(follow_symlinks=False)]
        except Exception:
            return
        for e in entries:
            if _PKG_SKIP.match(e.name):
                continue
            if visited > 2500 or time.time() > deadline:
                return
            visited += 1
            full = Path(e.path)
            if is_package_dir(full):
                try:
                    r = str(full.resolve())
                    if r not in out:
                        out.append(r)
                except Exception:
                    pass
                if depth >= 1:
                    continue
            if depth < 3:
                walk(full, depth + 1)

    for drive in ('D', 'E', 'F', 'G'):
        root = Path(drive + ':\\')
        if root.exists():
            walk(root, 0)
    return out


def find_package_dirs(deep: bool = False) -> list:
    st = load_settings()
    out = []

    def add(p):
        try:
            if p and is_package_dir(p):
                r = str(Path(p).resolve())
                if r not in out:
                    out.append(r)
        except Exception:
            pass

    add(st.get('packageDir', ''))
    for h in reversed(st.get('history') or []):
        add(h)
    add(os.environ.get('MENYOO_PKG', ''))
    for p in _nearby_package_dirs():
        add(p)
    if deep or not out:
        for p in _drive_scan_package_dirs():
            add(p)
    return out


_pkg_cache = {'ts': 0.0, 'data': None}


def _pkg_resolve(force: bool = False, deep: bool = False) -> dict:
    """解析 Menyoo 包目录：记住的位置（手动 / 上次自动）→ 环境变量 → exe 同目录与邻近 → 浅层扫描。"""
    if not force and not deep and _pkg_cache['data'] is not None and time.time() - _pkg_cache['ts'] < 6:
        return _pkg_cache['data']
    st = load_settings()
    saved = str(st.get('packageDir') or '').strip()
    locked = bool(st.get('packageLocked'))
    stale_old = ''
    res = {'dir': '', 'source': '', 'staleOld': '', 'locked': locked}
    if saved and is_package_dir(saved):
        res.update(dir=str(Path(saved).resolve()), source='manual' if locked else 'remembered')
    else:
        if saved:
            stale_old = saved
        env = os.environ.get('MENYOO_PKG', '').strip()
        if env and is_package_dir(env):
            res.update(dir=str(Path(env).resolve()), source='env')
        else:
            same = str(BASE_DIR.resolve())
            near = _nearby_package_dirs()
            if is_package_dir(same):
                res.update(dir=same, source='same-dir')
            elif near:
                res.update(dir=near[0], source='nearby')
            else:
                found = _drive_scan_package_dirs()
                if found:
                    res.update(dir=found[0], source='scan')
        if res['dir']:
            hist = [h for h in (st.get('history') or []) if h != res['dir']]
            hist.append(res['dir'])
            st.update(packageDir=res['dir'], history=hist[-8:])
            if stale_old:
                st['packageLocked'] = False
            save_settings(st)
            log_line(f'package located ({res["source"]}): {res["dir"]}')
        elif stale_old and st.get('packageDir'):
            st['packageDir'] = ''
            st['packageLocked'] = False
            save_settings(st)
    res['staleOld'] = stale_old
    _pkg_cache.update(ts=time.time(), data=res)
    return res


def resolve_package_dir() -> str:
    return _pkg_resolve()['dir']


def pkg_source_label(source: str) -> str:
    return {'manual': '手动指定', 'remembered': '上次位置', 'env': '环境变量 MENYOO_PKG', 'same-dir': '程序所在目录',
            'nearby': '邻近目录自动发现', 'scan': '自动扫描发现'}.get(source, '未定位')


def validate_package_dir(raw: str) -> dict:
    s = str(raw or '').strip().strip('"')
    if not s:
        return {'ok': False, 'kind': 'empty', 'message': '请输入或选择 Menyoo 安装包目录。'}
    p = Path(s).expanduser()
    try:
        p = p.resolve()
    except Exception:
        pass
    if not p.exists() or not p.is_dir():
        return {'ok': False, 'kind': 'missing', 'message': f'目录不存在：{p}'}
    if is_package_dir(p):
        ver = read_text(p / 'menyooStuff' / 'version.txt').strip() or '未知'
        return {'ok': True, 'kind': 'package', 'dir': str(p), 'version': ver, 'message': f'已识别 Menyoo 安装包：{ver}'}
    try:
        lower = [n.lower() for n in os.listdir(p)]
    except Exception:
        return {'ok': False, 'kind': 'invalid', 'message': f'无法读取目录：{p}'}
    if any(n.endswith('.rpf') or n == 'microsoftgame.config' for n in lower):
        return {'ok': False, 'kind': 'game-data', 'dir': str(p), 'message': '这是原始游戏数据目录，不是 Menyoo 安装包目录。'}
    info = inspect_dir(p)
    if info and info.get('exe'):
        return {'ok': False, 'kind': 'runner', 'dir': str(p), 'message': f'这是运行器目录（{info["name"]}），不是 Menyoo 安装包目录。安装包目录应包含 scripts\\install.ps1 与 dxgi.dll。'}
    if (p / 'scripts').is_dir() or any(n == 'install.ps1' for n in lower):
        return {'ok': False, 'kind': 'incomplete', 'dir': str(p), 'message': '该目录缺少 dxgi.dll 或 scripts\\install.ps1，不是完整的 Menyoo 安装包（请解压 Release ZIP 后选择其根目录）。'}
    return {'ok': False, 'kind': 'invalid', 'dir': str(p), 'message': '该目录不是 Menyoo 安装包：缺少 dxgi.dll 与 scripts\\install.ps1。'}


def set_package_dir(raw: str) -> dict:
    v = validate_package_dir(raw)
    if not v.get('ok'):
        raise CoreError(v.get('message', '无效的 Menyoo 安装包目录'))
    st = load_settings()
    hist = [h for h in (st.get('history') or []) if h != v['dir']]
    hist.append(v['dir'])
    st.update(packageDir=v['dir'], packageLocked=True, history=hist[-8:])
    save_settings(st)
    _pkg_cache['data'] = None; _pkg_cache['ts'] = 0
    _cache['ts'] = 0
    log_line(f'package dir set manually: {v["dir"]}')
    return pkg_info()


def auto_scan_package() -> dict:
    """强制重新扫描包目录；找到后记住（不锁定）并返回结果。"""
    _pkg_cache['data'] = None; _pkg_cache['ts'] = 0
    found = find_package_dirs(deep=True)
    if not found:
        res = _pkg_resolve(True)
        return {'ok': False, 'dir': '', 'candidates': [], 'staleOld': res.get('staleOld', ''),
                'message': '未在常见位置找到 Menyoo 安装包目录（需包含 scripts\\install.ps1 与 dxgi.dll）。请手动选择目录。'}
    st = load_settings()
    hist = [h for h in (st.get('history') or []) if h not in found]
    hist.extend(reversed(found))
    st.update(packageDir=found[0], packageLocked=False, history=hist[-8:])
    save_settings(st)
    _pkg_cache['ts'] = 0; _cache['ts'] = 0
    log_line(f'package auto scan found: {found}')
    return {'ok': True, 'dir': found[0], 'candidates': found, 'message': f'已定位到 Menyoo 安装包：{found[0]}'}


class CoreError(Exception):
    pass


def psq(s: str) -> str:
    return "'" + str(s).replace("'", "''") + "'"


def read_text(p) -> str:
    try:
        return Path(p).read_text(encoding='utf-8', errors='replace')
    except Exception:
        return ''


# ------------------------------------------------------------------ 包 / 系统信息
def pkg_info() -> dict:
    meta = _pkg_resolve()
    d = meta['dir']
    ok = bool(d) and is_package_dir(d)
    version = read_text(Path(d) / 'menyooStuff' / 'version.txt').strip() if d else ''
    dxgi = Path(d) / 'dxgi.dll' if d else None
    return {'ok': ok, 'dir': d, 'version': version or '未知', 'dxgiSize': dxgi.stat().st_size if (dxgi and dxgi.exists()) else 0,
            'previewExe': str(Path(d) / 'menyoo-preview.exe') if (d and (Path(d) / 'menyoo-preview.exe').exists()) else '',
            'source': meta.get('source', ''), 'locked': bool(meta.get('locked')), 'staleOld': meta.get('staleOld', '')}


def fw_status() -> bool:
    try:
        r = subprocess.run(['netsh', 'advfirewall', 'firewall', 'show', 'rule', f'name={FW_RULE}'],
                           capture_output=True, creationflags=NO_WINDOW, timeout=6)
        return r.returncode == 0
    except Exception:
        return False


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def registry_dirs() -> list:
    p = Path(os.environ.get('LOCALAPPDATA', '')) / 'MenyooDX12' / 'installed_dirs.txt'
    out = []
    for line in read_text(p).splitlines():
        s = line.strip().strip('"')
        if s and Path(s).exists():
            out.append(s)
    return out


# ------------------------------------------------------------------ 目录检测
def inspect_dir(d) -> dict | None:
    p = Path(d)
    if p.name.lower() == 'mods':
        try:
            if any(e.is_file() and RUNNER_RE.match(e.name) for e in os.scandir(p.parent)):
                return None  # 运行器目录下的 mods\ 子目录不是独立安装位置
        except Exception:
            pass
    try:
        entries = list(os.scandir(p))
    except Exception:
        return None
    files = [e.name for e in entries if e.is_file()]
    lower = [n.lower() for n in files]
    runner_exe = next((n for n in files if RUNNER_RE.match(n)), None)
    game_exe = next((n for n in files if n.lower() == 'game_scarlett_master.exe'), None)
    stuff, mods_flag = None, False
    for sp, is_mods in [(p / 'menyooStuff', False), (p / 'mods' / 'menyooStuff', True)]:
        markers = ['version.txt', 'menyooConfig.ini', '.menyoo_dxgi_installed', '.menyoo_version_installed', '.menyoo_mods_installed']
        if any((sp / m).exists() for m in markers):
            stuff, mods_flag = sp, is_mods
            break
    installed = None
    is_pkg = is_package_dir(p)
    if not is_pkg and stuff is not None:
        ver = read_text(stuff / 'version.txt').strip() or '未知'
        mode = read_text(stuff / 'install_mode.txt').strip().lower()
        if mode not in ('trainer', 'online', 'both'):
            mode = 'both'
        if mods_flag or (stuff / '.menyoo_mods_installed').exists():
            proxy = 'mods\\MenyooDX12.dll'
        elif (stuff / '.menyoo_version_installed').exists():
            proxy = 'version.dll'
        else:
            proxy = 'dxgi.dll'
        installed = {'version': ver, 'mode': mode, 'proxyRel': proxy, 'stuff': str(stuff),
                     'chaos': (stuff / 'plugins' / 'menyoo_chaos_pack.exe').exists() or (stuff / 'plugins' / 'menyoo_chaos_pack.dll').exists()}
    if not runner_exe and not installed and not game_exe and not is_pkg:
        return None
    third = bool(not is_pkg and not installed and 'dxgi.dll' in lower)
    label = EXE_LABELS.get((runner_exe or '').lower(), Path(runner_exe).stem if runner_exe else p.name)
    return {'id': str(p.resolve()).lower(), 'dir': str(p.resolve()), 'exe': runner_exe or '',
            'path': str(p / runner_exe) if runner_exe else '', 'name': label,
            'gameExe': str(p / game_exe) if game_exe else '', 'thirdParty': third,
            'thirdName': '现有 dxgi.dll（OptiScaler / ReShade 等）' if third else '', 'installed': installed,
            'isPackage': is_pkg}


def scan_candidates() -> list:
    dirs = set(registry_dirs())
    skip = re.compile(r'^(windows|program files|program files \(x86\)|programdata|\$recycle\.bin|system volume information|recovery|perflogs|msocache|config\.msi|users|node_modules|\.git|appdata|application data|local settings|templates|start menu|python[0-9.]*|nvidia|intel|amd|windowsapps|microsoft|packages|temp|tmp|cache|menyoodx12installerdata)$', re.I)
    visited = 0
    deadline = time.time() + 1.3

    def walk(root: Path, depth: int):
        nonlocal visited
        if depth > 2 or visited > 1800 or time.time() > deadline:
            return
        try:
            entries = [e for e in os.scandir(root) if e.is_dir(follow_symlinks=False)]
        except Exception:
            return
        for e in entries:
            if skip.match(e.name):
                continue
            if visited > 1800 or time.time() > deadline:
                return
            visited += 1
            full = Path(e.path)
            try:
                names = [n.lower() for n in os.listdir(full)]
            except Exception:
                continue
            if any(RUNNER_RE.match(n) or n == 'game_scarlett_master.exe' for n in names):
                info = inspect_dir(full)
                if info and (info['exe'] or info['installed']):
                    dirs.add(str(full.resolve()))
            if depth < 2:
                walk(full, depth + 1)

    for drive in ('D', 'E', 'F', 'G'):
        root = Path(drive + ':\\')
        if root.exists():
            walk(root, 0)
    roots = []
    pkg = resolve_package_dir()
    if pkg:
        roots += [Path(pkg).parent, Path(pkg).parent.parent]
    home = Path.home()
    roots += [home / 'Desktop', home / 'Downloads', home / 'Documents', home / 'Games']
    if os.environ.get('LOCALAPPDATA'):
        roots.append(Path(os.environ['LOCALAPPDATA']) / 'Programs')
    for r in roots:
        if not r.exists() or not r.is_dir():
            continue
        info = inspect_dir(r)
        if info and (info['exe'] or info['installed']):
            dirs.add(str(r.resolve()))
        walk(r, 1)
    return list(dirs)


_cache = {'ts': 0.0, 'data': None}


def build_state(force: bool = False) -> dict:
    if not force and _cache['data'] is not None and time.time() - _cache['ts'] < 4:
        return _cache['data']
    pkg = pkg_info()
    seen, runners = set(), []
    for d in scan_candidates():
        info = inspect_dir(d)
        if not info or info.get('isPackage'):
            continue
        key = info['dir'].lower()
        if key in seen or (not info['exe'] and not info['installed'] and not info['gameExe']):
            continue
        seen.add(key)
        runners.append(info)
    runners.sort(key=lambda r: (0 if r['installed'] else 1, r['name'].lower()))
    fw = fw_status()
    installed = []
    for r in runners:
        if r['installed']:
            rec = dict(r['installed'])
            rec.update({'runnerId': r['id'], 'dir': r['dir'], 'runnerName': r['name'], 'runnerExe': r['path'],
                        'gameExe': r['gameExe'], 'fw': bool(fw and r['installed']['mode'] != 'trainer')})
            installed.append(rec)
    data = {'appVersion': APP_VERSION, 'pkg': pkg, 'runners': runners, 'installed': installed, 'fwRule': fw,
            'admin': is_admin(), 'baseDir': str(BASE_DIR), 'cacheDir': str(CACHE_DIR)}
    _cache.update(ts=time.time(), data=data)
    return data


def validate_path(raw: str) -> dict:
    s = str(raw or '').strip().strip('"')
    if not s:
        return {'ok': False, 'kind': 'empty', 'message': '请输入或选择运行器目录。'}
    p = Path(s).expanduser()
    try:
        p = p.resolve()
    except Exception:
        pass
    if not p.exists() or not p.is_dir():
        return {'ok': False, 'kind': 'missing', 'message': f'目录不存在：{p}'}
    try:
        lower = [n.lower() for n in os.listdir(p)]
    except Exception:
        return {'ok': False, 'kind': 'invalid', 'message': f'无法读取目录：{p}'}
    if any(n.endswith('.rpf') or n == 'microsoftgame.config' for n in lower):
        return {'ok': False, 'kind': 'game-data', 'dir': str(p), 'message': '这是原始游戏数据目录（含 *.rpf / MicrosoftGame.Config），安装器不会写入此处。请改选运行器目录（含 vodka.exe / larp.exe）或使用 mods\\ 注入方式。'}
    if is_package_dir(p):
        return {'ok': False, 'kind': 'package', 'dir': str(p), 'message': '这是 Menyoo 安装包目录（更新释放用的安装源），不是运行器目录。请选择 Vodka、Larp\\bin 等运行器所在目录。'}
    info = inspect_dir(p)
    if info and (info['exe'] or info['installed']):
        return {'ok': True, 'kind': 'runner', 'dir': str(p), 'runner': info}
    if any(n == 'dxgi.dll' or n == 'd3d12core.dll' or n.endswith('.exe') for n in lower):
        return {'ok': True, 'kind': 'possible', 'dir': str(p), 'message': '目录可读，但未识别到常见运行器 exe；将交由安装脚本再次校验。'}
    return {'ok': False, 'kind': 'invalid', 'dir': str(p), 'message': '该目录里没有可识别的运行器 .exe 或 Menyoo 特征文件，请确认是否选对了文件夹。'}


# ------------------------------------------------------------------ PowerShell 调用
def run_ps(script: str, on_line=None, cwd=None, cancel_event=None, env=None):
    wrapped = "$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[System.Text.Encoding]::UTF8; $OutputEncoding=[Console]::OutputEncoding; " + script
    flags = NO_WINDOW
    p = subprocess.Popen(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', wrapped],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                         cwd=str(cwd or BASE_DIR), text=True, encoding='utf-8', errors='replace', bufsize=1,
                         creationflags=flags, env=env)
    try:
        for line in p.stdout:
            s = re.sub(r'\x1b\[[0-9;]*m', '', line.rstrip('\r\n'))
            if s != '' and on_line:
                on_line(s)
            if cancel_event is not None and cancel_event.is_set():
                try:
                    subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True, creationflags=NO_WINDOW, timeout=5)
                except Exception:
                    pass
                p.kill()
    finally:
        try:
            p.stdout.close()
        except Exception:
            pass
    try:
        code = p.wait(timeout=10)
    except Exception:
        code = -1
    return code


def run_install_script(pkg_dir: str, arg_line: str, on_line=None, cancel_event=None):
    script = Path(pkg_dir) / 'scripts' / 'install.ps1'
    if not script.exists():
        return -1
    return run_ps(f'& {psq(str(script))} {arg_line}', on_line, pkg_dir, cancel_event)


def classify(line: str) -> str:
    if re.search(r'(error|failed|exception|throw|refus|denied|cannot|not found|abort|cancel)', line, re.I):
        return 'bad'
    if re.search(r'(success|installed|complete|verified|added|allowed|removed|already|updated|\[ok\])', line, re.I):
        return 'ok'
    if re.search(r'(warn|skip|note|not elevated|uac|fallback)', line, re.I):
        return 'warn'
    return 'info'


# ------------------------------------------------------------------ INI 写入
def set_ini_value(lines: list, sec: str, key: str, val: str):
    start, end = -1, len(lines)
    for i, line in enumerate(lines):
        m = re.match(r'^\s*\[([^\]]+)\]\s*$', line)
        if m:
            if start >= 0:
                end = i
                break
            if m.group(1).lower() == sec.lower():
                start = i
    if start < 0:
        lines += ['', f'[{sec}]', f'{key} = {val}']
        return
    rx = re.compile(r'^\s*' + re.escape(key) + r'\s*=')
    for i in range(start + 1, end):
        if rx.match(lines[i]):
            lines[i] = f'{key} = {val}'
            return
    lines.insert(end, f'{key} = {val}')


def apply_overrides(stuff: str, ov: dict, emit):
    cfg = Path(stuff) / 'menyooConfig.ini'
    if not cfg.exists():
        emit('[配置] 未找到 menyooConfig.ini，跳过预置参数写入', 'warn')
        return
    bak = cfg.with_name(cfg.name + f'.installer-backup-{stamp()}')
    try:
        shutil.copy2(cfg, bak)
        emit(f'[配置] 已备份 → {bak.name}', 'info')
    except Exception as e:
        emit(f'[配置] 备份失败（继续）：{e}', 'warn')
    lines = read_text(cfg).splitlines()
    updates = []
    if ov.get('lang'):
        updates.append(('ui', 'language', str(ov['lang'])))
    if ov.get('openKey'):
        updates.append(('settings', 'open_key', str(OPENKEY_VK.get(ov['openKey'], ov['openKey']))))
    mapping = {'show_previews': ('settings', 'show_previews'), 'modern_ui': ('settings', 'modern_ui'),
               'display_fps': ('hud', 'display_fps'), 'god_mode': ('Persistent', 'god_mode'),
               'infinite_ammo': ('Persistent', 'infinite_ammo'), 'free_purchases': ('player', 'free_purchases'),
               'auto_tp_host': ('coop', 'auto_tp_host'), 'friendly_fire': ('coop', 'friendly_fire')}
    for k, v in (ov.get('presets') or {}).items():
        if k in mapping:
            updates.append((mapping[k][0], mapping[k][1], 'true' if v else 'false'))
    for sec, key, val in updates:
        set_ini_value(lines, sec, key, val)
    tmp = cfg.with_name(cfg.name + f'.tmp-{os.getpid()}')
    tmp.write_text('\r\n'.join(lines), encoding='utf-8')
    os.replace(tmp, cfg)
    emit(f'[配置] 已写入 {len(updates)} 项预置参数（原配置已备份）', 'ok')


def snapshot_configs(directory: str, emit):
    for sp in [Path(directory) / 'menyooStuff', Path(directory) / 'mods' / 'menyooStuff']:
        cfg = sp / 'menyooConfig.ini'
        if cfg.exists():
            bak = cfg.with_name(cfg.name + f'.installer-backup-{stamp()}')
            try:
                shutil.copy2(cfg, bak)
                emit(f'[备份] 现有配置已备份：{bak}', 'info')
            except Exception as e:
                emit(f'[备份] 备份失败（继续）：{e}', 'warn')


# ------------------------------------------------------------------ 安装 / 卸载 / 防火墙 worker
def install_worker(opts: dict, emit, cancel_event) -> dict:
    pkg = pkg_info()
    if not pkg['ok']:
        raise CoreError('安装包不完整：' + pkg['dir'])
    directory = str(Path(opts.get('dir', '')).resolve())
    mode = opts.get('mode')
    proxy = opts.get('proxy')
    if mode not in ('trainer', 'online', 'both'):
        raise CoreError('无效安装模式')
    if proxy not in ('dxgi', 'version', 'mods'):
        raise CoreError('无效注入方式')
    v = validate_path(directory)
    if not v['ok']:
        raise CoreError(v['message'])
    emit(f'[开始] {pkg["version"]} → {directory}', 'info')
    emit(f'[参数] 模式 {mode} · 代理 {proxy} · Chaos附加包 {"开" if opts.get("chaos") else "关"} · 防火墙 {"开" if opts.get("firewall") else "关"}', 'dim')
    snapshot_configs(directory, emit)
    args = f'-GameDir {psq(directory)} -Mode {mode} -ProxyName {proxy}'
    if opts.get('chaos') and mode != 'online':
        args += ' -WithChaosPack'

    def on_line(s):
        emit(s, classify(s))

    code = run_install_script(pkg['dir'], args, on_line, cancel_event)
    if cancel_event.is_set():
        raise CoreError('已取消')
    if code != 0:
        raise CoreError(f'install.ps1 退出码 {code}，请查看日志')
    fw_applied = False
    if opts.get('firewall') and mode != 'trainer':
        if fw_status():
            fw_applied = True
            emit('[防火墙] 规则已存在', 'ok')
        else:
            if not is_admin():
                emit('[防火墙] 需要管理员权限，将弹出 UAC 确认窗口…', 'warn')
            run_install_script(pkg['dir'], '-AllowCoopFirewall', on_line, cancel_event)
            fw_applied = fw_status()
            emit('[防火墙] 规则已添加：Menyoo DX12 Co-Op UDP（UDP 7788,27016-27020）' if fw_applied else '[防火墙] 规则未添加（UAC 被取消或权限不足），可稍后在「防火墙与工具」重试', 'ok' if fw_applied else 'warn')
    elif mode == 'trainer':
        emit('[防火墙] Trainer 模式不修改系统防火墙', 'dim')
    fresh = inspect_dir(directory)
    if not fresh or not fresh['installed']:
        raise CoreError('安装后未检测到 Menyoo 安装记录，可能安装未完成或被安全软件拦截')
    if opts.get('overrides'):
        apply_overrides(fresh['installed']['stuff'], opts['overrides'], emit)
        fresh = inspect_dir(directory) or fresh
    global _cache
    _cache['ts'] = 0
    rec = {'dir': directory, 'runnerId': directory.lower(), 'runnerName': fresh['name'], 'runnerExe': fresh['path'],
           'gameExe': fresh['gameExe'], **fresh['installed'], 'fw': bool(fw_applied and mode != 'trainer')}
    emit(f'[完成] 已安装 {rec["version"]} · {rec["proxyRel"]} · {rec["stuff"]}', 'ok')
    return {'record': rec}


def uninstall_worker(dirs: list, remove_fw: bool, emit, cancel_event) -> dict:
    pkg = pkg_info()
    if not pkg['ok']:
        raise CoreError('安装包不完整：' + pkg['dir'])
    if not dirs:
        raise CoreError('未选择任何安装位置')

    def on_line(s):
        emit(s, classify(s))

    removed, failed = [], []
    for d in dirs:
        emit(f'[卸载] {d}', 'info')
        code = run_install_script(pkg['dir'], f'-Uninstall -GameDir {psq(d)}', on_line, cancel_event)
        (removed if code == 0 else failed).append(d)
    if remove_fw:
        emit('[防火墙] 移除联机防火墙规则…', 'info')
        if not is_admin():
            emit('[防火墙] 需要管理员权限，将弹出 UAC 确认窗口…', 'warn')
        run_install_script(pkg['dir'], '-RemoveCoopFirewall', on_line, cancel_event)
        emit('[防火墙] 规则已移除' if not fw_status() else '[防火墙] 规则仍存在（可能取消了 UAC）', 'ok' if not fw_status() else 'warn')
    _cache['ts'] = 0
    if failed:
        raise CoreError('部分位置卸载失败：' + '；'.join(failed))
    emit(f'[完成] 已卸载 {len(removed)} 个位置', 'ok')
    return {'removed': removed, 'fw': fw_status()}


def firewall_worker(action: str, emit, cancel_event) -> dict:
    pkg = pkg_info()
    if not pkg['ok']:
        raise CoreError('安装包不完整')

    def on_line(s):
        emit(s, classify(s))

    if not is_admin():
        emit('[防火墙] 需要管理员权限，将弹出 UAC 确认窗口…', 'warn')
    run_install_script(pkg['dir'], '-RemoveCoopFirewall' if action == 'remove' else '-AllowCoopFirewall', on_line, cancel_event)
    fw = fw_status()
    emit('[防火墙] 当前状态：规则存在' if fw else '[防火墙] 当前状态：未配置', 'ok' if fw else 'warn')
    return {'fw': fw}


# ------------------------------------------------------------------ 更新 / 镜像
def normalize_prefix(s: str) -> str:
    p = str(s or '').strip()
    if not p:
        return ''
    if not re.match(r'^https?://', p, re.I):
        p = 'https://' + p
    if not p.endswith('/'):
        p += '/'
    if not re.match(r'^https?://[^\s/]+/?', p, re.I):
        return ''
    return p


def build_update_opts(channel='official', preset='gh-proxy', custom='', only_download=True) -> dict:
    prefix = ''
    if channel == 'mirror':
        if preset == 'custom':
            prefix = normalize_prefix(custom)
            if not prefix:
                raise CoreError('尚未填写有效的自定义镜像前缀')
        else:
            prefix = MIRROR_PRESETS.get(preset, MIRROR_PRESETS['gh-proxy'])
    only_download = only_download is not False
    api = (prefix + GH_API) if (prefix and not only_download) else GH_API
    return {'channel': channel, 'prefix': prefix, 'onlyDownload': only_download, 'apiUrl': api}


def http_text(url: str, timeout=25, accept='application/vnd.github+json') -> str:
    req = urlreq.Request(url, headers={'User-Agent': f'Menyoo-DX12-Installer/{APP_VERSION}', 'Accept': accept})
    try:
        with urlreq.urlopen(req, timeout=timeout) as r:
            return r.read().decode('utf-8', errors='replace')
    except urlerr.HTTPError as e:
        raise CoreError(f'HTTP {e.code}（{url}）')
    except Exception as e:
        raise CoreError(f'请求失败：{e}（{url}）')


def fetch_release(upd: dict) -> dict:
    txt = http_text(upd['apiUrl'])
    try:
        rel = json.loads(txt)
    except Exception:
        raise CoreError('版本接口返回内容不是有效 JSON（镜像可能不支持 API，请开启“仅加速 Release 下载”或切回官方直连）')
    tag = str(rel.get('tag_name') or '').strip()
    if not tag:
        raise CoreError('Release 缺少 tag_name')
    assets = rel.get('assets') or []
    asset = None
    for a in assets:
        if re.match(r'^Menyoo-DX12-v\d+(\.\d+)+-Windows-x64\.zip$', a.get('name', ''), re.I):
            asset = a
            break
    if not asset:
        asset = next((a for a in assets if re.match(r'^Menyoo-DX12-.*-Windows-x64\.zip$', a.get('name', ''), re.I)), None)
    sums = next((a for a in assets if re.match(r'^SHA256SUMS\.txt$', a.get('name', ''), re.I)), None)
    return {'tag': tag, 'name': rel.get('name') or tag, 'publishedAt': rel.get('published_at') or '',
            'htmlUrl': rel.get('html_url') or '', 'body': str(rel.get('body') or '')[:1200], 'asset': asset, 'sums': sums}


def parse_sums(text: str, asset_name: str) -> str:
    for line in str(text).splitlines():
        m = re.match(r'^([a-f0-9]{64})\s+\*?(.+)$', line.strip(), re.I)
        if m and m.group(2).strip() == asset_name:
            return m.group(1).lower()
    return ''


def ver_tuple(v: str):
    parts = re.findall(r'\d+', str(v or ''))
    return tuple(int(x) for x in (parts + ['0', '0', '0'])[:3])


def check_update(o: dict) -> dict:
    upd = build_update_opts(o.get('channel', 'official'), o.get('preset', 'gh-proxy'), o.get('custom', ''), o.get('onlyDownload', True))
    rel = fetch_release(upd)
    cur = pkg_info()['version']
    asset = rel['asset']
    return {'ok': True, 'current': cur, 'latest': rel['tag'], 'publishedAt': rel['publishedAt'], 'htmlUrl': rel['htmlUrl'],
            'assetName': asset['name'] if asset else '', 'assetSize': asset['size'] if asset else 0,
            'downloadUrl': (upd['prefix'] + asset['browser_download_url']) if asset else '',
            'updateAvailable': ver_tuple(rel['tag']) > ver_tuple(cur), 'channel': upd['channel'],
            'usingMirror': bool(upd['prefix']), 'apiUrl': upd['apiUrl'], 'notes': rel['body'][:600]}


def test_mirrors() -> dict:
    pkg = pkg_info()
    tag = pkg['version'] if pkg['version'].startswith('v') else 'v' + pkg['version']
    sum_url = f'https://github.com/{GH_REPO}/releases/download/{tag}/SHA256SUMS.txt'
    targets = [{'id': 'official', 'name': '官方直连', 'prefix': ''}] + [{'id': k, 'name': v.replace('https://', '').strip('/'), 'prefix': v} for k, v in MIRROR_PRESETS.items()]
    results = []

    def probe(t):
        t0 = time.time()
        try:
            txt = http_text(t['prefix'] + sum_url, 7, '*/*')
            if not re.search(r'Menyoo|SHA256|^[a-f0-9]{64}', txt, re.I | re.M):
                raise CoreError('响应内容异常')
            results.append({'id': t['id'], 'name': t['name'], 'ok': True, 'ms': int((time.time() - t0) * 1000)})
        except Exception as e:
            results.append({'id': t['id'], 'name': t['name'], 'ok': False, 'ms': int((time.time() - t0) * 1000), 'error': str(e)[:120]})

    threads = [threading.Thread(target=probe, args=(t,)) for t in targets]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    okon = sorted([x for x in results if x['ok']], key=lambda x: x['ms'])
    order = {t['id']: i for i, t in enumerate(targets)}
    results.sort(key=lambda x: order[x['id']])
    return {'ok': True, 'results': results, 'fastest': okon[0]['id'] if okon else ''}


# ------------------------------------------------------------------ 安装包目录同步 / 备份
def _files_differ(a: Path, b: Path) -> bool:
    try:
        if a.stat().st_size != b.stat().st_size:
            return True
        with open(a, 'rb') as fa, open(b, 'rb') as fb:
            while True:
                x = fa.read(262144); y = fb.read(262144)
                if x != y:
                    return True
                if not x:
                    return False
    except Exception:
        return True


def backup_package_files(new_root: Path, dest_root: Path, old_ver: str, emit) -> dict:
    """仅备份将被新版替换（内容不同）的包文件；保留最近一份备份。"""
    base = CACHE_DIR / 'backup'
    base.mkdir(parents=True, exist_ok=True)
    for old in base.glob('pkg-*'):
        if old.is_dir():
            shutil.rmtree(old, ignore_errors=True)
    safe_ver = re.sub(r'[^0-9A-Za-z._-]', '', str(old_ver or 'pkg')) or 'pkg'
    bdir = base / f'pkg-{safe_ver}-{stamp()}'
    bdir.mkdir(parents=True, exist_ok=True)
    count = total = 0
    added = []
    for dirpath, _dirnames, filenames in os.walk(new_root):
        for fn in filenames:
            src = Path(dirpath) / fn
            rel = src.relative_to(new_root)
            dst = dest_root / rel
            if dst.is_file():
                if _files_differ(src, dst):
                    out = bdir / rel
                    out.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(dst, out)
                    count += 1; total += dst.stat().st_size
            else:
                added.append(str(rel))
    try:
        (bdir / '_manifest.json').write_text(json.dumps({'old': old_ver, 'added': added}, ensure_ascii=False), encoding='utf-8')
    except Exception:
        pass
    emit(f'[备份] 已备份将被替换的 {count} 个文件（{total / 1048576:.1f} MB），新增 {len(added)} 个 → {bdir}', 'info')
    return {'dir': str(bdir), 'count': count, 'bytes': total, 'added': len(added)}


def rollback_package_files(dest_root: Path, backup_dir: str, emit) -> int:
    if not backup_dir or not Path(backup_dir).is_dir():
        return 0
    n = removed = 0
    b = Path(backup_dir)
    try:
        manifest = json.loads((b / '_manifest.json').read_text(encoding='utf-8'))
        for rel in manifest.get('added') or []:
            fp = dest_root / rel
            try:
                if fp.is_file():
                    fp.unlink(); removed += 1
            except Exception:
                pass
    except Exception:
        pass
    for dirpath, _dirnames, filenames in os.walk(b):
        for fn in filenames:
            if fn == '_manifest.json' and Path(dirpath) == b:
                continue
            src = Path(dirpath) / fn
            rel = src.relative_to(b)
            dst = dest_root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst); n += 1
    emit(f'[回滚] 已恢复 {n} 个备份文件、移除 {removed} 个新增文件', 'warn')
    return n


_HOTSWAP_OLD = re.compile(r'\.old\.\d{8}_\d{6}_\d+$')


def _list_hotswap_old(root: Path) -> set:
    out = set()
    for dirpath, _dirnames, filenames in os.walk(root):
        for fn in filenames:
            if _HOTSWAP_OLD.search(fn):
                out.add(str(Path(dirpath) / fn))
    return out


def sync_package_dir(pkg_root, dest_dir, tag, on_line=None, cancel_event=None) -> int:
    """调用新版 install.ps1 的 Sync-ExtractedPackageIntoDir，把新包合入现有包目录（保留用户数据）。"""
    script = (
        f"$__src = {psq(str(Path(pkg_root) / 'scripts' / 'install.ps1'))}; "
        "$__t = $null; $__e = $null; "
        "$__ast = [System.Management.Automation.Language.Parser]::ParseFile($__src, [ref]$__t, [ref]$__e); "
        "if ($__e -and $__e.Count -gt 0) { throw '解析新版 install.ps1 失败' }; "
        "$__funcs = $__ast.FindAll({ param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] }, $true); "
        "foreach ($__f in $__funcs) { Invoke-Expression $__f.Extent.Text }; "
        f"$RepoRoot = {psq(str(dest_dir))}; "
        f"Sync-ExtractedPackageIntoDir {psq(str(pkg_root))} $RepoRoot {psq(str(tag))}"
    )
    return run_ps(script, on_line, str(dest_dir), cancel_event)


def update_worker(o: dict, emit, cancel_event) -> dict:
    global _cache
    pkg = pkg_info()
    if not pkg['ok']:
        raise CoreError('未定位到有效的 Menyoo 安装包：请先在首页「自动扫描」或「更换目录」指定 Menyoo 目录')
    do_pkg = o.get('updatePackage', True) is not False
    do_runners = o.get('updateRunners', True) is not False
    upd = build_update_opts(o.get('channel', 'official'), o.get('preset', 'gh-proxy'), o.get('custom', ''), o.get('onlyDownload', True))
    targets = []
    for d in (o.get('targets') or []):
        try:
            p = str(Path(d).resolve())
        except Exception:
            p = str(d)
        if p not in targets:
            targets.append(p)
    if not do_pkg and not (do_runners and targets):
        raise CoreError('未选择要更新的内容：请至少勾选本地安装包或一个已安装位置')
    emit(f'[通道] {"镜像加速 " + upd["prefix"] if upd["prefix"] else "官方直连"}{"（仅下载走镜像）" if upd["prefix"] and upd["onlyDownload"] else ""}', 'info')
    emit(f'[范围] {"更新本地安装包" if do_pkg else "不更新包目录"} · {"覆盖 " + str(len(targets)) + " 个已安装位置" if (do_runners and targets) else "不覆盖运行器"}', 'dim')
    rel = fetch_release(upd)
    emit(f'[版本] 本地安装包 {pkg["version"]} → 最新 {rel["tag"]}', 'info')
    need = ver_tuple(rel['tag']) > ver_tuple(pkg['version']) or bool(o.get('repair'))
    if not need:
        emit(f'[更新] 当前版本已是最新（{pkg["version"]}），未执行写入', 'ok')
        return {'updated': False, 'latest': rel['tag'], 'results': [], 'packageUpdated': False}
    asset, sums = rel['asset'], rel['sums']
    if not asset:
        raise CoreError('该 Release 中没有 Windows x64 ZIP 资产')
    if not sums:
        raise CoreError('该 Release 缺少 SHA256SUMS.txt，出于安全原因中止更新')
    dl_url = upd['prefix'] + asset['browser_download_url']
    sums_url = upd['prefix'] + sums['browser_download_url']
    emit(f'[校验文件] {sums_url}', 'dim')
    sums_txt = http_text(sums_url, 30, '*/*')
    expected = parse_sums(sums_txt, asset['name'])
    if not expected:
        raise CoreError(f'SHA256SUMS.txt 中未找到 {asset["name"]} 的校验值，已中止')
    temp_root = CACHE_DIR / 'temp'
    temp_root.mkdir(parents=True, exist_ok=True)
    work = temp_root / f'update-{stamp()}'
    work.mkdir(parents=True, exist_ok=True)
    zip_path = work / asset['name']
    size = int(asset.get('size') or 0)
    emit(f'[下载] {asset["name"]}（{size / 1048576:.1f} MB）', 'info')
    req = urlreq.Request(dl_url, headers={'User-Agent': f'Menyoo-DX12-Installer/{APP_VERSION}'})
    h = hashlib.sha256()
    got, last = 0, -1
    try:
        with urlreq.urlopen(req, timeout=40) as resp, open(zip_path, 'wb') as f:
            while True:
                if cancel_event.is_set():
                    raise CoreError('已取消')
                chunk = resp.read(262144)
                if not chunk:
                    break
                h.update(chunk)
                f.write(chunk)
                got += len(chunk)
                pct = min(99, int(got / size * 100)) if size else 0
                if pct >= last + 10 or (pct == 99 and last != 99):
                    last = pct
                    emit(f'[下载] {pct}% · {got / 1048576:.1f} MB', 'dim')
        if h.hexdigest() != expected:
            raise CoreError('SHA256 校验失败：下载文件与官方 SHA256SUMS.txt 不一致，已中止（镜像可能被篡改或文件损坏）')
        emit(f'[校验] SHA256 校验通过（{expected[:12]}…）', 'ok')
        extract = work / 'extracted'
        emit('[解压] 正在解压更新包…', 'info')
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(extract)
        pkg_root = extract if (extract / 'dxgi.dll').exists() else None
        if pkg_root is None:
            for child in extract.iterdir():
                if child.is_dir() and (child / 'dxgi.dll').exists():
                    pkg_root = child
                    break
        if pkg_root is None:
            raise CoreError('解压后的更新包中未找到 dxgi.dll')
        if not (pkg_root / 'scripts' / 'install.ps1').is_file():
            raise CoreError('解压后的更新包缺少 scripts\\install.ps1，已中止')
        emit(f'[更新包] 已解压：{pkg_root}', 'dim')

        def on_line(s):
            emit(s, classify(s))

        pkg_updated, backup_dir = False, ''
        if do_pkg:
            dest = Path(pkg['dir'])
            emit(f'[安装包] 正在备份将被替换的文件（保留exe、缓存与用户数据）…', 'info')
            try:
                backup_dir = backup_package_files(Path(pkg_root), dest, pkg['version'], emit)['dir']
            except Exception as e:
                raise CoreError(f'备份将被替换的包文件失败，已中止：{e}')
            before_old = _list_hotswap_old(dest)
            emit(f'[安装包] 正在释放 {rel["tag"]} 到 {dest}', 'info')
            code = sync_package_dir(str(pkg_root), str(dest), rel['tag'], on_line, cancel_event)
            if cancel_event.is_set():
                rollback_package_files(dest, backup_dir, emit)
                raise CoreError('已取消（安装包目录已回滚）')
            if code != 0:
                rollback_package_files(dest, backup_dir, emit)
                raise CoreError(f'释放新版本到安装包目录失败（同步脚本退出码 {code}），已回滚到 {pkg["version"]}')
            for fp in _list_hotswap_old(dest) - before_old:
                try:
                    Path(fp).unlink()
                except Exception:
                    pass
            _pkg_cache['data'] = None; _pkg_cache['ts'] = 0; _cache['ts'] = 0
            now_pkg = pkg_info()
            if not now_pkg['ok'] or ver_tuple(now_pkg['version']) < ver_tuple(rel['tag']):
                rollback_package_files(dest, backup_dir, emit)
                raise CoreError(f'释放后版本校验异常（当前 {now_pkg.get("version")}，期望 {rel["tag"]}），已回滚')
            pkg_updated = True
            emit(f'[安装包] 已释放到 {rel["tag"]}：{dest}', 'ok')

        results = []
        if do_runners:
            for d in targets:
                info = inspect_dir(d)
                if not info or not info['installed']:
                    results.append({'dir': d, 'ok': False, 'error': '未检测到现有 Menyoo 安装'})
                    emit(f'[跳过] {d}：未检测到现有安装', 'warn')
                    continue
                ins = info['installed']
                proxy_arg = 'mods' if ins['proxyRel'].startswith('mods') else ('version' if ins['proxyRel'] == 'version.dll' else 'dxgi')
                emit(f'[更新] {d}（保留模式 {ins["mode"]} · 代理 {proxy_arg}）', 'info')
                args = f'-GameDir {psq(d)} -Mode {ins["mode"]} -ProxyName {proxy_arg}'
                if ins['chaos'] and ins['mode'] != 'online':
                    args += ' -WithChaosPack'
                code = run_install_script(str(pkg_root), args, on_line, cancel_event)
                if code == 0:
                    now = inspect_dir(d)
                    results.append({'dir': d, 'ok': True, 'version': now['installed']['version'] if now and now['installed'] else rel['tag']})
                    emit(f'[更新] 完成：{d}', 'ok')
                else:
                    results.append({'dir': d, 'ok': False, 'error': f'安装脚本退出码 {code}'})
                    emit(f'[更新] 失败：{d}', 'bad')
        _cache['ts'] = 0; _pkg_cache['ts'] = 0
        if results and not all(r['ok'] for r in results):
            raise CoreError('部分或全部位置更新失败，请查看日志')
        parts = []
        if pkg_updated:
            parts.append('本地安装包')
        if results:
            parts.append(f'{len(results)} 个位置')
        emit(f'[完成] 已更新到 {rel["tag"]}（{" + ".join(parts) or "无写入"}）', 'ok')
        return {'updated': True, 'tag': rel['tag'], 'packageUpdated': pkg_updated, 'results': results, 'backup': backup_dir}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def pick_folder(title='选择运行器目录') -> str:
    script = ("Add-Type -AssemblyName System.Windows.Forms; $d = New-Object System.Windows.Forms.FolderBrowserDialog; "
              f"$d.Description = {psq(title)}; $d.ShowNewFolderButton = $false; "
              "if ($d.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { Write-Output $d.SelectedPath }")
    import base64
    b64 = base64.b64encode(script.encode('utf-16le')).decode('ascii')
    try:
        r = subprocess.run(['powershell.exe', '-NoProfile', '-STA', '-EncodedCommand', b64],
                           capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180)
        return (r.stdout or '').strip()
    except Exception:
        return ''


def launch_preview() -> None:
    p = pkg_info()['previewExe']
    if not p:
        raise CoreError('未找到 menyoo-preview.exe')
    subprocess.Popen([p], cwd=str(Path(p).parent), creationflags=0x00000008)


def launch_runner(directory: str) -> None:
    info = inspect_dir(directory)
    if not info or not info['exe']:
        raise CoreError('未在该目录找到运行器 .exe')
    subprocess.Popen([info['path']], cwd=directory, creationflags=0x00000008)


# ------------------------------------------------------------------ 自检 CLI
if __name__ == '__main__':
    if '--selftest' in sys.argv:
        t0 = time.time()
        s = build_state(True)
        print('BASE_DIR', BASE_DIR)
        print('CACHE_DIR', CACHE_DIR)
        print('package', s['pkg']['ok'], s['pkg']['version'], s['pkg']['dir'], 'source=' + s['pkg'].get('source', ''), 'locked=' + str(s['pkg'].get('locked')))
        print('admin', s['admin'], 'fw', s['fwRule'], 'scan_ms', int((time.time() - t0) * 1000))
        print('runners', [(r['name'], r['dir'], r['exe'], bool(r['installed']), r['thirdParty']) for r in s['runners']])
        print('installed', [(i['runnerName'], i['version'], i['mode']) for i in s['installed']])
        print('validate-empty', validate_path('')['message'])
        print('validate-missing', validate_path(r'Z:\no\such\dir')['kind'])
        if '--update' in sys.argv:
            try:
                print('check-update', {k: v for k, v in check_update({'channel': 'official'}).items() if k in ('ok', 'current', 'latest', 'updateAvailable', 'assetName', 'assetSize')})
            except Exception as e:
                print('check-update error', e)
        if '--mirrors' in sys.argv:
            print('mirrors', test_mirrors())
