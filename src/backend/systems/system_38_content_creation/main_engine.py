"""
System 38: Content Creation Assistant for Auriel AI
Generates social media content suggestions including titles, descriptions, and hashtags
"""

import logging
from typing import List, Dict, Any, Optional
import json
import os
from datetime import datetime
import yaml

# Base class definition
class BaseEngine:
    """Simple base class for AI engines."""
    def __init__(self):
        pass
    
    def _get_processing_time(self):
        return datetime.now().isoformat()

class ContentCreationEngine(BaseEngine):
    """
    AI System 38: Content Creation Assistant
    Generates optimized content for social media platforms
    """
    
    def __init__(self):
        """Initialize the Content Creation Engine."""
        super().__init__()
        self.system_id = "38"
        self.system_name = "Content Creation Assistant"
        self.version = "1.0.0"
        self.requires_gpu = False  # Text generation doesn't require GPU
        
        # Initialize logger
        self.logger = logging.getLogger(f"System{self.system_id}_{self.system_name}")
        
        # Load configuration
        self.config = self._load_config()
        
        # Platform-specific templates
        self.platform_templates = {
            'youtube': {
                'title_max_length': 100,
                'description_max_length': 5000,
                'hashtag_count': 15
            },
            'instagram': {
                'title_max_length': 60,
                'description_max_length': 2200,
                'hashtag_count': 30
            },
            'tiktok': {
                'title_max_length': 100,
                'description_max_length': 2200,
                'hashtag_count': 100
            },
            'twitter': {
                'title_max_length': 280,
                'description_max_length': 280,
                'hashtag_count': 5
            }
        }
        
        # Content generation templates
        self.title_templates = [
            "{topic} That Will Change Your Life",
            "The Ultimate Guide to {topic}",
            "Why {topic} Is Taking Over The Internet",
            "{topic}: Everything You Need to Know",
            "I Tried {topic} For 30 Days - Here's What Happened",
            "The Truth About {topic} Nobody Talks About",
            "{topic} Tips That Actually Work",
            "How {topic} Changed Everything",
            "The Secret to {topic} Revealed",
            "{topic} vs Reality: What You Need to Know"
        ]
        
        self.hashtag_categories = {
            'trending': ['viral', 'trending', 'fyp', 'explore', 'foryou'],
            'engagement': ['likeforlikes', 'followme', 'share', 'comment', 'subscribe'],
            'content': ['tutorial', 'howto', 'tips', 'tricks', 'life hacks'],
            'mood': ['motivation', 'inspiration', 'goals', 'success', 'mindset'],
            'community': ['contentcreator', 'creator', 'influencer', 'socialmedia', 'community']
        }
        
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def _load_config(self) -> Dict:
        """Load configuration from yaml file."""
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        return {
            'enabled': True,
            'max_suggestions': 10,
            'platforms': ['youtube', 'instagram', 'tiktok', 'twitter']
        }
    
    def process_video(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Process video and generate content suggestions.
        
        Args:
            video_path: Path to the video file
            metadata: Optional metadata containing video information
            
        Returns:
            Dictionary containing content suggestions
        """
        try:
            self.logger.info(f"Processing video for content creation: {video_path}")
            
            # Extract topic from metadata or use generic
            topic = self._extract_topic(metadata)
            
            # Generate content for each platform
            content_suggestions = {}
            
            for platform in self.config.get('platforms', ['youtube']):
                platform_content = {
                    'titles': self._generate_titles(topic, platform),
                    'descriptions': self._generate_descriptions(topic, platform, metadata),
                    'hashtags': self._generate_hashtags(topic, platform, metadata),
                    'best_posting_times': self._get_best_posting_times(platform),
                    'engagement_tips': self._get_engagement_tips(platform)
                }
                content_suggestions[platform] = platform_content
            
            # Generate cross-platform strategy
            cross_platform_strategy = self._generate_cross_platform_strategy(topic, metadata)
            
            result = {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'video_path': video_path,
                'topic': topic,
                'content_suggestions': content_suggestions,
                'cross_platform_strategy': cross_platform_strategy,
                'seo_keywords': self._generate_seo_keywords(topic, metadata),
                'content_calendar': self._generate_content_calendar(topic),
                'processing_time': datetime.now().isoformat(),
                'confidence': 0.85
            }
            
            self.logger.info(f"Generated content suggestions for {len(content_suggestions)} platforms")
            return result
            
        except Exception as e:
            self.logger.error(f"Error in content creation: {str(e)}")
            return self._generate_fallback_content(video_path, metadata)
    
    def _extract_topic(self, metadata: Optional[Dict]) -> str:
        """Extract main topic from metadata."""
        if metadata:
            if 'topic' in metadata:
                return metadata['topic']
            elif 'transcript' in metadata:
                # Extract topic from transcript (simplified)
                return "content"
            elif 'title' in metadata:
                return metadata['title']
        return "amazing content"
    
    def _generate_titles(self, topic: str, platform: str) -> List[Dict]:
        """Generate platform-optimized titles."""
        titles = []
        max_length = self.platform_templates[platform]['title_max_length']
        
        for template in self.title_templates[:5]:  # Use top 5 templates
            title = template.format(topic=topic.title())
            
            # Truncate if too long
            if len(title) > max_length:
                title = title[:max_length-3] + "..."
            
            titles.append({
                'text': title,
                'length': len(title),
                'style': 'engaging',
                'confidence': 0.8
            })
        
        return titles
    
    def _generate_descriptions(self, topic: str, platform: str, metadata: Optional[Dict]) -> List[Dict]:
        """Generate platform-optimized descriptions."""
        descriptions = []
        max_length = self.platform_templates[platform]['description_max_length']
        
        # Generate different styles of descriptions
        styles = [
            {
                'type': 'informative',
                'template': "In this video, we explore {topic} in detail. You'll learn the essential tips and tricks that will help you master {topic}. Don't forget to like and subscribe for more content!\n\nTimestamps:\n00:00 Introduction\n00:30 Main Content\n\n#viral #{topic_tag}"
            },
            {
                'type': 'storytelling',
                'template': "My journey with {topic} started unexpectedly... What I discovered will surprise you! Join me as I share the lessons learned and insights gained. This is more than just a video - it's a transformation story.\n\n#{topic_tag} #motivation"
            },
            {
                'type': 'call_to_action',
                'template': "🔥 Ready to level up your {topic} game? This video contains everything you need! \n\n✅ Like if you found value\n✅ Comment your thoughts\n✅ Share with someone who needs this\n✅ Subscribe for more!\n\n#{topic_tag} #tutorial"
            }
        ]
        
        for style in styles:
            description = style['template'].format(
                topic=topic,
                topic_tag=topic.replace(' ', '').lower()
            )
            
            if len(description) > max_length:
                description = description[:max_length-3] + "..."
            
            descriptions.append({
                'text': description,
                'style': style['type'],
                'length': len(description),
                'includes_cta': 'subscribe' in description.lower(),
                'includes_hashtags': '#' in description,
                'confidence': 0.75
            })
        
        return descriptions
    
    def _generate_hashtags(self, topic: str, platform: str, metadata: Optional[Dict]) -> List[str]:
        """Generate platform-optimized hashtags."""
        hashtags = []
        max_count = self.platform_templates[platform]['hashtag_count']
        
        # Add topic-specific hashtags
        topic_tag = topic.replace(' ', '').lower()
        hashtags.extend([
            f"#{topic_tag}",
            f"#{topic_tag}tutorial",
            f"#{topic_tag}tips",
            f"#{topic_tag}2024"
        ])
        
        # Add category hashtags
        for category, tags in self.hashtag_categories.items():
            for tag in tags[:2]:  # Take 2 from each category
                hashtags.append(f"#{tag}")
        
        # Add platform-specific hashtags
        if platform == 'youtube':
            hashtags.extend(['#youtube', '#youtuber', '#youtubevideo'])
        elif platform == 'instagram':
            hashtags.extend(['#instagood', '#instadaily', '#reels'])
        elif platform == 'tiktok':
            hashtags.extend(['#tiktok', '#foryoupage', '#tiktokviral'])
        elif platform == 'twitter':
            hashtags.extend(['#TwitterX', '#trending'])
        
        # Limit to max count
        return hashtags[:max_count]
    
    def _get_best_posting_times(self, platform: str) -> List[Dict]:
        """Get best posting times for platform."""
        posting_times = {
            'youtube': [
                {'day': 'Tuesday', 'time': '2-4 PM', 'timezone': 'EST'},
                {'day': 'Wednesday', 'time': '2-4 PM', 'timezone': 'EST'},
                {'day': 'Thursday', 'time': '2-4 PM', 'timezone': 'EST'}
            ],
            'instagram': [
                {'day': 'Monday', 'time': '11 AM', 'timezone': 'EST'},
                {'day': 'Tuesday', 'time': '5 PM', 'timezone': 'EST'},
                {'day': 'Wednesday', 'time': '11 AM', 'timezone': 'EST'}
            ],
            'tiktok': [
                {'day': 'Tuesday', 'time': '6 AM', 'timezone': 'EST'},
                {'day': 'Thursday', 'time': '10 AM', 'timezone': 'EST'},
                {'day': 'Friday', 'time': '5 AM', 'timezone': 'EST'}
            ],
            'twitter': [
                {'day': 'Wednesday', 'time': '9 AM', 'timezone': 'EST'},
                {'day': 'Friday', 'time': '9 AM', 'timezone': 'EST'}
            ]
        }
        
        return posting_times.get(platform, [])
    
    def _get_engagement_tips(self, platform: str) -> List[str]:
        """Get platform-specific engagement tips."""
        tips = {
            'youtube': [
                "Use end screens to promote other videos",
                "Add cards for interactive elements",
                "Create custom thumbnails with faces",
                "Optimize video length (8-12 minutes performs best)",
                "Include chapters in description"
            ],
            'instagram': [
                "Use all 30 hashtags strategically",
                "Post consistently at the same times",
                "Use location tags for local discovery",
                "Create carousel posts for higher engagement",
                "Use Instagram Stories to boost post visibility"
            ],
            'tiktok': [
                "Jump on trending sounds quickly",
                "Keep videos under 30 seconds",
                "Use trending effects and filters",
                "Post 3-5 times per day",
                "Engage with comments immediately"
            ],
            'twitter': [
                "Tweet with images for 150% more retweets",
                "Use 1-2 hashtags maximum",
                "Thread important content",
                "Engage with replies quickly",
                "Post during peak hours"
            ]
        }
        
        return tips.get(platform, [])
    
    def _generate_cross_platform_strategy(self, topic: str, metadata: Optional[Dict]) -> Dict:
        """Generate cross-platform content strategy."""
        return {
            'content_repurposing': [
                "Create 60-second version for Instagram Reels and TikTok",
                "Extract audio for podcast platforms",
                "Create quote cards for Instagram and Twitter",
                "Write blog post from video transcript",
                "Create Pinterest pins from key frames"
            ],
            'platform_sequence': [
                {'order': 1, 'platform': 'YouTube', 'reason': 'Long-form content hub'},
                {'order': 2, 'platform': 'TikTok', 'reason': 'Viral potential'},
                {'order': 3, 'platform': 'Instagram', 'reason': 'Community building'},
                {'order': 4, 'platform': 'Twitter', 'reason': 'Real-time engagement'}
            ],
            'content_variations': [
                f"Behind the scenes of {topic}",
                f"Q&A about {topic}",
                f"Common mistakes in {topic}",
                f"{topic} for beginners",
                f"Advanced {topic} techniques"
            ]
        }
    
    def _generate_seo_keywords(self, topic: str, metadata: Optional[Dict]) -> List[str]:
        """Generate SEO keywords."""
        base_keywords = [
            topic,
            f"{topic} tutorial",
            f"{topic} guide",
            f"how to {topic}",
            f"{topic} tips",
            f"{topic} for beginners",
            f"best {topic}",
            f"{topic} 2024",
            f"{topic} explained",
            f"{topic} review"
        ]
        
        return base_keywords
    
    def _generate_content_calendar(self, topic: str) -> List[Dict]:
        """Generate 7-day content calendar."""
        calendar = []
        content_types = [
            "Tutorial", "Behind the Scenes", "Q&A", 
            "Tips & Tricks", "Case Study", "Review", "Live Stream"
        ]
        
        for day in range(7):
            calendar.append({
                'day': day + 1,
                'content_type': content_types[day % len(content_types)],
                'topic_variation': f"{topic} - {content_types[day % len(content_types)]}",
                'platforms': ['YouTube', 'TikTok', 'Instagram'] if day % 2 == 0 else ['Instagram', 'Twitter'],
                'engagement_focus': 'Comments' if day < 3 else 'Shares'
            })
        
        return calendar
    
    def _generate_fallback_content(self, video_path: str, metadata: Optional[Dict]) -> Dict:
        """Generate fallback content if processing fails."""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'content_suggestions': {
                'youtube': {
                    'titles': [{'text': 'Amazing Video Content', 'confidence': 0.5}],
                    'descriptions': [{'text': 'Check out this incredible content!', 'confidence': 0.5}],
                    'hashtags': ['#viral', '#trending', '#video']
                }
            },
            'error': 'Fallback content generated',
            'confidence': 0.3
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Perform health check."""
        return {
            'status': 'healthy',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'platforms_supported': list(self.platform_templates.keys()),
            'templates_loaded': len(self.title_templates),
            'requires_gpu': self.requires_gpu
        }