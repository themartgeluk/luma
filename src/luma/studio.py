"""LUMA Studio desktop IDE.

PySide6 provides the native desktop shell. The language server is launched as the
existing `luma lsp` subprocess and communicates over Content-Length JSON-RPC.
"""
from __future__ import annotations
import json, os, shlex, shutil, subprocess, sys, threading
from pathlib import Path
from typing import Any

from . import __version__

try:
    from PySide6 import QtCore, QtGui, QtWidgets
except ImportError as exc:
    raise SystemExit("LUMA Studio requires PySide6. Install with: pip install 'luma-lang[studio]'") from exc

APP_NAME = "LUMA Studio"
APP_VERSION = __version__


def bundled_resources_dir() -> Path | None:
    """Return the Resources directory for a frozen macOS app bundle."""
    if getattr(sys, "frozen", False) and sys.platform == "darwin":
        return Path(sys.executable).resolve().parent.parent / "Resources"
    return None


def bundled_runtime_executable(name: str) -> Path | None:
    resources = bundled_resources_dir()
    if resources is None:
        return None
    candidate = resources / "luma-runtime" / name
    return candidate if candidate.is_file() else None


def default_luma_executable() -> str:
    bundled = bundled_runtime_executable("luma")
    return str(bundled) if bundled else "luma"
def config_dir() -> Path:
    if sys.platform == "win32":
        base=Path(os.environ.get("APPDATA",Path.home()/"AppData/Roaming"))
    elif sys.platform=="darwin":
        base=Path.home()/ "Library"/"Application Support"
    else:
        base=Path(os.environ.get("XDG_CONFIG_HOME",Path.home()/".config"))
    p=base/"LUMA Studio";p.mkdir(parents=True,exist_ok=True);return p

