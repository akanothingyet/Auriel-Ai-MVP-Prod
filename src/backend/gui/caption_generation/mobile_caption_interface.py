"""
Mobile Caption Interface with Swipe-Based Selection

Modern mobile interface for caption generation optimized for touch devices
with swipe gestures, quick actions, and mobile-first UX.
"""

import tkinter as tk
from tkinter import ttk
import asyncio
import threading
from typing import List, Dict, Any, Optional, Callable
import json
import logging
from datetime import datetime

from ...agents.ai_ml.caption_generation.caption_generation_intelligence import (
    CaptionGenerationIntelligence,
    CaptionVariation
)

logger = logging.getLogger(__name__)


class SwipeGestureDetector:
    """Detects swipe gestures on mobile interface"""
    
    def __init__(self, widget, callback: Callable[[str], None]):
        self.widget = widget
        self.callback = callback
        self.start_x = 0
        self.start_y = 0
        self.min_swipe_distance = 50
        self.max_vertical_variance = 30
        
        # Bind touch events
        self.widget.bind('<Button-1>', self.on_touch_start)
        self.widget.bind('<B1-Motion>', self.on_touch_move)
        self.widget.bind('<ButtonRelease-1>', self.on_touch_end)
        
    def on_touch_start(self, event):
        """Handle touch start"""
        self.start_x = event.x
        self.start_y = event.y
        
    def on_touch_move(self, event):
        """Handle touch move (for visual feedback)"""
        # Could add visual swipe indicator here
        pass
        
    def on_touch_end(self, event):
        """Handle touch end and detect swipe"""
        end_x = event.x
        end_y = event.y
        
        dx = end_x - self.start_x
        dy = abs(end_y - self.start_y)
        
        # Check if it's a valid horizontal swipe
        if abs(dx) >= self.min_swipe_distance and dy <= self.max_vertical_variance:
            if dx > 0:
                self.callback('right')
            else:
                self.callback('left')


