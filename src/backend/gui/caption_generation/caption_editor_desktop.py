"""
Desktop Caption Editor with Hook Suggestions

Advanced GUI interface for caption generation, editing, and optimization
with real-time hook suggestions and A/B testing capabilities.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import asyncio
import threading
from typing import List, Dict, Any, Optional
import json
from datetime import datetime
import logging

from ...agents.ai_ml.caption_generation.caption_generation_intelligence import (
    CaptionGenerationIntelligence, 
    CaptionVariation,
    HookPattern
)

logger = logging.getLogger(__name__)


class CaptionEditorDesktop:
    """Desktop interface for caption generation and optimization"""
    
    def __init__(self, root: Optional[tk.Tk] = None):
        self.root = root if root else tk.Tk()
        self.setup_window()
        
        # Initialize caption generation engine
        self.caption_engine = CaptionGenerationIntelligence()
        
        # Data storage
        self.current_variations: Dict[str, List[CaptionVariation]] = {}
        self.selected_platform = tk.StringVar(value='tiktok')
        self.current_transcript = ""
        self.video_analysis = {}
        
        # UI Components
        self.setup_ui()
        self.setup_styles()
        
        # Real-time features
        self.suggestion_thread = None
        self.is_generating = False
        
    def setup_window(self):
        """Setup main window properties"""
        self.root.title("Auriel AI - Caption Generation Studio")
        self.root.geometry("1400x900")
        self.root.minsize(1200, 700)
        
        # Set icon if available
        try:
            self.root.iconbitmap("assets/logo.ico")
        except:
            pass
            
        # Configure grid weights for responsiveness
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        
    def setup_styles(self):
        """Setup UI styles with violet theme"""
        style = ttk.Style()
        
        # Violet theme colors
        violet_primary = "#8B5CF6"
        violet_secondary = "#A78BFA"
        violet_light = "#DDD6FE"
        violet_dark = "#5B21B6"
        bg_dark = "#0A0A0A"
        bg_card = "#1F1F1F"
        text_primary = "#FFFFFF"
        text_secondary = "#A1A1AA"
        
        # Configure styles
        style.configure('Title.TLabel', 
                       foreground=text_primary, 
                       background=bg_dark, 
                       font=('Segoe UI', 24, 'bold'))
        
        style.configure('Subtitle.TLabel',
                       foreground=text_secondary,
                       background=bg_dark,
                       font=('Segoe UI', 12))
                       
        style.configure('Violet.TButton',
                       foreground=text_primary,
                       background=violet_primary,
                       font=('Segoe UI', 10, 'bold'))
                       
        style.configure('Card.TFrame',
                       background=bg_card,
                       relief='flat',
                       borderwidth=1)
                       
    def setup_ui(self):
        """Setup the main UI layout"""
        # Main container with dark background
        main_frame = ttk.Frame(self.root, style='Card.TFrame')
        main_frame.grid(row=0, column=0, sticky='nsew', padx=10, pady=10)
        main_frame.grid_rowconfigure(1, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)
        
        # Header
        self.setup_header(main_frame)
        
        # Main content area
        content_frame = ttk.Frame(main_frame, style='Card.TFrame')
        content_frame.grid(row=1, column=0, sticky='nsew', padx=5, pady=5)
        content_frame.grid_rowconfigure(0, weight=1)
        content_frame.grid_columnconfigure(1, weight=2)  # Give more space to main editor
        
        # Left panel - Input and controls
        self.setup_left_panel(content_frame)
        
        # Main editor area
        self.setup_main_editor(content_frame)
        
        # Right panel - Hook suggestions and analytics
        self.setup_right_panel(content_frame)
        
        # Bottom status bar
        self.setup_status_bar(main_frame)
        
    def setup_header(self, parent):
        """Setup header with title and platform selector"""
        header_frame = ttk.Frame(parent, style='Card.TFrame')
        header_frame.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        header_frame.grid_columnconfigure(1, weight=1)
        
        # Title
        title_label = ttk.Label(header_frame, 
                               text="Caption Generation Studio",
                               style='Title.TLabel')
        title_label.grid(row=0, column=0, sticky='w')
        
        # Platform selector
        platform_frame = ttk.Frame(header_frame, style='Card.TFrame')
        platform_frame.grid(row=0, column=2, sticky='e')
        
        ttk.Label(platform_frame, 
                 text="Platform:",
                 style='Subtitle.TLabel').grid(row=0, column=0, padx=(0, 5))
        
        platform_combo = ttk.Combobox(platform_frame,
                                     textvariable=self.selected_platform,
                                     values=['tiktok', 'youtube', 'instagram'],
                                     state='readonly',
                                     width=12)
        platform_combo.grid(row=0, column=1)
        platform_combo.bind('<<ComboboxSelected>>', self.on_platform_change)
        
    def setup_left_panel(self, parent):
        """Setup left panel with input controls"""
        left_panel = ttk.Frame(parent, style='Card.TFrame')
        left_panel.grid(row=0, column=0, sticky='nsew', padx=(0, 5))
        left_panel.grid_rowconfigure(2, weight=1)
        
        # Input section
        input_label = ttk.Label(left_panel, 
                               text="Video Analysis Input",
                               style='Subtitle.TLabel')
        input_label.grid(row=0, column=0, sticky='w', pady=(0, 5))
        
        # Transcript input
        ttk.Label(left_panel, text="Transcript:").grid(row=1, column=0, sticky='w')
        
        transcript_frame = ttk.Frame(left_panel)
        transcript_frame.grid(row=2, column=0, sticky='nsew', pady=(5, 10))
        transcript_frame.grid_rowconfigure(0, weight=1)
        transcript_frame.grid_columnconfigure(0, weight=1)
        
        self.transcript_text = tk.Text(transcript_frame, 
                                      wrap=tk.WORD, 
                                      height=8,
                                      bg='#2A2A2A',
                                      fg='#FFFFFF',
                                      font=('Consolas', 10))
        self.transcript_text.grid(row=0, column=0, sticky='nsew')
        
        # Scrollbar for transcript
        transcript_scroll = ttk.Scrollbar(transcript_frame, 
                                         orient=tk.VERTICAL, 
                                         command=self.transcript_text.yview)
        transcript_scroll.grid(row=0, column=1, sticky='ns')
        self.transcript_text.configure(yscrollcommand=transcript_scroll.set)
        
        # Upload buttons
        upload_frame = ttk.Frame(left_panel)
        upload_frame.grid(row=3, column=0, sticky='ew', pady=5)
        
        ttk.Button(upload_frame,
                  text="Load Video Analysis",
                  command=self.load_video_analysis).grid(row=0, column=0, padx=(0, 5))
                  
        ttk.Button(upload_frame,
                  text="Import Transcript",
                  command=self.import_transcript).grid(row=0, column=1)
        
        # Generation settings
        settings_label = ttk.Label(left_panel,
                                  text="Generation Settings",
                                  style='Subtitle.TLabel')
        settings_label.grid(row=4, column=0, sticky='w', pady=(15, 5))
        
        # Variations count
        variations_frame = ttk.Frame(left_panel)
        variations_frame.grid(row=5, column=0, sticky='ew', pady=2)
        
        ttk.Label(variations_frame, text="Variations:").grid(row=0, column=0, sticky='w')
        self.variations_var = tk.StringVar(value='5')
        variations_spin = ttk.Spinbox(variations_frame,
                                     from_=1, to=10,
                                     width=5,
                                     textvariable=self.variations_var)
        variations_spin.grid(row=0, column=1, sticky='e')
        
        # Content type
        content_frame = ttk.Frame(left_panel)
        content_frame.grid(row=6, column=0, sticky='ew', pady=2)
        
        ttk.Label(content_frame, text="Content Type:").grid(row=0, column=0, sticky='w')
        self.content_type = tk.StringVar(value='general')
        content_combo = ttk.Combobox(content_frame,
                                   textvariable=self.content_type,
                                   values=['general', 'educational', 'entertainment', 'business', 'lifestyle'],
                                   state='readonly',
                                   width=12)
        content_combo.grid(row=0, column=1, sticky='e')
        
        # Generate button
        generate_btn = ttk.Button(left_panel,
                                 text="🚀 Generate Captions",
                                 style='Violet.TButton',
                                 command=self.generate_captions)
        generate_btn.grid(row=7, column=0, sticky='ew', pady=(15, 5))
        
    def setup_main_editor(self, parent):
        """Setup main caption editor area"""
        editor_panel = ttk.Frame(parent, style='Card.TFrame')
        editor_panel.grid(row=0, column=1, sticky='nsew', padx=5)
        editor_panel.grid_rowconfigure(1, weight=1)
        editor_panel.grid_columnconfigure(0, weight=1)
        
        # Editor header
        editor_header = ttk.Frame(editor_panel)
        editor_header.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        editor_header.grid_columnconfigure(0, weight=1)
        
        ttk.Label(editor_header,
                 text="Caption Variations",
                 style='Subtitle.TLabel').grid(row=0, column=0, sticky='w')
        
        # Toolbar
        toolbar = ttk.Frame(editor_header)
        toolbar.grid(row=0, column=1, sticky='e')
        
        ttk.Button(toolbar,
                  text="🔄 Refresh",
                  command=self.refresh_variations).grid(row=0, column=0, padx=2)
                  
        ttk.Button(toolbar,
                  text="📊 A/B Test",
                  command=self.create_ab_test).grid(row=0, column=1, padx=2)
                  
        ttk.Button(toolbar,
                  text="💾 Save All",
                  command=self.save_variations).grid(row=0, column=2, padx=2)
        
        # Caption variations notebook
        self.variations_notebook = ttk.Notebook(editor_panel)
        self.variations_notebook.grid(row=1, column=0, sticky='nsew')
        
        # Initially create tabs for common platforms
        for platform in ['tiktok', 'youtube', 'instagram']:
            self.create_platform_tab(platform)
            
    def setup_right_panel(self, parent):
        """Setup right panel with hook suggestions and analytics"""
        right_panel = ttk.Frame(parent, style='Card.TFrame')
        right_panel.grid(row=0, column=2, sticky='nsew', padx=(5, 0))
        right_panel.grid_rowconfigure(1, weight=1)
        right_panel.grid_rowconfigure(3, weight=1)
        
        # Hook suggestions section
        hooks_label = ttk.Label(right_panel,
                               text="Hook Suggestions",
                               style='Subtitle.TLabel')
        hooks_label.grid(row=0, column=0, sticky='w', pady=(0, 5))
        
        # Hook suggestions listbox
        hooks_frame = ttk.Frame(right_panel)
        hooks_frame.grid(row=1, column=0, sticky='nsew', pady=(0, 10))
        hooks_frame.grid_rowconfigure(0, weight=1)
        hooks_frame.grid_columnconfigure(0, weight=1)
        
        self.hooks_listbox = tk.Listbox(hooks_frame,
                                       bg='#2A2A2A',
                                       fg='#FFFFFF',
                                       font=('Segoe UI', 9),
                                       selectmode=tk.SINGLE)
        self.hooks_listbox.grid(row=0, column=0, sticky='nsew')
        self.hooks_listbox.bind('<Double-Button-1>', self.apply_hook_suggestion)
        
        hooks_scroll = ttk.Scrollbar(hooks_frame,
                                    orient=tk.VERTICAL,
                                    command=self.hooks_listbox.yview)
        hooks_scroll.grid(row=0, column=1, sticky='ns')
        self.hooks_listbox.configure(yscrollcommand=hooks_scroll.set)
        
        # Analytics section
        analytics_label = ttk.Label(right_panel,
                                   text="Performance Analytics",
                                   style='Subtitle.TLabel')
        analytics_label.grid(row=2, column=0, sticky='w', pady=(0, 5))
        
        # Analytics display
        analytics_frame = ttk.Frame(right_panel)
        analytics_frame.grid(row=3, column=0, sticky='nsew')
        analytics_frame.grid_rowconfigure(0, weight=1)
        analytics_frame.grid_columnconfigure(0, weight=1)
        
        self.analytics_text = tk.Text(analytics_frame,
                                     wrap=tk.WORD,
                                     bg='#2A2A2A',
                                     fg='#FFFFFF',
                                     font=('Consolas', 9),
                                     state=tk.DISABLED)
        self.analytics_text.grid(row=0, column=0, sticky='nsew')
        
        analytics_scroll = ttk.Scrollbar(analytics_frame,
                                        orient=tk.VERTICAL,
                                        command=self.analytics_text.yview)
        analytics_scroll.grid(row=0, column=1, sticky='ns')
        self.analytics_text.configure(yscrollcommand=analytics_scroll.set)
        
        # Refresh analytics button
        ttk.Button(right_panel,
                  text="🔄 Update Analytics",
                  command=self.update_analytics).grid(row=4, column=0, sticky='ew', pady=(10, 0))
                  
    def setup_status_bar(self, parent):
        """Setup status bar at bottom"""
        self.status_bar = ttk.Label(parent,
                                   text="Ready",
                                   style='Subtitle.TLabel',
                                   relief=tk.SUNKEN,
                                   anchor=tk.W)
        self.status_bar.grid(row=2, column=0, sticky='ew', pady=(5, 0))
        
    def create_platform_tab(self, platform: str):
        """Create a tab for platform-specific variations"""
        tab_frame = ttk.Frame(self.variations_notebook)
        self.variations_notebook.add(tab_frame, text=platform.title())
        
        # Configure grid
        tab_frame.grid_rowconfigure(0, weight=1)
        tab_frame.grid_columnconfigure(0, weight=1)
        
        # Create treeview for variations
        columns = ('Score', 'Hook Type', 'Length', 'Caption')
        tree = ttk.Treeview(tab_frame, columns=columns, show='headings')
        
        # Configure column headings and widths
        tree.heading('Score', text='Score')
        tree.heading('Hook Type', text='Hook Type')
        tree.heading('Length', text='Length')
        tree.heading('Caption', text='Caption')
        
        tree.column('Score', width=80, anchor='center')
        tree.column('Hook Type', width=100, anchor='center')
        tree.column('Length', width=80, anchor='center')
        tree.column('Caption', width=400, anchor='w')
        
        tree.grid(row=0, column=0, sticky='nsew')
        
        # Scrollbar for treeview
        tree_scroll = ttk.Scrollbar(tab_frame, orient=tk.VERTICAL, command=tree.yview)
        tree_scroll.grid(row=0, column=1, sticky='ns')
        tree.configure(yscrollcommand=tree_scroll.set)
        
        # Context menu for variations
        tree.bind('<Button-3>', lambda e: self.show_variation_context_menu(e, platform))
        tree.bind('<Double-Button-1>', lambda e: self.edit_variation(e, platform))
        
        # Store reference to tree
        setattr(self, f'{platform}_tree', tree)
        
    def on_platform_change(self, event=None):
        """Handle platform selection change"""
        platform = self.selected_platform.get()
        self.update_hook_suggestions(platform)
        self.update_analytics()
        self.update_status(f"Switched to {platform.title()}")
        
    def load_video_analysis(self):
        """Load video analysis from file"""
        file_path = filedialog.askopenfilename(
            title="Load Video Analysis",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    self.video_analysis = json.load(f)
                    
                # Extract transcript if available
                transcript = self.video_analysis.get('transcript', '')
                if transcript:
                    self.transcript_text.delete('1.0', tk.END)
                    self.transcript_text.insert('1.0', transcript)
                    self.current_transcript = transcript
                    
                self.update_status(f"Loaded video analysis: {file_path}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load video analysis: {str(e)}")
                
    def import_transcript(self):
        """Import transcript from text file"""
        file_path = filedialog.askopenfilename(
            title="Import Transcript",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    transcript = f.read()
                    
                self.transcript_text.delete('1.0', tk.END)
                self.transcript_text.insert('1.0', transcript)
                self.current_transcript = transcript
                
                self.update_status(f"Imported transcript: {file_path}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to import transcript: {str(e)}")
                
    def generate_captions(self):
        """Generate caption variations"""
        # Get current transcript
        transcript = self.transcript_text.get('1.0', tk.END).strip()
        if not transcript:
            messagebox.showwarning("Warning", "Please enter a transcript first")
            return
            
        self.current_transcript = transcript
        self.is_generating = True
        self.update_status("Generating captions...")
        
        # Prepare video analysis if not loaded
        if not self.video_analysis:
            self.video_analysis = {
                'transcript': transcript,
                'key_moments': [],
                'sentiment': {},
                'hooks': {}
            }
            
        # Run generation in separate thread to avoid blocking UI
        thread = threading.Thread(target=self._generate_captions_async)
        thread.daemon = True
        thread.start()
        
    def _generate_captions_async(self):
        """Async caption generation"""
        try:
            platforms = [self.selected_platform.get()]
            variations_count = int(self.variations_var.get())
            content_type = self.content_type.get()
            
            # Run the async function
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            variations = loop.run_until_complete(
                self.caption_engine.generate_captions(
                    video_analysis=self.video_analysis,
                    target_platforms=platforms,
                    content_type=content_type,
                    variations_per_platform=variations_count
                )
            )
            
            loop.close()
            
            # Update UI in main thread
            self.root.after(0, lambda: self._update_variations_ui(variations))
            
        except Exception as e:
            logger.error(f"Caption generation failed: {e}")
            self.root.after(0, lambda: self._handle_generation_error(str(e)))
            
    def _update_variations_ui(self, variations: Dict[str, List[CaptionVariation]]):
        """Update UI with generated variations"""
        self.current_variations = variations
        
        for platform, platform_variations in variations.items():
            tree = getattr(self, f'{platform}_tree', None)
            if not tree:
                continue
                
            # Clear existing items
            for item in tree.get_children():
                tree.delete(item)
                
            # Add new variations
            for i, variation in enumerate(platform_variations):
                score = f"{variation.engagement_score * 0.5 + variation.virality_score * 0.5:.2f}"
                tree.insert('', 'end', values=(
                    score,
                    variation.hook_type.replace('_', ' ').title(),
                    f"{variation.length}ch",
                    variation.text
                ))
                
        self.is_generating = False
        self.update_status(f"Generated {sum(len(v) for v in variations.values())} caption variations")
        
        # Update hook suggestions based on generated content
        self.update_hook_suggestions(self.selected_platform.get())
        
    def _handle_generation_error(self, error_message: str):
        """Handle caption generation error"""
        self.is_generating = False
        self.update_status("Caption generation failed")
        messagebox.showerror("Generation Error", f"Failed to generate captions: {error_message}")
        
    def refresh_variations(self):
        """Refresh current variations"""
        if not self.current_transcript:
            messagebox.showwarning("Warning", "No transcript available")
            return
            
        self.generate_captions()
        
    def create_ab_test(self):
        """Create A/B test from current variations"""
        platform = self.selected_platform.get()
        if platform not in self.current_variations:
            messagebox.showwarning("Warning", "No variations available for A/B testing")
            return
            
        variations = self.current_variations[platform]
        if len(variations) < 3:
            messagebox.showwarning("Warning", "Need at least 3 variations for A/B testing")
            return
            
        try:
            test_parameters = {
                'platform': platform,
                'content_type': self.content_type.get(),
                'test_duration': '7d'
            }
            
            test_result = self.caption_engine.create_ab_test_variations(variations, test_parameters)
            
            # Show test details
            test_dialog = ABTestDialog(self.root, test_result)
            self.update_status(f"Created A/B test: {test_result['test_id']}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create A/B test: {str(e)}")
            
    def save_variations(self):
        """Save all variations to file"""
        if not self.current_variations:
            messagebox.showwarning("Warning", "No variations to save")
            return
            
        file_path = filedialog.asksaveasfilename(
            title="Save Caption Variations",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                # Convert variations to serializable format
                serializable_data = {}
                for platform, variations in self.current_variations.items():
                    serializable_data[platform] = [
                        {
                            'text': v.text,
                            'platform': v.platform,
                            'hook_type': v.hook_type,
                            'engagement_score': v.engagement_score,
                            'virality_score': v.virality_score,
                            'length': v.length,
                            'hook_strength': v.hook_strength,
                            'platform_optimization_score': v.platform_optimization_score
                        }
                        for v in variations
                    ]
                    
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(serializable_data, f, indent=2, ensure_ascii=False)
                    
                self.update_status(f"Saved variations: {file_path}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save variations: {str(e)}")
                
    def update_hook_suggestions(self, platform: str):
        """Update hook suggestions for platform"""
        try:
            hook_patterns = self.caption_engine.hook_database.get_best_patterns_for_platform(platform)
            
            self.hooks_listbox.delete(0, tk.END)
            
            for pattern in hook_patterns:
                success_rate = f"{pattern.success_rate:.0%}"
                display_text = f"[{success_rate}] {pattern.category.title()}: {pattern.pattern[:60]}"
                self.hooks_listbox.insert(tk.END, display_text)
                
        except Exception as e:
            logger.error(f"Failed to update hook suggestions: {e}")
            
    def apply_hook_suggestion(self, event):
        """Apply selected hook suggestion to current editing"""
        selection = self.hooks_listbox.curselection()
        if not selection:
            return
            
        # Get selected pattern
        pattern_index = selection[0]
        platform = self.selected_platform.get()
        patterns = self.caption_engine.hook_database.get_best_patterns_for_platform(platform)
        
        if pattern_index < len(patterns):
            pattern = patterns[pattern_index]
            
            # Show pattern application dialog
            PatternApplicationDialog(self.root, pattern, self.current_transcript, self.apply_pattern)
            
    def apply_pattern(self, pattern: HookPattern, filled_pattern: str):
        """Apply pattern to generate new variation"""
        try:
            # This would integrate the pattern into caption generation
            # For now, we'll just show it as a suggestion
            messagebox.showinfo("Pattern Applied", f"Pattern applied: {filled_pattern}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to apply pattern: {str(e)}")
            
    def update_analytics(self):
        """Update analytics display"""
        try:
            platform = self.selected_platform.get()
            analytics = self.caption_engine.get_caption_analytics(platform)
            
            # Format analytics text
            analytics_text = f"""Platform Analytics - {platform.title()}
            
