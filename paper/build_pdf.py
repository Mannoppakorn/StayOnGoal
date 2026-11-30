"""paper/paper_en.html -> paper/StayOnGoal_paper.pdf (Chromium print, US Letter). python paper/build_pdf.py [--png]"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
src = HERE / (sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "paper_en.html")
out = src.with_name("StayOnGoal_paper.pdf" if src.name == "paper_en.html" else src.stem + ".pdf")
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page()
    pg.goto(src.as_uri())
    pg.wait_for_load_state("networkidle")
    pg.pdf(path=str(out), format="Letter", print_background=True, prefer_css_page_size=True)
    b.close()
print("wrote", out)