class MobileCaptionCard(tk.Frame):
    """Individual caption card with mobile-optimized layout"""
    
    def __init__(self, parent, variation: CaptionVariation, on_select: Callable, on_action: Callable):
        super().__init__(parent, relief='solid', borderwidth=1, bg='#1F1F1F')
        
        self.variation = variation
        self.on_select = on_select
        self.on_action = on_action
        self.selected = False
        
        self.setup_ui()
        self.setup_gestures()
        
    def setup_ui(self):
        """Setup card UI"""
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # Header with platform and score
        header_frame = tk.Frame(self, bg='#1F1F1F', height=40)
        header_frame.grid(row=0, column=0, sticky='ew', padx=10, pady=(10, 5))
        header_frame.grid_propagate(False)
        header_frame.grid_columnconfigure(1, weight=1)
        
        # Platform badge
        platform_color = {
            'tiktok': '#FE2C55',
            'youtube': '#FF0000', 
            'instagram': '#E4405F'
        }.get(self.variation.platform, '#8B5CF6')
        
        platform_badge = tk.Label(
            header_frame,
            text=self.variation.platform.upper(),
            bg=platform_color,
            fg='white',
            font=('Arial', 10, 'bold'),
            padx=8,
            pady=2
        )
        platform_badge.grid(row=0, column=0, sticky='w')
        
        # Score display
        overall_score = (self.variation.engagement_score * 0.4 + 
                        self.variation.virality_score * 0.4 +
                        self.variation.hook_strength * 0.2)
        
        score_label = tk.Label(
            header_frame,
            text=f"Score: {overall_score:.2f}",
            bg='#1F1F1F',
            fg='#A1A1AA',
            font=('Arial', 10)
        )
        score_label.grid(row=0, column=2, sticky='e')
        
        # Hook type indicator
        hook_label = tk.Label(
            header_frame,
            text=f"🎯 {self.variation.hook_type.replace('_', ' ').title()}",
            bg='#1F1F1F',
            fg='#8B5CF6',
            font=('Arial', 9)
        )
        hook_label.grid(row=0, column=1, padx=10)
        
        # Caption text (main content)
        self.caption_text = tk.Text(
            self,
            wrap=tk.WORD,
            bg='#1F1F1F',
            fg='white',
            font=('Arial', 14),
            relief='flat',
            height=4,
            padx=15,
            pady=10,
            state=tk.DISABLED,
            cursor='hand2'
        )
        self.caption_text.grid(row=1, column=0, sticky='nsew', padx=10)
        
        # Insert caption text
        self.caption_text.config(state=tk.NORMAL)
        self.caption_text.insert('1.0', self.variation.text)
        self.caption_text.config(state=tk.DISABLED)
        
        # Footer with metrics
        footer_frame = tk.Frame(self, bg='#1F1F1F', height=35)
        footer_frame.grid(row=2, column=0, sticky='ew', padx=10, pady=(5, 10))
        footer_frame.grid_propagate(False)
        footer_frame.grid_columnconfigure(1, weight=1)
        
        # Engagement indicator
        engagement_color = '#22C55E' if self.variation.engagement_score > 0.7 else '#F59E0B' if self.variation.engagement_score > 0.5 else '#EF4444'
        engagement_label = tk.Label(
            footer_frame,
            text=f"📈 {self.variation.engagement_score:.0%}",
            bg='#1F1F1F',
            fg=engagement_color,
            font=('Arial', 9)
        )
        engagement_label.grid(row=0, column=0, sticky='w')
        
        # Virality indicator
        virality_color = '#22C55E' if self.variation.virality_score > 0.7 else '#F59E0B' if self.variation.virality_score > 0.5 else '#EF4444'
        virality_label = tk.Label(
            footer_frame,
            text=f"🚀 {self.variation.virality_score:.0%}",
            bg='#1F1F1F',
            fg=virality_color,
            font=('Arial', 9)
        )
        virality_label.grid(row=0, column=1)
        
        # Character count
        char_label = tk.Label(
            footer_frame,
            text=f"{self.variation.length} chars",
            bg='#1F1F1F',
            fg='#A1A1AA',
            font=('Arial', 9)
        )
        char_label.grid(row=0, column=2, sticky='e')
        
    def setup_gestures(self):
        """Setup swipe gestures for the card"""
        # Add swipe detector to caption text area
        SwipeGestureDetector(self.caption_text, self.handle_swipe)
        
        # Click to select
        self.caption_text.bind('<Button-1>', self.handle_tap)
        
    def handle_swipe(self, direction: str):
        """Handle swipe gesture"""
        if direction == 'right':
            # Swipe right = like/select
            self.select()
            self.on_action('select', self.variation)
        elif direction == 'left':
            # Swipe left = reject/next
            self.on_action('reject', self.variation)
            
    def handle_tap(self, event):
        """Handle tap to select"""
        self.select()
        
    def select(self):
        """Mark card as selected"""
        self.selected = True
        self.config(bg='#8B5CF6', borderwidth=3)
        self.caption_text.config(bg='#7C3AED')
        self.on_select(self.variation)
        
    def deselect(self):
        """Deselect card"""
        self.selected = False
        self.config(bg='#1F1F1F', borderwidth=1)
        self.caption_text.config(bg='#1F1F1F')


