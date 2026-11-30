"""
Instagram Manager App UI Module - Apple UI Style

This module contains the main application UI class for the Instagram Manager
with Apple UI design standards applied.
"""

import glob
import os
import re
import shutil
import tempfile
import tkinter as tk
from datetime import datetime, timedelta
import webbrowser
import logging
import threading
from tkinter import ttk, filedialog, messagebox

from instagram_manager.models.data_parser import InstagramDataParser, export_date_from_filename
from instagram_manager.ui.views.requests_view import RequestsTabView
from instagram_manager.ui.views.pending_requests_view import PendingRequestsTabView
from instagram_manager.ui.views.non_followers_view import NonFollowersTabView

logger = logging.getLogger(__name__)

class InstagramManagerApp:
    """
    Main application class for the Instagram Account Manager with Apple UI design.
    
    This class creates and manages the main UI window and tabs following
    macOS design guidelines.
    """
    
    def __init__(self, root):
        """
        Initialize the application with the Tkinter root window.
        
        Args:
            root (tk.Tk): The root Tkinter window
        """
        self.root = root
        self.root.title("Instagram Manager")
        self.root.geometry("960x760")
        self.root.resizable(True, True)
        
        # Set app icon if available
        icon_path = os.path.join(os.path.dirname(__file__), "..", "..", "resources", "instagram_icon.ico")
        if os.path.exists(icon_path):
            self.root.iconbitmap(icon_path)
        
        # Setup Apple-like styles
        self._setup_apple_styles()
        
        # Initialize data parser
        self.data_parser = InstagramDataParser()
        
        # Variables
        self.zip_path = tk.StringVar()
        self.earlier_zip_path = tk.StringVar()
        self.range_mode = tk.StringVar(value="all")
        self.range_from = tk.StringVar()
        self.range_to = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready")
        self.progress_var = tk.DoubleVar(value=0.0)
        
        # Create UI elements
        self._create_apple_ui()
        
        logger.info("Application UI initialized with Apple design standards")
    
    def _setup_apple_styles(self):
        """Configure ttk styles for Apple-like appearance."""
        self.style = ttk.Style()
        
        # Use the closest theme to macOS
        if "aqua" in self.style.theme_names():
            # If running on macOS, use native aqua theme
            self.style.theme_use("aqua")
        else:
            # Otherwise use a light theme and customize
            self.style.theme_use("clam")
        
        # Define Apple-like colors
        apple_bg = "#FFFFFF"
        apple_accent = "#0066CC"  # Apple's blue accent color
        apple_light_gray = "#F5F5F7"
        apple_dark_gray = "#86868B"
        
        # Configure styles to match Apple's design language
        self.style.configure("TFrame", background=apple_bg)
        self.style.configure("TButton", 
                            background=apple_accent, 
                            foreground="white", 
                            font=("SF Pro", 10, "normal"),
                            borderwidth=0,
                            focusthickness=0,
                            padding=5)
        self.style.map("TButton",
                      background=[('active', '#0077E6')],
                      relief=[('pressed', 'flat')])
        
        # Secondary button style (outlined)
        self.style.configure("Secondary.TButton", 
                            background=apple_bg,
                            foreground=apple_accent,
                            font=("SF Pro", 10, "normal"),
                            borderwidth=1,
                            relief="solid",
                            focusthickness=0,
                            padding=5)
        self.style.map("Secondary.TButton",
                      background=[('active', '#F0F0F0')],
                      foreground=[('active', apple_accent)])
        
        # Label styles
        self.style.configure("TLabel", 
                            background=apple_bg, 
                            font=("SF Pro", 10, "normal"))
        
        self.style.configure("Header.TLabel", 
                            font=("SF Pro", 20, "normal"),
                            foreground="#000000",
                            background=apple_bg)
        
        self.style.configure("Subheader.TLabel", 
                            font=("SF Pro", 14, "normal"),
                            foreground="#000000",
                            background=apple_bg)
        
        # Notebook (tab) style
        self.style.configure("TNotebook", 
                            background=apple_bg,
                            borderwidth=0)
        self.style.configure("TNotebook.Tab", 
                            background=apple_light_gray,
                            foreground=apple_dark_gray,
                            padding=[12, 4],
                            font=("SF Pro", 10, "normal"))
        self.style.map("TNotebook.Tab",
                      background=[("selected", apple_bg)],
                      foreground=[("selected", apple_accent)],
                      expand=[("selected", [0, 0, 0, 0])])
        
        # Progress bar
        self.style.configure("TProgressbar", 
                            background=apple_accent,
                            troughcolor=apple_light_gray,
                            borderwidth=0,
                            thickness=6)
        
        # Entry fields
        self.style.configure("TEntry", 
                            font=("SF Pro", 10, "normal"),
                            borderwidth=1,
                            relief="solid",
                            fieldbackground=apple_bg)
        
        # Labelframe
        self.style.configure("TLabelframe", 
                            background=apple_bg,
                            borderwidth=1,
                            relief="solid")
        self.style.configure("TLabelframe.Label", 
                            background=apple_bg,
                            font=("SF Pro", 12, "normal"),
                            foreground="#000000")
    
    def _create_apple_ui(self):
        """Create the application UI elements with Apple design standards."""
        # Main frame with padding
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Header with SF font and proper spacing
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(header_frame, text="Instagram Manager", style="Header.TLabel").pack(side=tk.LEFT)
        
        # File selection section
        self._create_file_section(main_frame)
        
        # Notebook (tabs) with Apple-like styling
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=20)
        
        # Create tab frames with proper padding
        self.requests_frame = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(self.requests_frame, text="Follow Requests")
        
        self.pending_requests_frame = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(self.pending_requests_frame, text="Pending Requests")
        
        self.non_followers_frame = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(self.non_followers_frame, text="Non-Followers")
        
        # Initialize tab views
        self.requests_view = RequestsTabView(self.requests_frame, self.data_parser, self.status_var)
        self.pending_requests_view = PendingRequestsTabView(self.pending_requests_frame, self.data_parser, self.status_var)
        self.non_followers_view = NonFollowersTabView(self.non_followers_frame, self.data_parser, self.status_var)
        
        # Progress and status bar in Apple style
        status_frame = ttk.Frame(main_frame)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM, pady=10)
        
        progress_bar = ttk.Progressbar(status_frame, orient=tk.HORIZONTAL, 
                                      length=100, mode='determinate', 
                                      variable=self.progress_var,
                                      style="TProgressbar")
        progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        status_label = ttk.Label(status_frame, textvariable=self.status_var)
        status_label.pack(side=tk.RIGHT)
    
    def _create_file_section(self, parent):
        """
        Create the file selection and import section with Apple design.

        Args:
            parent (ttk.Frame): Parent frame to add the section to
        """
        file_frame = ttk.LabelFrame(parent, text="Data Import", padding=15)
        file_frame.pack(fill=tk.X, pady=10)
        file_frame.columnconfigure(1, weight=1)

        ttk.Label(file_frame, text="Instagram data export (.zip):").grid(row=0, column=0, sticky=tk.W, pady=6)
        ttk.Entry(file_frame, textvariable=self.zip_path, width=50).grid(row=0, column=1, padx=10, pady=6, sticky=(tk.W, tk.E))
        ttk.Button(file_frame, text="Choose File...", style="Secondary.TButton", command=self.browse_zip).grid(row=0, column=2, padx=10, pady=6)

        # Date range the export was requested with. A limited range only
        # includes followers gained inside it, which corrupts Non-Followers.
        ttk.Label(file_frame, text="Date range of this export:").grid(row=1, column=0, sticky=tk.W, pady=6)
        range_frame = ttk.Frame(file_frame)
        range_frame.grid(row=1, column=1, columnspan=2, sticky=tk.W, padx=10, pady=6)
        ttk.Radiobutton(range_frame, text="All time", value="all", variable=self.range_mode,
                        command=self._on_range_mode).pack(side=tk.LEFT)
        ttk.Radiobutton(range_frame, text="Custom  From", value="custom", variable=self.range_mode,
                        command=self._on_range_mode).pack(side=tk.LEFT, padx=(12, 4))
        self.from_entry = ttk.Entry(range_frame, textvariable=self.range_from, width=11)
        self.from_entry.pack(side=tk.LEFT)
        ttk.Label(range_frame, text="  To").pack(side=tk.LEFT, padx=(0, 4))
        self.to_entry = ttk.Entry(range_frame, textvariable=self.range_to, width=11)
        self.to_entry.pack(side=tk.LEFT)
        ttk.Label(range_frame, text="  (dd/mm/yyyy)", foreground="#86868B").pack(side=tk.LEFT)

        ttk.Label(file_frame, text="Earlier all-time export (optional):").grid(row=2, column=0, sticky=tk.W, pady=6)
        self.earlier_entry = ttk.Entry(file_frame, textvariable=self.earlier_zip_path, width=50)
        self.earlier_entry.grid(row=2, column=1, padx=10, pady=6, sticky=(tk.W, tk.E))
        self.earlier_button = ttk.Button(file_frame, text="Choose File...", style="Secondary.TButton",
                                         command=self.browse_earlier_zip)
        self.earlier_button.grid(row=2, column=2, padx=10, pady=6)

        ttk.Label(file_frame,
                  text="Custom range? Add an earlier all-time export so followers from before the From date are counted.",
                  foreground="#86868B").grid(row=3, column=0, columnspan=3, sticky=tk.W)
        ttk.Label(file_frame,
                  text="Please download HTML files (not JSON) from Instagram's 'Download Your Information' page",
                  foreground="#FF3B30").grid(row=4, column=0, columnspan=3, sticky=tk.W, pady=6)

        button_frame = ttk.Frame(file_frame)
        button_frame.grid(row=5, column=0, columnspan=3, pady=10)
        ttk.Button(button_frame, text="Import Data", command=self.import_data).pack()

        self._on_range_mode()

    def _on_range_mode(self):
        state = "normal" if self.range_mode.get() == "custom" else "disabled"
        for widget in (self.from_entry, self.to_entry, self.earlier_entry, self.earlier_button):
            widget.configure(state=state)

    def browse_zip(self):
        """Browse for Instagram data zip file."""
        file_path = filedialog.askopenfilename(
            title="Select Instagram Data Export",
            filetypes=[("ZIP files", "*.zip")]
        )
        if file_path:
            self.zip_path.set(file_path)
            # Instagram puts the export date in the file name; use it as the To date.
            export_date = export_date_from_filename(file_path)
            if export_date:
                self.range_to.set(export_date.strftime("%d/%m/%Y"))
            logger.info(f"Selected zip file: {file_path}")

    def browse_earlier_zip(self):
        file_path = filedialog.askopenfilename(
            title="Select an earlier all-time Instagram export",
            filetypes=[("ZIP files", "*.zip")]
        )
        if file_path:
            self.earlier_zip_path.set(file_path)

    @staticmethod
    def _parse_user_date(text):
        return datetime.strptime(text.strip(), "%d/%m/%Y").date()

    def import_data(self):
        """Validate inputs on the UI thread, then process in the background."""
        if not self.zip_path.get():
            messagebox.showerror("Error", "Please select an Instagram data export ZIP file")
            return

        range_start = None
        if self.range_mode.get() == "custom":
            try:
                range_start = self._parse_user_date(self.range_from.get())
                range_end = self._parse_user_date(self.range_to.get()) if self.range_to.get().strip() else None
            except ValueError:
                messagebox.showerror("Error", "Enter dates as dd/mm/yyyy, e.g. 29/11/2025")
                return
            if range_end and range_end < range_start:
                messagebox.showerror("Error", "The To date is before the From date")
                return

        earlier_zip = self.earlier_zip_path.get().strip() if range_start else ""
        if earlier_zip and not os.path.exists(earlier_zip):
            messagebox.showerror("Error", f"Earlier export not found:\n{earlier_zip}")
            return

        threading.Thread(target=self._process_data,
                         args=(self.zip_path.get(), range_start, earlier_zip),
                         daemon=True).start()

    @staticmethod
    def _follower_files(connections_dir):
        # Large accounts get followers split across followers_1.html, followers_2.html, ...
        def number(path):
            match = re.search(r"followers_(\d+)\.html$", path)
            return int(match.group(1)) if match else 0
        return sorted(glob.glob(os.path.join(connections_dir, "followers_*.html")), key=number)

    def _process_data(self, zip_path, range_start, earlier_zip):
        """Background process to extract and parse Instagram data."""
        # Fresh folder per import: reusing one folder left files from older
        # exports behind, which then got parsed as if they were current.
        work_dir = tempfile.mkdtemp(prefix="instagram_manager_")
        try:
            parser = self.data_parser
            parser.reset()
            self.status_var.set("Extracting zip file...")
            self.progress_var.set(10)

            extract_dir = os.path.join(work_dir, "main")
            if not parser.extract_zip(zip_path, extract_dir):
                self.root.after(0, lambda: messagebox.showerror("Error", "Failed to extract ZIP file"))
                self.status_var.set("Error extracting data")
                return

            connections_dir = os.path.join(extract_dir, "connections", "followers_and_following")
            if not os.path.isdir(connections_dir):
                self.root.after(0, lambda: messagebox.showerror(
                    "Error", "No followers data found in this ZIP.\n\n"
                             "Make sure it's an HTML export that includes 'Followers and following'."))
                self.status_var.set("No followers data found")
                return

            self.progress_var.set(30)
            self.status_var.set("Processing follow requests...")
            for name, parse in (("follow_requests_you've_received.html", parser.parse_follow_requests),
                                ("pending_follow_requests.html", parser.parse_pending_sent_requests)):
                path = os.path.join(connections_dir, name)
                if os.path.exists(path):
                    parse(path)
                else:
                    logger.warning(f"Not in this export: {name}")

            self.progress_var.set(50)
            self.status_var.set("Processing followers...")
            follower_files = self._follower_files(connections_dir)
            if follower_files:
                parser.parse_followers(follower_files)
            else:
                logger.warning(f"No followers files found in: {connections_dir}")

            self.progress_var.set(60)
            self.status_var.set("Processing following...")
            following_path = os.path.join(connections_dir, "following.html")
            if os.path.exists(following_path):
                parser.parse_following(following_path)
            else:
                logger.warning(f"Following file not found: {following_path}")

            warnings = []
            if earlier_zip:
                self.progress_var.set(75)
                self.status_var.set("Adding followers from earlier export...")
                warnings += self._merge_earlier_export(earlier_zip, range_start, os.path.join(work_dir, "earlier"))
            elif range_start:
                warnings.append(
                    f"This export only lists people who followed you from {range_start:%d/%m/%Y} onward.\n\n"
                    "Anyone who followed you before that will wrongly appear in Non-Followers.\n\n"
                    "Fix: add an earlier all-time export, or re-download with Date range: All time.")
            elif parser.looks_partial():
                warnings.append(
                    f"Your oldest follower in this export is from {parser.oldest_follower_date():%d/%m/%Y}, "
                    "much later than the accounts you follow. The export was probably made with a limited "
                    "date range, so Non-Followers will include people who do follow you.\n\n"
                    "Fix: choose Custom and add an earlier all-time export, or re-download with Date range: All time.")

            self.progress_var.set(90)
            self.status_var.set("Finding non-followers...")
            parser.find_non_followers()

            self.progress_var.set(100)
            self.status_var.set("Data processing complete" + (" (see warning)" if warnings else ""))
            self.root.after(0, lambda: self._finish_import(warnings))

        except Exception as e:
            logger.error(f"Error processing data: {e}", exc_info=True)
            self.root.after(0, lambda: messagebox.showerror("Error", f"Failed to process data: {str(e)}"))
            self.status_var.set("Error processing data")
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    def _merge_earlier_export(self, earlier_zip, range_start, extract_dir):
        """Merge followers from an earlier export. Returns warning messages about coverage gaps."""
        warnings = []
        earlier = InstagramDataParser()
        if not earlier.extract_zip(earlier_zip, extract_dir):
            return ["Could not open the earlier export ZIP, so it was not used."]

        connections_dir = os.path.join(extract_dir, "connections", "followers_and_following")
        follower_files = self._follower_files(connections_dir)
        if not follower_files:
            return ["The earlier export has no followers files, so it was not used."]
        earlier.parse_followers(follower_files)
        following_path = os.path.join(connections_dir, "following.html")
        if os.path.exists(following_path):
            earlier.parse_following(following_path)

        if earlier.looks_partial():
            warnings.append("The earlier export also looks like a limited date range, so some "
                            "followers may still be missing. Use an all-time export there.")

        earlier_end = export_date_from_filename(earlier_zip)
        if earlier_end and earlier_end < range_start - timedelta(days=1):
            warnings.append(
                f"The earlier export ends {earlier_end:%d/%m/%Y} but this one starts {range_start:%d/%m/%Y}. "
                "People who followed you in between are missing and will show as Non-Followers.")

        before = len(self.data_parser.followers)
        self.data_parser.merge_followers(earlier.followers)
        logger.info(f"Merged {len(self.data_parser.followers) - before} followers from {earlier_zip}")
        return warnings

    def _finish_import(self, warnings):
        self.update_ui()
        for message in warnings:
            messagebox.showwarning("Check your export's date range", message)

    def update_ui(self):
        """Update all UI elements with the parsed data."""
        self.requests_view.update_view()
        self.pending_requests_view.update_view()
        self.non_followers_view.update_view()
        
        # Select the first tab
        self.notebook.select(0)