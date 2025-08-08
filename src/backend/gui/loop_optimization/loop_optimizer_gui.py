"""
Loop Point Optimization - Cross-Platform GUI

Advanced interface for loop point detection and optimization with:
- Visual timeline editor with beat visualization
- Real-time loop preview and testing
- Platform-specific optimization controls
- Audio waveform visualization with beat markers
- Crossfade optimization interface

Compatible with: Desktop (tkinter), Mobile (future extension)
Author: Claude #2 - Phase 4 High-Value Features  
Date: 2025-07-22
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkinter
from matplotlib.figure import Figure
import numpy as np
import librosa
import json
import threading
import time
from pathlib import Path
import sys
import os

# Add the project root to Python path for imports
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

try:
    from agents.ai_ml.loop_optimization.loop_detection_engine import LoopDetectionEngine, LoopOptimizationAPI
except ImportError as e:
    print(f"Warning: Could not import loop detection engine: {e}")
    LoopDetectionEngine = None
    LoopOptimizationAPI = None

class LoopOptimizerGUI:
    """
    Advanced GUI for loop point detection and optimization
    Features timeline visualization, real-time analysis, and platform optimization
    """
    
    def __init__(self, root):
        self.root = root
        self.setup_window()
        self.setup_variables()
        self.setup_widgets()
        self.setup_style()
        
        # Initialize engines
        if LoopDetectionEngine and LoopOptimizationAPI:
            self.loop_engine = LoopDetectionEngine()
            self.loop_api = LoopOptimizationAPI()
        else:
            self.loop_engine = None
            self.loop_api = None
            
        # Current data
        self.audio_data = None
        self.sample_rate = None
        self.video_frames = None
        self.current_loop_points = []
        self.audio_file_path = None
        self.video_file_path = None
        
    def setup_window(self):
        """Configure main window"""
        self.root.title("Auriel AI - Loop Point Optimizer")
        self.root.geometry("1400x900")
        self.root.configure(bg='#0A0A0A')
        
        # Center window
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (1400 // 2)
        y = (self.root.winfo_screenheight() // 2) - (900 // 2)
        self.root.geometry(f"1400x900+{x}+{y}")
        
    def setup_variables(self):
        """Initialize tkinter variables"""
        self.selected_platform = tk.StringVar(value="tiktok")
        self.loop_duration_min = tk.DoubleVar(value=3.0)
        self.loop_duration_max = tk.DoubleVar(value=30.0)
        self.crossfade_duration = tk.DoubleVar(value=0.2)
        self.analysis_status = tk.StringVar(value="Ready")
        self.selected_loop_index = tk.IntVar(value=0)
        
    def setup_style(self):
        """Configure Auriel AI violet theme"""
        style = ttk.Style()
        
        # Configure styles with violet theme
        style.configure('Violet.TLabel',
                       background='#0A0A0A',
                       foreground='#FFFFFF',
                       font=('Inter', 10))
        
        style.configure('VioletTitle.TLabel',
                       background='#0A0A0A',
                       foreground='#8B5CF6',
                       font=('Inter', 12, 'bold'))
        
        style.configure('Violet.TButton',
                       background='#8B5CF6',
                       foreground='white',
                       font=('Inter', 10),
                       padding=(10, 5))
        
        style.configure('Violet.TFrame',
                       background='#1F1F1F',
                       relief='solid',
                       borderwidth=1)
        
    def setup_widgets(self):
        """Create and layout GUI widgets"""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Tab 1: Loop Detection
        self.detection_frame = ttk.Frame(self.notebook, style='Violet.TFrame')
        self.notebook.add(self.detection_frame, text="Loop Detection")
        self.setup_detection_tab()
        
        # Tab 2: Timeline Editor  
        self.timeline_frame = ttk.Frame(self.notebook, style='Violet.TFrame')
        self.notebook.add(self.timeline_frame, text="Timeline Editor")
        self.setup_timeline_tab()
        
        # Tab 3: Platform Optimization
        self.platform_frame = ttk.Frame(self.notebook, style='Violet.TFrame')
        self.notebook.add(self.platform_frame, text="Platform Optimization")
        self.setup_platform_tab()
        
        # Tab 4: Preview & Testing
        self.preview_frame = ttk.Frame(self.notebook, style='Violet.TFrame')
        self.notebook.add(self.preview_frame, text="Preview & Testing")
        self.setup_preview_tab()
        
        # Tab 5: Export & Results
        self.export_frame = ttk.Frame(self.notebook, style='Violet.TFrame')
        self.notebook.add(self.export_frame, text="Export & Results")
        self.setup_export_tab()
        
    def setup_detection_tab(self):
        """Setup loop detection interface"""
        # Title
        title = ttk.Label(self.detection_frame, text="Loop Point Detection", style='VioletTitle.TLabel')
        title.pack(pady=(10, 20))
        
        # File selection frame
        file_frame = ttk.Frame(self.detection_frame, style='Violet.TFrame')
        file_frame.pack(fill='x', padx=20, pady=10)
        
        # Audio file selection
        ttk.Label(file_frame, text="Audio File:", style='Violet.TLabel').pack(anchor='w')
        audio_frame = ttk.Frame(file_frame)
        audio_frame.pack(fill='x', pady=(5, 10))
        
        self.audio_path_label = ttk.Label(audio_frame, text="No audio file selected", style='Violet.TLabel')
        self.audio_path_label.pack(side='left', padx=(0, 10))
        
        ttk.Button(audio_frame, text="Browse Audio", style='Violet.TButton',
                  command=self.browse_audio_file).pack(side='right')
        
        # Video file selection (optional)
        ttk.Label(file_frame, text="Video File (Optional):", style='Violet.TLabel').pack(anchor='w')
        video_frame = ttk.Frame(file_frame)
        video_frame.pack(fill='x', pady=(5, 10))
        
        self.video_path_label = ttk.Label(video_frame, text="No video file selected", style='Violet.TLabel')
        self.video_path_label.pack(side='left', padx=(0, 10))
        
        ttk.Button(video_frame, text="Browse Video", style='Violet.TButton',
                  command=self.browse_video_file).pack(side='right')
        
        # Detection parameters
        params_frame = ttk.LabelFrame(self.detection_frame, text="Detection Parameters", style='Violet.TFrame')
        params_frame.pack(fill='x', padx=20, pady=10)
        
        # Duration constraints
        ttk.Label(params_frame, text="Minimum Duration (seconds):", style='Violet.TLabel').pack(anchor='w', padx=10, pady=(10, 5))
        min_scale = ttk.Scale(params_frame, from_=1.0, to=10.0, variable=self.loop_duration_min, orient='horizontal')
        min_scale.pack(fill='x', padx=10, pady=(0, 10))
        
        ttk.Label(params_frame, text="Maximum Duration (seconds):", style='Violet.TLabel').pack(anchor='w', padx=10, pady=5)
        max_scale = ttk.Scale(params_frame, from_=10.0, to=60.0, variable=self.loop_duration_max, orient='horizontal')
        max_scale.pack(fill='x', padx=10, pady=(0, 10))
        
        # Analysis button
        analyze_btn = ttk.Button(self.detection_frame, text="Analyze for Loop Points", 
                               style='Violet.TButton', command=self.analyze_loop_points)
        analyze_btn.pack(pady=20)
        
        # Status
        self.status_label = ttk.Label(self.detection_frame, textvariable=self.analysis_status, style='Violet.TLabel')
        self.status_label.pack(pady=10)
        
        # Results listbox
        results_frame = ttk.LabelFrame(self.detection_frame, text="Detected Loop Points", style='Violet.TFrame')
        results_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Create treeview for results
        columns = ('Start', 'End', 'Duration', 'Quality', 'Beat Sync', 'Visual', 'Platform')
        self.results_tree = ttk.Treeview(results_frame, columns=columns, show='headings', height=10)
        
        # Configure columns
        for col in columns:
            self.results_tree.heading(col, text=col)
            self.results_tree.column(col, width=100, anchor='center')
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(results_frame, orient='vertical', command=self.results_tree.yview)
        self.results_tree.configure(yscrollcommand=scrollbar.set)
        
        self.results_tree.pack(side='left', fill='both', expand=True, padx=10, pady=10)
        scrollbar.pack(side='right', fill='y', pady=10)
        
        # Bind selection event
        self.results_tree.bind('<<TreeviewSelect>>', self.on_loop_select)
        
    def setup_timeline_tab(self):
        """Setup timeline visualization interface"""
        # Title
        title = ttk.Label(self.timeline_frame, text="Timeline Editor", style='VioletTitle.TLabel')
        title.pack(pady=(10, 20))
        
        # Waveform visualization frame
        viz_frame = ttk.Frame(self.timeline_frame, style='Violet.TFrame')
        viz_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Create matplotlib figure for waveform
        self.timeline_fig = Figure(figsize=(12, 6), facecolor='#1F1F1F')
        self.timeline_canvas = FigureCanvasTkinter(self.timeline_fig, viz_frame)
        self.timeline_canvas.get_tk_widget().pack(fill='both', expand=True)
        
        # Initialize empty plot
        self.timeline_ax = self.timeline_fig.add_subplot(111, facecolor='#1F1F1F')
        self.timeline_ax.set_title('Audio Waveform with Loop Points', color='white')
        self.timeline_ax.set_xlabel('Time (seconds)', color='white')
        self.timeline_ax.set_ylabel('Amplitude', color='white')
        self.timeline_ax.tick_params(colors='white')
        self.timeline_fig.tight_layout()
        
        # Controls frame
        controls_frame = ttk.Frame(self.timeline_frame, style='Violet.TFrame')
        controls_frame.pack(fill='x', padx=20, pady=10)
        
        ttk.Label(controls_frame, text="Selected Loop:", style='Violet.TLabel').pack(side='left', padx=(0, 10))
        
        self.loop_selector = ttk.Combobox(controls_frame, state='readonly', width=30)
        self.loop_selector.pack(side='left', padx=(0, 20))
        self.loop_selector.bind('<<ComboboxSelected>>', self.on_timeline_loop_select)
        
        ttk.Button(controls_frame, text="Update Visualization", style='Violet.TButton',
                  command=self.update_timeline_visualization).pack(side='right')
        
    def setup_platform_tab(self):
        """Setup platform optimization interface"""
        # Title
        title = ttk.Label(self.platform_frame, text="Platform Optimization", style='VioletTitle.TLabel')
        title.pack(pady=(10, 20))
        
        # Platform selection
        platform_frame = ttk.LabelFrame(self.platform_frame, text="Target Platform", style='Violet.TFrame')
        platform_frame.pack(fill='x', padx=20, pady=10)
        
        platforms = ['tiktok', 'youtube_shorts', 'instagram_reels']
        for platform in platforms:
            ttk.Radiobutton(platform_frame, text=platform.replace('_', ' ').title(), 
                           variable=self.selected_platform, value=platform,
                           command=self.on_platform_change).pack(anchor='w', padx=10, pady=5)
        
        # Platform-specific recommendations
        rec_frame = ttk.LabelFrame(self.platform_frame, text="Platform Recommendations", style='Violet.TFrame')
        rec_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Create text widget for recommendations
        self.recommendations_text = tk.Text(rec_frame, bg='#1F1F1F', fg='white',
                                          font=('Inter', 10), wrap='word', height=15)
        rec_scrollbar = ttk.Scrollbar(rec_frame, orient='vertical', command=self.recommendations_text.yview)
        self.recommendations_text.configure(yscrollcommand=rec_scrollbar.set)
        
        self.recommendations_text.pack(side='left', fill='both', expand=True, padx=10, pady=10)
        rec_scrollbar.pack(side='right', fill='y', pady=10)
        
        # Optimization controls
        opt_frame = ttk.LabelFrame(self.platform_frame, text="Optimization Controls", style='Violet.TFrame')
        opt_frame.pack(fill='x', padx=20, pady=10)
        
        ttk.Label(opt_frame, text="Crossfade Duration:", style='Violet.TLabel').pack(anchor='w', padx=10, pady=(10, 5))
        crossfade_scale = ttk.Scale(opt_frame, from_=0.1, to=1.0, variable=self.crossfade_duration, orient='horizontal')
        crossfade_scale.pack(fill='x', padx=10, pady=(0, 10))
        
        ttk.Button(opt_frame, text="Optimize for Platform", style='Violet.TButton',
                  command=self.optimize_for_platform).pack(pady=10)
        
    def setup_preview_tab(self):
        """Setup preview and testing interface"""
        # Title
        title = ttk.Label(self.preview_frame, text="Loop Preview & Testing", style='VioletTitle.TLabel')
        title.pack(pady=(10, 20))
        
        # Preview controls
        control_frame = ttk.Frame(self.preview_frame, style='Violet.TFrame')
        control_frame.pack(fill='x', padx=20, pady=10)
        
        ttk.Button(control_frame, text="▶ Play Loop", style='Violet.TButton',
                  command=self.play_loop_preview).pack(side='left', padx=(0, 10))
        
        ttk.Button(control_frame, text="⏹ Stop", style='Violet.TButton',
                  command=self.stop_loop_preview).pack(side='left', padx=(0, 10))
        
        ttk.Button(control_frame, text="🔁 Test Seamless Loop", style='Violet.TButton',
                  command=self.test_seamless_loop).pack(side='left', padx=(0, 10))
        
        # Loop quality metrics
        metrics_frame = ttk.LabelFrame(self.preview_frame, text="Quality Metrics", style='Violet.TFrame')
        metrics_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Create metrics visualization
        self.metrics_fig = Figure(figsize=(10, 6), facecolor='#1F1F1F')
        self.metrics_canvas = FigureCanvasTkinter(self.metrics_fig, metrics_frame)
        self.metrics_canvas.get_tk_widget().pack(fill='both', expand=True, padx=10, pady=10)
        
        # Initialize metrics plot
        self.setup_metrics_visualization()
        
    def setup_export_tab(self):
        """Setup export and results interface"""
        # Title  
        title = ttk.Label(self.export_frame, text="Export & Results", style='VioletTitle.TLabel')
        title.pack(pady=(10, 20))
        
        # Export options
        export_frame = ttk.LabelFrame(self.export_frame, text="Export Options", style='Violet.TFrame')
        export_frame.pack(fill='x', padx=20, pady=10)
        
        ttk.Button(export_frame, text="Export Loop Points (JSON)", style='Violet.TButton',
                  command=self.export_loop_points).pack(side='left', padx=10, pady=10)
        
        ttk.Button(export_frame, text="Export Timeline Visualization", style='Violet.TButton',
                  command=self.export_timeline).pack(side='left', padx=10, pady=10)
        
        ttk.Button(export_frame, text="Export Loop Audio", style='Violet.TButton',
                  command=self.export_loop_audio).pack(side='left', padx=10, pady=10)
        
        # Results summary
        summary_frame = ttk.LabelFrame(self.export_frame, text="Analysis Summary", style='Violet.TFrame')
        summary_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        self.summary_text = tk.Text(summary_frame, bg='#1F1F1F', fg='white',
                                   font=('Inter', 10), wrap='word')
        summary_scrollbar = ttk.Scrollbar(summary_frame, orient='vertical', command=self.summary_text.yview)
        self.summary_text.configure(yscrollcommand=summary_scrollbar.set)
        
        self.summary_text.pack(side='left', fill='both', expand=True, padx=10, pady=10)
        summary_scrollbar.pack(side='right', fill='y', pady=10)
    
    # Event handlers
    def browse_audio_file(self):
        """Browse for audio file"""
        file_path = filedialog.askopenfilename(
            title="Select Audio File",
            filetypes=[
                ("Audio files", "*.wav *.mp3 *.m4a *.flac *.ogg"),
                ("All files", "*.*")
            ]
        )
        if file_path:
            self.audio_file_path = file_path
            self.audio_path_label.config(text=f"Selected: {Path(file_path).name}")
            
    def browse_video_file(self):
        """Browse for video file"""
        file_path = filedialog.askopenfilename(
            title="Select Video File",
            filetypes=[
                ("Video files", "*.mp4 *.avi *.mov *.mkv"),
                ("All files", "*.*")
            ]
        )
        if file_path:
            self.video_file_path = file_path
            self.video_path_label.config(text=f"Selected: {Path(file_path).name}")
            
    def analyze_loop_points(self):
        """Analyze audio/video for loop points"""
        if not self.audio_file_path:
            messagebox.showerror("Error", "Please select an audio file first")
            return
            
        if not self.loop_engine:
            messagebox.showerror("Error", "Loop detection engine not available")
            return
            
        # Run analysis in background thread
        thread = threading.Thread(target=self._run_loop_analysis)
        thread.daemon = True
        thread.start()
        
    def _run_loop_analysis(self):
        """Run loop analysis in background thread"""
        try:
            self.analysis_status.set("Loading audio...")
            self.root.update()
            
            # Load audio
            self.audio_data, self.sample_rate = librosa.load(self.audio_file_path, sr=22050)
            
            self.analysis_status.set("Analyzing loop points...")
            self.root.update()
            
            # Update engine parameters
            self.loop_engine.min_loop_duration = self.loop_duration_min.get()
            self.loop_engine.max_loop_duration = self.loop_duration_max.get()
            
            # Detect loop points
            self.current_loop_points = self.loop_engine.detect_loop_points(
                self.audio_data, fps=30.0
            )
            
            # Update GUI on main thread
            self.root.after(0, self._update_results)
            
        except Exception as e:
            self.root.after(0, lambda: self._show_analysis_error(str(e)))
            
    def _update_results(self):
        """Update results display"""
        # Clear existing results
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
            
        # Add new results
        for i, loop_point in enumerate(self.current_loop_points):
            # Get best platform compatibility
            best_platform = max(loop_point.platform_compatibility.items(), 
                               key=lambda x: x[1]) if loop_point.platform_compatibility else ("N/A", 0)
            
            self.results_tree.insert('', 'end', values=(
                f"{loop_point.start_time:.2f}s",
                f"{loop_point.end_time:.2f}s", 
                f"{loop_point.duration:.2f}s",
                f"{loop_point.overall_quality_score:.3f}",
                f"{loop_point.beat_sync_score:.3f}",
                f"{loop_point.visual_similarity_score:.3f}",
                f"{best_platform[0]} ({best_platform[1]:.2f})"
            ))
            
        # Update loop selector dropdown
        loop_options = [f"Loop {i+1}: {lp.start_time:.2f}s - {lp.end_time:.2f}s" 
                       for i, lp in enumerate(self.current_loop_points)]
        self.loop_selector['values'] = loop_options
        if loop_options:
            self.loop_selector.current(0)
            
        self.analysis_status.set(f"Analysis complete. Found {len(self.current_loop_points)} loop points.")
        
        # Update timeline visualization
        self.update_timeline_visualization()
        
        # Update platform recommendations
        self.update_platform_recommendations()
        
        # Update metrics visualization
        self.update_metrics_visualization()
        
        # Update summary
        self.update_analysis_summary()
        
    def _show_analysis_error(self, error_msg):
        """Show analysis error"""
        self.analysis_status.set("Analysis failed")
        messagebox.showerror("Analysis Error", f"Error analyzing loop points:\n{error_msg}")
        
    def on_loop_select(self, event):
        """Handle loop selection in results tree"""
        selection = self.results_tree.selection()
        if selection:
            item = selection[0]
            index = self.results_tree.index(item)
            self.selected_loop_index.set(index)
            
            # Update timeline visualization
            self.update_timeline_visualization()
            
    def on_timeline_loop_select(self, event):
        """Handle loop selection in timeline"""
        selected = self.loop_selector.current()
        if selected >= 0:
            self.selected_loop_index.set(selected)
            self.update_timeline_visualization()
            
    def on_platform_change(self):
        """Handle platform selection change"""
        self.update_platform_recommendations()
        
    def update_timeline_visualization(self):
        """Update waveform timeline visualization"""
        if self.audio_data is None or not self.current_loop_points:
            return
            
        # Clear existing plot
        self.timeline_ax.clear()
        
        # Plot waveform
        time_axis = np.linspace(0, len(self.audio_data) / self.sample_rate, len(self.audio_data))
        self.timeline_ax.plot(time_axis, self.audio_data, color='#8B5CF6', alpha=0.7, linewidth=0.5)
        
        # Highlight selected loop
        if self.selected_loop_index.get() < len(self.current_loop_points):
            loop_point = self.current_loop_points[self.selected_loop_index.get()]
            
            # Highlight loop region
            self.timeline_ax.axvspan(loop_point.start_time, loop_point.end_time, 
                                   alpha=0.3, color='yellow', label=f'Selected Loop (Quality: {loop_point.overall_quality_score:.3f})')
            
            # Mark start and end points
            self.timeline_ax.axvline(loop_point.start_time, color='green', linewidth=2, label='Loop Start')
            self.timeline_ax.axvline(loop_point.end_time, color='red', linewidth=2, label='Loop End')
            
        # Style plot
        self.timeline_ax.set_title('Audio Waveform with Loop Points', color='white')
        self.timeline_ax.set_xlabel('Time (seconds)', color='white')
        self.timeline_ax.set_ylabel('Amplitude', color='white') 
        self.timeline_ax.tick_params(colors='white')
        self.timeline_ax.legend()
        self.timeline_ax.grid(True, alpha=0.3)
        
        self.timeline_canvas.draw()
        
    def update_platform_recommendations(self):
        """Update platform-specific recommendations"""
        if not self.current_loop_points:
            return
            
        platform = self.selected_platform.get()
        self.recommendations_text.delete(1.0, tk.END)
        
        # Find best loop for selected platform
        best_loop = None
        best_score = 0
        best_index = 0
        
        for i, loop_point in enumerate(self.current_loop_points):
            score = loop_point.platform_compatibility.get(platform, 0)
            if score > best_score:
                best_score = score
                best_loop = loop_point
                best_index = i
                
        if best_loop:
            recommendations = f"Platform: {platform.replace('_', ' ').title()}\n\n"
            recommendations += f"Best Loop: #{best_index + 1}\n"
            recommendations += f"Duration: {best_loop.duration:.2f} seconds\n"
            recommendations += f"Compatibility Score: {best_score:.3f}\n\n"
            
            recommendations += f"Quality Metrics:\n"
            recommendations += f"• Beat Sync: {best_loop.beat_sync_score:.3f}\n"
            recommendations += f"• Visual Similarity: {best_loop.visual_similarity_score:.3f}\n"
            recommendations += f"• Audio Transition: {best_loop.audio_transition_score:.3f}\n"
            recommendations += f"• Overall Quality: {best_loop.overall_quality_score:.3f}\n\n"
            
            # Platform-specific tips
            if self.loop_api:
                tips = self.loop_api._get_optimization_tips(platform, best_loop)
                if tips:
                    recommendations += "Optimization Tips:\n"
                    for tip in tips:
                        recommendations += f"• {tip}\n"
            
            self.recommendations_text.insert(tk.END, recommendations)
        
    def setup_metrics_visualization(self):
        """Setup metrics visualization"""
        self.metrics_ax = self.metrics_fig.add_subplot(111, facecolor='#1F1F1F')
        self.metrics_ax.set_title('Loop Quality Metrics', color='white')
        self.metrics_ax.tick_params(colors='white')
        self.metrics_fig.tight_layout()
        
    def update_metrics_visualization(self):
        """Update metrics bar chart"""
        if not self.current_loop_points or self.selected_loop_index.get() >= len(self.current_loop_points):
            return
            
        loop_point = self.current_loop_points[self.selected_loop_index.get()]
        
        # Clear existing plot
        self.metrics_ax.clear()
        
        # Metrics data
        metrics = ['Beat Sync', 'Visual Similarity', 'Audio Transition', 'Overall Quality']
        values = [
            loop_point.beat_sync_score,
            loop_point.visual_similarity_score,
            loop_point.audio_transition_score,
            loop_point.overall_quality_score
        ]
        colors = ['#8B5CF6', '#A78BFA', '#C4B5FD', '#DDD6FE']
        
        # Create bar chart
        bars = self.metrics_ax.bar(metrics, values, color=colors, alpha=0.8)
        
        # Add value labels on bars
        for bar, value in zip(bars, values):
            height = bar.get_height()
            self.metrics_ax.text(bar.get_x() + bar.get_width()/2., height + 0.01,
                               f'{value:.3f}', ha='center', va='bottom', color='white')
        
        self.metrics_ax.set_ylim(0, 1.1)
        self.metrics_ax.set_title(f'Loop #{self.selected_loop_index.get() + 1} Quality Metrics', color='white')
        self.metrics_ax.tick_params(colors='white')
        self.metrics_ax.grid(True, alpha=0.3)
        
        # Rotate x labels for better readability
        plt.setp(self.metrics_ax.get_xticklabels(), rotation=45, ha='right')
        
        self.metrics_canvas.draw()
        
    def update_analysis_summary(self):
        """Update analysis summary text"""
        self.summary_text.delete(1.0, tk.END)
        
        if not self.current_loop_points:
            return
            
        summary = f"Loop Analysis Summary\n"
        summary += f"=" * 50 + "\n\n"
        
        summary += f"Audio File: {Path(self.audio_file_path).name}\n"
        if self.video_file_path:
            summary += f"Video File: {Path(self.video_file_path).name}\n"
        summary += f"Total Duration: {len(self.audio_data) / self.sample_rate:.2f} seconds\n"
        summary += f"Detected Loop Points: {len(self.current_loop_points)}\n\n"
        
        # Best loop overall
        if self.current_loop_points:
            best_loop = max(self.current_loop_points, key=lambda lp: lp.overall_quality_score)
            best_index = self.current_loop_points.index(best_loop)
            
            summary += f"Best Loop Overall: #{best_index + 1}\n"
            summary += f"• Start: {best_loop.start_time:.2f}s, End: {best_loop.end_time:.2f}s\n"
            summary += f"• Duration: {best_loop.duration:.2f}s\n"
            summary += f"• Quality Score: {best_loop.overall_quality_score:.3f}\n\n"
            
            # Platform breakdown
            summary += f"Platform Compatibility:\n"
            for platform, score in best_loop.platform_compatibility.items():
                summary += f"• {platform.replace('_', ' ').title()}: {score:.3f}\n"
                
        self.summary_text.insert(tk.END, summary)
        
    # Preview and testing methods
    def play_loop_preview(self):
        """Play selected loop preview"""
        messagebox.showinfo("Preview", "Audio preview functionality would be implemented here.\n"
                                     "This would use pygame or similar for audio playback.")
        
    def stop_loop_preview(self):
        """Stop loop preview"""
        messagebox.showinfo("Stop", "Stop functionality would be implemented here.")
        
    def test_seamless_loop(self):
        """Test seamless loop transition"""
        messagebox.showinfo("Loop Test", "Seamless loop testing would be implemented here.\n"
                                       "This would test the crossfade quality and transition smoothness.")
        
    def optimize_for_platform(self):
        """Optimize loop for selected platform"""
        platform = self.selected_platform.get()
        crossfade = self.crossfade_duration.get()
        messagebox.showinfo("Optimization", f"Platform optimization for {platform} with {crossfade}s crossfade "
                                          f"would be implemented here.")
        
    # Export methods
    def export_loop_points(self):
        """Export loop points to JSON"""
        if not self.current_loop_points:
            messagebox.showerror("Error", "No loop points to export")
            return
            
        file_path = filedialog.asksaveasfilename(
            title="Export Loop Points",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                # Convert loop points to exportable format
                export_data = {
                    'audio_file': self.audio_file_path,
                    'video_file': self.video_file_path,
                    'analysis_timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                    'loop_points': []
                }
                
                for i, lp in enumerate(self.current_loop_points):
                    loop_data = {
                        'index': i + 1,
                        'start_time': lp.start_time,
                        'end_time': lp.end_time,
                        'duration': lp.duration,
                        'quality_scores': {
                            'beat_sync': lp.beat_sync_score,
                            'visual_similarity': lp.visual_similarity_score,
                            'audio_transition': lp.audio_transition_score,
                            'overall': lp.overall_quality_score
                        },
                        'platform_compatibility': lp.platform_compatibility,
                        'crossfade_duration': lp.crossfade_duration
                    }
                    export_data['loop_points'].append(loop_data)
                
                with open(file_path, 'w') as f:
                    json.dump(export_data, f, indent=2)
                    
                messagebox.showinfo("Export Complete", f"Loop points exported to {file_path}")
                
            except Exception as e:
                messagebox.showerror("Export Error", f"Error exporting loop points:\n{e}")
                
    def export_timeline(self):
        """Export timeline visualization"""
        if self.audio_data is None:
            messagebox.showerror("Error", "No timeline to export")
            return
            
        file_path = filedialog.asksaveasfilename(
            title="Export Timeline",
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                self.timeline_fig.savefig(file_path, dpi=300, bbox_inches='tight', 
                                        facecolor='#1F1F1F', edgecolor='none')
                messagebox.showinfo("Export Complete", f"Timeline exported to {file_path}")
            except Exception as e:
                messagebox.showerror("Export Error", f"Error exporting timeline:\n{e}")
                
    def export_loop_audio(self):
        """Export selected loop as audio file"""
        if not self.current_loop_points or self.selected_loop_index.get() >= len(self.current_loop_points):
            messagebox.showerror("Error", "No loop selected to export")
            return
            
        messagebox.showinfo("Export Audio", "Audio export functionality would be implemented here.\n"
                                         "This would extract and save the selected loop segment.")


def main():
    """Main application entry point"""
    root = tk.Tk()
    app = LoopOptimizerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()