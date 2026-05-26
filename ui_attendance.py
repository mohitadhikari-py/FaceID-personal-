"""Live attendance monitoring UI for FaceID.

This module provides the Tkinter frame that opens the webcam, runs ArcFace
recognition against registered students, marks attendance, and renders the
camera feed with recognition overlays.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import cv2
from PIL import Image, ImageTk
import numpy as np
import database
import threading
from datetime import datetime


class AttendanceFrame(ttk.Frame):
    """Tkinter frame for live camera-based attendance monitoring."""

    def __init__(self, parent):
        """Initialize attendance state and build the monitoring interface.

        Args:
            parent: Parent Tkinter widget that owns this frame.

        Returns:
            None.
        """
        super().__init__(parent)
        self.pack(fill="both", expand=True)

        self.cap = None
        self.is_running = False
        self.students = []
        self.status_msg = tk.StringVar(value="Ready to start monitoring")
        self.last_recognition = {}  # Track last recognized students

        self.create_widgets()

    def create_widgets(self):
        """Create controls, status labels, statistics, and video display area.

        Args:
            None.

        Returns:
            None.
        """
        # Main container
        main_container = ttk.Frame(self, padding="10")
        main_container.pack(fill="both", expand=True)

        # Controls Frame
        ctrl_frame = ttk.LabelFrame(main_container, text="Controls", padding="10")
        ctrl_frame.pack(fill="x", pady=(0, 10))

        # Buttons
        btn_container = ttk.Frame(ctrl_frame)
        btn_container.pack(fill="x")

        self.btn_start = ttk.Button(
            btn_container,
            text="▶ Start Monitoring",
            command=self.start_monitoring,
            width=15
        )
        self.btn_start.pack(side="left", padx=5)

        self.btn_stop = ttk.Button(
            btn_container,
            text="⏹ Stop",
            command=self.stop_monitoring,
            state="disabled",
            width=15
        )
        self.btn_stop.pack(side="left", padx=5)

        # Status display
        status_frame = ttk.Frame(ctrl_frame)
        status_frame.pack(fill="x", pady=(10, 0))

        ttk.Label(status_frame, text="Status:", font=('Segoe UI', 9, 'bold')).pack(side="left", padx=(0, 5))

        self.status_label = ttk.Label(
            status_frame,
            textvariable=self.status_msg,
            font=('Segoe UI', 9),
            foreground="blue",
            wraplength=400
        )
        self.status_label.pack(side="left", fill="x", expand=True)

        # Statistics Frame
        stats_frame = ttk.Frame(ctrl_frame)
        stats_frame.pack(fill="x", pady=(10, 0))

        self.total_students_var = tk.StringVar(value="Total Students: 0")
        self.total_attendance_var = tk.StringVar(value="Total Attendance: 0")

        ttk.Label(stats_frame, textvariable=self.total_students_var,
                  font=('Segoe UI', 9)).pack(side="left", padx=(0, 20))
        ttk.Label(stats_frame, textvariable=self.total_attendance_var,
                  font=('Segoe UI', 9)).pack(side="left")

        # Video Area Frame
        video_frame = ttk.LabelFrame(main_container, text="Live Camera Feed", padding="5")
        video_frame.pack(fill="both", expand=True)

        self.lbl_video = ttk.Label(
            video_frame,
            text="Monitoring Inactive\n\nClick 'Start Monitoring' to begin",
            background="black",
            foreground="white",
            font=('Segoe UI', 11),
            anchor="center",
            relief="solid",
            borderwidth=2
        )
        self.lbl_video.pack(fill="both", expand=True)

    def start_monitoring(self):
        """Load registered students, open the camera, and start processing.

        Args:
            None.

        Returns:
            None.
        """
        # Reload students from DB
        self.students = database.get_all_students()
        if not self.students:
            messagebox.showwarning("No Students",
                                   "No students registered yet!\n\nPlease register students first in the 'Register' tab.")
            return

        # Update statistics
        self.total_students_var.set(f"Total Students: {len(self.students)}")
        self.total_attendance_var.set(f"Total Attendance: {database.get_total_attendance_count()}")

        # Attempt to open camera
        for index in [0, 1]:
            # Try DirectShow first (Windows)
            self.cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
            if self.cap.isOpened():
                break

            # Fallback to default backend
            self.cap = cv2.VideoCapture(index)
            if self.cap.isOpened():
                break

        if self.cap is None or not self.cap.isOpened():
            messagebox.showerror("Camera Error",
                                 "Could not open camera.\n\nPlease check camera connection.")
            return

        self.is_running = True
        self.last_recognition.clear()

        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")
        self.status_msg.set(f"Monitoring Active • ArcFace Model • {len(self.students)} students loaded")
        self.lbl_video.config(text="")

        # Start processing loop
        self.process_loop()

    def stop_monitoring(self):
        """Stop camera monitoring and reset the attendance UI state.

        Args:
            None.

        Returns:
            None.
        """
        self.is_running = False
        if self.cap:
            self.cap.release()
            self.cap = None

        self.btn_start.config(state="normal")
        self.btn_stop.config(state="disabled")
        self.status_msg.set("Monitoring Stopped")
        self.lbl_video.config(image='',
                              text="Monitoring Inactive\n\nClick 'Start Monitoring' to begin")

    def find_cosine_distance(self, source_representation, test_representation):
        """Calculate cosine distance between two face embeddings.

        Args:
            source_representation: First embedding vector.
            test_representation: Second embedding vector to compare.

        Returns:
            Cosine distance as a float where smaller values indicate stronger
            similarity.
        """
        a = np.matmul(np.transpose(source_representation), test_representation)
        b = np.sum(np.multiply(source_representation, source_representation))
        c = np.sum(np.multiply(test_representation, test_representation))
        return 1 - (a / (np.sqrt(b) * np.sqrt(c)))

    def process_loop(self):
        """Read camera frames, run recognition periodically, and update video.

        Args:
            None.

        Returns:
            None.
        """
        if not self.is_running or not self.cap:
            return

        ret, frame = self.cap.read()
        if ret:
            # ArcFace inference is expensive, so recognition runs on every
            # third frame while the UI still renders near real-time video.
            if hasattr(self, 'frame_counter'):
                self.frame_counter += 1
            else:
                self.frame_counter = 0

            if self.frame_counter % 3 == 0:
                self.recognize_face(frame)

            # Draw overlays on a display copy so the recognition method can
            # annotate the current frame without affecting camera capture.
            display_frame = frame.copy()

            # Add monitoring status overlay
            h, w = display_frame.shape[:2]
            cv2.putText(display_frame, "LIVE MONITORING", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(display_frame, f"Students: {len(self.students)}", (10, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

            # Add timestamp
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cv2.putText(display_frame, timestamp, (w - 300, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

            # Convert color for Tkinter
            cv2_image = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)

            # Resize logic for responsive UI
            label_width = self.lbl_video.winfo_width()
            label_height = self.lbl_video.winfo_height()

            img = Image.fromarray(cv2_image)

            # Resize the image to fit the label if dimensions are valid
            if label_width > 1 and label_height > 1:
                img = img.resize((label_width, label_height), Image.Resampling.LANCZOS)

            imgtk = ImageTk.PhotoImage(image=img)
            self.lbl_video.imgtk = imgtk
            self.lbl_video.configure(image=imgtk)

        # Loop every 33ms (approx 30 FPS)
        self.after(33, self.process_loop)

    def recognize_face(self, frame):
        """Detect faces in a frame and mark attendance for matched students.

        Args:
            frame: OpenCV BGR image from the active webcam.

        Returns:
            None.
        """
        try:
            # Lazy import inside method
            from deepface import DeepFace

            # Resize frame for faster processing
            small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
            rgb_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

            # Detect faces using ArcFace
            faces = DeepFace.represent(
                img_path=rgb_small,
                model_name="ArcFace",
                enforce_detection=False,
                detector_backend="opencv"
            )

            for face_obj in faces:
                embedding = face_obj["embedding"]
                area = face_obj["facial_area"]

                # Coordinates come from the half-size frame used for faster
                # inference, so scale them back to match the displayed frame.
                x = area['x'] * 2
                y = area['y'] * 2
                w = area['w'] * 2
                h = area['h'] * 2

                # Compare with registered students
                match_name = "Unknown"
                student_id_display = ""
                course_display = ""
                min_dist = 100
                confidence = 0

                # ArcFace threshold for cosine distance. Values below this are
                # treated as a match to a registered embedding.
                THRESHOLD = 0.68
                student_db_id = None

                for student in self.students:
                    dist = self.find_cosine_distance(embedding, student['encoding'])
                    if dist < min_dist:
                        min_dist = dist
                        if dist <= THRESHOLD:
                            match_name = student['name']
                            student_db_id = student['id']
                            student_id_display = student.get('student_id', '')
                            course_display = student.get('course', '')
                            confidence = (1 - dist) * 100

                # Draw bounding box and info
                color = (0, 255, 0) if match_name != "Unknown" else (0, 0, 255)
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)

                # Prepare display text
                if match_name != "Unknown":
                    display_parts = [match_name]
                    if student_id_display:
                        display_parts.append(f"ID: {student_id_display}")
                    if course_display:
                        display_parts.append(course_display)

                    display_text = " | ".join(display_parts)

                    # Add confidence if above threshold
                    if confidence > 0:
                        display_text += f" ({confidence:.1f}%)"
                else:
                    display_text = "Unknown Person"

                # Calculate text position
                text_y = y - 10 if y - 10 > 20 else y + h + 20

                # Draw text background for better readability
                text_size = cv2.getTextSize(display_text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
                cv2.rectangle(frame, (x, text_y - text_size[1] - 5),
                              (x + text_size[0] + 10, text_y + 5), color, -1)

                # Draw text
                cv2.putText(frame, display_text, (x + 5, text_y),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

                # Mark attendance if recognized
                if student_db_id and match_name != "Unknown":
                    # Keep a UI-level cooldown in addition to the database
                    # duplicate guard so one person does not repeatedly update
                    # the status bar while standing in front of the camera.
                    current_time = datetime.now()
                    if student_db_id not in self.last_recognition or \
                            (current_time - self.last_recognition[student_db_id]).seconds > 30:  # 30-second cooldown

                        if database.mark_attendance(student_db_id):
                            self.last_recognition[student_db_id] = current_time

                            # Update status message
                            time_str = current_time.strftime('%H:%M:%S')
                            status_parts = [f"✓ {match_name}"]
                            if student_id_display:
                                status_parts.append(f"({student_id_display})")
                            status_parts.append(f"at {time_str}")

                            self.status_msg.set(" • ".join(status_parts))

                            # Update attendance count
                            self.total_attendance_var.set(
                                f"Total Attendance: {database.get_total_attendance_count()}"
                            )

        except Exception as e:
            # Silently ignore recognition errors to keep UI smooth
            pass