class MobilePlatformSelector(tk.Frame):
    """Mobile-optimized platform selector"""
    
    def __init__(self, parent, platforms: List[str], on_change: Callable[[str], None]):
        super().__init__(parent, bg='#0A0A0A')
        
        self.platforms = platforms
        self.on_change = on_change
        self.selected_platform = platforms[0] if platforms else 'tiktok'
        self.buttons = {}
        
        self.setup_ui()
        
    def setup_ui(self):
        """Setup platform selector UI"""
        self.grid_columnconfigure(tuple(range(len(self.platforms))), weight=1)
        
        platform_colors = {
            'tiktok': '#FE2C55',
            'youtube': '#FF0000',
            'instagram': '#E4405F'
        }
        
        for i, platform in enumerate(self.platforms):
            color = platform_colors.get(platform, '#8B5CF6')
            
            btn = tk.Button(
                self,
                text=platform.upper(),
                bg=color if platform == self.selected_platform else '#2A2A2A',
                fg='white',
                font=('Arial', 12, 'bold'),
                relief='flat',
                height=2,
                command=lambda p=platform: self.select_platform(p)
            )
            btn.grid(row=0, column=i, sticky='ew', padx=2, pady=5)
            self.buttons[platform] = btn
            
    def select_platform(self, platform: str):
        """Select platform"""
        self.selected_platform = platform
        
        platform_colors = {
            'tiktok': '#FE2C55',
            'youtube': '#FF0000',
            'instagram': '#E4405F'
        }
        
        # Update button appearances
        for plat, btn in self.buttons.items():
            if plat == platform:
                btn.config(bg=platform_colors.get(plat, '#8B5CF6'))
            else:
                btn.config(bg='#2A2A2A')
                
        self.on_change(platform)


class QuickActionBar(tk.Frame):
    """Quick action bar for mobile interface"""
    
    def __init__(self, parent, actions: Dict[str, Callable]):
        super().__init__(parent, bg='#0A0A0A', height=60)
        self.grid_propagate(False)
        
        self.actions = actions
        self.setup_ui()
        
    def setup_ui(self):
        """Setup action bar UI"""
        # Center the buttons
        button_frame = tk.Frame(self, bg='#0A0A0A')
        button_frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        action_configs = [
            ('🔄', 'refresh', 'Regenerate'),
            ('💾', 'save', 'Save'),
            ('📋', 'copy', 'Copy'),
            ('📊', 'analytics', 'Stats'),
            ('🧪', 'ab_test', 'A/B Test')
        ]
        
        for i, (icon, action, tooltip) in enumerate(action_configs):
            btn = tk.Button(
                button_frame,
                text=icon,
                bg='#8B5CF6',
                fg='white',
                font=('Arial', 16),
                relief='flat',
                width=3,
                height=1,
                command=lambda a=action: self.actions.get(a, lambda: None)()
            )
            btn.grid(row=0, column=i, padx=3)
            
            # Add tooltip (simplified)
            self.create_tooltip(btn, tooltip)
            
    def create_tooltip(self, widget, text):
        """Create simple tooltip"""
        def on_enter(event):
            # Could implement actual tooltip here
            pass
            
        def on_leave(event):
            pass
            
        widget.bind('<Enter>', on_enter)
        widget.bind('<Leave>', on_leave)


