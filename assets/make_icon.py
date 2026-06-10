"""Genera el logo/ícono de la app (PNG + ICO + ICNS-friendly PNGs).

Diseño: cuadrado redondeado con degradado azul (color de la app) y un gráfico
de barras blanco ascendente con un check, aludiendo al análisis de encuestas.
Render con supersampling para bordes suaves.

Uso:  python3 assets/make_icon.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent

ACCENT_TOP = (47, 109, 246)     # #2f6df6
ACCENT_BOTTOM = (24, 73, 184)   # #1849b8
WHITE = (255, 255, 255)


def _vertical_gradient(size: int, top: tuple, bottom: tuple) -> Image.Image:
    grad = Image.new("RGB", (1, size))
    for y in range(size):
        t = y / max(1, size - 1)
        grad.putpixel(
            (0, y),
            tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3)),
        )
    return grad.resize((size, size))


def _rounded_mask(size: int, radius: int) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return mask


def render(size: int = 1024) -> Image.Image:
    """Dibuja el ícono a alta resolución."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bg = _vertical_gradient(size, ACCENT_TOP, ACCENT_BOTTOM).convert("RGBA")
    mask = _rounded_mask(size, radius=int(size * 0.22))
    img.paste(bg, (0, 0), mask)

    draw = ImageDraw.Draw(img)

    # Barras ascendentes (gráfico de análisis).
    margin = size * 0.20
    base_y = size * 0.74
    bar_w = size * 0.13
    gap = size * 0.065
    heights = [0.16, 0.28, 0.40, 0.52]
    x = margin
    for h in heights:
        top_y = base_y - size * h
        draw.rounded_rectangle(
            [x, top_y, x + bar_w, base_y],
            radius=int(bar_w * 0.28),
            fill=WHITE,
        )
        x += bar_w + gap

    # Línea base sutil.
    draw.rounded_rectangle(
        [margin, base_y, size - margin, base_y + size * 0.022],
        radius=int(size * 0.011),
        fill=(255, 255, 255, 180),
    )

    # Check en círculo, arriba a la derecha.
    cx, cy, r = size * 0.72, size * 0.30, size * 0.135
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE)
    draw.line(
        [
            (cx - r * 0.45, cy + r * 0.02),
            (cx - r * 0.08, cy + r * 0.40),
            (cx + r * 0.52, cy - r * 0.42),
        ],
        fill=ACCENT_TOP,
        width=int(size * 0.030),
        joint="curve",
    )
    return img


def main() -> None:
    master = render(1024)
    # PNG grande (para README / .icns en mac).
    master.resize((512, 512), Image.LANCZOS).save(HERE / "logo.png")
    master.resize((256, 256), Image.LANCZOS).save(HERE / "logo_256.png")

    # ICO multi-tamaño para Windows / PyInstaller.
    ico_sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    master.save(HERE / "app.ico", sizes=ico_sizes)
    print("Ícono generado:", HERE / "app.ico", "y", HERE / "logo.png")


if __name__ == "__main__":
    main()