class Settings:
    def __init__(self):
        self.path=config_dir()/"settings.json"
        try:self.data=json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError,ValueError):self.data={"recent":[],"font_size":13,"theme":"dark","luma_executable":"luma","panel_explorer":260,"panel_terminal":190}
    def save(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        tmp=self.path.with_suffix(".tmp");tmp.write_text(json.dumps(self.data,indent=2),encoding="utf-8");tmp.replace(self.path)
    def remember(self,path):
        value=str(Path(path).resolve());items=[value]+[x for x in self.data.get("recent",[]) if x!=value]
        self.data["recent"]=items[:12];self.save()

class LspClient(QtCore.QObject):
    diagnostics=QtCore.Signal(str,list)
    message=QtCore.Signal(str)
    response=QtCore.Signal(str)
    def __init__(self, executable="luma", parent=None):
        super().__init__(parent);self.executable=executable;self.process=None;self.seq=0;self.pending={};self.documents={};self.lock=threading.Lock()
        self.reader=None;self.response.connect(self._deliver,QtCore.Qt.ConnectionType.QueuedConnection)
    def start(self,cwd=None):
        self.stop()
        command=[self.executable,"lsp"]
        try:self.process=subprocess.Popen(command,cwd=cwd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
        except OSError as exc:self.message.emit(f"Unable to start LUMA Language Server: {exc}");return False
        self.reader=threading.Thread(target=self._read_loop,name="luma-lsp-reader",daemon=True);self.reader.start()
        self.request("initialize",{"processId":os.getpid(),"rootUri":Path(cwd or Path.cwd()).resolve().as_uri(),"capabilities":{}},lambda r: self.notify("initialized",{}))
        return True
    def stop(self):
        p=self.process;self.process=None
        if p and p.poll() is None:
            try:self.notify("shutdown",{});p.terminate();p.wait(timeout=1)
            except Exception:
                try:p.kill()
                except Exception:pass
    def _send(self,obj):
        p=self.process
        if not p or not p.stdin:return False
        data=json.dumps(obj,separators=(",",":")).encode("utf-8")
        try:
            with self.lock:
                p.stdin.write(f"Content-Length: {len(data)}\r\n\r\n".encode()+data);p.stdin.flush()
            return True
        except (BrokenPipeError,OSError) as exc:self.message.emit(f"LSP connection closed: {exc}");return False
    def request(self,method,params,callback=None):
        self.seq+=1;ident=self.seq
        if callback:self.pending[ident]=callback
        self._send({"jsonrpc":"2.0","id":ident,"method":method,"params":params})
        return ident
    def notify(self,method,params):self._send({"jsonrpc":"2.0","method":method,"params":params})
    def _read_loop(self):
        p=self.process
        while p and p.stdout:
            headers={}
            try:
                line=p.stdout.readline()
                if not line:break
                while line not in (b"\r\n",b"\n",b""):
                    if b":" in line:
                        k,v=line.decode("ascii","replace").split(":",1);headers[k.lower()]=v.strip()
                    line=p.stdout.readline()
                size=int(headers.get("content-length","0"))
                if not size:continue
                msg=json.loads(p.stdout.read(size))
            except Exception as exc:
                self.message.emit(f"LSP protocol error: {exc}");break
            if "id" in msg:
                if msg["id"] in self.pending:self.response.emit(json.dumps(msg))
            elif msg.get("method")=="textDocument/publishDiagnostics":
                params=msg.get("params",{});self.diagnostics.emit(params.get("uri",""),params.get("diagnostics",[]))
    @QtCore.Slot(str)
    def _deliver(self,payload):
        msg=json.loads(payload);cb=self.pending.pop(msg["id"],None)
        if cb:cb(msg.get("result"))
    def open_document(self,path,text,version=1):
        uri=Path(path).resolve().as_uri();self.documents[uri]=version
        self.notify("textDocument/didOpen",{"textDocument":{"uri":uri,"languageId":"luma","version":version,"text":text}})
    def change_document(self,path,text,version):
        uri=Path(path).resolve().as_uri();self.documents[uri]=version
        self.notify("textDocument/didChange",{"textDocument":{"uri":uri,"version":version},"contentChanges":[{"text":text}]})
    def close_document(self,path):
        uri=Path(path).resolve().as_uri();self.notify("textDocument/didClose",{"textDocument":{"uri":uri}})
    def query(self,method,path,position,callback,extra=None):
        params={"textDocument":{"uri":Path(path).resolve().as_uri()},"position":position}
        if extra:params.update(extra)
        self.request(method,params,callback)

class Terminal(QtWidgets.QWidget):
    def __init__(self,parent=None):
        super().__init__(parent);layout=QtWidgets.QVBoxLayout(self);layout.setContentsMargins(2,2,2,2)
        self.tabs=QtWidgets.QTabWidget();layout.addWidget(self.tabs)
        bar=QtWidgets.QHBoxLayout();self.command=QtWidgets.QLineEdit();self.command.setPlaceholderText("Run a command, e.g. luma run main.luma")
        run=QtWidgets.QPushButton("Run");run.clicked.connect(self.execute);self.command.returnPressed.connect(self.execute)
        clear=QtWidgets.QPushButton("Clear");clear.clicked.connect(self.clear)
        bar.addWidget(self.command,1);bar.addWidget(run);bar.addWidget(clear);layout.addLayout(bar)
        self.new_session()
    def new_session(self):
        output=QtWidgets.QPlainTextEdit();output.setReadOnly(True);output.setMaximumBlockCount(10000)
        index=self.tabs.addTab(output,f"Terminal {self.tabs.count()+1}");self.tabs.setCurrentIndex(index)
    def current(self):return self.tabs.currentWidget()
    def write(self,text):
        if self.current():self.current().appendPlainText(text.rstrip("\n"))
    def execute(self):
        raw=self.command.text().strip()
        if not raw:return
        self.command.clear();self.write("$ "+raw)
        # Shell is intentionally enabled for normal developer toolchains.
        cwd=getattr(self,"cwd",str(Path.cwd()))
        p=subprocess.Popen(raw,shell=True,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
        def reader():
            for line in p.stdout:self.write(line)
            code=p.wait();self.write(f"[process exited with code {code}]")
        threading.Thread(target=reader,daemon=True).start()
    def clear(self):
        if self.current():self.current().clear()

class CodeEditor(QtWidgets.QPlainTextEdit):
    fileSaved=QtCore.Signal(str)
    def __init__(self,lsp,parent=None):
        super().__init__(parent);self.lsp=lsp;self.path=None;self.version=1;self.dirty=False;self._loading=False
        self.setLineWrapMode(QtWidgets.QPlainTextEdit.LineWrapMode.NoWrap)
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ")*4)
        self.setStyleSheet("QPlainTextEdit{background:#11151c;color:#e5e7eb;border:0;selection-background-color:#29476a;} ")
        self.cursorPositionChanged.connect(self._highlight_line)
        self.textChanged.connect(self._changed)
    def load_file(self,path):
        self._loading=True;self.path=str(Path(path).resolve());self.setPlainText(Path(path).read_text(encoding="utf-8"));self.document().setModified(False);self.dirty=False;self._loading=False
        self.lsp.open_document(self.path,self.toPlainText(),self.version);self._highlight_line()
    def _changed(self):
        if self._loading:return
        self.version+=1;self.dirty=True;self.document().setModified(True)
        if self.path:self.lsp.change_document(self.path,self.toPlainText(),self.version)
    def save(self):
        if not self.path:return False
        Path(self.path).write_text(self.toPlainText(),encoding="utf-8");self.document().setModified(False);self.dirty=False;self.fileSaved.emit(self.path);return True
    def _highlight_line(self):
        selection=QtWidgets.QTextEdit.ExtraSelection();selection.format.setBackground(QtGui.QColor("#192534"));selection.format.setProperty(QtGui.QTextFormat.Property.FullWidthSelection,True);selection.cursor=self.textCursor();selection.cursor.clearSelection()
        self.setExtraSelections([selection])
    def keyPressEvent(self,event):
        if event.key()==QtCore.Qt.Key.Key_Tab and not event.modifiers():
            self.insertPlainText("    ");return
        if event.key()==QtCore.Qt.Key.Key_Slash and event.modifiers() & QtCore.Qt.KeyboardModifier.ControlModifier:
            cursor=self.textCursor();cursor.movePosition(QtGui.QTextCursor.MoveOperation.StartOfLine);cursor.insertText("# ");return
        super().keyPressEvent(event)
    def current_position(self):
        c=self.textCursor();return {"line":c.blockNumber(),"character":c.positionInBlock()}

class LumaHighlighter(QtGui.QSyntaxHighlighter):
    def __init__(self,document):
        super().__init__(document);self.rules=[]
        def rule(pattern,color,bold=False):
            fmt=QtGui.QTextCharFormat();fmt.setForeground(QtGui.QColor(color))
            if bold:fmt.setFontWeight(QtGui.QFont.Weight.Bold)
            self.rules.append((QtCore.QRegularExpression(pattern),fmt))
        rule(r"\b(let|set|constant|function|return|if|otherwise|end|repeat|times|while|break|continue|import|from|as|export)\b","#c792ea",True)
        rule(r"\b(true|false|nil)\b","#f78c6c")
        rule(r'"([^"\\]|\\.)*"',"#c3e88d")
        rule(r"\b[0-9]+(\.[0-9]+)?\b","#f78c6c")
        rule(r"#.*$","#697386")
        rule(r"\b(say|input|length|type|number|text|random|range|clock)\b","#82aaff")
    def highlightBlock(self,text):
        for regex,fmt in self.rules:
            it=regex.globalMatch(text)
            while it.hasNext():
                match=it.next();self.setFormat(match.capturedStart(),match.capturedLength(),fmt)

class Explorer(QtWidgets.QTreeWidget):
    openFile=QtCore.Signal(str)
    def __init__(self,parent=None):
        super().__init__(parent);self.setHeaderHidden(True);self.root_path=None;self.itemDoubleClicked.connect(self._open)
    def set_root(self,path):
        self.root_path=Path(path).resolve();self.clear();root=QtWidgets.QTreeWidgetItem([self.root_path.name]);root.setData(0,QtCore.Qt.ItemDataRole.UserRole,str(self.root_path));self.addTopLevelItem(root);self._fill(root,self.root_path);root.setExpanded(True)
    def _fill(self,item,path):
        try:children=sorted(path.iterdir(),key=lambda x:(x.is_file(),x.name.lower()))
        except OSError:return
        for child in children:
            if child.name in (".git","__pycache__","dist",".luma","node_modules"):continue
            node=QtWidgets.QTreeWidgetItem([child.name]);node.setData(0,QtCore.Qt.ItemDataRole.UserRole,str(child));item.addChild(node)
            if child.is_dir():self._fill(node,child)
    def _open(self,item,column):
        p=Path(item.data(0,QtCore.Qt.ItemDataRole.UserRole) or "")
        if p.is_file():self.openFile.emit(str(p))

class JsonHighlighter(QtGui.QSyntaxHighlighter):
    def __init__(self,document):
        super().__init__(document);self.rules=[]
        for pattern,color in [(r'"(?:[^"\\\\]|\\\\.)*"(?=\\s*:)',"#82aaff"),(r'"(?:[^"\\\\]|\\\\.)*"',"#c3e88d"),(r'\\b(true|false|null)\\b',"#f78c6c"),(r'-?\\b[0-9]+(?:\\.[0-9]+)?\\b',"#f78c6c")]:
            fmt=QtGui.QTextCharFormat();fmt.setForeground(QtGui.QColor(color));self.rules.append((QtCore.QRegularExpression(pattern),fmt))
    def highlightBlock(self,text):
        for regex,fmt in self.rules:
            it=regex.globalMatch(text)
            while it.hasNext():
                m=it.next();self.setFormat(m.capturedStart(),m.capturedLength(),fmt)


class StudioWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__();self.settings=Settings();self.project=None
        configured=self.settings.data.get("luma_executable","luma")
        bundled_luma=bundled_runtime_executable("luma")
        if bundled_luma and configured=="luma":
            configured=str(bundled_luma)
            os.environ["PATH"]=str(bundled_luma.parent)+os.pathsep+os.environ.get("PATH","")
        self.lsp=LspClient(configured,self)
        bundled_lpm=bundled_runtime_executable("lpm")
        self.lpm_executable=str(bundled_lpm or shutil.which("lpm") or "lpm")
        self.setWindowTitle(f"{APP_NAME} {APP_VERSION}");self.resize(1440,900);self.setMinimumSize(980,650)
        self.tabs=QtWidgets.QTabWidget();self.tabs.setTabsClosable(True);self.tabs.setMovable(True);self.tabs.tabCloseRequested.connect(self.close_tab);self.tabs.currentChanged.connect(self._tab_changed)
        self.explorer=Explorer();self.explorer.openFile.connect(self.open_file)
        self.terminal=Terminal();self.split=QtWidgets.QSplitter();self.split.addWidget(self.explorer);self.split.addWidget(self.tabs);self.split.setStretchFactor(1,1);self.split.setSizes([260,1180])
        self.bottom=QtWidgets.QDockWidget("Terminal",self);self.bottom.setObjectName("terminalDock");self.bottom.setWidget(self.terminal);self.addDockWidget(QtCore.Qt.DockWidgetArea.BottomDockWidgetArea,self.bottom)
        self.setCentralWidget(self.split)
        self._menus();self._connect();self.statusBar().showMessage("Ready")
        self.lsp.message.connect(self.statusBar().showMessage);self.lsp.diagnostics.connect(self._diagnostics)
        self._apply_theme()
        if shutil.which(self.lsp.executable):self.lsp.start()
        else:self.statusBar().showMessage("LUMA not found — configure the executable in Settings")
        self._recent_menu()
    def _menus(self):
        bar=self.menuBar()
        file=bar.addMenu("&File")
        for text,slot,shortcut in [("Open Folder…",self.open_folder,"Ctrl+Shift+O"),("Open File…",self.open_dialog,"Ctrl+O"),("Save",self.save_current,"Ctrl+S"),("Save All",self.save_all,"Ctrl+Shift+S"),("New File",self.new_file,"Ctrl+N"),("New Project…",self.new_project,None),("Quit",self.close,"Ctrl+Q")]:
            a=file.addAction(text);a.triggered.connect(slot)
            if shortcut:a.setShortcut(shortcut)
        run=bar.addMenu("&Run")
        for text,slot,shortcut in [("Run File","run_current","F5"),("Check Project","check_project","Ctrl+Shift+B"),("Format File","format_current","Shift+Alt+F"),("Debug File","debug_current","F6")]:
            a=run.addAction(text);a.triggered.connect(lambda checked=False,s=slot:getattr(self,s)())
            if shortcut:a.setShortcut(shortcut)
        view=bar.addMenu("&View");view.addAction("Toggle Explorer",lambda:self.explorer.setVisible(not self.explorer.isVisible()));view.addAction("Toggle Terminal",lambda:self.bottom.setVisible(not self.bottom.isVisible()))
        settings=bar.addMenu("&Settings");settings.addAction("Preferences…",self.preferences)
        docs=bar.addMenu("&Help");docs.addAction("LUMA Documentation",self.show_docs);docs.addAction("About LUMA Studio",self.about)
        self.toolbar=self.addToolBar("Run");self.toolbar.setMovable(False)
        for text,fn in [("▶ Run",self.run_current),("✓ Check",self.check_project),("Format",self.format_current),("Debug",self.debug_current)]:
            action=self.toolbar.addAction(text);action.triggered.connect(fn)
    def _connect(self):
        self.explorer.setContextMenuPolicy(QtCore.Qt.ContextMenuPolicy.CustomContextMenu);self.explorer.customContextMenuRequested.connect(self.explorer_menu)
        self.lsp.diagnostics.connect(self._diagnostics)
    def _apply_theme(self):
        self.setStyleSheet("""
        QMainWindow,QMenuBar,QMenu,QToolBar,QStatusBar{background:#171c24;color:#d5dbe5}
        QMenuBar::item:selected,QMenu::item:selected{background:#26364b}
        QDockWidget{color:#d5dbe5;font-weight:bold}
        QTreeWidget,QTabWidget::pane{background:#151a22;color:#d5dbe5;border:1px solid #252e3a}
        QTreeWidget::item:selected{background:#263b55}
        QTabBar::tab{background:#1b222d;color:#bdc7d4;padding:9px 14px;border:1px solid #252e3a}
        QTabBar::tab:selected{background:#273343;color:white}
        QPushButton{background:#263b55;color:#e8eef6;padding:6px 12px;border:1px solid #354c68;border-radius:4px}
        QLineEdit{background:#11151c;color:white;border:1px solid #354052;padding:7px}
        """)
        font=QtGui.QFont("JetBrains Mono",int(self.settings.data.get("font_size",13)))
        for i in range(self.tabs.count()):
            w=self.tabs.widget(i)
            if isinstance(w,CodeEditor):w.setFont(font)
    def _recent_menu(self):
        menu=self.menuBar().addMenu("Recent")
        for raw in self.settings.data.get("recent",[]):
            if Path(raw).is_dir():menu.addAction(raw,lambda p=raw:self.open_project(p))
    def _tab_changed(self,index):
        editor=self.tabs.widget(index) if index>=0 else None
        if isinstance(editor,CodeEditor) and editor.path:
            self.lsp.open_document(editor.path,editor.toPlainText(),editor.version)
    def _editor(self):
        return self.tabs.currentWidget()
    def open_folder(self):
        path=QtWidgets.QFileDialog.getExistingDirectory(self,"Open LUMA project")
        if path:self.open_project(path)
    def open_project(self,path):
        p=Path(path).resolve()
        if not p.is_dir():QtWidgets.QMessageBox.warning(self,"Open project","Folder does not exist.");return
        self.project=p;self.explorer.set_root(p);self.terminal.cwd=str(p);self.settings.remember(p)
        if self.lsp.process:self.lsp.stop()
        if shutil.which(self.lsp.executable):self.lsp.start(cwd=p)
        self.statusBar().showMessage(f"Project: {p}")
    def open_dialog(self):
        path,_=QtWidgets.QFileDialog.getOpenFileName(self,"Open file",str(self.project or Path.cwd()),"LUMA and project files (*.luma *.toml *.json *.md);;All files (*)")
        if path:self.open_file(path)
    def open_file(self,path):
        path=str(Path(path).resolve())
        for i in range(self.tabs.count()):
            if self.tabs.widget(i).path==path:self.tabs.setCurrentIndex(i);return
        editor=CodeEditor(self.lsp);editor.setFont(QtGui.QFont("JetBrains Mono",int(self.settings.data.get("font_size",13))))
        try:editor.load_file(path)
        except (OSError,UnicodeError) as exc:QtWidgets.QMessageBox.critical(self,"Open file",str(exc));return
        if path.endswith(".luma"):LumaHighlighter(editor.document())
        elif path.endswith((".toml",".json")):JsonHighlighter(editor.document())
        elif editor.path.endswith((".toml",".json")):JsonHighlighter(editor.document())
        editor.fileSaved.connect(lambda p:self.statusBar().showMessage(f"Saved {p}"))
        index=self.tabs.addTab(editor,Path(path).name);self.tabs.setTabToolTip(index,path);self.tabs.setCurrentIndex(index)
    def new_file(self):
        if not self.project:self.open_folder()
        if not self.project:return
        name,ok=QtWidgets.QInputDialog.getText(self,"New file","File name:")
        if ok and name:
            path=(self.project/name).resolve()
            if self.project not in path.parents:QtWidgets.QMessageBox.warning(self,"New file","Path must stay inside the project.");return
            path.parent.mkdir(parents=True,exist_ok=True);path.touch(exist_ok=True);self.open_file(path)
            self.explorer.set_root(self.project)
    def explorer_menu(self,pos):
        item=self.explorer.itemAt(pos);menu=QtWidgets.QMenu(self)
        create=menu.addAction("New file…");create.triggered.connect(self.new_file)
        if item:
            raw=item.data(0,QtCore.Qt.ItemDataRole.UserRole);path=Path(raw) if raw else None
            if path:
                rename=menu.addAction("Rename…");rename.triggered.connect(lambda:self.rename_path(path))
                delete=menu.addAction("Delete…");delete.triggered.connect(lambda:self.delete_path(path))
        menu.exec(self.explorer.viewport().mapToGlobal(pos))
    def rename_path(self,path):
        name,ok=QtWidgets.QInputDialog.getText(self,"Rename", "New name:",text=path.name)
        if not ok or not name:return
        dest=path.with_name(name)
        try:path.rename(dest)
        except OSError as exc:QtWidgets.QMessageBox.warning(self,"Rename",str(exc))
        if self.project:self.explorer.set_root(self.project)
    def delete_path(self,path):
        if QtWidgets.QMessageBox.question(self,"Delete",f"Delete {path.name}?")!=QtWidgets.QMessageBox.StandardButton.Yes:return
        try:
            if path.is_dir():shutil.rmtree(path)
            else:path.unlink()
        except OSError as exc:QtWidgets.QMessageBox.warning(self,"Delete",str(exc))
        if self.project:self.explorer.set_root(self.project)
    def save_current(self):
        e=self._editor()
        if isinstance(e,CodeEditor) and e.save():
            self.lsp.change_document(e.path,e.toPlainText(),e.version+1)
            self.statusBar().showMessage("Saved")
    def save_all(self):
        for i in range(self.tabs.count()):
            e=self.tabs.widget(i)
            if isinstance(e,CodeEditor):
                e.save()
                if e.path:self.lsp.change_document(e.path,e.toPlainText(),e.version+1)
    def close_tab(self,index):
        w=self.tabs.widget(index)
        if isinstance(w,CodeEditor):
            if w.dirty and QtWidgets.QMessageBox.question(self,"Unsaved changes",f"Save {Path(w.path).name} before closing?")==QtWidgets.QMessageBox.StandardButton.Yes:w.save()
            if w.path:self.lsp.close_document(w.path)
        self.tabs.removeTab(index);w.deleteLater()
    def _ensure_file(self):
        e=self._editor()
        if not isinstance(e,CodeEditor) or not e.path:
            QtWidgets.QMessageBox.information(self,"LUMA","Open a .luma file first.");return None
        e.save();return e
    def run_current(self):
        e=self._ensure_file()
        if not e:return
        self.bottom.show();self.terminal.command.setText(f'{shlex.quote(self.lsp.executable)} run {shlex.quote(e.path)}');self.terminal.execute()
    def check_project(self):
        if not self.project:QtWidgets.QMessageBox.information(self,"LUMA","Open a project first.");return
        self.bottom.show();self.terminal.command.setText(f'{shlex.quote(self.lsp.executable)} lint .');self.terminal.execute()
    def debug_current(self):
        e=self._ensure_file()
        if not e:return
        self.bottom.show();self.terminal.command.setText(f'{shlex.quote(self.lsp.executable)} debug {shlex.quote(e.path)}');self.terminal.execute()
    def format_current(self):
        e=self._ensure_file()
        if not e:return
        try:
            from .tooling import format_source
            cursor=e.textCursor();pos=cursor.position();formatted=format_source(e.toPlainText())
            e._loading=True;e.setPlainText(formatted);e._loading=False
            cursor=e.textCursor();cursor.setPosition(min(pos,len(formatted)));e.setTextCursor(cursor);e.save()
            if e.path:self.lsp.change_document(e.path,formatted,e.version+1)
        except Exception as exc:QtWidgets.QMessageBox.warning(self,"Format",str(exc))
    def _diagnostics(self,uri,items):
        for i in range(self.tabs.count()):
            e=self.tabs.widget(i)
            if isinstance(e,CodeEditor) and e.path and Path(e.path).resolve().as_uri()==uri:
                e.setToolTip("\n".join(f"{d.get('severity')}: {d.get('message')}" for d in items))
                if items:self.statusBar().showMessage(f"{len(items)} LUMA diagnostic(s) in {Path(e.path).name}")
    def new_project(self):
        options=["Empty project","Console application","Desktop application","LUMA UI application","Game project","Library/package"]
        choice,ok=QtWidgets.QInputDialog.getItem(self,"New LUMA project","Template:",options,0,False)
        if not ok:return
        parent=QtWidgets.QFileDialog.getExistingDirectory(self,"Project location")
        if not parent:return
        name,ok=QtWidgets.QInputDialog.getText(self,"New project","Project name:",text="my-luma-project")
        if not ok or not name:return
        root=Path(parent)/name
        try:
            if choice=="Desktop application":subprocess.run([self.lsp.executable,"app","init",str(root)],check=True)
            elif choice=="LUMA UI application":subprocess.run([self.lsp.executable,"app","init",str(root)],check=True)
            elif choice=="Game project":subprocess.run([self.lsp.executable,"game","init",str(root)],check=True)
            elif choice=="Library/package":subprocess.run([self.lpm_executable,"init",str(root)],check=True)
            else:
                root.mkdir(parents=True,exist_ok=False);(root/"src").mkdir()
                (root/"luma.toml").write_text(f'[project]\nname="{name}"\nversion="1.0.0"\nentry-point="src/main.luma"\n',encoding="utf-8")
                (root/"src/main.luma").write_text('say "Hello from LUMA"\n',encoding="utf-8")
            self.open_project(root);self.open_file(root/"src/main.luma")
        except (OSError,subprocess.CalledProcessError) as exc:QtWidgets.QMessageBox.critical(self,"Project creation",str(exc))
    def preferences(self):
        old=self.settings.data.get("luma_executable","luma")
        value,ok=QtWidgets.QInputDialog.getText(self,"Preferences","LUMA executable:",text=old)
        if ok and value:
            self.settings.data["luma_executable"]=value;self.lsp.executable=value;self.settings.save()
            QtWidgets.QMessageBox.information(self,"Preferences","Executable saved. Restart LUMA Studio to reconnect the language server.")
    def show_docs(self):
        resources=bundled_resources_dir()
        docs=(resources/"docs") if resources and (resources/"docs").is_dir() else Path(__file__).resolve().parents[2]/"docs"
        if not docs.is_dir():QtWidgets.QMessageBox.information(self,"Documentation","Repository documentation folder was not found.");return
        files=list(docs.rglob("*.md"));dialog=QtWidgets.QDialog(self);dialog.setWindowTitle("LUMA Documentation");dialog.resize(900,650);layout=QtWidgets.QHBoxLayout(dialog)
        listing=QtWidgets.QListWidget();viewer=QtWidgets.QTextBrowser();layout.addWidget(listing,1);layout.addWidget(viewer,3)
        for p in sorted(files):listing.addItem(str(p.relative_to(docs)))
        def show(item):
            p=docs/item.text()
            try:viewer.setMarkdown(p.read_text(encoding="utf-8"))
            except OSError as exc:viewer.setPlainText(str(exc))
        listing.currentItemChanged.connect(lambda item,old:show(item) if item else None)
        if listing.count():listing.setCurrentRow(0)
        dialog.exec()
    def about(self):QtWidgets.QMessageBox.about(self,"About LUMA Studio",f"LUMA Studio {APP_VERSION}\nThe official desktop environment for LUMA.")
    def closeEvent(self,event):
        dirty=[self.tabs.widget(i) for i in range(self.tabs.count()) if isinstance(self.tabs.widget(i),CodeEditor) and self.tabs.widget(i).dirty]
        if dirty and QtWidgets.QMessageBox.question(self,"Unsaved files","Close Studio and discard unsaved changes?")==QtWidgets.QMessageBox.StandardButton.No:event.ignore();return
        self.save_all();self.settings.save();self.lsp.stop();event.accept()

def main(argv=None):
    args=list(sys.argv[1:] if argv is None else argv)
    smoke_test="--smoke-test" in args
    qt_args=[sys.argv[0],*(arg for arg in args if arg!="--smoke-test")]
    app=QtWidgets.QApplication(qt_args);app.setApplicationName(APP_NAME);app.setApplicationVersion(APP_VERSION)
    window=StudioWindow();window.show()
    if smoke_test:
        executable=Path(window.lsp.executable)
        if not executable.is_file():
            window.close()
            raise RuntimeError(f"Bundled LUMA executable was not found: {executable}")
        subprocess.run([str(executable),"version"],check=True,capture_output=True,text=True)
        subprocess.run([str(executable),"setup","--check"],check=True,capture_output=True,text=True)
        QtCore.QTimer.singleShot(150,app.quit)
    result=app.exec()
    if smoke_test:window.close()
    return result
