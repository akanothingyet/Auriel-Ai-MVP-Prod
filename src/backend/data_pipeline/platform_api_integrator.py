"""
Platform API Integration System for Auriel AI MVP
Integrates with YouTube, TikTok, Instagram APIs for video data ingestion
"""

import os
import json
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
import uuid
from pathlib import Path
import aiohttp
import time
from dataclasses import dataclass
from enum import Enum

# Platform-specific imports with fallbacks
try:
    from googleapiclient.discovery import build
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    YOUTUBE_API_AVAILABLE = True
except ImportError:
    YOUTUBE_API_AVAILABLE = False
    logging.warning("YouTube API client not available")

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    logging.warning("Requests library not available")


class PlatformType(Enum):
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"
    TWITTER = "twitter"


@dataclass
class PlatformCredentials:
    """Platform API credentials container"""
    platform: PlatformType
    api_key: Optional[str] = None
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    client_id: Optional[str] = None
    client_secret: Optional[str] = None
    expires_at: Optional[datetime] = None
    

@dataclass
class VideoMetadata:
    """Standardized video metadata from platforms"""
    platform_id: str
    platform: PlatformType
    title: str
    description: str
    url: str
    thumbnail_url: str
    duration_seconds: int
    view_count: int
    like_count: int
    comment_count: int
    share_count: int
    upload_date: datetime
    creator_id: str
    creator_name: str
    hashtags: List[str]
    mentions: List[str]
    category: Optional[str] = None
    language: Optional[str] = None
    raw_data: Optional[Dict] = None


