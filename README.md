FaceID - Installation & Setup Guide

1. PREREQUISITES:
   - Python 3.8 or higher
   - Webcam connected to your PC
   - Stable internet connection (for first-time model download)

2. SETUP STEPS:

   A. Create Virtual Environment (Recommended):
   
   # Windows
   python -m venv venv
   venv\Scripts\activate
   
   # macOS/Linux
   python3 -m venv venv
   source venv/bin/activate

   B. Install Dependencies:
   
   pip install -r requirements.txt
   
   (This installs TensorFlow, DeepFace, OpenCV, etc. May take 5-10 minutes)

   C. Download AI Model (One-Time Setup):
   
   python setup_models.py
   
   Note: This downloads the ArcFace model (~100MB). You'll see download progress in terminal.

3. LAUNCH THE APPLICATION:
   
   python main.py

4. FIRST-TIME USAGE:
   
   - Start in 'Register Student' tab to add students
   - Enter Name (required), Student ID (optional), Course (optional)
   - Click 'Start Camera' and capture face
   - Then switch to 'Live Attendance' tab for automatic recognition

5. TROUBLESHOOTING:
   
   - Camera not working: Check if another app is using camera
   - Slow recognition: Ensure good lighting and face is clearly visible
   - Model download stuck: Check internet connection
   
   For more help, check the 'Help' menu in the app.