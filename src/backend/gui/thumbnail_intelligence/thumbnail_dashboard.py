"""
Thumbnail Intelligence Dashboard
GUI interface for AI-powered thumbnail generation and optimization
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import asyncio
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageTk
import logging
from typing import Dict, List, Optional, Any
import json
from datetime import datetime

# Import thumbnail intelligence components
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from agents.ai_ml.thumbnail_intelligence.thumbnail_intelligence_engine import (
    ThumbnailIntelligenceEngine, ThumbnailRequest
)

logger = logging.getLogger(__name__)

class ThumbnailDashboard:
    """Main GUI dashboard for thumbnail intelligence system"""
    
    def __init__(self, root=None):
        self.root = root or tk.Tk()
        self.setup_window()
        self.setup_components()
        self.create_widgets()
        self.bind_events()
        
        # Initialize thumbnail engine
        self.thumbnail_engine = ThumbnailIntelligenceEngine()
        
    def setup_window(self):
        """Setup main window"""
        self.root.title("Auriel AI - Thumbnail Intelligence Dashboard")
        self.root.geometry("1400x900")
        self.root.minsize(1200, 800)
        
        # Configure style
        style = ttk.Style()
        style.theme_use('clam')
        
        # Custom colors for Auriel AI brand
        self.colors = {
            'primary': '#8B5CF6',      # Violet-500
            'secondary': '#A78BFA',     # Violet-400  
            'background': '#1F1F1F',    # Neutral-850
            'surface': '#2A2A2A',       # Neutral-800
            'text': '#FFFFFF',          # White
            'text_secondary': '#9CA3AF' # Neutral-400
        }
        
        self.root.configure(bg=self.colors['background'])
    
    def setup_components(self):
        """Initialize component variables"""
        self.current_video_path = tk.StringVar()
        self.text_overlay = tk.StringVar()
        self.target_platform = tk.StringVar(value="youtube")
        self.style_preference = tk.StringVar(value="viral")
        self.generation_progress = tk.DoubleVar()
        
        # Results storage
        self.current_results = []
        self.ab_test_variants = []
        self.active_ab_tests = {}
        
        # Image display variables
        self.thumbnail_images = {}
        self.selected_thumbnail = None
    
    def create_widgets(self):
        """Create main GUI widgets"""
        # Main container
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Create tabs
        self.create_generation_tab()
        self.create_optimization_tab()
        self.create_ab_testing_tab()
        self.create_analytics_tab()
        self.create_settings_tab()
    
    def create_generation_tab(self):
        """Create thumbnail generation tab"""
        gen_frame = ttk.Frame(self.notebook)
        self.notebook.add(gen_frame, text="Generate Thumbnails")
        
        # Left panel - Input controls
        left_panel = ttk.Frame(gen_frame)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 10))
        
        # Video selection
        video_frame = ttk.LabelFrame(left_panel, text="Video Input", padding=10)
        video_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(video_frame, text="Video File:").pack(anchor=tk.W)
        video_entry_frame = ttk.Frame(video_frame)
        video_entry_frame.pack(fill=tk.X, pady=5)
        
        self.video_entry = ttk.Entry(video_entry_frame, textvariable=self.current_video_path)
        self.video_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        ttk.Button(video_entry_frame, text="Browse", 
                  command=self.browse_video).pack(side=tk.RIGHT, padx=(10, 0))
        
        # Generation options
        options_frame = ttk.LabelFrame(left_panel, text="Generation Options", padding=10)
        options_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Platform selection
        ttk.Label(options_frame, text="Target Platform:").pack(anchor=tk.W)
        platform_combo = ttk.Combobox(options_frame, textvariable=self.target_platform,
                                     values=["youtube", "tiktok", "instagram", "twitter"],
                                     state="readonly")
        platform_combo.pack(fill=tk.X, pady=5)
        
        # Style preference
        ttk.Label(options_frame, text="Style Preference:").pack(anchor=tk.W, pady=(10, 0))
        style_combo = ttk.Combobox(options_frame, textvariable=self.style_preference,
                                  values=["viral", "professional", "creative", "minimal"],
                                  state="readonly")
        style_combo.pack(fill=tk.X, pady=5)
        
        # Text overlay
        ttk.Label(options_frame, text="Text Overlay (Optional):").pack(anchor=tk.W, pady=(10, 0))
        self.text_entry = ttk.Entry(options_frame, textvariable=self.text_overlay)
        self.text_entry.pack(fill=tk.X, pady=5)
        
        # Generation controls
        controls_frame = ttk.LabelFrame(left_panel, text="Generation Controls", padding=10)
        controls_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.generate_btn = ttk.Button(controls_frame, text="Generate Thumbnails",
                                     command=self.generate_thumbnails)
        self.generate_btn.pack(fill=tk.X, pady=5)
        
        self.ab_generate_btn = ttk.Button(controls_frame, text="Generate A/B Test Variants",
                                        command=self.generate_ab_variants)
        self.ab_generate_btn.pack(fill=tk.X, pady=5)
        
        # Progress bar
        self.progress_bar = ttk.Progressbar(controls_frame, variable=self.generation_progress,
                                          mode='determinate')
        self.progress_bar.pack(fill=tk.X, pady=10)
        
        self.status_label = ttk.Label(controls_frame, text="Ready")
        self.status_label.pack()
        
        # Right panel - Results
        right_panel = ttk.Frame(gen_frame)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Results frame
        results_frame = ttk.LabelFrame(right_panel, text="Generated Thumbnails", padding=10)
        results_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create scrollable frame for thumbnails
        self.create_thumbnail_gallery(results_frame)
    
    def create_optimization_tab(self):
        """Create thumbnail optimization tab"""
        opt_frame = ttk.Frame(self.notebook)
        self.notebook.add(opt_frame, text="Optimization")
        
        # Left panel - Optimization controls
        left_panel = ttk.Frame(opt_frame, width=400)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        left_panel.pack_propagate(False)
        
        # Face optimization
        face_frame = ttk.LabelFrame(left_panel, text="Face Prominence Optimization", padding=10)
        face_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.face_opt_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(face_frame, text="Enable Face Optimization",
                       variable=self.face_opt_var).pack(anchor=tk.W)
        
        ttk.Label(face_frame, text="Target Face Prominence:").pack(anchor=tk.W, pady=(10, 0))
        self.face_prominence = tk.DoubleVar(value=0.7)
        face_scale = ttk.Scale(face_frame, from_=0.3, to=1.0, variable=self.face_prominence,
                              orient=tk.HORIZONTAL)
        face_scale.pack(fill=tk.X, pady=5)
        
        # Text optimization
        text_frame = ttk.LabelFrame(left_panel, text="Text Overlay Optimization", padding=10)
        text_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.text_opt_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(text_frame, text="Enable Text Optimization",
                       variable=self.text_opt_var).pack(anchor=tk.W)
        
        ttk.Label(text_frame, text="Font Size Range:").pack(anchor=tk.W, pady=(10, 0))
        font_frame = ttk.Frame(text_frame)
        font_frame.pack(fill=tk.X, pady=5)
        
        self.min_font_size = tk.IntVar(value=36)
        self.max_font_size = tk.IntVar(value=120)
        
        ttk.Label(font_frame, text="Min:").pack(side=tk.LEFT)
        ttk.Spinbox(font_frame, from_=20, to=60, textvariable=self.min_font_size,
                   width=10).pack(side=tk.LEFT, padx=(5, 10))
        
        ttk.Label(font_frame, text="Max:").pack(side=tk.LEFT)
        ttk.Spinbox(font_frame, from_=80, to=200, textvariable=self.max_font_size,
                   width=10).pack(side=tk.LEFT, padx=(5, 0))
        
        # CTR prediction
        ctr_frame = ttk.LabelFrame(left_panel, text="CTR Prediction", padding=10)
        ctr_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.ctr_predict_btn = ttk.Button(ctr_frame, text="Predict CTR",
                                        command=self.predict_ctr)
        self.ctr_predict_btn.pack(fill=tk.X, pady=5)
        
        self.ctr_result_label = ttk.Label(ctr_frame, text="CTR: Not calculated")
        self.ctr_result_label.pack(pady=5)
        
        # Right panel - Optimization preview
        right_panel = ttk.Frame(opt_frame)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Before/After comparison
        comparison_frame = ttk.LabelFrame(right_panel, text="Before / After Comparison", padding=10)
        comparison_frame.pack(fill=tk.BOTH, expand=True)
        
        self.create_comparison_view(comparison_frame)
    
    def create_ab_testing_tab(self):
        """Create A/B testing tab"""
        ab_frame = ttk.Frame(self.notebook)
        self.notebook.add(ab_frame, text="A/B Testing")
        
        # Top panel - Test creation
        top_panel = ttk.Frame(ab_frame)
        top_panel.pack(fill=tk.X, padx=10, pady=10)
        
        create_frame = ttk.LabelFrame(top_panel, text="Create A/B Test", padding=10)
        create_frame.pack(fill=tk.X)
        
        # Test configuration
        config_frame = ttk.Frame(create_frame)
        config_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(config_frame, text="Test Name:").pack(side=tk.LEFT)
        self.test_name_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.test_name_var, width=30).pack(side=tk.LEFT, padx=10)
        
        ttk.Button(config_frame, text="Create Test", 
                  command=self.create_ab_test).pack(side=tk.RIGHT)
        
        # Middle panel - Active tests
        middle_panel = ttk.Frame(ab_frame)
        middle_panel.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        # Active tests list
        active_frame = ttk.LabelFrame(middle_panel, text="Active A/B Tests", padding=10)
        active_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create treeview for active tests
        self.ab_tests_tree = ttk.Treeview(active_frame, 
                                         columns=("test_id", "name", "platform", "status", "variants"),
                                         show="headings")
        
        self.ab_tests_tree.heading("test_id", text="Test ID")
        self.ab_tests_tree.heading("name", text="Test Name")  
        self.ab_tests_tree.heading("platform", text="Platform")
        self.ab_tests_tree.heading("status", text="Status")
        self.ab_tests_tree.heading("variants", text="Variants")
        
        self.ab_tests_tree.pack(fill=tk.BOTH, expand=True)
        
        # Test controls
        controls_frame = ttk.Frame(active_frame)
        controls_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(controls_frame, text="View Results",
                  command=self.view_ab_results).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="Stop Test",
                  command=self.stop_ab_test).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="Refresh",
                  command=self.refresh_ab_tests).pack(side=tk.RIGHT)
    
    def create_analytics_tab(self):
        """Create analytics tab"""
        analytics_frame = ttk.Frame(self.notebook)
        self.notebook.add(analytics_frame, text="Analytics")
        
        # Analytics content would go here
        ttk.Label(analytics_frame, text="Analytics Dashboard - Coming Soon",
                 font=("Arial", 16)).pack(expand=True)
    
    def create_settings_tab(self):
        """Create settings tab"""
        settings_frame = ttk.Frame(self.notebook)
        self.notebook.add(settings_frame, text="Settings")
        
        # API Configuration
        api_frame = ttk.LabelFrame(settings_frame, text="AI Model Configuration", padding=10)
        api_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Stable Diffusion API
        ttk.Label(api_frame, text="Stable Diffusion API Key:").pack(anchor=tk.W)
        self.sd_api_key = tk.StringVar()
        sd_entry = ttk.Entry(api_frame, textvariable=self.sd_api_key, show="*")
        sd_entry.pack(fill=tk.X, pady=5)
        
        # OpenAI API
        ttk.Label(api_frame, text="OpenAI API Key (DALL-E):").pack(anchor=tk.W, pady=(10, 0))
        self.openai_api_key = tk.StringVar()
        openai_entry = ttk.Entry(api_frame, textvariable=self.openai_api_key, show="*")
        openai_entry.pack(fill=tk.X, pady=5)
        
        # Save settings
        ttk.Button(api_frame, text="Save Settings",
                  command=self.save_settings).pack(pady=10)
        
        # Model Management
        model_frame = ttk.LabelFrame(settings_frame, text="Model Management", padding=10)
        model_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(model_frame, text="Train CTR Model",
                  command=self.train_ctr_model).pack(fill=tk.X, pady=5)
        ttk.Button(model_frame, text="Update Models",
                  command=self.update_models).pack(fill=tk.X, pady=5)
    
    def create_thumbnail_gallery(self, parent):
        """Create scrollable thumbnail gallery"""
        # Create canvas with scrollbar
        canvas = tk.Canvas(parent, bg=self.colors['surface'])
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        self.gallery_frame = ttk.Frame(canvas)
        
        self.gallery_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=self.gallery_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.thumbnail_canvas = canvas
    
    def create_comparison_view(self, parent):
        """Create before/after comparison view"""
        comparison_frame = ttk.Frame(parent)
        comparison_frame.pack(fill=tk.BOTH, expand=True)
        
        # Before image
        before_frame = ttk.LabelFrame(comparison_frame, text="Before", padding=10)
        before_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        self.before_label = ttk.Label(before_frame, text="Select a thumbnail to optimize")
        self.before_label.pack(expand=True)
        
        # After image
        after_frame = ttk.LabelFrame(comparison_frame, text="After", padding=10)
        after_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        self.after_label = ttk.Label(after_frame, text="Optimization preview will appear here")
        self.after_label.pack(expand=True)
    
    def bind_events(self):
        """Bind GUI events"""
        self.root.bind("<Configure>", self.on_window_resize)
        
    def browse_video(self):
        """Browse for video file"""
        filetypes = [
            ("Video files", "*.mp4 *.avi *.mov *.mkv *.wmv *.flv *.webm"),
            ("All files", "*.*")
        ]
        
        filename = filedialog.askopenfilename(
            title="Select Video File",
            filetypes=filetypes
        )
        
        if filename:
            self.current_video_path.set(filename)
    
    def generate_thumbnails(self):
        """Generate thumbnails using AI"""
        if not self.current_video_path.get():
            messagebox.showerror("Error", "Please select a video file first")
            return
        
        # Disable button during generation
        self.generate_btn.config(state="disabled")
        self.status_label.config(text="Generating thumbnails...")
        self.generation_progress.set(0)
        
        # Create request
        request = ThumbnailRequest(
            video_path=self.current_video_path.get(),
            text_overlay=self.text_overlay.get() if self.text_overlay.get() else None,
            target_platform=self.target_platform.get(),
            style_preference=self.style_preference.get()
        )
        
        # Run generation in thread
        thread = threading.Thread(target=self._generate_thumbnails_thread, args=(request,))
        thread.daemon = True
        thread.start()
    
    def _generate_thumbnails_thread(self, request):
        """Generate thumbnails in background thread"""
        try:
            # Create async event loop
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Update progress
            self.root.after(0, lambda: self.generation_progress.set(25))
            
            # Generate thumbnail
            result = loop.run_until_complete(
                self.thumbnail_engine.generate_optimal_thumbnail(request)
            )
            
            # Update progress
            self.root.after(0, lambda: self.generation_progress.set(100))
            
            # Update UI with result
            self.root.after(0, lambda: self._update_thumbnail_results([result]))
            
        except Exception as e:
            logger.error(f"Thumbnail generation failed: {e}")
            self.root.after(0, lambda: self._show_generation_error(str(e)))
        
        finally:
            # Re-enable button
            self.root.after(0, lambda: self.generate_btn.config(state="normal"))
            self.root.after(0, lambda: self.status_label.config(text="Ready"))
    
    def generate_ab_variants(self):
        """Generate A/B test variants"""
        if not self.current_video_path.get():
            messagebox.showerror("Error", "Please select a video file first")
            return
        
        self.ab_generate_btn.config(state="disabled")
        self.status_label.config(text="Generating A/B test variants...")
        
        request = ThumbnailRequest(
            video_path=self.current_video_path.get(),
            text_overlay=self.text_overlay.get() if self.text_overlay.get() else None,
            target_platform=self.target_platform.get(),
            style_preference=self.style_preference.get()
        )
        
        thread = threading.Thread(target=self._generate_ab_variants_thread, args=(request,))
        thread.daemon = True
        thread.start()
    
    def _generate_ab_variants_thread(self, request):
        """Generate A/B variants in background thread"""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            variants = loop.run_until_complete(
                self.thumbnail_engine.generate_ab_test_variants(request, variant_count=3)
            )
            
            self.ab_test_variants = variants
            self.root.after(0, lambda: self._update_thumbnail_results(variants))
            
        except Exception as e:
            logger.error(f"A/B variant generation failed: {e}")
            self.root.after(0, lambda: self._show_generation_error(str(e)))
        
        finally:
            self.root.after(0, lambda: self.ab_generate_btn.config(state="normal"))
            self.root.after(0, lambda: self.status_label.config(text="Ready"))
    
    def _update_thumbnail_results(self, results):
        """Update thumbnail gallery with results"""
        # Clear existing thumbnails
        for widget in self.gallery_frame.winfo_children():
            widget.destroy()
        
        self.current_results = results
        
        # Display new thumbnails
        for i, result in enumerate(results):
            self._create_thumbnail_widget(result, i)
        
        # Update canvas scroll region
        self.gallery_frame.update_idletasks()
        self.thumbnail_canvas.configure(scrollregion=self.thumbnail_canvas.bbox("all"))
    
    def _create_thumbnail_widget(self, result, index):
        """Create widget for a single thumbnail result"""
        try:
            # Create frame for thumbnail
            thumb_frame = ttk.LabelFrame(self.gallery_frame, 
                                       text=f"Thumbnail {index + 1}", padding=10)
            thumb_frame.pack(fill=tk.X, pady=5)
            
            # Load and display image
            if os.path.exists(result.thumbnail_path):
                # Load image
                image = cv2.imread(result.thumbnail_path)
                image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                
                # Resize for display
                height, width = image_rgb.shape[:2]
                display_width = 300
                display_height = int(height * (display_width / width))
                
                image_resized = cv2.resize(image_rgb, (display_width, display_height))
                
                # Convert to PhotoImage
                pil_image = Image.fromarray(image_resized)
                photo = ImageTk.PhotoImage(pil_image)
                
                # Store reference to prevent garbage collection
                self.thumbnail_images[index] = photo
                
                # Create image label
                image_label = ttk.Label(thumb_frame, image=photo)
                image_label.pack()
                
                # Add click binding
                image_label.bind("<Button-1>", 
                               lambda e, idx=index: self._select_thumbnail(idx))
            else:
                ttk.Label(thumb_frame, text="Image not found").pack()
            
            # Add metrics
            metrics_frame = ttk.Frame(thumb_frame)
            metrics_frame.pack(fill=tk.X, pady=5)
            
            ttk.Label(metrics_frame, 
                     text=f"Predicted CTR: {result.predicted_ctr:.3f}").pack(side=tk.LEFT)
            ttk.Label(metrics_frame,
                     text=f"Confidence: {result.confidence_score:.3f}").pack(side=tk.RIGHT)
            
            # Add action buttons
            buttons_frame = ttk.Frame(thumb_frame)
            buttons_frame.pack(fill=tk.X, pady=5)
            
            ttk.Button(buttons_frame, text="Optimize",
                      command=lambda idx=index: self._optimize_thumbnail(idx)).pack(side=tk.LEFT)
            
            ttk.Button(buttons_frame, text="Save",
                      command=lambda idx=index: self._save_thumbnail(idx)).pack(side=tk.LEFT, padx=5)
            
            if result.ab_test_ready:
                ttk.Button(buttons_frame, text="Use in A/B Test",
                          command=lambda idx=index: self._add_to_ab_test(idx)).pack(side=tk.RIGHT)
            
        except Exception as e:
            logger.error(f"Thumbnail widget creation failed: {e}")
            ttk.Label(self.gallery_frame, text=f"Error loading thumbnail {index + 1}").pack(pady=5)
    
    def _select_thumbnail(self, index):
        """Select thumbnail for optimization"""
        if index < len(self.current_results):
            self.selected_thumbnail = self.current_results[index]
            self._update_optimization_preview()
    
    def _optimize_thumbnail(self, index):
        """Optimize selected thumbnail"""
        if index < len(self.current_results):
            result = self.current_results[index]
            # Implementation would go here
            messagebox.showinfo("Optimization", f"Optimizing thumbnail {index + 1}")
    
    def _save_thumbnail(self, index):
        """Save thumbnail to file"""
        if index < len(self.current_results):
            result = self.current_results[index]
            
            save_path = filedialog.asksaveasfilename(
                title="Save Thumbnail",
                defaultextension=".jpg",
                filetypes=[("JPEG files", "*.jpg"), ("PNG files", "*.png")]
            )
            
            if save_path:
                try:
                    import shutil
                    shutil.copy2(result.thumbnail_path, save_path)
                    messagebox.showinfo("Success", "Thumbnail saved successfully!")
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to save thumbnail: {e}")
    
    def _add_to_ab_test(self, index):
        """Add thumbnail to A/B test"""
        if index < len(self.current_results):
            # Implementation for adding to A/B test
            messagebox.showinfo("A/B Test", f"Added thumbnail {index + 1} to A/B test")
    
    def _update_optimization_preview(self):
        """Update optimization preview"""
        if self.selected_thumbnail and os.path.exists(self.selected_thumbnail.thumbnail_path):
            try:
                # Load and display before image
                image = cv2.imread(self.selected_thumbnail.thumbnail_path)
                image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                
                # Resize for preview
                preview_size = (250, 150)
                image_resized = cv2.resize(image_rgb, preview_size)
                
                pil_image = Image.fromarray(image_resized)
                photo = ImageTk.PhotoImage(pil_image)
                
                self.before_image = photo  # Keep reference
                self.before_label.configure(image=photo, text="")
                
            except Exception as e:
                logger.error(f"Preview update failed: {e}")
    
    def _show_generation_error(self, error_msg):
        """Show generation error message"""
        messagebox.showerror("Generation Error", f"Thumbnail generation failed:\n{error_msg}")
        self.generation_progress.set(0)
    
    def predict_ctr(self):
        """Predict CTR for selected thumbnail"""
        if self.selected_thumbnail:
            ctr = self.selected_thumbnail.predicted_ctr
            confidence = self.selected_thumbnail.confidence_score
            self.ctr_result_label.config(
                text=f"CTR: {ctr:.3f} (Confidence: {confidence:.3f})"
            )
        else:
            messagebox.showwarning("Warning", "Please select a thumbnail first")
    
    def create_ab_test(self):
        """Create new A/B test"""
        if not self.ab_test_variants:
            messagebox.showerror("Error", "Please generate A/B test variants first")
            return
        
        test_name = self.test_name_var.get()
        if not test_name:
            messagebox.showerror("Error", "Please enter a test name")
            return
        
        try:
            # Create A/B test
            request = ThumbnailRequest(
                video_path=self.current_video_path.get(),
                target_platform=self.target_platform.get()
            )
            
            # Run in thread
            thread = threading.Thread(target=self._create_ab_test_thread, 
                                    args=(request, test_name))
            thread.daemon = True
            thread.start()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create A/B test: {e}")
    
    def _create_ab_test_thread(self, request, test_name):
        """Create A/B test in background thread"""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            test_id = loop.run_until_complete(
                self.thumbnail_engine.create_ab_test(request, test_name, self.ab_test_variants)
            )
            
            if test_id:
                self.root.after(0, lambda: messagebox.showinfo("Success", 
                                f"A/B test created successfully!\nTest ID: {test_id}"))
                self.root.after(0, self.refresh_ab_tests)
            else:
                self.root.after(0, lambda: messagebox.showerror("Error", 
                                "Failed to create A/B test"))
                
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", 
                            f"A/B test creation failed: {e}"))
    
    def view_ab_results(self):
        """View A/B test results"""
        selection = self.ab_tests_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select an A/B test first")
            return
        
        # Get test ID from selection
        item = self.ab_tests_tree.item(selection[0])
        test_id = item['values'][0]
        
        # Implementation for viewing results
        messagebox.showinfo("Results", f"Viewing results for test: {test_id}")
    
    def stop_ab_test(self):
        """Stop active A/B test"""
        selection = self.ab_tests_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select an A/B test first")
            return
        
        item = self.ab_tests_tree.item(selection[0])
        test_id = item['values'][0]
        
        result = messagebox.askyesno("Confirm", f"Stop A/B test {test_id}?")
        if result:
            try:
                self.thumbnail_engine.ab_testing.stop_test(test_id, "Manual stop")
                messagebox.showinfo("Success", "A/B test stopped successfully")
                self.refresh_ab_tests()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to stop test: {e}")
    
    def refresh_ab_tests(self):
        """Refresh A/B tests list"""
        try:
            # Clear existing items
            for item in self.ab_tests_tree.get_children():
                self.ab_tests_tree.delete(item)
            
            # Get active tests
            active_tests = self.thumbnail_engine.ab_testing.get_active_tests()
            
            # Add to tree
            for test in active_tests:
                self.ab_tests_tree.insert("", tk.END, values=(
                    test['test_id'][:8] + "...",  # Truncated ID
                    test['test_name'],
                    test['platform'],
                    test['status'],
                    "3"  # Placeholder variant count
                ))
                
        except Exception as e:
            logger.error(f"Failed to refresh A/B tests: {e}")
    
    def save_settings(self):
        """Save application settings"""
        try:
            settings = {
                'stable_diffusion_api_key': self.sd_api_key.get(),
                'openai_api_key': self.openai_api_key.get()
            }
            
            # Save to environment or config file
            os.environ['STABLE_DIFFUSION_API_KEY'] = settings['stable_diffusion_api_key']
            os.environ['OPENAI_API_KEY'] = settings['openai_api_key']
            
            messagebox.showinfo("Success", "Settings saved successfully!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save settings: {e}")
    
    def train_ctr_model(self):
        """Train CTR prediction model"""
        messagebox.showinfo("Training", "CTR model training started. This may take several hours.")
        # Implementation would start model training in background
    
    def update_models(self):
        """Update AI models"""
        messagebox.showinfo("Update", "Model update started. Please wait...")
        # Implementation would download and update models
    
    def on_window_resize(self, event):
        """Handle window resize events"""
        if event.widget == self.root:
            # Update canvas scroll region
            if hasattr(self, 'thumbnail_canvas'):
                self.root.after_idle(lambda: self.thumbnail_canvas.configure(
                    scrollregion=self.thumbnail_canvas.bbox("all")
                ))
    
    def run(self):
        """Start the GUI application"""
        try:
            # Load initial settings
            self.sd_api_key.set(os.getenv('STABLE_DIFFUSION_API_KEY', ''))
            self.openai_api_key.set(os.getenv('OPENAI_API_KEY', ''))
            
            # Refresh A/B tests
            self.refresh_ab_tests()
            
            # Start main loop
            self.root.mainloop()
            
        except Exception as e:
            logger.error(f"GUI application failed: {e}")
            messagebox.showerror("Fatal Error", f"Application failed to start: {e}")

def main():
    """Main entry point"""
    try:
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Create and run dashboard
        dashboard = ThumbnailDashboard()
        dashboard.run()
        
    except Exception as e:
        print(f"Failed to start Thumbnail Intelligence Dashboard: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()