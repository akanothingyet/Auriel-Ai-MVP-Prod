"""
Mobile-Optimized Thumbnail Editor
Touch-friendly interface for thumbnail generation and editing on mobile devices
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import asyncio
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageTk, ImageDraw, ImageFont
import logging
from typing import Dict, List, Optional, Any, Tuple
import json
from datetime import datetime
import math

# Import thumbnail intelligence components
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from agents.ai_ml.thumbnail_intelligence.thumbnail_intelligence_engine import (
    ThumbnailIntelligenceEngine, ThumbnailRequest
)

logger = logging.getLogger(__name__)

class TouchButton(tk.Canvas):
    """Custom touch-friendly button widget"""
    
    def __init__(self, parent, text="", command=None, bg="#8B5CF6", fg="white", 
                 width=120, height=60, **kwargs):
        super().__init__(parent, width=width, height=height, highlightthickness=0, **kwargs)
        
        self.command = command
        self.text = text
        self.bg_color = bg
        self.fg_color = fg
        self.pressed = False
        
        self.draw_button()
        self.bind("<Button-1>", self.on_press)
        self.bind("<ButtonRelease-1>", self.on_release)
        self.bind("<Leave>", self.on_leave)
    
    def draw_button(self):
        """Draw button appearance"""
        self.delete("all")
        
        # Button background
        color = "#6D28D9" if self.pressed else self.bg_color
        self.create_rectangle(2, 2, self.winfo_reqwidth()-2, self.winfo_reqheight()-2,
                            fill=color, outline=color, width=0, tags="bg")
        
        # Button text
        self.create_text(self.winfo_reqwidth()//2, self.winfo_reqheight()//2,
                        text=self.text, fill=self.fg_color, font=("Arial", 12, "bold"),
                        tags="text")
    
    def on_press(self, event):
        self.pressed = True
        self.draw_button()
    
    def on_release(self, event):
        self.pressed = False
        self.draw_button()
        if self.command:
            self.command()
    
    def on_leave(self, event):
        self.pressed = False
        self.draw_button()

class TouchSlider(tk.Frame):
    """Touch-friendly slider widget"""
    
    def __init__(self, parent, from_=0, to=100, variable=None, orient=tk.HORIZONTAL, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.from_ = from_
        self.to = to
        self.variable = variable or tk.DoubleVar()
        self.orient = orient
        
        if orient == tk.HORIZONTAL:
            self.canvas = tk.Canvas(self, width=200, height=40, highlightthickness=0)
        else:
            self.canvas = tk.Canvas(self, width=40, height=200, highlightthickness=0)
        
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        
        self.draw_slider()
        
    def draw_slider(self):
        """Draw slider appearance"""
        self.canvas.delete("all")
        
        if self.orient == tk.HORIZONTAL:
            width = self.canvas.winfo_width() or 200
            height = self.canvas.winfo_height() or 40
            
            # Track
            self.canvas.create_rectangle(10, height//2-3, width-10, height//2+3,
                                       fill="#E5E7EB", outline="")
            
            # Handle position
            value_ratio = (self.variable.get() - self.from_) / (self.to - self.from_)
            handle_x = 10 + (width - 20) * value_ratio
            
            # Handle
            self.canvas.create_oval(handle_x-15, height//2-15, handle_x+15, handle//2+15,
                                  fill="#8B5CF6", outline="#6D28D9", width=2)
        else:
            # Vertical slider implementation
            width = self.canvas.winfo_width() or 40
            height = self.canvas.winfo_height() or 200
            
            # Track
            self.canvas.create_rectangle(width//2-3, 10, width//2+3, height-10,
                                       fill="#E5E7EB", outline="")
            
            # Handle position
            value_ratio = (self.variable.get() - self.from_) / (self.to - self.from_)
            handle_y = height - 10 - (height - 20) * value_ratio
            
            # Handle
            self.canvas.create_oval(width//2-15, handle_y-15, width//2+15, handle_y+15,
                                  fill="#8B5CF6", outline="#6D28D9", width=2)
    
    def on_click(self, event):
        self.update_value(event)
    
    def on_drag(self, event):
        self.update_value(event)
    
    def update_value(self, event):
        """Update slider value based on mouse position"""
        if self.orient == tk.HORIZONTAL:
            width = self.canvas.winfo_width()
            ratio = max(0, min(1, (event.x - 10) / (width - 20)))
        else:
            height = self.canvas.winfo_height()
            ratio = 1 - max(0, min(1, (event.y - 10) / (height - 20)))
        
        value = self.from_ + ratio * (self.to - self.from_)
        self.variable.set(value)
        self.draw_slider()

class MobileThumbnailEditor:
    """Mobile-optimized thumbnail editor interface"""
    
    def __init__(self, root=None):
        self.root = root or tk.Tk()
        self.setup_mobile_window()
        self.setup_variables()
        self.create_mobile_interface()
        
        # Initialize thumbnail engine
        self.thumbnail_engine = ThumbnailIntelligenceEngine()
        
        # Touch interaction state
        self.touch_start = None
        self.touch_current = None
        self.editing_mode = False
        
    def setup_mobile_window(self):
        """Setup mobile-optimized window"""
        # Mobile screen dimensions (adjust as needed)
        mobile_width = 400
        mobile_height = 700
        
        self.root.title("Auriel AI - Mobile Thumbnail Editor")
        self.root.geometry(f"{mobile_width}x{mobile_height}")
        self.root.resizable(False, False)
        
        # Mobile-friendly colors
        self.colors = {
            'primary': '#8B5CF6',
            'secondary': '#A78BFA', 
            'background': '#F9FAFB',
            'surface': '#FFFFFF',
            'text': '#111827',
            'text_light': '#6B7280',
            'border': '#E5E7EB',
            'success': '#10B981',
            'warning': '#F59E0B',
            'error': '#EF4444'
        }
        
        self.root.configure(bg=self.colors['background'])
        
        # Configure ttk styles for mobile
        style = ttk.Style()
        style.configure('Mobile.TButton', 
                       font=('Arial', 14),
                       padding=(15, 10))
        
        style.configure('Mobile.TLabel',
                       font=('Arial', 12),
                       background=self.colors['background'])
        
        style.configure('MobileTitle.TLabel',
                       font=('Arial', 16, 'bold'),
                       background=self.colors['background'])
    
    def setup_variables(self):
        """Setup GUI variables"""
        self.current_video_path = tk.StringVar()
        self.current_thumbnail = None
        self.thumbnail_image = None
        
        # Editing parameters
        self.text_content = tk.StringVar()
        self.font_size = tk.DoubleVar(value=48)
        self.text_position_x = tk.DoubleVar(value=0.5)
        self.text_position_y = tk.DoubleVar(value=0.8)
        self.brightness = tk.DoubleVar(value=1.0)
        self.contrast = tk.DoubleVar(value=1.0)
        self.saturation = tk.DoubleVar(value=1.0)
        
        # Platform and style
        self.platform = tk.StringVar(value="tiktok")  # Default mobile platform
        self.style_preference = tk.StringVar(value="viral")
        
    def create_mobile_interface(self):
        """Create mobile-optimized interface"""
        # Main scrollable container
        self.main_canvas = tk.Canvas(self.root, bg=self.colors['background'],
                                   highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.root, orient="vertical", 
                                 command=self.main_canvas.yview)
        self.scrollable_frame = tk.Frame(self.main_canvas, bg=self.colors['background'])
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all"))
        )
        
        self.main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.main_canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack scrolling components
        self.main_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Create interface sections
        self.create_header()
        self.create_video_selection()
        self.create_thumbnail_preview()
        self.create_editing_controls()
        self.create_generation_controls()
        self.create_export_controls()
        
        # Bind touch events
        self.bind_touch_events()
    
    def create_header(self):
        """Create mobile header"""
        header_frame = tk.Frame(self.scrollable_frame, bg=self.colors['primary'], height=80)
        header_frame.pack(fill=tk.X, pady=(0, 20))
        header_frame.pack_propagate(False)
        
        # Title
        title_label = tk.Label(header_frame, text="Thumbnail Editor", 
                             font=('Arial', 18, 'bold'),
                             bg=self.colors['primary'], fg='white')
        title_label.pack(expand=True)
        
        # Platform indicator
        platform_frame = tk.Frame(header_frame, bg=self.colors['primary'])
        platform_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=20, pady=(0, 10))
        
        tk.Label(platform_frame, text=f"Platform: {self.platform.get().upper()}",
                font=('Arial', 12), bg=self.colors['primary'], fg='white').pack()
    
    def create_video_selection(self):
        """Create video selection section"""
        section_frame = self.create_section("Select Video")
        
        # Video path display
        path_frame = tk.Frame(section_frame, bg=self.colors['surface'])
        path_frame.pack(fill=tk.X, pady=10)
        
        self.path_label = tk.Label(path_frame, text="No video selected",
                                 font=('Arial', 10), bg=self.colors['surface'],
                                 fg=self.colors['text_light'], wraplength=350)
        self.path_label.pack(padx=10, pady=5)
        
        # Browse button
        TouchButton(section_frame, text="Browse Video", 
                   command=self.browse_video_mobile,
                   width=250, height=50).pack(pady=10)
    
    def create_thumbnail_preview(self):
        """Create thumbnail preview section"""
        section_frame = self.create_section("Thumbnail Preview")
        
        # Preview canvas
        self.preview_canvas = tk.Canvas(section_frame, width=300, height=200,
                                      bg=self.colors['border'], highlightthickness=0)
        self.preview_canvas.pack(pady=10)
        
        # Bind canvas events for touch editing
        self.preview_canvas.bind("<Button-1>", self.on_canvas_touch_start)
        self.preview_canvas.bind("<B1-Motion>", self.on_canvas_touch_move)
        self.preview_canvas.bind("<ButtonRelease-1>", self.on_canvas_touch_end)
        
        # Preview controls
        controls_frame = tk.Frame(section_frame, bg=self.colors['surface'])
        controls_frame.pack(fill=tk.X, pady=10)
        
        TouchButton(controls_frame, text="Fit to Screen", 
                   command=self.fit_thumbnail_to_screen,
                   width=120, height=40).pack(side=tk.LEFT, padx=5)
        
        TouchButton(controls_frame, text="Reset View",
                   command=self.reset_thumbnail_view, 
                   width=120, height=40).pack(side=tk.RIGHT, padx=5)
    
    def create_editing_controls(self):
        """Create touch-friendly editing controls"""
        section_frame = self.create_section("Edit Thumbnail")
        
        # Text editing
        text_frame = tk.Frame(section_frame, bg=self.colors['surface'])
        text_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(text_frame, text="Text Overlay:", font=('Arial', 12, 'bold'),
                bg=self.colors['surface']).pack(anchor=tk.W, padx=10)
        
        text_entry = tk.Text(text_frame, height=3, width=40, font=('Arial', 12),
                           wrap=tk.WORD)
        text_entry.pack(padx=10, pady=5, fill=tk.X)
        text_entry.bind('<KeyRelease>', self.on_text_change)
        self.text_entry = text_entry
        
        # Font size control
        font_frame = tk.Frame(section_frame, bg=self.colors['surface'])
        font_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(font_frame, text="Font Size:", font=('Arial', 12, 'bold'),
                bg=self.colors['surface']).pack(anchor=tk.W, padx=10)
        
        TouchSlider(font_frame, from_=24, to=120, variable=self.font_size).pack(
            padx=10, pady=5, fill=tk.X)
        
        # Position controls
        position_frame = tk.Frame(section_frame, bg=self.colors['surface'])
        position_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(position_frame, text="Text Position:", font=('Arial', 12, 'bold'),
                bg=self.colors['surface']).pack(anchor=tk.W, padx=10)
        
        # Horizontal position
        h_pos_frame = tk.Frame(position_frame, bg=self.colors['surface'])
        h_pos_frame.pack(fill=tk.X, padx=10, pady=2)
        
        tk.Label(h_pos_frame, text="Horizontal:", font=('Arial', 10),
                bg=self.colors['surface']).pack(side=tk.LEFT)
        TouchSlider(h_pos_frame, from_=0.1, to=0.9, 
                   variable=self.text_position_x).pack(side=tk.RIGHT, fill=tk.X, expand=True)
        
        # Vertical position
        v_pos_frame = tk.Frame(position_frame, bg=self.colors['surface'])
        v_pos_frame.pack(fill=tk.X, padx=10, pady=2)
        
        tk.Label(v_pos_frame, text="Vertical:", font=('Arial', 10),
                bg=self.colors['surface']).pack(side=tk.LEFT)
        TouchSlider(v_pos_frame, from_=0.1, to=0.9,
                   variable=self.text_position_y).pack(side=tk.RIGHT, fill=tk.X, expand=True)
        
        # Image adjustments
        adjust_frame = tk.Frame(section_frame, bg=self.colors['surface'])
        adjust_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(adjust_frame, text="Image Adjustments:", font=('Arial', 12, 'bold'),
                bg=self.colors['surface']).pack(anchor=tk.W, padx=10)
        
        # Brightness
        brightness_frame = tk.Frame(adjust_frame, bg=self.colors['surface'])
        brightness_frame.pack(fill=tk.X, padx=10, pady=2)
        
        tk.Label(brightness_frame, text="Brightness:", font=('Arial', 10),
                bg=self.colors['surface']).pack(side=tk.LEFT)
        TouchSlider(brightness_frame, from_=0.5, to=2.0,
                   variable=self.brightness).pack(side=tk.RIGHT, fill=tk.X, expand=True)
        
        # Contrast
        contrast_frame = tk.Frame(adjust_frame, bg=self.colors['surface'])
        contrast_frame.pack(fill=tk.X, padx=10, pady=2)
        
        tk.Label(contrast_frame, text="Contrast:", font=('Arial', 10),
                bg=self.colors['surface']).pack(side=tk.LEFT)
        TouchSlider(contrast_frame, from_=0.5, to=2.0,
                   variable=self.contrast).pack(side=tk.RIGHT, fill=tk.X, expand=True)
        
        # Saturation
        saturation_frame = tk.Frame(adjust_frame, bg=self.colors['surface'])
        saturation_frame.pack(fill=tk.X, padx=10, pady=2)
        
        tk.Label(saturation_frame, text="Saturation:", font=('Arial', 10),
                bg=self.colors['surface']).pack(side=tk.LEFT)
        TouchSlider(saturation_frame, from_=0.0, to=2.0,
                   variable=self.saturation).pack(side=tk.RIGHT, fill=tk.X, expand=True)
        
        # Apply changes button
        TouchButton(section_frame, text="Apply Changes",
                   command=self.apply_mobile_edits,
                   width=250, height=50, bg=self.colors['success']).pack(pady=15)
    
    def create_generation_controls(self):
        """Create AI generation controls"""
        section_frame = self.create_section("AI Generation")
        
        # Platform selection
        platform_frame = tk.Frame(section_frame, bg=self.colors['surface'])
        platform_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(platform_frame, text="Platform:", font=('Arial', 12, 'bold'),
                bg=self.colors['surface']).pack(anchor=tk.W, padx=10)
        
        platforms = ["tiktok", "instagram", "youtube", "twitter"]
        platform_buttons_frame = tk.Frame(platform_frame, bg=self.colors['surface'])
        platform_buttons_frame.pack(padx=10, pady=5)
        
        for i, platform in enumerate(platforms):
            row = i // 2
            col = i % 2
            
            btn_frame = tk.Frame(platform_buttons_frame, bg=self.colors['surface'])
            btn_frame.grid(row=row, column=col, padx=5, pady=2)
            
            TouchButton(btn_frame, text=platform.upper(),
                       command=lambda p=platform: self.select_platform(p),
                       width=80, height=35,
                       bg=self.colors['primary'] if platform == self.platform.get() 
                       else self.colors['border']).pack()
        
        # Style selection
        style_frame = tk.Frame(section_frame, bg=self.colors['surface'])
        style_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(style_frame, text="Style:", font=('Arial', 12, 'bold'),
                bg=self.colors['surface']).pack(anchor=tk.W, padx=10)
        
        styles = ["viral", "professional", "creative", "minimal"]
        style_buttons_frame = tk.Frame(style_frame, bg=self.colors['surface'])
        style_buttons_frame.pack(padx=10, pady=5)
        
        for i, style in enumerate(styles):
            row = i // 2
            col = i % 2
            
            btn_frame = tk.Frame(style_buttons_frame, bg=self.colors['surface'])
            btn_frame.grid(row=row, column=col, padx=5, pady=2)
            
            TouchButton(btn_frame, text=style.title(),
                       command=lambda s=style: self.select_style(s),
                       width=80, height=35,
                       bg=self.colors['secondary'] if style == self.style_preference.get()
                       else self.colors['border']).pack()
        
        # Generation buttons
        gen_buttons_frame = tk.Frame(section_frame, bg=self.colors['surface'])
        gen_buttons_frame.pack(fill=tk.X, pady=15)
        
        TouchButton(gen_buttons_frame, text="Generate Thumbnail",
                   command=self.generate_mobile_thumbnail,
                   width=250, height=50, bg=self.colors['primary']).pack(pady=5)
        
        TouchButton(gen_buttons_frame, text="Generate A/B Variants", 
                   command=self.generate_mobile_variants,
                   width=250, height=50, bg=self.colors['secondary']).pack(pady=5)
        
        # Progress indicator
        self.progress_frame = tk.Frame(section_frame, bg=self.colors['surface'])
        self.progress_frame.pack(fill=tk.X, pady=10)
        
        self.progress_label = tk.Label(self.progress_frame, text="Ready",
                                     font=('Arial', 10), bg=self.colors['surface'])
        self.progress_label.pack()
    
    def create_export_controls(self):
        """Create export and sharing controls"""
        section_frame = self.create_section("Export & Share")
        
        # Export buttons
        export_frame = tk.Frame(section_frame, bg=self.colors['surface'])
        export_frame.pack(fill=tk.X, pady=10)
        
        TouchButton(export_frame, text="Save to Gallery",
                   command=self.save_to_gallery,
                   width=180, height=45, bg=self.colors['success']).pack(side=tk.LEFT, padx=5)
        
        TouchButton(export_frame, text="Share",
                   command=self.share_thumbnail,
                   width=180, height=45, bg=self.colors['warning']).pack(side=tk.RIGHT, padx=5)
        
        # Export options
        options_frame = tk.Frame(section_frame, bg=self.colors['surface'])
        options_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(options_frame, text="Export Quality:", font=('Arial', 12, 'bold'),
                bg=self.colors['surface']).pack(anchor=tk.W, padx=10)
        
        quality_frame = tk.Frame(options_frame, bg=self.colors['surface'])
        quality_frame.pack(padx=10, pady=5)
        
        self.export_quality = tk.StringVar(value="high")
        qualities = [("High", "high"), ("Medium", "medium"), ("Low", "low")]
        
        for text, value in qualities:
            tk.Radiobutton(quality_frame, text=text, variable=self.export_quality,
                         value=value, font=('Arial', 10), bg=self.colors['surface']).pack(side=tk.LEFT, padx=10)
    
    def create_section(self, title):
        """Create a section with title and container"""
        # Section title
        title_frame = tk.Frame(self.scrollable_frame, bg=self.colors['background'])
        title_frame.pack(fill=tk.X, pady=(20, 0))
        
        tk.Label(title_frame, text=title, font=('Arial', 14, 'bold'),
                bg=self.colors['background'], fg=self.colors['text']).pack(
                anchor=tk.W, padx=20)
        
        # Section container
        section_frame = tk.Frame(self.scrollable_frame, bg=self.colors['surface'],
                               relief=tk.RAISED, bd=1)
        section_frame.pack(fill=tk.X, padx=20, pady=(5, 0))
        
        return section_frame
    
    def bind_touch_events(self):
        """Bind touch-friendly events"""
        # Enable mouse wheel scrolling
        def on_mousewheel(event):
            self.main_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        self.root.bind("<MouseWheel>", on_mousewheel)
        
        # Bind slider updates to preview updates
        self.font_size.trace('w', self.update_preview)
        self.text_position_x.trace('w', self.update_preview)
        self.text_position_y.trace('w', self.update_preview)
        self.brightness.trace('w', self.update_preview)
        self.contrast.trace('w', self.update_preview)
        self.saturation.trace('w', self.update_preview)
    
    def browse_video_mobile(self):
        """Browse for video file (mobile-optimized)"""
        filetypes = [
            ("Video files", "*.mp4 *.mov *.avi *.mkv"),
            ("All files", "*.*")
        ]
        
        filename = filedialog.askopenfilename(
            title="Select Video",
            filetypes=filetypes
        )
        
        if filename:
            self.current_video_path.set(filename)
            # Update path display with truncated name
            path_name = Path(filename).name
            if len(path_name) > 40:
                path_name = path_name[:37] + "..."
            self.path_label.config(text=path_name)
            
            # Auto-generate initial thumbnail
            self.generate_initial_thumbnail()
    
    def generate_initial_thumbnail(self):
        """Generate initial thumbnail from video"""
        try:
            video_path = self.current_video_path.get()
            if not video_path:
                return
            
            # Extract middle frame
            cap = cv2.VideoCapture(video_path)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_count // 2)
            
            ret, frame = cap.read()
            cap.release()
            
            if ret:
                # Resize for mobile display
                height, width = frame.shape[:2]
                if self.platform.get() == "tiktok":
                    # Vertical format
                    new_height = 400
                    new_width = int(width * (new_height / height))
                    if new_width > 300:
                        new_width = 300
                        new_height = int(height * (new_width / width))
                else:
                    # Horizontal format
                    new_width = 300
                    new_height = int(height * (new_width / width))
                    if new_height > 200:
                        new_height = 200
                        new_width = int(width * (new_height / height))
                
                frame_resized = cv2.resize(frame, (new_width, new_height))
                self.current_thumbnail = frame_resized
                self.update_preview_display()
                
        except Exception as e:
            logger.error(f"Initial thumbnail generation failed: {e}")
            self.show_mobile_error("Failed to extract thumbnail from video")
    
    def update_preview_display(self):
        """Update thumbnail preview display"""
        if self.current_thumbnail is None:
            return
        
        try:
            # Apply current adjustments
            adjusted = self.apply_image_adjustments(self.current_thumbnail)
            
            # Add text overlay if specified
            if self.text_entry.get("1.0", tk.END).strip():
                adjusted = self.add_text_overlay_mobile(adjusted)
            
            # Convert to PhotoImage
            image_rgb = cv2.cvtColor(adjusted, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(image_rgb)
            
            # Resize to fit canvas
            canvas_width = self.preview_canvas.winfo_width() or 300
            canvas_height = self.preview_canvas.winfo_height() or 200
            
            pil_image = pil_image.resize((canvas_width, canvas_height), Image.Resampling.LANCZOS)
            
            self.thumbnail_image = ImageTk.PhotoImage(pil_image)
            
            # Update canvas
            self.preview_canvas.delete("all")
            self.preview_canvas.create_image(canvas_width//2, canvas_height//2,
                                           image=self.thumbnail_image)
            
        except Exception as e:
            logger.error(f"Preview update failed: {e}")
    
    def apply_image_adjustments(self, image):
        """Apply brightness, contrast, and saturation adjustments"""
        try:
            adjusted = image.copy()
            
            # Brightness adjustment
            brightness_factor = self.brightness.get()
            adjusted = cv2.convertScaleAbs(adjusted, alpha=1.0, beta=(brightness_factor-1.0)*50)
            
            # Contrast adjustment
            contrast_factor = self.contrast.get()
            adjusted = cv2.convertScaleAbs(adjusted, alpha=contrast_factor, beta=0)
            
            # Saturation adjustment
            saturation_factor = self.saturation.get()
            hsv = cv2.cvtColor(adjusted, cv2.COLOR_BGR2HSV)
            hsv[:, :, 1] = np.clip(hsv[:, :, 1] * saturation_factor, 0, 255)
            adjusted = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
            
            return adjusted
            
        except Exception as e:
            logger.error(f"Image adjustment failed: {e}")
            return image
    
    def add_text_overlay_mobile(self, image):
        """Add text overlay optimized for mobile"""
        try:
            text = self.text_entry.get("1.0", tk.END).strip()
            if not text:
                return image
            
            # Convert to PIL for text rendering
            pil_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_image)
            
            # Calculate position
            img_width, img_height = pil_image.size
            x = int(self.text_position_x.get() * img_width)
            y = int(self.text_position_y.get() * img_height)
            
            # Font setup
            font_size = int(self.font_size.get())
            try:
                font = ImageFont.truetype("arial.ttf", font_size)
            except:
                font = ImageFont.load_default()
            
            # Text with outline for mobile visibility
            outline_width = max(2, font_size // 20)
            
            # Draw outline
            for dx in range(-outline_width, outline_width + 1):
                for dy in range(-outline_width, outline_width + 1):
                    if dx != 0 or dy != 0:
                        draw.text((x + dx, y + dy), text, font=font, fill=(0, 0, 0))
            
            # Draw main text
            draw.text((x, y), text, font=font, fill=(255, 255, 255))
            
            # Convert back to OpenCV format
            return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
            
        except Exception as e:
            logger.error(f"Text overlay failed: {e}")
            return image
    
    def on_canvas_touch_start(self, event):
        """Handle touch start on canvas"""
        self.touch_start = (event.x, event.y)
    
    def on_canvas_touch_move(self, event):
        """Handle touch move on canvas"""
        if self.touch_start:
            # Update text position based on touch movement
            canvas_width = self.preview_canvas.winfo_width()
            canvas_height = self.preview_canvas.winfo_height()
            
            x_ratio = max(0.05, min(0.95, event.x / canvas_width))
            y_ratio = max(0.05, min(0.95, event.y / canvas_height))
            
            self.text_position_x.set(x_ratio)
            self.text_position_y.set(y_ratio)
    
    def on_canvas_touch_end(self, event):
        """Handle touch end on canvas"""
        self.touch_start = None
    
    def on_text_change(self, event=None):
        """Handle text content change"""
        self.update_preview()
    
    def update_preview(self, *args):
        """Update preview when parameters change"""
        self.root.after_idle(self.update_preview_display)
    
    def select_platform(self, platform):
        """Select target platform"""
        self.platform.set(platform)
        # Update UI to reflect selection
        self.create_generation_controls()  # Refresh buttons
    
    def select_style(self, style):
        """Select thumbnail style"""
        self.style_preference.set(style)
        # Update UI to reflect selection
        self.create_generation_controls()  # Refresh buttons
    
    def apply_mobile_edits(self):
        """Apply current edits to thumbnail"""
        if self.current_thumbnail is None:
            self.show_mobile_error("No thumbnail to edit")
            return
        
        try:
            # Apply all current adjustments
            self.update_preview_display()
            self.show_mobile_success("Edits applied successfully!")
            
        except Exception as e:
            logger.error(f"Mobile edit application failed: {e}")
            self.show_mobile_error("Failed to apply edits")
    
    def generate_mobile_thumbnail(self):
        """Generate thumbnail using AI (mobile-optimized)"""
        if not self.current_video_path.get():
            self.show_mobile_error("Please select a video first")
            return
        
        self.progress_label.config(text="Generating thumbnail...", fg=self.colors['warning'])
        
        # Create request
        request = ThumbnailRequest(
            video_path=self.current_video_path.get(),
            text_overlay=self.text_entry.get("1.0", tk.END).strip() or None,
            target_platform=self.platform.get(),
            style_preference=self.style_preference.get()
        )
        
        # Run in background thread
        thread = threading.Thread(target=self._generate_mobile_thumbnail_thread,
                                args=(request,))
        thread.daemon = True
        thread.start()
    
    def _generate_mobile_thumbnail_thread(self, request):
        """Generate thumbnail in background thread"""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            result = loop.run_until_complete(
                self.thumbnail_engine.generate_optimal_thumbnail(request)
            )
            
            # Load generated thumbnail
            if result.thumbnail_path and os.path.exists(result.thumbnail_path):
                thumbnail = cv2.imread(result.thumbnail_path)
                
                self.root.after(0, lambda: self._update_mobile_thumbnail(thumbnail, result))
            else:
                self.root.after(0, lambda: self.show_mobile_error("Failed to generate thumbnail"))
                
        except Exception as e:
            logger.error(f"Mobile thumbnail generation failed: {e}")
            self.root.after(0, lambda: self.show_mobile_error(f"Generation failed: {e}"))
        
        finally:
            self.root.after(0, lambda: self.progress_label.config(text="Ready", 
                                                                 fg=self.colors['text']))
    
    def _update_mobile_thumbnail(self, thumbnail, result):
        """Update mobile interface with generated thumbnail"""
        self.current_thumbnail = thumbnail
        self.update_preview_display()
        
        # Show success message with metrics
        message = f"Thumbnail generated!\nPredicted CTR: {result.predicted_ctr:.3f}\nConfidence: {result.confidence_score:.3f}"
        self.show_mobile_success(message)
    
    def generate_mobile_variants(self):
        """Generate A/B test variants (mobile)"""
        if not self.current_video_path.get():
            self.show_mobile_error("Please select a video first")
            return
        
        self.progress_label.config(text="Generating variants...", fg=self.colors['warning'])
        
        request = ThumbnailRequest(
            video_path=self.current_video_path.get(),
            text_overlay=self.text_entry.get("1.0", tk.END).strip() or None,
            target_platform=self.platform.get(),
            style_preference=self.style_preference.get()
        )
        
        thread = threading.Thread(target=self._generate_mobile_variants_thread,
                                args=(request,))
        thread.daemon = True
        thread.start()
    
    def _generate_mobile_variants_thread(self, request):
        """Generate variants in background thread"""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            variants = loop.run_until_complete(
                self.thumbnail_engine.generate_ab_test_variants(request, variant_count=3)
            )
            
            if variants:
                self.root.after(0, lambda: self._show_mobile_variants(variants))
            else:
                self.root.after(0, lambda: self.show_mobile_error("Failed to generate variants"))
                
        except Exception as e:
            logger.error(f"Mobile variant generation failed: {e}")
            self.root.after(0, lambda: self.show_mobile_error(f"Variant generation failed: {e}"))
        
        finally:
            self.root.after(0, lambda: self.progress_label.config(text="Ready",
                                                                 fg=self.colors['text']))
    
    def _show_mobile_variants(self, variants):
        """Show generated variants in mobile interface"""
        # For now, just show the first variant
        if variants:
            thumbnail = cv2.imread(variants[0].thumbnail_path)
            self.current_thumbnail = thumbnail
            self.update_preview_display()
            
            message = f"Generated {len(variants)} variants!\nShowing variant 1"
            self.show_mobile_success(message)
    
    def save_to_gallery(self):
        """Save thumbnail to device gallery"""
        if self.current_thumbnail is None:
            self.show_mobile_error("No thumbnail to save")
            return
        
        try:
            # Generate filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"auriel_thumbnail_{timestamp}.jpg"
            
            save_path = filedialog.asksaveasfilename(
                title="Save Thumbnail",
                defaultextension=".jpg",
                initialname=filename,
                filetypes=[("JPEG files", "*.jpg"), ("PNG files", "*.png")]
            )
            
            if save_path:
                # Apply current edits and save
                final_thumbnail = self.apply_image_adjustments(self.current_thumbnail)
                if self.text_entry.get("1.0", tk.END).strip():
                    final_thumbnail = self.add_text_overlay_mobile(final_thumbnail)
                
                cv2.imwrite(save_path, final_thumbnail)
                self.show_mobile_success("Thumbnail saved to gallery!")
            
        except Exception as e:
            logger.error(f"Save to gallery failed: {e}")
            self.show_mobile_error("Failed to save thumbnail")
    
    def share_thumbnail(self):
        """Share thumbnail (placeholder for mobile sharing)"""
        if self.current_thumbnail is None:
            self.show_mobile_error("No thumbnail to share")
            return
        
        # In a real mobile app, this would integrate with native sharing
        self.show_mobile_success("Sharing functionality available in mobile app")
    
    def fit_thumbnail_to_screen(self):
        """Fit thumbnail to screen size"""
        if self.current_thumbnail is not None:
            self.update_preview_display()
    
    def reset_thumbnail_view(self):
        """Reset thumbnail view parameters"""
        self.brightness.set(1.0)
        self.contrast.set(1.0)
        self.saturation.set(1.0)
        self.font_size.set(48)
        self.text_position_x.set(0.5)
        self.text_position_y.set(0.8)
        self.text_entry.delete("1.0", tk.END)
        
        self.update_preview_display()
    
    def show_mobile_success(self, message):
        """Show mobile-friendly success message"""
        messagebox.showinfo("Success", message)
    
    def show_mobile_error(self, message):
        """Show mobile-friendly error message"""
        messagebox.showerror("Error", message)
    
    def run(self):
        """Start the mobile application"""
        try:
            self.root.mainloop()
        except Exception as e:
            logger.error(f"Mobile app failed: {e}")
            print(f"Mobile Thumbnail Editor failed: {e}")

def main():
    """Main entry point for mobile app"""
    try:
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Create and run mobile editor
        mobile_editor = MobileThumbnailEditor()
        mobile_editor.run()
        
    except Exception as e:
        print(f"Failed to start Mobile Thumbnail Editor: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()