Engagement Rate: {analytics.get('avg_engagement_rate', 0):.1%}
Virality Score: {analytics.get('avg_virality_score', 0):.1%}

Top Performing Hooks:
{chr(10).join(f"• {hook}" for hook in analytics.get('top_performing_hooks', []))}

Trending Patterns:
{chr(10).join(f"• {pattern}" for pattern in analytics.get('trending_patterns', []))}

Emoji Performance:
{chr(10).join(f"• {emoji}: {score:.2f}x" for emoji, score in analytics.get('emoji_performance', {}).items())}
"""
            
            self.analytics_text.config(state=tk.NORMAL)
            self.analytics_text.delete('1.0', tk.END)
            self.analytics_text.insert('1.0', analytics_text)
            self.analytics_text.config(state=tk.DISABLED)
            
        except Exception as e:
            logger.error(f"Failed to update analytics: {e}")
            
    def show_variation_context_menu(self, event, platform: str):
        """Show context menu for variation"""
        # Create context menu
        context_menu = tk.Menu(self.root, tearoff=0)
        context_menu.add_command(label="Copy Caption", command=lambda: self.copy_variation(platform))
        context_menu.add_command(label="Edit Caption", command=lambda: self.edit_variation(event, platform))
        context_menu.add_command(label="Create A/B Test", command=lambda: self.create_ab_test_from_variation(platform))
        context_menu.add_separator()
        context_menu.add_command(label="Delete Variation", command=lambda: self.delete_variation(platform))
        
        try:
            context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            context_menu.grab_release()
            
    def copy_variation(self, platform: str):
        """Copy selected variation to clipboard"""
        tree = getattr(self, f'{platform}_tree')
        selection = tree.selection()
        if selection:
            item = selection[0]
            caption = tree.item(item, 'values')[3]  # Caption column
            self.root.clipboard_clear()
            self.root.clipboard_append(caption)
            self.update_status("Caption copied to clipboard")
            
    def edit_variation(self, event, platform: str):
        """Edit selected variation"""
        tree = getattr(self, f'{platform}_tree')
        selection = tree.selection()
        if not selection:
            selection = tree.identify_row(event.y)
            if selection:
                tree.selection_set(selection)
            else:
                return
                
        item = selection[0] if isinstance(selection, tuple) else selection
        values = tree.item(item, 'values')
        if values:
            caption = values[3]  # Caption column
            CaptionEditDialog(self.root, caption, lambda new_caption: self.update_variation(platform, item, new_caption))
            
    def update_variation(self, platform: str, item_id: str, new_caption: str):
        """Update variation with new caption"""
        tree = getattr(self, f'{platform}_tree')
        values = list(tree.item(item_id, 'values'))
        values[3] = new_caption  # Update caption
        values[2] = f"{len(new_caption)}ch"  # Update length
        tree.item(item_id, values=values)
        self.update_status("Caption updated")
        
    def create_ab_test_from_variation(self, platform: str):
        """Create A/B test from selected variation"""
        # Implementation would create test from specific variation
        messagebox.showinfo("A/B Test", "A/B test created from selected variation")
        
    def delete_variation(self, platform: str):
        """Delete selected variation"""
        tree = getattr(self, f'{platform}_tree')
        selection = tree.selection()
        if selection:
            tree.delete(selection[0])
            self.update_status("Variation deleted")
            
    def update_status(self, message: str):
        """Update status bar message"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.status_bar.config(text=f"[{timestamp}] {message}")
        
    def run(self):
        """Run the application"""
        self.root.mainloop()


