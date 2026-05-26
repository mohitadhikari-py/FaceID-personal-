"""Attendance report UI for FaceID.

This module provides the Tkinter frame for viewing attendance records, applying
date filters, copying/deleting selected rows, clearing attendance data, and
exporting reports to CSV.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import database
from datetime import datetime, timedelta
import pandas as pd


class ReportsFrame(ttk.Frame):
    """Tkinter frame for attendance reporting and export workflows."""

    def __init__(self, parent):
        """Initialize the reports interface and load initial data.

        Args:
            parent: Parent Tkinter widget that owns this frame.

        Returns:
            None.
        """
        super().__init__(parent)
        self.pack(fill="both", expand=True)
        self.create_widgets()
        self.load_data()

    def create_widgets(self):
        """Create toolbar controls, filters, statistics, and results table.

        Args:
            None.

        Returns:
            None.
        """
        # Main container
        main_container = ttk.Frame(self, padding="10")
        main_container.pack(fill="both", expand=True)

        # Toolbar Frame
        tool_frame = ttk.LabelFrame(main_container, text="Tools", padding="10")
        tool_frame.pack(fill="x", pady=(0, 10))

        # Buttons
        ttk.Button(tool_frame, text="🔄 Refresh Data",
                   command=self.load_data).pack(side="left", padx=5)

        ttk.Button(tool_frame, text="📊 Export CSV",
                   command=self.export_csv).pack(side="left", padx=5)

        ttk.Button(tool_frame, text="🗑️ Clear All Data",
                   command=self.clear_data_confirm).pack(side="left", padx=5)

        # Filter Frame
        filter_frame = ttk.Frame(tool_frame)
        filter_frame.pack(side="right", padx=10)

        ttk.Label(filter_frame, text="Filter by Date:").pack(side="left", padx=(0, 5))

        self.date_filter_var = tk.StringVar(value="all")
        date_options = ["All Time", "Today", "Last 7 Days", "This Month"]

        date_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.date_filter_var,
            values=date_options,
            state="readonly",
            width=15
        )
        date_combo.pack(side="left", padx=5)
        date_combo.bind("<<ComboboxSelected>>", lambda e: self.load_data())

        # Statistics Frame
        stats_frame = ttk.Frame(tool_frame)
        stats_frame.pack(side="right", padx=20)

        self.stats_label = ttk.Label(
            stats_frame,
            text="Records: 0",
            font=('Segoe UI', 9, 'bold'),
            foreground="green"
        )
        self.stats_label.pack()

        # Table Frame
        table_frame = ttk.LabelFrame(main_container, text="Attendance Records", padding="5")
        table_frame.pack(fill="both", expand=True)

        # Create Treeview with scrollbar
        tree_frame = ttk.Frame(table_frame)
        tree_frame.pack(fill="both", expand=True)

        # Define columns
        columns = ("ID", "Student Name", "Student ID", "Course", "Date", "Time")

        self.tree = ttk.Treeview(
            tree_frame,
            columns=columns,
            show="headings",
            selectmode="extended",
            height=20
        )

        # Configure columns
        col_widths = {"ID": 50, "Student Name": 150, "Student ID": 100,
                      "Course": 120, "Date": 100, "Time": 80}

        for col in columns:
            self.tree.heading(col, text=col, anchor="w")
            self.tree.column(col, width=col_widths.get(col, 100), anchor="w", minwidth=50)

        # Add scrollbars
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        # Grid layout
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        tree_frame.grid_columnconfigure(0, weight=1)
        tree_frame.grid_rowconfigure(0, weight=1)

        # Right-click menu
        self.setup_context_menu()

    def setup_context_menu(self):
        """Set up right-click context menu actions for the report table.

        Args:
            None.

        Returns:
            None.
        """
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Copy Selected", command=self.copy_selected)
        self.context_menu.add_command(label="Delete Selected", command=self.delete_selected)

        # Bind right-click event
        self.tree.bind("<Button-3>", self.show_context_menu)

    def show_context_menu(self, event):
        """Show the report table context menu for the clicked row.

        Args:
            event: Tkinter mouse event containing pointer coordinates.

        Returns:
            None.
        """
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)

    def copy_selected(self):
        """Copy selected report rows to the system clipboard.

        Args:
            None.

        Returns:
            None.
        """
        selected_items = self.tree.selection()
        if not selected_items:
            return

        rows = []
        for item in selected_items:
            values = self.tree.item(item, "values")
            rows.append("\t".join(str(v) for v in values))

        self.clipboard_clear()
        self.clipboard_append("\n".join(rows))
        messagebox.showinfo("Copied", f"Copied {len(selected_items)} row(s) to clipboard")

    def delete_selected(self):
        """Delete selected attendance records after confirmation.

        Args:
            None.

        Returns:
            None.
        """
        selected_items = self.tree.selection()
        if not selected_items:
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete {len(selected_items)} attendance record(s)?"
        )

        if confirm:
            conn = database.sqlite3.connect(database.DB_NAME)
            c = conn.cursor()

            deleted_count = 0
            for item in selected_items:
                record_id = self.tree.item(item, "values")[0]
                c.execute("DELETE FROM attendance WHERE id = ?", (record_id,))
                deleted_count += 1

            conn.commit()
            conn.close()

            messagebox.showinfo("Deleted", f"Deleted {deleted_count} record(s)")
            self.load_data()

    def clear_data_confirm(self):
        """Confirm and delete all attendance rows.

        Args:
            None.

        Returns:
            None.
        """
        confirm = messagebox.askyesno(
            "Confirm Clear All",
            "Are you sure you want to clear ALL attendance records?\n\nThis action cannot be undone!"
        )

        if confirm:
            conn = database.sqlite3.connect(database.DB_NAME)
            c = conn.cursor()
            c.execute("DELETE FROM attendance")
            conn.commit()
            conn.close()

            messagebox.showinfo("Cleared", "All attendance records have been cleared")
            self.load_data()

    def load_data(self):
        """Load attendance data into the table with the selected date filter.

        Args:
            None.

        Returns:
            None.
        """
        # Clear existing data
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Get data based on filter
        df = database.get_attendance_logs()

        # Filtering is done in pandas after fetching the joined report data so
        # the UI can reuse one database query for all visible filter modes.
        filter_option = self.date_filter_var.get()
        if filter_option != "All Time" and not df.empty:
            current_date = datetime.now().date()

            if filter_option == "Today":
                df = df[pd.to_datetime(df['timestamp']).dt.date == current_date]
            elif filter_option == "Last 7 Days":
                week_ago = current_date - timedelta(days=7)
                df = df[pd.to_datetime(df['timestamp']).dt.date >= week_ago]
            elif filter_option == "This Month":
                df = df[pd.to_datetime(df['timestamp']).dt.month == current_date.month]
                df = df[pd.to_datetime(df['timestamp']).dt.year == current_date.year]

        # Insert rows
        for index, row in df.iterrows():
            timestamp = pd.to_datetime(row['timestamp'])
            date_str = timestamp.strftime("%Y-%m-%d")
            time_str = timestamp.strftime("%H:%M:%S")

            self.tree.insert("", "end", values=(
                row['id'],
                row['name'],
                row['student_id'] if pd.notna(row['student_id']) else "N/A",
                row['course'] if pd.notna(row['course']) else "N/A",
                date_str,
                time_str
            ))

        # Update statistics
        total_records = len(df)
        self.stats_label.config(
            text=f"Records: {total_records}",
            foreground="green" if total_records > 0 else "red"
        )

        # Auto-resize columns to fit content
        self.auto_resize_columns()

    def auto_resize_columns(self):
        """Resize table columns based on currently displayed content.

        Args:
            None.

        Returns:
            None.
        """
        for col in self.tree["columns"]:
            max_width = 0
            for item in self.tree.get_children():
                value = self.tree.set(item, col)
                width = len(str(value)) * 9  # Approximate pixel width
                if width > max_width:
                    max_width = width

            # Set minimum and maximum widths
            min_width = 80
            max_width = min(max(max_width, min_width), 300)
            self.tree.column(col, width=max_width)

    def export_csv(self):
        """Export all attendance records to a user-selected CSV file.

        Args:
            None.

        Returns:
            None.
        """
        df = database.get_attendance_logs()

        if df.empty:
            messagebox.showinfo("No Data", "There is no attendance data to export.")
            return

        # Keep raw timestamps in the database, but export date and time as
        # separate columns because that format is easier to sort and read.
        df['Formatted_Date'] = pd.to_datetime(df['timestamp']).dt.strftime("%Y-%m-%d")
        df['Formatted_Time'] = pd.to_datetime(df['timestamp']).dt.strftime("%H:%M:%S")

        # Reorder columns for better readability
        export_df = df[['id', 'name', 'student_id', 'course', 'Formatted_Date', 'Formatted_Time']]
        export_df.columns = ['Record ID', 'Student Name', 'Student ID', 'Course', 'Date', 'Time']

        # Ask for save location
        f_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("Excel files", "*.xlsx"), ("All files", "*.*")],
            initialfile=f"attendance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )

        if f_path:
            try:
                export_df.to_csv(f_path, index=False, encoding='utf-8')

                # Show success message with option to open file
                response = messagebox.askyesno(
                    "Export Successful",
                    f"Data exported successfully to:\n{f_path}\n\nDo you want to open the file?"
                )

                if response:
                    import os
                    os.startfile(f_path)

            except Exception as e:
                messagebox.showerror("Export Failed", f"Could not export file:\n{str(e)}")
