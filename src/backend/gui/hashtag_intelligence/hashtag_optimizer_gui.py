"""
Cross-Platform GUI for Hashtag Intelligence & Optimization
Desktop interface for hashtag generation, trend analysis, and performance tracking
Phase 4.2 - Hashtag Intelligence System
"""

import asyncio
import logging
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
import threading
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json
from pathlib import Path

# Import hashtag intelligence components
from backend.agents.ai_ml.hashtag_intelligence.hashtag_intelligence_engine import (
    generate_hashtags_for_content,
    HashtagSet,
    get_hashtag_intelligence_status
)
from backend.agents.ai_ml.hashtag_intelligence.trend_analysis_engine import (
    analyze_hashtag_trends,
    get_optimal_timing,
    get_trend_analysis_status
)
from backend.agents.ai_ml.hashtag_intelligence.competition_analysis_engine import (
    analyze_competition,
    find_opportunities,
    get_competition_analysis_status
)
from backend.agents.ai_ml.hashtag_intelligence.performance_tracking_engine import (
    predict_reach,
    get_performance_tracking_status
)

logger = logging.getLogger(__name__)

class HashtagOptimizerGUI:
    """
    Main GUI application for hashtag intelligence and optimization
    Provides comprehensive interface for all hashtag-related features
    """
    
    def __init__(self, master):
        self.master = master
        self.master.title("Auriel AI - Hashtag Intelligence & Optimization")
        self.master.geometry("1400x900")
        
        # Apply violet theme
        self._setup_theme()
        
        # State management
        self.current_hashtag_set = None
        self.current_analysis_results = {}
        self.audio_file_path = None
        
        # Create main interface
        self._create_main_interface()
        
        # Initialize status
        self._update_status()
        
        logger.info("Hashtag Optimizer GUI initialized")
        
    def _setup_theme(self):
        """Setup violet theme for the application"""
        
        # Violet color scheme
        self.colors = {
            'primary': '#8B5CF6',      # violet-500
            'secondary': '#A78BFA',     # violet-400 
            'background': '#0A0A0A',    # neutral-950
            'surface': '#1F1F1F',      # neutral-850
            'text_primary': '#FFFFFF',  # white
            'text_secondary': '#A1A1AA', # neutral-400
            'border': '#404040',       # neutral-700
            'success': '#22C55E',      # success-500
            'warning': '#F59E0B',      # warning-500
            'danger': '#EF4444'        # danger-500
        }
        
        # Configure ttk styles
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure styles with violet theme
        style.configure('Title.TLabel', 
                       foreground=self.colors['primary'], 
                       font=('Inter', 16, 'bold'))
        
        style.configure('Heading.TLabel',
                       foreground=self.colors['text_primary'],
                       font=('Inter', 12, 'bold'))
        
        style.configure('Info.TLabel',
                       foreground=self.colors['text_secondary'],
                       font=('Inter', 10))
        
        # Configure button styles
        style.configure('Primary.TButton',
                       background=self.colors['primary'],
                       foreground='white',
                       font=('Inter', 10, 'bold'))
        
        style.configure('Secondary.TButton',
                       background=self.colors['surface'],
                       foreground=self.colors['text_primary'],
                       font=('Inter', 10))
        
        # Configure master background
        self.master.configure(bg=self.colors['background'])
        
    def _create_main_interface(self):
        """Create the main application interface"""
        
        # Create main container
        main_container = ttk.Frame(self.master)
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Title
        title_label = ttk.Label(main_container, 
                               text="🏷️ Hashtag Intelligence & Optimization", 
                               style='Title.TLabel')
        title_label.pack(pady=(0, 20))
        
        # Create notebook for different sections
        self.notebook = ttk.Notebook(main_container)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Create tabs
        self._create_generation_tab()
        self._create_analysis_tab()
        self._create_trends_tab()
        self._create_performance_tab()
        self._create_settings_tab()
        
    def _create_generation_tab(self):
        """Create hashtag generation tab"""
        
        gen_frame = ttk.Frame(self.notebook)
        self.notebook.add(gen_frame, text="🎯 Generation")
        
        # Content input section
        input_section = ttk.LabelFrame(gen_frame, text="Content Input", padding=10)
        input_section.pack(fill=tk.X, padx=10, pady=5)
        
        # File selection
        file_frame = ttk.Frame(input_section)
        file_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(file_frame, text="Audio/Video File:", style='Heading.TLabel').pack(anchor=tk.W)
        
        file_select_frame = ttk.Frame(file_frame)
        file_select_frame.pack(fill=tk.X, pady=5)
        
        self.file_path_var = tk.StringVar()
        ttk.Entry(file_select_frame, textvariable=self.file_path_var, width=50).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(file_select_frame, text="Browse", command=self._browse_file).pack(side=tk.LEFT)
        
        # Platform selection
        platform_frame = ttk.Frame(input_section)
        platform_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(platform_frame, text="Target Platform:", style='Heading.TLabel').pack(anchor=tk.W)
        
        self.platform_var = tk.StringVar(value="instagram")
        platform_combo = ttk.Combobox(platform_frame, textvariable=self.platform_var,
                                     values=["instagram", "tiktok", "youtube", "twitter", "linkedin", "facebook"],
                                     state="readonly", width=20)
        platform_combo.pack(anchor=tk.W, pady=5)
        
        # Strategy selection
        strategy_frame = ttk.Frame(input_section)
        strategy_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(strategy_frame, text="Hashtag Strategy:", style='Heading.TLabel').pack(anchor=tk.W)
        
        self.strategy_var = tk.StringVar(value="balanced")
        strategy_combo = ttk.Combobox(strategy_frame, textvariable=self.strategy_var,
                                    values=["balanced", "trending", "niche", "broad"],
                                    state="readonly", width=20)
        strategy_combo.pack(anchor=tk.W, pady=5)
        
        # Generate button
        ttk.Button(input_section, text="🚀 Generate Hashtags", 
                  command=self._generate_hashtags,
                  style='Primary.TButton').pack(pady=10)
        
        # Results section
        results_section = ttk.LabelFrame(gen_frame, text="Generated Hashtags", padding=10)
        results_section.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Create tabs for different hashtag types
        self.results_notebook = ttk.Notebook(results_section)
        self.results_notebook.pack(fill=tk.BOTH, expand=True)
        
        # Primary hashtags tab
        primary_frame = ttk.Frame(self.results_notebook)
        self.results_notebook.add(primary_frame, text="🎯 Primary")
        
        self.primary_hashtags_text = ScrolledText(primary_frame, height=10, width=60, 
                                                 font=('Inter', 11))
        self.primary_hashtags_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Secondary hashtags tab
        secondary_frame = ttk.Frame(self.results_notebook)
        self.results_notebook.add(secondary_frame, text="📋 Secondary")
        
        self.secondary_hashtags_text = ScrolledText(secondary_frame, height=10, width=60,
                                                   font=('Inter', 11))
        self.secondary_hashtags_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Performance prediction tab
        prediction_frame = ttk.Frame(self.results_notebook)
        self.results_notebook.add(prediction_frame, text="📊 Predictions")
        
        self.prediction_text = ScrolledText(prediction_frame, height=10, width=60,
                                          font=('Inter', 11))
        self.prediction_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Action buttons
        action_frame = ttk.Frame(results_section)
        action_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(action_frame, text="📋 Copy All", 
                  command=self._copy_hashtags).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="💾 Save Results", 
                  command=self._save_results).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="📈 Analyze Performance", 
                  command=self._analyze_performance).pack(side=tk.LEFT, padx=5)
        
    def _create_analysis_tab(self):
        """Create competition analysis tab"""
        
        analysis_frame = ttk.Frame(self.notebook)
        self.notebook.add(analysis_frame, text="🔍 Analysis")
        
        # Input section
        input_section = ttk.LabelFrame(analysis_frame, text="Hashtag Analysis Input", padding=10)
        input_section.pack(fill=tk.X, padx=10, pady=5)
        
        # Hashtags input
        ttk.Label(input_section, text="Hashtags to Analyze (comma separated):", 
                 style='Heading.TLabel').pack(anchor=tk.W)
        
        self.analysis_hashtags_entry = tk.Text(input_section, height=3, width=80, font=('Inter', 11))
        self.analysis_hashtags_entry.pack(fill=tk.X, pady=5)
        
        # Analysis options
        options_frame = ttk.Frame(input_section)
        options_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(options_frame, text="Platform:", style='Heading.TLabel').pack(side=tk.LEFT)
        self.analysis_platform_var = tk.StringVar(value="instagram")
        ttk.Combobox(options_frame, textvariable=self.analysis_platform_var,
                    values=["instagram", "tiktok", "youtube", "twitter", "all"],
                    state="readonly", width=15).pack(side=tk.LEFT, padx=10)
        
        ttk.Button(options_frame, text="🔍 Analyze Competition", 
                  command=self._analyze_competition,
                  style='Primary.TButton').pack(side=tk.RIGHT)
        
        # Results section
        results_section = ttk.LabelFrame(analysis_frame, text="Analysis Results", padding=10)
        results_section.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Competition analysis results
        self.competition_notebook = ttk.Notebook(results_section)
        self.competition_notebook.pack(fill=tk.BOTH, expand=True)
        
        # Competition overview
        comp_frame = ttk.Frame(self.competition_notebook)
        self.competition_notebook.add(comp_frame, text="🏆 Competition")
        
        self.competition_text = ScrolledText(comp_frame, height=15, width=80, font=('Inter', 11))
        self.competition_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Opportunities
        opp_frame = ttk.Frame(self.competition_notebook)
        self.competition_notebook.add(opp_frame, text="🎯 Opportunities")
        
        self.opportunities_text = ScrolledText(opp_frame, height=15, width=80, font=('Inter', 11))
        self.opportunities_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Recommendations
        rec_frame = ttk.Frame(self.competition_notebook)
        self.competition_notebook.add(rec_frame, text="💡 Recommendations")
        
        self.recommendations_text = ScrolledText(rec_frame, height=15, width=80, font=('Inter', 11))
        self.recommendations_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
    def _create_trends_tab(self):
        """Create trends analysis tab"""
        
        trends_frame = ttk.Frame(self.notebook)
        self.notebook.add(trends_frame, text="📈 Trends")
        
        # Input section
        input_section = ttk.LabelFrame(trends_frame, text="Trend Analysis", padding=10)
        input_section.pack(fill=tk.X, padx=10, pady=5)
        
        # Hashtags for trend analysis
        ttk.Label(input_section, text="Hashtags for Trend Analysis:", 
                 style='Heading.TLabel').pack(anchor=tk.W)
        
        self.trends_hashtags_entry = tk.Text(input_section, height=2, width=80, font=('Inter', 11))
        self.trends_hashtags_entry.pack(fill=tk.X, pady=5)
        
        # Analysis controls
        controls_frame = ttk.Frame(input_section)
        controls_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(controls_frame, text="Platform:", style='Heading.TLabel').pack(side=tk.LEFT)
        self.trends_platform_var = tk.StringVar(value="instagram")
        ttk.Combobox(controls_frame, textvariable=self.trends_platform_var,
                    values=["instagram", "tiktok", "youtube", "twitter", "all"],
                    state="readonly", width=15).pack(side=tk.LEFT, padx=10)
        
        ttk.Label(controls_frame, text="Time Window (days):", style='Heading.TLabel').pack(side=tk.LEFT, padx=(20, 5))
        self.trends_days_var = tk.StringVar(value="30")
        ttk.Combobox(controls_frame, textvariable=self.trends_days_var,
                    values=["7", "14", "30", "60", "90"],
                    state="readonly", width=10).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(controls_frame, text="📊 Analyze Trends", 
                  command=self._analyze_trends,
                  style='Primary.TButton').pack(side=tk.RIGHT)
        
        # Results section
        results_section = ttk.LabelFrame(trends_frame, text="Trend Analysis Results", padding=10)
        results_section.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Trend results notebook
        self.trends_notebook = ttk.Notebook(results_section)
        self.trends_notebook.pack(fill=tk.BOTH, expand=True)
        
        # Correlations
        corr_frame = ttk.Frame(self.trends_notebook)
        self.trends_notebook.add(corr_frame, text="🔗 Correlations")
        
        self.correlations_text = ScrolledText(corr_frame, height=15, width=80, font=('Inter', 11))
        self.correlations_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Optimal timing
        timing_frame = ttk.Frame(self.trends_notebook)
        self.trends_notebook.add(timing_frame, text="⏰ Optimal Timing")
        
        self.timing_text = ScrolledText(timing_frame, height=15, width=80, font=('Inter', 11))
        self.timing_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
    def _create_performance_tab(self):
        """Create performance tracking tab"""
        
        perf_frame = ttk.Frame(self.notebook)
        self.notebook.add(perf_frame, text="📊 Performance")
        
        # Performance input section
        input_section = ttk.LabelFrame(perf_frame, text="Performance Tracking", padding=10)
        input_section.pack(fill=tk.X, padx=10, pady=5)
        
        # Hashtags for performance prediction
        ttk.Label(input_section, text="Hashtags for Reach Prediction:", 
                 style='Heading.TLabel').pack(anchor=tk.W)
        
        self.perf_hashtags_entry = tk.Text(input_section, height=2, width=80, font=('Inter', 11))
        self.perf_hashtags_entry.pack(fill=tk.X, pady=5)
        
        # Performance controls
        perf_controls_frame = ttk.Frame(input_section)
        perf_controls_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(perf_controls_frame, text="Platform:", style='Heading.TLabel').pack(side=tk.LEFT)
        self.perf_platform_var = tk.StringVar(value="instagram")
        ttk.Combobox(perf_controls_frame, textvariable=self.perf_platform_var,
                    values=["instagram", "tiktok", "youtube", "twitter"],
                    state="readonly", width=15).pack(side=tk.LEFT, padx=10)
        
        ttk.Label(perf_controls_frame, text="Content Type:", style='Heading.TLabel').pack(side=tk.LEFT, padx=(20, 5))
        self.content_type_var = tk.StringVar(value="general")
        ttk.Combobox(perf_controls_frame, textvariable=self.content_type_var,
                    values=["general", "educational", "entertainment", "promotional"],
                    state="readonly", width=15).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(perf_controls_frame, text="🎯 Predict Reach", 
                  command=self._predict_performance,
                  style='Primary.TButton').pack(side=tk.RIGHT)
        
        # Performance results
        results_section = ttk.LabelFrame(perf_frame, text="Performance Predictions", padding=10)
        results_section.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.performance_text = ScrolledText(results_section, height=20, width=80, font=('Inter', 11))
        self.performance_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
    def _create_settings_tab(self):
        """Create settings and status tab"""
        
        settings_frame = ttk.Frame(self.notebook)
        self.notebook.add(settings_frame, text="⚙️ Settings")
        
        # Service status section
        status_section = ttk.LabelFrame(settings_frame, text="Service Status", padding=10)
        status_section.pack(fill=tk.X, padx=10, pady=5)
        
        self.status_text = ScrolledText(status_section, height=10, width=80, font=('Inter', 10))
        self.status_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        ttk.Button(status_section, text="🔄 Refresh Status", 
                  command=self._update_status).pack(pady=5)
        
        # Configuration section
        config_section = ttk.LabelFrame(settings_frame, text="Configuration", padding=10)
        config_section.pack(fill=tk.X, padx=10, pady=5)
        
        # Default platform
        ttk.Label(config_section, text="Default Platform:", style='Heading.TLabel').pack(anchor=tk.W)
        self.default_platform_var = tk.StringVar(value="instagram")
        ttk.Combobox(config_section, textvariable=self.default_platform_var,
                    values=["instagram", "tiktok", "youtube", "twitter"],
                    state="readonly").pack(anchor=tk.W, pady=5)
        
        # Export settings
        export_section = ttk.LabelFrame(settings_frame, text="Export Options", padding=10)
        export_section.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(export_section, text="📤 Export All Data", 
                  command=self._export_all_data).pack(pady=5)
        
        # About section
        about_section = ttk.LabelFrame(settings_frame, text="About", padding=10)
        about_section.pack(fill=tk.X, padx=10, pady=5)
        
        about_text = \"\"\"Auriel AI - Hashtag Intelligence & Optimization v1.0
        \nAdvanced hashtag generation, trend analysis, and performance tracking
        Built with BERT-based content understanding and machine learning
        \n© 2024 Auriel AI - Phase 4.2 Implementation\"\"\"
        
        ttk.Label(about_section, text=about_text, style='Info.TLabel', 
                 justify=tk.LEFT).pack(anchor=tk.W)
        
    def _browse_file(self):
        """Browse for audio/video file"""
        
        filetypes = [
            ("Audio/Video Files", "*.mp3 *.mp4 *.wav *.m4a *.flac *.ogg *.avi *.mov"),
            ("Audio Files", "*.mp3 *.wav *.m4a *.flac *.ogg"),
            ("Video Files", "*.mp4 *.avi *.mov *.mkv"),
            ("All Files", "*.*")
        ]
        
        filename = filedialog.askopenfilename(
            title="Select Audio/Video File",
            filetypes=filetypes
        )
        
        if filename:
            self.file_path_var.set(filename)
            self.audio_file_path = filename
            
    def _generate_hashtags(self):
        """Generate hashtags from content"""
        
        if not self.audio_file_path:
            messagebox.showerror("Error", "Please select an audio/video file first")
            return
            
        # Show loading message
        self._clear_results()
        self._set_status("Generating hashtags... This may take a few minutes.")
        
        # Run generation in separate thread
        thread = threading.Thread(target=self._run_hashtag_generation)
        thread.daemon = True
        thread.start()
        
    def _run_hashtag_generation(self):
        """Run hashtag generation in background thread"""
        
        try:
            platform = self.platform_var.get()
            strategy = self.strategy_var.get()
            
            # Generate hashtags
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            hashtag_set = loop.run_until_complete(
                generate_hashtags_for_content(
                    audio_path=self.audio_file_path,
                    platform=platform,
                    strategy=strategy
                )
            )
            
            loop.close()
            
            if hashtag_set:
                self.current_hashtag_set = hashtag_set
                
                # Update GUI in main thread
                self.master.after(0, lambda: self._display_hashtag_results(hashtag_set))
            else:
                self.master.after(0, lambda: messagebox.showerror("Error", 
                    "Failed to generate hashtags. Please check the audio file and try again."))
                
        except Exception as e:
            logger.error(f"Error generating hashtags: {e}")
            self.master.after(0, lambda: messagebox.showerror("Error", 
                f"Error generating hashtags: {str(e)}"))
            
    def _display_hashtag_results(self, hashtag_set: HashtagSet):
        """Display hashtag generation results"""
        
        # Clear previous results
        self._clear_results()
        
        # Display primary hashtags
        primary_text = "🎯 PRIMARY HASHTAGS\n"
        primary_text += "=" * 50 + "\n\n"
        
        for i, hashtag in enumerate(hashtag_set.primary_hashtags, 1):
            primary_text += f"{i:2d}. #{hashtag.hashtag}\n"
            primary_text += f"    📊 Relevance: {hashtag.relevance_score:.2%}\n"
            primary_text += f"    🔥 Popularity: {hashtag.popularity_score:.2%}\n"
            primary_text += f"    🎯 Predicted Reach: {hashtag.reach_prediction:,}\n"
            primary_text += f"    📈 Type: {hashtag.hashtag_type}\n\n"
            
        self.primary_hashtags_text.insert(tk.END, primary_text)
        
        # Display secondary hashtags
        secondary_text = "📋 SECONDARY HASHTAGS\n"
        secondary_text += "=" * 50 + "\n\n"
        
        for i, hashtag in enumerate(hashtag_set.secondary_hashtags, 1):
            secondary_text += f"{i:2d}. #{hashtag.hashtag}\n"
            secondary_text += f"    📊 Relevance: {hashtag.relevance_score:.2%}\n"
            secondary_text += f"    🎯 Predicted Reach: {hashtag.reach_prediction:,}\n\n"
            
        self.secondary_hashtags_text.insert(tk.END, secondary_text)
        
        # Display performance predictions
        prediction_text = "📊 PERFORMANCE PREDICTIONS\n"
        prediction_text += "=" * 50 + "\n\n"
        
        prediction_text += f"🎯 Expected Reach Increase: {hashtag_set.expected_reach_increase:.1%}\n"
        prediction_text += f"🔮 Confidence Score: {hashtag_set.confidence_score:.2%}\n\n"
        
        prediction_text += "📈 Mix Optimization:\n"
        mix_stats = hashtag_set.mix_optimization
        prediction_text += f"   Total Hashtags: {mix_stats.get('total_hashtags', 0)}\n"
        prediction_text += f"   Primary: {mix_stats.get('primary_count', 0)}\n"
        prediction_text += f"   Secondary: {mix_stats.get('secondary_count', 0)}\n"
        prediction_text += f"   Strategy: {mix_stats.get('strategy_used', 'unknown')}\n\n"
        
        if 'type_distribution' in mix_stats:
            prediction_text += "📊 Type Distribution:\n"
            for hashtag_type, count in mix_stats['type_distribution'].items():
                if count > 0:
                    prediction_text += f"   {hashtag_type}: {count}\n"
                    
        self.prediction_text.insert(tk.END, prediction_text)
        
        # Show success message
        self._set_status(f"✅ Generated {len(hashtag_set.primary_hashtags)} primary and "
                        f"{len(hashtag_set.secondary_hashtags)} secondary hashtags")
        
    def _analyze_competition(self):
        """Analyze competition for hashtags"""
        
        hashtags_text = self.analysis_hashtags_entry.get("1.0", tk.END).strip()
        if not hashtags_text:
            messagebox.showerror("Error", "Please enter hashtags to analyze")
            return
            
        hashtags = [h.strip().lstrip('#') for h in hashtags_text.split(',') if h.strip()]
        if not hashtags:
            messagebox.showerror("Error", "Please enter valid hashtags")
            return
            
        self._set_status("Analyzing competition... Please wait.")
        
        # Run analysis in background thread
        thread = threading.Thread(target=self._run_competition_analysis, args=(hashtags,))
        thread.daemon = True
        thread.start()
        
    def _run_competition_analysis(self, hashtags: List[str]):
        """Run competition analysis in background thread"""
        
        try:
            platform = self.analysis_platform_var.get()
            
            # Run competition analysis
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            competitions = loop.run_until_complete(
                analyze_competition(hashtags, platform)
            )
            
            opportunities = loop.run_until_complete(
                find_opportunities(hashtags, platform)
            )
            
            loop.close()
            
            # Update GUI in main thread
            self.master.after(0, lambda: self._display_competition_results(competitions, opportunities))
            
        except Exception as e:
            logger.error(f"Error analyzing competition: {e}")
            self.master.after(0, lambda: messagebox.showerror("Error", 
                f"Error analyzing competition: {str(e)}"))
            
    def _display_competition_results(self, competitions, opportunities):
        """Display competition analysis results"""
        
        # Clear previous results
        self.competition_text.delete("1.0", tk.END)
        self.opportunities_text.delete("1.0", tk.END)
        self.recommendations_text.delete("1.0", tk.END)
        
        # Display competition analysis
        comp_text = "🏆 COMPETITION ANALYSIS\n"
        comp_text += "=" * 60 + "\n\n"
        
        for comp in competitions:
            comp_text += f"#{comp.hashtag}\n"
            comp_text += f"   📊 Saturation Score: {comp.saturation_score:.2%}\n"
            comp_text += f"   🥊 Competition Level: {comp.competition_intensity.upper()}\n"
            comp_text += f"   📈 Opportunity Score: {comp.opportunity_score:.2%}\n"
            comp_text += f"   🚧 Entry Barrier: {comp.entry_barrier_score:.2%}\n"
            comp_text += f"   📊 Estimated Posts: {comp.total_posts_estimate:,}\n"
            
            if comp.niche_opportunities:
                comp_text += f"   🎯 Niche Opportunities: {', '.join(comp.niche_opportunities[:3])}\n"
                
            comp_text += "\n"
            
        self.competition_text.insert(tk.END, comp_text)
        
        # Display opportunities
        opp_text = "🎯 IDENTIFIED OPPORTUNITIES\n"
        opp_text += "=" * 60 + "\n\n"
        
        for opp in opportunities:
            opp_text += f"💡 {opp.gap_type.title()} Opportunity\n"
            opp_text += f"   Hashtags: {', '.join([f'#{h}' for h in opp.hashtag_combination])}\n"
            opp_text += f"   Competition Level: {opp.competition_level.upper()}\n"
            opp_text += f"   Expected Reach: {opp.expected_reach:,}\n"
            opp_text += f"   Confidence: {opp.confidence_score:.2%}\n"
            opp_text += f"   Action: {opp.recommended_action}\n\n"
            
        if not opportunities:
            opp_text += "No specific opportunities identified. Consider:\n"
            opp_text += "• Long-tail hashtag variations\n"
            opp_text += "• Temporal posting strategies\n"
            opp_text += "• Niche audience targeting\n"
            
        self.opportunities_text.insert(tk.END, opp_text)
        
        # Display recommendations
        rec_text = "💡 STRATEGIC RECOMMENDATIONS\n"
        rec_text += "=" * 60 + "\n\n"
        
        high_competition = [c for c in competitions if c.competition_intensity in ['high', 'extreme']]
        low_opportunity = [c for c in competitions if c.opportunity_score < 0.3]
        
        if high_competition:
            rec_text += "⚠️ HIGH COMPETITION HASHTAGS:\n"
            for comp in high_competition:
                rec_text += f"   #{comp.hashtag} - Consider alternatives or niche variations\n"
            rec_text += "\n"
            
        if low_opportunity:
            rec_text += "📉 LOW OPPORTUNITY HASHTAGS:\n"
            for comp in low_opportunity:
                rec_text += f"   #{comp.hashtag} - May not provide significant reach\n"
            rec_text += "\n"
            
        rec_text += "🎯 GENERAL RECOMMENDATIONS:\n"
        rec_text += "• Mix high and low competition hashtags for balance\n"
        rec_text += "• Focus on hashtags with opportunity scores > 50%\n"
        rec_text += "• Consider niche variations for competitive hashtags\n"
        rec_text += "• Monitor performance and adjust strategy accordingly\n"
        
        self.recommendations_text.insert(tk.END, rec_text)
        
        self._set_status("✅ Competition analysis completed")
        
    def _analyze_trends(self):
        """Analyze trends for hashtags"""
        
        hashtags_text = self.trends_hashtags_entry.get("1.0", tk.END).strip()
        if not hashtags_text:
            messagebox.showerror("Error", "Please enter hashtags for trend analysis")
            return
            
        hashtags = [h.strip().lstrip('#') for h in hashtags_text.split(',') if h.strip()]
        if not hashtags:
            messagebox.showerror("Error", "Please enter valid hashtags")
            return
            
        self._set_status("Analyzing trends and optimal timing... Please wait.")
        
        # Run analysis in background thread
        thread = threading.Thread(target=self._run_trends_analysis, args=(hashtags,))
        thread.daemon = True
        thread.start()
        
    def _run_trends_analysis(self, hashtags: List[str]):
        """Run trends analysis in background thread"""
        
        try:
            platform = self.trends_platform_var.get()
            days = int(self.trends_days_var.get())
            
            # Run trend analysis
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            correlations = loop.run_until_complete(
                analyze_hashtag_trends(hashtags, platform, days)
            )
            
            timing_recs = loop.run_until_complete(
                get_optimal_timing(hashtags, platform)
            )
            
            loop.close()
            
            # Update GUI in main thread
            self.master.after(0, lambda: self._display_trends_results(correlations, timing_recs))
            
        except Exception as e:
            logger.error(f"Error analyzing trends: {e}")
            self.master.after(0, lambda: messagebox.showerror("Error", 
                f"Error analyzing trends: {str(e)}"))
            
    def _display_trends_results(self, correlations, timing_recommendations):
        """Display trends analysis results"""
        
        # Clear previous results
        self.correlations_text.delete("1.0", tk.END)
        self.timing_text.delete("1.0", tk.END)
        
        # Display correlations
        corr_text = "🔗 HASHTAG CORRELATIONS\n"
        corr_text += "=" * 60 + "\n\n"
        
        for corr in correlations:
            corr_text += f"#{corr.primary_hashtag}\n"
            corr_text += f"   📊 Correlation Strength: {corr.correlation_strength:.2%}\n"
            corr_text += f"   🕒 Optimal Hours: {corr.optimal_timing_window[0]}:00 - {corr.optimal_timing_window[1]}:00\n"
            corr_text += f"   🎯 Confidence: {corr.confidence_score:.2%}\n"
            
            if corr.correlated_hashtags:
                corr_text += f"   🔗 Related: {', '.join([f'#{h}' for h in corr.correlated_hashtags[:3]])}\n"
                
            # Platform performance
            if corr.platform_performance:
                corr_text += "   📱 Platform Performance:\n"
                for platform, score in corr.platform_performance.items():
                    corr_text += f"      {platform}: {score:.2%}\n"
                    
            corr_text += "\n"
            
        if not correlations:
            corr_text += "No strong correlations found. This could indicate:\n"
            corr_text += "• Hashtags are in different niches\n"
            corr_text += "• Insufficient historical data\n"
            corr_text += "• Independent performance patterns\n"
            
        self.correlations_text.insert(tk.END, corr_text)
        
        # Display timing recommendations
        timing_text = "⏰ OPTIMAL TIMING RECOMMENDATIONS\n"
        timing_text += "=" * 60 + "\n\n"
        
        for timing in timing_recommendations:
            timing_text += f"#{timing.hashtag}\n"
            timing_text += f"   📅 Optimal Days: {', '.join(timing.optimal_days)}\n"
            timing_text += f"   🕒 Optimal Hours: {', '.join(map(str, timing.optimal_hours))}\n"
            timing_text += f"   📈 Expected Boost: {timing.expected_engagement_boost:.1%}\n"
            timing_text += f"   🥊 Competition: {timing.competition_level.upper()}\n"
            timing_text += f"   💡 Reasoning: {timing.reasoning}\n\n"
            
        if not timing_recommendations:
            timing_text += "No specific timing recommendations available.\n"
            timing_text += "General best practices:\n"
            timing_text += "• Post during peak audience activity\n"
            timing_text += "• Avoid high-competition time slots\n"
            timing_text += "• Test different times and track performance\n"
            
        self.timing_text.insert(tk.END, timing_text)
        
        self._set_status("✅ Trends analysis completed")
        
    def _predict_performance(self):
        """Predict performance for hashtags"""
        
        hashtags_text = self.perf_hashtags_entry.get("1.0", tk.END).strip()
        if not hashtags_text:
            messagebox.showerror("Error", "Please enter hashtags for performance prediction")
            return
            
        hashtags = [h.strip().lstrip('#') for h in hashtags_text.split(',') if h.strip()]
        if not hashtags:
            messagebox.showerror("Error", "Please enter valid hashtags")
            return
            
        self._set_status("Predicting hashtag performance... Please wait.")
        
        # Run prediction in background thread
        thread = threading.Thread(target=self._run_performance_prediction, args=(hashtags,))
        thread.daemon = True
        thread.start()
        
    def _run_performance_prediction(self, hashtags: List[str]):
        """Run performance prediction in background thread"""
        
        try:
            platform = self.perf_platform_var.get()
            content_type = self.content_type_var.get()
            
            # Run performance prediction
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            prediction = loop.run_until_complete(
                predict_reach(hashtags, platform, content_type)
            )
            
            loop.close()
            
            # Update GUI in main thread
            self.master.after(0, lambda: self._display_performance_results(prediction))
            
        except Exception as e:
            logger.error(f"Error predicting performance: {e}")
            self.master.after(0, lambda: messagebox.showerror("Error", 
                f"Error predicting performance: {str(e)}"))
            
    def _display_performance_results(self, prediction):
        """Display performance prediction results"""
        
        self.performance_text.delete("1.0", tk.END)
        
        if not prediction:
            self.performance_text.insert(tk.END, "❌ Unable to generate performance prediction.\n")
            self.performance_text.insert(tk.END, "This could be due to:\n")
            self.performance_text.insert(tk.END, "• Insufficient historical data\n")
            self.performance_text.insert(tk.END, "• Unknown hashtags\n")
            self.performance_text.insert(tk.END, "• Service unavailable\n")
            return
            
        perf_text = "🎯 PERFORMANCE PREDICTION\n"
        perf_text += "=" * 60 + "\n\n"
        
        perf_text += f"🏷️ Hashtag Combination: {', '.join([f'#{h}' for h in prediction.hashtag_combination])}\n\n"
        
        perf_text += "📊 REACH PREDICTIONS:\n"
        perf_text += f"   👁️ Predicted Impressions: {prediction.predicted_impressions:,}\n"
        perf_text += f"   🎯 Predicted Reach: {prediction.predicted_reach:,}\n"
        perf_text += f"   📈 vs. Baseline: {prediction.baseline_comparison:.1f}x improvement\n\n"
        
        perf_text += "🎯 CONFIDENCE ANALYSIS:\n"
        perf_text += f"   🔮 Prediction Confidence: {prediction.prediction_confidence:.2%}\n"
        
        lower, upper = prediction.confidence_interval
        perf_text += f"   📊 Confidence Interval: {lower:,} - {upper:,}\n"
        perf_text += f"   📋 Factors Considered: {', '.join(prediction.factors_considered)}\n\n"
        
        if prediction.platform_multipliers:
            perf_text += "📱 PLATFORM MULTIPLIERS:\n"
            for platform, multiplier in prediction.platform_multipliers.items():
                perf_text += f"   {platform}: {multiplier:.1f}x\n"
            perf_text += "\n"
            
        # Add recommendations based on prediction
        perf_text += "💡 RECOMMENDATIONS:\n"
        
        if prediction.prediction_confidence > 0.8:
            perf_text += "   ✅ High confidence - good hashtag combination\n"
        elif prediction.prediction_confidence > 0.5:
            perf_text += "   ⚠️ Moderate confidence - consider testing\n"
        else:
            perf_text += "   ❌ Low confidence - high uncertainty\n"
            
        if prediction.baseline_comparison > 2.0:
            perf_text += "   🚀 Strong improvement expected\n"
        elif prediction.baseline_comparison > 1.5:
            perf_text += "   📈 Good improvement expected\n"
        else:
            perf_text += "   📊 Modest improvement expected\n"
            
        perf_text += "\n📝 NEXT STEPS:\n"
        perf_text += "• Test these hashtags with your content\n"
        perf_text += "• Track actual performance vs. predictions\n"
        perf_text += "• Adjust strategy based on results\n"
        perf_text += "• Consider A/B testing different combinations\n"
        
        self.performance_text.insert(tk.END, perf_text)
        
        self._set_status("✅ Performance prediction completed")
        
    def _copy_hashtags(self):
        """Copy all hashtags to clipboard"""
        
        if not self.current_hashtag_set:
            messagebox.showwarning("Warning", "No hashtags to copy. Generate hashtags first.")
            return
            
        # Collect all hashtags
        all_hashtags = []
        
        # Add primary hashtags
        for hashtag in self.current_hashtag_set.primary_hashtags:
            all_hashtags.append(f"#{hashtag.hashtag}")
            
        # Add secondary hashtags
        for hashtag in self.current_hashtag_set.secondary_hashtags:
            all_hashtags.append(f"#{hashtag.hashtag}")
            
        # Copy to clipboard
        hashtag_string = " ".join(all_hashtags)
        self.master.clipboard_clear()
        self.master.clipboard_append(hashtag_string)
        
        messagebox.showinfo("Success", f"Copied {len(all_hashtags)} hashtags to clipboard!")
        
    def _save_results(self):
        """Save hashtag results to file"""
        
        if not self.current_hashtag_set:
            messagebox.showwarning("Warning", "No results to save. Generate hashtags first.")
            return
            
        # Ask for save location
        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("Text files", "*.txt"), ("All files", "*.*")],
            title="Save Hashtag Results"
        )
        
        if filename:
            try:
                if filename.endswith('.json'):
                    # Save as JSON
                    with open(filename, 'w', encoding='utf-8') as f:
                        json.dump(asdict(self.current_hashtag_set), f, indent=2, default=str)
                else:
                    # Save as text
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write("AURIEL AI - HASHTAG RESULTS\n")
                        f.write("=" * 40 + "\n\n")
                        
                        f.write("PRIMARY HASHTAGS:\n")
                        for hashtag in self.current_hashtag_set.primary_hashtags:
                            f.write(f"#{hashtag.hashtag}\n")
                            
                        f.write("\nSECONDARY HASHTAGS:\n")
                        for hashtag in self.current_hashtag_set.secondary_hashtags:
                            f.write(f"#{hashtag.hashtag}\n")
                            
                messagebox.showinfo("Success", f"Results saved to {filename}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save results: {str(e)}")
                
    def _analyze_performance(self):
        """Switch to performance tab for analysis"""
        
        if not self.current_hashtag_set:
            messagebox.showwarning("Warning", "No hashtags to analyze. Generate hashtags first.")
            return
            
        # Extract hashtags and populate performance tab
        hashtags = [h.hashtag for h in self.current_hashtag_set.primary_hashtags[:5]]  # Top 5
        hashtag_string = ", ".join(hashtags)
        
        # Switch to performance tab
        self.notebook.select(3)  # Performance tab index
        
        # Populate hashtags field
        self.perf_hashtags_entry.delete("1.0", tk.END)
        self.perf_hashtags_entry.insert("1.0", hashtag_string)
        
        messagebox.showinfo("Info", "Switched to Performance tab. Click 'Predict Reach' to analyze.")
        
    def _export_all_data(self):
        """Export all analysis data"""
        
        if not any([self.current_hashtag_set, self.current_analysis_results]):
            messagebox.showwarning("Warning", "No data to export. Run some analyses first.")
            return
            
        # Ask for export location
        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Export All Analysis Data"
        )
        
        if filename:
            try:
                export_data = {
                    'timestamp': datetime.now().isoformat(),
                    'hashtag_set': asdict(self.current_hashtag_set) if self.current_hashtag_set else None,
                    'analysis_results': self.current_analysis_results,
                    'version': '1.0'
                }
                
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(export_data, f, indent=2, default=str)
                    
                messagebox.showinfo("Success", f"All data exported to {filename}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export data: {str(e)}")
                
    def _clear_results(self):
        """Clear all result displays"""
        
        self.primary_hashtags_text.delete("1.0", tk.END)
        self.secondary_hashtags_text.delete("1.0", tk.END)
        self.prediction_text.delete("1.0", tk.END)
        
    def _set_status(self, message: str):
        """Set status message"""
        
        self.master.title(f"Auriel AI - Hashtag Intelligence & Optimization - {message}")
        
    def _update_status(self):
        """Update service status display"""
        
        self.status_text.delete("1.0", tk.END)
        
        status_text = "🔧 HASHTAG INTELLIGENCE SERVICES STATUS\n"
        status_text += "=" * 60 + "\n\n"
        
        # Get status from all services
        try:
            hashtag_status = get_hashtag_intelligence_status()
            trend_status = get_trend_analysis_status()
            competition_status = get_competition_analysis_status()
            performance_status = get_performance_tracking_status()
            
            # Hashtag Intelligence
            status_text += "🎯 HASHTAG GENERATION:\n"
            status_text += f"   Service: {'✅ Available' if hashtag_status.get('service_available') else '❌ Unavailable'}\n"
            status_text += f"   BERT Model: {'✅ Loaded' if hashtag_status.get('bert_model_loaded') else '⚠️ Fallback Mode'}\n"
            status_text += f"   Platforms: {len(hashtag_status.get('supported_platforms', []))}\n"
            status_text += f"   Cache Size: {hashtag_status.get('cache_size', 0)}\n\n"
            
            # Trend Analysis
            status_text += "📈 TREND ANALYSIS:\n"
            status_text += f"   Service: {'✅ Available' if trend_status.get('service_available') else '❌ Unavailable'}\n"
            status_text += f"   Data Points: {trend_status.get('total_data_points', 0):,}\n"
            status_text += f"   Tracked Hashtags: {len(trend_status.get('tracked_hashtags', []))}\n"
            status_text += f"   Cache Size: {trend_status.get('cache_size', 0)}\n\n"
            
            # Competition Analysis
            status_text += "🏆 COMPETITION ANALYSIS:\n"
            status_text += f"   Service: {'✅ Available' if competition_status.get('service_available') else '❌ Unavailable'}\n"
            status_text += f"   Competitor Profiles: {competition_status.get('competitor_profiles', 0)}\n"
            status_text += f"   Analysis Depth: {competition_status.get('analysis_depth', 'unknown')}\n\n"
            
            # Performance Tracking
            status_text += "📊 PERFORMANCE TRACKING:\n"
            status_text += f"   Service: {'✅ Available' if performance_status.get('service_available') else '❌ Unavailable'}\n"
            status_text += f"   Tracked Hashtags: {len(performance_status.get('tracked_hashtags', []))}\n"
            status_text += f"   Data Points: {performance_status.get('total_data_points', 0):,}\n"
            status_text += f"   Active Alerts: {performance_status.get('active_alerts', 0)}\n\n"
            
            status_text += f"Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            
        except Exception as e:
            status_text += f"❌ Error retrieving service status: {str(e)}\n"
            
        self.status_text.insert(tk.END, status_text)

def main():
    """Main function to run the GUI"""
    root = tk.Tk()
    app = HashtagOptimizerGUI(root)
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        logger.info("Application closed by user")
    except Exception as e:
        logger.error(f"Application error: {e}")
        messagebox.showerror("Application Error", f"An error occurred: {str(e)}")

if __name__ == "__main__":
    main()