class MobileCaptionInterface:
    """Main mobile interface for caption generation"""
    
    def __init__(self, root: Optional[tk.Tk] = None):
        self.root = root if root else tk.Tk()
        self.setup_mobile_window()
        
        # Initialize caption engine
        self.caption_engine = CaptionGenerationIntelligence()
        
        # State
        self.current_variations: Dict[str, List[CaptionVariation]] = {}
        self.selected_variations: List[CaptionVariation] = []
        self.current_platform = 'tiktok'
        self.current_transcript = ""
        
        # UI setup
        self.setup_mobile_ui()
        
    def setup_mobile_window(self):
        """Setup mobile-optimized window"""
        self.root.title("Auriel AI Mobile - Captions")
        
        # Mobile-like dimensions (portrait orientation)
        self.root.geometry("390x844")  # iPhone-like dimensions
        self.root.resizable(True, True)
        self.root.configure(bg='#0A0A0A')
        
        # Configure for mobile layout
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        
    def setup_mobile_ui(self):
        """Setup mobile UI layout"""
        # Main container
        main_container = tk.Frame(self.root, bg='#0A0A0A')
        main_container.grid(row=0, column=0, sticky='nsew')
        main_container.grid_rowconfigure(2, weight=1)  # Give weight to content area
        main_container.grid_columnconfigure(0, weight=1)
        
        # Header with platform selector
        self.platform_selector = MobilePlatformSelector(
            main_container,
            ['tiktok', 'youtube', 'instagram'],
            self.on_platform_change
        )
        self.platform_selector.grid(row=0, column=0, sticky='ew', padx=10, pady=5)
        
        # Quick input area (collapsible)
        self.setup_quick_input(main_container)
        
        # Main content area (scrollable caption cards)
        self.setup_content_area(main_container)
        
        # Bottom action bar
        actions = {
            'refresh': self.refresh_captions,
            'save': self.save_selected,
            'copy': self.copy_selected,
            'analytics': self.show_analytics,
            'ab_test': self.create_ab_test
        }
        
        self.action_bar = QuickActionBar(main_container, actions)
        self.action_bar.grid(row=3, column=0, sticky='ew')
        
        # Status indicator
        self.status_label = tk.Label(
            main_container,
            text="Ready - Tap to add transcript",
            bg='#0A0A0A',
            fg='#A1A1AA',
            font=('Arial', 10)
        )
        self.status_label.grid(row=4, column=0, pady=5)
        
    def setup_quick_input(self, parent):
        """Setup quick input area"""
        input_frame = tk.Frame(parent, bg='#1F1F1F', relief='solid', borderwidth=1)
        input_frame.grid(row=1, column=0, sticky='ew', padx=10, pady=5)
        input_frame.grid_columnconfigure(0, weight=1)
        
        # Collapsible header
        self.input_collapsed = True
        self.input_toggle = tk.Button(
            input_frame,
            text="📝 Add Transcript ▼",
            bg='#1F1F1F',
            fg='white',
            font=('Arial', 12),
            relief='flat',
            command=self.toggle_input_area
        )
        self.input_toggle.grid(row=0, column=0, sticky='ew', pady=5)
        
        # Input area (initially hidden)
        self.input_area = tk.Frame(input_frame, bg='#1F1F1F')
        
        # Transcript input
        self.transcript_entry = tk.Text(
            self.input_area,
            height=4,
            wrap=tk.WORD,
            bg='#2A2A2A',
            fg='white',
            font=('Arial', 12),
            relief='flat',
            padx=10,
            pady=10
        )
        self.transcript_entry.grid(row=0, column=0, sticky='ew', padx=10, pady=5)
        
        # Generate button
        generate_btn = tk.Button(
            self.input_area,
            text="🚀 Generate Captions",
            bg='#8B5CF6',
            fg='white',
            font=('Arial', 12, 'bold'),
            relief='flat',
            height=2,
            command=self.generate_captions
        )
        generate_btn.grid(row=1, column=0, sticky='ew', padx=10, pady=5)
        
        self.input_area.grid_columnconfigure(0, weight=1)
        
    def setup_content_area(self, parent):
        """Setup scrollable content area for caption cards"""
        # Create scrollable frame
        canvas = tk.Canvas(parent, bg='#0A0A0A', highlightthickness=0)
        scrollbar = ttk.Scrollbar(parent, orient='vertical', command=canvas.yview)
        
        self.scrollable_frame = tk.Frame(canvas, bg='#0A0A0A')
        self.scrollable_frame.bind(
            '<Configure>',
            lambda e: canvas.configure(scrollregion=canvas.bbox('all'))
        )
        
        canvas.create_window((0, 0), window=self.scrollable_frame, anchor='nw')
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Grid the canvas and scrollbar
        canvas.grid(row=2, column=0, sticky='nsew', padx=10)
        
        # Configure scrollable frame
        self.scrollable_frame.grid_columnconfigure(0, weight=1)
        
        # Store references
        self.content_canvas = canvas
        self.content_scrollbar = scrollbar
        
        # Bind mouse wheel for mobile-like scrolling
        canvas.bind('<MouseWheel>', self.on_mousewheel)
        
        # Add initial empty state
        self.show_empty_state()
        
    def show_empty_state(self):
        """Show empty state when no captions are generated"""
        empty_frame = tk.Frame(self.scrollable_frame, bg='#0A0A0A')
        empty_frame.grid(row=0, column=0, pady=50)
        
        empty_icon = tk.Label(
            empty_frame,
            text="📝",
            bg='#0A0A0A',
            fg='#A1A1AA',
            font=('Arial', 48)
        )
        empty_icon.pack(pady=10)
        
        empty_text = tk.Label(
            empty_frame,
            text="No captions generated yet\nAdd a transcript to get started",
            bg='#0A0A0A',
            fg='#A1A1AA',
            font=('Arial', 14),
            justify=tk.CENTER
        )
        empty_text.pack()
        
        self.empty_state_frame = empty_frame
        
    def clear_content(self):
        """Clear all content from scrollable area"""
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
            
    def toggle_input_area(self):
        """Toggle input area visibility"""
        if self.input_collapsed:
            self.input_area.grid(row=1, column=0, sticky='ew')
            self.input_toggle.config(text="📝 Add Transcript ▲")
            self.input_collapsed = False
        else:
            self.input_area.grid_remove()
            self.input_toggle.config(text="📝 Add Transcript ▼")
            self.input_collapsed = True
            
    def on_platform_change(self, platform: str):
        """Handle platform change"""
        self.current_platform = platform
        self.update_caption_display()
        self.update_status(f"Switched to {platform.upper()}")
        
    def generate_captions(self):
        """Generate captions from transcript"""
        transcript = self.transcript_entry.get('1.0', tk.END).strip()
        if not transcript:
            self.update_status("Please enter a transcript first")
            return
            
        self.current_transcript = transcript
        self.update_status("Generating captions...")
        
        # Collapse input area
        if not self.input_collapsed:
            self.toggle_input_area()
            
        # Run generation in background
        thread = threading.Thread(target=self._generate_captions_async)
        thread.daemon = True
        thread.start()
        
    def _generate_captions_async(self):
        """Async caption generation"""
        try:
            video_analysis = {
                'transcript': self.current_transcript,
                'key_moments': [],
                'sentiment': {},
                'hooks': {}
            }
            
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            variations = loop.run_until_complete(
                self.caption_engine.generate_captions(
                    video_analysis=video_analysis,
                    target_platforms=[self.current_platform],
                    variations_per_platform=5
                )
            )
            
            loop.close()
            
            # Update UI in main thread
            self.root.after(0, lambda: self._update_caption_display(variations))
            
        except Exception as e:
            logger.error(f"Caption generation failed: {e}")
            self.root.after(0, lambda: self.update_status(f"Generation failed: {str(e)}"))
            
    def _update_caption_display(self, variations: Dict[str, List[CaptionVariation]]):
        """Update caption display with new variations"""
        self.current_variations = variations
        self.update_caption_display()
        
        total_count = sum(len(v) for v in variations.values())
        self.update_status(f"Generated {total_count} captions - Swipe to select!")
        
    def update_caption_display(self):
        """Update the caption display for current platform"""
        self.clear_content()
        
        platform_variations = self.current_variations.get(self.current_platform, [])
        
        if not platform_variations:
            self.show_empty_state()
            return
            
        # Create caption cards
        for i, variation in enumerate(platform_variations):
            card = MobileCaptionCard(
                self.scrollable_frame,
                variation,
                self.on_caption_select,
                self.on_caption_action
            )
            card.grid(row=i, column=0, sticky='ew', pady=5)
            
        # Update scrollregion
        self.root.after_idle(lambda: self.content_canvas.configure(
            scrollregion=self.content_canvas.bbox('all')
        ))
        
    def on_caption_select(self, variation: CaptionVariation):
        """Handle caption selection"""
        # Deselect other cards
        for widget in self.scrollable_frame.winfo_children():
            if isinstance(widget, MobileCaptionCard) and widget.variation != variation:
                widget.deselect()
                
        # Add to selected variations if not already there
        if variation not in self.selected_variations:
            self.selected_variations.append(variation)
            
        self.update_status(f"Selected: {variation.hook_type.replace('_', ' ').title()}")
        
    def on_caption_action(self, action: str, variation: CaptionVariation):
        """Handle caption action (swipe, etc.)"""
        if action == 'select':
            # Auto-copy to clipboard on swipe right
            self.root.clipboard_clear()
            self.root.clipboard_append(variation.text)
            self.update_status("📋 Caption copied to clipboard!")
            
        elif action == 'reject':
            # Remove from display or mark as rejected
            self.update_status("Caption rejected")
            
    def refresh_captions(self):
        """Refresh current captions"""
        if self.current_transcript:
            self.generate_captions()
        else:
            self.update_status("No transcript to refresh")
            
    def save_selected(self):
        """Save selected captions"""
        if not self.selected_variations:
            self.update_status("No captions selected")
            return
            
        # Create simple save data
        save_data = []
        for variation in self.selected_variations:
            save_data.append({
                'text': variation.text,
                'platform': variation.platform,
                'hook_type': variation.hook_type,
                'scores': {
                    'engagement': variation.engagement_score,
                    'virality': variation.virality_score,
                    'hook_strength': variation.hook_strength
                }
            })
            
        # In a real app, this would save to device storage
        self.update_status(f"Saved {len(save_data)} captions")
        
    def copy_selected(self):
        """Copy selected captions to clipboard"""
        if not self.selected_variations:
            self.update_status("No captions selected")
            return
            
        # Combine selected captions
        combined_text = "\n\n".join([v.text for v in self.selected_variations])
        
        self.root.clipboard_clear()
        self.root.clipboard_append(combined_text)
        
        self.update_status(f"📋 Copied {len(self.selected_variations)} captions")
        
    def show_analytics(self):
        """Show analytics popup"""
        if not self.current_variations:
            self.update_status("No data for analytics")
            return
            
        # Create analytics popup
        AnalyticsPopup(self.root, self.current_variations, self.current_platform)
        
    def create_ab_test(self):
        """Create A/B test"""
        platform_variations = self.current_variations.get(self.current_platform, [])
        
        if len(platform_variations) < 3:
            self.update_status("Need 3+ captions for A/B test")
            return
            
        # Create test
        try:
            test_parameters = {'platform': self.current_platform}
            test_result = self.caption_engine.create_ab_test_variations(
                platform_variations, test_parameters
            )
            
            ABTestMobilePopup(self.root, test_result)
            self.update_status("A/B test created!")
            
        except Exception as e:
            self.update_status(f"A/B test failed: {str(e)}")
            
    def on_mousewheel(self, event):
        """Handle mouse wheel scrolling"""
        self.content_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        
    def update_status(self, message: str):
        """Update status message"""
        self.status_label.config(text=message)
        # Auto-clear status after 3 seconds
        self.root.after(3000, lambda: self.status_label.config(text="Ready"))
        
    def run(self):
        """Run the mobile application"""
        self.root.mainloop()


