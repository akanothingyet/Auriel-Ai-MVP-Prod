"""
Integration & Collaboration System
==================================

Complete integration system for viral clip exports featuring:
- Intelligent download management with organization
- Social platform sharing capabilities
- Real-time team collaboration workflows
- Version control and approval processes
- Asset library and project management
- Performance tracking and analytics
- Cloud sync and backup systems

This system creates a seamless collaborative environment where teams
can work together to create and optimize viral content.
"""

import asyncio
import logging
import json
import time
import shutil
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Callable
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
import uuid
import zipfile
import hashlib
from collections import defaultdict, deque
import threading
import sqlite3

# Internal imports
from .viral_clip_export_system import (
    ViralClipExportSystem, ViralExportJob, get_viral_clip_export_system
)
from .batch_viral_export_system import (
    BatchViralExportSystem, get_batch_viral_export_system
)
from .platform_preview_system import (
    PlatformPreviewSystem, get_platform_preview_system
)

logger = logging.getLogger(__name__)


class ShareStatus(Enum):
    """Status of social media sharing."""
    QUEUED = "queued"
    UPLOADING = "uploading"
    PUBLISHED = "published"
    FAILED = "failed"
    SCHEDULED = "scheduled"


class CollaborationRole(Enum):
    """Roles in collaboration workflow."""
    OWNER = "owner"
    ADMIN = "admin"
    EDITOR = "editor"
    REVIEWER = "reviewer"
    VIEWER = "viewer"


class ApprovalStatus(Enum):
    """Approval status for collaborative projects."""
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    CHANGES_REQUESTED = "changes_requested"
    APPROVED = "approved"
    REJECTED = "rejected"
    PUBLISHED = "published"


@dataclass
class DownloadPackage:
    """Package of exported content for download."""
    package_id: str
    package_name: str
    created_by: str
    created_at: datetime
    
    # Content organization
    video_files: List[Dict[str, str]]  # platform -> file_path
    thumbnail_files: List[Dict[str, str]]
    caption_files: List[Dict[str, str]]
    metadata_files: List[Dict[str, str]]
    
    # Package settings
    compression_level: str = "standard"  # low, standard, high
    include_previews: bool = True
    include_analytics: bool = True
    custom_folder_structure: bool = True
    
    # Download tracking
    download_count: int = 0
    last_downloaded: Optional[datetime] = None
    expiry_date: Optional[datetime] = None
    
    # File information
    total_size_mb: float = 0.0
    package_file_path: Optional[str] = None


@dataclass
class SocialShare:
    """Social media sharing configuration and status."""
    share_id: str
    platform: str
    video_file_path: str
    
    # Share content
    title: str
    description: str
    hashtags: List[str]
    thumbnail_path: Optional[str] = None
    
    # Scheduling
    scheduled_time: Optional[datetime] = None
    timezone: str = "UTC"
    
    # Status tracking
    status: ShareStatus = ShareStatus.QUEUED
    share_url: Optional[str] = None
    platform_post_id: Optional[str] = None
    error_message: Optional[str] = None
    
    # Performance tracking
    views: int = 0
    likes: int = 0
    shares: int = 0
    comments: int = 0
    engagement_rate: float = 0.0
    
    # Metadata
    shared_by: str = ""
    shared_at: Optional[datetime] = None


@dataclass
class CollaborationProject:
    """Collaborative project with team management."""
    project_id: str
    project_name: str
    description: str
    created_by: str
    created_at: datetime
    
    # Team management
    team_members: Dict[str, CollaborationRole] = field(default_factory=dict)
    pending_invitations: List[Dict[str, Any]] = field(default_factory=list)
    
    # Content organization
    video_assets: List[str] = field(default_factory=list)  # video file paths
    export_jobs: List[str] = field(default_factory=list)   # viral export job IDs
    shared_content: List[str] = field(default_factory=list) # share IDs
    
    # Workflow management
    approval_workflow: Dict[str, Any] = field(default_factory=dict)
    current_approval_status: ApprovalStatus = ApprovalStatus.DRAFT
    approval_history: List[Dict[str, Any]] = field(default_factory=list)
    
    # Communication
    comments: List[Dict[str, Any]] = field(default_factory=list)
    activity_feed: List[Dict[str, Any]] = field(default_factory=list)
    
    # Project settings
    settings: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)


@dataclass
class TeamMember:
    """Team member information."""
    user_id: str
    name: str
    email: str
    role: CollaborationRole
    
    # Permissions
    can_upload: bool = True
    can_edit: bool = True
    can_approve: bool = False
    can_publish: bool = False
    can_invite: bool = False
    
    # Activity tracking
    last_active: Optional[datetime] = None
    contributions: Dict[str, int] = field(default_factory=dict)  # activity_type -> count
    
    # Preferences
    notification_preferences: Dict[str, bool] = field(default_factory=dict)
    timezone: str = "UTC"


