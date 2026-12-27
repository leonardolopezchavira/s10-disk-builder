"""Draws the desktop app icon (desktop/build/icon.png, 1024 x 1024). Needs cairocffi and the Michroma font."""
import math, sys, cairocffi as cairo

S = 1024
out = sys.argv[1] if len(sys.argv) > 1 else "desktop/build/icon.png"
sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S)
g = cairo.Context(sf)
hexc = lambda h, a=1: (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)

# macOS icon grid: 824 px body, 100 px margin, corner radius about 185 px
x0, y0, w, r = 100, 100, 824, 185
def body():
    g.new_path(); g.move_to(x0 + r, y0)
    for cx, cy, a in [(x0 + w - r, y0 + r, -90), (x0 + w - r, y0 + w - r, 0), (x0 + r, y0 + w - r, 90), (x0 + r, y0 + r, 180)]:
        g.arc(cx, cy, r, math.radians(a), math.radians(a + 90))
    g.close_path()

# soft shadow
for i in range(14, 0, -1):
    g.save(); g.translate(0, 10 + i); body(); g.set_source_rgba(0, 0, 0, 0.018); g.fill(); g.restore()

body(); g.save(); g.clip()
bg = cairo.LinearGradient(0, y0, 0, y0 + w)
bg.add_color_stop_rgba(0, *hexc("3B0855")); bg.add_color_stop_rgba(0.62, *hexc("852467")); bg.add_color_stop_rgba(1, *hexc("3B0855"))
g.set_source(bg); g.paint()

# sun
cx, cy, R = S / 2, 540, 230
sun = cairo.LinearGradient(0, cy - R, 0, cy)
sun.add_color_stop_rgba(0, *hexc("FD8083")); sun.add_color_stop_rgba(1, *hexc("EE227D"))
g.save(); g.rectangle(0, 0, S, cy); g.clip(); g.arc(cx, cy, R, 0, 2 * math.pi); g.set_source(sun); g.fill(); g.restore()
g.set_source_rgba(*hexc("3B0855"))
for k, (yy, hh) in enumerate([(470, 10), (500, 14), (530, 18)]):
    g.rectangle(0, yy - hh / 2, S, hh); g.fill()

# horizon grid
hz = cy
g.rectangle(0, hz, S, S - hz); g.set_source_rgba(*hexc("1c0630")); g.fill()
g.set_line_width(4); g.set_source_rgba(*hexc("30C0B7", 0.55))
for i in range(-10, 11):
    g.move_to(cx + i * 22, hz); g.line_to(cx + i * 150, S); g.stroke()
yy = hz + 6; step = 16
while yy < S:
    g.move_to(0, yy); g.line_to(S, yy); g.stroke(); yy += step; step *= 1.45

# shade the lower part so the title reads clearly
sh = cairo.LinearGradient(0, 600, 0, S); sh.add_color_stop_rgba(0, 0.07, 0.01, 0.13, 0); sh.add_color_stop_rgba(0.35, 0.07, 0.01, 0.13, 0.75); sh.add_color_stop_rgba(1, 0.07, 0.01, 0.13, 0.85)
g.rectangle(0, 600, S, S - 600); g.set_source(sh); g.fill()

# zone bar A-D
cols = ["EE227D", "30C0B7", "FD8083", "498099"]
bw, by, bh = 150, 220, 34
bx = cx - 2 * bw - 15
for i, c in enumerate(cols):
    g.rectangle(bx + i * (bw + 10), by, bw, bh); g.set_source_rgba(*hexc(c)); g.fill()
g.restore()

# title
g.select_font_face("Michroma", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
g.set_font_size(196)
t = "S-10"; e = g.text_extents(t)
tx, ty = cx - e[4] / 2, 760
g.move_to(tx + 6, ty + 8); g.text_path(t); g.set_source_rgba(0, 0, 0, 0.45); g.fill()
g.move_to(tx, ty); g.text_path(t); g.set_source_rgba(1, 1, 1, 1); g.fill()
g.set_font_size(52); t2 = "DISK BUILDER"; e2 = g.text_extents(t2)
g.move_to(cx - e2[4] / 2, 850); g.set_source_rgba(*hexc("30C0B7")); g.show_text(t2)

sf.write_to_png(out); print("wrote", out)
