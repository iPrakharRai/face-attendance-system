# backend/main.py
import os
import io
import csv
import base64
import logging
from datetime import datetime
from typing import Optional

import numpy as np
import face_recognition
from PIL import Image

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware

from utils import PHOTOS_DIR, CLEAN_DIR, ENC_DIR, ATT_DIR, normalize_image

# ----------------------------------------------------------------------------
# Logging setup
# ----------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

# ----------------------------------------------------------------------------
# FastAPI app
# ----------------------------------------------------------------------------
app = FastAPI(title="Face Attendance Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

ENC_PATH = os.path.join(ENC_DIR, "encodings.npz")

# In-memory cache
KNOWN_ENCODINGS: Optional[np.ndarray] = None
KNOWN_NAMES = []  # list[str]

# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

def load_encodings():
    """Load encodings.npz into memory."""
    global KNOWN_ENCODINGS, KNOWN_NAMES
    if not os.path.exists(ENC_PATH):
        logger.warning("No encodings file found at %s", ENC_PATH)
        KNOWN_ENCODINGS = np.empty((0, 128))
        KNOWN_NAMES = []
        return {"count": 0}

    logger.info("Loading encodings from %s", ENC_PATH)
    data = np.load(ENC_PATH, allow_pickle=True)
    encs = data.get("encodings")
    names = data.get("names")
    if encs is None or names is None:
        logger.error("encodings.npz is missing keys 'encodings' or 'names'")
        KNOWN_ENCODINGS = np.empty((0, 128))
        KNOWN_NAMES = []
        return {"count": 0}
    KNOWN_ENCODINGS = np.asarray(encs)
    KNOWN_NAMES = list(np.asarray(names, dtype=str))
    logger.info("Loaded %d encodings", len(KNOWN_NAMES))
    return {"count": len(KNOWN_NAMES)}

@app.on_event("startup")
def on_startup():
    # Try to load encodings if file exists
    load_encodings()

def _ensure_dirs():
    for d in (PHOTOS_DIR, CLEAN_DIR, ENC_DIR, ATT_DIR):
        os.makedirs(d, exist_ok=True)

_ensure_dirs()

# ----------------------------------------------------------------------------
# Upload photo -> saves original + normalized version
# ----------------------------------------------------------------------------

@app.post("/upload_photo")
async def upload_photo(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        if not contents:
            raise HTTPException(status_code=400, detail="Empty file")

        safe_name = os.path.basename(file.filename)
        orig_path = os.path.join(PHOTOS_DIR, safe_name)
        with open(orig_path, "wb") as f:
            f.write(contents)
        logger.info("Saved original photo to %s", orig_path)

        # Normalize to CLEAN_DIR as JPEG
        cleaned_name = os.path.splitext(safe_name)[0] + ".jpg"
        cleaned_path = os.path.join(CLEAN_DIR, cleaned_name)
        normalize_image(orig_path, cleaned_path)
        logger.info("Normalized photo to %s", cleaned_path)

        return {"saved": safe_name, "cleaned": cleaned_name}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error in /upload_photo: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

# ----------------------------------------------------------------------------
# Clean all photos in PHOTOS_DIR -> CLEAN_DIR
# ----------------------------------------------------------------------------

@app.post("/clean_photos")
def clean_photos():
    processed = []
    errors = []
    for fname in os.listdir(PHOTOS_DIR):
        if not fname.lower().endswith((".jpg", ".jpeg", ".png", ".bmp", ".tiff")):
            continue
        src = os.path.join(PHOTOS_DIR, fname)
        outname = os.path.splitext(fname)[0] + ".jpg"
        out = os.path.join(CLEAN_DIR, outname)
        try:
            normalize_image(src, out)
            processed.append(outname)
        except Exception as e:
            logger.exception("Error cleaning %s: %s", fname, e)
            errors.append({"file": fname, "error": str(e)})
    logger.info("Cleaned %d images", len(processed))
    return {"processed": processed, "errors": errors}

# ----------------------------------------------------------------------------
# Generate encodings from CLEAN_DIR
# ----------------------------------------------------------------------------

@app.post("/generate_encodings")
def generate_encodings():
    global KNOWN_ENCODINGS, KNOWN_NAMES

    enc_list = []
    name_list = []
    errors = []

    files = sorted(os.listdir(CLEAN_DIR))
    logger.info("Generating encodings from %d cleaned files", len(files))

    for fname in files:
        if not fname.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        path = os.path.join(CLEAN_DIR, fname)
        try:
            # 🔥 IMPORTANT: use PIL → RGB → numpy array
            with Image.open(path) as im:
                im = im.convert("RGB")
                img = np.array(im)  # H x W x 3, uint8

            # Now img is guaranteed 8-bit RGB, 3 channels
            encs = face_recognition.face_encodings(img)
            if not encs:
                logger.warning("No face detected in %s", fname)
                errors.append({"file": fname, "error": "no_face_detected"})
                continue

            enc_list.append(encs[0])
            name_list.append(os.path.splitext(fname)[0])
            logger.info("Encoded %s", fname)

        except Exception as e:
            logger.exception("Error processing %s: %s", fname, e)
            errors.append({"file": fname, "error": str(e)})

    if len(enc_list) == 0:
        logger.warning("No encodings generated at all.")
        np.savez_compressed(ENC_PATH, encodings=np.empty((0, 128)), names=np.array([], dtype=object))
        KNOWN_ENCODINGS = np.empty((0, 128))
        KNOWN_NAMES = []
        return {"names": [], "count": 0, "errors": errors, "enc_file": ENC_PATH}

    enc_arr = np.vstack(enc_list)
    names_arr = np.array(name_list, dtype=object)
    np.savez_compressed(ENC_PATH, encodings=enc_arr, names=names_arr)
    logger.info("Saved encodings to %s (count=%d)", ENC_PATH, len(name_list))

    KNOWN_ENCODINGS = enc_arr
    KNOWN_NAMES = list(names_arr)
    return {"names": name_list, "count": len(name_list), "errors": errors, "enc_file": ENC_PATH}

# ----------------------------------------------------------------------------
# Reload encodings manually
# ----------------------------------------------------------------------------

@app.get("/reload_encodings")
def reload_encodings():
    info = load_encodings()
    return {"status": "ok", "count": info.get("count", 0)}

# ----------------------------------------------------------------------------
# List students
# ----------------------------------------------------------------------------

@app.get("/students")
def students():
    return {"students": KNOWN_NAMES, "count": len(KNOWN_NAMES)}

# ----------------------------------------------------------------------------
# Recognize endpoint (camera snapshot or file upload)
# ----------------------------------------------------------------------------

@app.post("/recognize")
async def recognize(
    file: Optional[UploadFile] = File(None),
    b64: Optional[str] = Form(None),
    mark_present: str = Form("false")
):
    try:
        if KNOWN_ENCODINGS is None or KNOWN_ENCODINGS.size == 0:
            logger.warning("No encodings loaded in memory.")
        image_np = None

        if file is not None:
            contents = await file.read()
            if not contents:
                raise HTTPException(status_code=400, detail="Empty file")
            img = Image.open(io.BytesIO(contents)).convert("RGB")
            image_np = np.array(img)
        elif b64:
            if b64.startswith("data:"):
                b64 = b64.split(",", 1)[1]
            raw = base64.b64decode(b64)
            img = Image.open(io.BytesIO(raw)).convert("RGB")
            image_np = np.array(img)
        else:
            raise HTTPException(status_code=400, detail="No image provided")

        # Optional resize
        h, w = image_np.shape[:2]
        if max(h, w) > 1000:
            scale = 800.0 / max(h, w)
            new_h = int(h * scale)
            new_w = int(w * scale)
            img_pil = Image.fromarray(image_np)
            image_np = np.array(img_pil.resize((new_w, new_h)))

        face_locations = face_recognition.face_locations(image_np, model="hog")
        face_encodings = face_recognition.face_encodings(image_np, face_locations)

        results = []
        marked_any = False

        for enc in face_encodings:
            if KNOWN_ENCODINGS is None or KNOWN_ENCODINGS.size == 0:
                results.append({"name": None, "distance": None, "matched": False})
                continue
            distances = face_recognition.face_distance(KNOWN_ENCODINGS, enc)
            best_idx = int(np.argmin(distances))
            best_dist = float(distances[best_idx])
            matched = best_dist <= 0.5
            name = KNOWN_NAMES[best_idx] if matched else None
            results.append({"name": name, "distance": best_dist, "matched": matched})

            if matched and mark_present.lower() in ("true", "1", "yes"):
                _ensure_dirs()
                date_str = datetime.now().strftime("%Y-%m-%d")
                csv_path = os.path.join(ATT_DIR, f"{date_str}.csv")
                header_needed = not os.path.exists(csv_path)
                now_str = datetime.now().strftime("%H:%M:%S")
                with open(csv_path, "a", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    if header_needed:
                        writer.writerow(["Name", "Time"])
                    writer.writerow([name, now_str])
                marked_any = True
                logger.info("Marked %s present at %s", name, now_str)

        return {"results": results, "marked": marked_any}

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error in /recognize: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

# ----------------------------------------------------------------------------
# Download today's attendance CSV
# ----------------------------------------------------------------------------

@app.get("/download_attendance")
def download_attendance():
    date_str = datetime.now().strftime("%Y-%m-%d")
    csv_path = os.path.join(ATT_DIR, f"{date_str}.csv")
    if not os.path.exists(csv_path):
        raise HTTPException(status_code=404, detail="No attendance file for today")
    return FileResponse(csv_path, media_type="text/csv", filename=os.path.basename(csv_path))

# ----------------------------------------------------------------------------
# Run with: python main.py
# ----------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )
