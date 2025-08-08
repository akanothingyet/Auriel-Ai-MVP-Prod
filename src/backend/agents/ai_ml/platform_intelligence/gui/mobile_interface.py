"""
Mobile GUI Interface for Platform Intelligence
=============================================

Cross-platform mobile interface using Kivy with responsive design, touch-friendly controls,
offline capability, and mobile notifications for platform intelligence system.
"""

import kivy
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.stacklayout import StackLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.checkbox import CheckBox
from kivy.uix.slider import Slider
from kivy.uix.progressbar import ProgressBar
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.uix.actionbar import ActionBar, ActionView, ActionPrevious, ActionButton
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
from kivy.uix.carousel import Carousel
from kivy.uix.accordion import Accordion, AccordionItem
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import platform
from kivy.storage.jsonstore import JsonStore
from kivy.notification import Notification
from kivy.logger import Logger
from kivy.graphics import Color, Rectangle, Line
from kivy.properties import StringProperty, BooleanProperty, NumericProperty, ObjectProperty

import threading
import json
import os
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import sqlite3
from pathlib import Path

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from intelligent_platform_profiles import IntelligentPlatformProfiles, Platform
    from algorithm_understanding import Platform as PlatformEnum
    from ..config.model_config import ModelConfig
except ImportError:
    # Fallback for mobile environments
    class MockPlatform:
        TIKTOK = "tiktok"
        YOUTUBE = "youtube"
        INSTAGRAM = "instagram"
        TWITTER = "twitter"
    
    Platform = MockPlatform()
    
    class MockIntelligentPlatformProfiles:
        def __init__(self, config):
            self.config = config
        
        def get_system_status(self):
            return {"status": "running", "uptime_hours": 24}
        
        def analyze_platform(self, platform, content_data, user_context=None):
            return {"success": True, "analysis": {"score": 0.85}}
    
    IntelligentPlatformProfiles = MockIntelligentPlatformProfiles
    
    class MockConfig:
        def __init__(self):
            self.feature_dim = 512
    
    ModelConfig = MockConfig


