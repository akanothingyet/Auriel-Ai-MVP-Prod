"""
Advanced Transcription Editor GUI
Cross-platform interface for the enhanced transcription system
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging
from datetime import datetime

try:
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

from backend.video_processing.transcription.engine import TranscriptionEngine, TranscriptionResult
from backend.agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import ContextualTranscriptionIntelligence

logger = logging.getLogger(__name__)

class TranscriptionEditor:
    """Advanced cross-platform transcription editor with speaker diarization"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Auriel AI - Advanced Transcription Editor")
        self.root.geometry("1400x900")
        
        # Initialize transcription engine
        self.transcription_engine = None
        self.contextual_intelligence = None
        self.current_result = None
        self.audio_file_path = None
        
        # GUI components
        self.setup_ui()
        self.setup_menu()
        
        # Status variables
        self.is_transcribing = False
        self.is_streaming = False
        
        logger.info("Transcription Editor initialized")
        
    def setup_ui(self):
        """Set up the main user interface"""
        # Main container with padding
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # Control Panel
        self.setup_control_panel(main_frame)
        
        # Status Panel  
        self.setup_status_panel(main_frame)
        
        # Main content area with tabs
        self.setup_content_tabs(main_frame)
        
    def setup_control_panel(self, parent):
        """Set up the control panel"""
        control_frame = ttk.LabelFrame(parent, text="Controls", padding="5")
        control_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # File selection
        ttk.Label(control_frame, text="Audio File:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        
        self.file_path_var = tk.StringVar()
        file_entry = ttk.Entry(control_frame, textvariable=self.file_path_var, width=50)
        file_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 5))
        
        ttk.Button(control_frame, text="Browse", command=self.browse_file).grid(row=0, column=2, padx=(0, 10))
        
        # Model settings
        ttk.Label(control_frame, text="Model Size:").grid(row=0, column=3, sticky=tk.W, padx=(10, 5))
        
        self.model_var = tk.StringVar(value="base")
        model_combo = ttk.Combobox(control_frame, textvariable=self.model_var, 
                                  values=list(TranscriptionEngine.MODEL_SIZES.keys()),
                                  state="readonly", width=12)
        model_combo.grid(row=0, column=4, padx=(0, 10))
        model_combo.bind('<<ComboboxSelected>>', self.on_model_change)
        
        # Language selection
        ttk.Label(control_frame, text="Language:").grid(row=0, column=5, sticky=tk.W, padx=(0, 5))
        
        self.language_var = tk.StringVar(value="auto")
        language_values = ["auto"] + list(TranscriptionEngine.SUPPORTED_LANGUAGES.keys())
        language_combo = ttk.Combobox(control_frame, textvariable=self.language_var,
                                    values=language_values, state="readonly", width=8)
        language_combo.grid(row=0, column=6, padx=(0, 10))
        
        # Action buttons
        button_frame = ttk.Frame(control_frame)
        button_frame.grid(row=1, column=0, columnspan=7, pady=(10, 0))
        
        self.transcribe_btn = ttk.Button(button_frame, text="Transcribe", command=self.start_transcription)
        self.transcribe_btn.grid(row=0, column=0, padx=(0, 5))
        
        self.stream_btn = ttk.Button(button_frame, text="Start Streaming", command=self.toggle_streaming)
        self.stream_btn.grid(row=0, column=1, padx=(0, 5))
        
        ttk.Button(button_frame, text="Export", command=self.export_results).grid(row=0, column=2, padx=(0, 5))
        ttk.Button(button_frame, text="Clear", command=self.clear_results).grid(row=0, column=3, padx=(0, 5))
        
        # Options checkboxes
        options_frame = ttk.Frame(control_frame)
        options_frame.grid(row=1, column=7, sticky=tk.E)
        
        self.diarization_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(options_frame, text="Speaker Diarization", variable=self.diarization_var).grid(row=0, column=0, padx=(5, 0))
        
        self.contextual_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(options_frame, text="Contextual Analysis", variable=self.contextual_var).grid(row=1, column=0, padx=(5, 0))
        
        control_frame.columnconfigure(1, weight=1)
        
    def setup_status_panel(self, parent):
        """Set up the status panel"""
        status_frame = ttk.LabelFrame(parent, text="Status", padding="5")
        status_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Status indicators
        self.status_text = tk.StringVar(value="Ready")
        ttk.Label(status_frame, textvariable=self.status_text).grid(row=0, column=0, sticky=tk.W)
        
        # Progress bar
        self.progress = ttk.Progressbar(status_frame, mode='indeterminate')
        self.progress.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 10))
        
        # Model info
        self.model_info_text = tk.StringVar(value="No model loaded")
        ttk.Label(status_frame, textvariable=self.model_info_text).grid(row=0, column=2, sticky=tk.E)
        
        status_frame.columnconfigure(1, weight=1)
        
    def setup_content_tabs(self, parent):
        """Set up the main content area with tabs"""
        self.notebook = ttk.Notebook(parent)
        self.notebook.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Transcription tab
        self.setup_transcription_tab()
        
        # Speaker Analysis tab
        self.setup_speaker_tab()
        
        # Contextual Analysis tab
        self.setup_contextual_tab()
        
        # Performance tab
        self.setup_performance_tab()
        
    def setup_transcription_tab(self):
        """Set up the transcription display tab"""
        transcription_frame = ttk.Frame(self.notebook)
        self.notebook.add(transcription_frame, text="Transcription")
        
        # Toolbar
        toolbar = ttk.Frame(transcription_frame)
        toolbar.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Button(toolbar, text="Edit Mode", command=self.toggle_edit_mode).grid(row=0, column=0, padx=(0, 5))
        ttk.Button(toolbar, text="Find/Replace", command=self.show_find_replace).grid(row=0, column=1, padx=(0, 5))
        ttk.Button(toolbar, text="Apply Vocabulary", command=self.apply_custom_vocabulary).grid(row=0, column=2, padx=(0, 5))
        
        # Time/Speaker filter
        ttk.Label(toolbar, text="Speaker:").grid(row=0, column=3, sticky=tk.W, padx=(20, 5))
        self.speaker_filter_var = tk.StringVar(value="All")
        self.speaker_combo = ttk.Combobox(toolbar, textvariable=self.speaker_filter_var, 
                                        values=["All"], state="readonly", width=10)
        self.speaker_combo.grid(row=0, column=4, padx=(0, 10))
        self.speaker_combo.bind('<<ComboboxSelected>>', self.filter_by_speaker)
        
        # Main transcription display
        paned = ttk.PanedWindow(transcription_frame, orient=tk.HORIZONTAL)
        paned.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Left panel - Segment list
        left_frame = ttk.LabelFrame(paned, text="Segments", padding="5")
        paned.add(left_frame, weight=1)
        
        # Segment listbox with scrollbar
        self.segment_listbox = tk.Listbox(left_frame, selectmode=tk.SINGLE)
        segment_scrollbar = ttk.Scrollbar(left_frame, orient=tk.VERTICAL, command=self.segment_listbox.yview)
        self.segment_listbox.configure(yscrollcommand=segment_scrollbar.set)
        
        self.segment_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        segment_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.segment_listbox.bind('<<ListboxSelect>>', self.on_segment_select)
        
        # Right panel - Full transcript
        right_frame = ttk.LabelFrame(paned, text="Full Transcript", padding="5")
        paned.add(right_frame, weight=2)
        
        self.transcript_text = scrolledtext.ScrolledText(right_frame, wrap=tk.WORD, state=tk.DISABLED)
        self.transcript_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        transcription_frame.columnconfigure(0, weight=1)
        transcription_frame.rowconfigure(1, weight=1)
        left_frame.columnconfigure(0, weight=1)
        left_frame.rowconfigure(0, weight=1)
        right_frame.columnconfigure(0, weight=1)
        right_frame.rowconfigure(0, weight=1)
        
    def setup_speaker_tab(self):
        """Set up speaker analysis tab"""
        speaker_frame = ttk.Frame(self.notebook)
        self.notebook.add(speaker_frame, text="Speaker Analysis")
        
        # Split into statistics and visualization
        speaker_paned = ttk.PanedWindow(speaker_frame, orient=tk.VERTICAL)
        speaker_paned.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Statistics panel
        stats_frame = ttk.LabelFrame(speaker_paned, text="Speaker Statistics", padding="5")
        speaker_paned.add(stats_frame, weight=1)
        
        # Treeview for speaker stats
        columns = ('Speaker', 'Time (%)', 'Words', 'Avg Segment', 'WPM')
        self.speaker_tree = ttk.Treeview(stats_frame, columns=columns, show='headings', height=8)
        
        for col in columns:
            self.speaker_tree.heading(col, text=col)
            self.speaker_tree.column(col, width=100, anchor=tk.CENTER)
        
        stats_scrollbar = ttk.Scrollbar(stats_frame, orient=tk.VERTICAL, command=self.speaker_tree.yview)
        self.speaker_tree.configure(yscrollcommand=stats_scrollbar.set)
        
        self.speaker_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        stats_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Visualization panel (if matplotlib available)
        if MATPLOTLIB_AVAILABLE:
            viz_frame = ttk.LabelFrame(speaker_paned, text="Speaker Timeline", padding="5")
            speaker_paned.add(viz_frame, weight=1)
            
            self.speaker_fig = Figure(figsize=(10, 4), dpi=100)
            self.speaker_canvas = FigureCanvasTkAgg(self.speaker_fig, viz_frame)
            self.speaker_canvas.get_tk_widget().grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure weights
        speaker_frame.columnconfigure(0, weight=1)
        speaker_frame.rowconfigure(0, weight=1)
        stats_frame.columnconfigure(0, weight=1)
        stats_frame.rowconfigure(0, weight=1)
        if MATPLOTLIB_AVAILABLE:
            viz_frame.columnconfigure(0, weight=1)
            viz_frame.rowconfigure(0, weight=1)
        
    def setup_contextual_tab(self):
        """Set up contextual analysis tab"""
        contextual_frame = ttk.Frame(self.notebook)
        self.notebook.add(contextual_frame, text="Contextual Analysis")
        
        # Results display
        self.contextual_text = scrolledtext.ScrolledText(contextual_frame, wrap=tk.WORD, state=tk.DISABLED)
        self.contextual_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        contextual_frame.columnconfigure(0, weight=1)
        contextual_frame.rowconfigure(0, weight=1)
        
    def setup_performance_tab(self):
        """Set up performance monitoring tab"""
        performance_frame = ttk.Frame(self.notebook)
        self.notebook.add(performance_frame, text="Performance")
        
        # Performance metrics
        self.performance_text = scrolledtext.ScrolledText(performance_frame, wrap=tk.WORD, state=tk.DISABLED)
        self.performance_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        performance_frame.columnconfigure(0, weight=1)
        performance_frame.rowconfigure(0, weight=1)
        
    def setup_menu(self):
        """Set up the application menu"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Open Audio File...", command=self.browse_file)
        file_menu.add_separator()
        file_menu.add_command(label="Export Transcript...", command=self.export_results)
        file_menu.add_command(label="Export Subtitles...", command=self.export_subtitles)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        # Model menu
        model_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Model", menu=model_menu)
        model_menu.add_command(label="Initialize Engine", command=self.initialize_engine)
        model_menu.add_command(label="Benchmark Performance", command=self.benchmark_model)
        model_menu.add_separator()
        for model_size in TranscriptionEngine.MODEL_SIZES.keys():
            model_menu.add_command(label=f"Switch to {model_size}", 
                                 command=lambda m=model_size: self.switch_model(m))
        
        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="Custom Vocabulary...", command=self.manage_vocabulary)
        tools_menu.add_command(label="Speaker Training...", command=self.train_speakers)
        tools_menu.add_command(label="Batch Process...", command=self.batch_process)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self.show_about)
        
    def browse_file(self):
        """Browse for audio file"""
        filetypes = [
            ("Audio files", "*.wav *.mp3 *.m4a *.flac *.ogg"),
            ("All files", "*.*")
        ]
        
        filename = filedialog.askopenfilename(
            title="Select Audio File",
            filetypes=filetypes
        )
        
        if filename:
            self.file_path_var.set(filename)
            self.audio_file_path = Path(filename)
            self.status_text.set(f"Selected: {Path(filename).name}")
            
    def initialize_engine(self):
        """Initialize the transcription engine"""
        try:
            self.status_text.set("Initializing transcription engine...")
            self.progress.start()
            
            model_size = self.model_var.get()
            
            # Initialize in a separate thread
            threading.Thread(target=self._init_engine_thread, args=(model_size,), daemon=True).start()
            
        except Exception as e:
            logger.error(f"Error initializing engine: {e}")
            messagebox.showerror("Error", f"Failed to initialize engine: {e}")
            
    def _init_engine_thread(self, model_size):
        """Initialize engine in background thread"""
        try:
            self.transcription_engine = TranscriptionEngine(
                model_size=model_size,
                enable_streaming=True
            )
            
            self.contextual_intelligence = ContextualTranscriptionIntelligence()
            
            # Update UI on main thread
            self.root.after(0, self._update_model_info)
            
        except Exception as e:
            logger.error(f"Error in engine thread: {e}")
            self.root.after(0, lambda: messagebox.showerror("Error", f"Failed to initialize: {e}"))
            
    def _update_model_info(self):
        """Update model info display"""
        self.progress.stop()
        
        if self.transcription_engine:
            info = self.transcription_engine.get_model_info()
            info_text = f"Model: {info.get('model_size', 'Unknown')} ({info.get('accuracy', 'Unknown')} accuracy) - {info.get('languages_supported', 0)} languages"
            self.model_info_text.set(info_text)
            self.status_text.set("Engine ready")
        else:
            self.model_info_text.set("Failed to load model")
            self.status_text.set("Engine initialization failed")
            
    def start_transcription(self):
        """Start transcription process"""
        if not self.audio_file_path or not self.audio_file_path.exists():
            messagebox.showwarning("Warning", "Please select a valid audio file")
            return
            
        if not self.transcription_engine:
            messagebox.showwarning("Warning", "Please initialize the transcription engine first")
            return
            
        if self.is_transcribing:
            messagebox.showinfo("Info", "Transcription already in progress")
            return
            
        self.is_transcribing = True
        self.transcribe_btn.config(state="disabled")
        self.status_text.set("Transcribing...")
        self.progress.start()
        
        # Start transcription in background thread
        threading.Thread(target=self._transcription_thread, daemon=True).start()
        
    def _transcription_thread(self):
        """Perform transcription in background thread"""
        try:
            language = self.language_var.get() if self.language_var.get() != "auto" else None
            
            # Transcribe
            result = self.transcription_engine.transcribe(
                self.audio_file_path,
                language=language,
                enable_diarization=self.diarization_var.get()
            )
            
            if result:
                self.current_result = result
                
                # Contextual analysis if enabled
                if self.contextual_var.get() and self.contextual_intelligence:
                    contextual_analysis = self.contextual_intelligence.analyze_transcript(
                        result.full_text,
                        platform="general"
                    )
                    setattr(result, 'contextual_analysis', contextual_analysis)
                
                # Update UI on main thread
                self.root.after(0, self._display_results)
            else:
                self.root.after(0, lambda: messagebox.showerror("Error", "Transcription failed"))
                
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            self.root.after(0, lambda: messagebox.showerror("Error", f"Transcription failed: {e}"))
        finally:
            self.root.after(0, self._transcription_complete)
            
    def _display_results(self):
        """Display transcription results in UI"""
        if not self.current_result:
            return
            
        # Update segment list
        self.segment_listbox.delete(0, tk.END)
        for i, segment in enumerate(self.current_result.segments):
            speaker_label = f"Speaker {segment.speaker_id + 1}" if segment.speaker_id is not None else "Unknown"
            time_label = f"[{segment.start_time:.1f}-{segment.end_time:.1f}s]"
            segment_text = f"{time_label} {speaker_label}: {segment.text[:50]}..."
            self.segment_listbox.insert(tk.END, segment_text)
            
        # Update full transcript
        self.transcript_text.config(state=tk.NORMAL)
        self.transcript_text.delete(1.0, tk.END)
        
        for segment in self.current_result.segments:
            speaker_label = f"Speaker {segment.speaker_id + 1}" if segment.speaker_id is not None else "Unknown"
            time_label = f"[{segment.start_time:.1f}s]"
            self.transcript_text.insert(tk.END, f"{time_label} {speaker_label}: {segment.text}\\n\\n")
            
        self.transcript_text.config(state=tk.DISABLED)
        
        # Update speaker statistics
        self._update_speaker_analysis()
        
        # Update contextual analysis
        self._update_contextual_analysis()
        
        # Update performance metrics
        self._update_performance_metrics()
        
        self.status_text.set(f"Transcription complete - {len(self.current_result.segments)} segments, {self.current_result.speakers_detected} speakers")
        
    def _update_speaker_analysis(self):
        """Update speaker analysis display"""
        if not self.current_result:
            return
            
        # Get speaker statistics
        speaker_stats = self.transcription_engine.get_speaker_statistics(self.current_result.segments)
        
        # Clear and populate speaker tree
        for item in self.speaker_tree.get_children():
            self.speaker_tree.delete(item)
            
        speaker_values = ["All"]
        for speaker_id, stats in speaker_stats.get('speaker_breakdown', {}).items():
            speaker_label = f"Speaker {speaker_id + 1}"
            speaker_values.append(speaker_label)
            
            self.speaker_tree.insert('', 'end', values=(
                speaker_label,
                f"{stats['speaking_percentage']:.1f}%",
                stats['word_count'],
                f"{stats['avg_segment_length']:.1f}s",
                f"{stats['words_per_minute']:.1f}"
            ))
            
        # Update speaker filter dropdown
        self.speaker_combo.config(values=speaker_values)
        
        # Update speaker visualization
        if MATPLOTLIB_AVAILABLE and hasattr(self, 'speaker_fig'):
            self._plot_speaker_timeline()
            
    def _plot_speaker_timeline(self):
        """Plot speaker timeline visualization"""
        if not self.current_result:
            return
            
        self.speaker_fig.clear()
        ax = self.speaker_fig.add_subplot(111)
        
        # Create timeline plot
        colors = plt.cm.Set3(range(self.current_result.speakers_detected))
        
        for segment in self.current_result.segments:
            if segment.speaker_id is not None:
                color = colors[segment.speaker_id % len(colors)]
                ax.barh(segment.speaker_id, segment.end_time - segment.start_time, 
                       left=segment.start_time, color=color, alpha=0.7)
                       
        ax.set_xlabel('Time (seconds)')
        ax.set_ylabel('Speaker ID')
        ax.set_title('Speaker Timeline')
        ax.grid(True, alpha=0.3)
        
        self.speaker_canvas.draw()
        
    def _update_contextual_analysis(self):
        """Update contextual analysis display"""
        if not hasattr(self.current_result, 'contextual_analysis'):
            return
            
        analysis = self.current_result.contextual_analysis
        
        self.contextual_text.config(state=tk.NORMAL)
        self.contextual_text.delete(1.0, tk.END)
        
        # Display analysis results
        self.contextual_text.insert(tk.END, f"CONTEXTUAL ANALYSIS RESULTS\\n")
        self.contextual_text.insert(tk.END, f"=" * 50 + "\\n\\n")
        
        self.contextual_text.insert(tk.END, f"Overall Score: {analysis['overall_score']['overall']:.2f}\\n")
        self.contextual_text.insert(tk.END, f"Virality Potential: {analysis['overall_score']['virality_potential']:.2f}\\n")
        self.contextual_text.insert(tk.END, f"Engagement Potential: {analysis['overall_score']['engagement_potential']:.2f}\\n\\n")
        
        # Quick insights
        self.contextual_text.insert(tk.END, "QUICK INSIGHTS:\\n")
        for insight in analysis.get('quick_insights', []):
            self.contextual_text.insert(tk.END, f"• {insight}\\n")
        self.contextual_text.insert(tk.END, "\\n")
        
        # Recommendations
        recs = analysis.get('recommendations', {})
        if recs.get('high_priority'):
            self.contextual_text.insert(tk.END, "HIGH PRIORITY RECOMMENDATIONS:\\n")
            for rec in recs['high_priority']:
                self.contextual_text.insert(tk.END, f"• {rec}\\n")
            self.contextual_text.insert(tk.END, "\\n")
            
        self.contextual_text.config(state=tk.DISABLED)
        
    def _update_performance_metrics(self):
        """Update performance metrics display"""
        if not self.transcription_engine:
            return
            
        metrics = self.transcription_engine.performance_metrics
        
        self.performance_text.config(state=tk.NORMAL)
        self.performance_text.delete(1.0, tk.END)
        
        self.performance_text.insert(tk.END, "PERFORMANCE METRICS\\n")
        self.performance_text.insert(tk.END, "=" * 30 + "\\n\\n")
        
        self.performance_text.insert(tk.END, f"Total Audio Processed: {metrics['total_audio_processed']:.1f} seconds\\n")
        self.performance_text.insert(tk.END, f"Total Processing Time: {metrics['total_processing_time']:.1f} seconds\\n")
        self.performance_text.insert(tk.END, f"Average Real-time Factor: {metrics['average_rtf']:.2f}\\n\\n")
        
        if self.current_result:
            self.performance_text.insert(tk.END, f"Current Transcription:\\n")
            self.performance_text.insert(tk.END, f"• Duration: {self.current_result.duration:.1f}s\\n")
            self.performance_text.insert(tk.END, f"• Word Count: {self.current_result.word_count}\\n")
            self.performance_text.insert(tk.END, f"• Confidence: {self.current_result.confidence:.2f}\\n")
            self.performance_text.insert(tk.END, f"• Language: {self.current_result.language}\\n")
            self.performance_text.insert(tk.END, f"• Speakers: {self.current_result.speakers_detected}\\n")
            
        self.performance_text.config(state=tk.DISABLED)
        
    def _transcription_complete(self):
        """Clean up after transcription completion"""
        self.is_transcribing = False
        self.transcribe_btn.config(state="normal")
        self.progress.stop()
        
    # Additional methods for GUI functionality
    def on_model_change(self, event=None):
        """Handle model size change"""
        if self.transcription_engine:
            model_size = self.model_var.get()
            if self.transcription_engine.switch_model(model_size):
                self._update_model_info()
            else:
                messagebox.showerror("Error", f"Failed to switch to {model_size} model")
                
    def toggle_streaming(self):
        """Toggle real-time streaming mode"""
        if self.is_streaming:
            self.is_streaming = False
            self.stream_btn.config(text="Start Streaming")
            self.status_text.set("Stopped streaming")
        else:
            # This would implement real-time audio capture
            messagebox.showinfo("Info", "Real-time streaming requires audio capture setup")
            
    def export_results(self):
        """Export transcription results"""
        if not self.current_result:
            messagebox.showwarning("Warning", "No transcription results to export")
            return
            
        filetypes = [
            ("JSON files", "*.json"),
            ("Text files", "*.txt"),
            ("All files", "*.*")
        ]
        
        filename = filedialog.asksaveasfilename(
            title="Export Transcription",
            filetypes=filetypes,
            defaultextension=".json"
        )
        
        if filename:
            try:
                if filename.endswith('.json'):
                    # Export as JSON
                    export_data = {
                        'full_text': self.current_result.full_text,
                        'language': self.current_result.language,
                        'duration': self.current_result.duration,
                        'word_count': self.current_result.word_count,
                        'confidence': self.current_result.confidence,
                        'speakers_detected': self.current_result.speakers_detected,
                        'segments': [
                            {
                                'text': seg.text,
                                'start_time': seg.start_time,
                                'end_time': seg.end_time,
                                'speaker_id': seg.speaker_id,
                                'confidence': seg.confidence
                            } for seg in self.current_result.segments
                        ]
                    }
                    with open(filename, 'w', encoding='utf-8') as f:
                        json.dump(export_data, f, indent=2, ensure_ascii=False)
                else:
                    # Export as text
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write(self.current_result.full_text)
                        
                messagebox.showinfo("Success", f"Exported to {filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Export failed: {e}")
                
    def export_subtitles(self):
        """Export as subtitle files"""
        if not self.current_result:
            messagebox.showwarning("Warning", "No transcription results to export")
            return
            
        filetypes = [
            ("SRT files", "*.srt"),
            ("VTT files", "*.vtt"),
            ("ASS files", "*.ass")
        ]
        
        filename = filedialog.asksaveasfilename(
            title="Export Subtitles",
            filetypes=filetypes,
            defaultextension=".srt"
        )
        
        if filename:
            try:
                format_name = Path(filename).suffix[1:]  # Remove dot
                success = self.transcription_engine.export_subtitles(
                    self.current_result, filename, format_name
                )
                if success:
                    messagebox.showinfo("Success", f"Subtitles exported to {filename}")
                else:
                    messagebox.showerror("Error", "Subtitle export failed")
            except Exception as e:
                messagebox.showerror("Error", f"Export failed: {e}")
                
    def clear_results(self):
        """Clear all results and reset UI"""
        self.current_result = None
        self.segment_listbox.delete(0, tk.END)
        
        # Clear text areas
        for text_widget in [self.transcript_text, self.contextual_text, self.performance_text]:
            text_widget.config(state=tk.NORMAL)
            text_widget.delete(1.0, tk.END)
            text_widget.config(state=tk.DISABLED)
            
        # Clear speaker tree
        for item in self.speaker_tree.get_children():
            self.speaker_tree.delete(item)
            
        self.status_text.set("Cleared")
        
    # Placeholder methods for additional functionality
    def toggle_edit_mode(self):
        """Toggle transcript editing mode"""
        current_state = self.transcript_text.cget('state')
        new_state = tk.NORMAL if current_state == tk.DISABLED else tk.DISABLED
        self.transcript_text.config(state=new_state)
        
    def show_find_replace(self):
        messagebox.showinfo("Coming Soon", "Find/Replace functionality coming soon")
        
    def apply_custom_vocabulary(self):
        messagebox.showinfo("Coming Soon", "Custom vocabulary application coming soon")
        
    def filter_by_speaker(self, event=None):
        messagebox.showinfo("Coming Soon", "Speaker filtering coming soon")
        
    def on_segment_select(self, event=None):
        """Handle segment selection"""
        selection = self.segment_listbox.curselection()
        if selection and self.current_result:
            segment_idx = selection[0]
            segment = self.current_result.segments[segment_idx]
            # Could jump to time position or highlight in transcript
            
    def switch_model(self, model_size):
        """Switch to different model size"""
        self.model_var.set(model_size)
        self.on_model_change()
        
    def manage_vocabulary(self):
        messagebox.showinfo("Coming Soon", "Custom vocabulary management coming soon")
        
    def train_speakers(self):
        messagebox.showinfo("Coming Soon", "Speaker training functionality coming soon")
        
    def batch_process(self):
        messagebox.showinfo("Coming Soon", "Batch processing functionality coming soon")
        
    def benchmark_model(self):
        """Benchmark current model performance"""
        if not self.audio_file_path or not self.transcription_engine:
            messagebox.showwarning("Warning", "Need audio file and initialized engine")
            return
            
        try:
            results = self.transcription_engine.benchmark_model(self.audio_file_path)
            if results:
                message = f"""Benchmark Results:
Audio Duration: {results['audio_duration']:.1f}s
Processing Time: {results['processing_time']:.1f}s
Real-time Factor: {results['real_time_factor']:.2f}x
Words per Second: {results['words_per_second']:.1f}
Model: {results['model_size']} on {results['device']}"""
                messagebox.showinfo("Benchmark Results", message)
        except Exception as e:
            messagebox.showerror("Error", f"Benchmark failed: {e}")
            
    def show_about(self):
        """Show about dialog"""
        about_text = """Auriel AI Advanced Transcription Editor
        
Features:
• Multi-language transcription (50+ languages)
• Speaker diarization with pyannote.audio
• Real-time streaming capability
• Contextual intelligence analysis
• Multiple model sizes (tiny to large-v3)
• Cross-platform support
• Export to SRT, VTT, ASS formats

Built with OpenAI Whisper and pyannote.audio"""
        messagebox.showinfo("About", about_text)
        
    def run(self):
        """Start the GUI application"""
        # Initialize engine with default model
        self.initialize_engine()
        
        # Start the main loop
        self.root.mainloop()

def main():
    """Main entry point"""
    app = TranscriptionEditor()
    app.run()

if __name__ == "__main__":
    main()