class ABTestDialog:
    """Dialog for A/B test configuration and results"""
    
    def __init__(self, parent, test_data):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("A/B Test Configuration")
        self.dialog.geometry("600x400")
        self.dialog.resizable(False, False)
        
        # Make dialog modal
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self.test_data = test_data
        self.setup_ui()
        
    def setup_ui(self):
        """Setup dialog UI"""
        # Header
        header_label = ttk.Label(self.dialog,
                                text=f"A/B Test: {self.test_data['test_id']}",
                                font=('Segoe UI', 16, 'bold'))
        header_label.pack(pady=10)
        
        # Test groups display
        notebook = ttk.Notebook(self.dialog)
        notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        for group_name, variations in self.test_data['test_groups'].items():
            self.create_group_tab(notebook, group_name, variations)
            
        # Buttons
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Button(button_frame,
                  text="Start Test",
                  command=self.start_test).pack(side=tk.RIGHT, padx=5)
                  
        ttk.Button(button_frame,
                  text="Cancel",
                  command=self.dialog.destroy).pack(side=tk.RIGHT)
                  
    def create_group_tab(self, notebook, group_name, variations):
        """Create tab for test group"""
        frame = ttk.Frame(notebook)
        notebook.add(frame, text=group_name.title())
        
        # Create listbox for variations
        listbox = tk.Listbox(frame, height=10)
        listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        for i, variation in enumerate(variations):
            listbox.insert(tk.END, f"{i+1}. {variation.text}")
            
    def start_test(self):
        """Start the A/B test"""
        messagebox.showinfo("Test Started", "A/B test has been started!")
        self.dialog.destroy()


