"""Procedural texture generator using Pillow (PIL).

Creates metallic ship hull panels, cratered asteroid rock, and a deep-space
nebula skybox inside assets/ automatically if they do not exist yet.
"""
from pathlib import Path
import random
from PIL import Image, ImageDraw, ImageFilter

ASSETS_DIR = Path(__file__).parent / 'assets'


def _generate_ship_hull(path):
    size = 256
    rng = random.Random(42)
    img = Image.new('RGB', (size, size), (120, 140, 165))
    draw = ImageDraw.Draw(img)

    # Brushed metal horizontal streaks
    for y in range(size):
        streak = rng.randint(-12, 12)
        base = (max(0, min(255, 130 + streak)), max(0, min(255, 152 + streak)), max(0, min(255, 178 + streak)))
        draw.line([(0, y), (size, y)], fill=base)

    # Armor panel tiles with subtle brightness variation and recessed dark seams
    grid = 64
    for gx in range(0, size, grid):
        for gy in range(0, size, grid):
            shade = rng.randint(-16, 18)
            rect = (gx + 2, gy + 2, gx + grid - 3, gy + grid - 3)
            draw.rectangle(rect, fill=(138 + shade, 160 + shade, 188 + shade))
            draw.rectangle((gx, gy, gx + grid - 1, gy + grid - 1), outline=(45, 58, 76), width=2)
            # Corner rivets
            for rx, ry in ((gx + 7, gy + 7), (gx + grid - 8, gy + 7), (gx + 7, gy + grid - 8), (gx + grid - 8, gy + grid - 8)):
                draw.ellipse((rx - 2, ry - 2, rx + 2, ry + 2), fill=(72, 86, 108))

    # Glowing cyan tech trim stripes
    draw.rectangle((0, 118, size, 125), fill=(70, 225, 255))
    draw.rectangle((0, 126, size, 128), fill=(35, 95, 125))
    img = img.filter(ImageFilter.SMOOTH)
    img.save(path)


def _generate_asteroid_rock(path):
    size = 256
    rng = random.Random(7)
    img = Image.new('RGB', (size, size), (128, 122, 116))
    pixels = img.load()

    # Grainy rocky mineral base
    for y in range(size):
        for x in range(size):
            n = rng.randint(-28, 28)
            pixels[x, y] = (
                max(0, min(255, 134 + n)),
                max(0, min(255, 128 + n)),
                max(0, min(255, 120 + n)),
            )

    # Broad blurry rocky blotches for natural depth
    blotch = img.filter(ImageFilter.GaussianBlur(radius=6))
    img = Image.blend(blotch, img, 0.35)
    draw = ImageDraw.Draw(img)

    # Layered impact craters with soft dusty bowls and sunlit rims
    for _ in range(32):
        cx = rng.randint(12, size - 12)
        cy = rng.randint(12, size - 12)
        r = rng.randint(5, 22)
        draw.ellipse((cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2), fill=(158, 152, 144))
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(96, 91, 86))
        inner = max(2, int(r * 0.72))
        draw.ellipse((cx - inner + 2, cy - inner + 2, cx + inner + 2, cy + inner + 2), fill=(112, 106, 100))

    img = img.filter(ImageFilter.GaussianBlur(radius=1.6))
    img.save(path)


def _generate_nebula_sky(path):
    w, h = 2048, 1024
    rng = random.Random(99)
    base = Image.new('RGB', (w, h), (4, 6, 16))

    # Soft translucent nebula clouds drawn on a separate layer and blurred
    clouds = Image.new('RGB', (w, h), (0, 0, 0))
    cdraw = ImageDraw.Draw(clouds)
    palette = [
        (56, 22, 112),    # deep violet
        (18, 78, 118),    # cosmic teal
        (115, 26, 86),    # soft magenta
        (22, 44, 110),    # sapphire blue
        (78, 40, 132),    # lavender glow
    ]
    for _ in range(32):
        cx = rng.randint(0, w)
        cy = rng.randint(0, h)
        rx = rng.randint(140, 420)
        ry = rng.randint(90, 260)
        col = rng.choice(palette)
        cdraw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=col)

    clouds = clouds.filter(ImageFilter.GaussianBlur(radius=80))
    img = Image.blend(base, clouds, 0.80)
    draw = ImageDraw.Draw(img)

    # Crisp fine-resolution stars (no blocky crosses!)
    star_colors = [(255, 255, 255), (210, 230, 255), (255, 242, 210), (190, 220, 255)]
    for _ in range(1400):
        x = rng.randint(0, w - 1)
        y = rng.randint(0, h - 1)
        c = rng.choice(star_colors)
        brightness = rng.uniform(0.45, 1.0)
        col = tuple(int(ch * brightness) for ch in c)
        draw.point((x, y), fill=col)

    img.save(path)


def ensure_textures():
    """Generate procedural textures if missing and return their relative paths."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    ship_path = ASSETS_DIR / 'ship_hull.png'
    rock_path = ASSETS_DIR / 'asteroid_rock.png'
    sky_path = ASSETS_DIR / 'nebula_sky.png'

    if not ship_path.exists():
        _generate_ship_hull(ship_path)
    if not rock_path.exists():
        _generate_asteroid_rock(rock_path)
    if not sky_path.exists():
        _generate_nebula_sky(sky_path)

    return {
        'ship': 'assets/ship_hull.png',
        'rock': 'assets/asteroid_rock.png',
        'sky': 'assets/nebula_sky.png',
    }
