import face_recognition, os

path = os.path.join("photos_clean", "picture.jpg")
print("Checking file:", path, "exists:", os.path.exists(path))

try:
    img = face_recognition.load_image_file(path)
    encs = face_recognition.face_encodings(img)
    print("face_recognition found encodings:", len(encs))
    if encs:
        print("first encoding length:", len(encs[0]))
except Exception as e:
    print("ERROR:", e)
