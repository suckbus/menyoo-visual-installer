# -*- coding: utf-8 -*-
"""Menyoo DX12 中文安装程序 · 界面重做版（参照 Vodka 启动器设计语言：单色编辑排版 + 单一强调色 + 细线卡片 + 紧凑列表行）。"""
import os, sys, html, ctypes, queue, threading, time
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QSize
from PySide6.QtGui import QFont, QIcon, QFontMetrics
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QGridLayout, QStackedWidget, QScrollArea, QLineEdit, QComboBox, QCheckBox, QProgressBar,
    QTextEdit, QDialog, QFileDialog, QMessageBox, QSizePolicy, QButtonGroup,
)
import core

APP_NAME = 'Menyoo DX12 安装程序'
VERSION = '1.1.1'
NAV = [('install', '安装向导'), ('update', '更新与修复'), ('uninstall', '卸载与备份'), ('tools', '防火墙与工具'), ('about', '关于')]
STEPS = ['环境检测', '安装模式', '运行器目录', '注入方式', '选项与参数', '安装进度', '完成']

THEMES = {
    'neon': dict(bg='#0a0f17', panel='#0f1621', surface='#141d2b', hover='#1b2637', border='#1f2b3e', border2='#30425c',
                 fg='#e9f1fb', muted='#94a5bc', subtle='#6b7c94', accent='#3ad8ff', accentFg='#04131d', accentBg='#0e2a3a',
                 ok='#3fe0a6', okBg='#0e2c25', warn='#ffb454', warnBg='#33281a', danger='#ff6482', dangerBg='#351a23', log='#070c14'),
    'light': dict(bg='#eef2f7', panel='#ffffff', surface='#f6f8fc', hover='#eaf1fb', border='#dde5f0', border2='#bccbe0',
                  fg='#12203a', muted='#55677f', subtle='#7b8ca3', accent='#2563eb', accentFg='#ffffff', accentBg='#e3edfd',
                  ok='#0e8a63', okBg='#e0f4ec', warn='#a85008', warnBg='#fbf0e0', danger='#cf2f3f', dangerBg='#fce7e9', log='#0d1624'),
    'vice': dict(bg='#130811', panel='#1b0b19', surface='#241021', hover='#30152b', border='#3a1a34', border2='#57294c',
                 fg='#fbeef6', muted='#c59bb9', subtle='#94708b', accent='#ff4f9e', accentFg='#26060f', accentBg='#3b152c',
                 ok='#62e6b4', okBg='#153629', warn='#ffc24d', warnBg='#382b19', danger='#ff6b6b', dangerBg='#3b1a1d', log='#0e050c'),
}
LOG_COLORS = {'info': '#8fc7ff', 'ok': '#5fe0a8', 'warn': '#ffb454', 'bad': '#ff7d92', 'dim': '#8b9bb0'}


def qss(p):
    return f"""
* {{ font-family:'Segoe UI Variable Text','Segoe UI','Microsoft YaHei UI','Microsoft YaHei',sans-serif; font-size:13.5px; color:{p['fg']}; }}
QMainWindow, QWidget#root {{ background:{p['bg']}; }}
QWidget#rail {{ background:{p['bg']}; border-right:1px solid {p['border']}; }}
QLabel#wordmark {{ font-family:'Segoe UI','Arial',sans-serif; font-style:italic; font-weight:900; font-size:25px; letter-spacing:-0.5px; }}
QLabel#wordBadge {{ background:{p['accent']}; color:{p['accentFg']}; font-size:10px; font-weight:800; border-radius:3px; padding:2px 6px; }}
QLabel#wordSub {{ font-size:11px; color:{p['subtle']}; }}
QPushButton#navBtn {{ text-align:left; padding:0 12px; height:38px; border:0; border-radius:6px; background:transparent; color:{p['muted']}; font-size:13.5px; font-weight:500; }}
QPushButton#navBtn:hover {{ background:{p['surface']}; color:{p['fg']}; }}
QPushButton#navBtn:checked {{ background:{p['surface']}; color:{p['fg']}; font-weight:700; }}
QLabel#ssK {{ font-family:'Cascadia Mono','Consolas',monospace; font-size:10.5px; color:{p['subtle']}; }}
QLabel#ssV {{ font-size:12.5px; font-weight:700; }}
QLabel#ssS {{ font-size:11px; color:{p['muted']}; }}
QFrame#topbar {{ background:{p['panel']}; border-bottom:1px solid {p['border']}; }}
QLabel#pageTitle {{ font-size:15px; font-weight:700; }}
QLabel#pageMeta {{ font-family:'Cascadia Mono','Consolas',monospace; font-size:11.5px; color:{p['muted']}; }}
QPushButton[cls="themeBtn"] {{ height:26px; padding:0 9px; border:1px solid {p['border']}; border-radius:13px; background:transparent; color:{p['muted']}; font-size:11.5px; }}
QPushButton[cls="themeBtn"]:hover {{ border-color:{p['border2']}; color:{p['fg']}; }}
QPushButton[cls="themeBtn"]:checked {{ background:{p['accent']}; border-color:{p['accent']}; color:{p['accentFg']}; font-weight:700; }}
QScrollArea {{ border:0; background:transparent; }}
QWidget#pageBody {{ background:transparent; }}
QLabel[cls="h1"] {{ font-size:22px; font-weight:800; }}
QLabel[cls="lead"] {{ font-size:12.5px; color:{p['muted']}; }}
QLabel[cls="cardTitle"] {{ font-size:13.5px; font-weight:700; }}
QLabel[cls="cardSub"] {{ font-size:12px; color:{p['muted']}; }}
QLabel[cls="muted"] {{ color:{p['muted']}; font-size:12px; }}
QLabel[cls="small"] {{ font-size:12px; color:{p['muted']}; }}
QLabel[cls="mono"] {{ font-family:'Cascadia Mono','Consolas',monospace; font-size:11.5px; color:{p['muted']}; }}
QLabel[cls="kv"] {{ color:{p['fg']}; font-size:12.5px; }}
QLabel[cls="kvKey"] {{ color:{p['muted']}; font-size:12.5px; }}
QLabel[cls="path"] {{ font-family:'Cascadia Mono','Consolas',monospace; font-size:11.5px; color:{p['muted']}; background:{p['surface']}; border:1px solid {p['border']}; border-radius:5px; padding:8px 10px; }}
QFrame[cls="card"] {{ background:{p['panel']}; border:1px solid {p['border']}; border-radius:7px; }}
QWidget#cardHead {{ background:transparent; }}
QFrame[cls="line"] {{ background:{p['border']}; border:0; max-height:1px; min-height:1px; }}
QFrame[cls="row"] {{ background:transparent; border:0; border-bottom:1px solid {p['border']}; }}
QLabel[cls="rowTitle"] {{ font-size:13px; font-weight:600; }}
QLabel[cls="rowDesc"] {{ font-size:11.5px; color:{p['muted']}; }}
QLabel[cls="tag"] {{ font-size:10.5px; font-weight:700; border-radius:3px; padding:1px 6px; }}
QLabel[cls="tagLow"] {{ color:{p['ok']}; background:{p['okBg']}; font-size:10.5px; font-weight:700; border-radius:3px; padding:1px 6px; }}
QLabel[cls="tagMid"] {{ color:{p['warn']}; background:{p['warnBg']}; font-size:10.5px; font-weight:700; border-radius:3px; padding:1px 6px; }}
QLabel[cls="tagSys"] {{ color:{p['accent']}; background:{p['accentBg']}; font-size:10.5px; font-weight:700; border-radius:3px; padding:1px 6px; }}
QLabel[cls="badgeOk"] {{ color:{p['ok']}; background:{p['okBg']}; font-size:11px; font-weight:600; border-radius:4px; padding:1px 7px; }}
QLabel[cls="badgeWarn"] {{ color:{p['warn']}; background:{p['warnBg']}; font-size:11px; font-weight:600; border-radius:4px; padding:1px 7px; }}
QLabel[cls="badgeBad"] {{ color:{p['danger']}; background:{p['dangerBg']}; font-size:11px; font-weight:600; border-radius:4px; padding:1px 7px; }}
QLabel[cls="badgeAccent"] {{ color:{p['accent']}; background:{p['accentBg']}; font-size:11px; font-weight:600; border-radius:4px; padding:1px 7px; }}
QLabel[cls="badgeMuted"] {{ color:{p['muted']}; background:{p['surface']}; border:1px solid {p['border']}; font-size:11px; border-radius:4px; padding:1px 7px; }}
QLabel[cls="markOk"] {{ color:{p['ok']}; font-size:14px; font-weight:800; }}
QLabel[cls="markWarn"] {{ color:{p['warn']}; font-size:14px; font-weight:800; }}
QLabel[cls="markBad"] {{ color:{p['danger']}; font-size:14px; font-weight:800; }}
QLabel[cls="bannerOk"], QLabel[cls="bannerWarn"], QLabel[cls="bannerBad"], QLabel[cls="bannerInfo"] {{ border-radius:5px; padding:9px 12px; font-size:12.5px; }}
QLabel[cls="bannerOk"] {{ background:{p['okBg']}; border:1px solid {p['ok']}; }}
QLabel[cls="bannerWarn"] {{ background:{p['warnBg']}; border:1px solid {p['warn']}; }}
QLabel[cls="bannerBad"] {{ background:{p['dangerBg']}; border:1px solid {p['danger']}; }}
QLabel[cls="bannerInfo"] {{ background:{p['accentBg']}; border:1px solid {p['accent']}; }}
QPushButton[cls="primary"] {{ height:32px; padding:0 14px; border:1px solid {p['accent']}; border-radius:5px; background:{p['accent']}; color:{p['accentFg']}; font-weight:700; font-size:12.5px; }}
QPushButton[cls="primary"]:hover {{ border-color:{p['fg']}; }}
QPushButton[cls="primary"]:disabled {{ background:{p['surface']}; border-color:{p['border']}; color:{p['subtle']}; }}
QPushButton[cls="secondary"] {{ height:32px; padding:0 12px; border:1px solid {p['border2']}; border-radius:5px; background:{p['surface']}; color:{p['fg']}; font-size:12.5px; font-weight:600; }}
QPushButton[cls="secondary"]:hover {{ background:{p['hover']}; }}
QPushButton[cls="secondary"]:disabled {{ color:{p['subtle']}; border-color:{p['border']}; }}
QPushButton[cls="quiet"] {{ height:30px; padding:0 9px; border:1px solid transparent; border-radius:5px; background:transparent; color:{p['muted']}; font-size:12.5px; }}
QPushButton[cls="quiet"]:hover {{ background:{p['surface']}; border-color:{p['border']}; color:{p['fg']}; }}
QPushButton[cls="quiet"]:disabled {{ color:{p['subtle']}; }}
QPushButton[cls="danger"] {{ height:32px; padding:0 12px; border:1px solid {p['danger']}; border-radius:5px; background:{p['dangerBg']}; color:{p['danger']}; font-weight:700; font-size:12.5px; }}
QPushButton[cls="danger"]:hover {{ background:{p['danger']}; color:#ffffff; }}
QPushButton[cls="dangerSolid"] {{ height:32px; padding:0 14px; border:1px solid {p['danger']}; border-radius:5px; background:{p['danger']}; color:#ffffff; font-weight:700; font-size:12.5px; }}
QPushButton[cls="dangerSolid"]:disabled {{ background:{p['surface']}; border-color:{p['border']}; color:{p['subtle']}; }}
QPushButton[cls="optRow"] {{ text-align:left; padding:10px 13px; border:1px solid {p['border']}; border-radius:6px; background:{p['surface']}; color:{p['muted']}; font-size:12.5px; }}
QPushButton[cls="optRow"]:hover {{ border-color:{p['border2']}; color:{p['fg']}; }}
QPushButton[cls="optRow"]:checked {{ border-color:{p['accent']}; background:{p['accentBg']}; color:{p['fg']}; font-weight:600; }}
QPushButton[cls="bar"] {{ border:0; border-radius:2px; background:{p['border']}; min-height:4px; max-height:4px; }}
QPushButton[cls="barDone"] {{ border:0; border-radius:2px; background:{p['accent']}; min-height:4px; max-height:4px; }}
QPushButton[cls="barCur"] {{ border:0; border-radius:2px; background:{p['fg']}; min-height:4px; max-height:4px; }}
QComboBox, QLineEdit {{ height:30px; background:{p['surface']}; border:1px solid {p['border2']}; border-radius:5px; padding:0 8px; color:{p['fg']}; font-size:12.5px; }}
QComboBox:focus, QLineEdit:focus {{ border-color:{p['accent']}; }}
QComboBox QAbstractItemView {{ background:{p['panel']}; color:{p['fg']}; border:1px solid {p['border2']}; selection-background-color:{p['accentBg']}; selection-color:{p['fg']}; }}
QCheckBox {{ color:{p['fg']}; spacing:7px; }}
QCheckBox::indicator {{ width:14px; height:14px; border:1px solid {p['border2']}; border-radius:3px; background:{p['surface']}; }}
QCheckBox::indicator:checked {{ background:{p['accent']}; border-color:{p['accent']}; }}
QCheckBox:disabled {{ color:{p['subtle']}; }}
QProgressBar {{ background:{p['surface']}; border:1px solid {p['border']}; border-radius:4px; min-height:8px; max-height:8px; color:transparent; }}
QProgressBar::chunk {{ border-radius:3px; background:{p['accent']}; }}
QTextEdit#logBox {{ background:{p['log']}; color:#c9d8ea; border:1px solid {p['border']}; border-radius:5px; font-family:'Cascadia Mono','Consolas',monospace; font-size:11.5px; padding:7px; }}
QScrollBar:vertical {{ background:transparent; width:8px; margin:2px; }}
QScrollBar::handle:vertical {{ background:{p['border2']}; border-radius:4px; min-height:24px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height:0; }}
QToolTip {{ background:{p['panel']}; color:{p['fg']}; border:1px solid {p['border2']}; }}
QDialog {{ background:{p['bg']}; }}
"""