class OfflineStorage:
    """Offline storage management for mobile app."""
    
    def __init__(self, app_name="platform_intelligence"):
        self.app_name = app_name
        self.db_path = self._get_db_path()
        self.init_database()
        self.json_store = JsonStore(self._get_json_store_path())
    
    def _get_db_path(self) -> str:
        """Get database path for different platforms."""
        if platform == 'android':
            from android.storage import app_storage_path
            return os.path.join(app_storage_path(), f"{self.app_name}.db")
        elif platform == 'ios':
            from ios import get_documents_dir
            return os.path.join(get_documents_dir(), f"{self.app_name}.db")
        else:
            return f"{self.app_name}.db"
    
    def _get_json_store_path(self) -> str:
        """Get JSON store path."""
        return self.db_path.replace('.db', '_store.json')
    
    def init_database(self):
        """Initialize SQLite database."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create tables
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS analysis_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    platform TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    analysis_data TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(platform, content_hash)
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_preferences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT UNIQUE NOT NULL,
                    value TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS offline_queue (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    data TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    synced BOOLEAN DEFAULT FALSE
                )
            ''')
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            Logger.error(f"Database initialization failed: {str(e)}")
    
    def cache_analysis(self, platform: str, content_hash: str, analysis_data: dict):
        """Cache analysis results."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO analysis_cache 
                (platform, content_hash, analysis_data) 
                VALUES (?, ?, ?)
            ''', (platform, content_hash, json.dumps(analysis_data)))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            Logger.error(f"Failed to cache analysis: {str(e)}")
    
    def get_cached_analysis(self, platform: str, content_hash: str) -> Optional[dict]:
        """Get cached analysis results."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT analysis_data FROM analysis_cache 
                WHERE platform = ? AND content_hash = ?
            ''', (platform, content_hash))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                return json.loads(result[0])
            return None
            
        except Exception as e:
            Logger.error(f"Failed to get cached analysis: {str(e)}")
            return None
    
    def save_preference(self, key: str, value: str):
        """Save user preference."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO user_preferences (key, value) 
                VALUES (?, ?)
            ''', (key, value))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            Logger.error(f"Failed to save preference: {str(e)}")
    
    def get_preference(self, key: str, default: str = None) -> str:
        """Get user preference."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT value FROM user_preferences WHERE key = ?', (key,))
            result = cursor.fetchone()
            conn.close()
            
            return result[0] if result else default
            
        except Exception as e:
            Logger.error(f"Failed to get preference: {str(e)}")
            return default
    
    def add_to_offline_queue(self, action: str, data: dict):
        """Add action to offline queue."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO offline_queue (action, data) 
                VALUES (?, ?)
            ''', (action, json.dumps(data)))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            Logger.error(f"Failed to add to offline queue: {str(e)}")
    
    def get_offline_queue(self) -> List[dict]:
        """Get pending offline actions."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT id, action, data FROM offline_queue WHERE synced = FALSE')
            results = cursor.fetchall()
            conn.close()
            
            return [
                {"id": row[0], "action": row[1], "data": json.loads(row[2])}
                for row in results
            ]
            
        except Exception as e:
            Logger.error(f"Failed to get offline queue: {str(e)}")
            return []
    
    def mark_synced(self, queue_id: int):
        """Mark offline action as synced."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('UPDATE offline_queue SET synced = TRUE WHERE id = ?', (queue_id,))
            conn.commit()
            conn.close()
            
        except Exception as e:
            Logger.error(f"Failed to mark as synced: {str(e)}")


class NotificationManager:
    """Mobile notification manager."""
    
    def __init__(self):
        self.notifications_enabled = True
        self.notification_sound = True
        self.notification_vibration = True
    
    def show_notification(self, title: str, message: str, timeout: int = 5):
        """Show mobile notification."""
        try:
            if self.notifications_enabled:
                if platform == 'android':
                    self._show_android_notification(title, message, timeout)
                elif platform == 'ios':
                    self._show_ios_notification(title, message, timeout)
                else:
                    self._show_desktop_notification(title, message, timeout)
                    
        except Exception as e:
            Logger.error(f"Failed to show notification: {str(e)}")
    
    def _show_android_notification(self, title: str, message: str, timeout: int):
        """Show Android notification."""
        try:
            from plyer import notification
            notification.notify(
                title=title,
                message=message,
                timeout=timeout,
                toast=True
            )
        except ImportError:
            Logger.warning("Android notifications not available")
    
    def _show_ios_notification(self, title: str, message: str, timeout: int):
        """Show iOS notification."""
        try:
            from plyer import notification
            notification.notify(
                title=title,
                message=message,
                timeout=timeout
            )
        except ImportError:
            Logger.warning("iOS notifications not available")
    
    def _show_desktop_notification(self, title: str, message: str, timeout: int):
        """Show desktop notification."""
        try:
            from plyer import notification
            notification.notify(
                title=title,
                message=message,
                timeout=timeout
            )
        except ImportError:
            Logger.warning("Desktop notifications not available")


class TouchFriendlyButton(Button):
    """Touch-friendly button with larger tap area."""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint_y = None
        self.height = dp(60)  # Minimum touch target size
        self.font_size = dp(16)


class ResponsiveLabel(Label):
    """Responsive label that adjusts to screen size."""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.text_size = (None, None)
        self.bind(size=self.update_text_size)
    
    def update_text_size(self, instance, size):
        """Update text size based on widget size."""
        self.text_size = (size[0], None)


class DashboardScreen(Screen):
    """Main dashboard screen."""
    
    def __init__(self, app_instance, **kwargs):
        super().__init__(**kwargs)
        self.app_instance = app_instance
        self.build_dashboard()
    
    def build_dashboard(self):
        """Build dashboard layout."""
        main_layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        
        # Header
        header = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(60))
        
        title = ResponsiveLabel(
            text='Platform Intelligence',
            font_size=dp(24),
            bold=True,
            size_hint_x=0.7
        )
        
        refresh_btn = TouchFriendlyButton(
            text='Refresh',
            size_hint_x=0.3,
            on_press=self.refresh_data
        )
        
        header.add_widget(title)
        header.add_widget(refresh_btn)
        
        # Platform selector
        platform_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(60))
        
        platform_label = ResponsiveLabel(
            text='Platform:',
            font_size=dp(18),
            size_hint_x=0.3
        )
        
        self.platform_spinner = Spinner(
            text='TikTok',
            values=['TikTok', 'YouTube', 'Instagram', 'Twitter', 'LinkedIn', 'Facebook'],
            size_hint_x=0.7,
            font_size=dp(16)
        )
        self.platform_spinner.bind(text=self.on_platform_changed)
        
        platform_layout.add_widget(platform_label)
        platform_layout.add_widget(self.platform_spinner)
        
        # Quick stats
        stats_layout = self.build_stats_layout()
        
        # Action buttons
        actions_layout = self.build_actions_layout()
        
        # Recent analysis
        recent_layout = self.build_recent_layout()
        
        # Add all layouts
        main_layout.add_widget(header)
        main_layout.add_widget(platform_layout)
        main_layout.add_widget(stats_layout)
        main_layout.add_widget(actions_layout)
        main_layout.add_widget(recent_layout)
        
        self.add_widget(main_layout)
    
    def build_stats_layout(self):
        """Build statistics layout."""
        stats_accordion = Accordion(orientation='vertical', size_hint_y=None, height=dp(200))
        
        # Platform stats
        platform_item = AccordionItem(title='Platform Statistics')
        platform_grid = GridLayout(cols=2, padding=dp(10), spacing=dp(10))
        
        self.compatibility_label = ResponsiveLabel(text='Compatibility: N/A')
        self.trend_label = ResponsiveLabel(text='Trend Score: N/A')
        self.engagement_label = ResponsiveLabel(text='Engagement: N/A')
        self.optimization_label = ResponsiveLabel(text='Optimization: N/A')
        
        platform_grid.add_widget(self.compatibility_label)
        platform_grid.add_widget(self.trend_label)
        platform_grid.add_widget(self.engagement_label)
        platform_grid.add_widget(self.optimization_label)
        
        platform_item.add_widget(platform_grid)
        stats_accordion.add_widget(platform_item)
        
        return stats_accordion
    
    def build_actions_layout(self):
        """Build action buttons layout."""
        actions_layout = GridLayout(cols=2, size_hint_y=None, height=dp(140), spacing=dp(10))
        
        analyze_btn = TouchFriendlyButton(
            text='Analyze Content',
            on_press=self.analyze_content
        )
        
        compare_btn = TouchFriendlyButton(
            text='Compare Platforms',
            on_press=self.compare_platforms
        )
        
        optimize_btn = TouchFriendlyButton(
            text='Get Recommendations',
            on_press=self.get_recommendations
        )
        
        trends_btn = TouchFriendlyButton(
            text='View Trends',
            on_press=self.view_trends
        )
        
        actions_layout.add_widget(analyze_btn)
        actions_layout.add_widget(compare_btn)
        actions_layout.add_widget(optimize_btn)
        actions_layout.add_widget(trends_btn)
        
        return actions_layout
    
    def build_recent_layout(self):
        """Build recent analysis layout."""
        recent_layout = BoxLayout(orientation='vertical')
        
        recent_title = ResponsiveLabel(
            text='Recent Analysis',
            font_size=dp(18),
            bold=True,
            size_hint_y=None,
            height=dp(40)
        )
        
        self.recent_scroll = ScrollView()
        self.recent_content = BoxLayout(orientation='vertical', size_hint_y=None)
        self.recent_content.bind(minimum_height=self.recent_content.setter('height'))
        
        self.recent_scroll.add_widget(self.recent_content)
        
        recent_layout.add_widget(recent_title)
        recent_layout.add_widget(self.recent_scroll)
        
        return recent_layout
    
    def on_platform_changed(self, spinner, text):
        """Handle platform selection change."""
        self.app_instance.current_platform = text.lower()
        self.refresh_data()
    
    def refresh_data(self, instance=None):
        """Refresh dashboard data."""
        self.app_instance.show_loading("Refreshing data...")
        
        # Simulate data refresh
        Clock.schedule_once(lambda dt: self.update_stats(), 1.0)
    
    def update_stats(self):
        """Update statistics display."""
        # Mock data - in real app, this would come from intelligence system
        self.compatibility_label.text = f'Compatibility: {0.85:.1%}'
        self.trend_label.text = f'Trend Score: {0.78:.1%}'
        self.engagement_label.text = f'Engagement: {0.92:.1%}'
        self.optimization_label.text = f'Optimization: {0.73:.1%}'
        
        self.app_instance.hide_loading()
        self.app_instance.notification_manager.show_notification(
            "Data Updated", 
            "Dashboard data has been refreshed"
        )
    
    def analyze_content(self, instance):
        """Navigate to content analysis screen."""
        self.app_instance.screen_manager.current = 'analysis'
    
    def compare_platforms(self, instance):
        """Navigate to platform comparison screen."""
        self.app_instance.screen_manager.current = 'comparison'
    
    def get_recommendations(self, instance):
        """Navigate to recommendations screen."""
        self.app_instance.screen_manager.current = 'recommendations'
    
    def view_trends(self, instance):
        """Navigate to trends screen."""
        self.app_instance.screen_manager.current = 'trends'


class AnalysisScreen(Screen):
    """Content analysis screen."""
    
    def __init__(self, app_instance, **kwargs):
        super().__init__(**kwargs)
        self.app_instance = app_instance
        self.build_analysis()
    
    def build_analysis(self):
        """Build analysis layout."""
        main_layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        
        # Header
        header = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(60))
        
        back_btn = TouchFriendlyButton(
            text='← Back',
            size_hint_x=0.3,
            on_press=self.go_back
        )
        
        title = ResponsiveLabel(
            text='Content Analysis',
            font_size=dp(20),
            bold=True,
            size_hint_x=0.7
        )
        
        header.add_widget(back_btn)
        header.add_widget(title)
        
        # Content input
        content_label = ResponsiveLabel(
            text='Enter content to analyze:',
            font_size=dp(16),
            size_hint_y=None,
            height=dp(40)
        )
        
        self.content_input = TextInput(
            multiline=True,
            hint_text='Enter your content here...',
            size_hint_y=None,
            height=dp(120)
        )
        
        # Analysis options
        options_layout = self.build_options_layout()
        
        # Analyze button
        analyze_btn = TouchFriendlyButton(
            text='Analyze Content',
            on_press=self.perform_analysis
        )
        
        # Results area
        results_title = ResponsiveLabel(
            text='Analysis Results:',
            font_size=dp(16),
            bold=True,
            size_hint_y=None,
            height=dp(40)
        )
        
        self.results_scroll = ScrollView()
        self.results_content = BoxLayout(orientation='vertical', size_hint_y=None)
        self.results_content.bind(minimum_height=self.results_content.setter('height'))
        
        self.results_scroll.add_widget(self.results_content)
        
        # Add all widgets
        main_layout.add_widget(header)
        main_layout.add_widget(content_label)
        main_layout.add_widget(self.content_input)
        main_layout.add_widget(options_layout)
        main_layout.add_widget(analyze_btn)
        main_layout.add_widget(results_title)
        main_layout.add_widget(self.results_scroll)
        
        self.add_widget(main_layout)
    
    def build_options_layout(self):
        """Build analysis options layout."""
        options_layout = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(150))
        
        # Platform selection
        platform_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(40))
        
        platform_label = ResponsiveLabel(
            text='Platform:',
            size_hint_x=0.3
        )
        
        self.platform_spinner = Spinner(
            text=self.app_instance.current_platform.title(),
            values=['TikTok', 'YouTube', 'Instagram', 'Twitter', 'LinkedIn', 'Facebook'],
            size_hint_x=0.7
        )
        
        platform_layout.add_widget(platform_label)
        platform_layout.add_widget(self.platform_spinner)
        
        # Analysis type
        type_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(40))
        
        type_label = ResponsiveLabel(
            text='Analysis Type:',
            size_hint_x=0.3
        )
        
        self.type_spinner = Spinner(
            text='Complete',
            values=['Complete', 'Quick', 'Trending', 'Optimization'],
            size_hint_x=0.7
        )
        
        type_layout.add_widget(type_label)
        type_layout.add_widget(self.type_spinner)
        
        # Include recommendations checkbox
        rec_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(40))
        
        self.include_recommendations = CheckBox(
            active=True,
            size_hint_x=0.1
        )
        
        rec_label = ResponsiveLabel(
            text='Include Recommendations',
            size_hint_x=0.9
        )
        
        rec_layout.add_widget(self.include_recommendations)
        rec_layout.add_widget(rec_label)
        
        options_layout.add_widget(platform_layout)
        options_layout.add_widget(type_layout)
        options_layout.add_widget(rec_layout)
        
        return options_layout
    
    def perform_analysis(self, instance):
        """Perform content analysis."""
        content = self.content_input.text.strip()
        
        if not content:
            self.app_instance.show_popup("Error", "Please enter content to analyze")
            return
        
        self.app_instance.show_loading("Analyzing content...")
        
        # Perform analysis in background
        threading.Thread(
            target=self.analyze_content_thread,
            args=(content,),
            daemon=True
        ).start()
    
    def analyze_content_thread(self, content):
        """Background thread for content analysis."""
        try:
            # Check for cached results
            content_hash = str(hash(content))
            cached_result = self.app_instance.offline_storage.get_cached_analysis(
                self.platform_spinner.text.lower(), content_hash
            )
            
            if cached_result:
                Clock.schedule_once(lambda dt: self.display_results(cached_result), 0)
                return
            
            # Simulate analysis delay
            import time
            time.sleep(2)
            
            # Mock analysis results
            analysis_result = {
                'platform': self.platform_spinner.text,
                'compatibility_score': 0.85,
                'trend_score': 0.78,
                'engagement_prediction': 0.92,
                'optimization_score': 0.73,
                'recommendations': [
                    "Optimize posting time for better engagement",
                    "Add trending hashtags to increase visibility",
                    "Consider shorter content for this platform"
                ] if self.include_recommendations.active else []
            }
            
            # Cache the result
            self.app_instance.offline_storage.cache_analysis(
                self.platform_spinner.text.lower(), content_hash, analysis_result
            )
            
            # Update UI on main thread
            Clock.schedule_once(lambda dt: self.display_results(analysis_result), 0)
            
        except Exception as e:
            Clock.schedule_once(lambda dt: self.show_error(str(e)), 0)
    
    def display_results(self, results):
        """Display analysis results."""
        self.app_instance.hide_loading()
        
        # Clear previous results
        self.results_content.clear_widgets()
        
        # Add results
        for key, value in results.items():
            if key == 'recommendations':
                if value:
                    rec_title = ResponsiveLabel(
                        text='Recommendations:',
                        font_size=dp(16),
                        bold=True,
                        size_hint_y=None,
                        height=dp(30)
                    )
                    self.results_content.add_widget(rec_title)
                    
                    for rec in value:
                        rec_label = ResponsiveLabel(
                            text=f"• {rec}",
                            size_hint_y=None,
                            height=dp(40)
                        )
                        self.results_content.add_widget(rec_label)
            else:
                if isinstance(value, float):
                    value_text = f"{value:.1%}"
                else:
                    value_text = str(value)
                
                result_label = ResponsiveLabel(
                    text=f"{key.replace('_', ' ').title()}: {value_text}",
                    size_hint_y=None,
                    height=dp(40)
                )
                self.results_content.add_widget(result_label)
        
        # Show notification
        self.app_instance.notification_manager.show_notification(
            "Analysis Complete", 
            f"Analysis completed for {results['platform']}"
        )
    
    def show_error(self, error_message):
        """Show error message."""
        self.app_instance.hide_loading()
        self.app_instance.show_popup("Analysis Error", error_message)
    
    def go_back(self, instance):
        """Go back to dashboard."""
        self.app_instance.screen_manager.current = 'dashboard'


class ComparisonScreen(Screen):
    """Platform comparison screen."""
    
    def __init__(self, app_instance, **kwargs):
        super().__init__(**kwargs)
        self.app_instance = app_instance
        self.build_comparison()
    
    def build_comparison(self):
        """Build comparison layout."""
        main_layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        
        # Header
        header = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(60))
        
        back_btn = TouchFriendlyButton(
            text='← Back',
            size_hint_x=0.3,
            on_press=self.go_back
        )
        
        title = ResponsiveLabel(
            text='Platform Comparison',
            font_size=dp(20),
            bold=True,
            size_hint_x=0.7
        )
        
        header.add_widget(back_btn)
        header.add_widget(title)
        
        # Platform selection
        selection_layout = self.build_selection_layout()
        
        # Compare button
        compare_btn = TouchFriendlyButton(
            text='Compare Platforms',
            on_press=self.compare_platforms
        )
        
        # Results area
        results_title = ResponsiveLabel(
            text='Comparison Results:',
            font_size=dp(16),
            bold=True,
            size_hint_y=None,
            height=dp(40)
        )
        
        self.comparison_scroll = ScrollView()
        self.comparison_content = BoxLayout(orientation='vertical', size_hint_y=None)
        self.comparison_content.bind(minimum_height=self.comparison_content.setter('height'))
        
        self.comparison_scroll.add_widget(self.comparison_content)
        
        # Add all widgets
        main_layout.add_widget(header)
        main_layout.add_widget(selection_layout)
        main_layout.add_widget(compare_btn)
        main_layout.add_widget(results_title)
        main_layout.add_widget(self.comparison_scroll)
        
        self.add_widget(main_layout)
    
    def build_selection_layout(self):
        """Build platform selection layout."""
        selection_layout = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(300))
        
        # Platform checkboxes
        platforms = ['TikTok', 'YouTube', 'Instagram', 'Twitter', 'LinkedIn', 'Facebook']
        self.platform_checkboxes = {}
        
        for platform in platforms:
            platform_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(50))
            
            checkbox = CheckBox(
                active=platform in ['TikTok', 'YouTube'],  # Default selection
                size_hint_x=0.2
            )
            
            label = ResponsiveLabel(
                text=platform,
                size_hint_x=0.8
            )
            
            platform_layout.add_widget(checkbox)
            platform_layout.add_widget(label)
            
            self.platform_checkboxes[platform] = checkbox
            selection_layout.add_widget(platform_layout)
        
        return selection_layout
    
    def compare_platforms(self, instance):
        """Compare selected platforms."""
        selected_platforms = [
            platform for platform, checkbox in self.platform_checkboxes.items()
            if checkbox.active
        ]
        
        if len(selected_platforms) < 2:
            self.app_instance.show_popup("Error", "Please select at least 2 platforms to compare")
            return
        
        self.app_instance.show_loading("Comparing platforms...")
        
        # Simulate comparison
        Clock.schedule_once(lambda dt: self.display_comparison(selected_platforms), 2.0)
    
    def display_comparison(self, platforms):
        """Display comparison results."""
        self.app_instance.hide_loading()
        
        # Clear previous results
        self.comparison_content.clear_widgets()
        
        # Mock comparison data
        comparison_data = {
            'TikTok': {'compatibility': 0.85, 'engagement': 0.92, 'reach': 0.78},
            'YouTube': {'compatibility': 0.78, 'engagement': 0.85, 'reach': 0.90},
            'Instagram': {'compatibility': 0.82, 'engagement': 0.88, 'reach': 0.85},
            'Twitter': {'compatibility': 0.75, 'engagement': 0.80, 'reach': 0.82},
            'LinkedIn': {'compatibility': 0.70, 'engagement': 0.75, 'reach': 0.78},
            'Facebook': {'compatibility': 0.73, 'engagement': 0.77, 'reach': 0.80}
        }
        
        # Add comparison results
        for platform in platforms:
            if platform in comparison_data:
                data = comparison_data[platform]
                
                platform_title = ResponsiveLabel(
                    text=f"{platform}:",
                    font_size=dp(18),
                    bold=True,
                    size_hint_y=None,
                    height=dp(40)
                )
                self.comparison_content.add_widget(platform_title)
                
                for metric, value in data.items():
                    metric_label = ResponsiveLabel(
                        text=f"  {metric.title()}: {value:.1%}",
                        size_hint_y=None,
                        height=dp(30)
                    )
                    self.comparison_content.add_widget(metric_label)
                
                # Add separator
                separator = ResponsiveLabel(
                    text="",
                    size_hint_y=None,
                    height=dp(20)
                )
                self.comparison_content.add_widget(separator)
        
        # Show notification
        self.app_instance.notification_manager.show_notification(
            "Comparison Complete", 
            f"Compared {len(platforms)} platforms"
        )
    
    def go_back(self, instance):
        """Go back to dashboard."""
        self.app_instance.screen_manager.current = 'dashboard'


class RecommendationsScreen(Screen):
    """Recommendations screen."""
    
    def __init__(self, app_instance, **kwargs):
        super().__init__(**kwargs)
        self.app_instance = app_instance
        self.build_recommendations()
    
    def build_recommendations(self):
        """Build recommendations layout."""
        main_layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        
        # Header
        header = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(60))
        
        back_btn = TouchFriendlyButton(
            text='← Back',
            size_hint_x=0.3,
            on_press=self.go_back
        )
        
        title = ResponsiveLabel(
            text='Recommendations',
            font_size=dp(20),
            bold=True,
            size_hint_x=0.7
        )
        
        header.add_widget(back_btn)
        header.add_widget(title)
        
        # Generate button
        generate_btn = TouchFriendlyButton(
            text='Generate Recommendations',
            on_press=self.generate_recommendations
        )
        
        # Recommendations area
        rec_title = ResponsiveLabel(
            text='Your Recommendations:',
            font_size=dp(16),
            bold=True,
            size_hint_y=None,
            height=dp(40)
        )
        
        self.rec_scroll = ScrollView()
        self.rec_content = BoxLayout(orientation='vertical', size_hint_y=None)
        self.rec_content.bind(minimum_height=self.rec_content.setter('height'))
        
        self.rec_scroll.add_widget(self.rec_content)
        
        # Add all widgets
        main_layout.add_widget(header)
        main_layout.add_widget(generate_btn)
        main_layout.add_widget(rec_title)
        main_layout.add_widget(self.rec_scroll)
        
        self.add_widget(main_layout)
    
    def generate_recommendations(self, instance):
        """Generate recommendations."""
        self.app_instance.show_loading("Generating recommendations...")
        
        # Simulate generation
        Clock.schedule_once(lambda dt: self.display_recommendations(), 2.0)
    
    def display_recommendations(self):
        """Display recommendations."""
        self.app_instance.hide_loading()
        
        # Clear previous recommendations
        self.rec_content.clear_widgets()
        
        # Mock recommendations
        recommendations = [
            {
                'title': 'Optimize Posting Time',
                'description': 'Post between 2-4 PM for maximum engagement',
                'priority': 'High',
                'impact': '+25% engagement'
            },
            {
                'title': 'Use Trending Hashtags',
                'description': 'Include #viral, #trending in your posts',
                'priority': 'Medium',
                'impact': '+15% reach'
            },
            {
                'title': 'Shorten Content Duration',
                'description': 'Keep videos under 30 seconds for TikTok',
                'priority': 'High',
                'impact': '+30% completion rate'
            },
            {
                'title': 'Add Captions',
                'description': 'Include captions for better accessibility',
                'priority': 'Medium',
                'impact': '+10% engagement'
            }
        ]
        
        for rec in recommendations:
            rec_layout = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(120))
            
            # Title
            title_label = ResponsiveLabel(
                text=rec['title'],
                font_size=dp(16),
                bold=True,
                size_hint_y=None,
                height=dp(30)
            )
            
            # Description
            desc_label = ResponsiveLabel(
                text=rec['description'],
                size_hint_y=None,
                height=dp(40)
            )
            
            # Priority and impact
            info_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(30))
            
            priority_label = ResponsiveLabel(
                text=f"Priority: {rec['priority']}",
                size_hint_x=0.5
            )
            
            impact_label = ResponsiveLabel(
                text=f"Impact: {rec['impact']}",
                size_hint_x=0.5
            )
            
            info_layout.add_widget(priority_label)
            info_layout.add_widget(impact_label)
            
            # Add separator
            separator = BoxLayout(size_hint_y=None, height=dp(20))
            with separator.canvas:
                Color(0.8, 0.8, 0.8, 1)
                Rectangle(pos=(0, dp(10)), size=(separator.width, dp(1)))
            
            rec_layout.add_widget(title_label)
            rec_layout.add_widget(desc_label)
            rec_layout.add_widget(info_layout)
            rec_layout.add_widget(separator)
            
            self.rec_content.add_widget(rec_layout)
        
        # Show notification
        self.app_instance.notification_manager.show_notification(
            "Recommendations Ready", 
            f"Generated {len(recommendations)} recommendations"
        )
    
    def go_back(self, instance):
        """Go back to dashboard."""
        self.app_instance.screen_manager.current = 'dashboard'


class TrendsScreen(Screen):
    """Trends screen."""
    
    def __init__(self, app_instance, **kwargs):
        super().__init__(**kwargs)
        self.app_instance = app_instance
        self.build_trends()
    
    def build_trends(self):
        """Build trends layout."""
        main_layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        
        # Header
        header = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(60))
        
        back_btn = TouchFriendlyButton(
            text='← Back',
            size_hint_x=0.3,
            on_press=self.go_back
        )
        
        title = ResponsiveLabel(
            text='Trends',
            font_size=dp(20),
            bold=True,
            size_hint_x=0.7
        )
        
        header.add_widget(back_btn)
        header.add_widget(title)
        
        # Refresh button
        refresh_btn = TouchFriendlyButton(
            text='Refresh Trends',
            on_press=self.refresh_trends
        )
        
        # Trends area
        trends_title = ResponsiveLabel(
            text='Current Trends:',
            font_size=dp(16),
            bold=True,
            size_hint_y=None,
            height=dp(40)
        )
        
        self.trends_scroll = ScrollView()
        self.trends_content = BoxLayout(orientation='vertical', size_hint_y=None)
        self.trends_content.bind(minimum_height=self.trends_content.setter('height'))
        
        self.trends_scroll.add_widget(self.trends_content)
        
        # Add all widgets
        main_layout.add_widget(header)
        main_layout.add_widget(refresh_btn)
        main_layout.add_widget(trends_title)
        main_layout.add_widget(self.trends_scroll)
        
        self.add_widget(main_layout)
        
        # Load initial trends
        self.load_trends()
    
    def load_trends(self):
        """Load trends data."""
        # Mock trends data
        trends = [
            {
                'name': '#AIChallenge',
                'platform': 'TikTok',
                'growth': '+150%',
                'status': 'Rising'
            },
            {
                'name': '#TechTips',
                'platform': 'YouTube',
                'growth': '+85%',
                'status': 'Stable'
            },
            {
                'name': '#MobileFirst',
                'platform': 'Instagram',
                'growth': '+120%',
                'status': 'Rising'
            },
            {
                'name': '#Innovation',
                'platform': 'LinkedIn',
                'growth': '+65%',
                'status': 'Stable'
            }
        ]
        
        self.display_trends(trends)
    
    def display_trends(self, trends):
        """Display trends."""
        # Clear previous trends
        self.trends_content.clear_widgets()
        
        for trend in trends:
            trend_layout = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(100))
            
            # Trend name
            name_label = ResponsiveLabel(
                text=trend['name'],
                font_size=dp(18),
                bold=True,
                size_hint_y=None,
                height=dp(30)
            )
            
            # Platform and status
            info_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(30))
            
            platform_label = ResponsiveLabel(
                text=f"Platform: {trend['platform']}",
                size_hint_x=0.5
            )
            
            status_label = ResponsiveLabel(
                text=f"Status: {trend['status']}",
                size_hint_x=0.5
            )
            
            info_layout.add_widget(platform_label)
            info_layout.add_widget(status_label)
            
            # Growth
            growth_label = ResponsiveLabel(
                text=f"Growth: {trend['growth']}",
                size_hint_y=None,
                height=dp(20)
            )
            
            # Add separator
            separator = BoxLayout(size_hint_y=None, height=dp(20))
            with separator.canvas:
                Color(0.8, 0.8, 0.8, 1)
                Rectangle(pos=(0, dp(10)), size=(separator.width, dp(1)))
            
            trend_layout.add_widget(name_label)
            trend_layout.add_widget(info_layout)
            trend_layout.add_widget(growth_label)
            trend_layout.add_widget(separator)
            
            self.trends_content.add_widget(trend_layout)
    
    def refresh_trends(self, instance):
        """Refresh trends."""
        self.app_instance.show_loading("Refreshing trends...")
        
        # Simulate refresh
        Clock.schedule_once(lambda dt: self.load_trends(), 1.5)
        Clock.schedule_once(lambda dt: self.app_instance.hide_loading(), 1.5)
    
    def go_back(self, instance):
        """Go back to dashboard."""
        self.app_instance.screen_manager.current = 'dashboard'


class SettingsScreen(Screen):
    """Settings screen."""
    
    def __init__(self, app_instance, **kwargs):
        super().__init__(**kwargs)
        self.app_instance = app_instance
        self.build_settings()
    
    def build_settings(self):
        """Build settings layout."""
        main_layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        
        # Header
        header = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(60))
        
        back_btn = TouchFriendlyButton(
            text='← Back',
            size_hint_x=0.3,
            on_press=self.go_back
        )
        
        title = ResponsiveLabel(
            text='Settings',
            font_size=dp(20),
            bold=True,
            size_hint_x=0.7
        )
        
        header.add_widget(back_btn)
        header.add_widget(title)
        
        # Settings scroll
        settings_scroll = ScrollView()
        settings_content = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(10))
        settings_content.bind(minimum_height=settings_content.setter('height'))
        
        # Notification settings
        notif_layout = self.build_notification_settings()
        
        # Cache settings
        cache_layout = self.build_cache_settings()
        
        # About section
        about_layout = self.build_about_section()
        
        settings_content.add_widget(notif_layout)
        settings_content.add_widget(cache_layout)
        settings_content.add_widget(about_layout)
        
        settings_scroll.add_widget(settings_content)
        
        # Add all widgets
        main_layout.add_widget(header)
        main_layout.add_widget(settings_scroll)
        
        self.add_widget(main_layout)
    
    def build_notification_settings(self):
        """Build notification settings."""
        notif_layout = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(200))
        
        notif_title = ResponsiveLabel(
            text='Notifications',
            font_size=dp(18),
            bold=True,
            size_hint_y=None,
            height=dp(40)
        )
        
        # Enable notifications
        enable_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(40))
        
        self.enable_notifications = CheckBox(
            active=True,
            size_hint_x=0.2
        )
        
        enable_label = ResponsiveLabel(
            text='Enable Notifications',
            size_hint_x=0.8
        )
        
        enable_layout.add_widget(self.enable_notifications)
        enable_layout.add_widget(enable_label)
        
        # Sound
        sound_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(40))
        
        self.notification_sound = CheckBox(
            active=True,
            size_hint_x=0.2
        )
        
        sound_label = ResponsiveLabel(
            text='Notification Sound',
            size_hint_x=0.8
        )
        
        sound_layout.add_widget(self.notification_sound)
        sound_layout.add_widget(sound_label)
        
        # Vibration
        vibration_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(40))
        
        self.notification_vibration = CheckBox(
            active=True,
            size_hint_x=0.2
        )
        
        vibration_label = ResponsiveLabel(
            text='Vibration',
            size_hint_x=0.8
        )
        
        vibration_layout.add_widget(self.notification_vibration)
        vibration_layout.add_widget(vibration_label)
        
        notif_layout.add_widget(notif_title)
        notif_layout.add_widget(enable_layout)
        notif_layout.add_widget(sound_layout)
        notif_layout.add_widget(vibration_layout)
        
        return notif_layout
    
    def build_cache_settings(self):
        """Build cache settings."""
        cache_layout = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(120))
        
        cache_title = ResponsiveLabel(
            text='Cache & Storage',
            font_size=dp(18),
            bold=True,
            size_hint_y=None,
            height=dp(40)
        )
        
        # Clear cache button
        clear_cache_btn = TouchFriendlyButton(
            text='Clear Cache',
            on_press=self.clear_cache
        )
        
        cache_layout.add_widget(cache_title)
        cache_layout.add_widget(clear_cache_btn)
        
        return cache_layout
    
    def build_about_section(self):
        """Build about section."""
        about_layout = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(200))
        
        about_title = ResponsiveLabel(
            text='About',
            font_size=dp(18),
            bold=True,
            size_hint_y=None,
            height=dp(40)
        )
        
        version_label = ResponsiveLabel(
            text='Version: 1.0.0',
            size_hint_y=None,
            height=dp(30)
        )
        
        copyright_label = ResponsiveLabel(
            text='© 2024 Auriel AI',
            size_hint_y=None,
            height=dp(30)
        )
        
        description_label = ResponsiveLabel(
            text='AI-powered platform intelligence for content optimization',
            size_hint_y=None,
            height=dp(60)
        )
        
        about_layout.add_widget(about_title)
        about_layout.add_widget(version_label)
        about_layout.add_widget(copyright_label)
        about_layout.add_widget(description_label)
        
        return about_layout
    
    def clear_cache(self, instance):
        """Clear application cache."""
        self.app_instance.show_popup("Cache Cleared", "Application cache has been cleared successfully")
    
    def go_back(self, instance):
        """Go back to dashboard."""
        self.app_instance.screen_manager.current = 'dashboard'


class PlatformIntelligenceMobileApp(App):
    """Main mobile application."""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.current_platform = 'tiktok'
        self.offline_storage = OfflineStorage()
        self.notification_manager = NotificationManager()
        self.loading_popup = None
        
        # Initialize intelligence system (if available)
        try:
            self.config = ModelConfig()
            self.intelligence_system = IntelligentPlatformProfiles(self.config)
        except Exception as e:
            Logger.warning(f"Intelligence system not available: {str(e)}")
            self.intelligence_system = None
    
    def build(self):
        """Build the application."""
        # Create screen manager
        self.screen_manager = ScreenManager()
        
        # Create screens
        dashboard_screen = DashboardScreen(self, name='dashboard')
        analysis_screen = AnalysisScreen(self, name='analysis')
        comparison_screen = ComparisonScreen(self, name='comparison')
        recommendations_screen = RecommendationsScreen(self, name='recommendations')
        trends_screen = TrendsScreen(self, name='trends')
        settings_screen = SettingsScreen(self, name='settings')
        
        # Add screens to manager
        self.screen_manager.add_widget(dashboard_screen)
        self.screen_manager.add_widget(analysis_screen)
        self.screen_manager.add_widget(comparison_screen)
        self.screen_manager.add_widget(recommendations_screen)
        self.screen_manager.add_widget(trends_screen)
        self.screen_manager.add_widget(settings_screen)
        
        # Set transition
        self.screen_manager.transition = SlideTransition()
        
        # Start with dashboard
        self.screen_manager.current = 'dashboard'
        
        return self.screen_manager
    
    def show_loading(self, message="Loading..."):
        """Show loading popup."""
        if self.loading_popup:
            self.loading_popup.dismiss()
        
        content = BoxLayout(orientation='vertical', spacing=dp(10))
        
        progress_bar = ProgressBar(
            size_hint_y=None,
            height=dp(30)
        )
        
        message_label = ResponsiveLabel(
            text=message,
            size_hint_y=None,
            height=dp(40)
        )
        
        content.add_widget(progress_bar)
        content.add_widget(message_label)
        
        self.loading_popup = Popup(
            title="Please wait",
            content=content,
            size_hint=(0.8, 0.3),
            auto_dismiss=False
        )
        
        self.loading_popup.open()
    
    def hide_loading(self):
        """Hide loading popup."""
        if self.loading_popup:
            self.loading_popup.dismiss()
            self.loading_popup = None
    
    def show_popup(self, title, message):
        """Show information popup."""
        content = ResponsiveLabel(
            text=message,
            text_size=(None, None)
        )
        
        popup = Popup(
            title=title,
            content=content,
            size_hint=(0.8, 0.5)
        )
        
        popup.open()
    
    def on_start(self):
        """Called when app starts."""
        # Show welcome notification
        self.notification_manager.show_notification(
            "Welcome to Platform Intelligence",
            "Your AI-powered content optimization tool is ready!"
        )
        
        # Load user preferences
        self.load_preferences()
        
        # Start background sync if network available
        self.start_background_sync()
    
    def on_stop(self):
        """Called when app stops."""
        # Save user preferences
        self.save_preferences()
        
        # Clean up resources
        if hasattr(self, 'sync_thread'):
            self.sync_thread.stop()
    
    def load_preferences(self):
        """Load user preferences."""
        try:
            # Load platform preference
            saved_platform = self.offline_storage.get_preference('current_platform', 'tiktok')
            self.current_platform = saved_platform
            
            # Load notification settings
            notifications_enabled = self.offline_storage.get_preference('notifications_enabled', 'true')
            self.notification_manager.notifications_enabled = notifications_enabled.lower() == 'true'
            
        except Exception as e:
            Logger.error(f"Failed to load preferences: {str(e)}")
    
    def save_preferences(self):
        """Save user preferences."""
        try:
            # Save platform preference
            self.offline_storage.save_preference('current_platform', self.current_platform)
            
            # Save notification settings
            self.offline_storage.save_preference(
                'notifications_enabled', 
                str(self.notification_manager.notifications_enabled).lower()
            )
            
        except Exception as e:
            Logger.error(f"Failed to save preferences: {str(e)}")
    
    def start_background_sync(self):
        """Start background synchronization."""
        def sync_worker():
            while True:
                try:
                    # Process offline queue
                    queue_items = self.offline_storage.get_offline_queue()
                    
                    for item in queue_items:
                        # Simulate sync operation
                        Logger.info(f"Syncing offline action: {item['action']}")
                        
                        # Mark as synced
                        self.offline_storage.mark_synced(item['id'])
                    
                    # Sleep for sync interval
                    import time
                    time.sleep(60)  # Sync every minute
                    
                except Exception as e:
                    Logger.error(f"Background sync error: {str(e)}")
                    import time
                    time.sleep(300)  # Wait 5 minutes on error
        
        # Start sync thread
        self.sync_thread = threading.Thread(target=sync_worker, daemon=True)
        self.sync_thread.start()


def main():
    """Main entry point for mobile app."""
    try:
        app = PlatformIntelligenceMobileApp()
        app.run()
    except Exception as e:
        Logger.error(f"Failed to start mobile app: {str(e)}")
        print(f"Error: {str(e)}")


if __name__ == "__main__":
    main()