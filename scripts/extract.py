"""Extract the embedded 0.1 footprints with KiCad 10's bundled interpreter."""

from pathlib import Path

import wx

app = wx.App(False)
import pcbnew

original = Path("project/design/rv3032_xiao.kicad_pcb").resolve()
board = pcbnew.LoadBoard(str(original))
library = Path("build/RTC_XIAO.pretty").resolve()
library.mkdir(parents=True, exist_ok=False)
io = pcbnew.PCB_IO_KICAD_SEXPR()
seen = set()
for footprint in board.GetFootprints():
    name = str(footprint.GetFPID().GetLibItemName())
    if name not in seen:
        seen.add(name)
        footprint.SetReference("REF**")
        footprint.SetValue(name)
        io.FootprintSave(str(library), footprint)
print(f"{len(seen)} distinct footprints in {library.name}")
