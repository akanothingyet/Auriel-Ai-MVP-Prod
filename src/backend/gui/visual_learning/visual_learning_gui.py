"""
Visual Learning GUI
==================

Main GUI interface for the Visual Learning System with cross-platform support.
Provides intuitive controls for visual analysis, optimization, and real-time feedback
across desktop and mobile platforms.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import customtkinter as ctk
from typing import Dict, List, Any, Optional, Callable
import numpy as np
import cv2
from PIL import Image, ImageTk
import asyncio
import threading
import json
import os
from datetime import datetime
import logging

# Import visual learning system
from ...agents.ai_ml.visual_learning import IntelligentVisualLearningSystem

logger = logging.getLogger(__name__)


class VisualLearningGUI:
    """Main GUI interface for Visual Learning System."""
    
    def __init__(self, master: Optional[tk.Tk] = None):
        """Initialize the Visual Learning GUI."""
        
        # Create main window if not provided
        if master is None:
            ctk.set_appearance_mode("dark")
            ctk.set_default_color_theme("blue")
            self.root = ctk.CTk()
            self.root.title("Auriel AI - Visual Learning System")
            self.root.geometry("1400x900")
        else:
            self.root = master
        
        # Initialize visual learning system
        self.visual_system = IntelligentVisualLearningSystem()
        
        # GUI state
        self.current_video_frames = []
        self.current_analysis = {}
        self.optimization_results = {}
        self.is_processing = False
        
        # Settings
        self.settings = {
            'platform': 'general',
            'content_type': 'general',
            'optimization_level': 'standard',
            'auto_optimize': False,
            'show_preview': True
        }
        
        # Create GUI components
        self._create_main_interface()
        self._setup_event_handlers()
        
        logger.info("Visual Learning GUI initialized")
    
    def _create_main_interface(self):
        """Create the main GUI interface."""
        
        # Configure grid
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)
        
        # Create main frames
        self._create_sidebar()
        self._create_main_content()
        self._create_status_bar()
    
    def _create_sidebar(self):
        """Create sidebar with controls."""
        
        # Sidebar frame
        self.sidebar_frame = ctk.CTkFrame(self.root, width=300, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, rowspan=2, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(8, weight=1)
        
        # Title
        self.logo_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="Visual Learning",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))
        
        # Video input section
        self._create_input_section()
        
        # Platform selection
        self._create_platform_section()
        
        # Analysis controls
        self._create_analysis_section()
        
        # Optimization controls
        self._create_optimization_section()
        
        # Settings
        self._create_settings_section()
    
    def _create_input_section(self):
        """Create video input section."""
        
        # Input section label
        input_label = ctk.CTkLabel(
            self.sidebar_frame,
            text="Video Input",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        input_label.grid(row=1, column=0, padx=20, pady=(20, 5))
        
        # Load video button
        self.load_button = ctk.CTkButton(
            self.sidebar_frame,
            text="Load Video",
            command=self._load_video,
            height=40
        )
        self.load_button.grid(row=2, column=0, padx=20, pady=5, sticky="ew")
        
        # Camera capture button
        self.camera_button = ctk.CTkButton(
            self.sidebar_frame,
            text="Use Camera",
            command=self._start_camera,
            height=40
        )
        self.camera_button.grid(row=3, column=0, padx=20, pady=5, sticky="ew")
        
        # Video info label
        self.video_info_label = ctk.CTkLabel(
            self.sidebar_frame,
            text="No video loaded",
            font=ctk.CTkFont(size=12)
        )
        self.video_info_label.grid(row=4, column=0, padx=20, pady=5)
    
    def _create_platform_section(self):
        """Create platform selection section."""
        
        # Platform label
        platform_label = ctk.CTkLabel(
            self.sidebar_frame,
            text="Target Platform",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        platform_label.grid(row=5, column=0, padx=20, pady=(20, 5))
        
        # Platform dropdown
        self.platform_var = tk.StringVar(value="general")
        self.platform_dropdown = ctk.CTkOptionMenu(
            self.sidebar_frame,
            values=["general", "tiktok", "instagram", "youtube"],
            variable=self.platform_var,
            command=self._on_platform_change
        )
        self.platform_dropdown.grid(row=6, column=0, padx=20, pady=5, sticky="ew")
        
        # Content type dropdown
        content_label = ctk.CTkLabel(
            self.sidebar_frame,
            text="Content Type",
            font=ctk.CTkFont(size=14)
        )
        content_label.grid(row=7, column=0, padx=20, pady=(10, 2))
        
        self.content_var = tk.StringVar(value="general")
        self.content_dropdown = ctk.CTkOptionMenu(
            self.sidebar_frame,
            values=["general", "beauty", "food", "travel", "fitness", "tech", "gaming"],
            variable=self.content_var
        )
        self.content_dropdown.grid(row=8, column=0, padx=20, pady=5, sticky="ew")
    
    def _create_analysis_section(self):
        """Create analysis controls section."""
        
        # Analysis label
        analysis_label = ctk.CTkLabel(
            self.sidebar_frame,
            text="Analysis",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        analysis_label.grid(row=9, column=0, padx=20, pady=(20, 5))
        
        # Analyze button
        self.analyze_button = ctk.CTkButton(
            self.sidebar_frame,
            text="Analyze Video",
            command=self._analyze_video,
            height=40,
            fg_color="green",
            hover_color="dark green"
        )
        self.analyze_button.grid(row=10, column=0, padx=20, pady=5, sticky="ew")
        
        # Analysis level
        level_label = ctk.CTkLabel(
            self.sidebar_frame,
            text="Analysis Level",
            font=ctk.CTkFont(size=14)
        )
        level_label.grid(row=11, column=0, padx=20, pady=(10, 2))
        
        self.level_var = tk.StringVar(value="standard")
        self.level_dropdown = ctk.CTkOptionMenu(
            self.sidebar_frame,
            values=["basic", "standard", "comprehensive"],
            variable=self.level_var
        )
        self.level_dropdown.grid(row=12, column=0, padx=20, pady=5, sticky="ew")
    
    def _create_optimization_section(self):
        """Create optimization controls section."""
        
        # Optimization label
        opt_label = ctk.CTkLabel(
            self.sidebar_frame,
            text="Optimization",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        opt_label.grid(row=13, column=0, padx=20, pady=(20, 5))
        
        # Optimize button
        self.optimize_button = ctk.CTkButton(
            self.sidebar_frame,
            text="Optimize Video",
            command=self._optimize_video,
            height=40,
            fg_color="orange",
            hover_color="dark orange",
            state="disabled"
        )
        self.optimize_button.grid(row=14, column=0, padx=20, pady=5, sticky="ew")
        
        # Auto-optimize checkbox
        self.auto_optimize_var = tk.BooleanVar()
        self.auto_optimize_check = ctk.CTkCheckBox(
            self.sidebar_frame,
            text="Auto-optimize",
            variable=self.auto_optimize_var
        )
        self.auto_optimize_check.grid(row=15, column=0, padx=20, pady=5)
    
    def _create_settings_section(self):
        """Create settings section."""
        
        # Settings label
        settings_label = ctk.CTkLabel(
            self.sidebar_frame,
            text="Settings",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        settings_label.grid(row=16, column=0, padx=20, pady=(20, 5))
        
        # Show preview checkbox
        self.preview_var = tk.BooleanVar(value=True)
        self.preview_check = ctk.CTkCheckBox(
            self.sidebar_frame,
            text="Show Preview",
            variable=self.preview_var
        )
        self.preview_check.grid(row=17, column=0, padx=20, pady=5)
        
        # Export results button
        self.export_button = ctk.CTkButton(
            self.sidebar_frame,
            text="Export Results",
            command=self._export_results,
            height=35,
            state="disabled"
        )
        self.export_button.grid(row=18, column=0, padx=20, pady=(10, 20), sticky="ew")
    
    def _create_main_content(self):
        """Create main content area."""
        
        # Main content frame
        self.main_frame = ctk.CTkFrame(self.root)
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(1, weight=1)
        
        # Create tabview
        self.tabview = ctk.CTkTabview(self.main_frame, width=800, height=600)
        self.tabview.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        
        # Add tabs
        self.tabview.add("Preview")
        self.tabview.add("Analysis")
        self.tabview.add("Optimization")
        self.tabview.add("Performance")
        
        # Create tab content
        self._create_preview_tab()
        self._create_analysis_tab()
        self._create_optimization_tab()
        self._create_performance_tab()
    
    def _create_preview_tab(self):
        """Create video preview tab."""
        
        preview_frame = self.tabview.tab("Preview")
        preview_frame.grid_columnconfigure(0, weight=1)
        preview_frame.grid_rowconfigure(0, weight=1)
        
        # Video canvas
        self.video_canvas = tk.Canvas(
            preview_frame,
            bg="black",
            width=640,
            height=480
        )
        self.video_canvas.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        
        # Video controls frame
        controls_frame = ctk.CTkFrame(preview_frame)
        controls_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 20))
        
        # Play/pause button
        self.play_button = ctk.CTkButton(
            controls_frame,
            text="Play",
            command=self._toggle_playback,
            width=80
        )
        self.play_button.grid(row=0, column=0, padx=10, pady=10)
        
        # Progress slider
        self.progress_var = tk.DoubleVar()
        self.progress_slider = ctk.CTkSlider(
            controls_frame,
            from_=0,
            to=100,
            variable=self.progress_var,
            command=self._on_progress_change
        )
        self.progress_slider.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        controls_frame.grid_columnconfigure(1, weight=1)
        
        # Frame info label
        self.frame_info_label = ctk.CTkLabel(
            controls_frame,
            text="Frame: 0/0"
        )
        self.frame_info_label.grid(row=0, column=2, padx=10, pady=10)
    
    def _create_analysis_tab(self):
        """Create analysis results tab."""
        
        analysis_frame = self.tabview.tab("Analysis")
        analysis_frame.grid_columnconfigure(0, weight=1)
        analysis_frame.grid_rowconfigure(0, weight=1)
        
        # Create scrollable frame
        self.analysis_scroll = ctk.CTkScrollableFrame(analysis_frame)
        self.analysis_scroll.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        
        # Analysis content will be populated dynamically
        self.analysis_content_frame = self.analysis_scroll
    
    def _create_optimization_tab(self):
        """Create optimization tab."""
        
        opt_frame = self.tabview.tab("Optimization")
        opt_frame.grid_columnconfigure(0, weight=1)
        opt_frame.grid_rowconfigure(0, weight=1)
        
        # Create scrollable frame
        self.optimization_scroll = ctk.CTkScrollableFrame(opt_frame)
        self.optimization_scroll.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        
        # Optimization content will be populated dynamically
        self.optimization_content_frame = self.optimization_scroll
    
    def _create_performance_tab(self):
        """Create performance prediction tab."""
        
        perf_frame = self.tabview.tab("Performance")
        perf_frame.grid_columnconfigure(0, weight=1)
        perf_frame.grid_rowconfigure(0, weight=1)
        
        # Create scrollable frame
        self.performance_scroll = ctk.CTkScrollableFrame(perf_frame)
        self.performance_scroll.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        
        # Performance content will be populated dynamically
        self.performance_content_frame = self.performance_scroll
    
    def _create_status_bar(self):
        """Create status bar."""
        
        self.status_frame = ctk.CTkFrame(self.root, height=30)
        self.status_frame.grid(row=1, column=1, sticky="ew", padx=20, pady=(0, 20))
        
        # Status label
        self.status_label = ctk.CTkLabel(
            self.status_frame,
            text="Ready",
            font=ctk.CTkFont(size=12)
        )
        self.status_label.grid(row=0, column=0, padx=10, pady=5, sticky="w")
        
        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(self.status_frame)
        self.progress_bar.grid(row=0, column=1, padx=10, pady=5, sticky="ew")
        self.progress_bar.set(0)
        self.status_frame.grid_columnconfigure(1, weight=1)
    
    def _setup_event_handlers(self):
        """Setup event handlers."""
        
        # Window close handler
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        
        # Keyboard shortcuts
        self.root.bind("<Control-o>", lambda e: self._load_video())
        self.root.bind("<Control-a>", lambda e: self._analyze_video())
        self.root.bind("<Control-s>", lambda e: self._export_results())
    
    def _load_video(self):
        """Load video file."""
        
        file_path = filedialog.askopenfilename(
            title="Select Video File",
            filetypes=[
                ("Video files", "*.mp4 *.avi *.mov *.mkv"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            self._update_status("Loading video...")
            threading.Thread(target=self._load_video_async, args=(file_path,)).start()
    
    def _load_video_async(self, file_path: str):
        """Load video asynchronously."""
        
        try:
            # Load video frames
            cap = cv2.VideoCapture(file_path)
            frames = []
            
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            for i in range(min(frame_count, 300)):  # Limit to 300 frames
                ret, frame = cap.read()
                if not ret:
                    break
                frames.append(frame)
                
                # Update progress
                progress = (i + 1) / min(frame_count, 300)
                self.root.after(0, lambda p=progress: self.progress_bar.set(p))
            
            cap.release()
            
            if frames:
                self.current_video_frames = frames
                
                # Update UI
                self.root.after(0, self._on_video_loaded, file_path, len(frames), fps)
            else:
                self.root.after(0, lambda: self._update_status("Failed to load video"))
                
        except Exception as e:
            logger.error(f"Error loading video: {e}")
            self.root.after(0, lambda: self._update_status(f"Error: {e}"))
    
    def _on_video_loaded(self, file_path: str, frame_count: int, fps: float):
        """Handle video loaded event."""
        
        # Update video info
        filename = os.path.basename(file_path)
        duration = frame_count / fps if fps > 0 else 0
        
        info_text = f"{filename}\n{frame_count} frames\n{duration:.1f}s"
        self.video_info_label.configure(text=info_text)
        
        # Enable analyze button
        self.analyze_button.configure(state="normal")
        
        # Show first frame
        if self.current_video_frames:
            self._display_frame(self.current_video_frames[0])
        
        # Update progress slider
        self.progress_slider.configure(to=frame_count - 1)
        
        self._update_status(f"Loaded {frame_count} frames")
        self.progress_bar.set(0)
    
    def _start_camera(self):
        """Start camera capture."""
        
        try:
            # Simple camera capture (would be enhanced for production)
            cap = cv2.VideoCapture(0)
            
            if not cap.isOpened():
                messagebox.showerror("Error", "Could not open camera")
                return
            
            # Capture a few frames for demo
            frames = []
            for _ in range(30):  # Capture 1 second at 30fps
                ret, frame = cap.read()
                if ret:
                    frames.append(frame)
            
            cap.release()
            
            if frames:
                self.current_video_frames = frames
                self._on_video_loaded("Camera", len(frames), 30.0)
            
        except Exception as e:
            logger.error(f"Camera error: {e}")
            messagebox.showerror("Error", f"Camera error: {e}")
    
    def _analyze_video(self):
        """Analyze the loaded video."""
        
        if not self.current_video_frames:
            messagebox.showwarning("Warning", "Please load a video first")
            return
        
        if self.is_processing:
            messagebox.showwarning("Warning", "Analysis already in progress")
            return
        
        self.is_processing = True
        self.analyze_button.configure(state="disabled")
        self._update_status("Analyzing video...")
        
        # Start analysis in separate thread
        threading.Thread(target=self._analyze_video_async).start()
    
    def _analyze_video_async(self):
        """Analyze video asynchronously."""
        
        try:
            # Get parameters
            platform = self.platform_var.get()
            content_type = self.content_var.get()
            optimization_level = self.level_var.get()
            
            # Create async function for analysis
            async def run_analysis():
                return await self.visual_system.analyze_and_optimize_video(
                    frames=self.current_video_frames,
                    platform=platform,
                    content_type=content_type,
                    optimization_level=optimization_level
                )
            
            # Run analysis
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Update progress periodically
            def update_progress():
                if self.is_processing:
                    current_progress = self.progress_bar.get()
                    new_progress = min(0.9, current_progress + 0.1)
                    self.progress_bar.set(new_progress)
                    self.root.after(1000, update_progress)
            
            self.root.after(0, update_progress)
            
            # Run analysis
            result = loop.run_until_complete(run_analysis())
            loop.close()
            
            self.current_analysis = result
            
            # Update UI
            self.root.after(0, self._on_analysis_complete)
            
        except Exception as e:
            logger.error(f"Analysis error: {e}")
            self.root.after(0, lambda: self._on_analysis_error(str(e)))
    
    def _on_analysis_complete(self):
        """Handle analysis completion."""
        
        self.is_processing = False
        self.analyze_button.configure(state="normal")
        self.optimize_button.configure(state="normal")
        self.export_button.configure(state="normal")
        
        # Update analysis tab
        self._update_analysis_display()
        
        # Switch to analysis tab
        self.tabview.set("Analysis")
        
        self._update_status("Analysis complete")
        self.progress_bar.set(1.0)
        
        # Auto-optimize if enabled
        if self.auto_optimize_var.get():
            self.root.after(1000, self._optimize_video)
    
    def _on_analysis_error(self, error_msg: str):
        """Handle analysis error."""
        
        self.is_processing = False
        self.analyze_button.configure(state="normal")
        
        self._update_status(f"Analysis failed: {error_msg}")
        self.progress_bar.set(0)
        
        messagebox.showerror("Analysis Error", f"Analysis failed:\n{error_msg}")
    
    def _optimize_video(self):
        """Optimize video based on analysis."""
        
        if not self.current_analysis:
            messagebox.showwarning("Warning", "Please analyze video first")
            return
        
        self._update_status("Applying optimizations...")
        
        # For now, just show optimization results
        # In a full implementation, this would apply the optimizations
        self._update_optimization_display()
        self.tabview.set("Optimization")
        
        self._update_status("Optimization complete")
    
    def _update_analysis_display(self):
        """Update analysis results display."""
        
        # Clear existing content
        for widget in self.analysis_content_frame.winfo_children():
            widget.destroy()
        
        if not self.current_analysis:
            return
        
        analysis = self.current_analysis
        
        # Analysis summary
        summary = analysis.get('analysis_summary', {})
        
        # Title
        title_label = ctk.CTkLabel(
            self.analysis_content_frame,
            text="Analysis Results",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        title_label.pack(pady=(0, 20))
        
        # Overall scores
        scores_frame = ctk.CTkFrame(self.analysis_content_frame)
        scores_frame.pack(fill="x", pady=10)
        
        scores_title = ctk.CTkLabel(
            scores_frame,
            text="Overall Scores",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        scores_title.pack(pady=10)
        
        # Create score bars
        scores = {
            "Quality Score": summary.get('overall_quality_score', 0.0),
            "Platform Compatibility": summary.get('platform_compatibility', 0.0),
            "Style Alignment": summary.get('style_alignment', 0.0),
            "Trend Alignment": summary.get('trend_alignment', 0.0)
        }
        
        for score_name, score_value in scores.items():
            self._create_score_bar(scores_frame, score_name, score_value)
        
        # Recommendations
        recommendations = analysis.get('optimization_recommendations', [])
        if recommendations:
            self._create_recommendations_section(recommendations)
        
        # Key insights
        strengths = summary.get('key_strengths', [])
        weaknesses = summary.get('key_weaknesses', [])
        
        if strengths or weaknesses:
            self._create_insights_section(strengths, weaknesses)
    
    def _create_score_bar(self, parent, name: str, value: float):
        """Create a score visualization bar."""
        
        score_frame = ctk.CTkFrame(parent)
        score_frame.pack(fill="x", padx=20, pady=5)
        
        # Score name
        name_label = ctk.CTkLabel(
            score_frame,
            text=name,
            font=ctk.CTkFont(size=14)
        )
        name_label.pack(side="left", padx=10, pady=5)
        
        # Score value
        value_label = ctk.CTkLabel(
            score_frame,
            text=f"{value:.1%}",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        value_label.pack(side="right", padx=10, pady=5)
        
        # Progress bar
        progress = ctk.CTkProgressBar(score_frame)
        progress.pack(side="right", padx=10, pady=5, fill="x", expand=True)
        progress.set(value)
        
        # Color based on score
        if value >= 0.8:
            progress.configure(progress_color="green")
        elif value >= 0.6:
            progress.configure(progress_color="orange")
        else:
            progress.configure(progress_color="red")
    
    def _create_recommendations_section(self, recommendations: List[Dict[str, Any]]):
        """Create recommendations section."""
        
        rec_frame = ctk.CTkFrame(self.analysis_content_frame)
        rec_frame.pack(fill="x", pady=10)
        
        rec_title = ctk.CTkLabel(
            rec_frame,
            text="Optimization Recommendations",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        rec_title.pack(pady=10)
        
        # Show top 5 recommendations
        for i, rec in enumerate(recommendations[:5]):
            rec_item_frame = ctk.CTkFrame(rec_frame)
            rec_item_frame.pack(fill="x", padx=20, pady=5)
            
            # Priority indicator
            priority = rec.get('priority', 'medium')
            priority_color = {
                'high': 'red',
                'medium': 'orange', 
                'low': 'gray'
            }.get(priority, 'gray')
            
            priority_label = ctk.CTkLabel(
                rec_item_frame,
                text=priority.upper(),
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color=priority_color
            )
            priority_label.pack(side="left", padx=5, pady=5)
            
            # Recommendation text
            rec_text = rec.get('description', 'No description')
            rec_label = ctk.CTkLabel(
                rec_item_frame,
                text=rec_text,
                font=ctk.CTkFont(size=12),
                wraplength=400
            )
            rec_label.pack(side="left", padx=10, pady=5, fill="x", expand=True)
            
            # Expected improvement
            improvement = rec.get('expected_improvement', 0.0)
            imp_label = ctk.CTkLabel(
                rec_item_frame,
                text=f"+{improvement:.1%}",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color="green"
            )
            imp_label.pack(side="right", padx=10, pady=5)
    
    def _create_insights_section(self, strengths: List[str], weaknesses: List[str]):
        """Create insights section."""
        
        insights_frame = ctk.CTkFrame(self.analysis_content_frame)
        insights_frame.pack(fill="x", pady=10)
        
        insights_title = ctk.CTkLabel(
            insights_frame,
            text="Key Insights",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        insights_title.pack(pady=10)
        
        # Strengths
        if strengths:
            strengths_label = ctk.CTkLabel(
                insights_frame,
                text="✓ Strengths:",
                font=ctk.CTkFont(size=14, weight="bold"),
                text_color="green"
            )
            strengths_label.pack(anchor="w", padx=20)
            
            for strength in strengths[:3]:
                strength_label = ctk.CTkLabel(
                    insights_frame,
                    text=f"  • {strength}",
                    font=ctk.CTkFont(size=12)
                )
                strength_label.pack(anchor="w", padx=40)
        
        # Weaknesses  
        if weaknesses:
            weaknesses_label = ctk.CTkLabel(
                insights_frame,
                text="⚠ Areas for Improvement:",
                font=ctk.CTkFont(size=14, weight="bold"),
                text_color="orange"
            )
            weaknesses_label.pack(anchor="w", padx=20, pady=(10, 0))
            
            for weakness in weaknesses[:3]:
                weakness_label = ctk.CTkLabel(
                    insights_frame,
                    text=f"  • {weakness}",
                    font=ctk.CTkFont(size=12)
                )
                weakness_label.pack(anchor="w", padx=40)
    
    def _update_optimization_display(self):
        """Update optimization results display."""
        
        # Clear existing content
        for widget in self.optimization_content_frame.winfo_children():
            widget.destroy()
        
        # Title
        title_label = ctk.CTkLabel(
            self.optimization_content_frame,
            text="Optimization Results",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        title_label.pack(pady=(0, 20))
        
        # Implementation guide
        if 'implementation_guide' in self.current_analysis:
            self._create_implementation_guide()
        
        # Performance predictions
        if 'performance_predictions' in self.current_analysis:
            self._create_performance_predictions()
    
    def _create_implementation_guide(self):
        """Create implementation guide section."""
        
        guide = self.current_analysis.get('implementation_guide', {})
        
        guide_frame = ctk.CTkFrame(self.optimization_content_frame)
        guide_frame.pack(fill="x", pady=10)
        
        guide_title = ctk.CTkLabel(
            guide_frame,
            text="Implementation Guide",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        guide_title.pack(pady=10)
        
        # Quick wins
        quick_wins = guide.get('quick_wins', [])
        if quick_wins:
            self._create_action_section(guide_frame, "Quick Wins (5-15 min)", quick_wins, "green")
        
        # Medium term
        medium_term = guide.get('medium_term_improvements', [])
        if medium_term:
            self._create_action_section(guide_frame, "Medium Term (30-60 min)", medium_term, "orange")
        
        # Advanced
        advanced = guide.get('advanced_optimizations', [])
        if advanced:
            self._create_action_section(guide_frame, "Advanced (2+ hours)", advanced, "red")
    
    def _create_action_section(self, parent, title: str, actions: List[Dict], color: str):
        """Create action section."""
        
        section_frame = ctk.CTkFrame(parent)
        section_frame.pack(fill="x", padx=20, pady=10)
        
        section_title = ctk.CTkLabel(
            section_frame,
            text=title,
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=color
        )
        section_title.pack(pady=5)
        
        for action in actions[:3]:
            action_frame = ctk.CTkFrame(section_frame)
            action_frame.pack(fill="x", padx=10, pady=2)
            
            action_text = action.get('action', 'No description')
            action_label = ctk.CTkLabel(
                action_frame,
                text=action_text,
                font=ctk.CTkFont(size=12),
                wraplength=400
            )
            action_label.pack(side="left", padx=10, pady=5, fill="x", expand=True)
            
            impact = action.get('expected_impact', 0.0)
            impact_label = ctk.CTkLabel(
                action_frame,
                text=f"+{impact:.1%}",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color="green"
            )
            impact_label.pack(side="right", padx=10, pady=5)
    
    def _create_performance_predictions(self):
        """Create performance predictions section."""
        
        predictions = self.current_analysis.get('performance_predictions', {})
        
        pred_frame = ctk.CTkFrame(self.optimization_content_frame)
        pred_frame.pack(fill="x", pady=10)
        
        pred_title = ctk.CTkLabel(
            pred_frame,
            text="Performance Predictions",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        pred_title.pack(pady=10)
        
        # Show prediction metrics
        pred_metrics = {
            "Engagement Improvement": predictions.get('engagement_improvement', 0.0),
            "Platform Performance Boost": predictions.get('platform_performance_boost', 0.0),
            "Overall Improvement": predictions.get('overall_improvement', 0.0)
        }
        
        for metric_name, metric_value in pred_metrics.items():
            self._create_score_bar(pred_frame, metric_name, metric_value)
        
        # Confidence score
        confidence = predictions.get('confidence_score', 0.0)
        conf_label = ctk.CTkLabel(
            pred_frame,
            text=f"Prediction Confidence: {confidence:.1%}",
            font=ctk.CTkFont(size=12)
        )
        conf_label.pack(pady=10)
    
    def _display_frame(self, frame: np.ndarray):
        """Display frame in video canvas."""
        
        if not self.preview_var.get():
            return
        
        try:
            # Resize frame to fit canvas
            canvas_width = self.video_canvas.winfo_width()
            canvas_height = self.video_canvas.winfo_height()
            
            if canvas_width > 1 and canvas_height > 1:
                # Convert BGR to RGB
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # Resize maintaining aspect ratio
                h, w = frame_rgb.shape[:2]
                aspect_ratio = w / h
                
                if canvas_width / canvas_height > aspect_ratio:
                    new_height = canvas_height
                    new_width = int(canvas_height * aspect_ratio)
                else:
                    new_width = canvas_width
                    new_height = int(canvas_width / aspect_ratio)
                
                frame_resized = cv2.resize(frame_rgb, (new_width, new_height))
                
                # Convert to PhotoImage
                pil_image = Image.fromarray(frame_resized)
                photo = ImageTk.PhotoImage(pil_image)
                
                # Clear canvas and display image
                self.video_canvas.delete("all")
                
                x = (canvas_width - new_width) // 2
                y = (canvas_height - new_height) // 2
                
                self.video_canvas.create_image(x, y, anchor="nw", image=photo)
                self.video_canvas.image = photo  # Keep reference
                
        except Exception as e:
            logger.error(f"Error displaying frame: {e}")
    
    def _toggle_playback(self):
        """Toggle video playback."""
        # Placeholder for video playback functionality
        pass
    
    def _on_progress_change(self, value):
        """Handle progress slider change."""
        
        if self.current_video_frames:
            frame_index = int(value)
            if 0 <= frame_index < len(self.current_video_frames):
                self._display_frame(self.current_video_frames[frame_index])
                self.frame_info_label.configure(
                    text=f"Frame: {frame_index + 1}/{len(self.current_video_frames)}"
                )
    
    def _on_platform_change(self, platform: str):
        """Handle platform change."""
        self.settings['platform'] = platform
    
    def _export_results(self):
        """Export analysis results."""
        
        if not self.current_analysis:
            messagebox.showwarning("Warning", "No analysis results to export")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="Export Results",
            defaultextension=".json",
            filetypes=[
                ("JSON files", "*.json"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            try:
                # Create export data
                export_data = {
                    'timestamp': datetime.now().isoformat(),
                    'platform': self.platform_var.get(),
                    'content_type': self.content_var.get(),
                    'analysis_level': self.level_var.get(),
                    'video_info': {
                        'frame_count': len(self.current_video_frames)
                    },
                    'analysis_results': self.current_analysis
                }
                
                # Save to file
                with open(file_path, 'w') as f:
                    json.dump(export_data, f, indent=2, default=str)
                
                messagebox.showinfo("Success", f"Results exported to {file_path}")
                
            except Exception as e:
                logger.error(f"Export error: {e}")
                messagebox.showerror("Error", f"Export failed: {e}")
    
    def _update_status(self, message: str):
        """Update status bar message."""
        self.status_label.configure(text=message)
        self.root.update_idletasks()
    
    def _on_closing(self):
        """Handle window closing."""
        
        if self.is_processing:
            result = messagebox.askyesno(
                "Confirm Exit",
                "Analysis is in progress. Are you sure you want to exit?"
            )
            if not result:
                return
        
        self.root.quit()
        self.root.destroy()
    
    def run(self):
        """Run the GUI application."""
        self.root.mainloop()


# Demo function
def main():
    """Run the Visual Learning GUI demo."""
    
    app = VisualLearningGUI()
    app.run()


if __name__ == "__main__":
    main()