class AnalyticsPopup:
    """Mobile analytics popup"""
    
    def __init__(self, parent, variations_data: Dict[str, List[CaptionVariation]], platform: str):
        self.popup = tk.Toplevel(parent)
        self.popup.title("Caption Analytics")
        self.popup.geometry("350x500")
        self.popup.configure(bg='#0A0A0A')
        
        self.variations_data = variations_data
        self.platform = platform
        
        self.setup_ui()
        
    def setup_ui(self):
        """Setup analytics UI"""
        # Header
        header = tk.Label(
            self.popup,
            text=f"📊 {self.platform.upper()} Analytics",
            bg='#0A0A0A',
            fg='white',
            font=('Arial', 18, 'bold')
        )
        header.pack(pady=20)
        
        # Stats container
        stats_frame = tk.Frame(self.popup, bg='#1F1F1F', relief='solid', borderwidth=1)
        stats_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        variations = self.variations_data.get(self.platform, [])
        if variations:
            # Calculate aggregate stats
            avg_engagement = sum(v.engagement_score for v in variations) / len(variations)
            avg_virality = sum(v.virality_score for v in variations) / len(variations)
            avg_length = sum(v.length for v in variations) / len(variations)
            
            # Best performing variation
            best_variation = max(variations, key=lambda v: v.engagement_score + v.virality_score)
            
            stats = [
                ("Total Captions", len(variations)),
                ("Avg Engagement", f"{avg_engagement:.1%}"),
                ("Avg Virality", f"{avg_virality:.1%}"),
                ("Avg Length", f"{avg_length:.0f} chars"),
                ("Best Hook Type", best_variation.hook_type.replace('_', ' ').title()),
                ("Best Score", f"{best_variation.engagement_score + best_variation.virality_score:.2f}")
            ]
            
            for i, (label, value) in enumerate(stats):
                stat_frame = tk.Frame(stats_frame, bg='#1F1F1F')
                stat_frame.pack(fill='x', padx=20, pady=10)
                
                tk.Label(
                    stat_frame,
                    text=label,
                    bg='#1F1F1F',
                    fg='#A1A1AA',
                    font=('Arial', 12)
                ).pack(side='left')
                
                tk.Label(
                    stat_frame,
                    text=str(value),
                    bg='#1F1F1F',
                    fg='white',
                    font=('Arial', 12, 'bold')
                ).pack(side='right')
                
        # Close button
        close_btn = tk.Button(
            self.popup,
            text="Close",
            bg='#8B5CF6',
            fg='white',
            font=('Arial', 14, 'bold'),
            relief='flat',
            height=2,
            command=self.popup.destroy
        )
        close_btn.pack(fill='x', padx=20, pady=20)


