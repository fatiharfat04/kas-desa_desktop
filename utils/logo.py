"""Sumber logo lokal, validasi berkas dan komposisi untuk layar dan cetak."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field, replace
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree

from defusedxml.ElementTree import fromstring
from PIL import Image, ImageChops, ImageDraw, ImageOps

from core.exceptions import ValidationError
from theme import COLORS, load_emblem_pil
from utils.paths import get_assets_dir

MAX_BYTES = 2 * 1024 * 1024
FORMATS = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP", ".svg": "SVG"}
SAMPLES = {"default": "Lambang Bawaan", "padi": "Perisai Padi & Kapas",
           "pendopo": "Emblem Pendopo Desa"}
FRAMES = {"rounded": "Kotak Membulat", "circle": "Lingkaran", "none": "Tanpa Bingkai"}
BACKGROUNDS = {"green": "Hijau Desa", "white": "Putih Bersih", "clear": "Transparan"}


@dataclass(frozen=True)
class Logo:
    source: str = "default"
    frame: str = "rounded"
    background: str = "green"
    scale: int = 100
    sidebar: bool = True
    report: bool = True
    data: bytes | None = field(default=None, repr=False)

    def reset(self) -> Logo:
        return Logo(sidebar=self.sidebar, report=self.report)

    def image(self) -> Image.Image:
        """Periksa lagi seluruh konfigurasi, termasuk saat dibaca dari cadangan."""
        if not (isinstance(self.source, str) and isinstance(self.frame, str)
                and self.frame in FRAMES and isinstance(self.background, str)
                and self.background in BACKGROUNDS and type(self.scale) is int
                and 50 <= self.scale <= 150 and self.scale % 5 == 0
                and type(self.sidebar) is bool and type(self.report) is bool):
            raise ValidationError("Pengaturan logo tidak valid.")
        if self.source in SAMPLES and self.data is None:
            return sample(self.source)
        if self.source not in FORMATS or not isinstance(self.data, bytes):
            raise ValidationError("Sumber logo tidak valid.")
        return decode(self.data, FORMATS[self.source])


def choose_file(draft: Logo, path: str | Path) -> tuple[Logo, Image.Image]:
    path = Path(path)
    if path.suffix.lower() not in FORMATS:
        raise ValidationError("Pilih berkas PNG, JPG, JPEG, SVG, atau WEBP.")
    try:
        with path.open("rb") as file:
            data = file.read(MAX_BYTES + 1)
    except OSError as exc:
        raise ValidationError("Berkas tidak dapat dibuka. Periksa lokasi dan izin baca.") from exc
    logo = replace(draft, source=path.suffix.lower(), data=data)
    return logo, logo.image()


def decode(data: bytes, fmt: str) -> Image.Image:
    if len(data) > MAX_BYTES:
        raise ValidationError("Ukuran berkas melebihi 2 MB.")
    try:
        if fmt == "SVG":
            data = _svg_png(data)
            fmt = "PNG"
        with Image.open(BytesIO(data), formats=[fmt]) as image:
            if max(image.size) > 8192 or image.width * image.height > 16_000_000:
                raise ValidationError("Dimensi gambar melebihi 8192 piksel atau 16 megapiksel.")
            image.verify()
        with Image.open(BytesIO(data), formats=[fmt]) as image:
            return ImageOps.exif_transpose(image).convert("RGBA")
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError("Berkas tidak dapat dibaca sebagai gambar. Periksa formatnya.") from exc


def _svg_png(data: bytes) -> bytes:
    """Kirim hanya SVG statis yang diserialisasi ulang ke perender lokal."""
    try:
        from resvg_py import svg_to_bytes
    except ImportError as exc:
        raise ValidationError("Perender SVG tidak tersedia. Gunakan PNG atau pasang resvg-py.") from exc

    root = fromstring(data, forbid_dtd=True, forbid_entities=True, forbid_external=True)
    if root.tag not in ("svg", "{http://www.w3.org/2000/svg}svg"):
        raise ValidationError("Berkas bukan gambar SVG.")
    if root.tag == "svg":
        root.set("xmlns", "http://www.w3.org/2000/svg")
    unsafe = "SVG berisi konten aktif atau sumber eksternal. Gunakan SVG statis."
    has_text = False
    for index, node in enumerate(root.iter()):
        if index > 10000:
            raise ValidationError("SVG terlalu kompleks. Gunakan PNG.")
        tag = node.tag.split("}")[-1].lower()
        if tag == "text":
            has_text = True
        if tag in ("script", "foreignobject", "image", "feimage", "set", "iframe",
                   "audio", "video", "object", "embed") or tag.startswith("animate"):
            raise ValidationError(unsafe)
        for key, value in node.attrib.items():
            name = key.split("}")[-1].lower()
            if (name.startswith("on") or name in ("base", "src")
                    or (name == "href" and not value.strip().startswith("#"))):
                raise ValidationError(unsafe)
        for text in [*node.attrib.values(), node.text if tag == "style" else ""]:
            if text and re.search(r"@import|javascript:|\\|/\*|url\s*\(\s*(?![#\s])", text, re.I):
                raise ValidationError(unsafe)

    # Tetapkan viewport sebelum rasterisasi, termasuk SVG dengan viewBox saja.
    box = root.get("viewBox")
    if box:
        _, _, width, height = map(float, re.split(r"[,\s]+", box.strip()))
    else:
        width, height = (float(root.get(k, "300").removesuffix("px")) for k in ("width", "height"))
        root.set("viewBox", f"0 0 {width} {height}")
    if not all(math.isfinite(n) and 0 < n <= 1e7 for n in (width, height)):
        raise ValidationError("Dimensi SVG tidak valid.")
    w, h = (max(1, round(1024 * length / max(width, height))) for length in (width, height))
    root.set("width", str(w))
    root.set("height", str(h))
    return svg_to_bytes(svg_string=ElementTree.tostring(root, encoding="unicode"),
                        width=w, height=h, skip_system_fonts=not has_text)


@lru_cache(maxsize=3)
def sample(name: str) -> Image.Image:
    if name == "default":
        return load_emblem_pil()
    path = get_assets_dir() / f"{name}.svg"
    return decode(path.read_bytes(), "SVG")


def render_logo(source: Image.Image, logo: Logo, size_px: int) -> Image.Image:
    """Komposisi RGBA dari sumber, dengan batas bingkai yang dihaluskan."""
    size = size_px * 3
    mask = Image.new("L", (size, size))
    draw = ImageDraw.Draw(mask)
    box = (0, 0, size - 1, size - 1)
    if logo.frame == "circle":
        draw.ellipse(box, fill=255)
        safe = .70
    else:
        draw.rounded_rectangle(box, radius=size // 5 if logo.frame == "rounded" else 0, fill=255)
        safe = .86 if logo.frame == "rounded" else 1
    bg = {"green": COLORS["primary"], "white": COLORS["white"], "clear": (0, 0, 0, 0)}
    result = Image.new("RGBA", mask.size, bg[logo.background])
    ratio = size * safe * logo.scale / (100 * max(source.size))
    fitted = source.resize(tuple(max(1, round(n * ratio)) for n in source.size),
                           Image.Resampling.LANCZOS)
    result.alpha_composite(fitted, ((size - fitted.width) // 2, (size - fitted.height) // 2))
    result.putalpha(ImageChops.multiply(result.getchannel("A"), mask))
    return result.resize((size_px, size_px), Image.Resampling.LANCZOS)
