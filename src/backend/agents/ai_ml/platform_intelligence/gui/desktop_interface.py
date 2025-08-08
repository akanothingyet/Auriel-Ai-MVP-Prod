"""
Desktop GUI Interface for Platform Intelligence
==============================================

Cross-platform desktop GUI with intelligence dashboard, trend visualization,
platform comparison tools, optimization recommendations, and performance tracking.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.dates as mdates
from matplotlib.figure import Figure
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import threading
import json
import os
import sys
from dataclasses import asdict
import logging

# Add parent directory to path to import platform intelligence components
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from intelligent_platform_profiles import IntelligentPlatformProfiles, Platform
from algorithm_understanding import Platform as PlatformEnum
from ..config.model_config import ModelConfig

logger = logging.getLogger(__name__)


class PlatformIntelligenceGUI:
    """Main desktop GUI for platform intelligence system."""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Auriel AI - Platform Intelligence Dashboard")
        self.root.geometry("1400x900")
        self.root.configure(bg='#f0f0f0')
        
        # Initialize platform intelligence system
        self.config = ModelConfig()
        self.intelligence_system = IntelligentPlatformProfiles(self.config)
        
        # GUI state
        self.current_platform = Platform.TIKTOK
        self.current_data = {}
        self.auto_refresh = tk.BooleanVar(value=True)
        self.refresh_interval = 30  # seconds
        
        # Colors and styles
        self.colors = {
            'primary': '#2196F3',
            'secondary': '#FF9800',
            'success': '#4CAF50',
            'warning': '#FFC107',
            'danger': '#F44336',
            'dark': '#212529',
            'light': '#F8F9FA',
            'background': '#FFFFFF'
        }
        
        self.setup_styles()
        self.create_widgets()
        self.setup_layout()
        self.load_initial_data()
        
        # Start auto-refresh if enabled
        self.start_auto_refresh()
    
    def setup_styles(self):
        """Setup custom styles for the GUI."""
        style = ttk.Style()
        
        # Configure button styles
        style.configure('Primary.TButton', 
                       background=self.colors['primary'],
                       foreground='white',
                       font=('Arial', 10, 'bold'))
        
        style.configure('Success.TButton',
                       background=self.colors['success'],
                       foreground='white',
                       font=('Arial', 10, 'bold'))
        
        style.configure('Warning.TButton',
                       background=self.colors['warning'],
                       foreground='black',
                       font=('Arial', 10, 'bold'))
        
        # Configure label styles
        style.configure('Title.TLabel',
                       font=('Arial', 16, 'bold'),
                       background=self.colors['light'])
        
        style.configure('Subtitle.TLabel',
                       font=('Arial', 12, 'bold'),
                       background=self.colors['light'])
        
        style.configure('Info.TLabel',
                       font=('Arial', 10),
                       background=self.colors['light'])
    
    def create_widgets(self):
        """Create all GUI widgets."""
        # Main menu
        self.create_menu()
        
        # Toolbar
        self.create_toolbar()
        
        # Main content area with tabs
        self.create_main_content()
        
        # Status bar
        self.create_status_bar()
    
    def create_menu(self):
        """Create main menu."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Load Data", command=self.load_data)
        file_menu.add_command(label="Save Report", command=self.save_report)
        file_menu.add_separator()
        file_menu.add_command(label="Export Intelligence", command=self.export_intelligence)
        file_menu.add_command(label="Import Intelligence", command=self.import_intelligence)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        # Analysis menu
        analysis_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Analysis", menu=analysis_menu)
        analysis_menu.add_command(label="Analyze Platform", command=self.analyze_platform)
        analysis_menu.add_command(label="Batch Analysis", command=self.batch_analysis)
        analysis_menu.add_command(label="Compare Platforms", command=self.compare_platforms)
        analysis_menu.add_separator()
        analysis_menu.add_command(label="Refresh Data", command=self.refresh_data)
        
        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="Security Monitor", command=self.open_security_monitor)
        tools_menu.add_command(label="Performance Monitor", command=self.open_performance_monitor)
        tools_menu.add_command(label="System Status", command=self.show_system_status)
        tools_menu.add_separator()
        tools_menu.add_command(label="Settings", command=self.open_settings)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="User Guide", command=self.show_user_guide)
        help_menu.add_command(label="About", command=self.show_about)
    
    def create_toolbar(self):
        """Create toolbar with quick actions."""
        toolbar = tk.Frame(self.root, bg=self.colors['light'], height=50)
        toolbar.pack(fill='x', padx=5, pady=5)
        
        # Platform selector
        tk.Label(toolbar, text="Platform:", bg=self.colors['light'], 
                font=('Arial', 10, 'bold')).pack(side='left', padx=5)
        
        self.platform_var = tk.StringVar(value=self.current_platform.value)
        platform_combo = ttk.Combobox(toolbar, textvariable=self.platform_var,
                                     values=[p.value for p in Platform],
                                     state='readonly', width=15)
        platform_combo.pack(side='left', padx=5)
        platform_combo.bind('<<ComboboxSelected>>', self.on_platform_changed)
        
        # Action buttons
        ttk.Button(toolbar, text="Analyze", 
                  command=self.analyze_platform,
                  style='Primary.TButton').pack(side='left', padx=5)
        
        ttk.Button(toolbar, text="Compare",
                  command=self.compare_platforms,
                  style='Success.TButton').pack(side='left', padx=5)
        
        ttk.Button(toolbar, text="Refresh",
                  command=self.refresh_data,
                  style='Warning.TButton').pack(side='left', padx=5)
        
        # Auto-refresh toggle
        tk.Checkbutton(toolbar, text="Auto-refresh", 
                      variable=self.auto_refresh,
                      bg=self.colors['light'],
                      command=self.toggle_auto_refresh).pack(side='right', padx=5)
        
        # System status indicator
        self.status_indicator = tk.Label(toolbar, text="●", 
                                       fg=self.colors['success'],
                                       bg=self.colors['light'],
                                       font=('Arial', 20))
        self.status_indicator.pack(side='right', padx=5)
    
    def create_main_content(self):
        """Create main content area with tabs."""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=5)
        
        # Dashboard tab
        self.dashboard_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.dashboard_frame, text="Dashboard")
        self.create_dashboard_tab()
        
        # Analytics tab
        self.analytics_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.analytics_frame, text="Analytics")
        self.create_analytics_tab()
        
        # Trends tab
        self.trends_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.trends_frame, text="Trends")
        self.create_trends_tab()
        
        # Optimization tab
        self.optimization_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.optimization_frame, text="Optimization")
        self.create_optimization_tab()
        
        # Performance tab
        self.performance_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.performance_frame, text="Performance")
        self.create_performance_tab()
        
        # Security tab
        self.security_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.security_frame, text="Security")
        self.create_security_tab()
    
    def create_dashboard_tab(self):
        """Create main dashboard tab."""
        # Left panel - Platform overview
        left_panel = tk.Frame(self.dashboard_frame, bg=self.colors['background'])
        left_panel.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        
        # Platform info
        platform_info_frame = tk.LabelFrame(left_panel, text="Platform Information",
                                           font=('Arial', 12, 'bold'))
        platform_info_frame.pack(fill='x', pady=5)
        
        self.platform_info_text = tk.Text(platform_info_frame, height=8, width=50,
                                         wrap='word', state='disabled')
        self.platform_info_text.pack(padx=5, pady=5)
        
        # Quick stats
        stats_frame = tk.LabelFrame(left_panel, text="Quick Statistics",
                                   font=('Arial', 12, 'bold'))
        stats_frame.pack(fill='x', pady=5)
        
        self.stats_labels = {}
        stats_data = ['Compatibility Score', 'Trend Score', 'Optimization Score', 'Risk Level']
        for i, stat in enumerate(stats_data):
            row = i // 2
            col = i % 2
            label = tk.Label(stats_frame, text=f"{stat}:", font=('Arial', 10, 'bold'))
            label.grid(row=row, column=col*2, sticky='w', padx=5, pady=2)
            
            value_label = tk.Label(stats_frame, text="N/A", font=('Arial', 10))
            value_label.grid(row=row, column=col*2+1, sticky='e', padx=5, pady=2)
            self.stats_labels[stat] = value_label
        
        # Right panel - Visualizations
        right_panel = tk.Frame(self.dashboard_frame, bg=self.colors['background'])
        right_panel.pack(side='right', fill='both', expand=True, padx=5, pady=5)
        
        # Platform comparison chart
        chart_frame = tk.LabelFrame(right_panel, text="Platform Comparison",
                                   font=('Arial', 12, 'bold'))
        chart_frame.pack(fill='both', expand=True, pady=5)
        
        self.dashboard_figure = Figure(figsize=(8, 6), dpi=100)
        self.dashboard_canvas = FigureCanvasTkAgg(self.dashboard_figure, chart_frame)
        self.dashboard_canvas.get_tk_widget().pack(fill='both', expand=True)
        
        # Recent recommendations
        recommendations_frame = tk.LabelFrame(right_panel, text="Recent Recommendations",
                                            font=('Arial', 12, 'bold'))
        recommendations_frame.pack(fill='x', pady=5)
        
        self.recommendations_text = tk.Text(recommendations_frame, height=6, width=50,
                                          wrap='word', state='disabled')
        self.recommendations_text.pack(padx=5, pady=5)
    
    def create_analytics_tab(self):
        """Create analytics tab."""
        # Left panel - Controls
        left_panel = tk.Frame(self.analytics_frame, width=300)
        left_panel.pack(side='left', fill='y', padx=5, pady=5)
        left_panel.pack_propagate(False)
        
        # Analysis controls
        controls_frame = tk.LabelFrame(left_panel, text="Analysis Controls",
                                     font=('Arial', 12, 'bold'))
        controls_frame.pack(fill='x', pady=5)
        
        # Content input
        tk.Label(controls_frame, text="Content Data:", font=('Arial', 10, 'bold')).pack(anchor='w', padx=5)
        self.content_text = tk.Text(controls_frame, height=8, width=35, wrap='word')
        self.content_text.pack(padx=5, pady=5)
        
        # Analysis buttons
        ttk.Button(controls_frame, text="Analyze Current Platform",
                  command=self.analyze_current_platform,
                  style='Primary.TButton').pack(pady=5)
        
        ttk.Button(controls_frame, text="Analyze All Platforms",
                  command=self.analyze_all_platforms,
                  style='Success.TButton').pack(pady=5)
        
        # Results panel
        results_frame = tk.LabelFrame(left_panel, text="Analysis Results",
                                    font=('Arial', 12, 'bold'))
        results_frame.pack(fill='both', expand=True, pady=5)
        
        self.results_text = tk.Text(results_frame, height=15, width=35,
                                   wrap='word', state='disabled')
        results_scrollbar = tk.Scrollbar(results_frame, orient='vertical',
                                       command=self.results_text.yview)
        self.results_text.config(yscrollcommand=results_scrollbar.set)
        self.results_text.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        results_scrollbar.pack(side='right', fill='y')
        
        # Right panel - Visualizations
        right_panel = tk.Frame(self.analytics_frame)
        right_panel.pack(side='right', fill='both', expand=True, padx=5, pady=5)
        
        # Analytics charts
        self.analytics_figure = Figure(figsize=(10, 8), dpi=100)
        self.analytics_canvas = FigureCanvasTkAgg(self.analytics_figure, right_panel)
        self.analytics_canvas.get_tk_widget().pack(fill='both', expand=True)
    
    def create_trends_tab(self):
        """Create trends visualization tab."""
        # Trends control panel
        control_panel = tk.Frame(self.trends_frame, height=100)
        control_panel.pack(fill='x', padx=5, pady=5)
        
        # Time range selector
        tk.Label(control_panel, text="Time Range:", font=('Arial', 10, 'bold')).pack(side='left', padx=5)
        
        self.time_range_var = tk.StringVar(value="7 days")
        time_combo = ttk.Combobox(control_panel, textvariable=self.time_range_var,
                                 values=["1 day", "7 days", "30 days", "90 days"],
                                 state='readonly', width=10)
        time_combo.pack(side='left', padx=5)
        
        # Trend type selector
        tk.Label(control_panel, text="Trend Type:", font=('Arial', 10, 'bold')).pack(side='left', padx=15)
        
        self.trend_type_var = tk.StringVar(value="All")
        trend_combo = ttk.Combobox(control_panel, textvariable=self.trend_type_var,
                                  values=["All", "Emerging", "Peak", "Declining"],
                                  state='readonly', width=12)
        trend_combo.pack(side='left', padx=5)
        
        # Update button
        ttk.Button(control_panel, text="Update Trends",
                  command=self.update_trends,
                  style='Primary.TButton').pack(side='left', padx=15)
        
        # Trends visualization
        trends_viz_frame = tk.Frame(self.trends_frame)
        trends_viz_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        self.trends_figure = Figure(figsize=(12, 8), dpi=100)
        self.trends_canvas = FigureCanvasTkAgg(self.trends_figure, trends_viz_frame)
        self.trends_canvas.get_tk_widget().pack(fill='both', expand=True)
    
    def create_optimization_tab(self):
        """Create optimization recommendations tab."""
        # Left panel - Optimization controls
        left_panel = tk.Frame(self.optimization_frame, width=350)
        left_panel.pack(side='left', fill='y', padx=5, pady=5)
        left_panel.pack_propagate(False)
        
        # Optimization targets
        targets_frame = tk.LabelFrame(left_panel, text="Optimization Targets",
                                     font=('Arial', 12, 'bold'))
        targets_frame.pack(fill='x', pady=5)
        
        self.optimization_targets = {}
        targets = ['Engagement', 'Reach', 'Conversion', 'Retention']
        for target in targets:
            var = tk.BooleanVar(value=True)
            tk.Checkbutton(targets_frame, text=target, variable=var).pack(anchor='w', padx=5)
            self.optimization_targets[target] = var
        
        # Platform selection for optimization
        platform_frame = tk.LabelFrame(left_panel, text="Target Platforms",
                                      font=('Arial', 12, 'bold'))
        platform_frame.pack(fill='x', pady=5)
        
        self.optimization_platforms = {}
        for platform in Platform:
            var = tk.BooleanVar(value=True)
            tk.Checkbutton(platform_frame, text=platform.value, variable=var).pack(anchor='w', padx=5)
            self.optimization_platforms[platform] = var
        
        # Generate recommendations button
        ttk.Button(left_panel, text="Generate Recommendations",
                  command=self.generate_recommendations,
                  style='Primary.TButton').pack(pady=10)
        
        # Right panel - Recommendations display
        right_panel = tk.Frame(self.optimization_frame)
        right_panel.pack(side='right', fill='both', expand=True, padx=5, pady=5)
        
        # Recommendations tree
        recommendations_frame = tk.LabelFrame(right_panel, text="Optimization Recommendations",
                                            font=('Arial', 12, 'bold'))
        recommendations_frame.pack(fill='both', expand=True, pady=5)
        
        # Treeview for recommendations
        self.recommendations_tree = ttk.Treeview(recommendations_frame,
                                               columns=('Platform', 'Type', 'Priority', 'Impact'),
                                               show='headings')
        self.recommendations_tree.heading('Platform', text='Platform')
        self.recommendations_tree.heading('Type', text='Type')
        self.recommendations_tree.heading('Priority', text='Priority')
        self.recommendations_tree.heading('Impact', text='Impact')
        
        # Configure column widths
        self.recommendations_tree.column('Platform', width=100)
        self.recommendations_tree.column('Type', width=150)
        self.recommendations_tree.column('Priority', width=80)
        self.recommendations_tree.column('Impact', width=80)
        
        self.recommendations_tree.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Recommendation details
        details_frame = tk.LabelFrame(right_panel, text="Recommendation Details",
                                     font=('Arial', 12, 'bold'))
        details_frame.pack(fill='x', pady=5)
        
        self.recommendation_details = tk.Text(details_frame, height=8, wrap='word', state='disabled')
        self.recommendation_details.pack(fill='x', padx=5, pady=5)
        
        # Bind selection event
        self.recommendations_tree.bind('<<TreeviewSelect>>', self.on_recommendation_selected)
    
    def create_performance_tab(self):
        """Create performance monitoring tab."""
        # Performance metrics
        metrics_frame = tk.LabelFrame(self.performance_frame, text="System Performance",
                                     font=('Arial', 12, 'bold'))
        metrics_frame.pack(fill='x', padx=5, pady=5)
        
        # Performance indicators
        indicators_frame = tk.Frame(metrics_frame)
        indicators_frame.pack(fill='x', padx=5, pady=5)
        
        self.performance_labels = {}
        performance_metrics = ['CPU Usage', 'Memory Usage', 'Response Time', 'Success Rate']
        for i, metric in enumerate(performance_metrics):
            col = i % 4
            label = tk.Label(indicators_frame, text=f"{metric}:", font=('Arial', 10, 'bold'))
            label.grid(row=0, column=col*2, sticky='w', padx=5, pady=2)
            
            value_label = tk.Label(indicators_frame, text="N/A", font=('Arial', 10))
            value_label.grid(row=0, column=col*2+1, sticky='e', padx=5, pady=2)
            self.performance_labels[metric] = value_label
        
        # Performance charts
        charts_frame = tk.Frame(self.performance_frame)
        charts_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        self.performance_figure = Figure(figsize=(12, 8), dpi=100)
        self.performance_canvas = FigureCanvasTkAgg(self.performance_figure, charts_frame)
        self.performance_canvas.get_tk_widget().pack(fill='both', expand=True)
    
    def create_security_tab(self):
        """Create security monitoring tab."""
        # Security status
        status_frame = tk.LabelFrame(self.security_frame, text="Security Status",
                                   font=('Arial', 12, 'bold'))
        status_frame.pack(fill='x', padx=5, pady=5)
        
        self.security_status_text = tk.Text(status_frame, height=6, wrap='word', state='disabled')
        self.security_status_text.pack(fill='x', padx=5, pady=5)
        
        # Security events
        events_frame = tk.LabelFrame(self.security_frame, text="Recent Security Events",
                                   font=('Arial', 12, 'bold'))
        events_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Security events tree
        self.security_tree = ttk.Treeview(events_frame,
                                        columns=('Time', 'Type', 'Severity', 'Source'),
                                        show='headings')
        self.security_tree.heading('Time', text='Time')
        self.security_tree.heading('Type', text='Type')
        self.security_tree.heading('Severity', text='Severity')
        self.security_tree.heading('Source', text='Source')
        
        self.security_tree.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Security controls
        controls_frame = tk.Frame(self.security_frame)
        controls_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Button(controls_frame, text="Export Security Log",
                  command=self.export_security_log,
                  style='Primary.TButton').pack(side='left', padx=5)
        
        ttk.Button(controls_frame, text="Generate Security Report",
                  command=self.generate_security_report,
                  style='Success.TButton').pack(side='left', padx=5)
    
    def create_status_bar(self):
        """Create status bar."""
        self.status_bar = tk.Frame(self.root, bg=self.colors['dark'], height=25)
        self.status_bar.pack(fill='x', side='bottom')
        
        self.status_label = tk.Label(self.status_bar, text="Ready",
                                   bg=self.colors['dark'], fg='white',
                                   font=('Arial', 9))
        self.status_label.pack(side='left', padx=5)
        
        self.time_label = tk.Label(self.status_bar, text="",
                                 bg=self.colors['dark'], fg='white',
                                 font=('Arial', 9))
        self.time_label.pack(side='right', padx=5)
        
        # Update time every second
        self.update_time()
    
    def setup_layout(self):
        """Setup the main layout."""
        # Configure grid weights
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
    
    def load_initial_data(self):
        """Load initial data and update displays."""
        self.update_status("Loading initial data...")
        
        # Load system status
        system_status = self.intelligence_system.get_system_status()
        self.update_dashboard(system_status)
        
        # Load platform profile
        platform_profile = self.intelligence_system.get_platform_profile(self.current_platform)
        self.update_platform_info(platform_profile)
        
        self.update_status("Ready")
    
    def update_status(self, message: str):
        """Update status bar message."""
        self.status_label.config(text=message)
        self.root.update_idletasks()
    
    def update_time(self):
        """Update time in status bar."""
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.time_label.config(text=current_time)
        self.root.after(1000, self.update_time)
    
    def on_platform_changed(self, event):
        """Handle platform selection change."""
        self.current_platform = Platform(self.platform_var.get())
        self.update_platform_info(
            self.intelligence_system.get_platform_profile(self.current_platform)
        )
    
    def analyze_platform(self):
        """Analyze current platform."""
        self.update_status("Analyzing platform...")
        
        # Get content from input if available
        content_data = {"content": "Sample content for analysis"}
        
        # Perform analysis in background thread
        threading.Thread(target=self._analyze_platform_thread, 
                        args=(content_data,), daemon=True).start()
    
    def _analyze_platform_thread(self, content_data):
        """Background thread for platform analysis."""
        try:
            result = self.intelligence_system.analyze_platform(
                self.current_platform, content_data
            )
            
            # Update GUI in main thread
            self.root.after(0, self._update_analysis_results, result)
            
        except Exception as e:
            self.root.after(0, self._show_error, f"Analysis failed: {str(e)}")
    
    def _update_analysis_results(self, result):
        """Update GUI with analysis results."""
        if result.get('success'):
            self.update_results_display(result['analysis'])
            self.update_status("Analysis completed successfully")
        else:
            self._show_error(f"Analysis failed: {result.get('error', 'Unknown error')}")
    
    def _show_error(self, message):
        """Show error message."""
        messagebox.showerror("Error", message)
        self.update_status("Error occurred")
    
    def update_dashboard(self, system_status):
        """Update dashboard display."""
        # Update system status indicator
        if system_status['status'] == 'running':
            self.status_indicator.config(fg=self.colors['success'])
        else:
            self.status_indicator.config(fg=self.colors['warning'])
        
        # Update performance metrics
        if 'performance_metrics' in system_status:
            metrics = system_status['performance_metrics']
            for metric, value in metrics.items():
                if metric in self.performance_labels:
                    self.performance_labels[metric].config(text=f"{value:.2f}")
    
    def update_platform_info(self, platform_profile):
        """Update platform information display."""
        self.platform_info_text.config(state='normal')
        self.platform_info_text.delete(1.0, tk.END)
        
        if 'error' not in platform_profile:
            info_text = f"Platform: {platform_profile['platform']}\n"
            info_text += f"Profile Type: {platform_profile['profile_type']}\n"
            info_text += f"Last Updated: {platform_profile['last_updated']}\n"
            info_text += f"Learning Status: {platform_profile['learning_status']}\n"
            info_text += f"Version: {platform_profile['version']}\n"
            
            self.platform_info_text.insert(tk.END, info_text)
            
            # Update confidence scores
            if 'confidence_scores' in platform_profile:
                for score_type, score in platform_profile['confidence_scores'].items():
                    if score_type in ['algorithm', 'audience', 'timing', 'features']:
                        stat_name = f"{score_type.title()} Score"
                        if stat_name in self.stats_labels:
                            self.stats_labels[stat_name].config(text=f"{score:.2f}")
        
        self.platform_info_text.config(state='disabled')
    
    def update_results_display(self, analysis_results):
        """Update analysis results display."""
        # Update results text
        self.results_text.config(state='normal')
        self.results_text.delete(1.0, tk.END)
        
        results_text = "Analysis Results:\n\n"
        for key, value in analysis_results.items():
            results_text += f"{key.replace('_', ' ').title()}:\n"
            if isinstance(value, dict):
                for subkey, subvalue in value.items():
                    results_text += f"  {subkey}: {subvalue}\n"
            else:
                results_text += f"  {value}\n"
            results_text += "\n"
        
        self.results_text.insert(tk.END, results_text)
        self.results_text.config(state='disabled')
        
        # Update analytics visualization
        self.update_analytics_visualization(analysis_results)
    
    def update_analytics_visualization(self, analysis_results):
        """Update analytics visualization."""
        self.analytics_figure.clear()
        
        # Create subplots
        ax1 = self.analytics_figure.add_subplot(221)
        ax2 = self.analytics_figure.add_subplot(222)
        ax3 = self.analytics_figure.add_subplot(223)
        ax4 = self.analytics_figure.add_subplot(224)
        
        # Sample data for visualization
        platforms = ['TikTok', 'YouTube', 'Instagram', 'Twitter']
        scores = [0.85, 0.78, 0.92, 0.73]
        
        # Bar chart - Platform scores
        ax1.bar(platforms, scores, color=[self.colors['primary'], self.colors['secondary'], 
                                         self.colors['success'], self.colors['warning']])
        ax1.set_title('Platform Compatibility Scores')
        ax1.set_ylabel('Score')
        
        # Line chart - Trend over time
        dates = pd.date_range(start='2024-01-01', periods=30, freq='D')
        trend_data = np.random.random(30) * 0.3 + 0.7
        ax2.plot(dates, trend_data, color=self.colors['primary'])
        ax2.set_title('Performance Trend')
        ax2.set_ylabel('Score')
        
        # Pie chart - Feature distribution
        features = ['Visual', 'Audio', 'Text', 'Interactive']
        sizes = [30, 25, 20, 25]
        ax3.pie(sizes, labels=features, autopct='%1.1f%%')
        ax3.set_title('Feature Distribution')
        
        # Scatter plot - Engagement vs Reach
        engagement = np.random.random(20) * 100
        reach = np.random.random(20) * 1000
        ax4.scatter(engagement, reach, color=self.colors['secondary'], alpha=0.6)
        ax4.set_title('Engagement vs Reach')
        ax4.set_xlabel('Engagement')
        ax4.set_ylabel('Reach')
        
        self.analytics_figure.tight_layout()
        self.analytics_canvas.draw()
    
    def start_auto_refresh(self):
        """Start auto-refresh timer."""
        if self.auto_refresh.get():
            self.refresh_data()
            self.root.after(self.refresh_interval * 1000, self.start_auto_refresh)
    
    def toggle_auto_refresh(self):
        """Toggle auto-refresh."""
        if self.auto_refresh.get():
            self.start_auto_refresh()
    
    def refresh_data(self):
        """Refresh all data displays."""
        if not self.auto_refresh.get():
            self.update_status("Refreshing data...")
        
        # Refresh system status
        system_status = self.intelligence_system.get_system_status()
        self.update_dashboard(system_status)
        
        # Refresh platform info
        platform_profile = self.intelligence_system.get_platform_profile(self.current_platform)
        self.update_platform_info(platform_profile)
        
        if not self.auto_refresh.get():
            self.update_status("Data refreshed")
    
    def run(self):
        """Run the GUI application."""
        self.root.mainloop()
    
    # Menu command implementations
    def load_data(self):
        """Load data from file."""
        filename = filedialog.askopenfilename(
            title="Load Data",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            try:
                with open(filename, 'r') as f:
                    data = json.load(f)
                messagebox.showinfo("Success", "Data loaded successfully")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load data: {str(e)}")
    
    def save_report(self):
        """Save analysis report."""
        filename = filedialog.asksaveasfilename(
            title="Save Report",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            try:
                report_data = {
                    'timestamp': datetime.now().isoformat(),
                    'platform': self.current_platform.value,
                    'system_status': self.intelligence_system.get_system_status()
                }
                with open(filename, 'w') as f:
                    json.dump(report_data, f, indent=2, default=str)
                messagebox.showinfo("Success", "Report saved successfully")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save report: {str(e)}")
    
    def export_intelligence(self):
        """Export intelligence data."""
        filename = filedialog.asksaveasfilename(
            title="Export Intelligence Data",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            try:
                self.intelligence_system.export_intelligence_data(filename)
                messagebox.showinfo("Success", "Intelligence data exported successfully")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export data: {str(e)}")
    
    def import_intelligence(self):
        """Import intelligence data."""
        filename = filedialog.askopenfilename(
            title="Import Intelligence Data",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            try:
                self.intelligence_system.load_intelligence_data(filename)
                messagebox.showinfo("Success", "Intelligence data imported successfully")
                self.refresh_data()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to import data: {str(e)}")
    
    def analyze_current_platform(self):
        """Analyze current platform with provided content."""
        content = self.content_text.get(1.0, tk.END).strip()
        if not content:
            messagebox.showwarning("Warning", "Please enter content to analyze")
            return
        
        self.update_status("Analyzing content...")
        content_data = {"content": content}
        
        threading.Thread(target=self._analyze_platform_thread, 
                        args=(content_data,), daemon=True).start()
    
    def analyze_all_platforms(self):
        """Analyze content across all platforms."""
        content = self.content_text.get(1.0, tk.END).strip()
        if not content:
            messagebox.showwarning("Warning", "Please enter content to analyze")
            return
        
        self.update_status("Analyzing across all platforms...")
        content_data = {"content": content}
        
        threading.Thread(target=self._batch_analyze_thread, 
                        args=(content_data,), daemon=True).start()
    
    def _batch_analyze_thread(self, content_data):
        """Background thread for batch analysis."""
        try:
            result = self.intelligence_system.batch_analyze_platforms(
                content_data, list(Platform)
            )
            
            # Update GUI in main thread
            self.root.after(0, self._update_batch_results, result)
            
        except Exception as e:
            self.root.after(0, self._show_error, f"Batch analysis failed: {str(e)}")
    
    def _update_batch_results(self, result):
        """Update GUI with batch analysis results."""
        if result.get('success'):
            # Update results display with batch results
            self.results_text.config(state='normal')
            self.results_text.delete(1.0, tk.END)
            
            results_text = "Batch Analysis Results:\n\n"
            for platform, analysis in result['batch_results'].items():
                results_text += f"{platform}:\n"
                if analysis.get('success'):
                    results_text += f"  Processing Time: {analysis['processing_time']:.2f}s\n"
                    results_text += f"  Recommendations: {len(analysis.get('recommendations', []))}\n"
                else:
                    results_text += f"  Error: {analysis.get('error', 'Unknown error')}\n"
                results_text += "\n"
            
            self.results_text.insert(tk.END, results_text)
            self.results_text.config(state='disabled')
            
            self.update_status("Batch analysis completed successfully")
        else:
            self._show_error(f"Batch analysis failed: {result.get('error', 'Unknown error')}")
    
    def compare_platforms(self):
        """Compare platforms functionality."""
        messagebox.showinfo("Compare Platforms", "Platform comparison feature coming soon!")
    
    def batch_analysis(self):
        """Batch analysis functionality."""
        messagebox.showinfo("Batch Analysis", "Batch analysis feature coming soon!")
    
    def open_security_monitor(self):
        """Open security monitor."""
        messagebox.showinfo("Security Monitor", "Security monitor feature coming soon!")
    
    def open_performance_monitor(self):
        """Open performance monitor."""
        messagebox.showinfo("Performance Monitor", "Performance monitor feature coming soon!")
    
    def show_system_status(self):
        """Show system status dialog."""
        status = self.intelligence_system.get_system_status()
        status_text = f"System Status: {status['status']}\n"
        status_text += f"Uptime: {status['uptime_hours']:.1f} hours\n"
        status_text += f"Total Requests: {status['system_stats']['total_requests']}\n"
        status_text += f"Success Rate: {status['system_stats']['successful_requests'] / max(status['system_stats']['total_requests'], 1) * 100:.1f}%\n"
        
        messagebox.showinfo("System Status", status_text)
    
    def open_settings(self):
        """Open settings dialog."""
        messagebox.showinfo("Settings", "Settings feature coming soon!")
    
    def show_user_guide(self):
        """Show user guide."""
        messagebox.showinfo("User Guide", "User guide feature coming soon!")
    
    def show_about(self):
        """Show about dialog."""
        about_text = """Auriel AI - Platform Intelligence Dashboard
        
Version: 1.0.0
Copyright © 2024 Auriel AI

Advanced AI-powered platform intelligence system for content optimization and performance analysis across social media platforms.
        """
        messagebox.showinfo("About", about_text)
    
    def update_trends(self):
        """Update trends visualization."""
        self.trends_figure.clear()
        
        # Create trend visualization
        ax = self.trends_figure.add_subplot(111)
        
        # Sample trend data
        dates = pd.date_range(start='2024-01-01', periods=30, freq='D')
        trend1 = np.random.random(30) * 0.3 + 0.7
        trend2 = np.random.random(30) * 0.4 + 0.6
        trend3 = np.random.random(30) * 0.2 + 0.8
        
        ax.plot(dates, trend1, label='Trend 1', color=self.colors['primary'])
        ax.plot(dates, trend2, label='Trend 2', color=self.colors['secondary'])
        ax.plot(dates, trend3, label='Trend 3', color=self.colors['success'])
        
        ax.set_title('Trend Analysis')
        ax.set_xlabel('Date')
        ax.set_ylabel('Trend Score')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        self.trends_figure.tight_layout()
        self.trends_canvas.draw()
    
    def generate_recommendations(self):
        """Generate optimization recommendations."""
        self.update_status("Generating recommendations...")
        
        # Get selected platforms
        selected_platforms = [
            platform for platform, var in self.optimization_platforms.items()
            if var.get()
        ]
        
        if not selected_platforms:
            messagebox.showwarning("Warning", "Please select at least one platform")
            return
        
        # Clear existing recommendations
        for item in self.recommendations_tree.get_children():
            self.recommendations_tree.delete(item)
        
        # Generate sample recommendations
        recommendations = [
            ("TikTok", "Timing", "High", "25%"),
            ("YouTube", "Duration", "Medium", "15%"),
            ("Instagram", "Visual", "High", "30%"),
            ("Twitter", "Hashtags", "Low", "10%"),
        ]
        
        for rec in recommendations:
            self.recommendations_tree.insert('', 'end', values=rec)
        
        self.update_status("Recommendations generated")
    
    def on_recommendation_selected(self, event):
        """Handle recommendation selection."""
        selection = self.recommendations_tree.selection()
        if selection:
            item = self.recommendations_tree.item(selection[0])
            values = item['values']
            
            # Show recommendation details
            details_text = f"Platform: {values[0]}\n"
            details_text += f"Type: {values[1]}\n"
            details_text += f"Priority: {values[2]}\n"
            details_text += f"Expected Impact: {values[3]}\n\n"
            details_text += "Implementation Steps:\n"
            details_text += "1. Analyze current performance\n"
            details_text += "2. Implement optimization\n"
            details_text += "3. Monitor results\n"
            
            self.recommendation_details.config(state='normal')
            self.recommendation_details.delete(1.0, tk.END)
            self.recommendation_details.insert(tk.END, details_text)
            self.recommendation_details.config(state='disabled')
    
    def export_security_log(self):
        """Export security log."""
        filename = filedialog.asksaveasfilename(
            title="Export Security Log",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            try:
                self.intelligence_system.security_manager.export_security_logs(filename)
                messagebox.showinfo("Success", "Security log exported successfully")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export security log: {str(e)}")
    
    def generate_security_report(self):
        """Generate security report."""
        try:
            report = self.intelligence_system.security_manager.generate_security_report()
            
            # Display report in security status text
            self.security_status_text.config(state='normal')
            self.security_status_text.delete(1.0, tk.END)
            
            report_text = "Security Report:\n\n"
            report_text += f"Status: {report['security_status']['active_threats']} active threats\n"
            report_text += f"Threats Detected (24h): {report['threat_analysis_24h']['total_threats']}\n"
            report_text += f"Average Risk Score: {report['audit_summary']['avg_risk_score']:.2f}\n"
            
            self.security_status_text.insert(tk.END, report_text)
            self.security_status_text.config(state='disabled')
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate security report: {str(e)}")


def main():
    """Main entry point."""
    try:
        app = PlatformIntelligenceGUI()
        app.run()
    except Exception as e:
        logger.error(f"Failed to start GUI: {str(e)}")
        messagebox.showerror("Error", f"Failed to start application: {str(e)}")


if __name__ == "__main__":
    main()