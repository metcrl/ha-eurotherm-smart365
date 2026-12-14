# Eurotherm-red tile, white lowercase "e" whose crossbar is a wave:
# the "e" recalls the eurotherm wordmark, the wave recalls heat / air (climate).
# Usage: python tools/make_icon.py [output dir]   (needs Pillow; default: the integration's brand/)
import math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageChops

RED = (195, 37, 39, 255)   # #c32527, the red of the eurotherm wordmark
WHITE = (255, 255, 255, 255)
S = 8                      # supersampling factor over 512
U = 512 * S

def p(v):
    return round(v * S)

img = Image.new("RGBA", (U, U), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle((0, 0, U - 1, U - 1), radius=p(112), fill=RED)

cx, cy, r, w = 256, 256, 138, 58   # bowl centre, centre-line radius, stroke width
gap = 42                            # where the lower terminal of the "e" ends, degrees below 3 o'clock
amp = 30                            # wave height (peak, before the end taper)

o = r + w / 2
glyph = Image.new("L", (U, U), 0)
g = ImageDraw.Draw(glyph)
# bowl, ends cut radially (flat, like the wordmark) - PIL draws the width inward from the bbox
g.arc((p(cx - o), p(cy - o), p(cx + o), p(cy + o)), gap, 360, fill=255, width=p(w))
# under the crossbar's right end the ring is cut level with the crossbar's lower edge, not radially
under = Image.new("L", (U, U), 0)
ImageDraw.Draw(under).arc((p(cx - o), p(cy - o), p(cx + o), p(cy + o)), 0, gap, fill=255, width=p(w))
above = Image.new("L", (U, U), 0)
ImageDraw.Draw(above).rectangle((0, 0, U, p(cy + w / 2)), fill=255)
glyph.paste(255, mask=ImageChops.multiply(under, above))

# wave crossbar: one full sine period, round-joined by stamping discs along the path
n = 600
for i in range(n + 1):
    t = i / n
    x = cx - o + 2 * o * t
    y = cy - amp * math.sin(2 * math.pi * t) * math.sin(math.pi * t)  # tapered: meets the bowl level
    g.ellipse((p(x - w / 2), p(y - w / 2), p(x + w / 2), p(y + w / 2)), fill=255)

# keep the crossbar inside the bowl's outer circle
disk = Image.new("L", (U, U), 0)
ImageDraw.Draw(disk).ellipse((p(cx - o), p(cy - o), p(cx + o), p(cy + o)), fill=255)
img.paste(WHITE, mask=ImageChops.multiply(glyph, disk))

out = Path(sys.argv[1]) if len(sys.argv) > 1 else (
    Path(__file__).resolve().parent.parent / "custom_components" / "eurotherm_smart365" / "brand")
img.resize((512, 512), Image.LANCZOS).save(out / "icon@2x.png", optimize=True)
img.resize((256, 256), Image.LANCZOS).save(out / "icon.png", optimize=True)
