# main.py
import tkinter as tk
from tkinter import ttk, messagebox
import database
import ui_register
import ui_attendance
import ui_reports
import sys
import os


class FaceIDApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("FaceID - Desktop Face Attendance System")
        self.geometry("1000x750")
        self.minsize(900, 650)

        # Set application icon (if available)
        try:
            self.iconbitmap("icon.ico")  # Windows
        except:
            pass

        # Center window on screen
        self.center_window()

        # Initialize DB
        database.init_db()

        # Create menu bar
        self.create_menu()

        # Create header
        self.create_header()

        # Create Tabs
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Add Modules
        self.tab_attend = ui_attendance.AttendanceFrame(self.notebook)
        self.tab_register = ui_register.RegisterFrame(self.notebook)
        self.tab_reports = ui_reports.ReportsFrame(self.notebook)

        self.notebook.add(self.tab_attend, text="📷 Live Attendance")
        self.notebook.add(self.tab_register, text="👤 Register Student")
        self.notebook.add(self.tab_reports, text="📊 View Reports")

        # Bind tab change event
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_change)

        # Status bar
        self.create_status_bar()

        # Handle window close event
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def center_window(self):
        """Center the window on the screen."""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')

    def create_menu(self):
        """Create application menu bar."""
        menubar = tk.Menu(self)

        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Refresh", command=self.refresh_app)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_closing)
        menubar.add_cascade(label="File", menu=file_menu)

        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0)
        tools_menu.add_command(label="Database Info", command=self.show_db_info)
        tools_menu.add_command(label="Reinitialize Database", command=self.reinit_db)
        menubar.add_cascade(label="Tools", menu=tools_menu)

        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About", command=self.show_about)
        help_menu.add_command(label="Documentation", command=self.show_docs)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.config(menu=menubar)

    def create_header(self):
        """Create application header."""
        header_frame = ttk.Frame(self, padding="10")
        header_frame.pack(fill="x", padx=10, pady=10)

        # Title
        title_label = ttk.Label(
            header_frame,
            text="🎯 FaceID - Face Recognition Attendance System",
            font=('Segoe UI', 16, 'bold'),
            foreground="#2c3e50"
        )
        title_label.pack(side="left")

        # Version label
        version_label = ttk.Label(
            header_frame,
            text="v2.0",
            font=('Segoe UI', 10),
            foreground="#7f8c8d"
        )
        version_label.pack(side="right", padx=(0, 10))

        # Separator
        separator = ttk.Separator(self, orient="horizontal")
        separator.pack(fill="x", padx=10)

    def create_status_bar(self):
        """Create status bar at bottom."""
        self.status_bar = ttk.Frame(self, relief="sunken", borderwidth=1)
        self.status_bar.pack(side="bottom", fill="x", padx=10, pady=(0, 5))

        self.status_label = ttk.Label(
            self.status_bar,
            text="Ready",
            font=('Segoe UI', 9)
        )
        self.status_label.pack(side="left", padx=5)

        # Update status periodically
        self.update_status()

    def update_status(self):
        """Update status bar with current information."""
        try:
            student_count = database.get_student_count()
            attendance_count = database.get_total_attendance_count()

            status_text = f"Students: {student_count} | Attendance Records: {attendance_count}"
            self.status_label.config(text=status_text)
        except:
            self.status_label.config(text="Database connection active")

        # Update every 5 seconds
        self.after(5000, self.update_status)

    def on_tab_change(self, event):
        """Handle tab change events."""
        current_tab = self.notebook.index(self.notebook.select())

        if current_tab == 0:  # Attendance tab
            self.status_label.config(text="Live attendance monitoring ready")
        elif current_tab == 1:  # Register tab
            self.status_label.config(text="Student registration ready")
        elif current_tab == 2:  # Reports tab
            self.status_label.config(text="Viewing attendance reports")

    def refresh_app(self):
        """Refresh the application."""
        # Stop any running camera
        if hasattr(self.tab_attend, 'stop_monitoring'):
            self.tab_attend.stop_monitoring()

        # Refresh reports if needed
        if hasattr(self.tab_reports, 'load_data'):
            self.tab_reports.load_data()

        messagebox.showinfo("Refreshed", "Application refreshed successfully!")

    def show_db_info(self):
        """Show database information."""
        student_count = database.get_student_count()
        attendance_count = database.get_total_attendance_count()

        info_text = f"""
        Database Information:

        📊 Students Registered: {student_count}
        📝 Attendance Records: {attendance_count}
        💾 Database File: attendance_system.db

        Location: {os.path.abspath("attendance_system.db")}
        """

        messagebox.showinfo("Database Info", info_text.strip())

    def reinit_db(self):
        """Reinitialize database (with confirmation)."""
        confirm = messagebox.askyesno(
            "Confirm Reinitialize",
            "⚠️ WARNING: This will delete ALL data and start fresh!\n\n"
            "All student registrations and attendance records will be lost.\n\n"
            "Are you absolutely sure?"
        )

        if confirm:
            try:
                # Stop cameras
                if hasattr(self.tab_attend, 'stop_monitoring'):
                    self.tab_attend.stop_monitoring()

                if hasattr(self.tab_register, 'stop_camera'):
                    self.tab_register.stop_camera()

                # Delete database file
                if os.path.exists("attendance_system.db"):
                    os.remove("attendance_system.db")

                # Reinitialize
                database.init_db()

                # Refresh UI
                self.refresh_app()

                messagebox.showinfo("Success", "Database reinitialized successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to reinitialize database:\n{str(e)}")

    def show_about(self):
        """Show about dialog."""
        about_text = """
        FaceID - Desktop Face Attendance System
        Version 2.0

        A high-performance desktop application for automated
        attendance using face recognition technology.

        Features:
        • State-of-the-art ArcFace recognition model
        • Real-time face detection and recognition
        • Student registration with ID and course tracking
        • Comprehensive attendance reports
        • CSV export functionality

        Built with Python, OpenCV, and DeepFace
        """

        messagebox.showinfo("About FaceID", about_text.strip())

    def show_docs(self):
        """Show documentation."""
        docs_text = """
        Quick Start Guide:

        1. REGISTER STUDENTS:
           • Go to 'Register Student' tab
           • Enter student details
           • Click 'Start Camera' and capture face

        2. TAKE ATTENDANCE:
           • Go to 'Live Attendance' tab
           • Click 'Start Monitoring'
           • System will automatically recognize registered faces

        3. VIEW REPORTS:
           • Go to 'View Reports' tab
           • Filter by date if needed
           • Export to CSV for external use

        Tips:
        • Ensure good lighting for best results
        • Keep face centered in camera view
        • Use unique student IDs for easy tracking
        """

        messagebox.showinfo("Documentation", docs_text.strip())

    def on_closing(self):
        """Handle application closing."""
        # Stop any running cameras
        if hasattr(self.tab_attend, 'stop_monitoring'):
            self.tab_attend.stop_monitoring()

        if hasattr(self.tab_register, 'stop_camera'):
            self.tab_register.stop_camera()

        # Confirm exit
        confirm = messagebox.askyesno("Exit", "Are you sure you want to exit FaceID?")
        if confirm:
            self.destroy()
            sys.exit()


if __name__ == "__main__":
    # Check for required dependencies
    try:
        app = FaceIDApp()

        # Set theme/style
        style = ttk.Style()
        style.theme_use('clam')

        app.mainloop()

    except ImportError as e:
        print(f"Error: Missing dependency - {str(e)}")
        print("Please install all requirements from requirements.txt")
        input("Press Enter to exit...")
    except Exception as e:
        print(f"Application error: {str(e)}")
        input("Press Enter to exit...")