"""Run a local edit(board, pcbnew) function on a disposable design copy."""

import runpy
import shutil
import sys
from pathlib import Path

import wx

app = wx.App(False)
import pcbnew

target = Path("build/candidate")
if target.exists():
    raise SystemExit("Move the previous build/candidate before creating another.")
edit = runpy.run_path(sys.argv[1])["edit"] if sys.argv[1] else None
shutil.copytree(
    "design", target, ignore=shutil.ignore_patterns("*.lck", "*.kicad_prl", "*-backups")
)
path = str((target / "rv3032_xiao.kicad_pcb").resolve())
board = pcbnew.LoadBoard(path)
if edit:
    edit(board, pcbnew)
    if not pcbnew.SaveBoard(path, board, aSkipSettings=True):
        raise SystemExit("KiCad could not write the candidate")
print("Review build/candidate and run make check DESIGN=build/candidate")
