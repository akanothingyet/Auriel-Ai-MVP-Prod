"""
Optimal Timing Dashboard
========================

Cross-platform GUI for the Posting Time Optimization System.
Features:
- Real-time optimal timing recommendations
- Global audience activity heatmap
- Platform-specific timing analysis
- Event-based timing opportunities
- Interactive scheduling interface

Follows Auriel AI design system with violet theme (#8B5CF6) and dark mode.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import tkinter.font as tkFont
from typing import Dict, List, Optional, Any, Tuple
import json
import threading
from datetime import datetime, timedelta, timezone
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import seaborn as sns
import pandas as pd
from PIL import Image, ImageTk
import webbrowser
import asyncio

# Import our timing optimization systems
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'agents', 'ai_ml'))

from platform_intelligence.posting_time_optimization_engine import (
    PostingTimeOptimizationEngine, AudienceActivityData, PostingTimeRecommendation
)
from platform_intelligence.timezone_optimization_system import TimezoneOptimizationSystem, TimezoneStrategy
from platform_intelligence.platform_timing_analyzer import PlatformTimingAnalyzer, ContentFormat
from platform_intelligence.event_timing_system import EventTimingSystem
from platform_intelligence.optimal_timing_detector import Platform


class AurielTimingDashboard:
    """Main timing optimization dashboard following Auriel AI design system."""
    
    def __init__(self):
        # Initialize timing systems
        self.posting_engine = PostingTimeOptimizationEngine()
        self.timezone_system = TimezoneOptimizationSystem()
        self.platform_analyzer = PlatformTimingAnalyzer()
        self.event_system = EventTimingSystem()
        
        # UI state
        self.current_recommendations = []
        self.selected_platforms = [Platform.TIKTOK, Platform.INSTAGRAM, Platform.YOUTUBE]
        self.audience_data = {}
        
        # Initialize UI
        self._setup_ui()
        self._apply_auriel_theme()
        self._create_layouts()
        self._initialize_dashboard()
        
    def _setup_ui(self) -> None:
        """Setup main window and UI components."""
        self.root = tk.Tk()
        self.root.title("Auriel AI - Posting Time Optimization Dashboard")
        self.root.geometry("1600x1000")
        self.root.configure(bg='#0A0A0A')  # Auriel dark background
        self.root.resizable(True, True)
        
        # Configure window icon (would use actual Auriel logo)
        try:
            # self.root.iconbitmap('auriel_logo.ico')  # Uncomment with actual logo
            pass
        except:
            pass
        
        # Setup fonts
        self.fonts = {
            'heading': tkFont.Font(family='Inter', size=18, weight='bold'),
            'subheading': tkFont.Font(family='Inter', size=14, weight='bold'),
            'body': tkFont.Font(family='Inter', size=11),
            'small': tkFont.Font(family='Inter', size=9),
            'mono': tkFont.Font(family='Consolas', size=10)
        }
    
    def _apply_auriel_theme(self) -> None:
        """Apply Auriel AI design system colors and styling."""
        
        # Auriel AI Color Palette
        self.colors = {
            # Primary violet colors
            'violet_500': '#8B5CF6',      # Primary brand color
            'violet_600': '#7C3AED',
            'violet_400': '#A78BFA',
            'violet_300': '#C4B5FD',
            'violet_200': '#DDD6FE',
            'violet_100': '#EDE9FE',
            
            # Critical purple for negative metrics
            'critical_purple': '#B47AFF',
            'critical_purple_dark': '#9B59FF',
            'critical_purple_light': '#D9A3FF',
            
            # Neutral colors
            'neutral_950': '#0A0A0A',     # Background
            'neutral_900': '#171717',
            'neutral_850': '#1F1F1F',     # Card background
            'neutral_800': '#262626',
            'neutral_700': '#404040',     # Borders
            'neutral_600': '#525252',
            'neutral_400': '#A3A3A3',     # Secondary text
            'neutral_200': '#E5E5E5',
            'neutral_50': '#FAFAFA',      # Primary text
            
            # Status colors
            'success_500': '#22C55E',
            'danger_500': '#EF4444',
            'warning_500': '#F59E0B',
            
            # Chart colors (violet variations)
            'chart_1': '#8B5CF6',
            'chart_2': '#C084FC',
            'chart_3': '#A855F7',
            'chart_4': '#D8B4FE',
            'chart_5': '#9333EA',
            'chart_6': '#E879F9',
            'chart_7': '#7E22CE'
        }
        
        # Configure ttk styles
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure notebook (tab) styles
        style.configure('Auriel.TNotebook', 
                       background=self.colors['neutral_950'],
                       borderwidth=0,
                       tabmargins=[2, 5, 2, 0])
        
        style.configure('Auriel.TNotebook.Tab',
                       background=self.colors['neutral_850'],
                       foreground=self.colors['neutral_400'],
                       padding=[24, 12],
                       borderwidth=0,
                       focuscolor='none')
        
        style.map('Auriel.TNotebook.Tab',
                 background=[('selected', self.colors['violet_500']),
                           ('active', self.colors['neutral_700'])],
                 foreground=[('selected', self.colors['neutral_50']),
                           ('active', self.colors['neutral_50'])])
        
        # Configure button styles
        style.configure('Auriel.TButton',
                       background=self.colors['violet_500'],
                       foreground=self.colors['neutral_50'],
                       borderwidth=0,
                       padding=[16, 8],
                       relief='flat',
                       focuscolor='none')
        
        style.map('Auriel.TButton',
                 background=[('active', self.colors['violet_600']),
                           ('pressed', self.colors['violet_600'])])
        
        # Configure secondary button
        style.configure('Secondary.TButton',
                       background=self.colors['neutral_700'],
                       foreground=self.colors['neutral_50'],
                       borderwidth=1,
                       padding=[16, 8],
                       relief='flat')
        
        # Configure frame styles
        style.configure('Auriel.TFrame',
                       background=self.colors['neutral_950'],
                       borderwidth=0)
        
        style.configure('Card.TFrame',
                       background=self.colors['neutral_850'],
                       relief='flat',
                       borderwidth=1)
        
        # Configure label styles
        style.configure('Heading.TLabel',
                       background=self.colors['neutral_950'],
                       foreground=self.colors['neutral_50'],
                       font=self.fonts['heading'])
        
        style.configure('Subheading.TLabel',
                       background=self.colors['neutral_850'],
                       foreground=self.colors['neutral_50'],
                       font=self.fonts['subheading'])
        
        style.configure('Body.TLabel',
                       background=self.colors['neutral_850'],
                       foreground=self.colors['neutral_400'],
                       font=self.fonts['body'])
        
        style.configure('Success.TLabel',
                       background=self.colors['neutral_850'],
                       foreground=self.colors['success_500'],
                       font=self.fonts['body'])
        
        style.configure('Warning.TLabel',
                       background=self.colors['neutral_850'],
                       foreground=self.colors['warning_500'],
                       font=self.fonts['body'])
        
        style.configure('Danger.TLabel',
                       background=self.colors['neutral_850'],
                       foreground=self.colors['danger_500'],
                       font=self.fonts['body'])
    
    def _create_layouts(self) -> None:
        """Create main layout structure."""
        
        # Main container
        self.main_frame = ttk.Frame(self.root, style='Auriel.TFrame')
        self.main_frame.pack(fill='both', expand=True, padx=16, pady=16)
        
        # Header section
        self.header_frame = ttk.Frame(self.main_frame, style='Card.TFrame')
        self.header_frame.pack(fill='x', pady=(0, 16))
        self._create_header()
        
        # Main content area with notebook tabs
        self.notebook = ttk.Notebook(self.main_frame, style='Auriel.TNotebook')
        self.notebook.pack(fill='both', expand=True)
        
        # Create tabs
        self._create_dashboard_tab()
        self._create_heatmap_tab()
        self._create_platform_analysis_tab()
        self._create_event_opportunities_tab()
        self._create_scheduling_tab()
        
        # Status bar
        self.status_frame = ttk.Frame(self.main_frame, style='Card.TFrame')
        self.status_frame.pack(fill='x', pady=(16, 0))
        self._create_status_bar()
    
    def _create_header(self) -> None:
        """Create dashboard header."""
        
        header_container = ttk.Frame(self.header_frame, style='Card.TFrame')
        header_container.pack(fill='x', padx=24, pady=16)
        
        # Left side - Title and subtitle
        left_frame = ttk.Frame(header_container, style='Card.TFrame')
        left_frame.pack(side='left', fill='both', expand=True)
        
        title_label = ttk.Label(left_frame, text="Posting Time Optimization", 
                              style='Heading.TLabel')
        title_label.pack(anchor='w')
        
        subtitle_label = ttk.Label(left_frame, 
                                 text="Maximize engagement with AI-powered timing optimization",
                                 style='Body.TLabel')
        subtitle_label.pack(anchor='w', pady=(4, 0))
        
        # Right side - Platform selection and actions
        right_frame = ttk.Frame(header_container, style='Card.TFrame')
        right_frame.pack(side='right')
        
        # Platform selection frame
        platform_frame = ttk.Frame(right_frame, style='Card.TFrame')
        platform_frame.pack(pady=(0, 8))
        
        ttk.Label(platform_frame, text="Target Platforms:", 
                 style='Body.TLabel').pack(side='left', padx=(0, 8))
        
        # Platform checkboxes
        self.platform_vars = {}
        for platform in [Platform.TIKTOK, Platform.INSTAGRAM, Platform.YOUTUBE, Platform.TWITTER]:
            var = tk.BooleanVar(value=platform in self.selected_platforms)
            self.platform_vars[platform] = var
            
            cb = tk.Checkbutton(platform_frame, text=platform.value.title(),
                              variable=var,
                              bg=self.colors['neutral_850'],
                              fg=self.colors['neutral_50'],
                              selectcolor=self.colors['violet_500'],
                              activebackground=self.colors['neutral_700'],
                              activeforeground=self.colors['neutral_50'],
                              font=self.fonts['body'],
                              command=self._update_selected_platforms)
            cb.pack(side='left', padx=4)
        
        # Action buttons
        action_frame = ttk.Frame(right_frame, style='Card.TFrame')
        action_frame.pack()
        
        ttk.Button(action_frame, text="Refresh Data", 
                  style='Secondary.TButton',
                  command=self._refresh_dashboard).pack(side='left', padx=(0, 8))
        
        ttk.Button(action_frame, text="Get Recommendations", 
                  style='Auriel.TButton',
                  command=self._get_timing_recommendations).pack(side='left')
    
    def _create_dashboard_tab(self) -> None:
        """Create main dashboard tab with overview and recommendations."""
        
        dashboard_frame = ttk.Frame(self.notebook, style='Auriel.TFrame')
        self.notebook.add(dashboard_frame, text="Dashboard")
        
        # Create scrollable content
        canvas = tk.Canvas(dashboard_frame, bg=self.colors['neutral_950'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(dashboard_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas, style='Auriel.TFrame')
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Dashboard content
        self._create_overview_section(scrollable_frame)
        self._create_recommendations_section(scrollable_frame)
        self._create_quick_stats_section(scrollable_frame)
        
        # Store reference
        self.dashboard_content = scrollable_frame
        
        # Bind mousewheel to canvas
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
    
    def _create_overview_section(self, parent) -> None:
        """Create overview section with key metrics."""
        
        # Section header
        overview_header = ttk.Frame(parent, style='Auriel.TFrame')
        overview_header.pack(fill='x', padx=16, pady=(16, 8))
        
        ttk.Label(overview_header, text="Overview", 
                 style='Subheading.TLabel').pack(anchor='w')
        
        # Metrics cards container
        metrics_frame = ttk.Frame(parent, style='Auriel.TFrame')
        metrics_frame.pack(fill='x', padx=16, pady=(0, 24))
        
        # Create metric cards
        self.metric_cards = {}
        metrics = [
            ("Optimal Window", "Next 2 hours", "success", "Based on audience activity"),
            ("Expected Boost", "25-40%", "success", "Above baseline engagement"),
            ("Competition Level", "Medium", "warning", "Moderate content saturation"),
            ("Global Coverage", "85%", "success", "Timezone optimization active")
        ]
        
        for i, (title, value, status, description) in enumerate(metrics):
            card = self._create_metric_card(metrics_frame, title, value, status, description)
            card.grid(row=0, column=i, padx=8, pady=8, sticky='ew')
            self.metric_cards[title.lower().replace(' ', '_')] = card
        
        # Configure grid weights
        for i in range(4):
            metrics_frame.grid_columnconfigure(i, weight=1)
    
    def _create_metric_card(self, parent, title: str, value: str, 
                           status: str, description: str) -> ttk.Frame:
        """Create individual metric card."""
        
        card = ttk.Frame(parent, style='Card.TFrame')
        card_content = ttk.Frame(card, style='Card.TFrame')
        card_content.pack(fill='both', expand=True, padx=16, pady=12)
        
        # Status indicator
        status_colors = {
            'success': self.colors['success_500'],
            'warning': self.colors['warning_500'],
            'danger': self.colors['danger_500']
        }
        
        indicator = tk.Frame(card_content, bg=status_colors.get(status, self.colors['violet_500']),
                           height=3)
        indicator.pack(fill='x', pady=(0, 8))
        
        # Title
        ttk.Label(card_content, text=title, style='Body.TLabel').pack(anchor='w')
        
        # Value
        value_label = tk.Label(card_content, text=value,
                             bg=self.colors['neutral_850'],
                             fg=self.colors['neutral_50'],
                             font=self.fonts['heading'])
        value_label.pack(anchor='w', pady=(4, 8))
        
        # Description
        desc_label = tk.Label(card_content, text=description,
                            bg=self.colors['neutral_850'],
                            fg=self.colors['neutral_400'],
                            font=self.fonts['small'],
                            wraplength=200,
                            justify='left')
        desc_label.pack(anchor='w')
        
        return card
    
    def _create_recommendations_section(self, parent) -> None:
        """Create recommendations section."""
        
        # Section header
        rec_header = ttk.Frame(parent, style='Auriel.TFrame')
        rec_header.pack(fill='x', padx=16, pady=(0, 8))
        
        ttk.Label(rec_header, text="Platform Recommendations", 
                 style='Subheading.TLabel').pack(anchor='w')
        
        # Recommendations container
        self.recommendations_frame = ttk.Frame(parent, style='Auriel.TFrame')
        self.recommendations_frame.pack(fill='x', padx=16, pady=(0, 24))
        
        # Initial empty state
        self._show_recommendations_empty_state()
    
    def _show_recommendations_empty_state(self) -> None:
        """Show empty state for recommendations."""
        
        empty_frame = ttk.Frame(self.recommendations_frame, style='Card.TFrame')
        empty_frame.pack(fill='x', pady=16)
        
        empty_content = ttk.Frame(empty_frame, style='Card.TFrame')
        empty_content.pack(expand=True, padx=32, pady=32)
        
        ttk.Label(empty_content, text="No recommendations yet", 
                 style='Body.TLabel').pack()
        
        ttk.Label(empty_content, text="Click 'Get Recommendations' to analyze optimal posting times", 
                 style='Body.TLabel').pack(pady=(8, 16))
        
        ttk.Button(empty_content, text="Get Started", 
                  style='Auriel.TButton',
                  command=self._get_timing_recommendations).pack()
    
    def _create_quick_stats_section(self, parent) -> None:
        """Create quick statistics section."""
        
        # Section header
        stats_header = ttk.Frame(parent, style='Auriel.TFrame')
        stats_header.pack(fill='x', padx=16, pady=(0, 8))
        
        ttk.Label(stats_header, text="Quick Statistics", 
                 style='Subheading.TLabel').pack(anchor='w')
        
        # Stats container
        stats_container = ttk.Frame(parent, style='Card.TFrame')
        stats_container.pack(fill='x', padx=16, pady=(0, 24))
        
        stats_content = ttk.Frame(stats_container, style='Card.TFrame')
        stats_content.pack(fill='both', expand=True, padx=24, pady=16)
        
        # Two column layout
        left_stats = ttk.Frame(stats_content, style='Card.TFrame')
        left_stats.pack(side='left', fill='both', expand=True)
        
        right_stats = ttk.Frame(stats_content, style='Card.TFrame')
        right_stats.pack(side='right', fill='both', expand=True)
        
        # Left column stats
        self._add_stat_row(left_stats, "Active Time Zones", "8 regions")
        self._add_stat_row(left_stats, "Next Peak Window", "2h 15m")
        self._add_stat_row(left_stats, "Audience Active", "1.2M users")
        
        # Right column stats
        self._add_stat_row(right_stats, "Upcoming Events", "12 opportunities")
        self._add_stat_row(right_stats, "Competition Index", "0.65 (Medium)")
        self._add_stat_row(right_stats, "Success Rate", "78% (Last 30 days)")
    
    def _add_stat_row(self, parent, label: str, value: str) -> None:
        """Add a statistics row."""
        
        row = ttk.Frame(parent, style='Card.TFrame')
        row.pack(fill='x', pady=4)
        
        ttk.Label(row, text=label, style='Body.TLabel').pack(side='left')
        
        value_label = tk.Label(row, text=value,
                             bg=self.colors['neutral_850'],
                             fg=self.colors['violet_400'],
                             font=self.fonts['body'])
        value_label.pack(side='right')
    
    def _create_heatmap_tab(self) -> None:
        """Create global audience activity heatmap tab."""
        
        heatmap_frame = ttk.Frame(self.notebook, style='Auriel.TFrame')
        self.notebook.add(heatmap_frame, text="Global Heatmap")
        
        # Heatmap controls
        controls_frame = ttk.Frame(heatmap_frame, style='Card.TFrame')
        controls_frame.pack(fill='x', padx=16, pady=16)
        
        controls_content = ttk.Frame(controls_frame, style='Card.TFrame')
        controls_content.pack(fill='x', padx=24, pady=12)
        
        # Left side - Title
        title_frame = ttk.Frame(controls_content, style='Card.TFrame')
        title_frame.pack(side='left', fill='both', expand=True)
        
        ttk.Label(title_frame, text="Global Audience Activity Heatmap", 
                 style='Subheading.TLabel').pack(anchor='w')
        
        ttk.Label(title_frame, text="24-hour activity patterns across time zones", 
                 style='Body.TLabel').pack(anchor='w', pady=(4, 0))
        
        # Right side - Controls
        controls_right = ttk.Frame(controls_content, style='Card.TFrame')
        controls_right.pack(side='right')
        
        ttk.Label(controls_right, text="Platform:", 
                 style='Body.TLabel').pack(side='left', padx=(0, 8))
        
        self.heatmap_platform_var = tk.StringVar(value="All Platforms")
        platform_combo = ttk.Combobox(controls_right, textvariable=self.heatmap_platform_var,
                                     values=["All Platforms"] + [p.value.title() for p in Platform],
                                     width=15, state='readonly')
        platform_combo.pack(side='left', padx=(0, 8))
        platform_combo.bind('<<ComboboxSelected>>', self._update_heatmap)
        
        ttk.Button(controls_right, text="Refresh", 
                  style='Secondary.TButton',
                  command=self._update_heatmap).pack(side='left')
        
        # Heatmap visualization area
        self.heatmap_container = ttk.Frame(heatmap_frame, style='Card.TFrame')
        self.heatmap_container.pack(fill='both', expand=True, padx=16, pady=(0, 16))
        
        # Create initial heatmap
        self._create_heatmap_visualization()
    
    def _create_heatmap_visualization(self) -> None:
        """Create the heatmap visualization using matplotlib."""
        
        # Create figure with dark theme
        plt.style.use('dark_background')
        self.heatmap_fig = Figure(figsize=(14, 8), facecolor='#1F1F1F')
        self.heatmap_ax = self.heatmap_fig.add_subplot(111)
        
        # Generate sample heatmap data (24 hours x 7 days)
        heatmap_data = self._generate_sample_heatmap_data()
        
        # Create heatmap with violet color scheme
        colors = ['#0A0A0A', '#262626', '#404040', '#7C3AED', '#8B5CF6', '#A78BFA', '#DDD6FE']
        sns.heatmap(heatmap_data, 
                   ax=self.heatmap_ax,
                   cmap=sns.color_palette(colors, as_cmap=True),
                   cbar_kws={'label': 'Audience Activity Level'},
                   xticklabels=['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                   yticklabels=[f'{h:02d}:00' for h in range(24)],
                   annot=False,
                   fmt='.1f')
        
        self.heatmap_ax.set_title('Global Audience Activity by Hour and Day', 
                                color='white', fontsize=14, pad=20)
        self.heatmap_ax.set_xlabel('Day of Week', color='white', fontsize=12)
        self.heatmap_ax.set_ylabel('Hour (UTC)', color='white', fontsize=12)
        
        # Customize appearance
        self.heatmap_ax.tick_params(colors='white', labelsize=10)
        self.heatmap_fig.patch.set_facecolor('#1F1F1F')
        
        # Add to GUI
        self.heatmap_canvas = FigureCanvasTkAgg(self.heatmap_fig, self.heatmap_container)
        self.heatmap_canvas.draw()
        self.heatmap_canvas.get_tk_widget().pack(fill='both', expand=True, padx=24, pady=16)
        
        # Add toolbar
        toolbar_frame = ttk.Frame(self.heatmap_container, style='Card.TFrame')
        toolbar_frame.pack(fill='x', padx=24, pady=(0, 16))
        
        from matplotlib.backends.backend_tkagg import NavigationToolbar2Tk
        toolbar = NavigationToolbar2Tk(self.heatmap_canvas, toolbar_frame)
        toolbar.configure(bg='#1F1F1F')
        toolbar.update()
    
    def _generate_sample_heatmap_data(self) -> np.ndarray:
        """Generate sample heatmap data."""
        
        # Create realistic audience activity patterns
        data = np.zeros((24, 7))
        
        for hour in range(24):
            for day in range(7):
                # Base activity level
                base_activity = 0.3
                
                # Morning peak (6-9 AM)
                if 6 <= hour <= 9:
                    base_activity += 0.4 * np.exp(-(hour - 7.5)**2 / 2)
                
                # Lunch peak (11 AM - 2 PM)
                if 11 <= hour <= 14:
                    base_activity += 0.3 * np.exp(-(hour - 12.5)**2 / 2)
                
                # Evening peak (6-10 PM)
                if 18 <= hour <= 22:
                    base_activity += 0.6 * np.exp(-(hour - 20)**2 / 4)
                
                # Weekend boost
                if day in [5, 6]:  # Saturday, Sunday
                    base_activity *= 1.2
                
                # Add some noise
                base_activity += np.random.normal(0, 0.05)
                
                data[hour, day] = max(0, min(1, base_activity))
        
        return data
    
    def _create_platform_analysis_tab(self) -> None:
        """Create platform-specific analysis tab."""
        
        platform_frame = ttk.Frame(self.notebook, style='Auriel.TFrame')
        self.notebook.add(platform_frame, text="Platform Analysis")
        
        # Platform selector
        selector_frame = ttk.Frame(platform_frame, style='Card.TFrame')
        selector_frame.pack(fill='x', padx=16, pady=16)
        
        selector_content = ttk.Frame(selector_frame, style='Card.TFrame')
        selector_content.pack(fill='x', padx=24, pady=12)
        
        ttk.Label(selector_content, text="Select Platform:", 
                 style='Body.TLabel').pack(side='left', padx=(0, 16))
        
        self.platform_analysis_var = tk.StringVar(value="TikTok")
        for platform in [Platform.TIKTOK, Platform.INSTAGRAM, Platform.YOUTUBE, Platform.TWITTER]:
            rb = tk.Radiobutton(selector_content, text=platform.value.title(),
                              variable=self.platform_analysis_var,
                              value=platform.value.title(),
                              bg=self.colors['neutral_850'],
                              fg=self.colors['neutral_50'],
                              selectcolor=self.colors['violet_500'],
                              activebackground=self.colors['neutral_700'],
                              activeforeground=self.colors['neutral_50'],
                              font=self.fonts['body'],
                              command=self._update_platform_analysis)
            rb.pack(side='left', padx=16)
        
        # Platform analysis content
        self.platform_analysis_content = ttk.Frame(platform_frame, style='Auriel.TFrame')
        self.platform_analysis_content.pack(fill='both', expand=True, padx=16, pady=(0, 16))
        
        self._create_platform_analysis_content()
    
    def _create_platform_analysis_content(self) -> None:
        """Create platform analysis content."""
        
        # Clear existing content
        for widget in self.platform_analysis_content.winfo_children():
            widget.destroy()
        
        # Get current platform
        current_platform = self.platform_analysis_var.get()
        
        # Platform-specific insights card
        insights_card = ttk.Frame(self.platform_analysis_content, style='Card.TFrame')
        insights_card.pack(fill='x', pady=(0, 16))
        
        insights_content = ttk.Frame(insights_card, style='Card.TFrame')
        insights_content.pack(fill='x', padx=24, pady=16)
        
        ttk.Label(insights_content, text=f"{current_platform} Timing Insights", 
                 style='Subheading.TLabel').pack(anchor='w')
        
        # Platform-specific recommendations
        platform_insights = {
            'TikTok': {
                'optimal_hours': '3-6 PM, 7-9 PM',
                'best_days': 'Tuesday, Thursday, Sunday',
                'content_types': 'Dance, Comedy, Trending',
                'algorithm_boost': '15 min window',
                'competition': 'Very High (evenings)'
            },
            'Instagram': {
                'optimal_hours': '8-9 AM, 12-1 PM, 5-7 PM',
                'best_days': 'Monday, Tuesday, Thursday',
                'content_types': 'Lifestyle, Fashion, Food',
                'algorithm_boost': '1-2 hour window',
                'competition': 'High (lunch & evening)'
            },
            'YouTube': {
                'optimal_hours': '2-4 PM, 8-10 PM',
                'best_days': 'Saturday, Sunday, Wednesday',
                'content_types': 'Educational, Entertainment',
                'algorithm_boost': '4-6 hour window',
                'competition': 'Medium (consistent)'
            },
            'Twitter': {
                'optimal_hours': '7-9 AM, 12-1 PM, 6-8 PM',
                'best_days': 'Tuesday, Wednesday, Thursday',
                'content_types': 'News, Business, Sports',
                'algorithm_boost': '5-15 min window',
                'competition': 'Very High (news cycles)'
            }
        }
        
        insights = platform_insights.get(current_platform, platform_insights['TikTok'])
        
        # Create insights grid
        insights_grid = ttk.Frame(insights_content, style='Card.TFrame')
        insights_grid.pack(fill='x', pady=16)
        
        rows = [
            ('Optimal Hours', insights['optimal_hours']),
            ('Best Days', insights['best_days']),
            ('Top Content Types', insights['content_types']),
            ('Algorithm Window', insights['algorithm_boost']),
            ('Competition Level', insights['competition'])
        ]
        
        for i, (label, value) in enumerate(rows):
            ttk.Label(insights_grid, text=label + ":", 
                     style='Body.TLabel').grid(row=i, column=0, sticky='w', pady=8, padx=(0, 24))
            
            value_label = tk.Label(insights_grid, text=value,
                                 bg=self.colors['neutral_850'],
                                 fg=self.colors['violet_400'],
                                 font=self.fonts['body'])
            value_label.grid(row=i, column=1, sticky='w', pady=8)
        
        insights_grid.grid_columnconfigure(1, weight=1)
    
    def _create_event_opportunities_tab(self) -> None:
        """Create event opportunities tab."""
        
        events_frame = ttk.Frame(self.notebook, style='Auriel.TFrame')
        self.notebook.add(events_frame, text="Event Opportunities")
        
        # Header
        header_frame = ttk.Frame(events_frame, style='Card.TFrame')
        header_frame.pack(fill='x', padx=16, pady=16)
        
        header_content = ttk.Frame(header_frame, style='Card.TFrame')
        header_content.pack(fill='x', padx=24, pady=12)
        
        ttk.Label(header_content, text="Upcoming Event Opportunities", 
                 style='Subheading.TLabel').pack(anchor='w')
        
        ttk.Label(header_content, text="Optimize your content timing around holidays, trends, and breaking events", 
                 style='Body.TLabel').pack(anchor='w', pady=(4, 0))
        
        # Events list
        self.events_container = ttk.Frame(events_frame, style='Auriel.TFrame')
        self.events_container.pack(fill='both', expand=True, padx=16, pady=(0, 16))
        
        self._populate_event_opportunities()
    
    def _populate_event_opportunities(self) -> None:
        """Populate event opportunities list."""
        
        # Sample events
        events = [
            {
                'name': 'Valentine\'s Day',
                'type': 'Holiday',
                'date': '2024-02-14',
                'impact': 'High',
                'platforms': ['Instagram', 'TikTok'],
                'boost': '+35-50%'
            },
            {
                'name': 'Super Bowl',
                'type': 'Sports Event',
                'date': '2024-02-11',
                'impact': 'Viral',
                'platforms': ['Twitter', 'TikTok', 'YouTube'],
                'boost': '+60-120%'
            },
            {
                'name': 'Spring Fashion Week',
                'type': 'Cultural Event',
                'date': '2024-03-01',
                'impact': 'Moderate',
                'platforms': ['Instagram', 'YouTube'],
                'boost': '+20-30%'
            },
            {
                'name': 'Tech Product Launch',
                'type': 'Trending Topic',
                'date': 'Today',
                'impact': 'High',
                'platforms': ['Twitter', 'YouTube'],
                'boost': '+40-65%'
            }
        ]
        
        for event in events:
            self._create_event_card(event)
    
    def _create_event_card(self, event: Dict[str, Any]) -> None:
        """Create individual event opportunity card."""
        
        card = ttk.Frame(self.events_container, style='Card.TFrame')
        card.pack(fill='x', pady=8)
        
        card_content = ttk.Frame(card, style='Card.TFrame')
        card_content.pack(fill='x', padx=24, pady=16)
        
        # Header row
        header_row = ttk.Frame(card_content, style='Card.TFrame')
        header_row.pack(fill='x')
        
        # Event name and type
        name_frame = ttk.Frame(header_row, style='Card.TFrame')
        name_frame.pack(side='left', fill='both', expand=True)
        
        name_label = tk.Label(name_frame, text=event['name'],
                            bg=self.colors['neutral_850'],
                            fg=self.colors['neutral_50'],
                            font=self.fonts['subheading'])
        name_label.pack(anchor='w')
        
        type_label = tk.Label(name_frame, text=event['type'],
                            bg=self.colors['neutral_850'],
                            fg=self.colors['violet_400'],
                            font=self.fonts['body'])
        type_label.pack(anchor='w', pady=(2, 0))
        
        # Impact and boost
        metrics_frame = ttk.Frame(header_row, style='Card.TFrame')
        metrics_frame.pack(side='right')
        
        # Impact badge
        impact_colors = {
            'Viral': self.colors['success_500'],
            'High': self.colors['violet_500'],
            'Moderate': self.colors['warning_500'],
            'Low': self.colors['neutral_400']
        }
        
        impact_label = tk.Label(metrics_frame, text=event['impact'] + ' Impact',
                              bg=impact_colors.get(event['impact'], self.colors['neutral_400']),
                              fg=self.colors['neutral_50'],
                              font=self.fonts['small'],
                              padx=8, pady=4)
        impact_label.pack(anchor='e', pady=(0, 4))
        
        boost_label = tk.Label(metrics_frame, text=event['boost'] + ' boost',
                             bg=self.colors['neutral_850'],
                             fg=self.colors['success_500'],
                             font=self.fonts['body'])
        boost_label.pack(anchor='e')
        
        # Details row
        details_row = ttk.Frame(card_content, style='Card.TFrame')
        details_row.pack(fill='x', pady=(12, 0))
        
        ttk.Label(details_row, text=f"Date: {event['date']}", 
                 style='Body.TLabel').pack(side='left')
        
        platforms_text = f"Platforms: {', '.join(event['platforms'])}"
        ttk.Label(details_row, text=platforms_text, 
                 style='Body.TLabel').pack(side='right')
        
        # Action button
        ttk.Button(card_content, text="Get Event Strategy", 
                  style='Secondary.TButton',
                  command=lambda e=event: self._show_event_strategy(e)).pack(anchor='e', pady=(8, 0))
    
    def _create_scheduling_tab(self) -> None:
        """Create scheduling interface tab."""
        
        scheduling_frame = ttk.Frame(self.notebook, style='Auriel.TFrame')
        self.notebook.add(scheduling_frame, text="Scheduling")
        
        # Coming soon placeholder
        placeholder_frame = ttk.Frame(scheduling_frame, style='Card.TFrame')
        placeholder_frame.pack(fill='both', expand=True, padx=16, pady=16)
        
        placeholder_content = ttk.Frame(placeholder_frame, style='Card.TFrame')
        placeholder_content.pack(expand=True, padx=32, pady=64)
        
        ttk.Label(placeholder_content, text="Scheduling Interface", 
                 style='Heading.TLabel').pack()
        
        ttk.Label(placeholder_content, text="Interactive scheduling interface coming soon...", 
                 style='Body.TLabel').pack(pady=16)
        
        ttk.Label(placeholder_content, text="Features will include:", 
                 style='Body.TLabel').pack(anchor='w', pady=(16, 8))
        
        features = [
            "• Drag-and-drop content scheduling",
            "• Multi-platform posting calendar",
            "• Automated optimization suggestions",
            "• Real-time performance tracking",
            "• Bulk scheduling operations"
        ]
        
        for feature in features:
            feature_label = tk.Label(placeholder_content, text=feature,
                                   bg=self.colors['neutral_850'],
                                   fg=self.colors['neutral_400'],
                                   font=self.fonts['body'],
                                   justify='left')
            feature_label.pack(anchor='w', pady=2)
    
    def _create_status_bar(self) -> None:
        """Create status bar."""
        
        status_content = ttk.Frame(self.status_frame, style='Card.TFrame')
        status_content.pack(fill='x', padx=24, pady=8)
        
        # Left side - Status
        self.status_label = ttk.Label(status_content, text="Ready - Click 'Get Recommendations' to start", 
                                     style='Body.TLabel')
        self.status_label.pack(side='left')
        
        # Right side - Last updated
        self.last_updated_label = ttk.Label(status_content, text="", 
                                          style='Body.TLabel')
        self.last_updated_label.pack(side='right')
    
    def _initialize_dashboard(self) -> None:
        """Initialize dashboard with default data."""
        
        # Set initial status
        self._update_status("Dashboard initialized")
        
        # Load any saved preferences
        self._load_preferences()
        
        # Start background updates (simulated)
        self._schedule_updates()
    
    def _update_selected_platforms(self) -> None:
        """Update selected platforms based on checkboxes."""
        
        self.selected_platforms = [
            platform for platform, var in self.platform_vars.items()
            if var.get()
        ]
        
        self._update_status(f"Selected platforms: {', '.join([p.value.title() for p in self.selected_platforms])}")
    
    def _refresh_dashboard(self) -> None:
        """Refresh dashboard data."""
        
        self._update_status("Refreshing dashboard data...")
        
        # Simulate data refresh
        def refresh_worker():
            import time
            time.sleep(1)  # Simulate API calls
            self.root.after(0, lambda: self._update_status("Dashboard refreshed"))
            self.root.after(0, self._update_heatmap)
        
        threading.Thread(target=refresh_worker, daemon=True).start()
    
    def _get_timing_recommendations(self) -> None:
        """Get timing recommendations for selected platforms."""
        
        if not self.selected_platforms:
            messagebox.showwarning("No Platforms Selected", 
                                 "Please select at least one platform to get recommendations.")
            return
        
        self._update_status("Generating timing recommendations...")
        
        def generate_recommendations():
            try:
                # Simulate API call delay
                import time
                time.sleep(2)
                
                # Generate mock recommendations
                recommendations = []
                for platform in self.selected_platforms:
                    rec = {
                        'platform': platform.value.title(),
                        'optimal_time': '6:30 PM',
                        'confidence': '85%',
                        'expected_boost': '+35%',
                        'reasoning': f'Peak engagement window for {platform.value.title()}'
                    }
                    recommendations.append(rec)
                
                self.current_recommendations = recommendations
                
                # Update UI on main thread
                self.root.after(0, self._display_recommendations)
                self.root.after(0, lambda: self._update_status("Recommendations generated successfully"))
                
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", f"Failed to generate recommendations: {str(e)}"))
                self.root.after(0, lambda: self._update_status("Error generating recommendations"))
        
        threading.Thread(target=generate_recommendations, daemon=True).start()
    
    def _display_recommendations(self) -> None:
        """Display generated recommendations."""
        
        # Clear existing recommendations
        for widget in self.recommendations_frame.winfo_children():
            widget.destroy()
        
        if not self.current_recommendations:
            self._show_recommendations_empty_state()
            return
        
        # Create recommendation cards
        for i, rec in enumerate(self.current_recommendations):
            card = ttk.Frame(self.recommendations_frame, style='Card.TFrame')
            card.pack(fill='x', pady=8)
            
            card_content = ttk.Frame(card, style='Card.TFrame')
            card_content.pack(fill='x', padx=24, pady=16)
            
            # Header
            header = ttk.Frame(card_content, style='Card.TFrame')
            header.pack(fill='x')
            
            platform_label = tk.Label(header, text=rec['platform'],
                                     bg=self.colors['neutral_850'],
                                     fg=self.colors['neutral_50'],
                                     font=self.fonts['subheading'])
            platform_label.pack(side='left')
            
            confidence_label = tk.Label(header, text=f"Confidence: {rec['confidence']}",
                                       bg=self.colors['neutral_850'],
                                       fg=self.colors['success_500'],
                                       font=self.fonts['body'])
            confidence_label.pack(side='right')
            
            # Recommendation details
            details = ttk.Frame(card_content, style='Card.TFrame')
            details.pack(fill='x', pady=(8, 0))
            
            optimal_time_frame = ttk.Frame(details, style='Card.TFrame')
            optimal_time_frame.pack(fill='x', pady=4)
            
            ttk.Label(optimal_time_frame, text="Optimal Time:", 
                     style='Body.TLabel').pack(side='left')
            
            time_label = tk.Label(optimal_time_frame, text=rec['optimal_time'],
                                bg=self.colors['neutral_850'],
                                fg=self.colors['violet_400'],
                                font=self.fonts['subheading'])
            time_label.pack(side='left', padx=(16, 0))
            
            boost_label = tk.Label(optimal_time_frame, text=f"Expected boost: {rec['expected_boost']}",
                                 bg=self.colors['neutral_850'],
                                 fg=self.colors['success_500'],
                                 font=self.fonts['body'])
            boost_label.pack(side='right')
            
            # Reasoning
            reasoning_label = tk.Label(card_content, text=rec['reasoning'],
                                     bg=self.colors['neutral_850'],
                                     fg=self.colors['neutral_400'],
                                     font=self.fonts['body'],
                                     wraplength=800)
            reasoning_label.pack(anchor='w', pady=(8, 0))
            
            # Action buttons
            actions = ttk.Frame(card_content, style='Card.TFrame')
            actions.pack(anchor='e', pady=(12, 0))
            
            ttk.Button(actions, text="Schedule Post", 
                      style='Auriel.TButton',
                      command=lambda p=rec['platform']: self._schedule_post(p)).pack(side='right', padx=(8, 0))
            
            ttk.Button(actions, text="View Details", 
                      style='Secondary.TButton',
                      command=lambda p=rec['platform']: self._view_recommendation_details(p)).pack(side='right')
    
    def _update_heatmap(self, event=None) -> None:
        """Update heatmap visualization."""
        
        # Generate new data based on selected platform
        platform = self.heatmap_platform_var.get()
        
        # Clear current plot
        self.heatmap_ax.clear()
        
        # Generate platform-specific data
        heatmap_data = self._generate_sample_heatmap_data()
        
        # Adjust data based on platform
        if platform == "TikTok":
            # TikTok has more evening activity
            heatmap_data[15:22, :] *= 1.3
        elif platform == "Instagram":
            # Instagram has more morning and lunch activity
            heatmap_data[8:10, :] *= 1.2
            heatmap_data[11:14, :] *= 1.2
        
        # Create new heatmap
        colors = ['#0A0A0A', '#262626', '#404040', '#7C3AED', '#8B5CF6', '#A78BFA', '#DDD6FE']
        sns.heatmap(heatmap_data, 
                   ax=self.heatmap_ax,
                   cmap=sns.color_palette(colors, as_cmap=True),
                   cbar_kws={'label': 'Audience Activity Level'},
                   xticklabels=['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                   yticklabels=[f'{h:02d}:00' for h in range(24)],
                   annot=False,
                   fmt='.1f')
        
        title = f'Audience Activity - {platform}' if platform != "All Platforms" else 'Global Audience Activity by Hour and Day'
        self.heatmap_ax.set_title(title, color='white', fontsize=14, pad=20)
        self.heatmap_ax.set_xlabel('Day of Week', color='white', fontsize=12)
        self.heatmap_ax.set_ylabel('Hour (UTC)', color='white', fontsize=12)
        
        self.heatmap_ax.tick_params(colors='white', labelsize=10)
        
        # Refresh canvas
        self.heatmap_canvas.draw()
        
        self._update_status(f"Heatmap updated for {platform}")
    
    def _update_platform_analysis(self) -> None:
        """Update platform analysis content."""
        self._create_platform_analysis_content()
        self._update_status(f"Platform analysis updated for {self.platform_analysis_var.get()}")
    
    def _show_event_strategy(self, event: Dict[str, Any]) -> None:
        """Show detailed event strategy."""
        
        strategy_window = tk.Toplevel(self.root)
        strategy_window.title(f"Event Strategy - {event['name']}")
        strategy_window.geometry("600x500")
        strategy_window.configure(bg=self.colors['neutral_950'])
        
        # Make modal
        strategy_window.transient(self.root)
        strategy_window.grab_set()
        
        # Content
        content_frame = ttk.Frame(strategy_window, style='Card.TFrame')
        content_frame.pack(fill='both', expand=True, padx=16, pady=16)
        
        content = ttk.Frame(content_frame, style='Card.TFrame')
        content.pack(fill='both', expand=True, padx=24, pady=16)
        
        # Header
        ttk.Label(content, text=f"{event['name']} Strategy", 
                 style='Heading.TLabel').pack(anchor='w')
        
        ttk.Label(content, text=f"{event['type']} • {event['date']}", 
                 style='Body.TLabel').pack(anchor='w', pady=(4, 16))
        
        # Strategy details
        details = [
            ("Impact Level", event['impact']),
            ("Expected Boost", event['boost']),
            ("Target Platforms", ", ".join(event['platforms'])),
            ("Optimal Posting", "2-3 hours before peak"),
            ("Content Themes", "Celebration, Trending, Relatable"),
            ("Hashtag Strategy", "Mix trending + event-specific"),
            ("Engagement Tactics", "Real-time interaction, Stories")
        ]
        
        for label, value in details:
            row = ttk.Frame(content, style='Card.TFrame')
            row.pack(fill='x', pady=4)
            
            ttk.Label(row, text=label + ":", style='Body.TLabel').pack(side='left')
            
            value_label = tk.Label(row, text=value,
                                 bg=self.colors['neutral_850'],
                                 fg=self.colors['violet_400'],
                                 font=self.fonts['body'])
            value_label.pack(side='right')
        
        # Action buttons
        buttons = ttk.Frame(content, style='Card.TFrame')
        buttons.pack(fill='x', pady=(24, 0))
        
        ttk.Button(buttons, text="Close", 
                  style='Secondary.TButton',
                  command=strategy_window.destroy).pack(side='right', padx=(8, 0))
        
        ttk.Button(buttons, text="Schedule Content", 
                  style='Auriel.TButton',
                  command=lambda: [strategy_window.destroy(), self._schedule_event_content(event)]).pack(side='right')
    
    def _schedule_post(self, platform: str) -> None:
        """Schedule a post for the platform."""
        messagebox.showinfo("Schedule Post", f"Scheduling functionality for {platform} coming soon!")
    
    def _view_recommendation_details(self, platform: str) -> None:
        """View detailed recommendation."""
        messagebox.showinfo("Recommendation Details", f"Detailed analysis for {platform} coming soon!")
    
    def _schedule_event_content(self, event: Dict[str, Any]) -> None:
        """Schedule content around event."""
        messagebox.showinfo("Schedule Event Content", f"Event-based scheduling for {event['name']} coming soon!")
    
    def _update_status(self, message: str) -> None:
        """Update status bar message."""
        self.status_label.config(text=message)
        timestamp = datetime.now().strftime("%I:%M %p")
        self.last_updated_label.config(text=f"Last updated: {timestamp}")
    
    def _load_preferences(self) -> None:
        """Load saved preferences."""
        # Would load from config file in real implementation
        pass
    
    def _schedule_updates(self) -> None:
        """Schedule periodic updates."""
        # Update every 5 minutes
        self.root.after(300000, self._schedule_updates)
        
        # Update quick stats
        self._update_quick_stats()
    
    def _update_quick_stats(self) -> None:
        """Update quick statistics."""
        # Would fetch real data in actual implementation
        pass
    
    def run(self) -> None:
        """Run the dashboard application."""
        
        # Center window on screen
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
        
        # Start main loop
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            self.root.quit()


def main():
    """Main entry point."""
    
    try:
        app = AurielTimingDashboard()
        app.run()
    except Exception as e:
        print(f"Error starting dashboard: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()