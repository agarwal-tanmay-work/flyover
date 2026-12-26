"""PowerPoint file -> PDF (fonts inside) and one picture per slide, by PowerPoint itself. Leaves a PowerPoint that was already open alone."""
import sys, os, win32com.client, pythoncom
src, pdf, shots = [os.path.abspath(a) for a in sys.argv[1:4]]
app = win32com.client.DispatchEx("PowerPoint.Application")
before = app.Presentations.Count
deck = app.Presentations.Open(src, ReadOnly=True, Untitled=False, WithWindow=False)
try:
    deck.SaveAs(pdf, 32)
    os.makedirs(shots, exist_ok=True)
    for i, slide in enumerate(deck.Slides, 1):
        slide.Export(os.path.join(shots, f"{i:02d}.png"), "PNG", 1600, 900)
    print(deck.Slides.Count, "slides")
finally:
    deck.Close()
    if before == 0 and app.Presentations.Count == 0:
        app.Quit()