class PatternApplicationDialog:
    """Dialog for applying hook patterns"""
    
    def __init__(self, parent, pattern: HookPattern, transcript: str, callback):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Apply Hook Pattern")
        self.dialog.geometry("500x300")
        
        self.pattern = pattern
        self.transcript = transcript
        self.callback = callback
        
        self.setup_ui()
        
    def setup_ui(self):
        """Setup dialog UI"""
        # Pattern info
        info_frame = ttk.Frame(self.dialog)
        info_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Label(info_frame, text=f"Pattern: {self.pattern.pattern}", font=('Segoe UI', 12, 'bold')).pack(anchor=tk.W)
        ttk.Label(info_frame, text=f"Category: {self.pattern.category}").pack(anchor=tk.W)
        ttk.Label(info_frame, text=f"Success Rate: {self.pattern.success_rate:.0%}").pack(anchor=tk.W)
        
        # Pattern input
        ttk.Label(self.dialog, text="Fill in the pattern:").pack(anchor=tk.W, padx=20)
        
        self.pattern_entry = tk.Text(self.dialog, height=4, wrap=tk.WORD)
        self.pattern_entry.pack(fill=tk.X, padx=20, pady=5)
        self.pattern_entry.insert('1.0', self.pattern.pattern)
        
        # Buttons
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Button(button_frame, text="Apply", command=self.apply_pattern).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.dialog.destroy).pack(side=tk.RIGHT)
        
    def apply_pattern(self):
        """Apply the pattern"""
        filled_pattern = self.pattern_entry.get('1.0', tk.END).strip()
        self.callback(self.pattern, filled_pattern)
        self.dialog.destroy()


