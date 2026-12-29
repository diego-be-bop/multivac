"""Avvio dell'app: `pythonw gold_app.pyw`, o il collegamento sul desktop."""
from pathlib import Path

import webview

from gold import config as C

from . import windows
from .archive import Archive
from .bridge import Api

HERE = Path(__file__).resolve().parent
DATA = C.ROOT / "data"


def build(api):
    width, height, x, y = windows.fit(1360, 860)
    return webview.create_window(
        windows.TITLE, str(HERE / "web" / "index.html"), js_api=api, width=width, height=height, x=x, y=y,
        min_size=(420, 600), background_color="#070606", text_select=True, zoomable=True)


def main():
    if windows.already_open():
        return
    windows.kill_children_on_exit()
    api = Api(Archive(DATA / "archive.db"))
    window = build(api)
    window.events.before_show += lambda: windows.dark_title_bar(window)
    window.events.closed += api._close
    webview.start(api._start, window, http_server=True, icon=str(HERE / "gold.ico"))