class ABTestMobilePopup:
    """Mobile A/B test popup"""
    
    def __init__(self, parent, test_data: Dict[str, Any]):
        self.popup = tk.Toplevel(parent)
        self.popup.title("A/B Test Created")
        self.popup.geometry("350x400")
        self.popup.configure(bg='#0A0A0A')
        
        self.test_data = test_data
        self.setup_ui()
        
    def setup_ui(self):
        """Setup A/B test UI"""
        # Header
        header = tk.Label(
            self.popup,
            text="🧪 A/B Test Ready",
            bg='#0A0A0A',
            fg='white',
            font=('Arial', 18, 'bold')
        )
        header.pack(pady=20)
        
        # Test ID
        tk.Label(
            self.popup,
            text=f"Test ID: {self.test_data['test_id']}",
            bg='#0A0A0A',
            fg='#A1A1AA',
            font=('Arial', 10)
        ).pack()
        
        # Groups info
        info_frame = tk.Frame(self.popup, bg='#1F1F1F', relief='solid', borderwidth=1)
        info_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        for group_name, variations in self.test_data['test_groups'].items():
            group_frame = tk.Frame(info_frame, bg='#1F1F1F')
            group_frame.pack(fill='x', padx=15, pady=10)
            
            tk.Label(
                group_frame,
                text=f"{group_name.upper()}: {len(variations)} captions",
                bg='#1F1F1F',
                fg='white',
                font=('Arial', 12, 'bold')
            ).pack(anchor='w')
            
        # Action buttons
        btn_frame = tk.Frame(self.popup, bg='#0A0A0A')
        btn_frame.pack(fill='x', padx=20, pady=10)
        
        tk.Button(
            btn_frame,
            text="Start Test",
            bg='#22C55E',
            fg='white',
            font=('Arial', 12, 'bold'),
            relief='flat',
            command=self.start_test
        ).pack(side='left', fill='x', expand=True, padx=(0, 5))
        
        tk.Button(
            btn_frame,
            text="Close",
            bg='#6B7280',
            fg='white',
            font=('Arial', 12),
            relief='flat',
            command=self.popup.destroy
        ).pack(side='right', fill='x', expand=True, padx=(5, 0))
        
    def start_test(self):
        """Start the A/B test"""
        # In real implementation, this would start the test
        tk.messagebox.showinfo("Test Started", "A/B test is now running!")
        self.popup.destroy()


def main():
    """Main entry point for mobile caption interface"""
    try:
        app = MobileCaptionInterface()
        app.run()
    except Exception as e:
        logger.error(f"Failed to start mobile interface: {e}")
        print(f"Error: {e}")


if __name__ == "__main__":
    main()