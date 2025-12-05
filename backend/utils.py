# backend/utils.py
import os
from PIL import Image, ImageFile, ExifTags

ImageFile.LOAD_TRUNCATED_IMAGES = True

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PHOTOS_DIR = os.path.join(BASE_DIR, "photos")
CLEAN_DIR  = os.path.join(BASE_DIR, "photos_clean")
ENC_DIR    = os.path.join(BASE_DIR, "encodings")
ATT_DIR    = os.path.join(BASE_DIR, "attendance")

# Ensure directories exist
for d in (PHOTOS_DIR, CLEAN_DIR, ENC_DIR, ATT_DIR):
    os.makedirs(d, exist_ok=True)

def _apply_exif_orientation(im: Image.Image) -> Image.Image:
    """
    Apply EXIF orientation to PIL image if present.
    """
    try:
        exif = im._getexif()
        if exif:
            orient = exif.get(274)  # 274 -> Orientation
            if orient == 3:
                im = im.rotate(180, expand=True)
            elif orient == 6:
                im = im.rotate(270, expand=True)
            elif orient == 8:
                im = im.rotate(90, expand=True)
    except Exception:
        pass
    return im

def normalize_image(in_path: str, out_path: str, size=None, quality: int = 95) -> None:
    """
    Convert any image to baseline 8-bit RGB JPEG (non-progressive),
    apply EXIF orientation, optionally resize. Save to out_path.
    """
    with Image.open(in_path) as im:
        im = _apply_exif_orientation(im)
        rgb = im.convert("RGB")  # Force 8-bit RGB
        if size:
            rgb = rgb.resize(size, Image.LANCZOS)
        # subsampling=0 forces baseline 4:4:4 JPEG
        rgb.save(out_path, format="JPEG", quality=quality, subsampling=0)