class PlatformAPIIntegrator:
    """
    Comprehensive platform API integration system for video data ingestion
    Supports YouTube, TikTok, Instagram with rate limiting and error handling
    """
    
    def __init__(self, credentials_store=None, database_client=None, cache_client=None):
        """
        Initialize the platform API integrator
        
        Args:
            credentials_store: Store for platform credentials
            database_client: Database client for storing data
            cache_client: Redis cache client for rate limiting and caching
        """
        self.credentials_store = credentials_store or {}
        self.db = database_client
        self.cache = cache_client
        self.logger = logging.getLogger(__name__)
        
        # API rate limiting configuration
        self.rate_limits = {
            PlatformType.YOUTUBE: {
                'requests_per_day': 10000,
                'requests_per_minute': 100,
                'concurrent_requests': 5
            },
            PlatformType.TIKTOK: {
                'requests_per_day': 1000,
                'requests_per_minute': 20,
                'concurrent_requests': 2
            },
            PlatformType.INSTAGRAM: {
                'requests_per_day': 5000,
                'requests_per_minute': 60,
                'concurrent_requests': 3
            }
        }
        
        # Request tracking for rate limiting
        self.request_tracking = {}
        
        # Platform-specific configurations
        self.platform_configs = {
            PlatformType.YOUTUBE: {
                'api_version': 'v3',
                'base_url': 'https://www.googleapis.com/youtube/v3',
                'max_results_per_request': 50,
                'search_order_options': ['date', 'rating', 'relevance', 'title', 'viewCount']
            },
            PlatformType.TIKTOK: {
                'api_version': 'v1',
                'base_url': 'https://open-api.tiktok.com/platform/v1',
                'max_results_per_request': 20,
                'supported_fields': ['id', 'title', 'video_description', 'duration', 'create_time']
            },
            PlatformType.INSTAGRAM: {
                'api_version': 'v17.0',
                'base_url': 'https://graph.instagram.com/v17.0',
                'max_results_per_request': 25,
                'supported_media_types': ['VIDEO', 'CAROUSEL_ALBUM']
            }
        }
        
        # Processing statistics
        self.processing_stats = {
            'total_videos_processed': 0,
            'platform_breakdown': {platform.value: 0 for platform in PlatformType},
            'api_calls_made': 0,
            'rate_limit_hits': 0,
            'errors_encountered': 0
        }
    
    async def add_platform_credentials(self, platform: PlatformType, 
                                     credentials: Dict[str, Any]) -> bool:
        """
        Add or update platform credentials
        
        Args:
            platform: Platform type
            credentials: Dictionary containing platform credentials
            
        Returns:
            Success status
        """
        try:
            platform_creds = PlatformCredentials(
                platform=platform,
                api_key=credentials.get('api_key'),
                access_token=credentials.get('access_token'),
                refresh_token=credentials.get('refresh_token'),
                client_id=credentials.get('client_id'),
                client_secret=credentials.get('client_secret'),
                expires_at=credentials.get('expires_at')
            )
            
            self.credentials_store[platform] = platform_creds
            
            # Validate credentials
            if await self._validate_credentials(platform):
                self.logger.info(f"Successfully added credentials for {platform.value}")
                return True
            else:
                self.logger.error(f"Invalid credentials for {platform.value}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error adding credentials for {platform.value}: {e}")
            return False
    
    async def fetch_videos_by_query(self, platform: PlatformType, query: str,
                                  max_results: int = 50, 
                                  options: Optional[Dict] = None) -> List[VideoMetadata]:
        """
        Fetch videos from a platform using search query
        
        Args:
            platform: Platform to search
            query: Search query string
            max_results: Maximum number of results to return
            options: Additional search options
            
        Returns:
            List of video metadata objects
        """
        if platform not in self.credentials_store:
            raise ValueError(f"No credentials found for {platform.value}")
        
        # Check rate limits
        if not await self._check_rate_limit(platform):
            self.logger.warning(f"Rate limit exceeded for {platform.value}")
            return []
        
        try:
            if platform == PlatformType.YOUTUBE:
                return await self._fetch_youtube_videos(query, max_results, options)
            elif platform == PlatformType.TIKTOK:
                return await self._fetch_tiktok_videos(query, max_results, options)
            elif platform == PlatformType.INSTAGRAM:
                return await self._fetch_instagram_videos(query, max_results, options)
            else:
                raise ValueError(f"Unsupported platform: {platform.value}")
                
        except Exception as e:
            self.processing_stats['errors_encountered'] += 1
            self.logger.error(f"Error fetching videos from {platform.value}: {e}")
            return []
    
    async def fetch_user_videos(self, platform: PlatformType, user_id: str,
                              max_results: int = 50) -> List[VideoMetadata]:
        """
        Fetch videos from a specific user/channel
        
        Args:
            platform: Platform to fetch from
            user_id: User/channel identifier
            max_results: Maximum number of results
            
        Returns:
            List of video metadata objects
        """
        if platform not in self.credentials_store:
            raise ValueError(f"No credentials found for {platform.value}")
        
        if not await self._check_rate_limit(platform):
            self.logger.warning(f"Rate limit exceeded for {platform.value}")
            return []
        
        try:
            if platform == PlatformType.YOUTUBE:
                return await self._fetch_youtube_user_videos(user_id, max_results)
            elif platform == PlatformType.TIKTOK:
                return await self._fetch_tiktok_user_videos(user_id, max_results)
            elif platform == PlatformType.INSTAGRAM:
                return await self._fetch_instagram_user_videos(user_id, max_results)
            else:
                raise ValueError(f"Unsupported platform: {platform.value}")
                
        except Exception as e:
            self.processing_stats['errors_encountered'] += 1
            self.logger.error(f"Error fetching user videos from {platform.value}: {e}")
            return []
    
    async def fetch_trending_videos(self, platform: PlatformType,
                                  region: str = 'US',
                                  max_results: int = 50) -> List[VideoMetadata]:
        """
        Fetch trending videos from a platform
        
        Args:
            platform: Platform to fetch from
            region: Geographic region for trending
            max_results: Maximum number of results
            
        Returns:
            List of video metadata objects
        """
        if platform not in self.credentials_store:
            raise ValueError(f"No credentials found for {platform.value}")
        
        if not await self._check_rate_limit(platform):
            self.logger.warning(f"Rate limit exceeded for {platform.value}")
            return []
        
        try:
            if platform == PlatformType.YOUTUBE:
                return await self._fetch_youtube_trending(region, max_results)
            elif platform == PlatformType.TIKTOK:
                return await self._fetch_tiktok_trending(region, max_results)
            elif platform == PlatformType.INSTAGRAM:
                return await self._fetch_instagram_trending(region, max_results)
            else:
                raise ValueError(f"Unsupported platform: {platform.value}")
                
        except Exception as e:
            self.processing_stats['errors_encountered'] += 1
            self.logger.error(f"Error fetching trending videos from {platform.value}: {e}")
            return []
    
    # YouTube-specific methods
    async def _fetch_youtube_videos(self, query: str, max_results: int,
                                  options: Optional[Dict] = None) -> List[VideoMetadata]:
        """Fetch videos from YouTube using search API"""
        if not YOUTUBE_API_AVAILABLE:
            self.logger.error("YouTube API client not available")
            return []
        
        credentials = self.credentials_store[PlatformType.YOUTUBE]
        
        try:
            # Build YouTube API client
            youtube = build('youtube', 'v3', developerKey=credentials.api_key)
            
            # Configure search parameters
            search_params = {
                'part': 'id,snippet',
                'q': query,
                'type': 'video',
                'maxResults': min(max_results, 50),
                'order': options.get('order', 'relevance') if options else 'relevance'
            }
            
            # Add optional parameters
            if options:
                if 'published_after' in options:
                    search_params['publishedAfter'] = options['published_after']
                if 'published_before' in options:
                    search_params['publishedBefore'] = options['published_before']
                if 'duration' in options:
                    search_params['videoDuration'] = options['duration']
            
            # Execute search
            search_response = youtube.search().list(**search_params).execute()
            
            video_ids = [item['id']['videoId'] for item in search_response['items']]
            
            # Get detailed video information
            videos_response = youtube.videos().list(
                part='snippet,statistics,contentDetails',
                id=','.join(video_ids)
            ).execute()
            
            videos = []
            for item in videos_response['items']:
                video = await self._parse_youtube_video(item)
                if video:
                    videos.append(video)
            
            await self._track_api_request(PlatformType.YOUTUBE)
            self.processing_stats['platform_breakdown'][PlatformType.YOUTUBE.value] += len(videos)
            
            return videos
            
        except Exception as e:
            self.logger.error(f"YouTube API error: {e}")
            return []
    
    async def _fetch_youtube_user_videos(self, channel_id: str, max_results: int) -> List[VideoMetadata]:
        """Fetch videos from a specific YouTube channel"""
        if not YOUTUBE_API_AVAILABLE:
            return []
        
        credentials = self.credentials_store[PlatformType.YOUTUBE]
        
        try:
            youtube = build('youtube', 'v3', developerKey=credentials.api_key)
            
            # Get channel's uploads playlist
            channel_response = youtube.channels().list(
                part='contentDetails',
                id=channel_id
            ).execute()
            
            if not channel_response['items']:
                return []
            
            uploads_playlist_id = channel_response['items'][0]['contentDetails']['relatedPlaylists']['uploads']
            
            # Get videos from uploads playlist
            playlist_response = youtube.playlistItems().list(
                part='snippet',
                playlistId=uploads_playlist_id,
                maxResults=min(max_results, 50)
            ).execute()
            
            video_ids = [item['snippet']['resourceId']['videoId'] for item in playlist_response['items']]
            
            # Get detailed video information
            videos_response = youtube.videos().list(
                part='snippet,statistics,contentDetails',
                id=','.join(video_ids)
            ).execute()
            
            videos = []
            for item in videos_response['items']:
                video = await self._parse_youtube_video(item)
                if video:
                    videos.append(video)
            
            await self._track_api_request(PlatformType.YOUTUBE)
            return videos
            
        except Exception as e:
            self.logger.error(f"YouTube user videos API error: {e}")
            return []
    
    async def _fetch_youtube_trending(self, region: str, max_results: int) -> List[VideoMetadata]:
        """Fetch trending videos from YouTube"""
        if not YOUTUBE_API_AVAILABLE:
            return []
        
        credentials = self.credentials_store[PlatformType.YOUTUBE]
        
        try:
            youtube = build('youtube', 'v3', developerKey=credentials.api_key)
            
            response = youtube.videos().list(
                part='snippet,statistics,contentDetails',
                chart='mostPopular',
                regionCode=region,
                maxResults=min(max_results, 50)
            ).execute()
            
            videos = []
            for item in response['items']:
                video = await self._parse_youtube_video(item)
                if video:
                    videos.append(video)
            
            await self._track_api_request(PlatformType.YOUTUBE)
            return videos
            
        except Exception as e:
            self.logger.error(f"YouTube trending API error: {e}")
            return []
    
    async def _parse_youtube_video(self, item: Dict) -> Optional[VideoMetadata]:
        """Parse YouTube API response into VideoMetadata"""
        try:
            snippet = item['snippet']
            statistics = item.get('statistics', {})
            content_details = item.get('contentDetails', {})
            
            # Parse duration (ISO 8601 format)
            duration_str = content_details.get('duration', 'PT0S')
            duration_seconds = self._parse_iso8601_duration(duration_str)
            
            # Extract hashtags from description
            description = snippet.get('description', '')
            hashtags = self._extract_hashtags(description)
            
            return VideoMetadata(
                platform_id=item['id'],
                platform=PlatformType.YOUTUBE,
                title=snippet.get('title', ''),
                description=description,
                url=f"https://www.youtube.com/watch?v={item['id']}",
                thumbnail_url=snippet.get('thumbnails', {}).get('high', {}).get('url', ''),
                duration_seconds=duration_seconds,
                view_count=int(statistics.get('viewCount', 0)),
                like_count=int(statistics.get('likeCount', 0)),
                comment_count=int(statistics.get('commentCount', 0)),
                share_count=0,  # Not available in YouTube API
                upload_date=datetime.fromisoformat(snippet.get('publishedAt', '').replace('Z', '+00:00')),
                creator_id=snippet.get('channelId', ''),
                creator_name=snippet.get('channelTitle', ''),
                hashtags=hashtags,
                mentions=[],  # Would need additional processing
                category=snippet.get('categoryId'),
                language=snippet.get('defaultLanguage'),
                raw_data=item
            )
        except Exception as e:
            self.logger.error(f"Error parsing YouTube video: {e}")
            return None
    
    # TikTok-specific methods (placeholder implementations)
    async def _fetch_tiktok_videos(self, query: str, max_results: int,
                                 options: Optional[Dict] = None) -> List[VideoMetadata]:
        """Fetch videos from TikTok (placeholder implementation)"""
        # Note: TikTok API requires special approval and has limited endpoints
        self.logger.warning("TikTok API integration requires special approval - returning mock data")
        
        # Return mock data for now
        mock_videos = []
        for i in range(min(max_results, 5)):
            mock_videos.append(VideoMetadata(
                platform_id=f"tiktok_mock_{i}",
                platform=PlatformType.TIKTOK,
                title=f"Mock TikTok Video {i}",
                description=f"Mock description for query: {query}",
                url=f"https://tiktok.com/mock/{i}",
                thumbnail_url="",
                duration_seconds=30,
                view_count=1000 * (i + 1),
                like_count=100 * (i + 1),
                comment_count=10 * (i + 1),
                share_count=5 * (i + 1),
                upload_date=datetime.now() - timedelta(days=i),
                creator_id=f"creator_{i}",
                creator_name=f"Mock Creator {i}",
                hashtags=[f"#{query}", "#mock"],
                mentions=[],
                raw_data={}
            ))
        
        return mock_videos
    
    async def _fetch_tiktok_user_videos(self, user_id: str, max_results: int) -> List[VideoMetadata]:
        """Fetch TikTok user videos (placeholder)"""
        self.logger.warning("TikTok user videos API not implemented - returning empty list")
        return []
    
    async def _fetch_tiktok_trending(self, region: str, max_results: int) -> List[VideoMetadata]:
        """Fetch TikTok trending videos (placeholder)"""
        self.logger.warning("TikTok trending API not implemented - returning empty list")
        return []
    
    # Instagram-specific methods (placeholder implementations)
    async def _fetch_instagram_videos(self, query: str, max_results: int,
                                    options: Optional[Dict] = None) -> List[VideoMetadata]:
        """Fetch videos from Instagram (placeholder implementation)"""
        # Note: Instagram API has limited search capabilities for public content
        self.logger.warning("Instagram public search API is limited - returning mock data")
        
        mock_videos = []
        for i in range(min(max_results, 3)):
            mock_videos.append(VideoMetadata(
                platform_id=f"instagram_mock_{i}",
                platform=PlatformType.INSTAGRAM,
                title=f"Mock Instagram Video {i}",
                description=f"Mock Instagram post for query: {query}",
                url=f"https://instagram.com/p/mock{i}",
                thumbnail_url="",
                duration_seconds=60,
                view_count=500 * (i + 1),
                like_count=50 * (i + 1),
                comment_count=5 * (i + 1),
                share_count=2 * (i + 1),
                upload_date=datetime.now() - timedelta(days=i),
                creator_id=f"ig_creator_{i}",
                creator_name=f"Mock IG Creator {i}",
                hashtags=[f"#{query}", "#mock"],
                mentions=[],
                raw_data={}
            ))
        
        return mock_videos
    
    async def _fetch_instagram_user_videos(self, user_id: str, max_results: int) -> List[VideoMetadata]:
        """Fetch Instagram user videos (placeholder)"""
        self.logger.warning("Instagram user videos API not implemented - returning empty list")
        return []
    
    async def _fetch_instagram_trending(self, region: str, max_results: int) -> List[VideoMetadata]:
        """Fetch Instagram trending videos (placeholder)"""
        self.logger.warning("Instagram trending API not implemented - returning empty list")
        return []
    
    # Utility methods
    async def _validate_credentials(self, platform: PlatformType) -> bool:
        """Validate platform credentials"""
        credentials = self.credentials_store.get(platform)
        if not credentials:
            return False
        
        try:
            if platform == PlatformType.YOUTUBE:
                if not credentials.api_key:
                    return False
                # Test API key with a simple request
                if YOUTUBE_API_AVAILABLE:
                    youtube = build('youtube', 'v3', developerKey=credentials.api_key)
                    youtube.search().list(part='id', q='test', maxResults=1).execute()
                return True
            elif platform == PlatformType.TIKTOK:
                return credentials.access_token is not None
            elif platform == PlatformType.INSTAGRAM:
                return credentials.access_token is not None
            else:
                return False
                
        except Exception as e:
            self.logger.error(f"Credential validation failed for {platform.value}: {e}")
            return False
    
    async def _check_rate_limit(self, platform: PlatformType) -> bool:
        """Check if rate limit allows for new requests"""
        current_time = datetime.now()
        platform_key = platform.value
        
        if platform_key not in self.request_tracking:
            self.request_tracking[platform_key] = {
                'daily_requests': 0,
                'minute_requests': 0,
                'last_reset_day': current_time.date(),
                'last_reset_minute': current_time.replace(second=0, microsecond=0)
            }
        
        tracking = self.request_tracking[platform_key]
        limits = self.rate_limits[platform]
        
        # Reset daily counter if new day
        if tracking['last_reset_day'] != current_time.date():
            tracking['daily_requests'] = 0
            tracking['last_reset_day'] = current_time.date()
        
        # Reset minute counter if new minute
        current_minute = current_time.replace(second=0, microsecond=0)
        if tracking['last_reset_minute'] != current_minute:
            tracking['minute_requests'] = 0
            tracking['last_reset_minute'] = current_minute
        
        # Check limits
        if tracking['daily_requests'] >= limits['requests_per_day']:
            self.processing_stats['rate_limit_hits'] += 1
            return False
        
        if tracking['minute_requests'] >= limits['requests_per_minute']:
            self.processing_stats['rate_limit_hits'] += 1
            return False
        
        return True
    
    async def _track_api_request(self, platform: PlatformType) -> None:
        """Track API request for rate limiting"""
        platform_key = platform.value
        if platform_key in self.request_tracking:
            self.request_tracking[platform_key]['daily_requests'] += 1
            self.request_tracking[platform_key]['minute_requests'] += 1
        
        self.processing_stats['api_calls_made'] += 1
    
    def _parse_iso8601_duration(self, duration_str: str) -> int:
        """Parse ISO 8601 duration string to seconds"""
        # Simple parser for YouTube duration format (PT#H#M#S)
        import re
        
        pattern = r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?'
        match = re.match(pattern, duration_str)
        
        if not match:
            return 0
        
        hours = int(match.group(1) or 0)
        minutes = int(match.group(2) or 0)
        seconds = int(match.group(3) or 0)
        
        return hours * 3600 + minutes * 60 + seconds
    
    def _extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from text"""
        import re
        hashtags = re.findall(r'#\w+', text)
        return [tag.lower() for tag in hashtags]
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get current processing statistics"""
        return self.processing_stats.copy()
    
    async def batch_fetch_videos(self, requests: List[Dict[str, Any]],
                               max_concurrent: int = 3) -> List[VideoMetadata]:
        """
        Batch fetch videos from multiple platforms concurrently
        
        Args:
            requests: List of request dictionaries with platform, query, etc.
            max_concurrent: Maximum concurrent requests
            
        Returns:
            List of all video metadata objects
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def fetch_with_semaphore(request):
            async with semaphore:
                try:
                    platform = PlatformType(request['platform'])
                    query = request['query']
                    max_results = request.get('max_results', 50)
                    options = request.get('options')
                    
                    return await self.fetch_videos_by_query(platform, query, max_results, options)
                except Exception as e:
                    self.logger.error(f"Batch fetch failed for request {request}: {e}")
                    return []
        
        tasks = [fetch_with_semaphore(req) for req in requests]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Flatten results
        all_videos = []
        for result in results:
            if isinstance(result, list):
                all_videos.extend(result)
        
        return all_videos