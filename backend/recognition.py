# backend/recognition.py
import os
import numpy as np
from PIL import Image, ImageOps
import face_recognition
import logging
from typing import List, Tuple

from utils import PHOTOS_DIR, CLEAN_DIR, ENC_DIR

logger = logging.getLogger("recognition")

ALLOWED_EXT = (".jpg", ".jpeg", ".png")
RESIZE_MAX = 800
FRAME_SCALE = 0.25  # scale for recognition speed
DEFAULT_THRESHOLD = 0.5
ENC_FILE = os.path.join(ENC_DIR, "encodings.npz")

def allowed_file(fname: str) -> bool:
    return fname.lower().endswith(ALLOWED_EXT)

def clean_image(in_path: str, out_path: str, max_size: int = RESIZE_MAX) -> str:
    img = Image.open(in_path)
    img = ImageOps.exif_transpose(img)
    img = img.convert("RGB")
    if max(img.size) > max_size:
        img.thumbnail((max_size, max_size))
    if not out_path.lower().endswith(".jpg"):
        out_path = os.path.splitext(out_path)[0] + ".jpg"
    img.save(out_path, "JPEG", quality=95)
    return out_path

def clean_all_photos(src_dir: str = PHOTOS_DIR, dst_dir: str = CLEAN_DIR) -> Tuple[List[str], List[dict]]:
    processed = []
    errors = []
    for fname in sorted(os.listdir(src_dir)):
        if not allowed_file(fname):
            continue
        in_path = os.path.join(src_dir, fname)
        out_path = os.path.join(dst_dir, fname)
        try:
            saved = clean_image(in_path, out_path)
            processed.append(os.path.basename(saved))
        except Exception as e:
            logger.exception("Error cleaning %s: %s", fname, e)
            errors.append({"file": fname, "error": str(e)})
    return processed, errors

def build_encodings_from_dir(clean_dir: str = CLEAN_DIR, save_path: str = ENC_FILE) -> Tuple[List[str], int]:
    names = []
    encodings = []
    files = [f for f in sorted(os.listdir(clean_dir)) if allowed_file(f)]
    if not files:
        raise ValueError("No images found in cleaned photos directory.")
    for fname in files:
        path = os.path.join(clean_dir, fname)
        try:
            img = face_recognition.load_image_file(path)
            encs = face_recognition.face_encodings(img)
            if not encs:
                logger.warning("No face found in %s — skipping", fname)
                continue
            encodings.append(encs[0])
            names.append(os.path.splitext(fname)[0])
        except Exception as e:
            logger.exception("Failed to encode %s: %s", fname, e)
    if not encodings:
        raise ValueError("No encodings created from images.")
    np_enc = np.stack(encodings)
    np.savez_compressed(save_path, encodings=np_enc, names=np.array(names, dtype=object))
    logger.info("Saved encodings to %s (count=%d)", save_path, len(names))
    return names, len(names)

def load_encodings(save_path: str = ENC_FILE):
    if not os.path.exists(save_path):
        return [], np.empty((0, 128))
    data = np.load(save_path, allow_pickle=True)
    encs = data["encodings"]
    names = list(data["names"].tolist())
    return names, encs

def recognize_image_rgb(rgb_image, known_encodings, known_names, tolerance: float = DEFAULT_THRESHOLD):
    """
    rgb_image: numpy array (RGB)
    returns list of dicts: {name, distance, location(top,right,bottom,left)}
    """
    results = []
    if rgb_image is None:
        return results
    import cv2
    small = cv2.resize(rgb_image, (0, 0), fx=FRAME_SCALE, fy=FRAME_SCALE)
    face_locations = face_recognition.face_locations(small, model="hog")
    face_encodings = face_recognition.face_encodings(small, face_locations)
    for loc, enc in zip(face_locations, face_encodings):
        if known_encodings.shape[0] == 0:
            results.append({"name": None, "distance": None, "location": tuple(int(x / FRAME_SCALE) for x in loc)})
            continue
        dists = face_recognition.face_distance(known_encodings, enc)
        best_idx = int(np.argmin(dists))
        best_dist = float(dists[best_idx])
        name = known_names[best_idx] if best_dist <= tolerance else None
        top, right, bottom, left = loc
        results.append({
            "name": name,
            "distance": best_dist,
            "location": (int(top / FRAME_SCALE), int(right / FRAME_SCALE), int(bottom / FRAME_SCALE), int(left / FRAME_SCALE))
        })
    return results
