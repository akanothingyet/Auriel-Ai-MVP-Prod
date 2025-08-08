"""
Mobile Visual Interface
======================

Mobile-optimized interface for the Visual Learning System.
Provides touch-friendly controls and responsive design for 
mobile devices and tablets.
"""

import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
from typing import Dict, List, Any, Optional, Callable
import numpy as np
import cv2
from PIL import Image, ImageTk
import threading
import json
import logging

logger = logging.getLogger(__name__)


class MobileVisualInterface:
    """Mobile-optimized interface for Visual Learning System."""
    
    def __init__(self, master: Optional[tk.Tk] = None):
        """Initialize mobile interface."""
        
        # Create mobile-optimized window
        if master is None:
            ctk.set_appearance_mode("dark")
            ctk.set_default_color_theme("blue")
            self.root = ctk.CTk()
            self.root.title("Auriel AI - Visual Learning (Mobile)")
            # Mobile-friendly dimensions
            self.root.geometry("400x700")
        else:
            self.root = master
        
        # Mobile-specific settings
        self.touch_mode = True
        self.simplified_ui = True
        self.gesture_enabled = True
        
        # State
        self.current_video_frames = []
        self.current_analysis = {}
        self.is_processing = False
        
        # Mobile settings
        self.mobile_settings = {
            'platform': 'tiktok',  # Default to TikTok for mobile
            'content_type': 'general',
            'quick_mode': True,
            'auto_optimize': True
        }
        
        # Create mobile UI
        self._create_mobile_interface()
        self._setup_touch_handlers()
        
        logger.info("Mobile Visual Interface initialized")
    
    def _create_mobile_interface(self):
        """Create mobile-optimized interface."""
        
        # Configure for mobile
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(1, weight=1)
        
        # Create main sections
        self._create_mobile_header()
        self._create_mobile_content()
        self._create_mobile_controls()
    
    def _create_mobile_header(self):
        """Create mobile header with title and status."""
        
        self.header_frame = ctk.CTkFrame(self.root, height=80)
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        self.header_frame.grid_propagate(False)
        
        # Title
        self.title_label = ctk.CTkLabel(
            self.header_frame,
            text="Visual Learning",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.title_label.pack(side="left", padx=20, pady=20)
        
        # Status indicator
        self.status_indicator = ctk.CTkLabel(
            self.header_frame,
            text="●",
            font=ctk.CTkFont(size=20),
            text_color="gray"
        )
        self.status_indicator.pack(side="right", padx=20, pady=20)
        
        # Platform indicator
        self.platform_label = ctk.CTkLabel(
            self.header_frame,
            text="TikTok",
            font=ctk.CTkFont(size=12),
            text_color="orange"
        )
        self.platform_label.pack(side="right", padx=10, pady=20)
    
    def _create_mobile_content(self):
        """Create main content area."""
        
        # Content frame with tabs
        self.content_frame = ctk.CTkFrame(self.root)
        self.content_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(1, weight=1)
        
        # Tab selector (mobile-friendly)
        self._create_mobile_tabs()
        
        # Content area
        self.content_area = ctk.CTkFrame(self.content_frame)
        self.content_area.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        self.content_area.grid_columnconfigure(0, weight=1)
        self.content_area.grid_rowconfigure(0, weight=1)
        
        # Initialize with camera view
        self.current_tab = "camera"
        self._show_camera_tab()
    
    def _create_mobile_tabs(self):
        """Create mobile-friendly tab selector."""
        
        self.tab_frame = ctk.CTkFrame(self.content_frame, height=50)
        self.tab_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 0))
        self.tab_frame.grid_propagate(False)
        
        # Tab buttons
        self.tab_buttons = {}
        tabs = [
            ("camera", "📹 Camera"),
            ("analysis", "📊 Analysis"),
            ("tips", "💡 Tips")
        ]
        
        for i, (tab_id, tab_text) in enumerate(tabs):
            btn = ctk.CTkButton(
                self.tab_frame,
                text=tab_text,
                command=lambda t=tab_id: self._switch_tab(t),
                height=40,
                font=ctk.CTkFont(size=14)
            )
            btn.grid(row=0, column=i, padx=5, pady=5, sticky="ew")
            self.tab_frame.grid_columnconfigure(i, weight=1)
            self.tab_buttons[tab_id] = btn
        
        # Highlight active tab
        self._highlight_active_tab("camera")
    
    def _create_mobile_controls(self):
        """Create mobile control panel."""
        
        self.controls_frame = ctk.CTkFrame(self.root, height=120)
        self.controls_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=(5, 10))
        self.controls_frame.grid_propagate(False)
        
        # Main action buttons
        self.action_frame = ctk.CTkFrame(self.controls_frame)
        self.action_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Capture/Analyze button (large, prominent)
        self.main_action_button = ctk.CTkButton(
            self.action_frame,
            text="📸 Capture & Analyze",
            command=self._main_action,
            height=60,
            font=ctk.CTkFont(size=18, weight="bold"),
            fg_color="green",
            hover_color="dark green"
        )
        self.main_action_button.pack(fill="x", pady=(0, 10))
        
        # Secondary controls
        self.secondary_frame = ctk.CTkFrame(self.action_frame)
        self.secondary_frame.pack(fill="x")
        
        # Platform selector (simplified)
        self.quick_platform_button = ctk.CTkButton(
            self.secondary_frame,
            text="📱 TikTok",
            command=self._cycle_platform,
            height=40,
            width=100
        )
        self.quick_platform_button.pack(side="left", padx=(0, 10))
        
        # Settings button
        self.settings_button = ctk.CTkButton(
            self.secondary_frame,
            text="⚙️ Settings",
            command=self._show_settings,
            height=40,
            width=100
        )
        self.settings_button.pack(side="right")
    
    def _setup_touch_handlers(self):
        """Setup touch and gesture handlers."""
        
        # Bind touch events
        self.root.bind("<Button-1>", self._on_touch_start)
        self.root.bind("<B1-Motion>", self._on_touch_move)
        self.root.bind("<ButtonRelease-1>", self._on_touch_end)
        
        # Bind mobile-specific keys
        self.root.bind("<KeyPress-space>", lambda e: self._main_action())
        self.root.bind("<KeyPress-Return>", lambda e: self._main_action())
    
    def _switch_tab(self, tab_id: str):
        """Switch to specified tab."""
        
        self.current_tab = tab_id
        self._highlight_active_tab(tab_id)
        
        # Clear content area
        for widget in self.content_area.winfo_children():
            widget.destroy()
        
        # Show tab content
        if tab_id == "camera":
            self._show_camera_tab()
        elif tab_id == "analysis":
            self._show_analysis_tab()
        elif tab_id == "tips":
            self._show_tips_tab()
    
    def _highlight_active_tab(self, active_tab: str):
        """Highlight the active tab."""
        
        for tab_id, button in self.tab_buttons.items():
            if tab_id == active_tab:
                button.configure(fg_color="blue", hover_color="dark blue")
            else:
                button.configure(fg_color="gray", hover_color="dark gray")
    
    def _show_camera_tab(self):
        """Show camera/video input tab."""
        
        # Camera preview area
        self.camera_frame = ctk.CTkFrame(self.content_area)
        self.camera_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Video preview
        self.video_canvas = tk.Canvas(
            self.camera_frame,
            bg="black",
            height=300
        )
        self.video_canvas.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Quick actions
        self.quick_actions_frame = ctk.CTkFrame(self.camera_frame)
        self.quick_actions_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        # Load video button
        self.load_video_button = ctk.CTkButton(
            self.quick_actions_frame,
            text="📁 Load Video",
            command=self._load_video_mobile,
            height=40
        )
        self.load_video_button.pack(side="left", padx=(0, 10), pady=10)
        
        # Camera button
        self.camera_button = ctk.CTkButton(
            self.quick_actions_frame,
            text="📹 Camera",
            command=self._start_camera_mobile,
            height=40
        )
        self.camera_button.pack(side="right", padx=(10, 0), pady=10)
        
        # Show placeholder
        self._show_camera_placeholder()
    
    def _show_analysis_tab(self):
        """Show analysis results tab."""
        
        if not self.current_analysis:
            # No analysis yet
            self._show_no_analysis_message()
            return
        
        # Create scrollable analysis view
        self.analysis_scroll = ctk.CTkScrollableFrame(self.content_area)
        self.analysis_scroll.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Show mobile-optimized analysis
        self._show_mobile_analysis()
    
    def _show_tips_tab(self):
        """Show tips and guidance tab."""
        
        # Tips scroll area
        self.tips_scroll = ctk.CTkScrollableFrame(self.content_area)
        self.tips_scroll.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Platform-specific tips
        self._show_platform_tips()
    
    def _show_camera_placeholder(self):
        """Show camera placeholder."""
        
        placeholder_text = """
📱 Ready to optimize your content!

1. Load a video or use camera
2. Select your platform  
3. Get instant analysis & tips

Tap 'Capture & Analyze' to start!
        """
        
        placeholder_label = ctk.CTkLabel(
            self.video_canvas,
            text=placeholder_text,
            font=ctk.CTkFont(size=14),
            justify="center"
        )
        placeholder_label.place(relx=0.5, rely=0.5, anchor="center")
    
    def _show_no_analysis_message(self):
        """Show message when no analysis is available."""
        
        message_frame = ctk.CTkFrame(self.content_area)
        message_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        message_text = """
📊 No Analysis Yet

Capture or load a video first to see:
• Visual quality score
• Platform optimization tips  
• Performance predictions
• Quick improvement actions

Switch to Camera tab to get started!
        """
        
        message_label = ctk.CTkLabel(
            message_frame,
            text=message_text,
            font=ctk.CTkFont(size=14),
            justify="center"
        )
        message_label.pack(expand=True)
    
    def _show_mobile_analysis(self):
        """Show mobile-optimized analysis results."""
        
        analysis = self.current_analysis
        summary = analysis.get('analysis_summary', {})
        
        # Overall score (big, prominent)
        score_frame = ctk.CTkFrame(self.analysis_scroll)
        score_frame.pack(fill="x", pady=10)
        
        overall_score = summary.get('overall_quality_score', 0.0)
        score_label = ctk.CTkLabel(
            score_frame,
            text=f"{overall_score:.0%}",
            font=ctk.CTkFont(size=48, weight="bold"),
            text_color="green" if overall_score > 0.7 else "orange" if overall_score > 0.5 else "red"
        )
        score_label.pack(pady=20)
        
        score_desc = ctk.CTkLabel(
            score_frame,
            text="Overall Quality Score",
            font=ctk.CTkFont(size=16)
        )
        score_desc.pack(pady=(0, 20))
        
        # Quick metrics
        metrics_frame = ctk.CTkFrame(self.analysis_scroll)
        metrics_frame.pack(fill="x", pady=10)
        
        metrics_title = ctk.CTkLabel(
            metrics_frame,
            text="📊 Quick Metrics",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        metrics_title.pack(pady=10)
        
        # Show key metrics in mobile-friendly format
        metrics = {
            "Platform Fit": summary.get('platform_compatibility', 0.0),
            "Style Alignment": summary.get('style_alignment', 0.0),
            "Trend Alignment": summary.get('trend_alignment', 0.0)
        }
        
        for metric_name, metric_value in metrics.items():
            self._create_mobile_metric(metrics_frame, metric_name, metric_value)
        
        # Top recommendations (simplified)
        recommendations = analysis.get('optimization_recommendations', [])[:3]
        if recommendations:
            self._create_mobile_recommendations(recommendations)
    
    def _create_mobile_metric(self, parent, name: str, value: float):
        """Create mobile-friendly metric display."""
        
        metric_frame = ctk.CTkFrame(parent)
        metric_frame.pack(fill="x", padx=20, pady=5)
        
        # Metric name and value in single row
        metric_label = ctk.CTkLabel(
            metric_frame,
            text=f"{name}: {value:.0%}",
            font=ctk.CTkFont(size=14)
        )
        metric_label.pack(side="left", padx=10, pady=10)
        
        # Simple color indicator
        color = "🟢" if value > 0.7 else "🟡" if value > 0.5 else "🔴"
        color_label = ctk.CTkLabel(
            metric_frame,
            text=color,
            font=ctk.CTkFont(size=16)
        )
        color_label.pack(side="right", padx=10, pady=10)
    
    def _create_mobile_recommendations(self, recommendations: List[Dict[str, Any]]):
        """Create mobile-friendly recommendations."""
        
        rec_frame = ctk.CTkFrame(self.analysis_scroll)
        rec_frame.pack(fill="x", pady=10)
        
        rec_title = ctk.CTkLabel(
            rec_frame,
            text="💡 Quick Wins",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        rec_title.pack(pady=10)
        
        for i, rec in enumerate(recommendations):
            # Simplified recommendation card
            card_frame = ctk.CTkFrame(rec_frame)
            card_frame.pack(fill="x", padx=20, pady=5)
            
            # Priority emoji
            priority_emoji = {"high": "🔥", "medium": "⚡", "low": "💭"}.get(rec.get('priority', 'medium'), "⚡")
            
            rec_text = f"{priority_emoji} {rec.get('description', 'Optimization tip')}"
            
            rec_label = ctk.CTkLabel(
                card_frame,
                text=rec_text,
                font=ctk.CTkFont(size=12),
                wraplength=300,
                justify="left"
            )
            rec_label.pack(padx=10, pady=10, anchor="w")
    
    def _show_platform_tips(self):
        """Show platform-specific tips."""
        
        platform = self.mobile_settings['platform']
        
        # Platform header
        platform_frame = ctk.CTkFrame(self.tips_scroll)
        platform_frame.pack(fill="x", pady=10)
        
        platform_emoji = {"tiktok": "📱", "instagram": "📷", "youtube": "🎥"}.get(platform, "📱")
        platform_title = ctk.CTkLabel(
            platform_frame,
            text=f"{platform_emoji} {platform.title()} Tips",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        platform_title.pack(pady=15)
        
        # Platform-specific tips
        tips = self._get_platform_tips(platform)
        
        for tip in tips:
            tip_frame = ctk.CTkFrame(self.tips_scroll)
            tip_frame.pack(fill="x", pady=5)
            
            tip_label = ctk.CTkLabel(
                tip_frame,
                text=tip,
                font=ctk.CTkFont(size=12),
                wraplength=350,
                justify="left"
            )
            tip_label.pack(padx=15, pady=10, anchor="w")
    
    def _get_platform_tips(self, platform: str) -> List[str]:
        """Get platform-specific tips."""
        
        tips = {
            'tiktok': [
                "🎨 Use bright, vibrant colors to catch attention",
                "📐 Vertical format (9:16) works best",
                "⚡ Keep high energy and movement",
                "🎵 Sync visuals with trending sounds",
                "🔥 First 3 seconds are crucial - make them pop!",
                "✨ Use trending effects and filters",
                "👀 Center important content for mobile viewing"
            ],
            'instagram': [
                "🌅 Golden hour lighting is your friend",
                "🎨 Consistent color palette builds brand",
                "📱 Square (1:1) or portrait (4:5) ratios work best",
                "✨ Soft, aesthetic filters perform well",
                "📸 High-quality, crisp images are essential",
                "🏷️ Use relevant hashtags strategically",
                "💫 Stories allow for more casual content"
            ],
            'youtube': [
                "🎬 Cinematic 16:9 aspect ratio",
                "👁️ Eye-catching thumbnails boost clicks",
                "🎨 Professional color grading enhances quality",
                "🔊 Good audio is as important as video",
                "📊 Consistent branding across videos",
                "⏰ Hook viewers in first 15 seconds",
                "💡 Good lighting = professional look"
            ]
        }
        
        return tips.get(platform, tips['tiktok'])
    
    def _main_action(self):
        """Handle main action button press."""
        
        if self.current_video_frames:
            # Analyze existing video
            self._analyze_video_mobile()
        else:
            # Capture new video/image
            self._start_camera_mobile()
    
    def _load_video_mobile(self):
        """Load video on mobile (simplified)."""
        
        # Mobile file picker would be implemented here
        # For now, simulate with a simple dialog
        self._update_mobile_status("Loading video...", "orange")
        
        # Simulate loading
        self.root.after(2000, self._on_mobile_video_loaded)
    
    def _start_camera_mobile(self):
        """Start camera on mobile."""
        
        self._update_mobile_status("Starting camera...", "orange")
        
        try:
            # Start camera capture
            cap = cv2.VideoCapture(0)
            
            if not cap.isOpened():
                self._update_mobile_status("Camera error", "red")
                return
            
            # Capture single frame for demo
            ret, frame = cap.read()
            cap.release()
            
            if ret:
                self.current_video_frames = [frame] * 10  # Simulate video
                self._display_mobile_frame(frame)
                self._update_mobile_status("Ready to analyze", "green")
                
                # Update main button
                self.main_action_button.configure(text="🔍 Analyze Video")
            else:
                self._update_mobile_status("Capture failed", "red")
                
        except Exception as e:
            logger.error(f"Mobile camera error: {e}")
            self._update_mobile_status("Camera error", "red")
    
    def _on_mobile_video_loaded(self):
        """Handle mobile video loaded."""
        
        # Simulate loaded video
        dummy_frame = np.ones((480, 640, 3), dtype=np.uint8) * 128
        self.current_video_frames = [dummy_frame] * 30
        
        self._display_mobile_frame(dummy_frame)
        self._update_mobile_status("Video loaded", "green")
        
        # Update main button
        self.main_action_button.configure(text="🔍 Analyze Video")
    
    def _analyze_video_mobile(self):
        """Analyze video on mobile (simplified)."""
        
        if not self.current_video_frames:
            return
        
        self.is_processing = True
        self._update_mobile_status("Analyzing...", "orange")
        self.main_action_button.configure(text="⏳ Analyzing...", state="disabled")
        
        # Start analysis in background
        threading.Thread(target=self._mobile_analysis_worker).start()
    
    def _mobile_analysis_worker(self):
        """Mobile analysis worker thread."""
        
        try:
            # Simulate analysis (in real app, would call visual learning system)
            import time
            time.sleep(3)  # Simulate processing time
            
            # Create mock analysis results
            self.current_analysis = {
                'analysis_summary': {
                    'overall_quality_score': 0.75,
                    'platform_compatibility': 0.68,
                    'style_alignment': 0.72,
                    'trend_alignment': 0.65
                },
                'optimization_recommendations': [
                    {
                        'priority': 'high',
                        'description': 'Increase color saturation for better TikTok performance',
                        'expected_improvement': 0.15
                    },
                    {
                        'priority': 'medium',
                        'description': 'Adjust aspect ratio to 9:16 for mobile optimization',
                        'expected_improvement': 0.12
                    },
                    {
                        'priority': 'medium',
                        'description': 'Enhance contrast for better visual impact',
                        'expected_improvement': 0.08
                    }
                ]
            }
            
            # Update UI on main thread
            self.root.after(0, self._on_mobile_analysis_complete)
            
        except Exception as e:
            logger.error(f"Mobile analysis error: {e}")
            self.root.after(0, self._on_mobile_analysis_error)
    
    def _on_mobile_analysis_complete(self):
        """Handle mobile analysis completion."""
        
        self.is_processing = False
        self._update_mobile_status("Analysis complete", "green")
        self.main_action_button.configure(text="✅ Analysis Complete", state="normal")
        
        # Switch to analysis tab
        self._switch_tab("analysis")
        
        # Show completion message
        self.root.after(2000, lambda: self.main_action_button.configure(text="📸 Capture & Analyze"))
    
    def _on_mobile_analysis_error(self):
        """Handle mobile analysis error."""
        
        self.is_processing = False
        self._update_mobile_status("Analysis failed", "red")
        self.main_action_button.configure(text="❌ Try Again", state="normal")
    
    def _cycle_platform(self):
        """Cycle through platforms."""
        
        platforms = ['tiktok', 'instagram', 'youtube']
        current_index = platforms.index(self.mobile_settings['platform'])
        next_index = (current_index + 1) % len(platforms)
        new_platform = platforms[next_index]
        
        self.mobile_settings['platform'] = new_platform
        
        # Update UI
        platform_emojis = {'tiktok': '📱', 'instagram': '📷', 'youtube': '🎥'}
        button_text = f"{platform_emojis[new_platform]} {new_platform.title()}"
        
        self.quick_platform_button.configure(text=button_text)
        self.platform_label.configure(text=new_platform.title())
        
        # Update tips if on tips tab
        if self.current_tab == "tips":
            self._switch_tab("tips")
    
    def _show_settings(self):
        """Show mobile settings dialog."""
        
        # Create settings popup
        settings_window = ctk.CTkToplevel(self.root)
        settings_window.title("Settings")
        settings_window.geometry("300x400")
        settings_window.transient(self.root)
        settings_window.grab_set()
        
        # Settings content
        settings_frame = ctk.CTkFrame(settings_window)
        settings_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        title_label = ctk.CTkLabel(
            settings_frame,
            text="⚙️ Settings",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        title_label.pack(pady=20)
        
        # Auto-optimize toggle
        auto_frame = ctk.CTkFrame(settings_frame)
        auto_frame.pack(fill="x", padx=20, pady=10)
        
        auto_label = ctk.CTkLabel(
            auto_frame,
            text="Auto-optimize results",
            font=ctk.CTkFont(size=14)
        )
        auto_label.pack(side="left", padx=10, pady=10)
        
        auto_switch = ctk.CTkSwitch(
            auto_frame,
            text="",
            variable=tk.BooleanVar(value=self.mobile_settings['auto_optimize'])
        )
        auto_switch.pack(side="right", padx=10, pady=10)
        
        # Quick mode toggle
        quick_frame = ctk.CTkFrame(settings_frame)
        quick_frame.pack(fill="x", padx=20, pady=10)
        
        quick_label = ctk.CTkLabel(
            quick_frame,
            text="Quick analysis mode",
            font=ctk.CTkFont(size=14)
        )
        quick_label.pack(side="left", padx=10, pady=10)
        
        quick_switch = ctk.CTkSwitch(
            quick_frame,
            text="",
            variable=tk.BooleanVar(value=self.mobile_settings['quick_mode'])
        )
        quick_switch.pack(side="right", padx=10, pady=10)
        
        # Close button
        close_button = ctk.CTkButton(
            settings_frame,
            text="Close",
            command=settings_window.destroy,
            height=40
        )
        close_button.pack(pady=20)
    
    def _display_mobile_frame(self, frame: np.ndarray):
        """Display frame in mobile interface."""
        
        try:
            # Convert and resize for mobile
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Mobile-optimized size
            canvas_width = 300
            canvas_height = 200
            
            frame_resized = cv2.resize(frame_rgb, (canvas_width, canvas_height))
            
            # Convert to PhotoImage
            pil_image = Image.fromarray(frame_resized)
            photo = ImageTk.PhotoImage(pil_image)
            
            # Display in canvas
            self.video_canvas.delete("all")
            self.video_canvas.create_image(
                canvas_width // 2, canvas_height // 2,
                anchor="center", image=photo
            )
            self.video_canvas.image = photo  # Keep reference
            
        except Exception as e:
            logger.error(f"Error displaying mobile frame: {e}")
    
    def _update_mobile_status(self, message: str, color: str = "gray"):
        """Update mobile status indicator."""
        
        color_map = {
            "green": "🟢",
            "orange": "🟡", 
            "red": "🔴",
            "gray": "⚪"
        }
        
        self.status_indicator.configure(text=color_map.get(color, "⚪"))
        
        # Also update title temporarily
        original_title = "Visual Learning"
        self.title_label.configure(text=message)
        self.root.after(3000, lambda: self.title_label.configure(text=original_title))
    
    def _on_touch_start(self, event):
        """Handle touch start."""
        self.touch_start = (event.x, event.y)
    
    def _on_touch_move(self, event):
        """Handle touch move."""
        pass  # Could implement gesture recognition
    
    def _on_touch_end(self, event):
        """Handle touch end."""
        pass  # Could implement gesture recognition
    
    def run(self):
        """Run the mobile interface."""
        self.root.mainloop()


def main():
    """Run mobile interface demo."""
    app = MobileVisualInterface()
    app.run()


if __name__ == "__main__":
    main()