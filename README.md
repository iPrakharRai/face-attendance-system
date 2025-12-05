✨ Face Recognition Attendance System



A modern web-based attendance system using FastAPI, HTML/CSS/JS, dlib, and face\_recognition.

Captures live camera feed, identifies registered students, and logs attendance automatically.



🚀 Features

🎥 1. Live Face Recognition



Uses webcam to capture real-time snapshots



Automatically detects and recognizes faces



Marks attendance with one click or Auto Mode



Displays detection confidence score



🧑‍💼 2. Admin Panel



Upload student photos



Automatic image cleaning (resize, orientation fix, RGB convert)



Generate face encodings



View registered student list



Manage attendance records



🧠 3. Backend (FastAPI)



/upload\_photo → Upload student photos



/clean\_photos → Normalize images



/generate\_encodings → Build face encodings



/recognize → Detect and identify faces



/students → Show registered students



/download\_attendance → Export CSV



🗂 4. Automatic Attendance Logging



Attendance stored as:attendance/YYYY-MM-DD.csv



🛠️ Tech Stack

Frontend



HTML5



CSS3 (Dark Classic Theme)



JavaScript (Camera + API integration)



Backend



FastAPI



Python 3.10



dlib



face\_recognition



Pillow



NumPy



Tools



uvicorn (server)



Anaconda environment (faceapp3)



📁 Project Folder Structure

face-attendance/

│── backend/

│   ├── main.py

│   ├── utils.py

│   └── \_\_init\_\_.py

│

│── frontend/

│   ├── index.html

│   ├── admin.html

│   ├── styles.css

│   ├── app.js

│   └── admin.js

│

│── photos/          # Raw uploaded photos

│── photos\_clean/    # Normalized images (RGB JPG)

│── encodings/       # Encoded face data

│── attendance/      # CSV attendance logs

│── scripts/         # Utility scripts

│── README.md

│── .gitignore



▶️ How to Run the Project

1️⃣ Activate environment

conda activate faceapp3



2️⃣ Start Backend (FastAPI)

cd backend

python main.py





Runs at:

👉 http://127.0.0.1:8000



3️⃣ Start Frontend



In a second terminal:



cd frontend

python -m http.server 8080





Open:

👉 http://127.0.0.1:8080/index.html



👉 http://127.0.0.1:8080/admin.html



🧪 Using the System

Admin Panel Steps



Upload student photos



Click Clean Photos



Click Generate Encodings



Click List Students → Names appear



Live Recognition Steps



Allow camera access



Click Take Snapshot or enable Auto Mode



If a registered student is detected → Marked as Present



Check attendance CSV file in:



attendance/YYYY-MM-DD.csv



📌 Future Improvements



Add student name input field



Add database instead of CSV



Dashboard analytics



Real-time face bounding boxes



Deploy to cloud (Render / Railway)



🧑‍💻 Author



Prakhar Rai

GitHub: https://github.com/iPrakharRai



Made with ❤️ and a lot of debugging 😄

