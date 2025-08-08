"""
Multi-Modal Understanding GUI
============================

Cross-platform GUI for semantic search, content exploration, and multi-modal analysis.
Follows Auriel AI design system with violet theme and dark mode.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import json
import threading
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable
import logging
from datetime import datetime
import webbrowser
from PIL import Image, ImageTk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np

# Configure matplotlib for dark theme
plt.style.use('dark_background')

logger = logging.getLogger(__name__)


class VioletTheme:
    """Violet theme colors following Auriel AI design system."""
    
    # Primary violet colors (HSL)
    VIOLET_50 = "#fdfcfe"
    VIOLET_100 = "#faf8ff" 
    VIOLET_200 = "#f3f1ff"
    VIOLET_300 = "#e9e5ff"
    VIOLET_400 = "#d1c4ff"
    VIOLET_500 = "#8B5CF6"  # Primary brand color
    VIOLET_600 = "#7C3AED"
    VIOLET_700 = "#6D28D9"
    VIOLET_800 = "#5B21B6"
    VIOLET_900 = "#4C1D95"
    
    # Critical purple for negative metrics
    CRITICAL_PURPLE = "#B794F6"
    CRITICAL_PURPLE_DARK = "#9F7AEA"
    CRITICAL_PURPLE_LIGHT = "#E9D8FD"
    
    # Neutral colors (dark theme)
    NEUTRAL_50 = "#FFFFFF"   # Text primary
    NEUTRAL_100 = "#F7FAFC"
    NEUTRAL_200 = "#EDF2F7"
    NEUTRAL_300 = "#E2E8F0"
    NEUTRAL_400 = "#CBD5E0"  # Text secondary
    NEUTRAL_500 = "#A0AEC0"
    NEUTRAL_600 = "#718096"
    NEUTRAL_700 = "#4A5568"  # Borders
    NEUTRAL_800 = "#2D3748"
    NEUTRAL_850 = "#1F1F1F"  # Card background
    NEUTRAL_900 = "#1A202C"
    NEUTRAL_950 = "#0A0A0A"  # Background
    
    # Status colors
    SUCCESS_500 = "#22C55E"
    DANGER_500 = "#EF4444"
    WARNING_500 = "#F59E0B"
    INFO_500 = "#3B82F6"


class MultiModalGUI:
    """Main GUI application for multi-modal understanding."""
    
    def __init__(self, engine=None):
        """
        Initialize the multi-modal understanding GUI.
        
        Args:
            engine: MultiModalUnderstandingEngine instance
        """
        self.engine = engine
        self.setup_logging()
        
        # Initialize main window
        self.root = tk.Tk()
        self.root.title("Auriel AI - Multi-Modal Understanding System")
        self.root.geometry("1400x900")
        self.root.configure(bg=VioletTheme.NEUTRAL_950)
        
        # Configure style
        self.setup_styles()
        
        # Initialize variables
        self.current_content = None
        self.analysis_results = {}
        self.search_results = []
        
        # Create GUI components
        self.create_menu_bar()
        self.create_main_interface()
        
        logger.info("Multi-Modal GUI initialized")
    
    def setup_logging(self):
        """Setup logging for GUI operations."""
        log_handler = logging.StreamHandler()
        log_handler.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        log_handler.setFormatter(formatter)
        logger.addHandler(log_handler)
        logger.setLevel(logging.INFO)
    
    def setup_styles(self):
        """Setup custom styles following the design system."""
        style = ttk.Style()
        
        # Configure dark theme styles
        style.theme_use('clam')
        
        # Main frame styles
        style.configure('Main.TFrame', background=VioletTheme.NEUTRAL_950)
        style.configure('Card.TFrame', background=VioletTheme.NEUTRAL_850, relief='flat', borderwidth=1)
        style.configure('Sidebar.TFrame', background=VioletTheme.NEUTRAL_900)
        
        # Button styles (violet theme)
        style.configure('Violet.TButton',
                       background=VioletTheme.VIOLET_500,
                       foreground=VioletTheme.NEUTRAL_50,
                       font=('Inter', 10, 'bold'),
                       borderwidth=0,
                       focuscolor='none')
        
        style.map('Violet.TButton',
                 background=[('active', VioletTheme.VIOLET_600),
                           ('pressed', VioletTheme.VIOLET_700)])
        
        style.configure('Secondary.TButton',
                       background=VioletTheme.NEUTRAL_800,
                       foreground=VioletTheme.NEUTRAL_50,
                       font=('Inter', 10),
                       borderwidth=1,
                       relief='solid',
                       focuscolor='none')
        
        # Label styles
        style.configure('Title.TLabel',
                       background=VioletTheme.NEUTRAL_950,
                       foreground=VioletTheme.NEUTRAL_50,
                       font=('Inter', 16, 'bold'))
        
        style.configure('Heading.TLabel',
                       background=VioletTheme.NEUTRAL_950,
                       foreground=VioletTheme.NEUTRAL_50,
                       font=('Inter', 12, 'bold'))
        
        style.configure('Body.TLabel',
                       background=VioletTheme.NEUTRAL_950,
                       foreground=VioletTheme.NEUTRAL_400,
                       font=('Inter', 10))
        
        style.configure('Card.TLabel',
                       background=VioletTheme.NEUTRAL_850,
                       foreground=VioletTheme.NEUTRAL_50,
                       font=('Inter', 10))
        
        # Entry and text widget styles
        style.configure('Violet.TEntry',
                       fieldbackground=VioletTheme.NEUTRAL_800,
                       foreground=VioletTheme.NEUTRAL_50,
                       bordercolor=VioletTheme.NEUTRAL_700,
                       insertcolor=VioletTheme.VIOLET_500,
                       font=('Inter', 10))
        
        # Notebook styles
        style.configure('TNotebook', background=VioletTheme.NEUTRAL_950, borderwidth=0)
        style.configure('TNotebook.Tab',
                       background=VioletTheme.NEUTRAL_800,
                       foreground=VioletTheme.NEUTRAL_400,
                       padding=[12, 8],
                       font=('Inter', 10))
        
        style.map('TNotebook.Tab',
                 background=[('selected', VioletTheme.VIOLET_500)],
                 foreground=[('selected', VioletTheme.NEUTRAL_50)])
        
        # Treeview styles for results
        style.configure('Results.Treeview',
                       background=VioletTheme.NEUTRAL_850,
                       foreground=VioletTheme.NEUTRAL_50,
                       fieldbackground=VioletTheme.NEUTRAL_850,
                       font=('Inter', 9))
        
        style.configure('Results.Treeview.Heading',
                       background=VioletTheme.NEUTRAL_800,
                       foreground=VioletTheme.NEUTRAL_50,
                       font=('Inter', 10, 'bold'))
    
    def create_menu_bar(self):
        """Create the main menu bar."""
        menubar = tk.Menu(self.root, bg=VioletTheme.NEUTRAL_900, fg=VioletTheme.NEUTRAL_50)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0, bg=VioletTheme.NEUTRAL_900, fg=VioletTheme.NEUTRAL_50)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Import Content...", command=self.import_content)
        file_menu.add_command(label="Export Results...", command=self.export_results)
        file_menu.add_separator()
        file_menu.add_command(label="Load Index...", command=self.load_index)
        file_menu.add_command(label="Save Index...", command=self.save_index)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0, bg=VioletTheme.NEUTRAL_900, fg=VioletTheme.NEUTRAL_50)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="Batch Process...", command=self.batch_process)
        tools_menu.add_command(label="System Statistics", command=self.show_statistics)
        tools_menu.add_command(label="Clear Cache", command=self.clear_cache)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0, bg=VioletTheme.NEUTRAL_900, fg=VioletTheme.NEUTRAL_50)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="User Guide", command=self.show_user_guide)
        help_menu.add_command(label="API Documentation", command=self.show_api_docs)
        help_menu.add_command(label="About", command=self.show_about)
    
    def create_main_interface(self):
        """Create the main interface layout."""
        # Main container
        main_frame = ttk.Frame(self.root, style='Main.TFrame')
        main_frame.pack(fill='both', expand=True, padx=8, pady=8)
        
        # Create sidebar and main content area
        sidebar_frame = ttk.Frame(main_frame, style='Sidebar.TFrame', width=300)
        sidebar_frame.pack(side='left', fill='y', padx=(0, 8))
        sidebar_frame.pack_propagate(False)
        
        content_frame = ttk.Frame(main_frame, style='Main.TFrame')\n        content_frame.pack(side='right', fill='both', expand=True)
        
        # Create sidebar content
        self.create_sidebar(sidebar_frame)
        
        # Create main content area with tabs
        self.create_content_area(content_frame)
    
    def create_sidebar(self, parent):
        """Create the sidebar with search and content management."""
        # Title
        title_label = ttk.Label(parent, text="Multi-Modal Search", style='Title.TLabel')
        title_label.pack(anchor='w', padx=16, pady=(16, 8))
        
        # Search section
        search_frame = ttk.LabelFrame(parent, text="Semantic Search", style='Card.TFrame')
        search_frame.pack(fill='x', padx=16, pady=8)
        
        # Query type selection
        query_type_frame = ttk.Frame(search_frame)
        query_type_frame.pack(fill='x', padx=12, pady=8)
        
        ttk.Label(query_type_frame, text="Query Type:", style='Card.TLabel').pack(anchor='w')
        
        self.query_type_var = tk.StringVar(value='text')
        query_type_combo = ttk.Combobox(query_type_frame, textvariable=self.query_type_var,
                                       values=['text', 'image', 'video'], state='readonly')
        query_type_combo.pack(fill='x', pady=(4, 0))
        query_type_combo.bind('<<ComboboxSelected>>', self.on_query_type_change)
        
        # Search input
        self.search_input_frame = ttk.Frame(search_frame)
        self.search_input_frame.pack(fill='x', padx=12, pady=8)
        
        self.create_text_search_input()  # Default to text search
        
        # Search button
        search_btn = ttk.Button(search_frame, text="🔍 Search", style='Violet.TButton',
                               command=self.perform_search)
        search_btn.pack(fill='x', padx=12, pady=(0, 12))
        
        # Content ingestion section
        ingest_frame = ttk.LabelFrame(parent, text="Content Ingestion", style='Card.TFrame')
        ingest_frame.pack(fill='x', padx=16, pady=8)
        
        ingest_btn = ttk.Button(ingest_frame, text="📁 Add Content", style='Secondary.TButton',
                               command=self.add_content)
        ingest_btn.pack(fill='x', padx=12, pady=12)
        
        # Content filter section
        filter_frame = ttk.LabelFrame(parent, text="Filters", style='Card.TFrame')
        filter_frame.pack(fill='x', padx=16, pady=8)
        
        # Content type filter
        ttk.Label(filter_frame, text="Content Type:", style='Card.TLabel').pack(anchor='w', padx=12, pady=(8, 4))
        self.content_type_var = tk.StringVar(value='all')
        content_type_combo = ttk.Combobox(filter_frame, textvariable=self.content_type_var,
                                         values=['all', 'image', 'video', 'text'], state='readonly')
        content_type_combo.pack(fill='x', padx=12, pady=(0, 8))
        
        # Category filter
        ttk.Label(filter_frame, text="Category:", style='Card.TLabel').pack(anchor='w', padx=12, pady=(4, 4))
        self.category_var = tk.StringVar(value='all')
        category_combo = ttk.Combobox(filter_frame, textvariable=self.category_var,
                                     values=['all', 'entertainment', 'educational', 'tutorial', 'lifestyle'],
                                     state='readonly')
        category_combo.pack(fill='x', padx=12, pady=(0, 12))
        
        # Status section
        status_frame = ttk.LabelFrame(parent, text="System Status", style='Card.TFrame')
        status_frame.pack(fill='x', padx=16, pady=8)
        
        self.status_label = ttk.Label(status_frame, text="Ready", style='Card.TLabel')
        self.status_label.pack(anchor='w', padx=12, pady=12)
    
    def create_text_search_input(self):
        """Create text search input widget."""
        # Clear existing widgets
        for widget in self.search_input_frame.winfo_children():
            widget.destroy()
        
        ttk.Label(self.search_input_frame, text="Search Query:", style='Card.TLabel').pack(anchor='w')
        self.search_entry = ttk.Entry(self.search_input_frame, style='Violet.TEntry')
        self.search_entry.pack(fill='x', pady=(4, 0))
        self.search_entry.bind('<Return>', lambda e: self.perform_search())
    
    def create_file_search_input(self, file_types):
        """Create file search input widget."""
        # Clear existing widgets
        for widget in self.search_input_frame.winfo_children():
            widget.destroy()
        
        ttk.Label(self.search_input_frame, text="Select File:", style='Card.TLabel').pack(anchor='w')
        
        file_frame = ttk.Frame(self.search_input_frame)
        file_frame.pack(fill='x', pady=(4, 0))
        
        self.file_path_var = tk.StringVar()
        file_entry = ttk.Entry(file_frame, textvariable=self.file_path_var, 
                              state='readonly', style='Violet.TEntry')
        file_entry.pack(side='left', fill='x', expand=True)
        
        browse_btn = ttk.Button(file_frame, text="Browse...", style='Secondary.TButton',
                               command=lambda: self.browse_file(file_types))
        browse_btn.pack(side='right', padx=(4, 0))
    
    def create_content_area(self, parent):
        """Create the main content area with tabs."""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(parent)
        self.notebook.pack(fill='both', expand=True)
        
        # Search Results tab
        self.create_search_results_tab()
        
        # Content Analysis tab
        self.create_analysis_tab()
        
        # Relationship Analysis tab
        self.create_relationship_tab()
        
        # Classification tab
        self.create_classification_tab()
        
        # Content Explorer tab
        self.create_explorer_tab()
    
    def create_search_results_tab(self):
        """Create search results tab."""
        tab_frame = ttk.Frame(self.notebook, style='Main.TFrame')
        self.notebook.add(tab_frame, text="🔍 Search Results")
        
        # Results header
        header_frame = ttk.Frame(tab_frame, style='Card.TFrame')
        header_frame.pack(fill='x', padx=16, pady=(16, 8))
        
        ttk.Label(header_frame, text="Search Results", style='Heading.TLabel').pack(side='left', padx=16, pady=12)
        
        self.results_count_label = ttk.Label(header_frame, text="0 results", style='Body.TLabel')
        self.results_count_label.pack(side='right', padx=16, pady=12)
        
        # Results treeview
        results_frame = ttk.Frame(tab_frame, style='Main.TFrame')
        results_frame.pack(fill='both', expand=True, padx=16, pady=(0, 16))
        
        # Create treeview with scrollbars
        tree_frame = ttk.Frame(results_frame)
        tree_frame.pack(fill='both', expand=True)
        
        self.results_tree = ttk.Treeview(tree_frame, style='Results.Treeview',
                                        columns=('Type', 'Similarity', 'Category', 'Summary'),
                                        show='tree headings')
        
        # Configure columns
        self.results_tree.column('#0', width=200, minwidth=150)
        self.results_tree.column('Type', width=80, minwidth=60)
        self.results_tree.column('Similarity', width=100, minwidth=80)
        self.results_tree.column('Category', width=120, minwidth=100)
        self.results_tree.column('Summary', width=300, minwidth=200)
        
        # Configure headings
        self.results_tree.heading('#0', text='Content ID', anchor='w')
        self.results_tree.heading('Type', text='Type', anchor='center')
        self.results_tree.heading('Similarity', text='Similarity', anchor='center')
        self.results_tree.heading('Category', text='Category', anchor='w')
        self.results_tree.heading('Summary', text='Summary', anchor='w')
        
        # Add scrollbars
        v_scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=self.results_tree.yview)
        h_scrollbar = ttk.Scrollbar(tree_frame, orient='horizontal', command=self.results_tree.xview)
        
        self.results_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack treeview and scrollbars
        self.results_tree.pack(side='left', fill='both', expand=True)
        v_scrollbar.pack(side='right', fill='y')
        h_scrollbar.pack(side='bottom', fill='x')
        
        # Bind double-click to view details
        self.results_tree.bind('<Double-1>', self.view_result_details)
    
    def create_analysis_tab(self):
        """Create semantic analysis tab."""
        tab_frame = ttk.Frame(self.notebook, style='Main.TFrame')
        self.notebook.add(tab_frame, text="🧠 Semantic Analysis")
        
        # Create scrollable frame
        canvas = tk.Canvas(tab_frame, bg=VioletTheme.NEUTRAL_950)
        scrollbar = ttk.Scrollbar(tab_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas, style='Main.TFrame')
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Analysis sections
        self.create_category_analysis_section(scrollable_frame)
        self.create_themes_analysis_section(scrollable_frame)
        self.create_emotions_analysis_section(scrollable_frame)
        self.create_concepts_analysis_section(scrollable_frame)
        self.create_engagement_analysis_section(scrollable_frame)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def create_relationship_tab(self):
        """Create visual-text relationship analysis tab."""
        tab_frame = ttk.Frame(self.notebook, style='Main.TFrame')
        self.notebook.add(tab_frame, text="🔗 Relationships")
        
        # Relationship analysis content will be populated dynamically
        self.relationship_content = ttk.Frame(tab_frame, style='Main.TFrame')
        self.relationship_content.pack(fill='both', expand=True, padx=16, pady=16)
        
        # Default message
        default_label = ttk.Label(self.relationship_content, 
                                 text="Select content with text description to view relationship analysis",
                                 style='Body.TLabel')
        default_label.pack(expand=True)
    
    def create_classification_tab(self):
        """Create classification results tab."""
        tab_frame = ttk.Frame(self.notebook, style='Main.TFrame')
        self.notebook.add(tab_frame, text="🏷️ Classification")
        
        # Classification content will be populated dynamically
        self.classification_content = ttk.Frame(tab_frame, style='Main.TFrame')
        self.classification_content.pack(fill='both', expand=True, padx=16, pady=16)
        
        # Default message
        default_label = ttk.Label(self.classification_content,
                                 text="Select content to view classification results",
                                 style='Body.TLabel')
        default_label.pack(expand=True)
    
    def create_explorer_tab(self):
        """Create content explorer tab."""
        tab_frame = ttk.Frame(self.notebook, style='Main.TFrame')
        self.notebook.add(tab_frame, text="🗂️ Content Explorer")
        
        # Content explorer functionality
        explorer_frame = ttk.Frame(tab_frame, style='Main.TFrame')
        explorer_frame.pack(fill='both', expand=True, padx=16, pady=16)
        
        # Content statistics
        stats_frame = ttk.LabelFrame(explorer_frame, text="Content Statistics", style='Card.TFrame')
        stats_frame.pack(fill='x', pady=(0, 16))
        
        self.stats_text = tk.Text(stats_frame, height=10, bg=VioletTheme.NEUTRAL_850,
                                 fg=VioletTheme.NEUTRAL_50, font=('Inter', 10),
                                 wrap='word', state='disabled')
        self.stats_text.pack(fill='both', expand=True, padx=12, pady=12)
        
        # Refresh stats button
        refresh_btn = ttk.Button(stats_frame, text="🔄 Refresh Statistics", 
                               style='Secondary.TButton', command=self.refresh_statistics)
        refresh_btn.pack(anchor='e', padx=12, pady=(0, 12))
    
    def create_category_analysis_section(self, parent):
        """Create category analysis section."""
        section_frame = ttk.LabelFrame(parent, text="Content Categorization", style='Card.TFrame')
        section_frame.pack(fill='x', padx=16, pady=8)
        
        self.category_content = ttk.Frame(section_frame, style='Card.TFrame')
        self.category_content.pack(fill='x', padx=12, pady=12)
        
        # Default content
        ttk.Label(self.category_content, text="No content analyzed yet", 
                 style='Card.TLabel').pack()
    
    def create_themes_analysis_section(self, parent):
        """Create themes analysis section."""
        section_frame = ttk.LabelFrame(parent, text="Detected Themes", style='Card.TFrame')
        section_frame.pack(fill='x', padx=16, pady=8)
        
        self.themes_content = ttk.Frame(section_frame, style='Card.TFrame')
        self.themes_content.pack(fill='x', padx=12, pady=12)
        
        # Default content
        ttk.Label(self.themes_content, text="No themes detected yet", 
                 style='Card.TLabel').pack()
    
    def create_emotions_analysis_section(self, parent):
        """Create emotions analysis section.""" 
        section_frame = ttk.LabelFrame(parent, text="Emotional Analysis", style='Card.TFrame')
        section_frame.pack(fill='x', padx=16, pady=8)
        
        self.emotions_content = ttk.Frame(section_frame, style='Card.TFrame')
        self.emotions_content.pack(fill='x', padx=12, pady=12)
        
        # Default content
        ttk.Label(self.emotions_content, text="No emotional analysis yet", 
                 style='Card.TLabel').pack()
    
    def create_concepts_analysis_section(self, parent):
        """Create concepts analysis section."""
        section_frame = ttk.LabelFrame(parent, text="Key Concepts", style='Card.TFrame')
        section_frame.pack(fill='x', padx=16, pady=8)
        
        self.concepts_content = ttk.Frame(section_frame, style='Card.TFrame')
        self.concepts_content.pack(fill='x', padx=12, pady=12)
        
        # Default content
        ttk.Label(self.concepts_content, text="No concepts extracted yet", 
                 style='Card.TLabel').pack()
    
    def create_engagement_analysis_section(self, parent):
        """Create engagement analysis section."""
        section_frame = ttk.LabelFrame(parent, text="Engagement Prediction", style='Card.TFrame')
        section_frame.pack(fill='x', padx=16, pady=8)
        
        self.engagement_content = ttk.Frame(section_frame, style='Card.TFrame')
        self.engagement_content.pack(fill='x', padx=12, pady=12)
        
        # Default content
        ttk.Label(self.engagement_content, text="No engagement analysis yet", 
                 style='Card.TLabel').pack()
    
    # Event handlers
    
    def on_query_type_change(self, event=None):
        """Handle query type change."""
        query_type = self.query_type_var.get()
        
        if query_type == 'text':
            self.create_text_search_input()
        elif query_type == 'image':
            self.create_file_search_input([("Image files", "*.jpg *.jpeg *.png *.bmp *.tiff")])
        elif query_type == 'video':
            self.create_file_search_input([("Video files", "*.mp4 *.avi *.mov *.wmv *.flv")])
    
    def browse_file(self, file_types):
        """Browse for file."""
        filename = filedialog.askopenfilename(
            title=f"Select {self.query_type_var.get()} file",
            filetypes=file_types + [("All files", "*.*")]
        )
        if filename:
            self.file_path_var.set(filename)
    
    def perform_search(self):
        """Perform semantic search."""
        if not self.engine:
            messagebox.showerror("Error", "Multi-modal engine not available")
            return
        
        query_type = self.query_type_var.get()
        
        try:
            if query_type == 'text':
                query = self.search_entry.get().strip()
                if not query:
                    messagebox.showwarning("Warning", "Please enter a search query")
                    return
            else:
                query = self.file_path_var.get()
                if not query:
                    messagebox.showwarning("Warning", "Please select a file")
                    return
            
            # Update status
            self.status_label.config(text="Searching...")
            self.root.update()
            
            # Perform search in background thread
            def search_thread():
                try:
                    # Get filter values
                    content_types = None if self.content_type_var.get() == 'all' else [self.content_type_var.get()]
                    category_filter = None if self.category_var.get() == 'all' else self.category_var.get()
                    
                    # Perform search
                    results = self.engine.search_content(
                        query=query,
                        query_type=query_type,
                        content_types=content_types,
                        top_k=50,
                        category_filter=category_filter
                    )
                    
                    # Update results in main thread
                    self.root.after(0, self.update_search_results, results)
                    
                except Exception as e:
                    logger.error(f"Search failed: {e}")
                    self.root.after(0, self.show_error, f"Search failed: {str(e)}")
                
                finally:
                    self.root.after(0, self.update_status, "Ready")
            
            threading.Thread(target=search_thread, daemon=True).start()
            
        except Exception as e:
            self.show_error(f"Search error: {str(e)}")
            self.status_label.config(text="Ready")
    
    def update_search_results(self, results):
        """Update search results display."""
        # Clear existing results
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        
        self.search_results = results
        
        # Populate results
        for result in results:
            # Format similarity score as percentage
            similarity_pct = f"{result.similarity_score:.1%}"
            
            # Get category from metadata
            category = result.metadata.get('category', 'Unknown')
            
            # Create summary
            summary = f"Type: {result.content_type.title()}"
            if 'description' in result.metadata:
                summary = result.metadata['description'][:50] + "..."
            
            # Insert into treeview
            self.results_tree.insert('', 'end',
                                   text=result.content_id,
                                   values=(result.content_type.title(),
                                         similarity_pct,
                                         category.title(),
                                         summary))
        
        # Update count
        self.results_count_label.config(text=f"{len(results)} results")
        
        # Switch to results tab
        self.notebook.select(0)
    
    def view_result_details(self, event):
        """View details of selected result."""
        selection = self.results_tree.selection()
        if not selection:
            return
        
        item = self.results_tree.item(selection[0])
        content_id = item['text']
        
        # Find the result
        result = None
        for r in self.search_results:
            if r.content_id == content_id:
                result = r
                break
        
        if not result:
            return
        
        # Analyze content if not already analyzed
        if content_id not in self.analysis_results:
            self.analyze_content(content_id)
        else:
            self.display_analysis_results(content_id)
    
    def analyze_content(self, content_id):
        """Analyze content and display results."""
        if not self.engine:
            messagebox.showerror("Error", "Multi-modal engine not available")
            return
        
        self.status_label.config(text=f"Analyzing {content_id}...")
        self.root.update()
        
        def analyze_thread():
            try:
                result = self.engine.analyze_content(content_id)
                self.analysis_results[content_id] = result
                
                # Update UI in main thread
                self.root.after(0, self.display_analysis_results, content_id)
                
            except Exception as e:
                logger.error(f"Analysis failed: {e}")
                self.root.after(0, self.show_error, f"Analysis failed: {str(e)}")
            
            finally:
                self.root.after(0, self.update_status, "Ready")
        
        threading.Thread(target=analyze_thread, daemon=True).start()
    
    def display_analysis_results(self, content_id):
        """Display analysis results."""
        if content_id not in self.analysis_results:
            return
        
        result = self.analysis_results[content_id]
        
        # Update category analysis
        self.update_category_display(result.semantic_analysis)
        
        # Update themes
        self.update_themes_display(result.semantic_analysis)
        
        # Update emotions
        self.update_emotions_display(result.semantic_analysis)
        
        # Update concepts
        self.update_concepts_display(result.semantic_analysis)
        
        # Update engagement
        self.update_engagement_display(result.semantic_analysis)
        
        # Update classification
        self.update_classification_display(result.classification_result)
        
        # Update relationship analysis
        if result.relationship_analysis:
            self.update_relationship_display(result.relationship_analysis)
        
        # Switch to analysis tab
        self.notebook.select(1)
    
    def update_category_display(self, semantic_result):
        """Update category analysis display."""
        # Clear existing content
        for widget in self.category_content.winfo_children():
            widget.destroy()
        
        if not semantic_result:
            ttk.Label(self.category_content, text="No analysis available", 
                     style='Card.TLabel').pack()
            return
        
        # Primary category
        category_frame = ttk.Frame(self.category_content, style='Card.TFrame')
        category_frame.pack(fill='x', pady=4)
        
        ttk.Label(category_frame, text="Primary Category:", style='Card.TLabel').pack(side='left')
        
        category_label = ttk.Label(category_frame, 
                                  text=f"{semantic_result.primary_category.title()} ({semantic_result.category_confidence:.1%})",
                                  style='Card.TLabel', foreground=VioletTheme.VIOLET_400)
        category_label.pack(side='right')
        
        # Complexity score
        complexity_frame = ttk.Frame(self.category_content, style='Card.TFrame')
        complexity_frame.pack(fill='x', pady=4)
        
        ttk.Label(complexity_frame, text="Complexity Score:", style='Card.TLabel').pack(side='left')
        
        complexity_label = ttk.Label(complexity_frame, 
                                    text=f"{semantic_result.complexity_score:.2f}",
                                    style='Card.TLabel')
        complexity_label.pack(side='right')
    
    def update_themes_display(self, semantic_result):
        """Update themes display."""
        # Clear existing content
        for widget in self.themes_content.winfo_children():
            widget.destroy()
        
        if not semantic_result or not semantic_result.themes:
            ttk.Label(self.themes_content, text="No themes detected", 
                     style='Card.TLabel').pack()
            return
        
        for theme, confidence in semantic_result.themes[:5]:  # Top 5 themes
            theme_frame = ttk.Frame(self.themes_content, style='Card.TFrame')
            theme_frame.pack(fill='x', pady=2)
            
            ttk.Label(theme_frame, text=theme.replace('_', ' ').title(), 
                     style='Card.TLabel').pack(side='left')
            
            confidence_label = ttk.Label(theme_frame, text=f"{confidence:.1%}", 
                                        style='Card.TLabel', 
                                        foreground=VioletTheme.VIOLET_400)
            confidence_label.pack(side='right')
            
            # Progress bar for confidence
            progress = ttk.Progressbar(theme_frame, length=100, mode='determinate')
            progress.pack(side='right', padx=(8, 16))
            progress['value'] = confidence * 100
    
    def update_emotions_display(self, semantic_result):
        """Update emotions display."""
        # Clear existing content
        for widget in self.emotions_content.winfo_children():
            widget.destroy()
        
        if not semantic_result or not semantic_result.emotions:
            ttk.Label(self.emotions_content, text="No emotions detected", 
                     style='Card.TLabel').pack()
            return
        
        for emotion, confidence in semantic_result.emotions:
            emotion_frame = ttk.Frame(self.emotions_content, style='Card.TFrame')
            emotion_frame.pack(fill='x', pady=2)
            
            # Emotion icons
            emotion_icons = {
                'joy': '😊', 'sadness': '😢', 'anger': '😠', 'fear': '😨',
                'surprise': '😲', 'disgust': '🤢', 'anticipation': '🤗', 'trust': '🤝'
            }
            
            icon = emotion_icons.get(emotion, '😐')
            ttk.Label(emotion_frame, text=f"{icon} {emotion.title()}", 
                     style='Card.TLabel').pack(side='left')
            
            confidence_label = ttk.Label(emotion_frame, text=f"{confidence:.1%}", 
                                        style='Card.TLabel', 
                                        foreground=VioletTheme.VIOLET_400)
            confidence_label.pack(side='right')
    
    def update_concepts_display(self, semantic_result):
        """Update concepts display."""
        # Clear existing content
        for widget in self.concepts_content.winfo_children():
            widget.destroy()
        
        if not semantic_result or not semantic_result.concepts:
            ttk.Label(self.concepts_content, text="No concepts extracted", 
                     style='Card.TLabel').pack()
            return
        
        # Create tag-like display for concepts
        concepts_text = ", ".join([concept for concept, conf in semantic_result.concepts[:10] 
                                  if conf > 0.3])
        
        concepts_label = ttk.Label(self.concepts_content, text=concepts_text, 
                                  style='Card.TLabel', wraplength=400)
        concepts_label.pack(anchor='w')
    
    def update_engagement_display(self, semantic_result):
        """Update engagement prediction display."""
        # Clear existing content
        for widget in self.engagement_content.winfo_children():
            widget.destroy()
        
        if not semantic_result:
            ttk.Label(self.engagement_content, text="No engagement analysis available", 
                     style='Card.TLabel').pack()
            return
        
        # Engagement score
        engagement_frame = ttk.Frame(self.engagement_content, style='Card.TFrame')
        engagement_frame.pack(fill='x', pady=4)
        
        ttk.Label(engagement_frame, text="Engagement Prediction:", style='Card.TLabel').pack(side='left')
        
        engagement_score = semantic_result.engagement_prediction
        score_color = VioletTheme.SUCCESS_500 if engagement_score > 0.7 else VioletTheme.WARNING_500
        
        score_label = ttk.Label(engagement_frame, text=f"{engagement_score:.1%}",
                               style='Card.TLabel', foreground=score_color)
        score_label.pack(side='right')
        
        # Progress bar
        progress = ttk.Progressbar(engagement_frame, length=200, mode='determinate')
        progress.pack(side='right', padx=(8, 16))
        progress['value'] = engagement_score * 100
    
    def update_classification_display(self, classification_result):
        """Update classification display."""
        # Clear existing content
        for widget in self.classification_content.winfo_children():
            widget.destroy()
        
        if not classification_result:
            ttk.Label(self.classification_content, text="No classification results available", 
                     style='Body.TLabel').pack()
            return
        
        # Classification header
        header_frame = ttk.Frame(self.classification_content, style='Card.TFrame')
        header_frame.pack(fill='x', pady=16)
        
        ttk.Label(header_frame, text="Content Classification", style='Heading.TLabel').pack(anchor='w')
        
        # Top prediction
        top_frame = ttk.LabelFrame(self.classification_content, text="Primary Classification", style='Card.TFrame')
        top_frame.pack(fill='x', pady=8)
        
        primary_frame = ttk.Frame(top_frame, style='Card.TFrame')
        primary_frame.pack(fill='x', padx=12, pady=12)
        
        ttk.Label(primary_frame, text=f"🏷️ {classification_result.top_prediction.replace('_', ' ').title()}", 
                 style='Card.TLabel', font=('Inter', 12, 'bold')).pack(side='left')
        
        conf_label = ttk.Label(primary_frame, text=f"{classification_result.top_confidence:.1%}", 
                              style='Card.TLabel', foreground=VioletTheme.VIOLET_400,
                              font=('Inter', 12, 'bold'))
        conf_label.pack(side='right')
        
        # All predictions
        if len(classification_result.predictions) > 1:
            all_frame = ttk.LabelFrame(self.classification_content, text="All Predictions", style='Card.TFrame')
            all_frame.pack(fill='x', pady=8)
            
            for class_name, confidence in classification_result.predictions:
                pred_frame = ttk.Frame(all_frame, style='Card.TFrame')
                pred_frame.pack(fill='x', padx=12, pady=4)
                
                ttk.Label(pred_frame, text=class_name.replace('_', ' ').title(), 
                         style='Card.TLabel').pack(side='left')
                
                ttk.Label(pred_frame, text=f"{confidence:.1%}", 
                         style='Card.TLabel', foreground=VioletTheme.VIOLET_400).pack(side='right')
                
                # Progress bar
                progress = ttk.Progressbar(pred_frame, length=150, mode='determinate')
                progress.pack(side='right', padx=(8, 16))
                progress['value'] = confidence * 100
    
    def update_relationship_display(self, relationship_result):
        """Update relationship analysis display."""
        # Clear existing content
        for widget in self.relationship_content.winfo_children():
            widget.destroy()
        
        if not relationship_result:
            ttk.Label(self.relationship_content, text="No relationship analysis available", 
                     style='Body.TLabel').pack()
            return
        
        # Relationship header
        header_frame = ttk.Frame(self.relationship_content, style='Card.TFrame')
        header_frame.pack(fill='x', pady=16)
        
        ttk.Label(header_frame, text="Visual-Text Relationship Analysis", style='Heading.TLabel').pack(anchor='w')
        
        # Relationship type
        type_frame = ttk.LabelFrame(self.relationship_content, text="Relationship Type", style='Card.TFrame')
        type_frame.pack(fill='x', pady=8)
        
        type_label = ttk.Label(type_frame, text=relationship_result.relationship_type.replace('_', ' ').title(),
                              style='Card.TLabel', font=('Inter', 12, 'bold'),
                              foreground=VioletTheme.VIOLET_400)
        type_label.pack(padx=12, pady=12)
        
        # Scores
        scores_frame = ttk.LabelFrame(self.relationship_content, text="Analysis Scores", style='Card.TFrame')
        scores_frame.pack(fill='x', pady=8)
        
        scores = [
            ("Coherence", relationship_result.visual_text_coherence),
            ("Semantic Alignment", relationship_result.semantic_alignment),
            ("Complementarity", relationship_result.complementarity_score),
            ("Contradiction", relationship_result.contradiction_score)
        ]
        
        for score_name, score_value in scores:
            score_frame = ttk.Frame(scores_frame, style='Card.TFrame')
            score_frame.pack(fill='x', padx=12, pady=4)
            
            ttk.Label(score_frame, text=f"{score_name}:", style='Card.TLabel').pack(side='left')
            
            score_color = VioletTheme.SUCCESS_500 if score_value > 0.7 else VioletTheme.WARNING_500
            if score_name == "Contradiction":
                score_color = VioletTheme.DANGER_500 if score_value > 0.3 else VioletTheme.SUCCESS_500
            
            score_label = ttk.Label(score_frame, text=f"{score_value:.1%}",
                                   style='Card.TLabel', foreground=score_color)
            score_label.pack(side='right')
            
            progress = ttk.Progressbar(score_frame, length=150, mode='determinate')
            progress.pack(side='right', padx=(8, 16))
            progress['value'] = score_value * 100
        
        # Key alignments
        if relationship_result.key_alignments:
            alignments_frame = ttk.LabelFrame(self.relationship_content, text="Key Alignments", style='Card.TFrame')
            alignments_frame.pack(fill='x', pady=8)
            
            for visual_concept, text_concept, alignment_score in relationship_result.key_alignments[:5]:
                align_frame = ttk.Frame(alignments_frame, style='Card.TFrame')
                align_frame.pack(fill='x', padx=12, pady=2)
                
                ttk.Label(align_frame, text=f"{visual_concept} ↔ {text_concept}", 
                         style='Card.TLabel').pack(side='left')
                
                ttk.Label(align_frame, text=f"{alignment_score:.1%}", 
                         style='Card.TLabel', foreground=VioletTheme.VIOLET_400).pack(side='right')
    
    def add_content(self):
        """Add new content to the system."""
        if not self.engine:
            messagebox.showerror("Error", "Multi-modal engine not available")
            return
        
        # Content ingestion dialog
        dialog = ContentIngestionDialog(self.root, self.engine)
        result = dialog.show()
        
        if result:
            self.status_label.config(text="Content added successfully")
            # Refresh statistics
            self.refresh_statistics()
    
    def batch_process(self):
        """Open batch processing dialog."""
        if not self.engine:
            messagebox.showerror("Error", "Multi-modal engine not available")
            return
        
        messagebox.showinfo("Info", "Batch processing dialog not implemented yet")
    
    def show_statistics(self):
        """Show system statistics."""
        if not self.engine:
            messagebox.showerror("Error", "Multi-modal engine not available")
            return
        
        self.refresh_statistics()
        self.notebook.select(4)  # Switch to explorer tab
    
    def refresh_statistics(self):
        """Refresh system statistics."""
        if not self.engine:
            return
        
        try:
            stats = self.engine.get_system_statistics()
            
            # Format statistics
            stats_text = self.format_statistics(stats)
            
            # Update statistics display
            self.stats_text.config(state='normal')
            self.stats_text.delete(1.0, tk.END)
            self.stats_text.insert(1.0, stats_text)
            self.stats_text.config(state='disabled')
            
        except Exception as e:
            logger.error(f"Failed to refresh statistics: {e}")
    
    def format_statistics(self, stats):
        """Format statistics for display."""
        lines = []
        lines.append("🗂️ CONTENT STATISTICS")
        lines.append("=" * 50)
        lines.append(f"Total Content Ingested: {stats.get('total_content_ingested', 0)}")
        lines.append(f"Total Analyzed: {stats.get('total_analyzed', 0)}")
        lines.append("")
        
        # Search engine stats
        search_stats = stats.get('search_engine_stats', {})
        if search_stats:
            lines.append("🔍 SEARCH ENGINE")
            lines.append("-" * 30)
            lines.append(f"Content by Type: {search_stats.get('content_by_type', {})}")
            lines.append(f"Categories: {list(search_stats.get('categories', {}).keys())}")
            lines.append(f"Embedding Dimension: {search_stats.get('embedding_dimension', 0)}")
            lines.append("")
        
        # Semantic insights
        semantic_insights = stats.get('semantic_insights', {})
        if semantic_insights:
            lines.append("🧠 SEMANTIC INSIGHTS")
            lines.append("-" * 30)
            lines.append(f"Average Complexity: {semantic_insights.get('average_complexity', 0):.2f}")
            lines.append(f"Average Engagement: {semantic_insights.get('average_engagement_potential', 0):.2f}")
            
            top_categories = semantic_insights.get('category_distribution', {})
            if top_categories:
                lines.append(f"Top Categories: {dict(list(top_categories.items())[:5])}")
            
            top_themes = semantic_insights.get('top_themes', {})
            if top_themes:
                lines.append(f"Top Themes: {dict(list(top_themes.items())[:5])}")
            
            lines.append("")
        
        # Classification stats
        classification_stats = stats.get('classification_stats', {})
        if classification_stats:
            lines.append("🏷️ CLASSIFICATION")
            lines.append("-" * 30)
            lines.append(f"Total Classified: {classification_stats.get('total_classified', 0)}")
            lines.append(f"Average Confidence: {classification_stats.get('average_confidence', 0):.1%}")
            
            pred_dist = classification_stats.get('prediction_distribution', {})
            if pred_dist:
                lines.append(f"Prediction Distribution: {dict(list(pred_dist.items())[:5])}")
            
            lines.append("")
        
        # System config
        system_config = stats.get('system_config', {})
        if system_config:
            lines.append("⚙️ SYSTEM CONFIGURATION")
            lines.append("-" * 30)
            lines.append(f"Parallel Processing: {system_config.get('parallel_processing', False)}")
            lines.append(f"Max Workers: {system_config.get('max_workers', 0)}")
            lines.append(f"Caching Enabled: {system_config.get('caching_enabled', False)}")
        
        return "\n".join(lines)
    
    def clear_cache(self):
        """Clear system cache."""
        if messagebox.askyesno("Confirm", "Clear all cached analysis results?"):
            self.analysis_results.clear()
            if self.engine:
                # Clear engine caches (would need to implement in engine)
                pass
            self.status_label.config(text="Cache cleared")
    
    def import_content(self):
        """Import content from file."""
        messagebox.showinfo("Info", "Content import not implemented yet")
    
    def export_results(self):
        """Export analysis results."""
        if not self.analysis_results:
            messagebox.showwarning("Warning", "No analysis results to export")
            return
        
        filename = filedialog.asksaveasfilename(
            title="Export Analysis Results",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename and self.engine:
            try:
                self.engine.export_analysis_results(filename, list(self.analysis_results.keys()))
                messagebox.showinfo("Success", f"Results exported to {filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Export failed: {str(e)}")
    
    def load_index(self):
        """Load search index from file."""
        filename = filedialog.askopenfilename(
            title="Load Search Index",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename and self.engine:
            try:
                self.engine.load_search_index(filename)
                messagebox.showinfo("Success", "Search index loaded successfully")
                self.refresh_statistics()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load index: {str(e)}")
    
    def save_index(self):
        """Save search index to file."""
        filename = filedialog.asksaveasfilename(
            title="Save Search Index",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename and self.engine:
            try:
                self.engine.save_search_index(filename)
                messagebox.showinfo("Success", f"Search index saved to {filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save index: {str(e)}")
    
    def show_user_guide(self):
        """Show user guide."""
        messagebox.showinfo("User Guide", 
                           "Multi-Modal Understanding System\n\n"
                           "1. Add content using the 'Add Content' button\n"
                           "2. Search for content using text, image, or video queries\n"
                           "3. View detailed analysis results in the tabs\n"
                           "4. Export results for further analysis\n\n"
                           "For more information, visit the documentation.")
    
    def show_api_docs(self):
        """Show API documentation."""
        if self.engine:
            endpoints = self.engine.get_api_endpoints()
            
            # Create API docs window
            docs_window = tk.Toplevel(self.root)
            docs_window.title("API Documentation")
            docs_window.geometry("800x600")
            docs_window.configure(bg=VioletTheme.NEUTRAL_950)
            
            # Scrollable text widget
            text_widget = scrolledtext.ScrolledText(docs_window, 
                                                   bg=VioletTheme.NEUTRAL_850,
                                                   fg=VioletTheme.NEUTRAL_50,
                                                   font=('Consolas', 10))
            text_widget.pack(fill='both', expand=True, padx=16, pady=16)
            
            # Format API documentation
            docs_text = "Multi-Modal Understanding API Endpoints\n"
            docs_text += "=" * 50 + "\n\n"
            
            for endpoint_name, endpoint_info in endpoints.items():
                docs_text += f"{endpoint_info['method']} {endpoint_info['path']}\n"
                docs_text += f"Description: {endpoint_info['description']}\n"
                docs_text += f"Parameters: {endpoint_info['parameters']}\n"
                docs_text += f"Returns: {endpoint_info['returns']}\n"
                docs_text += "-" * 50 + "\n\n"
            
            text_widget.insert(1.0, docs_text)
            text_widget.config(state='disabled')
    
    def show_about(self):
        """Show about dialog."""
        about_text = ("Auriel AI - Multi-Modal Understanding System\n\n"
                     "Version 1.0.0\n"
                     "Built with CLIP vision-language models\n\n"
                     "Features:\n"
                     "• Semantic content analysis\n"
                     "• Cross-modal search\n"
                     "• Zero-shot classification\n"
                     "• Visual-text relationship analysis\n\n"
                     "© 2025 Auriel AI")
        
        messagebox.showinfo("About", about_text)
    
    def update_status(self, status):
        """Update status label."""
        self.status_label.config(text=status)
    
    def show_error(self, message):
        """Show error message."""
        messagebox.showerror("Error", message)
        logger.error(message)
    
    def run(self):
        """Run the GUI application."""
        logger.info("Starting Multi-Modal Understanding GUI")
        self.root.mainloop()


class ContentIngestionDialog:
    """Dialog for content ingestion."""
    
    def __init__(self, parent, engine):
        self.parent = parent
        self.engine = engine
        self.result = None
        
        # Create dialog window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Add Content")
        self.dialog.geometry("500x400")
        self.dialog.configure(bg=VioletTheme.NEUTRAL_950)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center dialog
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (400 // 2)
        self.dialog.geometry(f"500x400+{x}+{y}")
        
        self.create_dialog_content()
    
    def create_dialog_content(self):
        """Create dialog content."""
        # Title
        title_label = ttk.Label(self.dialog, text="Add New Content", style='Heading.TLabel')
        title_label.pack(pady=(16, 8))
        
        # Content ID
        id_frame = ttk.Frame(self.dialog, style='Main.TFrame')
        id_frame.pack(fill='x', padx=16, pady=8)
        
        ttk.Label(id_frame, text="Content ID:", style='Body.TLabel').pack(anchor='w')
        self.content_id_var = tk.StringVar()
        id_entry = ttk.Entry(id_frame, textvariable=self.content_id_var, style='Violet.TEntry')
        id_entry.pack(fill='x', pady=(4, 0))
        
        # Content type
        type_frame = ttk.Frame(self.dialog, style='Main.TFrame')
        type_frame.pack(fill='x', padx=16, pady=8)
        
        ttk.Label(type_frame, text="Content Type:", style='Body.TLabel').pack(anchor='w')
        self.content_type_var = tk.StringVar(value='text')
        type_combo = ttk.Combobox(type_frame, textvariable=self.content_type_var,
                                 values=['text', 'image', 'video'], state='readonly')
        type_combo.pack(fill='x', pady=(4, 0))
        type_combo.bind('<<ComboboxSelected>>', self.on_type_change)
        
        # Content input
        self.content_frame = ttk.Frame(self.dialog, style='Main.TFrame')
        self.content_frame.pack(fill='both', expand=True, padx=16, pady=8)
        
        self.create_text_input()  # Default to text input
        
        # Text description
        desc_frame = ttk.Frame(self.dialog, style='Main.TFrame')
        desc_frame.pack(fill='x', padx=16, pady=8)
        
        ttk.Label(desc_frame, text="Text Description (Optional):", style='Body.TLabel').pack(anchor='w')
        self.description_var = tk.StringVar()
        desc_entry = ttk.Entry(desc_frame, textvariable=self.description_var, style='Violet.TEntry')
        desc_entry.pack(fill='x', pady=(4, 0))
        
        # Buttons
        button_frame = ttk.Frame(self.dialog, style='Main.TFrame')
        button_frame.pack(fill='x', padx=16, pady=16)
        
        cancel_btn = ttk.Button(button_frame, text="Cancel", style='Secondary.TButton',
                               command=self.cancel)
        cancel_btn.pack(side='right', padx=(8, 0))
        
        add_btn = ttk.Button(button_frame, text="Add Content", style='Violet.TButton',
                            command=self.add_content)
        add_btn.pack(side='right')
    
    def create_text_input(self):
        """Create text input widget."""
        # Clear existing widgets
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        
        ttk.Label(self.content_frame, text="Content Text:", style='Body.TLabel').pack(anchor='w')
        
        self.text_widget = tk.Text(self.content_frame, height=6, 
                                  bg=VioletTheme.NEUTRAL_850, fg=VioletTheme.NEUTRAL_50,
                                  font=('Inter', 10), wrap='word')
        self.text_widget.pack(fill='both', expand=True, pady=(4, 0))
    
    def create_file_input(self):
        """Create file input widget."""
        # Clear existing widgets
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        
        ttk.Label(self.content_frame, text="Content File:", style='Body.TLabel').pack(anchor='w')
        
        file_frame = ttk.Frame(self.content_frame, style='Main.TFrame')
        file_frame.pack(fill='x', pady=(4, 0))
        
        self.file_path_var = tk.StringVar()
        file_entry = ttk.Entry(file_frame, textvariable=self.file_path_var, 
                              state='readonly', style='Violet.TEntry')
        file_entry.pack(side='left', fill='x', expand=True)
        
        content_type = self.content_type_var.get()
        if content_type == 'image':
            file_types = [("Image files", "*.jpg *.jpeg *.png *.bmp *.tiff")]
        else:  # video
            file_types = [("Video files", "*.mp4 *.avi *.mov *.wmv *.flv")]
        
        browse_btn = ttk.Button(file_frame, text="Browse...", style='Secondary.TButton',
                               command=lambda: self.browse_file(file_types))
        browse_btn.pack(side='right', padx=(4, 0))
    
    def on_type_change(self, event=None):
        """Handle content type change."""
        content_type = self.content_type_var.get()
        
        if content_type == 'text':
            self.create_text_input()
        else:
            self.create_file_input()
    
    def browse_file(self, file_types):
        """Browse for file."""
        filename = filedialog.askopenfilename(
            title=f"Select {self.content_type_var.get()} file",
            filetypes=file_types + [("All files", "*.*")]
        )
        if filename:
            self.file_path_var.set(filename)
    
    def add_content(self):
        """Add content to the system."""
        content_id = self.content_id_var.get().strip()
        if not content_id:
            messagebox.showwarning("Warning", "Please enter a content ID")
            return
        
        content_type = self.content_type_var.get()
        
        if content_type == 'text':
            content_data = self.text_widget.get(1.0, tk.END).strip()
            if not content_data:
                messagebox.showwarning("Warning", "Please enter content text")
                return
        else:
            content_data = self.file_path_var.get()
            if not content_data:
                messagebox.showwarning("Warning", "Please select a file")
                return
        
        text_description = self.description_var.get().strip()
        
        try:
            # Add content to engine
            result = self.engine.ingest_content(
                content_id=content_id,
                content_data=content_data,
                content_type=content_type,
                text_description=text_description if text_description else None,
                auto_analyze=True
            )
            
            self.result = result
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to add content: {str(e)}")
    
    def cancel(self):
        """Cancel dialog."""
        self.dialog.destroy()
    
    def show(self):
        """Show dialog and return result."""
        self.dialog.wait_window()
        return self.result


def main():
    """Main function to run the GUI."""
    # For testing without the actual engine
    app = MultiModalGUI(engine=None)
    app.run()


if __name__ == "__main__":
    main()