def lab(text='', cls=None, wrap=False, select=False):
    l = QLabel(text)
    if cls:
        l.setProperty('cls', cls)
    l.setWordWrap(wrap)
    if select:
        l.setTextInteractionFlags(Qt.TextSelectableByMouse)
    return l


class PageBody(QWidget):
    """页面容器：在滚动视图内直接承载 VBox，并按宽度居中限宽 980（避免嵌套 HBox 导致换行标签高度计算异常）。"""

    def __init__(self):
        super().__init__()
        self.setObjectName('pageBody')

    def resizeEvent(self, e):
        super().resizeEvent(e)
        lay = self.layout()
        if lay is not None:
            w = self.width(); side = max(18, (w - 980) // 2)
            lay.setContentsMargins(side, 20, side, 28)


def btn(text, cls='secondary', cb=None):
    b = QPushButton(text)
    b.setProperty('cls', cls)
    b.setCursor(Qt.PointingHandCursor)
    if cls != 'themeBtn':
        b.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
    if cls in ('primary', 'secondary', 'danger', 'dangerSolid'):
        b.setFixedHeight(32)
    elif cls == 'quiet':
        b.setFixedHeight(30)
    elif cls == 'themeBtn':
        b.setFixedHeight(26)
    if cb is not None:
        b.clicked.connect(cb)
    return b


def clear_layout(layout):
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.setParent(None); w.deleteLater()
        child = item.layout()
        if child is not None:
            clear_layout(child)


def fmt_size(n):
    try:
        return f'{n / 1048576:.1f} MB'
    except Exception:
        return ''


def hline():
    f = QFrame(); f.setProperty('cls', 'line'); return f


class ElidedLabel(QLabel):
    def __init__(self, text='', cls=None):
        super().__init__()
        self._full = text
        if cls:
            self.setProperty('cls', cls)
        self.setText(text)

    def set_full(self, text):
        self._full = text
        self._apply()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._apply()

    def _apply(self):
        fm = QFontMetrics(self.font())
        txt = fm.elidedText(self._full, Qt.ElideMiddle, max(40, self.width() - 2))
        self.setText(txt); self.setToolTip(self._full)


class Job:
    def __init__(self, fn):
        self.q = queue.Queue(); self.cancel = threading.Event()

        def emit(text, typ='info'):
            self.q.put(('log', core.now_time(), str(text), typ or 'info'))

        def run():
            try:
                res = fn(emit, self.cancel)
                self.q.put(('done', res if res is not None else {'ok': True}))
            except Exception as e:
                self.q.put(('error', str(e)))

        self.thread = threading.Thread(target=run, daemon=True)
        self.thread.start()


class ConfirmDialog(QDialog):
    def __init__(self, parent, title, html_text, ack_text, confirm_text='确认', danger=True):
        super().__init__(parent)
        self.setWindowTitle(title); self.setModal(True)
        self.setMinimumWidth(500); self.setMaximumWidth(620)
        lay = QVBoxLayout(self); lay.setContentsMargins(20, 18, 20, 16); lay.setSpacing(10)
        lay.addWidget(lab(title, 'cardTitle'))
        lay.addWidget(lab(html_text, 'small', wrap=True))
        self.ack = QCheckBox(ack_text); lay.addWidget(self.ack)
        row = QHBoxLayout(); row.addStretch()
        row.addWidget(btn('取消', 'quiet', self.reject))
        self.ok = btn(confirm_text, 'dangerSolid' if danger else 'primary', self.accept)
        self.ok.setEnabled(False); self.ack.toggled.connect(self.ok.setEnabled)
        row.addWidget(self.ok); lay.addLayout(row)


class JobDialog(QDialog):
    def __init__(self, parent, title, style=''):
        super().__init__(parent)
        self.setWindowTitle(title); self.setModal(True); self.done_flag = False
        self.resize(720, 540); self.setMinimumSize(500, 400)
        if style:
            self.setStyleSheet(style)
        lay = QVBoxLayout(self); lay.setContentsMargins(18, 16, 18, 14); lay.setSpacing(8)
        self.title_lab = lab(title, 'cardTitle'); self.status_lab = lab('正在执行…', 'muted', wrap=True)
        lay.addWidget(self.title_lab); lay.addWidget(self.status_lab)
        self.bar = QProgressBar(); self.bar.setRange(0, 0); lay.addWidget(self.bar)
        self.log = QTextEdit(); self.log.setObjectName('logBox'); self.log.setReadOnly(True)
        lay.addWidget(self.log, 1)
        row = QHBoxLayout(); row.addStretch()
        self.cancel_btn = btn('取消任务', 'danger', self.cancel_job)
        self.close_btn = btn('关闭', 'primary', self.accept); self.close_btn.setEnabled(False)
        row.addWidget(self.cancel_btn); row.addWidget(self.close_btn); lay.addLayout(row)

    def add_log(self, t, text, typ):
        color = LOG_COLORS.get(typ, LOG_COLORS['info'])
        self.log.append(f'<span style="color:#7d8ea3">[{html.escape(t)}]</span> <span style="color:{color}">{html.escape(text)}</span>')

    def cancel_job(self):
        if getattr(self, 'job', None):
            self.job.cancel.set(); self.status_lab.setText('正在取消…')
        self.cancel_btn.setEnabled(False)

    def finish(self, ok, msg):
        self.done_flag = True; self.bar.setRange(0, 100); self.bar.setValue(100)
        self.cancel_btn.setEnabled(False); self.close_btn.setEnabled(True)
        self.status_lab.setText(('完成：' if ok else '失败：') + msg)

    def closeEvent(self, e):
        if not self.done_flag:
            e.ignore(); self.cancel_job()
        else:
            e.accept()


class App(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f'{APP_NAME} v{VERSION}')
        self.resize(1180, 780); self.setMinimumSize(960, 620)
        try:
            saved_theme = core.load_settings().get('theme')
        except Exception:
            saved_theme = None
        self.theme = saved_theme if saved_theme in THEMES else 'neon'
        self.page = 'install'; self.step = 0
        self.settings = {
            'mode': 'both', 'chaos': False, 'runner': '', 'proxy': 'auto', 'lang': 'zh-CN', 'openKey': 'F7',
            'fw': True, 'presets': {'show_previews': True, 'modern_ui': True, 'display_fps': False, 'god_mode': False,
                                    'infinite_ammo': False, 'free_purchases': False, 'auto_tp_host': True, 'friendly_fire': False},
            'updateChannel': 'official', 'mirrorPreset': 'gh-proxy', 'mirrorCustom': '', 'onlyDownload': True, 'fallback': True,
        }
        self.upd_targets, self.unsel = {}, {}
        self.upd_pkg = True
        self.un_backup, self.un_fw = True, True
        self.upd_info, self.upd_checked, self.mirror_lat, self.mirror_busy = None, False, None, False
        self.session = []; self.active = None; self.job_result = self.job_error = None
        self.install_result = None; self.install_error = ''; self.install_running = False
        self._install_lines = []; self._install_log = None
        self._custom_path = ''; self._path_error = ''
        self.summary_labels = {}
        self._build_shell()
        self.load_state(True)
        self.apply_theme()
        self.show_page('install')
        self.timer = QTimer(self); self.timer.timeout.connect(self.poll_job); self.timer.start(80)

    # ============================================================ 外壳
    def _build_shell(self):
        root = QWidget(); root.setObjectName('root'); self.setCentralWidget(root)
        outer = QHBoxLayout(root); outer.setContentsMargins(0, 0, 0, 0); outer.setSpacing(0)
        rail = QWidget(); rail.setObjectName('rail'); rail.setFixedWidth(212)
        rl = QVBoxLayout(rail); rl.setContentsMargins(12, 18, 12, 14); rl.setSpacing(4)
        wm = QVBoxLayout(); wm.setContentsMargins(10, 0, 0, 18); wm.setSpacing(6)
        w = QLabel('MENYOO'); w.setObjectName('wordmark'); wm.addWidget(w)
        b = QLabel('DX12 安装程序'); b.setObjectName('wordBadge'); b.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed); wm.addWidget(b)
        rl.addLayout(wm)
        self.nav_group = QButtonGroup(self); self.nav_group.setExclusive(True); self.nav_btns = {}
        for key, name in NAV:
            nb = QPushButton('  ' + name); nb.setObjectName('navBtn'); nb.setCheckable(True); nb.setCursor(Qt.PointingHandCursor)
            nb.clicked.connect(lambda checked=False, k=key: self.show_page(k))
            self.nav_group.addButton(nb); self.nav_btns[key] = nb; rl.addWidget(nb)
        rl.addStretch(1)
        self.ss_k = QLabel(''); self.ss_k.setObjectName('ssK'); self.ss_k.setWordWrap(True)
        self.ss_v = QLabel(''); self.ss_v.setObjectName('ssV')
        self.ss_s = QLabel(''); self.ss_s.setObjectName('ssS'); self.ss_s.setWordWrap(True)
        for x in (self.ss_k, self.ss_v, self.ss_s):
            rl.addWidget(x)
        ex = btn('退出程序', 'quiet', self.close); ex.setStyleSheet(f'text-align:left;padding-left:6px;'); rl.addWidget(ex)
        outer.addWidget(rail)

        main = QWidget(); ml = QVBoxLayout(main); ml.setContentsMargins(0, 0, 0, 0); ml.setSpacing(0)
        top = QFrame(); top.setObjectName('topbar'); top.setFixedHeight(52)
        tl = QHBoxLayout(top); tl.setContentsMargins(24, 0, 18, 0); tl.setSpacing(12)
        self.page_title = QLabel('安装向导'); self.page_title.setObjectName('pageTitle')
        self.page_meta = ElidedLabel('', 'pageMeta'); self.page_meta.setObjectName('pageMeta')
        self.page_meta.setMinimumWidth(80); self.page_meta.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        tl.addWidget(self.page_title); tl.addWidget(self.page_meta, 1)
        self.theme_group = QButtonGroup(self); self.theme_group.setExclusive(True)
        for key, name in [('neon', '霓虹夜'), ('light', '晴空'), ('vice', '罪恶都市')]:
            tb = QPushButton(name); tb.setProperty('cls', 'themeBtn'); tb.setCheckable(True); tb.setCursor(Qt.PointingHandCursor)
            tb.clicked.connect(lambda checked=False, k=key: self.set_theme(k)); self.theme_group.addButton(tb)
            tb.setProperty('themeKey', key); tl.addWidget(tb)
        ml.addWidget(top)

        self.stack = QStackedWidget(); self.pages = {}
        for key, _ in NAV:
            sc = QScrollArea(); sc.setWidgetResizable(True); sc.setFrameShape(QFrame.NoFrame)
            sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            body = PageBody()
            iv = QVBoxLayout(body); iv.setContentsMargins(18, 20, 18, 28); iv.setSpacing(12)
            sc.setWidget(body); self.stack.addWidget(sc)
            self.pages[key] = (sc, iv)
        ml.addWidget(self.stack, 1)
        outer.addWidget(main, 1)

    def apply_theme(self):
        self.setStyleSheet(qss(THEMES[self.theme]))
        for b in self.theme_group.buttons():
            b.setChecked(b.property('themeKey') == self.theme)

    def set_theme(self, key):
        if key not in THEMES:
            return
        self.theme = key; self.apply_theme(); self.rebuild_current()
        try:
            pref = core.load_settings()
            if pref.get('theme') != key:
                pref['theme'] = key; core.save_settings(pref)
        except Exception:
            pass

    def load_state(self, force=False):
        try:
            self.st = core.build_state(force)
        except Exception as e:
            core.log_line(f'state error: {e}')
            self.st = {'pkg': {'ok': False, 'dir': '', 'version': '未知', 'dxgiSize': 0, 'previewExe': '', 'source': '', 'locked': False, 'staleOld': ''}, 'runners': [], 'installed': [],
                       'fwRule': False, 'admin': False, 'baseDir': str(core.BASE_DIR), 'cacheDir': str(core.CACHE_DIR)}
        ids = [r['id'] for r in self.st['runners']]
        if self.settings['runner'] not in ids:
            self.settings['runner'] = ids[0] if ids else ''
        for i in self.st['installed']:
            self.unsel.setdefault(i['dir'], True); self.upd_targets.setdefault(i['dir'], True)
        self.update_chrome()

    def update_chrome(self):
        st = self.st; inst = st['installed']; pkg = st['pkg']
        if not pkg['ok']:
            self.ss_k.setText('安装包'); self.ss_v.setText('未定位安装包'); self.ss_s.setText('在首页自动扫描或手动指定 Menyoo 目录')
        else:
            self.ss_k.setText(f'环境 · {"管理员" if st["admin"] else "标准权限"}')
            self.ss_v.setText(f'已安装 {len(inst)} 个位置' if inst else '尚未安装 Menyoo')
            if inst:
                last = inst[-1]
                self.ss_s.setText(f'{last["runnerName"]} · {last["version"]}\n{core.MODE_SHORT.get(last["mode"], last["mode"])} · {last["proxyRel"]}')
            else:
                self.ss_s.setText(f'安装包 {pkg["version"]} · 运行器 {len(st["runners"])} 个')
        sub = dict(NAV).get(self.page, ''); title = sub; meta = ''
        if self.page == 'install':
            title = '安装向导' + (f' · {STEPS[self.step]}' if self.step > 0 else '')
            meta = f'{pkg["version"]} · 步骤 {self.step + 1}/7' if pkg['ok'] else '安装包未定位 · 步骤 1/7'
        elif self.page == 'update':
            meta = f'本地 {pkg["version"]} · {self.mirror_label()}' if pkg['ok'] else f'安装包未定位 · {self.mirror_label()}'
        elif self.page == 'uninstall':
            meta = f'{len(inst)} 个安装位置'
        elif self.page == 'tools':
            meta = '防火墙 ' + ('已配置' if st['fwRule'] else '未配置') + f' · {"管理员" if st["admin"] else "标准权限"}'
        elif self.page == 'about':
            meta = f'v{VERSION} · 便携版'
        self.page_title.setText(title); self.page_meta.set_full(meta)

    def rebuild_current(self):
        self.update_chrome()
        if self.page == 'install':
            self.show_step(self.step)
        else:
            self.build_page(self.page)

    # ============================================================ 通用组件
    def _page_vbox(self, key):
        _, v = self.pages[key]; clear_layout(v); return v

    def add_heading(self, v, title, lead=''):
        v.addWidget(lab(title, 'h1'))
        if lead:
            v.addWidget(lab(lead, 'lead', wrap=True))

    def card(self, title=None, subtitle=None, head_right=None, cls='card'):
        f = QFrame(); f.setProperty('cls', 'card')
        lay = QVBoxLayout(f); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(0)
        if title:
            head = QWidget(); head.setObjectName('cardHead')
            hl = QHBoxLayout(head); hl.setContentsMargins(16, 11, 14, 11); hl.setSpacing(8)
            tv = QVBoxLayout(); tv.setSpacing(1)
            tv.addWidget(lab(title, 'cardTitle'))
            if subtitle:
                tv.addWidget(lab(subtitle, 'cardSub', wrap=True))
            hl.addLayout(tv, 1)
            if head_right is not None:
                hl.addWidget(head_right, 0, Qt.AlignTop)
            lay.addWidget(head); lay.addWidget(hline())
        body = QWidget(); bl = QVBoxLayout(body); bl.setContentsMargins(16, 10, 16, 14); bl.setSpacing(6)
        lay.addWidget(body)
        return f, bl

    def banner(self, text, kind='info'):
        return lab(text, {'ok': 'bannerOk', 'warn': 'bannerWarn', 'bad': 'bannerBad', 'info': 'bannerInfo'}.get(kind, 'bannerInfo'), wrap=True, select=True)

    def _kv(self, rows, parent_layout):
        g = QGridLayout(); g.setHorizontalSpacing(14); g.setVerticalSpacing(7); g.setColumnStretch(1, 1)
        for i, (k, val, mono, wrap) in enumerate(rows):
            kl = lab(str(k), 'kvKey'); kl.setAlignment(Qt.AlignLeft | Qt.AlignTop)
            vl = lab(str(val), 'mono' if mono else 'kv', wrap=wrap, select=True)
            if mono:
                vl.setProperty('cls', 'mono')
            g.addWidget(kl, i, 0, Qt.AlignTop); g.addWidget(vl, i, 1)
        parent_layout.addLayout(g)

    def row(self, title, desc='', right=None, mark=None, badge=None, tag=None, wrap_desc=False):
        f = QFrame(); f.setProperty('cls', 'row')
        h = QHBoxLayout(f); h.setContentsMargins(0, 9, 2, 9); h.setSpacing(10)
        if mark:
            kind = mark if mark in ('ok', 'warn', 'bad') else 'ok'
            m = lab({'ok': '✓', 'warn': '!', 'bad': '✕'}.get(kind, '✓'), 'mark' + kind.capitalize())
            m.setFixedWidth(16); m.setAlignment(Qt.AlignTop | Qt.AlignHCenter); h.addWidget(m, 0, Qt.AlignTop)
        tv = QVBoxLayout(); tv.setSpacing(2)
        if tag:
            th = QHBoxLayout(); th.setSpacing(6)
            tl = lab(title, 'rowTitle'); tl.setWordWrap(True); th.addWidget(tl, 1)
            if tag:
                tu = lab(tag[0], tag[1]); th.addWidget(tu, 0, Qt.AlignTop)
            tv.addLayout(th)
        else:
            tl = lab(title, 'rowTitle'); tl.setWordWrap(True); tv.addWidget(tl)
        if desc:
            dl = lab(desc, 'rowDesc', wrap=wrap_desc); tv.addWidget(dl)
        h.addLayout(tv, 1)
        if badge:
            bl = lab(badge[0], badge[1]); h.addWidget(bl, 0, Qt.AlignTop)
        if right is not None:
            if isinstance(right, (list, tuple)):
                bx = QHBoxLayout(); bx.setSpacing(8)
                for w in right:
                    bx.addWidget(w)
                h.addLayout(bx)
            else:
                h.addWidget(right, 0, Qt.AlignVCenter)
        return f

    def toggle_row(self, title, desc, key, checked, on_change, enabled=True, tag=None):
        cb = QCheckBox(); cb.setChecked(bool(checked)); cb.setEnabled(enabled)
        cb.toggled.connect(on_change)
        right = QWidget(); rw = QHBoxLayout(right); rw.setContentsMargins(0, 0, 0, 0); rw.addWidget(cb)
        return self.row(title, desc, right, tag=tag)

    def option_row(self, text, checked, on_click, min_h=0):
        b = QPushButton(text); b.setProperty('cls', 'optRow'); b.setCheckable(True); b.setChecked(checked)
        b.setCursor(Qt.PointingHandCursor)
        if min_h:
            b.setMinimumHeight(min_h)
        b.clicked.connect(lambda checked=False: on_click())
        return b

    def footer(self, v, back=None, primary=None, note='', extra=None):
        v.addWidget(hline())
        h = QHBoxLayout(); h.setContentsMargins(0, 4, 0, 0); h.setSpacing(8)
        if back is not None:
            h.addWidget(back)
        if extra:
            for w in (extra if isinstance(extra, (list, tuple)) else [extra]):
                h.addWidget(w)
        h.addStretch(1)
        if note:
            nl = ElidedLabel(note, 'small'); nl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            nl.setFixedWidth(min(360, max(120, len(note) * 9)))
            nl.setToolTip(note); h.addWidget(nl)
        if primary is not None:
            for w in (primary if isinstance(primary, (list, tuple)) else [primary]):
                h.addWidget(w)
        v.addLayout(h)

    def runner(self):
        for r in self.st.get('runners', []):
            if r['id'] == self.settings['runner']:
                return r
        rs = self.st.get('runners', [])
        return rs[0] if rs else None

    def eff_proxy(self):
        r = self.runner(); req = self.settings['proxy']
        auto = 'version' if (r and r.get('thirdParty')) else 'dxgi'
        return req if req in ('dxgi', 'version', 'mods') else auto

    def mirror_prefix(self):
        d = self.settings
        if d['updateChannel'] != 'mirror':
            return ''
        if d['mirrorPreset'] == 'custom':
            return core.normalize_prefix(d['mirrorCustom'])
        return core.MIRROR_PRESETS.get(d['mirrorPreset'], core.MIRROR_PRESETS['gh-proxy'])

    def mirror_label(self):
        d = self.settings
        if d['updateChannel'] != 'mirror':
            return '官方直连'
        if d['mirrorPreset'] == 'custom':
            p = self.mirror_prefix()
            return ('镜像加速 · ' + p.replace('https://', '').replace('http://', '').rstrip('/')) if p else '镜像加速（未填写前缀）'
        names = {'gh-proxy': 'gh-proxy.com', 'ghfast': 'ghfast.top', 'ghproxy': 'mirror.ghproxy.com'}
        return '镜像加速 · ' + names.get(d['mirrorPreset'], d['mirrorPreset'])

    def add_session(self, text, typ='info'):
        self.session.append((core.now_time(), text, typ))
        if len(self.session) > 100:
            self.session = self.session[-100:]

    # ============================================================ 页面切换
    def show_page(self, key):
        self.page = key; self.nav_btns[key].setChecked(True)
        if key == 'install':
            self.show_step(self.step if (self.step not in (5,) or self.install_running or self.install_error) else 0)
        else:
            self.build_page(key)
        self.stack.setCurrentIndex([k for k, _ in NAV].index(key))
        self.update_chrome()

    def build_page(self, key):
        v = self._page_vbox(key)
        getattr(self, 'page_' + key)(v)
        self.update_chrome()

    # ============================================================ 安装向导
    def show_step(self, n):
        self.step = max(0, min(6, n))
        v = self._page_vbox('install')
        self.build_stepbar(v)
        {0: self.step_env, 1: self.step_mode, 2: self.step_runner, 3: self.step_proxy,
         4: self.step_options, 5: self.step_progress, 6: self.step_done}[self.step](v)
        self.update_chrome()
        self.pages['install'][0].verticalScrollBar().setValue(0)

    def build_stepbar(self, v):
        h = QHBoxLayout(); h.setContentsMargins(0, 0, 0, 2); h.setSpacing(4)
        for i in range(7):
            b = QPushButton(); b.setEnabled(False); b.setFixedWidth(30); b.setCursor(Qt.ArrowCursor)
            b.setProperty('cls', 'barDone' if i < self.step else ('barCur' if i == self.step else 'bar'))
            h.addWidget(b)
        h.addSpacing(6)
        h.addWidget(lab(f'步骤 {self.step + 1}/7', 'mono'))
        h.addStretch(1)
        h.addWidget(lab(STEPS[self.step], 'rowTitle'))
        v.addLayout(h)

    def step_env(self, v):
        self.add_heading(v, '安装 Menyoo DX12', '为上游 Menyoo DX12 的非官方 PC 运行环境安装修改器与联机覆盖层。所有写入调用发行包自带 scripts\\install.ps1，本程序不包含游戏文件。')
        st = self.st; pkg = st['pkg']
        if not pkg['ok']:
            c, b = self.card('未找到 Menyoo 安装包', '程序不要求与 Menyoo 目录放在一起：安装源位置可自动扫描或手动指定', head_right=lab('未定位', 'badgeWarn'))
            if pkg.get('staleOld'):
                b.addWidget(self.banner(f'上次记录的安装包位置已失效：{pkg["staleOld"]}', 'warn'))
            b.addWidget(self.banner(f'未在常见位置找到含 dxgi.dll 与 scripts\\install.ps1 的 Menyoo 目录。\n当前程序目录：{core.BASE_DIR}\n点击「自动扫描」，或手动选择 Menyoo 目录（选择后会记住，可随时更换）。', 'bad'))
            row = QHBoxLayout(); row.setSpacing(8)
            row.addWidget(btn('自动扫描', 'primary', self.action_auto_scan_pkg)); row.addWidget(btn('选择目录…', 'secondary', self.action_pick_pkg)); row.addStretch()
            b.addLayout(row); v.addWidget(c); v.addStretch(1); return
        inst = st['installed']; runs = st['runners']
        src = core.pkg_source_label(pkg.get('source', ''))
        c, b = self.card('环境检测', f'安装包 {pkg["version"]} · dxgi.dll {fmt_size(pkg["dxgiSize"])} · {pkg["dir"]}', head_right=btn('重新检测', 'quiet', self.action_rescan))
        if pkg.get('staleOld'):
            b.addWidget(self.banner(f'原记录的安装包位置已失效：{pkg["staleOld"]}；已自动重新定位到当前目录。', 'warn'))
        b.addWidget(self.row('安装包就绪', f'{pkg["dir"]}\n来源：{src}' + ('（已锁定，手动指定）' if pkg.get('locked') else ''), mark='ok', badge=('通过', 'badgeOk'),
                             right=[btn('自动扫描', 'quiet', self.action_auto_scan_pkg), btn('更换目录…', 'quiet', self.action_pick_pkg)], wrap_desc=True))
        b.addWidget(self.row('运行权限', '当前以管理员身份运行，可直接修改防火墙规则' if st['admin'] else '标准权限：安装无需管理员，添加防火墙规则时会弹出 UAC',
                             mark='ok' if st['admin'] else 'warn', badge=('管理员' if st['admin'] else '标准', 'badgeMuted')))
        b.addWidget(self.row('DirectX 12 运行器', ('发现 ' + str(len(runs)) + ' 个候选：' + ' · '.join(r['name'] for r in runs)) if runs else '未自动发现运行器，可在下一步手动选择目录',
                             mark='ok' if runs else 'warn', badge=(f'{len(runs)} 个', 'badgeOk' if runs else 'badgeWarn'), wrap_desc=True))
        inst_text = '；'.join(f'{i["runnerName"]} · {i["version"]} · {core.MODE_SHORT.get(i["mode"], i["mode"])}' for i in inst) if inst else '未检测到已有安装，将执行全新安装'
        b.addWidget(self.row('现有 Menyoo 安装', inst_text, mark='warn' if inst else 'ok', badge=('可升级 / 切换', 'badgeWarn') if inst else ('无', 'badgeOk'), wrap_desc=True))
        b.addWidget(self.row('附加组件', 'Chaos & Fun Pack（可选、默认关闭）', mark='ok', badge=('可选', 'badgeMuted')))
        v.addWidget(c)
        v.addWidget(self.banner('安装只新增或替换代理 DLL 与 menyooStuff；不触碰游戏本体与存档。选项页可预置界面语言、开关键与玩法初始值。', 'info'))
        self.footer(v, btn('查看程序信息', 'quiet', lambda: self.show_page('about')), btn('开始安装 →', 'primary', lambda: self.show_step(1)), '全程约 1 分钟')

    MODE_DATA = [
        ('trainer', 'Trainer · 纯单机修改器', '只安装修改器与覆盖层菜单，不含联机界面与网络代码 · dxgi.dll 约 10.1 MB'),
        ('online', 'Online Co-Op · 纯共享世界联机', '2 人 Duo / 4 人 Squad 剧情合作；零修改器作弊功能 · dxgi.dll 约 8.9 MB'),
        ('both', 'Both · 修改器 + 联机（推荐）', '同时安装两者，按 F7 后在主菜单与 Online 页切换 · dxgi.dll 约 12.1 MB'),
    ]

    def step_mode(self, v):
        self.add_heading(v, '选择安装模式', '安装器按模式写入预编译运行文件与 install_mode.txt；之后可随时重新运行本程序升级或切换模式。')
        c, b = self.card('安装模式')
        grp = QButtonGroup(self); grp.setExclusive(True)
        for mid, title, desc in self.MODE_DATA:
            ob = self.option_row(f'{title}\n{desc}', self.settings['mode'] == mid, lambda m=mid: self.set_mode(m), 54)
            grp.addButton(ob); b.addWidget(ob)
        v.addWidget(c)
        online = self.settings['mode'] == 'online'
        c2, b2 = self.card('附加组件')
        b2.addWidget(self.toggle_row('Chaos & Fun Pack', '超级力量、重力 / 传送门枪、汽车飞行、Rainbomizer 等趣味插件（可选，写入 plugins）' if not online else '纯 Online Co-Op 为零作弊模式，不安装也不会加载 Chaos & Fun Pack',
                                     'chaos', self.settings['chaos'] and not online, self.set_chaos, enabled=not online, tag=('趣味', 'tagMid') if not online else None))
        v.addWidget(c2)
        self.footer(v, btn('← 上一步', 'quiet', lambda: self.show_step(0)), btn('下一步 →', 'primary', lambda: self.show_step(2)), core.MODE_LABEL.get(self.settings['mode'], ''))

    def set_mode(self, m):
        self.settings['mode'] = m
        if m == 'online':
            self.settings['chaos'] = False
        self.show_step(1)

    def set_chaos(self, val):
        self.settings['chaos'] = bool(val)

    def step_runner(self, v):
        self.add_heading(v, '选择目标运行器', '请选择启动器 / 运行器目录（vodka.exe、larp.exe 等所在目录），不是原始游戏数据目录（含 *.rpf / MicrosoftGame.Config）。')
        c, b = self.card(f'已检测到的运行器（{len(self.st["runners"])}）', head_right=btn('重新扫描', 'quiet', self.action_rescan))
        runs = self.st['runners']; grp = QButtonGroup(self); grp.setExclusive(True)
        if not runs:
            b.addWidget(lab('未自动发现运行器。点击「重新扫描」，或在下方粘贴 / 选择含运行器 .exe 的目录。', 'small', wrap=True))
        for r in runs:
            tags = []
            if r.get('installed'):
                tags.append(f'已安装 {r["installed"]["version"]} · {core.MODE_SHORT.get(r["installed"]["mode"], r["installed"]["mode"])}')
            if r.get('thirdParty'):
                tags.append('现有 dxgi.dll')
            if not r.get('exe'):
                tags.append('未找到运行器 exe')
            if not tags:
                tags.append('无共存冲突')
            text = f'{r["name"]}   [{" · ".join(tags)}]\n{r.get("path") or r["dir"]}\n{r["dir"]}'
            ob = self.option_row(text, self.settings['runner'] == r['id'], lambda rid=r['id']: self.set_runner(rid), 64)
            grp.addButton(ob); b.addWidget(ob)
        v.addWidget(c)
        c2, b2 = self.card('选择其他目录', '选择后由安装器校验是否为有效运行器目录')
        row = QHBoxLayout(); row.setSpacing(8)
        self.path_edit = QLineEdit(); self.path_edit.setPlaceholderText('粘贴运行器文件夹路径，例如 D:\\Vodka'); self.path_edit.setText(self._custom_path)
        row.addWidget(self.path_edit, 1); row.addWidget(btn('浏览…', 'secondary', self.action_browse)); row.addWidget(btn('校验并使用', 'primary', self.action_validate))
        b2.addLayout(row)
        if self._path_error:
            b2.addWidget(self.banner(self._path_error, 'bad'))
        v.addWidget(c2)
        v.addWidget(self.banner('可用运行器还包括 GimzzyLarp、larp-amd、Mandy、VIctory、ReVIctory、Vesper 等；只要目录里有渲染 DirectX 12 的运行器 .exe 即可安装。', 'info'))
        cur = self.runner()
        self.footer(v, btn('← 上一步', 'quiet', lambda: self.show_step(1)), btn('下一步 →', 'primary', lambda: self.show_step(3)), f'目标：{cur["dir"]}' if cur else '未选择')

    def set_runner(self, rid):
        self.settings['runner'] = rid; self.settings['proxy'] = 'auto'; self._path_error = ''; self.show_step(2)

    def action_rescan(self):
        self.load_state(True); self.rebuild_current(); self.add_session('重新扫描运行器完成', 'info')

    def action_pick_pkg(self):
        p = core.pick_folder('选择 Menyoo 安装包目录（含 scripts\\install.ps1 与 dxgi.dll）')
        if p:
            self._apply_pkg_dir(p)

    def _apply_pkg_dir(self, p):
        try:
            info = core.set_package_dir(p)
            self.add_session(f'已指定 Menyoo 安装包目录：{info["dir"]}（{info["version"]}）', 'ok')
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, str(e)); return
        self.upd_checked = False; self.upd_info = None
        self.load_state(True); self.rebuild_current()

    def action_auto_scan_pkg(self):
        r = core.auto_scan_package()
        if r.get('ok'):
            self.add_session('自动扫描定位 Menyoo 安装包：' + r['dir'], 'ok')
        else:
            self.add_session('自动扫描：' + r.get('message', '未找到 Menyoo 安装包'), 'warn')
        self.upd_checked = False; self.upd_info = None
        self.load_state(True); self.rebuild_current()
        if not r.get('ok'):
            QMessageBox.information(self, APP_NAME, r.get('message', '未找到 Menyoo 安装包目录'))

    def action_browse(self):
        p = core.pick_folder('选择运行器目录（含 vodka.exe / larp.exe 的文件夹）')
        if p:
            self._custom_path = p
            if hasattr(self, 'path_edit'):
                self.path_edit.setText(p)
            self.action_validate()

    def action_validate(self):
        self._custom_path = self.path_edit.text().strip() if hasattr(self, 'path_edit') else self._custom_path
        r = core.validate_path(self._custom_path)
        if not r.get('ok'):
            self._path_error = r.get('message', '目录无效'); self.show_step(2); return
        self._path_error = ''; d = r.get('dir', self._custom_path); rid = d.lower()
        if not any(x['id'] == rid for x in self.st['runners']):
            self.st['runners'].append({'id': rid, 'dir': d, 'exe': '', 'path': '', 'name': Path(d).name or d, 'gameExe': '', 'thirdParty': False, 'thirdName': '', 'installed': None})
        self.settings['runner'] = rid; self.settings['proxy'] = 'auto'; self.show_step(2)

    def step_proxy(self, v):
        r = self.runner()
        if not r:
            self.show_step(2); return
        self.add_heading(v, '选择注入方式', '三种方式互斥，安装脚本按所选方式写入。切勿把 dxgi.dll 改名为随机名称：Windows 会校验 DLL 导出表，随机名称不会被加载。')
        eff = self.eff_proxy()
        c, b = self.card('注入方式')
        grp = QButtonGroup(self); grp.setExclusive(True)
        data = [('dxgi', 'dxgi.dll · 通用默认', '放到运行器 .exe 同目录；已有第三方 dxgi.dll 时由脚本改名或链接并存。'),
                ('version', 'version.dll · 共存优先', '已有 OptiScaler / ReShade 时推荐：现有 dxgi.dll 完全不动。'),
                ('mods', 'mods\\MenyooDX12.dll · mods 模式', '不占用 dxgi.dll / version.dll，写入 mods\\MenyooDX12.dll 与 mods\\menyooStuff\\。')]
        for pid, title, desc in data:
            rec = '（推荐）' if ((pid == 'version' and r.get('thirdParty')) or (pid == 'dxgi' and not r.get('thirdParty'))) else ''
            tgt = (r['dir'] + '\\mods\\MenyooDX12.dll') if pid == 'mods' else (r['dir'] + '\\' + pid + '.dll')
            ob = self.option_row(f'{title}{rec}\n{desc}\n{tgt}', eff == pid, lambda p=pid: self.set_proxy(p), 68)
            grp.addButton(ob); b.addWidget(ob)
        v.addWidget(c)
        if r.get('thirdParty') and eff == 'dxgi':
            v.addWidget(self.banner(f'将改写现有 dxgi.dll 的加载顺序：脚本会把 {r.get("thirdName")} 保留为 OptiScaler.dll 或 dxgi_chain.dll 并自动链接。若想完全不触碰它，请改选 version.dll 或 mods 模式。', 'warn'))
        elif r.get('thirdParty') and eff == 'version':
            v.addWidget(self.banner(f'检测到 {r.get("thirdName")}：将以 version.dll 安装，现有 dxgi.dll 保持不动并自动共存。', 'ok'))
        elif eff == 'mods':
            v.addWidget(self.banner(f'mods 模式：写入 {r["dir"]}\\mods\\MenyooDX12.dll 与 mods\\menyooStuff\\，不占用 dxgi.dll / version.dll。', 'info'))
        self.footer(v, btn('← 上一步', 'quiet', lambda: self.show_step(2)), btn('下一步 →', 'primary', lambda: self.show_step(4)), f'{r["name"]} · ' + ('mods\\MenyooDX12.dll' if eff == 'mods' else eff + '.dll'))

    def set_proxy(self, p):
        self.settings['proxy'] = p; self.show_step(3)

    def step_options(self, v):
        r = self.runner()
        if not r:
            self.show_step(2); return
        self.add_heading(v, '安装选项与预置参数', '选项会写入目标目录的 menyooConfig.ini 并决定是否改动系统设置。标签：安全（界面 / 配置）· 谨慎（覆盖旧版、冲突 DLL）· 系统变更（防火墙 / UAC）。')
        d = self.settings; p = self.eff_proxy(); ins = next((i for i in self.st['installed'] if i['dir'].lower() == r['dir'].lower()), None)
        trainer = d['mode'] == 'trainer'

        c, b = self.card('界面与操作', '写入 [ui] [settings] [hud] 分节，游戏内可随时修改', head_right=lab('安全', 'tagLow'))
        def field(title, desc, widget):
            fr = QFrame(); fr.setProperty('cls', 'row'); h = QHBoxLayout(fr); h.setContentsMargins(0, 8, 2, 8); h.setSpacing(14)
            tv = QVBoxLayout(); tv.setSpacing(1); tv.addWidget(lab(title, 'rowTitle')); tv.addWidget(lab(desc, 'rowDesc', wrap=True)); h.addLayout(tv, 1)
            h.addWidget(widget, 0, Qt.AlignVCenter); return fr
        cb_lang = QComboBox(); cb_lang.addItems([x[0] for x in core.LANGS]); cb_lang.setCurrentText(d['lang']); cb_lang.setFixedWidth(150)
        cb_lang.currentTextChanged.connect(self._on_lang)
        b.addWidget(field('菜单语言  [ui] language', '随包提供简体中文等 9 套语言包，游戏内可实时切换', cb_lang))
        cb_key = QComboBox(); cb_key.addItems(core.OPENKEYS); cb_key.setCurrentText(d['openKey']); cb_key.setFixedWidth(120)
        cb_key.currentTextChanged.connect(self._on_openkey)
        b.addWidget(field('菜单开关键  [settings] open_key', '若 F7 被运行器占用可改 F4 / Insert 等；手柄默认 RB + ↓', cb_key))
        b.addWidget(self.toggle_row('现代界面风格  modern_ui', '原生 4K 缩放、分类横幅与更简洁的层级', 'modern_ui', d['presets']['modern_ui'], lambda val: self._set_preset('modern_ui', val)))
        b.addWidget(self.toggle_row('物品预览卡片  show_previews', '显示随附的 807 张载具 / 武器预览卡片', 'show_previews', d['presets']['show_previews'], lambda val: self._set_preset('show_previews', val)))
        b.addWidget(self.toggle_row('HUD 显示 FPS  display_fps', '屏幕角落常驻帧率；默认关闭以保持零空闲开销', 'display_fps', d['presets']['display_fps'], lambda val: self._set_preset('display_fps', val)))
        v.addWidget(c)

        c2, b2 = self.card('玩法初始开关', '写入 [Persistent] / [player] 初始值，仅限离线单机剧情；游戏内可随时开关' if d['mode'] != 'online' else '纯 Online Co-Op 模式为零作弊功能，以下开关不会写入。',
                           head_right=lab('谨慎', 'tagMid'))
        if d['mode'] == 'online':
            b2.addWidget(lab('已自动跳过全部修改器开关。', 'small', wrap=True))
        else:
            b2.addWidget(self.toggle_row('无敌模式  god_mode', '', 'god_mode', d['presets']['god_mode'], lambda val: self._set_preset('god_mode', val)))
            b2.addWidget(self.toggle_row('无限弹药  infinite_ammo', '', 'infinite_ammo', d['presets']['infinite_ammo'], lambda val: self._set_preset('infinite_ammo', val)))
            b2.addWidget(self.toggle_row('商店免费购买  free_purchases', '', 'free_purchases', d['presets']['free_purchases'], lambda val: self._set_preset('free_purchases', val)))
        v.addWidget(c2)

        c3, b3 = self.card('联机与系统', '写入 [coop] 分节与 Windows 防火墙规则', head_right=lab('系统变更', 'tagSys'))
        desc_fw = '规则 Menyoo DX12 Co-Op UDP · 入站 UDP 7788, 27016-27020 · 专用 / 域 · 需管理员权限'
        if trainer:
            desc_fw = 'Trainer 模式不适用该规则，不修改系统防火墙'
        elif self.st['fwRule']:
            desc_fw += '（当前系统中已存在该规则）'
        b3.addWidget(self.toggle_row('添加联机防火墙规则', desc_fw, 'fw', d['fw'] and not trainer, lambda val: self.settings.__setitem__('fw', bool(val)), enabled=not trainer))
        b3.addWidget(self.toggle_row('加入后自动传送到房主  auto_tp_host', '', 'auto_tp_host', d['presets']['auto_tp_host'], lambda val: self._set_preset('auto_tp_host', val), enabled=d['mode'] != 'trainer'))
        b3.addWidget(self.toggle_row('允许队友伤害 PvP  friendly_fire', '', 'friendly_fire', d['presets']['friendly_fire'], lambda val: self._set_preset('friendly_fire', val), enabled=d['mode'] != 'trainer'))
        v.addWidget(c3)

        c4, b4 = self.card('安装摘要')
        self.summary_box = QWidget(); self.summary_layout = QVBoxLayout(self.summary_box); self.summary_layout.setContentsMargins(0, 0, 0, 0); self.summary_layout.setSpacing(6)
        b4.addWidget(self.summary_box); v.addWidget(c4)
        self.rebuild_summary()

        self.footer(v, btn('← 上一步', 'quiet', lambda: self.show_step(3)), btn('开始安装', 'primary', self.begin_install),
                    '含系统防火墙变更，可能请求 UAC' if (not trainer and d['fw']) else '准备就绪')

    def _on_lang(self, val):
        self.settings['lang'] = val; self.rebuild_summary()

    def _on_openkey(self, val):
        self.settings['openKey'] = val; self.rebuild_summary()

    def _set_preset(self, key, val):
        self.settings['presets'][key] = bool(val); self.rebuild_summary()

    def rebuild_summary(self):
        if not hasattr(self, 'summary_layout'):
            return
        clear_layout(self.summary_layout)
        d = self.settings; r = self.runner(); p = self.eff_proxy(); ins = next((i for i in self.st['installed'] if r and i['dir'].lower() == r['dir'].lower()), None)
        trainer = d['mode'] == 'trainer'
        box = QWidget(); g = QGridLayout(box); g.setContentsMargins(0, 0, 0, 0); g.setHorizontalSpacing(14); g.setVerticalSpacing(6); g.setColumnStretch(1, 1)
        rows = [('安装模式', core.MODE_LABEL[d['mode']], False),
                ('附加组件', 'Chaos & Fun Pack' if (d['chaos'] and d['mode'] != 'online') else '不安装', False),
                ('目标运行器', f'{r["name"]} · {r["dir"]}' if r else '未选择', True),
                ('注入方式', ('mods\\MenyooDX12.dll' if p == 'mods' else p + '.dll'), True),
                ('界面语言', dict(core.LANGS).get(d['lang'], d['lang']), False), ('菜单开关键', d['openKey'], False),
                ('防火墙规则', '不修改（Trainer）' if trainer else ('添加 · Menyoo DX12 Co-Op UDP' if d['fw'] else '不添加'), False),
                ('现有安装', f'覆盖 {ins["version"]}，先备份配置' if ins else '无', False)]
        for i, (k, val, mono) in enumerate(rows):
            kl = lab(k, 'kvKey'); kl.setAlignment(Qt.AlignLeft | Qt.AlignTop)
            vl = lab(val, 'mono' if mono else 'kv', wrap=True, select=True); vl.setProperty('cls', 'mono' if mono else 'kv')
            g.addWidget(kl, i, 0, Qt.AlignTop); g.addWidget(vl, i, 1)
        self.summary_layout.addWidget(box)
        if r:
            tgt = ((r['dir'] + '\\mods\\MenyooDX12.dll') if p == 'mods' else (r['dir'] + '\\' + p + '.dll')) + '\n' + ((r['dir'] + '\\mods\\menyooStuff\\') if p == 'mods' else (r['dir'] + '\\menyooStuff\\'))
            self.summary_layout.addWidget(lab('写入位置', 'muted'))
            self.summary_layout.addWidget(lab(tgt, 'path', wrap=True, select=True))

    # ---------------------------------------------------- 安装执行
    def begin_install(self):
        if self.active:
            return
        r = self.runner()
        if not r:
            QMessageBox.warning(self, APP_NAME, '请先选择运行器目录'); return
        d = self.settings; presets = dict(d['presets'])
        if d['mode'] == 'online':
            presets.update(god_mode=False, infinite_ammo=False, free_purchases=False)
        payload = {'dir': r['dir'], 'mode': d['mode'], 'proxy': self.eff_proxy(), 'chaos': bool(d['chaos'] and d['mode'] != 'online'),
                   'firewall': bool(d['fw'] and d['mode'] != 'trainer'), 'overrides': {'lang': d['lang'], 'openKey': d['openKey'], 'presets': presets}}
        self.install_running = True; self.install_error = ''; self.install_result = None; self._install_lines = []
        self.show_step(5)
        self.add_session(f'开始安装：{r["name"]}（{r["dir"]}）· {core.MODE_LABEL[d["mode"]]}', 'info')
        self.active = {'mode': 'install', 'job': Job(lambda emit, cancel: core.install_worker(payload, emit, cancel))}

    def _append_log(self, widget, t, text, typ):
        if widget is None:
            return
        try:
            color = LOG_COLORS.get(typ, LOG_COLORS['info'])
            widget.append(f'<span style="color:#7d8ea3">[{html.escape(t)}]</span> <span style="color:{color}">{html.escape(text)}</span>')
            sb = widget.verticalScrollBar(); sb.setValue(sb.maximum())
        except RuntimeError:
            pass

    def step_progress(self, v):
        running = self.install_running; failed = bool(self.install_error)
        self.add_heading(v, '正在安装 Menyoo DX12' if running else ('安装未完成' if failed else '安装完成'),
                         '安装由发行包内 scripts\\install.ps1 执行，以下为真实输出。请不要关闭游戏或运行器；如弹出 UAC，请允许以添加防火墙规则。')
        c, b = self.card('安装进度', '正在执行…' if running else ('脚本返回错误' if failed else '脚本执行成功'),
                         head_right=lab('进行中' if running else ('失败' if failed else '完成'), 'badgeAccent' if running else ('badgeBad' if failed else 'badgeOk')))
        bar = QProgressBar()
        if running:
            bar.setRange(0, 0)
        else:
            bar.setRange(0, 100); bar.setValue(100)
        b.addWidget(bar)
        log = QTextEdit(); log.setObjectName('logBox'); log.setReadOnly(True); log.setMinimumHeight(300)
        b.addWidget(log)
        self._install_log = log
        for t, text, typ in self._install_lines:
            self._append_log(log, t, text, typ)
        if failed:
            b.addWidget(self.banner(f'安装失败：{self.install_error}\n请根据日志检查目标目录、运行器 exe 是否被占用或被杀毒软件拦截。', 'bad'))
        v.addWidget(c)
        if running:
            self.footer(v, btn('← 返回修改', 'quiet', self._install_back), btn('取消安装', 'danger', self.cancel_active_job), '真实写入中，请勿关闭窗口')
        elif failed:
            self.footer(v, btn('← 返回修改', 'quiet', self._install_back), btn('重试安装', 'primary', self.begin_install))
        else:
            self.footer(v, btn('← 返回修改', 'quiet', self._install_back), btn('查看结果 →', 'primary', lambda: self.show_step(6)))

    def _install_back(self):
        if self.install_running:
            return
        self.step = 4; self.install_error = ''; self.show_step(4)

    def cancel_active_job(self):
        if self.active and self.active.get('job'):
            self.active['job'].cancel.set()
            if self.active.get('mode') == 'dialog' and self.active.get('dialog'):
                self.active['dialog'].cancel_job()
            self.add_session('用户请求取消任务', 'warn')

    def step_done(self, v):
        rec = self.install_result
        if not rec:
            self.show_step(0); return
        self.add_heading(v, '安装完成', f'Menyoo DX12 {rec["version"]} 已安装到 {rec["runnerName"]}。启动游戏后按 {self.settings["openKey"]}（手柄 RB + ↓）呼出菜单。')
        c, b = self.card('安装结果', '字段来自安装后的实际文件检测')
        rows = [('运行器目录', rec['dir'], True), ('Proxy DLL', rec['proxyRel'], True), ('配置与预览', rec['stuff'] + '\\', True),
                ('加载日志', rec['stuff'] + '\\menyoo_proxy.log', True), ('安装模式', core.MODE_LABEL.get(rec['mode'], rec['mode']), False),
                ('防火墙规则', 'Menyoo DX12 Co-Op UDP · 已确认添加' if rec.get('fw') else ('Trainer 模式不修改' if rec['mode'] == 'trainer' else '未添加（可在工具页添加）'), False),
                ('可选附加', 'Chaos & Fun Pack 已安装' if rec.get('chaos') else '未安装', False),
                ('更新程序', rec['dir'] + '\\Update-Menyoo.cmd', True), ('卸载程序', rec['dir'] + '\\Uninstall-Menyoo.cmd', True)]
        self._kv([(k, val, mono, True) for k, val, mono in rows], b)
        v.addWidget(c)
        c2, b2 = self.card('接下来')
        for n, t, d in [(1, '正常启动你的游戏', f'通过 {rec["runnerName"]} 启动游戏。'),
                        (2, f'进入游戏后按 {self.settings["openKey"]}', '中文菜单自动载入；若无法打开请查看配置目录内的 menyoo_proxy.log。'),
                        (3, '联机合作（Online 模式）', '按 F7 → Online → Host Session 生成 6 位邀请码；好友 Join by Code 粘贴即可。')]:
            b2.addWidget(self.row(f'{n}. {t}', d, wrap_desc=True))
        v.addWidget(c2)
        v.addWidget(self.banner('更新、修复或卸载可随时回到本程序；卸载前会自动备份用户数据到 Menyoo-Backup-*。', 'info'))
        extra = [btn('桌面预览', 'secondary', self.action_preview)]
        if rec.get('runnerExe'):
            extra.insert(0, btn('启动游戏', 'primary', lambda: self.action_launch_runner(rec['dir'])))
        self.footer(v, btn('再安装到其他运行器', 'quiet', self.reset_wizard), [btn('检查更新 →', 'primary', lambda: self.show_page('update'))], extra=extra)

    def reset_wizard(self):
        self.step = 0; self.install_result = None; self.install_error = ''; self.settings['proxy'] = 'auto'
        self.load_state(False); self.show_step(0)

    # ============================================================ 任务轮询
    def poll_job(self):
        if not self.active:
            return
        job = self.active.get('job'); mode = self.active.get('mode')
        while True:
            try:
                ev = job.q.get_nowait()
            except queue.Empty:
                break
            if ev[0] == 'log':
                t, text, typ = ev[1], ev[2], ev[3]
                core.log_line(text)
                if mode == 'install':
                    self._install_lines.append((t, text, typ)); self._append_log(getattr(self, '_install_log', None), t, text, typ)
                elif mode == 'dialog' and self.active.get('dialog'):
                    self.active['dialog'].add_log(t, text, typ)
            elif ev[0] == 'done':
                self._finish_job(mode, True, ev[1])
            elif ev[0] == 'error':
                self._finish_job(mode, False, ev[1])

    def _finish_job(self, mode, ok, data):
        if mode == 'install':
            self.active = None; self.install_running = False
            if ok and isinstance(data, dict) and data.get('record'):
                self.install_result = data['record']; self.install_error = ''
                self.add_session('安装完成：' + data['record']['version'], 'ok')
                self.load_state(True); self.show_step(6)
            else:
                self.install_error = str(data); self.add_session('安装失败：' + self.install_error, 'bad'); self.show_step(5)
        elif mode == 'dialog':
            dlg = self.active.get('dialog'); job = self.active.get('job'); title = self.active.get('title', '任务')
            self.job_result = data if ok else None; self.job_error = None if ok else str(data)
            if ok:
                if isinstance(data, dict) and 'fw' in data:
                    self.st['fwRule'] = bool(data['fw'])
                self.add_session(title + '：完成', 'ok')
            else:
                self.add_session(title + '：失败 ' + self.job_error, 'bad')
            self.active = {'mode': 'dialog_done', 'job': job, 'dialog': None, 'title': title}
            if dlg:
                dlg.finish(ok, str(data) if not ok else self._dialog_result_text(title, data))

    def _dialog_result_text(self, title, data):
        if isinstance(data, dict):
            if 'tag' in data and 'updated' in data:
                if not data.get('updated'):
                    return f'当前已是最新版本（{data.get("latest", "")}），未执行写入'
                parts = []
                if data.get('packageUpdated'):
                    parts.append('本地安装包')
                if data.get('results'):
                    parts.append(f'{len(data.get("results", []))} 个位置')
                return f'已更新到 {data["tag"]}（{" + ".join(parts) or "无写入"}）'
            if 'removed' in data:
                return f'已卸载 {len(data.get("removed", []))} 个位置'
            if 'fw' in data:
                return '防火墙规则当前已存在' if data['fw'] else '防火墙规则当前未配置'
        return '完成'

    def run_dialog_job(self, title, fn, on_done=None):
        if self.active and self.active.get('mode') != 'dialog_done':
            QMessageBox.information(self, APP_NAME, '已有任务正在执行，请等待完成或先取消。'); return
        dlg = JobDialog(self, title, self.styleSheet()); job = Job(fn); dlg.job = job
        self.job_result = None; self.job_error = None
        self.active = {'mode': 'dialog', 'job': job, 'dialog': dlg, 'title': title}
        dlg.exec()
        err, res = self.job_error, self.job_result
        self.active = None
        self.load_state(True)
        if on_done:
            on_done(res, err)
        self.rebuild_current()

    # ============================================================ 更新与修复
    def page_update(self, v):
        st = self.st; d = self.settings; pkg = st['pkg']; cur = pkg['version']; info = self.upd_info
        self.add_heading(v, '更新与修复', '从 GitHub Releases 获取最新版：先释放到本地安装包目录（Menyoo），再用新版脚本覆盖所选运行器目录，保留安装模式与用户数据。默认官方直连，可选镜像加速；下载强制按官方 SHA256SUMS.txt 校验。')
        if not pkg['ok']:
            c, b = self.card('未定位 Menyoo 安装包', '更新前需要先定位存放 Menyoo 版本的目录（安装源）', head_right=lab('未定位', 'badgeWarn'))
            if pkg.get('staleOld'):
                b.addWidget(self.banner(f'上次记录的安装包位置已失效：{pkg["staleOld"]}', 'warn'))
            b.addWidget(self.banner('未找到含 dxgi.dll 与 scripts\\install.ps1 的 Menyoo 安装包目录。请点击「自动扫描」或手动选择 Menyoo 目录；定位后即可检查更新并把新版释放回该目录。', 'warn'))
            row = QHBoxLayout(); row.setSpacing(8)
            row.addWidget(btn('自动扫描', 'primary', self.action_auto_scan_pkg)); row.addWidget(btn('选择目录…', 'secondary', self.action_pick_pkg)); row.addStretch()
            b.addLayout(row); v.addWidget(c); v.addStretch(1); return
        src = core.pkg_source_label(pkg.get('source', ''))
        c, b = self.card('版本状态', f'本地安装包 {pkg["version"]} · {pkg["dir"]} · 位置来源：{src}', head_right=lab(self.mirror_label(), 'badgeAccent'))
        hr = QHBoxLayout(); hr.setSpacing(10)
        big = QLabel(cur); big.setStyleSheet('font-size:28px;font-weight:800;'); hr.addWidget(big)
        hr.addWidget(lab('本地安装包版本', 'muted')); hr.addStretch(); b.addLayout(hr)
        if info and info.get('ok') and info.get('publishedAt'):
            b.addWidget(lab(f'最新 Release {info.get("latest", "")} · 发布 {str(info.get("publishedAt", ""))[:10]} · 通道 {self.mirror_label()}', 'mono'))
        if not self.upd_checked or not info:
            b.addWidget(self.banner(f'尚未检查更新。点击下方按钮实际访问 GitHub Releases。当前通道：{self.mirror_label()}', 'info'))
        elif not info.get('ok'):
            b.addWidget(self.banner('检查更新失败：' + str(info.get('error', '')), 'bad'))
        elif info.get('updateAvailable'):
            b.addWidget(self.banner(f'发现新版本 {info["latest"]}（当前 {info["current"]}）。可点击「更新所选」自动下载、校验并更新。', 'warn'))
        else:
            b.addWidget(self.banner(f'当前安装包已是最新版本（{info["latest"]}）。检查通道：{self.mirror_label()}', 'ok'))
        br = QHBoxLayout(); br.setSpacing(8)
        n = len([i for i in st['installed'] if self.upd_targets.get(i['dir'], True)]) + (1 if self.upd_pkg else 0)
        br.addWidget(btn('检查更新', 'primary', self.action_check_update))
        br.addWidget(btn(f'即使最新，也重新下载并修复（{n} 项）', 'secondary', lambda: self.action_update(True)))
        br.addStretch(); b.addLayout(br)
        if info and info.get('ok') and info.get('notes'):
            b.addWidget(lab('更新说明摘要：' + info['notes'][:360].replace('\n', ' '), 'small', wrap=True, select=True))
        v.addWidget(c)

        c2, b2 = self.card('更新范围', '先释放新版到本地安装包目录，再覆盖所选运行器目录；顺序固定，两步都保留用户数据', head_right=lab('可分组取消', 'badgeMuted'))
        pcb = QCheckBox(); pcb.setChecked(self.upd_pkg)
        pcb.toggled.connect(self._set_upd_pkg)
        b2.addWidget(self.row(f'本地安装包 · {pkg["version"]} → 最新版', f'{pkg["dir"]}\n合并不覆盖：保留安装器 exe、缓存、menyooStuff 用户数据与其他用户文件；释放前仅备份将被替换的文件', pcb, wrap_desc=True))
        if not st['installed']:
            b2.addWidget(lab('未检测到已安装的运行器位置：仅更新本地安装包。要覆盖运行器，请先在安装向导完成一次安装。', 'small', wrap=True))
        else:
            for i in st['installed']:
                cb = QCheckBox(); cb.setChecked(self.upd_targets.get(i['dir'], True))
                cb.toggled.connect(lambda val, dd=i['dir']: self._set_upd_target(dd, val))
                b2.addWidget(self.row(f'{i["runnerName"]} · {i["version"]} · {core.MODE_SHORT.get(i["mode"], i["mode"])}', f'{i["dir"]} · {i["proxyRel"]}', cb, wrap_desc=True))
        nu = len([i for i in st['installed'] if self.upd_targets.get(i['dir'], True)])
        parts = []
        if self.upd_pkg:
            parts.append('本地安装包')
        if nu:
            parts.append(f'{nu} 个位置')
        b2.addWidget(btn(f'更新所选到最新版（{" + ".join(parts) or "未选择"}）', 'secondary', lambda: self.action_update(False)))
        v.addWidget(c2)

        c3, b3 = self.card('下载通道与镜像加速', '默认直连 GitHub；若国内访问缓慢或超时，可手动开启第三方镜像前缀加速。', head_right=lab('可选', 'tagLow'))
        seg = QHBoxLayout(); seg.setSpacing(8); grp = QButtonGroup(self); grp.setExclusive(True)
        for cid, text in [('official', '官方直连'), ('mirror', '镜像加速')]:
            sb = QPushButton(text); sb.setProperty('cls', 'optRow'); sb.setCheckable(True); sb.setChecked(d['updateChannel'] == cid)
            sb.setMinimumHeight(34); sb.setCursor(Qt.PointingHandCursor); sb.clicked.connect(lambda checked=False, c=cid: self.set_update_channel(c))
            grp.addButton(sb); seg.addWidget(sb, 1)
        b3.addLayout(seg)
        if d['updateChannel'] == 'mirror':
            cbs = QComboBox(); cbs.addItems(['gh-proxy.com · https://gh-proxy.com/', 'ghfast.top · https://ghfast.top/', 'mirror.ghproxy.com · https://mirror.ghproxy.com/', '自定义前缀…'])
            keys = ['gh-proxy', 'ghfast', 'ghproxy', 'custom']; cbs.setCurrentIndex(keys.index(d['mirrorPreset']) if d['mirrorPreset'] in keys else 0)
            cbs.currentIndexChanged.connect(lambda idx: self.set_mirror_preset(keys[idx]))
            b3.addWidget(self._field_row_simple('镜像服务（前缀 + 原始 GitHub 地址）', cbs, 260))
            if d['mirrorPreset'] == 'custom':
                self.mirror_edit = QLineEdit(d['mirrorCustom']); self.mirror_edit.setPlaceholderText('https://your-mirror.example/')
                self.mirror_edit.editingFinished.connect(self._on_mirror_custom)
                b3.addWidget(self.mirror_edit)
                b3.addWidget(lab('格式：前缀 + 原始 GitHub 地址；留空视为无效。不要输入任何账号凭据。', 'small', wrap=True))
            tb = btn('测速中…' if self.mirror_busy else '测速（真实请求）', 'secondary', self.action_test_mirrors); tb.setEnabled(not self.mirror_busy); tb.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
            b3.addWidget(tb)
            lat = self.mirror_lat
            if lat:
                parts = []
                for x in lat.get('results', []):
                    parts.append(f'{x["name"]} ' + (f'{x["ms"]} ms' + ('（最快）' if lat.get('fastest') == x['id'] else '') if x['ok'] else '失败'))
                b3.addWidget(lab('测速结果：' + ' · '.join(parts), 'small', wrap=True))
                b3.addWidget(lab('以上为实际请求 SHA256SUMS.txt 的耗时，不同地区与时段会有波动。', 'small', wrap=True))
            od = QCheckBox('仅加速 Release 下载，版本检测（api.github.com）仍直连（推荐；镜像不支持 API 时保持勾选）')
            od.setChecked(bool(d['onlyDownload'])); od.toggled.connect(self._set_only_download); b3.addWidget(od)
            fb = QCheckBox('镜像失败时自动回退到官方直连（不会静默改用其他第三方镜像）')
            fb.setChecked(bool(d['fallback'])); fb.toggled.connect(lambda val: self.settings.__setitem__('fallback', bool(val))); b3.addWidget(fb)
            if d['mirrorPreset'] == 'custom' and not core.normalize_prefix(d['mirrorCustom']):
                b3.addWidget(self.banner('尚未填写自定义镜像前缀：请先填写以 https:// 开头的地址，否则无法检查更新或下载。', 'warn'))
        px = self.mirror_prefix() if d['updateChannel'] == 'mirror' else ''
        api_url = (px + core.GH_API) if (px and not d['onlyDownload']) else core.GH_API
        asset_url = (px + f'https://github.com/{core.GH_REPO}/releases/download/{cur}/Menyoo-DX12-{cur}-Windows-x64.zip') if px else f'https://github.com/{core.GH_REPO}/releases/download/{cur}/Menyoo-DX12-{cur}-Windows-x64.zip'
        b3.addWidget(lab('实际请求地址预览', 'muted'))
        b3.addWidget(lab(f'版本检测  {api_url}\nRelease 包  {asset_url}', 'path', wrap=True, select=True))
        b3.addWidget(self.banner('第三方镜像不保证可靠：镜像运营方能看见你的请求，也可能缓存滞后。只下载公开 Release ZIP，并强制校验 SHA256；哈希不符不会写入。', 'warn'))
        v.addWidget(c3)

    def _field_row_simple(self, title, widget, w=0):
        if w:
            widget.setFixedWidth(w)
        f = QFrame(); f.setProperty('cls', 'row'); h = QHBoxLayout(f); h.setContentsMargins(0, 8, 2, 8)
        h.addWidget(lab(title, 'rowTitle'), 1); h.addWidget(widget, 0, Qt.AlignVCenter); return f

    def _set_upd_target(self, d, val):
        self.upd_targets[d] = bool(val); self.build_page('update')

    def _set_upd_pkg(self, val):
        self.upd_pkg = bool(val); self.build_page('update')

    def set_update_channel(self, c):
        self.settings['updateChannel'] = c; self.upd_checked = False; self.upd_info = None
        self.build_page('update'); self.update_chrome()

    def set_mirror_preset(self, key):
        self.settings['mirrorPreset'] = key
        if key == 'custom':
            self.settings['updateChannel'] = 'mirror'
        self.upd_checked = False; self.upd_info = None; self.build_page('update')

    def _on_mirror_custom(self):
        if hasattr(self, 'mirror_edit'):
            self.settings['mirrorCustom'] = self.mirror_edit.text().strip()
            self.upd_checked = False; self.upd_info = None
            QTimer.singleShot(0, lambda: self.page == 'update' and self.build_page('update'))

    def _set_only_download(self, val):
        self.settings['onlyDownload'] = bool(val); self.upd_checked = False; self.upd_info = None

    def action_check_update(self):
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            self.upd_info = core.check_update({'channel': self.settings['updateChannel'], 'preset': self.settings['mirrorPreset'],
                                               'custom': self.settings['mirrorCustom'], 'onlyDownload': self.settings['onlyDownload']})
            self.upd_checked = True
            self.add_session(f'检查更新（{self.mirror_label()}）：当前 {self.upd_info.get("current")}，最新 {self.upd_info.get("latest")}', 'info')
        except Exception as e:
            self.upd_info = {'ok': False, 'error': str(e)}; self.upd_checked = True; self.add_session('检查更新失败：' + str(e), 'bad')
        finally:
            QApplication.restoreOverrideCursor()
        self.build_page('update'); self.update_chrome()

    def action_test_mirrors(self):
        if self.mirror_busy:
            return
        self.mirror_busy = True; self.mirror_lat = None

        def run():
            try:
                self.mirror_lat = core.test_mirrors(); self.add_session('镜像测速完成：' + self.mirror_lat.get('fastest', ''), 'info')
            except Exception as e:
                self.add_session('镜像测速失败：' + str(e), 'bad')
            finally:
                self.mirror_busy = False
        threading.Thread(target=run, daemon=True).start()
        self.build_page('update'); QTimer.singleShot(300, self._wait_mirrors)

    def _wait_mirrors(self):
        if self.mirror_busy:
            QTimer.singleShot(300, self._wait_mirrors)
        elif self.page == 'update':
            self.build_page('update')

    def _update_body(self, repair):
        d = self.settings
        targets = [i['dir'] for i in self.st['installed'] if self.upd_targets.get(i['dir'], True)]
        return {'targets': targets, 'updatePackage': bool(self.upd_pkg), 'updateRunners': bool(targets),
                'channel': d['updateChannel'], 'preset': d['mirrorPreset'], 'custom': d['mirrorCustom'],
                'onlyDownload': d['onlyDownload'], 'repair': bool(repair)}

    def action_update(self, repair):
        body = self._update_body(repair); n = len(body['targets']) + (1 if body['updatePackage'] else 0)
        if not n:
            QMessageBox.information(self, APP_NAME, '请至少勾选本地安装包或一个已安装位置'); return
        if not repair and self.upd_info and self.upd_info.get('ok') and not self.upd_info.get('updateAvailable'):
            QMessageBox.information(self, APP_NAME, '当前已是最新版本，无需更新。'); return
        if self.settings['updateChannel'] == 'mirror' and not self.mirror_prefix():
            QMessageBox.warning(self, APP_NAME, '请先填写自定义镜像前缀，或切回官方直连。'); return
        if repair:
            scope = []
            if body['updatePackage']:
                scope.append('本地安装包：' + self.st['pkg']['dir'])
            scope += ['运行器：' + x for x in body['targets']]
            c = ConfirmDialog(self, '重新下载并修复安装？',
                              f'将按当前通道（{self.mirror_label()}）下载最新 Release ZIP，校验 SHA256 后释放到本地安装包目录并覆盖以下位置（保留用户配置，覆盖前备份将被替换文件）：<br><br>' + '<br>'.join(html.escape(x) for x in scope),
                              '我了解这会重新写入本地安装包目录与所选运行器目录，并确认继续。', '开始修复')
            if c.exec() != QDialog.Accepted:
                return
        self.add_session(f'开始{"修复" if repair else "更新"}：通道 {self.mirror_label()}（{n} 项）', 'info')
        self.run_dialog_job('重新下载并修复 Menyoo DX12' if repair else '更新 Menyoo DX12', lambda emit, cancel: core.update_worker(body, emit, cancel))

    # ============================================================ 卸载与备份
    def page_uninstall(self, v):
        st = self.st; inst = st['installed']
        self.add_heading(v, '卸载与备份', '卸载前自动把用户数据备份到 Menyoo-Backup-*，并还原被改名 / 链接的第三方 dxgi.dll。')
        if not inst:
            c, b = self.card('卸载与备份')
            b.addWidget(lab('没有可卸载的安装', 'rowTitle'))
            b.addWidget(lab('当前未检测到 Menyoo DX12 安装记录。完成一次安装后，这里会列出检测到的位置。', 'small', wrap=True))
            b.addWidget(btn('前往安装向导', 'primary', lambda: self.show_page('install')))
            v.addWidget(c); return
        c, b = self.card(f'安装位置（{len(inst)}）')
        n = 0
        for i in inst:
            cb = QCheckBox(); sel = self.unsel.get(i['dir'], True); cb.setChecked(sel); n += 1 if sel else 0
            cb.toggled.connect(lambda val, dd=i['dir']: self._set_unsel(dd, val))
            b.addWidget(self.row(f'{i["runnerName"]} · {i["version"]} · {core.MODE_SHORT.get(i["mode"], i["mode"])}', f'{i["dir"]}\n代理：{i["proxyRel"]} · 数据：{i["stuff"]}\\', cb, wrap_desc=True))
        v.addWidget(c)
        c2, b2 = self.card('卸载选项')
        b2.addWidget(self.toggle_row('卸载前备份用户数据', '配置、载具、服装、Loadout、Spooner、地图、脚本、横幅与字体 → 运行器目录旁的 Menyoo-Backup-YYYYMMDD-HHMMSS\\（由官方卸载脚本执行）',
                                     'unBackup', self.un_backup, lambda val: setattr(self, 'un_backup', bool(val))))
        b2.addWidget(self.toggle_row('同时移除联机防火墙规则', f'Menyoo DX12 Co-Op UDP · UDP 7788,27016-27020 · 需管理员；当前：{"已配置" if st["fwRule"] else "未配置"}',
                                     'unFw', bool(self.un_fw and st['fwRule']), lambda val: setattr(self, 'un_fw', bool(val)), enabled=bool(st['fwRule'])))
        v.addWidget(c2)
        c3, b3 = self.card('影响说明')
        b3.addWidget(lab('会移除：代理 DLL（按文件标记识别）、menyooStuff\\、Update / Uninstall 维护脚本、可选防火墙规则、安装记录。\n不会触碰：游戏本体与存档、被安装器改名备份的第三方 dxgi、Menyoo-Backup-* 备份。', 'small', wrap=True))
        v.addWidget(c3)
        v.addWidget(self.banner('卸载属于高风险操作：将弹出确认框，勾选确认项后才能继续。', 'warn'))
        ub = btn(f'卸载所选（{n} 项）', 'danger', self.action_uninstall); ub.setEnabled(n > 0); ub.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        v.addWidget(ub)

    def _set_unsel(self, d, val):
        self.unsel[d] = bool(val); self.build_page('uninstall')

    def action_uninstall(self):
        dirs = [i['dir'] for i in self.st['installed'] if self.unsel.get(i['dir'], True)]
        if not dirs:
            return
        body = '此操作将从下列安装位置删除 Menyoo 文件（官方卸载脚本会先尝试备份用户数据；卸载后需重新安装才能恢复菜单）：<br><br>' + '<br>'.join('<b>' + html.escape(d) + '</b>' for d in dirs) + ('<br><br>同时移除联机防火墙规则 Menyoo DX12 Co-Op UDP。' if (self.un_fw and self.st['fwRule']) else '')
        c = ConfirmDialog(self, '确认卸载 Menyoo DX12？', body, '我已了解将移除所选位置的 Menyoo DLL、menyooStuff 及维护脚本，并确认卸载。', '备份并卸载')
        if c.exec() != QDialog.Accepted:
            return
        remove_fw = bool(self.un_fw and self.st['fwRule'])
        self.add_session(f'开始卸载 {len(dirs)} 个位置' + ('（并移除防火墙规则）' if remove_fw else ''), 'warn')
        self.run_dialog_job('卸载 Menyoo DX12', lambda emit, cancel: core.uninstall_worker(dirs, remove_fw, emit, cancel))

    # ============================================================ 工具
    def page_tools(self, v):
        st = self.st
        self.add_heading(v, '防火墙与工具', '管理联机防火墙规则、启动桌面预览（不进入游戏查看菜单效果），以及查看本次会话的操作记录。')
        c, b = self.card('联机防火墙规则', '对应官方安装器 [5] Allow Co-Op Firewall', head_right=lab('已配置' if st['fwRule'] else '未配置', 'badgeOk' if st['fwRule'] else 'badgeMuted'))
        self._kv([('规则名称', 'Menyoo DX12 Co-Op UDP', True, True), ('入站端口', 'UDP 7788, 27016-27020', True, True),
                  ('网络配置', '专用（Private）· 域（Domain）', False, True), ('用途', 'Co-Op 直连游玩、局域网发现、中继 / STUN', False, True), ('权限要求', '管理员（脚本会弹出 UAC 提示）', False, True)], b)
        br = QHBoxLayout(); br.setSpacing(8)
        if st['fwRule']:
            br.addWidget(btn('移除防火墙规则', 'danger', self.action_fw_remove))
        else:
            br.addWidget(btn('添加防火墙规则', 'primary', lambda: self.action_fw('add')))
        br.addStretch(); b.addLayout(br)
        b.addWidget(lab('Trainer 模式不需要该规则；Online / Both 模式下添加规则需要管理员权限。若取消 UAC，局域网直连可能被拦截，仍可通过官方中继游玩。', 'small', wrap=True))
        v.addWidget(c)

        c2, b2 = self.card('桌面预览', 'menyoo-preview.exe · 无需启动游戏')
        b2.addWidget(self.row('在 Windows 桌面直接渲染菜单界面', '用于检查主题、语言、物品预览与按键操作；不连接游戏进程。', btn('启动桌面预览', 'secondary', self.action_preview), wrap_desc=True))
        v.addWidget(c2)

        c3, b3 = self.card('程序信息')
        self._kv([('安装包目录', st['pkg']['dir'] or '未定位', True, True), ('位置来源', core.pkg_source_label(st['pkg'].get('source', '')), False, True),
                  ('安装包版本', st['pkg']['version'], False, True), ('已检测运行器', '、'.join(r['name'] for r in st['runners']) or '无', False, True),
                  ('权限', '管理员' if st['admin'] else '标准用户（防火墙变更会请求 UAC）', False, True), ('缓存目录', st['cacheDir'], True, True),
                  ('配置文件', str(core.SETTINGS_FILE), True, True)], b3)
        v.addWidget(c3)

        c4, b4 = self.card('本次会话日志')
        te = QTextEdit(); te.setObjectName('logBox'); te.setReadOnly(True); te.setMinimumHeight(140)
        for t, text, typ in self.session:
            color = LOG_COLORS.get(typ, LOG_COLORS['info'])
            te.append(f'<span style="color:#7d8ea3">[{html.escape(t)}]</span> <span style="color:{color}">{html.escape(text)}</span>')
        b4.addWidget(te); v.addWidget(c4)

    def action_fw(self, action):
        if action == 'remove':
            c = ConfirmDialog(self, '移除联机防火墙规则？', '将从 Windows 防火墙删除入站规则 Menyoo DX12 Co-Op UDP（UDP 7788, 27016-27020）。移除后局域网 / 直连联机可能被拦截，仍可通过官方中继游玩。',
                              '我了解移除后联机直连可能受影响。', '移除规则')
            if c.exec() != QDialog.Accepted:
                return
        self.add_session(('开始移除' if action == 'remove' else '开始添加') + '防火墙规则', 'info')
        self.run_dialog_job('移除联机防火墙规则' if action == 'remove' else '添加联机防火墙规则', lambda emit, cancel: core.firewall_worker(action, emit, cancel))

    def action_fw_remove(self):
        self.action_fw('remove')

    def action_preview(self):
        try:
            core.launch_preview(); self.add_session('已启动桌面预览 menyoo-preview.exe', 'info')
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, str(e))

    def action_launch_runner(self, d):
        try:
            core.launch_runner(d); self.add_session('已启动运行器：' + d, 'info')
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, str(e))

    # ============================================================ 关于
    def page_about(self, v):
        st = self.st
        self.add_heading(v, '关于安装程序', 'Menyoo DX12 发行包的独立可视化安装外壳（单文件 Windows 可执行程序）。所有真实写入由发行包自带 scripts\\install.ps1 与官方 GitHub Release 完成，本程序不重写安装逻辑。')
        c, b = self.card('版本与路径')
        self._kv([('安装程序', f'v{VERSION}（PySide6 便携版）', False, False), ('安装包', f'{st["pkg"]["version"]} · {st["pkg"]["dir"] or "未定位"}', True, True),
                  ('程序所在目录', str(core.BASE_DIR), True, True), ('缓存 / 日志目录', str(core.CACHE_DIR), True, True),
                  ('配置文件', str(core.SETTINGS_FILE), True, True),
                  ('运行权限', '管理员' if st['admin'] else '标准用户', False, False), ('上游项目', 'github.com/joeplenty/menyoo-dx12', True, True),
                  ('许可与性质', '非官方社区工具，与 Menyoo DX12 上游项目官方无关；许可说明见 README', False, True)], b)
        b.addWidget(self.banner('请只使用合法拥有的游戏副本；修改器 / 作弊功能仅限离线剧情模式，请勿注入任何带反作弊的线上游戏。', 'warn'))
        v.addWidget(c)
        c2, b2 = self.card('工作方式')
        for t in ['安装包定位：安装、更新、卸载共用可配置的 Menyoo 包目录；自动扫描或手动指定并记住在 MenyooDX12InstallerData\\settings.json，不要求 exe 与包放在一起。',
                  '安装：调用 scripts\\install.ps1 -GameDir … -Mode … -ProxyName …；可选 Chaos 附加包与联机防火墙规则（UAC）。',
                  '参数预置：写入 menyooConfig.ini 前自动备份为 *.installer-backup-*。',
                  '更新 / 修复：GitHub Releases API，可选镜像前缀加速下载；强制比对官方 SHA256SUMS.txt 后解压，先按官方同步规则释放到本地安装包目录（仅备份将被替换的文件），再调用新版安装脚本覆盖所选运行器。',
                  '卸载：调用 install.ps1 -Uninstall -GameDir …（官方脚本备份到 Menyoo-Backup-*），可同时移除防火墙规则。',
                  '便携：缓存、下载临时文件、备份、配置与 installer.log 均保存在程序旁 MenyooDX12InstallerData\\；不写注册表、不常驻后台。']:
            b2.addWidget(lab('· ' + t, 'small', wrap=True))
        v.addWidget(c2)

    # ============================================================ 事件
    def _build_shell_bindings(self):
        pass