class CaptionEditDialog:
    """Dialog for editing captions"""
    
    def __init__(self, parent, caption: str, callback):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Edit Caption")
        self.dialog.geometry("500x200")
        
        self.caption = caption
        self.callback = callback
        
        self.setup_ui()
        
    def setup_ui(self):
        """Setup dialog UI"""
        # Caption editor
        ttk.Label(self.dialog, text="Edit Caption:").pack(anchor=tk.W, padx=20, pady=(20, 5))
        
        self.caption_entry = tk.Text(self.dialog, height=5, wrap=tk.WORD)
        self.caption_entry.pack(fill=tk.BOTH, expand=True, padx=20, pady=5)
        self.caption_entry.insert('1.0', self.caption)
        
        # Character count
        self.char_count = ttk.Label(self.dialog, text=f"Characters: {len(self.caption)}")
        self.char_count.pack(anchor=tk.W, padx=20)
        
        self.caption_entry.bind('<KeyRelease>', self.update_char_count)
        
        # Buttons
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Button(button_frame, text="Save", command=self.save_caption).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.dialog.destroy).pack(side=tk.RIGHT)
        
    def update_char_count(self, event=None):
        """Update character count"""
        text = self.caption_entry.get('1.0', tk.END).strip()
        self.char_count.config(text=f"Characters: {len(text)}")
        
    def save_caption(self):
        """Save the edited caption"""
        new_caption = self.caption_entry.get('1.0', tk.END).strip()
        self.callback(new_caption)
        self.dialog.destroy()


def main():
    """Main entry point for desktop caption editor"""
    try:
        app = CaptionEditorDesktop()
        app.run()
    except Exception as e:
        logger.error(f"Failed to start caption editor: {e}")
        messagebox.showerror("Startup Error", f"Failed to start application: {str(e)}")


if __name__ == "__main__":
    main()