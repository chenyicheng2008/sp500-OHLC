"""PowerPoint and PDF of the deck: one full-slide picture per slide (the local 1920x1080 renders),
speaker notes from each slide's <aside>. Usage: make_pptx.py <out.pptx> [<out.pdf>]"""
import json, sys
from pathlib import Path
from pptx import Presentation
from pptx.util import Emu
from PIL import Image
R = Path(__file__).parent / "render"
pngs = sorted(p for p in R.glob("[0-9][0-9]_*.png"))
notes = json.loads((R / "notes.json").read_text(encoding="utf-8"))
prs = Presentation(); prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
for p in pngs:
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.shapes.add_picture(str(p), 0, 0, prs.slide_width, prs.slide_height)
    n = notes.get(p.stem.split("_", 1)[1], "")
    if n: s.notes_slide.notes_text_frame.text = n
out = Path(sys.argv[1]); prs.save(out); print(f"wrote {out} ({len(pngs)} slides, {out.stat().st_size:,} bytes)")
if len(sys.argv) > 2:
    ims = [Image.open(p).convert("RGB") for p in pngs]
    ims[0].save(sys.argv[2], save_all=True, append_images=ims[1:], resolution=144); print("wrote", sys.argv[2], len(ims), "pages")