def resource_path(name):
    base = getattr(sys, '_MEIPASS', Path(__file__).resolve().parent)
    return str(Path(base) / name)


def main():
    if os.name == 'nt':
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Menyoo.DX12.Installer')
        except Exception:
            pass
    if '--selftest' in sys.argv:
        st = core.build_state(True)
        lines = [f'BASE_DIR {core.BASE_DIR}', f'CACHE_DIR {core.CACHE_DIR}', f'SETTINGS_FILE {core.SETTINGS_FILE}',
                 f'package {st["pkg"]["ok"]} {st["pkg"]["version"]} {st["pkg"]["dir"]} source={st["pkg"].get("source", "")} locked={st["pkg"].get("locked")} staleOld={st["pkg"].get("staleOld", "")}',
                 f'runners {[(r["name"], r["dir"], r["exe"]) for r in st["runners"]]}',
                 f'installed {[(i["runnerName"], i["version"], i["mode"]) for i in st["installed"]]} fw={st["fwRule"]} admin={st["admin"]}']
        out = '\n'.join(lines)
        try:
            (core.CACHE_DIR / 'selftest.txt').write_text(out, encoding='utf-8')
        except Exception:
            pass
        print(out)
        return
    shot_dir = None; size = None
    if '--screenshot' in sys.argv:
        i = sys.argv.index('--screenshot'); shot_dir = Path(sys.argv[i + 1]) if i + 1 < len(sys.argv) else Path('shots')
        shot_dir.mkdir(parents=True, exist_ok=True)
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    if '--size' in sys.argv:
        i = sys.argv.index('--size'); size = sys.argv[i + 1] if i + 1 < len(sys.argv) else None
    app = QApplication(sys.argv[:1]); app.setStyle('Fusion')
    app.setFont(QFont('Microsoft YaHei UI', 9))
    ico = resource_path('icon.ico')
    if os.path.exists(ico):
        app.setWindowIcon(QIcon(ico))
    win = App()
    if '--theme' in sys.argv:
        i = sys.argv.index('--theme')
        if i + 1 < len(sys.argv) and sys.argv[i + 1] in THEMES:
            win.theme = sys.argv[i + 1]; win.apply_theme(); win.rebuild_current()
    if size and 'x' in size:
        try:
            w, h = size.lower().split('x'); win.resize(int(w), int(h))
        except Exception:
            pass
    win.show()
    if shot_dir:
        def snap(name, fn):
            fn()
            for _ in range(4):
                app.processEvents(); time.sleep(0.05)
            win.grab().save(str(shot_dir / f'{name}.png'))
        snap('01_install_step0', lambda: win.show_step(0))
        snap('02_install_step1', lambda: win.show_step(1))
        snap('03_install_step2', lambda: win.show_step(2))
        snap('04_install_step3', lambda: win.show_step(3))
        snap('05_install_step4', lambda: win.show_step(4))
        def upd():
            win.upd_info = {'ok': True, 'current': win.st['pkg']['version'], 'latest': win.st['pkg']['version'], 'publishedAt': '2026-12-15T11:35:42Z', 'updateAvailable': False, 'notes': '[4.3.1] 开源与杀毒误报修复…'}
            win.upd_checked = True; win.show_page('update')
        snap('06_update', upd)
        def updm():
            win.settings['updateChannel'] = 'mirror'; win.mirror_lat = {'results': [{'id': 'official', 'name': '官方直连', 'ok': True, 'ms': 2298}, {'id': 'gh-proxy', 'name': 'gh-proxy.com', 'ok': True, 'ms': 1620}, {'id': 'ghfast', 'name': 'ghfast.top', 'ok': False}, {'id': 'ghproxy', 'name': 'mirror.ghproxy.com', 'ok': False}], 'fastest': 'gh-proxy'}
            win.build_page('update')
        snap('07_update_mirror', updm)
        snap('08_uninstall', lambda: win.show_page('uninstall'))
        snap('09_tools', lambda: win.show_page('tools'))
        snap('10_about', lambda: win.show_page('about'))
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
