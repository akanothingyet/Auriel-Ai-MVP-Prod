"""
Enhanced Directus Client for Auriel AI
Comprehensive CMS integration with video project management
"""

import os
import requests
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import json
import asyncio

logger = logging.getLogger(__name__)

class EnhancedDirectusClient:
    def __init__(self, url: str = None, email: str = None, password: str = None, token: str = None):
        self.base_url = url or os.getenv('DIRECTUS_URL', 'http://localhost:8055')
        self.email = email or os.getenv('ADMIN_EMAIL')
        self.password = password or os.getenv('ADMIN_PASSWORD')
        self.access_token = token or os.getenv('DIRECTUS_TOKEN')
        
        # Validate that credentials are provided
        if not self.access_token and (not self.email or not self.password):
            raise ValueError(
                "Directus credentials not configured. Please set DIRECTUS_TOKEN or "
                "both ADMIN_EMAIL and ADMIN_PASSWORD environment variables."
            )
        
        # Ensure base URL doesn't end with slash
        self.base_url = self.base_url.rstrip('/')
        
        # Initialize session
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
        
        # Authenticate if no token provided
        if not self.access_token:
            self._authenticate()
        else:
            self.session.headers['Authorization'] = f'Bearer {self.access_token}'
        
        logger.info("Enhanced Directus client initialized")
    
    def _authenticate(self) -> bool:
        """Authenticate with Directus and get access token"""
        try:
            auth_url = f"{self.base_url}/auth/login"
            auth_data = {
                "email": self.email,
                "password": self.password
            }
            
            response = self.session.post(auth_url, json=auth_data, timeout=10)
            response.raise_for_status()
            
            auth_result = response.json()
            self.access_token = auth_result.get('data', {}).get('access_token')
            
            if self.access_token:
                self.session.headers['Authorization'] = f'Bearer {self.access_token}'
                logger.info("Successfully authenticated with Directus")
                return True
            else:
                logger.error("No access token received from Directus")
                return False
                
        except Exception as e:
            logger.error(f"Directus authentication failed: {e}")
            return False
    
    def health_check(self) -> Dict[str, Any]:
        """Check Directus server health"""
        try:
            response = self.session.get(f"{self.base_url}/server/health", timeout=5)
            if response.status_code == 200:
                return {
                    'status': 'healthy',
                    'url': self.base_url,
                    'authenticated': bool(self.access_token)
                }
            else:
                return {
                    'status': 'unhealthy',
                    'error': f'HTTP {response.status_code}',
                    'url': self.base_url
                }
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'url': self.base_url
            }
    
    # Collection Management
    def setup_collections(self) -> bool:
        """Set up Auriel AI collections in Directus"""
        collections = [
            {
                'collection': 'auriel_video_projects',
                'meta': {
                    'collection': 'auriel_video_projects',
                    'icon': 'video_library',
                    'note': 'Auriel AI Video Projects',
                    'display_template': '{{title}}',
                    'color': '#6366F1'
                },
                'fields': [
                    {
                        'field': 'id',
                        'type': 'uuid',
                        'meta': {'hidden': True, 'readonly': True, 'interface': 'input-readonly'},
                        'schema': {'is_primary_key': True}
                    },
                    {
                        'field': 'title',
                        'type': 'string',
                        'meta': {'interface': 'input', 'options': {'placeholder': 'Video Title'}},
                        'schema': {'is_nullable': False}
                    },
                    {
                        'field': 'description',
                        'type': 'text',
                        'meta': {'interface': 'input-multiline'}
                    },
                    {
                        'field': 'original_filename',
                        'type': 'string',
                        'meta': {'interface': 'input', 'readonly': True}
                    },
                    {
                        'field': 'file_size',
                        'type': 'bigInteger',
                        'meta': {'interface': 'input', 'readonly': True}
                    },
                    {
                        'field': 'duration_seconds',
                        'type': 'integer',
                        'meta': {'interface': 'input', 'readonly': True}
                    },
                    {
                        'field': 'processing_status',
                        'type': 'string',
                        'meta': {
                            'interface': 'select-dropdown',
                            'options': {
                                'choices': [
                                    {'text': 'Pending', 'value': 'pending'},
                                    {'text': 'Processing', 'value': 'processing'},
                                    {'text': 'Completed', 'value': 'completed'},
                                    {'text': 'Failed', 'value': 'failed'}
                                ]
                            }
                        }
                    },
                    {
                        'field': 'target_platform',
                        'type': 'string',
                        'meta': {
                            'interface': 'select-dropdown',
                            'options': {
                                'choices': [
                                    {'text': 'All Platforms', 'value': 'all'},
                                    {'text': 'TikTok', 'value': 'tiktok'},
                                    {'text': 'YouTube Shorts', 'value': 'youtube_shorts'},
                                    {'text': 'Instagram Reels', 'value': 'instagram_reels'}
                                ]
                            }
                        }
                    },
                    {
                        'field': 'metadata',
                        'type': 'json',
                        'meta': {'interface': 'input-code', 'options': {'language': 'json'}}
                    }
                ]
            },
            {
                'collection': 'auriel_ai_analysis',
                'meta': {
                    'collection': 'auriel_ai_analysis',
                    'icon': 'psychology',
                    'note': 'AI Analysis Results',
                    'color': '#10B981'
                },
                'fields': [
                    {
                        'field': 'id',
                        'type': 'uuid',
                        'meta': {'hidden': True, 'readonly': True},
                        'schema': {'is_primary_key': True}
                    },
                    {
                        'field': 'video_project_id',
                        'type': 'uuid',
                        'meta': {
                            'interface': 'select-dropdown-m2o',
                            'options': {'template': '{{title}}'}
                        }
                    },
                    {
                        'field': 'analysis_type',
                        'type': 'string',
                        'meta': {'interface': 'input'}
                    },
                    {
                        'field': 'results',
                        'type': 'json',
                        'meta': {'interface': 'input-code', 'options': {'language': 'json'}}
                    },
                    {
                        'field': 'confidence_score',
                        'type': 'decimal',
                        'meta': {'interface': 'input'}
                    },
                    {
                        'field': 'processing_time_ms',
                        'type': 'integer',
                        'meta': {'interface': 'input'}
                    }
                ]
            },
            {
                'collection': 'auriel_generated_clips',
                'meta': {
                    'collection': 'auriel_generated_clips',
                    'icon': 'content_cut',
                    'note': 'AI Generated Clips',
                    'color': '#F59E0B'
                },
                'fields': [
                    {
                        'field': 'id',
                        'type': 'uuid',
                        'meta': {'hidden': True, 'readonly': True},
                        'schema': {'is_primary_key': True}
                    },
                    {
                        'field': 'video_project_id',
                        'type': 'uuid',
                        'meta': {
                            'interface': 'select-dropdown-m2o',
                            'options': {'template': '{{title}}'}
                        }
                    },
                    {
                        'field': 'clip_name',
                        'type': 'string',
                        'meta': {'interface': 'input'}
                    },
                    {
                        'field': 'start_time_seconds',
                        'type': 'integer',
                        'meta': {'interface': 'input'}
                    },
                    {
                        'field': 'end_time_seconds',
                        'type': 'integer',
                        'meta': {'interface': 'input'}
                    },
                    {
                        'field': 'viral_score',
                        'type': 'decimal',
                        'meta': {'interface': 'input', 'width': 'half'}
                    },
                    {
                        'field': 'platform_scores',
                        'type': 'json',
                        'meta': {'interface': 'input-code', 'options': {'language': 'json'}}
                    }
                ]
            }
        ]
        
        success_count = 0
        for collection_config in collections:
            try:
                # Create collection
                response = self.session.post(
                    f"{self.base_url}/collections",
                    json=collection_config,
                    timeout=10
                )
                
                if response.status_code in [200, 201]:
                    logger.info(f"Created collection: {collection_config['collection']}")
                    success_count += 1
                elif response.status_code == 409:
                    logger.info(f"Collection already exists: {collection_config['collection']}")
                    success_count += 1
                else:
                    logger.error(f"Failed to create collection {collection_config['collection']}: {response.text}")
                    
            except Exception as e:
                logger.error(f"Error creating collection {collection_config['collection']}: {e}")
        
        return success_count == len(collections)
    
    # Video Project Operations
    def create_video_project(self, project_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Create a new video project"""
        try:
            response = self.session.post(
                f"{self.base_url}/items/auriel_video_projects",
                json=project_data,
                timeout=10
            )
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Created video project in Directus: {result.get('data', {}).get('id')}")
            return result.get('data')
            
        except Exception as e:
            logger.error(f"Failed to create video project in Directus: {e}")
            return None
    
    def get_video_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Get video project by ID"""
        try:
            response = self.session.get(
                f"{self.base_url}/items/auriel_video_projects/{project_id}",
                timeout=10
            )
            response.raise_for_status()
            
            result = response.json()
            return result.get('data')
            
        except Exception as e:
            logger.error(f"Failed to get video project from Directus: {e}")
            return None
    
    def update_video_project(self, project_id: str, updates: Dict[str, Any]) -> bool:
        """Update video project"""
        try:
            response = self.session.patch(
                f"{self.base_url}/items/auriel_video_projects/{project_id}",
                json=updates,
                timeout=10
            )
            response.raise_for_status()
            
            logger.info(f"Updated video project in Directus: {project_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update video project in Directus: {e}")
            return False
    
    def get_all_video_projects(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Get all video projects with pagination"""
        try:
            params = {
                'limit': limit,
                'offset': offset,
                'sort': '-date_created'
            }
            
            response = self.session.get(
                f"{self.base_url}/items/auriel_video_projects",
                params=params,
                timeout=10
            )
            response.raise_for_status()
            
            result = response.json()
            return result.get('data', [])
            
        except Exception as e:
            logger.error(f"Failed to get video projects from Directus: {e}")
            return []
    
    # AI Analysis Operations
    def save_ai_analysis(self, analysis_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Save AI analysis results"""
        try:
            response = self.session.post(
                f"{self.base_url}/items/auriel_ai_analysis",
                json=analysis_data,
                timeout=10
            )
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"Saved AI analysis in Directus: {result.get('data', {}).get('id')}")
            return result.get('data')
            
        except Exception as e:
            logger.error(f"Failed to save AI analysis in Directus: {e}")
            return None
    
    def get_ai_analysis(self, project_id: str) -> List[Dict[str, Any]]:
        """Get AI analysis for a project"""
        try:
            params = {
                'filter[video_project_id][_eq]': project_id,
                'sort': '-date_created'
            }
            
            response = self.session.get(
                f"{self.base_url}/items/auriel_ai_analysis",
                params=params,
                timeout=10
            )
            response.raise_for_status()
            
            result = response.json()
            return result.get('data', [])
            
        except Exception as e:
            logger.error(f"Failed to get AI analysis from Directus: {e}")
            return []
    
    # Generated Clips Operations
    def save_generated_clips(self, clips_data: List[Dict[str, Any]]) -> bool:
        """Save generated clips"""
        try:
            for clip_data in clips_data:
                response = self.session.post(
                    f"{self.base_url}/items/auriel_generated_clips",
                    json=clip_data,
                    timeout=10
                )
                response.raise_for_status()
            
            logger.info(f"Saved {len(clips_data)} clips in Directus")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save clips in Directus: {e}")
            return False
    
    def get_generated_clips(self, project_id: str) -> List[Dict[str, Any]]:
        """Get generated clips for a project"""
        try:
            params = {
                'filter[video_project_id][_eq]': project_id,
                'sort': '-viral_score'
            }
            
            response = self.session.get(
                f"{self.base_url}/items/auriel_generated_clips",
                params=params,
                timeout=10
            )
            response.raise_for_status()
            
            result = response.json()
            return result.get('data', [])
            
        except Exception as e:
            logger.error(f"Failed to get clips from Directus: {e}")
            return []
    
    # File Operations
    def upload_file(self, file_path: str, file_data: bytes, title: str = None) -> Optional[str]:
        """Upload file to Directus"""
        try:
            files = {
                'file': (os.path.basename(file_path), file_data, 'application/octet-stream')
            }
            
            if title:
                files['title'] = (None, title)
            
            # Remove Content-Type header for file upload
            headers = {k: v for k, v in self.session.headers.items() if k.lower() != 'content-type'}
            
            response = requests.post(
                f"{self.base_url}/files",
                files=files,
                headers=headers,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            file_id = result.get('data', {}).get('id')
            
            logger.info(f"Uploaded file to Directus: {file_id}")
            return file_id
            
        except Exception as e:
            logger.error(f"Failed to upload file to Directus: {e}")
            return None
    
    def get_file_url(self, file_id: str) -> Optional[str]:
        """Get file URL from Directus"""
        try:
            return f"{self.base_url}/assets/{file_id}"
        except Exception as e:
            logger.error(f"Failed to get file URL from Directus: {e}")
            return None
    
    # Analytics
    def get_analytics_dashboard(self) -> Dict[str, Any]:
        """Get analytics data for dashboard"""
        try:
            analytics = {}
            
            # Project statistics
            projects_response = self.session.get(
                f"{self.base_url}/items/auriel_video_projects",
                params={'aggregate[count]': '*'},
                timeout=10
            )
            
            if projects_response.status_code == 200:
                projects_data = projects_response.json()
                analytics['total_projects'] = len(projects_data.get('data', []))
            
            # Clips statistics
            clips_response = self.session.get(
                f"{self.base_url}/items/auriel_generated_clips",
                params={'aggregate[avg]': 'viral_score', 'aggregate[count]': '*'},
                timeout=10
            )
            
            if clips_response.status_code == 200:
                clips_data = clips_response.json()
                analytics['total_clips'] = len(clips_data.get('data', []))
                
                # Calculate average viral score
                clips = clips_data.get('data', [])
                if clips:
                    viral_scores = [clip.get('viral_score', 0) for clip in clips if clip.get('viral_score')]
                    analytics['avg_viral_score'] = sum(viral_scores) / len(viral_scores) if viral_scores else 0
            
            return analytics
            
        except Exception as e:
            logger.error(f"Failed to get analytics from Directus: {e}")
            return {}

# Global client instance
_enhanced_directus_client = None

def get_enhanced_directus_client() -> EnhancedDirectusClient:
    """Get global enhanced Directus client instance"""
    global _enhanced_directus_client
    if _enhanced_directus_client is None:
        _enhanced_directus_client = EnhancedDirectusClient()
    return _enhanced_directus_client