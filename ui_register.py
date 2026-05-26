"""Student registration UI for FaceID.

This module provides the Tkinter frame used to collect student details, preview
the webcam feed, extract an ArcFace embedding from a captured face, and save
the new registration through the database layer.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import cv2
from PIL import Image, ImageTk
import numpy as np
import database
import threading


class RegisterFrame(ttk.Frame):
    """Tkinter frame for registering students and their face embeddings."""

    def __init__(self, parent):
        """Initialize registration form state and build the interface.

        Args:
            parent: Parent Tkinter widget that owns this frame.

        Returns:
            None.
        """
        super().__init__(parent)
        self.pack(fill="both", expand=True)

        # Variables
        self.name_var = tk.StringVar()
        self.student_id_var = tk.StringVar()
        self.course_var = tk.StringVar()
        self.cap = None
        self.is_camera_on = False

        # Layout
        self.create_widgets()

    def create_widgets(self):
        """Create form fields, camera controls, and preview area.

        Args:
            None.

        Returns:
            None.
        """
        # Main container with padding
        main_container = ttk.Frame(self, padding="10")
        main_container.pack(fill="both", expand=True)

        # Input Area Frame
        input_frame = ttk.LabelFrame(main_container, text="Student Information", padding="15")
        input_frame.pack(fill="x", pady=(0, 10))

        # Create grid for input fields
        input_frame.grid_columnconfigure(1, weight=1)

        # Name Field
        ttk.Label(input_frame, text="Full Name *", font=('Segoe UI', 10, 'bold')).grid(
            row=0, column=0, sticky="w", padx=5, pady=8)
        name_entry = ttk.Entry(input_frame, textvariable=self.name_var, width=40, font=('Segoe UI', 10))
        name_entry.grid(row=0, column=1, sticky="ew", padx=5, pady=8)
        name_entry.focus()

        # Student ID Field
        ttk.Label(input_frame, text="Student ID", font=('Segoe UI', 10)).grid(
            row=1, column=0, sticky="w", padx=5, pady=8)
        id_entry = ttk.Entry(input_frame, textvariable=self.student_id_var, width=40, font=('Segoe UI', 10))
        id_entry.grid(row=1, column=1, sticky="ew", padx=5, pady=8)

        # Course Field
        ttk.Label(input_frame, text="Course/Class", font=('Segoe UI', 10)).grid(
            row=2, column=0, sticky="w", padx=5, pady=8)

        # Create a combobox with common courses
        common_courses = ["Computer Science", "Electrical Engineering", "Mechanical Engineering",
                          "Business Administration", "Mathematics", "Physics", "Chemistry",
                          "Biology", "History", "Economics", "Psychology", "Art & Design"]

        course_combo = ttk.Combobox(input_frame, textvariable=self.course_var,
                                    values=common_courses, width=38, font=('Segoe UI', 10))
        course_combo.grid(row=2, column=1, sticky="ew", padx=5, pady=8)
        course_combo.set("")  # Empty default

        # Statistics Frame
        stats_frame = ttk.Frame(input_frame)
        stats_frame.grid(row=3, column=0, columnspan=2, pady=(15, 5), sticky="ew")

        # Display registered students count
        self.stats_label = ttk.Label(
            stats_frame,
            text=f"Registered Students: {database.get_student_count()}",
            font=('Segoe UI', 9, 'italic'),
            foreground="green"
        )
        self.stats_label.pack()

        # Camera Controls Frame
        ctrl_frame = ttk.Frame(main_container)
        ctrl_frame.pack(fill="x", pady=(0, 10))

        self.btn_toggle = ttk.Button(
            ctrl_frame,
            text="📷 Start Camera",
            command=self.toggle_camera,
            width=15
        )
        self.btn_toggle.pack(side="left", padx=5)

        self.btn_capture = ttk.Button(
            ctrl_frame,
            text="✅ Capture & Register",
            command=self.capture_face,
            state="disabled",
            width=18
        )
        self.btn_capture.pack(side="left", padx=5)

        # Help text
        help_label = ttk.Label(
            ctrl_frame,
            text="Note: Ensure good lighting and face the camera directly",
            font=('Segoe UI', 9, 'italic'),
            foreground="gray"
        )
        help_label.pack(side="right", padx=10)

        # Camera Feed Frame
        video_frame = ttk.LabelFrame(main_container, text="Camera Preview", padding="5")
        video_frame.pack(fill="both", expand=True)

        self.lbl_video = ttk.Label(
            video_frame,
            text="Camera Feed Off\n\nClick 'Start Camera' to begin",
            background="black",
            foreground="white",
            font=('Segoe UI', 11),
            anchor="center",
            relief="solid",
            borderwidth=2
        )
        self.lbl_video.pack(fill="both", expand=True)

    def toggle_camera(self):
        """Start or stop the camera based on the current camera state.

        Args:
            None.

        Returns:
            None.
        """
        if self.is_camera_on:
            self.stop_camera()
        else:
            self.start_camera()

    def start_camera(self):
        """Validate required input, open the webcam, and begin preview updates.

        Args:
            None.

        Returns:
            None.
        """
        # Validate required field
        if not self.name_var.get().strip():
            messagebox.showwarning("Input Required", "Please enter student name first.")
            return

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
                                 "Could not open camera.\n\nPlease check:\n1. Camera is connected\n2. No other app is using it\n3. Drivers are installed")
            return

        self.is_camera_on = True
        self.btn_toggle.config(text="🛑 Stop Camera")
        self.btn_capture.config(state="normal")
        self.lbl_video.config(text="")
        self.update_frame()

    def stop_camera(self):
        """Release the webcam and reset registration camera controls.

        Args:
            None.

        Returns:
            None.
        """
        self.is_camera_on = False
        if self.cap:
            self.cap.release()
        self.btn_toggle.config(text="📷 Start Camera")
        self.btn_capture.config(state="disabled")
        self.lbl_video.config(image='', text="Camera Feed Off\n\nClick 'Start Camera' to begin")

    def update_frame(self):
        """Render the live camera preview with face-alignment guidance.

        Args:
            None.

        Returns:
            None.
        """
        if self.is_camera_on and self.cap:
            ret, frame = self.cap.read()
            if ret:
                # The guide overlay gives the user a stable target, improving
                # face detection quality before embedding extraction.
                h, w = frame.shape[:2]
                center_x, center_y = w // 2, h // 2

                # Draw center face guide
                cv2.circle(frame, (center_x, center_y), 30, (0, 255, 0), 2)
                cv2.line(frame, (center_x - 50, center_y), (center_x + 50, center_y), (0, 255, 0), 1)
                cv2.line(frame, (center_x, center_y - 50), (center_x, center_y + 50), (0, 255, 0), 1)

                # Add instruction text
                cv2.putText(frame, "Align face with circle", (center_x - 100, center_y - 80),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

                # Convert color for Tkinter
                cv2_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

                # Get label dimensions
                label_width = self.lbl_video.winfo_width()
                label_height = self.lbl_video.winfo_height()

                img = Image.fromarray(cv2_image)

                # Resize if dimensions are valid
                if label_width > 10 and label_height > 10:
                    img = img.resize((label_width, label_height), Image.Resampling.LANCZOS)

                imgtk = ImageTk.PhotoImage(image=img)
                self.lbl_video.imgtk = imgtk
                self.lbl_video.configure(image=imgtk)

            # Continue loop
            self.after(10, self.update_frame)

    def capture_face(self):
        """Capture the current camera frame and start registration processing.

        Args:
            None.

        Returns:
            None.
        """
        name = self.name_var.get().strip()
        student_id = self.student_id_var.get().strip()
        course = self.course_var.get().strip()

        # Validate required field
        if not name:
            messagebox.showwarning("Input Error", "Student name is required!")
            return

        # Capture frame
        if self.cap:
            ret, frame = self.cap.read()
            if ret:
                # Disable buttons during processing
                self.btn_capture.config(state="disabled", text="Processing...")

                # DeepFace model inference can block for noticeable time, so it
                # runs on a worker thread and reports back through ``after``.
                threading.Thread(
                    target=self.process_registration,
                    args=(frame.copy(), name, student_id, course),  # Use copy of frame
                    daemon=True
                ).start()

    def process_registration(self, frame, name, student_id, course):
        """Generate a face embedding and save a student registration.

        Args:
            frame: OpenCV BGR image captured from the webcam.
            name: Required student display name.
            student_id: Optional student identifier from the form.
            course: Optional course/class value from the form.

        Returns:
            None.
        """
        try:
            # Lazy import
            from deepface import DeepFace

            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # Use ArcFace model
            results = DeepFace.represent(
                img_path=rgb_frame,
                model_name="ArcFace",
                enforce_detection=True,
                detector_backend="opencv"
            )

            if results:
                embedding = results[0]["embedding"]

                # Use None for empty fields
                student_id = student_id if student_id else None
                course = course if course else None

                success, error = database.add_student(name, embedding, student_id, course)

                # Tkinter widgets must be updated on the main thread, so the
                # callback is scheduled through ``after`` instead of called
                # directly from this worker thread.
                self.after(0, self.registration_callback, success, error, name, student_id, course)
            else:
                self.after(0, lambda: messagebox.showwarning("AI Error", "No face detected in the image."))

        except ValueError as ve:
            self.after(0, lambda: messagebox.showwarning("Face Detection Error",
                                                         "Face could not be detected. Please ensure:\n\n"
                                                         "• Good lighting\n"
                                                         "• Face is clearly visible\n"
                                                         "• No obstructions (glasses/mask)"))
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Error", f"Registration failed: {str(e)}"))
        finally:
            # Re-enable button
            self.after(0, lambda: self.btn_capture.config(state="normal", text="✅ Capture & Register"))

    def registration_callback(self, success, error, name, student_id, course):
        """Handle registration completion on the Tkinter main thread.

        Args:
            success: True if the database insert succeeded.
            error: Error message returned by the database layer, if any.
            name: Student name submitted for registration.
            student_id: Optional submitted student identifier.
            course: Optional submitted course/class value.

        Returns:
            None.
        """
        if success:
            # Build success message
            details = [f"Name: {name}"]
            if student_id:
                details.append(f"ID: {student_id}")
            if course:
                details.append(f"Course: {course}")

            messagebox.showinfo("✅ Registration Successful",
                                "\n".join(details))

            # Clear input fields
            self.name_var.set("")
            self.student_id_var.set("")
            self.course_var.set("")

            # Update statistics
            self.stats_label.config(text=f"Registered Students: {database.get_student_count()}")

            # Keep camera running for next registration
            # self.stop_camera()  # Uncomment if you want to stop camera after registration
        else:
            messagebox.showerror("Registration Failed", f"Error: {error}")