class DownloadManager:
    """Intelligent download management system."""
    
    def __init__(self, downloads_directory: Optional[str] = None):
        """Initialize download manager."""
        self.downloads_dir = Path(downloads_directory) if downloads_directory else Path.cwd() / "auriel_downloads"
        self.downloads_dir.mkdir(parents=True, exist_ok=True)
        
        # Create organized subdirectories
        (self.downloads_dir / "packages").mkdir(exist_ok=True)
        (self.downloads_dir / "individual").mkdir(exist_ok=True)
        (self.downloads_dir / "temp").mkdir(exist_ok=True)
        
        # Package management
        self.download_packages: Dict[str, DownloadPackage] = {}
        self.download_history: List[Dict[str, Any]] = []
        
        # Cleanup settings
        self.auto_cleanup_days = 30
        self.max_package_size_gb = 5.0
        
        logger.info(f"Download Manager initialized: {self.downloads_dir}")
    
    async def create_download_package(self,
                                    package_name: str,
                                    viral_export_jobs: List[str],
                                    created_by: str,
                                    platforms: Optional[List[str]] = None,
                                    custom_settings: Optional[Dict[str, Any]] = None) -> str:
        """Create organized download package."""
        package_id = f"pkg_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        logger.info(f"📦 Creating download package: {package_name}")
        logger.info(f"Export jobs: {len(viral_export_jobs)}")
        
        try:
            # Get viral export system
            viral_system = get_viral_clip_export_system()
            
            # Collect files from export jobs
            video_files = []
            thumbnail_files = []
            caption_files = []
            metadata_files = []
            total_size = 0.0
            
            for job_id in viral_export_jobs:
                job_status = viral_system.get_viral_export_status(job_id)
                if not job_status:
                    continue
                
                base_status = job_status.get('base_export_status', {})
                
                # Collect video files
                if base_status.get('output_path'):
                    platform = base_status.get('platform', 'unknown')
                    if not platforms or platform in platforms:
                        video_files.append({
                            'platform': platform,
                            'file_path': base_status['output_path'],
                            'job_id': job_id
                        })
                        
                        # Add to total size
                        try:
                            size_mb = Path(base_status['output_path']).stat().st_size / (1024 * 1024)
                            total_size += size_mb
                        except:
                            pass
                
                # Collect thumbnails
                if base_status.get('thumbnail_path'):
                    thumbnail_files.append({
                        'platform': base_status.get('platform', 'unknown'),
                        'file_path': base_status['thumbnail_path'],
                        'job_id': job_id
                    })
                
                # Collect captions
                if base_status.get('captions_path'):
                    caption_files.append({
                        'platform': base_status.get('platform', 'unknown'),
                        'file_path': base_status['captions_path'],
                        'job_id': job_id
                    })
            
            # Create package metadata
            package = DownloadPackage(
                package_id=package_id,
                package_name=package_name,
                created_by=created_by,
                created_at=datetime.now(),
                video_files=video_files,
                thumbnail_files=thumbnail_files,
                caption_files=caption_files,
                metadata_files=metadata_files,
                total_size_mb=total_size,
                expiry_date=datetime.now() + timedelta(days=self.auto_cleanup_days)
            )
            
            # Apply custom settings
            if custom_settings:
                if 'compression_level' in custom_settings:
                    package.compression_level = custom_settings['compression_level']
                if 'include_previews' in custom_settings:
                    package.include_previews = custom_settings['include_previews']
                if 'include_analytics' in custom_settings:
                    package.include_analytics = custom_settings['include_analytics']
            
            # Create physical package
            await self._create_physical_package(package)
            
            # Store package
            self.download_packages[package_id] = package
            
            logger.info(f"✅ Created download package {package_id}")
            logger.info(f"Total size: {total_size:.1f}MB, Files: {len(video_files)}")
            
            return package_id
            
        except Exception as e:
            logger.error(f"Failed to create download package: {e}")
            raise
    
    async def _create_physical_package(self, package: DownloadPackage):
        """Create the actual zip package file."""
        package_path = self.downloads_dir / "packages" / f"{package.package_id}.zip"
        temp_dir = self.downloads_dir / "temp" / package.package_id
        
        try:
            # Create temporary directory
            temp_dir.mkdir(parents=True, exist_ok=True)
            
            # Organize files in structured folders
            if package.custom_folder_structure:
                await self._create_structured_folders(temp_dir, package)
            else:
                await self._create_simple_folders(temp_dir, package)
            
            # Create metadata file
            await self._create_package_metadata(temp_dir, package)
            
            # Create zip package
            with zipfile.ZipFile(package_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in temp_dir.rglob('*'):
                    if file_path.is_file():
                        arcname = file_path.relative_to(temp_dir)
                        zipf.write(file_path, arcname)
            
            # Update package with file path
            package.package_file_path = str(package_path)
            
            # Cleanup temp directory
            shutil.rmtree(temp_dir, ignore_errors=True)
            
            logger.info(f"📁 Created package file: {package_path}")
            
        except Exception as e:
            logger.error(f"Failed to create physical package: {e}")
            # Cleanup on failure
            if temp_dir.exists():
                shutil.rmtree(temp_dir, ignore_errors=True)
            if package_path.exists():
                package_path.unlink()
            raise
    
    async def _create_structured_folders(self, temp_dir: Path, package: DownloadPackage):
        """Create organized folder structure."""
        # Create platform-specific folders
        platforms = set()
        
        # Organize video files
        videos_dir = temp_dir / "videos"
        for video_file in package.video_files:
            platform = video_file['platform']
            platforms.add(platform)
            
            platform_dir = videos_dir / platform
            platform_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy file
            source_path = Path(video_file['file_path'])
            if source_path.exists():
                dest_path = platform_dir / source_path.name
                shutil.copy2(source_path, dest_path)
        
        # Organize thumbnails
        if package.thumbnail_files:
            thumbnails_dir = temp_dir / "thumbnails"
            for thumb_file in package.thumbnail_files:
                platform = thumb_file['platform']
                
                platform_dir = thumbnails_dir / platform
                platform_dir.mkdir(parents=True, exist_ok=True)
                
                # Copy file
                source_path = Path(thumb_file['file_path'])
                if source_path.exists():
                    dest_path = platform_dir / source_path.name
                    shutil.copy2(source_path, dest_path)
        
        # Organize captions
        if package.caption_files:
            captions_dir = temp_dir / "captions"
            for caption_file in package.caption_files:
                platform = caption_file['platform']
                
                platform_dir = captions_dir / platform
                platform_dir.mkdir(parents=True, exist_ok=True)
                
                # Copy file
                source_path = Path(caption_file['file_path'])
                if source_path.exists():
                    dest_path = platform_dir / source_path.name
                    shutil.copy2(source_path, dest_path)
    
    async def _create_simple_folders(self, temp_dir: Path, package: DownloadPackage):
        """Create simple flat folder structure."""
        # Copy all video files
        for video_file in package.video_files:
            source_path = Path(video_file['file_path'])
            if source_path.exists():
                platform = video_file['platform']
                dest_name = f"{platform}_{source_path.name}"
                dest_path = temp_dir / dest_name
                shutil.copy2(source_path, dest_path)
        
        # Copy thumbnails
        for thumb_file in package.thumbnail_files:
            source_path = Path(thumb_file['file_path'])
            if source_path.exists():
                platform = thumb_file['platform']
                dest_name = f"{platform}_thumb_{source_path.name}"
                dest_path = temp_dir / dest_name
                shutil.copy2(source_path, dest_path)
    
    async def _create_package_metadata(self, temp_dir: Path, package: DownloadPackage):
        """Create package metadata file."""
        metadata = {
            'package_info': {
                'package_id': package.package_id,
                'package_name': package.package_name,
                'created_by': package.created_by,
                'created_at': package.created_at.isoformat(),
                'total_size_mb': package.total_size_mb
            },
            'contents': {
                'video_files': len(package.video_files),
                'thumbnail_files': len(package.thumbnail_files),
                'caption_files': len(package.caption_files),
                'platforms': list(set([vf['platform'] for vf in package.video_files]))
            },
            'auriel_ai_info': {
                'generated_by': 'Auriel AI Viral Clip Export System',
                'export_version': '1.0.0',
                'website': 'https://auriel.ai',
                'documentation': 'See README.md for usage instructions'
            }
        }
        
        # Save metadata
        metadata_path = temp_dir / "package_info.json"
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        # Create README
        readme_content = f"""# {package.package_name}
        
## Package Information
- Created: {package.created_at.strftime('%Y-%m-%d %H:%M:%S')}
- Created by: {package.created_by}
- Total files: {len(package.video_files)} videos, {len(package.thumbnail_files)} thumbnails

## Contents
This package contains viral clips optimized by Auriel AI for multiple social media platforms.

### Video Files
- Optimized for each platform's algorithm
- AI-enhanced for maximum viral potential
- Professional quality encoding

### Thumbnails
- Platform-optimized aspect ratios
- High-quality preview images
- Perfect for social media posting

## Usage
1. Extract all files to your desired location
2. Upload videos to respective social media platforms
3. Use provided thumbnails as post images
4. Follow platform-specific optimization recommendations

## Support
For support and more information, visit: https://auriel.ai
"""
        
        readme_path = temp_dir / "README.md"
        with open(readme_path, 'w') as f:
            f.write(readme_content)
    
    def get_download_package(self, package_id: str) -> Optional[Dict[str, Any]]:
        """Get download package information."""
        if package_id not in self.download_packages:
            return None
        
        package = self.download_packages[package_id]
        
        return {
            'package_id': package.package_id,
            'package_name': package.package_name,
            'created_by': package.created_by,
            'created_at': package.created_at.isoformat(),
            'expiry_date': package.expiry_date.isoformat() if package.expiry_date else None,
            'total_size_mb': package.total_size_mb,
            'download_count': package.download_count,
            'last_downloaded': package.last_downloaded.isoformat() if package.last_downloaded else None,
            'contents': {
                'video_files': len(package.video_files),
                'thumbnail_files': len(package.thumbnail_files),
                'caption_files': len(package.caption_files),
                'platforms': list(set([vf['platform'] for vf in package.video_files]))
            },
            'settings': {
                'compression_level': package.compression_level,
                'include_previews': package.include_previews,
                'include_analytics': package.include_analytics
            },
            'download_ready': package.package_file_path is not None and Path(package.package_file_path).exists()
        }
    
    def download_package(self, package_id: str) -> Optional[str]:
        """Get download path for package."""
        if package_id not in self.download_packages:
            return None
        
        package = self.download_packages[package_id]
        
        if package.package_file_path and Path(package.package_file_path).exists():
            # Update download tracking
            package.download_count += 1
            package.last_downloaded = datetime.now()
            
            # Log download
            self.download_history.append({
                'package_id': package_id,
                'downloaded_at': datetime.now().isoformat(),
                'package_name': package.package_name
            })
            
            logger.info(f"📥 Package downloaded: {package_id}")
            return package.package_file_path
        
        return None
    
    def cleanup_expired_packages(self):
        """Clean up expired download packages."""
        now = datetime.now()
        expired_packages = []
        
        for package_id, package in self.download_packages.items():
            if package.expiry_date and now > package.expiry_date:
                expired_packages.append(package_id)
        
        for package_id in expired_packages:
            package = self.download_packages[package_id]
            
            # Remove physical file
            if package.package_file_path and Path(package.package_file_path).exists():
                Path(package.package_file_path).unlink()
            
            # Remove from tracking
            del self.download_packages[package_id]
            
            logger.info(f"🗑️ Cleaned up expired package: {package_id}")
        
        return len(expired_packages)


class SocialSharingManager:
    """Social media sharing and publishing system."""
    
    def __init__(self):
        """Initialize social sharing manager."""
        self.shares: Dict[str, SocialShare] = {}
        self.share_history: List[Dict[str, Any]] = []
        self.platform_configs: Dict[str, Dict[str, Any]] = {}
        
        # Initialize platform configurations
        self._initialize_platform_configs()
        
        logger.info("Social Sharing Manager initialized")
    
    def _initialize_platform_configs(self):
        """Initialize platform-specific sharing configurations."""
        self.platform_configs = {
            'tiktok': {
                'max_title_length': 150,
                'max_hashtags': 100,
                'supports_scheduling': True,
                'video_requirements': {
                    'max_duration': 180,
                    'aspect_ratio': '9:16',
                    'max_file_size_mb': 287
                }
            },
            'instagram_reels': {
                'max_title_length': 125,
                'max_hashtags': 30,
                'supports_scheduling': True,
                'video_requirements': {
                    'max_duration': 90,
                    'aspect_ratio': '9:16',
                    'max_file_size_mb': 100
                }
            },
            'youtube_shorts': {
                'max_title_length': 100,
                'max_hashtags': 15,
                'supports_scheduling': True,
                'video_requirements': {
                    'max_duration': 60,
                    'aspect_ratio': '9:16',
                    'max_file_size_mb': 256
                }
            }
        }
    
    async def create_social_share(self,
                                video_file_path: str,
                                platform: str,
                                title: str,
                                description: str,
                                hashtags: List[str],
                                shared_by: str,
                                scheduled_time: Optional[datetime] = None) -> str:
        """Create social media share."""
        share_id = f"share_{platform}_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        logger.info(f"📱 Creating social share for {platform}")
        logger.info(f"Title: {title[:50]}...")
        
        try:
            # Validate platform
            if platform not in self.platform_configs:
                raise ValueError(f"Unsupported platform: {platform}")
            
            platform_config = self.platform_configs[platform]
            
            # Validate content
            if len(title) > platform_config['max_title_length']:
                title = title[:platform_config['max_title_length']-3] + "..."
                logger.warning(f"Title truncated for {platform}")
            
            if len(hashtags) > platform_config['max_hashtags']:
                hashtags = hashtags[:platform_config['max_hashtags']]
                logger.warning(f"Hashtags limited for {platform}")
            
            # Create share
            share = SocialShare(
                share_id=share_id,
                platform=platform,
                video_file_path=video_file_path,
                title=title,
                description=description,
                hashtags=hashtags,
                scheduled_time=scheduled_time,
                shared_by=shared_by
            )
            
            # Set status based on scheduling
            if scheduled_time:
                share.status = ShareStatus.SCHEDULED
            else:
                share.status = ShareStatus.QUEUED
                # In production, would trigger immediate upload
                await self._process_share_upload(share)
            
            # Store share
            self.shares[share_id] = share
            
            logger.info(f"✅ Created social share {share_id}")
            return share_id
            
        except Exception as e:
            logger.error(f"Failed to create social share: {e}")
            raise
    
    async def _process_share_upload(self, share: SocialShare):
        """Process share upload to platform."""
        share.status = ShareStatus.UPLOADING
        
        try:
            # Mock upload process
            await asyncio.sleep(2)  # Simulate upload time
            
            # Mock successful upload
            share.status = ShareStatus.PUBLISHED
            share.shared_at = datetime.now()
            share.share_url = f"https://{share.platform}.com/post/{share.share_id}"
            share.platform_post_id = f"post_{uuid.uuid4().hex[:8]}"
            
            # Add to history
            self.share_history.append({
                'share_id': share.share_id,
                'platform': share.platform,
                'title': share.title,
                'shared_at': share.shared_at.isoformat(),
                'status': 'published'
            })
            
            logger.info(f"📤 Share uploaded successfully: {share.share_id}")
            
        except Exception as e:
            share.status = ShareStatus.FAILED
            share.error_message = str(e)
            logger.error(f"Share upload failed: {e}")
    
    def get_share_status(self, share_id: str) -> Optional[Dict[str, Any]]:
        """Get social share status."""
        if share_id not in self.shares:
            return None
        
        share = self.shares[share_id]
        
        return {
            'share_id': share.share_id,
            'platform': share.platform,
            'title': share.title,
            'description': share.description,
            'hashtags': share.hashtags,
            'status': share.status.value,
            'scheduled_time': share.scheduled_time.isoformat() if share.scheduled_time else None,
            'shared_at': share.shared_at.isoformat() if share.shared_at else None,
            'share_url': share.share_url,
            'platform_post_id': share.platform_post_id,
            'error_message': share.error_message,
            'performance': {
                'views': share.views,
                'likes': share.likes,
                'shares': share.shares,
                'comments': share.comments,
                'engagement_rate': share.engagement_rate
            },
            'shared_by': share.shared_by
        }
    
    def update_share_performance(self, share_id: str, performance_data: Dict[str, int]):
        """Update share performance metrics."""
        if share_id not in self.shares:
            return False
        
        share = self.shares[share_id]
        
        # Update metrics
        share.views = performance_data.get('views', share.views)
        share.likes = performance_data.get('likes', share.likes)
        share.shares = performance_data.get('shares', share.shares)
        share.comments = performance_data.get('comments', share.comments)
        
        # Calculate engagement rate
        if share.views > 0:
            total_engagement = share.likes + share.shares + share.comments
            share.engagement_rate = total_engagement / share.views
        
        logger.info(f"📊 Updated performance for share {share_id}")
        return True
    
    def get_platform_requirements(self, platform: str) -> Optional[Dict[str, Any]]:
        """Get platform-specific requirements."""
        return self.platform_configs.get(platform)


class CollaborationManager:
    """Team collaboration and project management system."""
    
    def __init__(self, database_path: Optional[str] = None):
        """Initialize collaboration manager."""
        self.db_path = database_path or "auriel_collaboration.db"
        self.projects: Dict[str, CollaborationProject] = {}
        self.team_members: Dict[str, TeamMember] = {}
        
        # Initialize database
        self._initialize_database()
        
        # Real-time communication
        self.activity_callbacks: Dict[str, List[Callable]] = defaultdict(list)
        self.notification_queue: deque = deque(maxlen=1000)
        
        logger.info("Collaboration Manager initialized")
    
    def _initialize_database(self):
        """Initialize SQLite database for persistence."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create tables
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS projects (
                    project_id TEXT PRIMARY KEY,
                    project_data TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS team_members (
                    user_id TEXT PRIMARY KEY,
                    member_data TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS project_activity (
                    activity_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    activity_type TEXT NOT NULL,
                    activity_data TEXT NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            conn.close()
            
            logger.info("Database initialized successfully")
            
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
    
    async def create_project(self,
                           project_name: str,
                           description: str,
                           created_by: str,
                           initial_team_members: Optional[List[Dict[str, Any]]] = None) -> str:
        """Create new collaboration project."""
        project_id = f"proj_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        logger.info(f"🎯 Creating collaboration project: {project_name}")
        logger.info(f"Created by: {created_by}")
        
        try:
            # Create project
            project = CollaborationProject(
                project_id=project_id,
                project_name=project_name,
                description=description,
                created_by=created_by,
                created_at=datetime.now()
            )
            
            # Add creator as owner
            project.team_members[created_by] = CollaborationRole.OWNER
            
            # Add initial team members
            if initial_team_members:
                for member_info in initial_team_members:
                    user_id = member_info['user_id']
                    role = CollaborationRole(member_info.get('role', 'editor'))
                    project.team_members[user_id] = role
            
            # Set up default approval workflow
            project.approval_workflow = {
                'require_approval': True,
                'approvers': [created_by],
                'approval_threshold': 1,
                'auto_approve_owner': True
            }
            
            # Store project
            self.projects[project_id] = project
            await self._save_project_to_db(project)
            
            # Log activity
            await self._log_activity(project_id, created_by, 'project_created', {
                'project_name': project_name,
                'description': description
            })
            
            logger.info(f"✅ Created project {project_id}")
            return project_id
            
        except Exception as e:
            logger.error(f"Failed to create project: {e}")
            raise
    
    async def add_team_member(self,
                            project_id: str,
                            user_id: str,
                            name: str,
                            email: str,
                            role: CollaborationRole,
                            invited_by: str) -> bool:
        """Add team member to project."""
        if project_id not in self.projects:
            return False
        
        project = self.projects[project_id]
        
        # Check if inviter has permission
        inviter_role = project.team_members.get(invited_by)
        if inviter_role not in [CollaborationRole.OWNER, CollaborationRole.ADMIN]:
            logger.warning(f"User {invited_by} lacks permission to invite members")
            return False
        
        try:
            # Create team member
            member = TeamMember(
                user_id=user_id,
                name=name,
                email=email,
                role=role
            )
            
            # Set permissions based on role
            if role == CollaborationRole.OWNER:
                member.can_approve = True
                member.can_publish = True
                member.can_invite = True
            elif role == CollaborationRole.ADMIN:
                member.can_approve = True
                member.can_invite = True
            elif role == CollaborationRole.EDITOR:
                member.can_edit = True
            elif role == CollaborationRole.REVIEWER:
                member.can_edit = False
                member.can_upload = False
            elif role == CollaborationRole.VIEWER:
                member.can_edit = False
                member.can_upload = False
            
            # Add to project
            project.team_members[user_id] = role
            self.team_members[user_id] = member
            
            # Save changes
            await self._save_project_to_db(project)
            await self._save_member_to_db(member)
            
            # Log activity
            await self._log_activity(project_id, invited_by, 'member_added', {
                'new_member': user_id,
                'name': name,
                'role': role.value
            })
            
            logger.info(f"👥 Added team member {name} to project {project_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add team member: {e}")
            return False
    
    async def submit_for_approval(self,
                                project_id: str,
                                content_type: str,
                                content_id: str,
                                submitted_by: str,
                                notes: Optional[str] = None) -> bool:
        """Submit content for approval."""
        if project_id not in self.projects:
            return False
        
        project = self.projects[project_id]
        
        try:
            # Create approval request
            approval_request = {
                'request_id': f"approval_{int(time.time())}_{uuid.uuid4().hex[:8]}",
                'content_type': content_type,
                'content_id': content_id,
                'submitted_by': submitted_by,
                'submitted_at': datetime.now().isoformat(),
                'status': 'pending',
                'notes': notes,
                'approvals': [],
                'rejections': []
            }
            
            # Add to project approval history
            project.approval_history.append(approval_request)
            project.current_approval_status = ApprovalStatus.PENDING_REVIEW
            
            # Save project
            await self._save_project_to_db(project)
            
            # Notify approvers
            approvers = project.approval_workflow.get('approvers', [])
            for approver_id in approvers:
                await self._send_notification(approver_id, {
                    'type': 'approval_request',
                    'project_id': project_id,
                    'content_type': content_type,
                    'submitted_by': submitted_by,
                    'request_id': approval_request['request_id']
                })
            
            # Log activity
            await self._log_activity(project_id, submitted_by, 'approval_requested', {
                'content_type': content_type,
                'content_id': content_id,
                'request_id': approval_request['request_id']
            })
            
            logger.info(f"📋 Submitted for approval: {content_type} {content_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to submit for approval: {e}")
            return False
    
    async def approve_content(self,
                            project_id: str,
                            request_id: str,
                            approver_id: str,
                            approved: bool,
                            feedback: Optional[str] = None) -> bool:
        """Approve or reject content."""
        if project_id not in self.projects:
            return False
        
        project = self.projects[project_id]
        
        # Check if user can approve
        approver_role = project.team_members.get(approver_id)
        if approver_role not in [CollaborationRole.OWNER, CollaborationRole.ADMIN]:
            logger.warning(f"User {approver_id} lacks approval permission")
            return False
        
        try:
            # Find approval request
            approval_request = None
            for request in project.approval_history:
                if request['request_id'] == request_id:
                    approval_request = request
                    break
            
            if not approval_request:
                return False
            
            # Record approval/rejection
            decision = {
                'approver_id': approver_id,
                'approved': approved,
                'feedback': feedback,
                'timestamp': datetime.now().isoformat()
            }
            
            if approved:
                approval_request['approvals'].append(decision)
            else:
                approval_request['rejections'].append(decision)
            
            # Check if approval threshold met
            workflow = project.approval_workflow
            required_approvals = workflow.get('approval_threshold', 1)
            
            if len(approval_request['approvals']) >= required_approvals:
                approval_request['status'] = 'approved'
                project.current_approval_status = ApprovalStatus.APPROVED
            elif len(approval_request['rejections']) > 0:
                approval_request['status'] = 'rejected'
                project.current_approval_status = ApprovalStatus.REJECTED
            
            # Save project
            await self._save_project_to_db(project)
            
            # Notify submitter
            await self._send_notification(approval_request['submitted_by'], {
                'type': 'approval_decision',
                'project_id': project_id,
                'request_id': request_id,
                'approved': approved,
                'approver': approver_id,
                'feedback': feedback
            })
            
            # Log activity
            await self._log_activity(project_id, approver_id, 'approval_decision', {
                'request_id': request_id,
                'approved': approved,
                'feedback': feedback
            })
            
            action = "approved" if approved else "rejected"
            logger.info(f"✅ Content {action} by {approver_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to process approval: {e}")
            return False
    
    async def add_comment(self,
                        project_id: str,
                        user_id: str,
                        comment_text: str,
                        content_id: Optional[str] = None) -> str:
        """Add comment to project."""
        if project_id not in self.projects:
            raise ValueError(f"Project {project_id} not found")
        
        project = self.projects[project_id]
        comment_id = f"comment_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        comment = {
            'comment_id': comment_id,
            'user_id': user_id,
            'comment_text': comment_text,
            'content_id': content_id,
            'timestamp': datetime.now().isoformat(),
            'replies': []
        }
        
        project.comments.append(comment)
        await self._save_project_to_db(project)
        
        # Log activity
        await self._log_activity(project_id, user_id, 'comment_added', {
            'comment_id': comment_id,
            'content_id': content_id
        })
        
        # Notify team members
        for member_id in project.team_members.keys():
            if member_id != user_id:
                await self._send_notification(member_id, {
                    'type': 'new_comment',
                    'project_id': project_id,
                    'comment_id': comment_id,
                    'user_id': user_id
                })
        
        logger.info(f"💬 Added comment to project {project_id}")
        return comment_id
    
    async def _save_project_to_db(self, project: CollaborationProject):
        """Save project to database."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO projects (project_id, project_data, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            ''', (project.project_id, json.dumps(asdict(project), default=str)))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to save project to database: {e}")
    
    async def _save_member_to_db(self, member: TeamMember):
        """Save team member to database."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO team_members (user_id, member_data, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            ''', (member.user_id, json.dumps(asdict(member), default=str)))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to save member to database: {e}")
    
    async def _log_activity(self, project_id: str, user_id: str, activity_type: str, activity_data: Dict[str, Any]):
        """Log project activity."""
        try:
            activity_id = f"activity_{int(time.time())}_{uuid.uuid4().hex[:8]}"
            
            # Add to project activity feed
            if project_id in self.projects:
                activity_entry = {
                    'activity_id': activity_id,
                    'user_id': user_id,
                    'activity_type': activity_type,
                    'activity_data': activity_data,
                    'timestamp': datetime.now().isoformat()
                }
                self.projects[project_id].activity_feed.append(activity_entry)
            
            # Save to database
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO project_activity (activity_id, project_id, user_id, activity_type, activity_data)
                VALUES (?, ?, ?, ?, ?)
            ''', (activity_id, project_id, user_id, activity_type, json.dumps(activity_data)))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Failed to log activity: {e}")
    
    async def _send_notification(self, user_id: str, notification_data: Dict[str, Any]):
        """Send notification to user."""
        notification = {
            'notification_id': f"notif_{int(time.time())}_{uuid.uuid4().hex[:8]}",
            'user_id': user_id,
            'timestamp': datetime.now().isoformat(),
            'data': notification_data,
            'read': False
        }
        
        self.notification_queue.append(notification)
        
        # Trigger callbacks for real-time notifications
        callbacks = self.activity_callbacks.get(user_id, [])
        for callback in callbacks:
            try:
                await callback(notification)
            except Exception as e:
                logger.error(f"Notification callback failed: {e}")
    
    def get_project_status(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive project status."""
        if project_id not in self.projects:
            return None
        
        project = self.projects[project_id]
        
        return {
            'project_id': project.project_id,
            'project_name': project.project_name,
            'description': project.description,
            'created_by': project.created_by,
            'created_at': project.created_at.isoformat(),
            'current_approval_status': project.current_approval_status.value,
            'team_members': {
                user_id: role.value 
                for user_id, role in project.team_members.items()
            },
            'content_stats': {
                'video_assets': len(project.video_assets),
                'export_jobs': len(project.export_jobs),
                'shared_content': len(project.shared_content)
            },
            'activity_stats': {
                'total_comments': len(project.comments),
                'approval_requests': len(project.approval_history),
                'recent_activity': len([
                    a for a in project.activity_feed 
                    if datetime.fromisoformat(a['timestamp']) > datetime.now() - timedelta(days=7)
                ])
            },
            'workflow': project.approval_workflow
        }


class IntegrationCollaborationSystem:
    """
    Complete integration and collaboration system combining all features.
    
    This system provides the complete collaborative workflow for viral
    content creation, from initial upload through final publication.
    """
    
    def __init__(self, working_directory: Optional[str] = None):
        """Initialize the integration collaboration system."""
        self.working_dir = Path(working_directory) if working_directory else Path.cwd() / "auriel_integration"
        self.working_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize subsystems
        self.download_manager = DownloadManager(str(self.working_dir / "downloads"))
        self.sharing_manager = SocialSharingManager()
        self.collaboration_manager = CollaborationManager(str(self.working_dir / "collaboration.db"))
        
        # Get other systems
        self.viral_export_system = get_viral_clip_export_system()
        self.batch_export_system = get_batch_viral_export_system()
        self.preview_system = get_platform_preview_system()
        
        # System coordination
        self.active_workflows: Dict[str, Dict[str, Any]] = {}
        
        logger.info("Integration & Collaboration System initialized")
        logger.info(f"Working directory: {self.working_dir}")
    
    async def create_complete_workflow(self,
                                     project_name: str,
                                     video_files: List[str],
                                     platforms: List[str],
                                     team_members: List[Dict[str, Any]],
                                     created_by: str) -> str:
        """Create complete collaborative workflow."""
        workflow_id = f"workflow_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        
        logger.info(f"🚀 Creating complete workflow: {project_name}")
        logger.info(f"Videos: {len(video_files)}, Platforms: {platforms}")
        
        try:
            # Stage 1: Create collaboration project
            project_id = await self.collaboration_manager.create_project(
                project_name=project_name,
                description=f"Viral content creation workflow for {len(video_files)} videos",
                created_by=created_by,
                initial_team_members=team_members
            )
            
            # Stage 2: Generate previews for all videos
            preview_sessions = []
            for video_file in video_files:
                session_id = await self.preview_system.generate_comprehensive_preview(
                    video_path=video_file,
                    platforms=platforms,
                    customization_preset="viral_optimized"
                )
                preview_sessions.append(session_id)
            
            # Stage 3: Create batch export jobs (pending approval)
            export_configs = []
            for video_file in video_files:
                for platform in platforms:
                    export_configs.append({
                        'source_video_path': video_file,
                        'platforms': [platform],
                        'start_time': 0.0,
                        'duration': 30.0,  # Default duration
                        'user_id': created_by
                    })
            
            batch_id = await self.batch_export_system.submit_batch_export(
                batch_name=f"{project_name} - Viral Exports",
                jobs_config=export_configs,
                created_by=created_by
            )
            
            # Stage 4: Create workflow tracking
            workflow = {
                'workflow_id': workflow_id,
                'project_id': project_id,
                'batch_export_id': batch_id,
                'preview_sessions': preview_sessions,
                'created_by': created_by,
                'created_at': datetime.now().isoformat(),
                'status': 'in_progress',
                'stages': {
                    'project_created': True,
                    'previews_generated': True,
                    'exports_queued': True,
                    'team_notified': False,
                    'approved': False,
                    'published': False
                }
            }
            
            self.active_workflows[workflow_id] = workflow
            
            # Stage 5: Notify team members
            await self._notify_workflow_created(workflow, team_members)
            workflow['stages']['team_notified'] = True
            
            logger.info(f"✅ Created complete workflow {workflow_id}")
            return workflow_id
            
        except Exception as e:
            logger.error(f"Failed to create complete workflow: {e}")
            raise
    
    async def _notify_workflow_created(self, workflow: Dict[str, Any], team_members: List[Dict[str, Any]]):
        """Notify team members about new workflow."""
        for member in team_members:
            user_id = member['user_id']
            
            # Send notification through collaboration manager
            await self.collaboration_manager._send_notification(user_id, {
                'type': 'workflow_created',
                'workflow_id': workflow['workflow_id'],
                'project_id': workflow['project_id'],
                'created_by': workflow['created_by'],
                'message': f'New workflow created: {workflow["workflow_id"]}'
            })
    
    async def approve_and_export(self, workflow_id: str, approver_id: str) -> bool:
        """Approve workflow and start exports."""
        if workflow_id not in self.active_workflows:
            return False
        
        workflow = self.active_workflows[workflow_id]
        
        try:
            # Submit for approval in collaboration system
            approved = await self.collaboration_manager.approve_content(
                project_id=workflow['project_id'],
                request_id=workflow_id,
                approver_id=approver_id,
                approved=True,
                feedback="Workflow approved for export"
            )
            
            if approved:
                workflow['stages']['approved'] = True
                workflow['status'] = 'approved'
                
                logger.info(f"✅ Workflow {workflow_id} approved and exports started")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to approve workflow: {e}")
            return False
    
    async def create_final_package(self, workflow_id: str, package_name: Optional[str] = None) -> Optional[str]:
        """Create final download package for workflow."""
        if workflow_id not in self.active_workflows:
            return None
        
        workflow = self.active_workflows[workflow_id]
        
        try:
            # Get batch export status
            batch_status = self.batch_export_system.get_batch_status(workflow['batch_export_id'])
            if not batch_status or batch_status['status'] != 'completed':
                logger.warning(f"Batch exports not completed for workflow {workflow_id}")
                return None
            
            # Extract completed export jobs
            completed_jobs = [
                job['viral_export_id'] 
                for job in batch_status['jobs'] 
                if job['status'] == 'completed' and job['viral_export_id']
            ]
            
            if not completed_jobs:
                logger.warning(f"No completed exports found for workflow {workflow_id}")
                return None
            
            # Create download package
            package_name = package_name or f"Workflow_{workflow_id}_Complete"
            package_id = await self.download_manager.create_download_package(
                package_name=package_name,
                viral_export_jobs=completed_jobs,
                created_by=workflow['created_by'],
                custom_settings={
                    'compression_level': 'high',
                    'include_previews': True,
                    'include_analytics': True,
                    'custom_folder_structure': True
                }
            )
            
            # Update workflow
            workflow['final_package_id'] = package_id
            workflow['stages']['package_created'] = True
            workflow['status'] = 'completed'
            
            logger.info(f"📦 Created final package {package_id} for workflow {workflow_id}")
            return package_id
            
        except Exception as e:
            logger.error(f"Failed to create final package: {e}")
            return None
    
    def get_workflow_status(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive workflow status."""
        if workflow_id not in self.active_workflows:
            return None
        
        workflow = self.active_workflows[workflow_id]
        
        # Get subsystem statuses
        project_status = self.collaboration_manager.get_project_status(workflow['project_id'])
        batch_status = self.batch_export_system.get_batch_status(workflow['batch_export_id'])
        
        # Get preview statuses
        preview_statuses = []
        for session_id in workflow['preview_sessions']:
            session_status = self.preview_system.get_preview_session(session_id)
            if session_status:
                preview_statuses.append(session_status)
        
        # Get package status if available
        package_status = None
        if 'final_package_id' in workflow:
            package_status = self.download_manager.get_download_package(workflow['final_package_id'])
        
        return {
            'workflow_id': workflow_id,
            'status': workflow['status'],
            'created_by': workflow['created_by'],
            'created_at': workflow['created_at'],
            'stages': workflow['stages'],
            'project_status': project_status,
            'batch_export_status': batch_status,
            'preview_sessions': len(preview_statuses),
            'package_status': package_status,
            'subsystem_health': {
                'collaboration_active': self.collaboration_manager is not None,
                'downloads_active': self.download_manager is not None,
                'sharing_active': self.sharing_manager is not None,
                'exports_active': self.viral_export_system is not None
            }
        }
    
    def get_system_overview(self) -> Dict[str, Any]:
        """Get comprehensive system overview."""
        return {
            'active_workflows': len(self.active_workflows),
            'subsystems': {
                'download_manager': {
                    'active_packages': len(self.download_manager.download_packages),
                    'total_downloads': len(self.download_manager.download_history)
                },
                'sharing_manager': {
                    'active_shares': len(self.sharing_manager.shares),
                    'share_history': len(self.sharing_manager.share_history)
                },
                'collaboration_manager': {
                    'active_projects': len(self.collaboration_manager.projects),
                    'team_members': len(self.collaboration_manager.team_members)
                }
            },
            'integration_status': {
                'viral_export_system': self.viral_export_system is not None,
                'batch_export_system': self.batch_export_system is not None,
                'preview_system': self.preview_system is not None
            },
            'working_directory': str(self.working_dir)
        }


# Global integration system instance
_integration_system_instance = None

def get_integration_collaboration_system() -> IntegrationCollaborationSystem:
    """Get the global integration collaboration system instance."""
    global _integration_system_instance
    if _integration_system_instance is None:
        _integration_system_instance = IntegrationCollaborationSystem()
    return _integration_system_instance