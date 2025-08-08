"""
Directus Integration Client for Auriel AI
Provides comprehensive interface to Directus CMS for content management
"""

import os
import requests
import json
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging
from backend.core.service_discovery import get_directus_url

logger = logging.getLogger(__name__)

class DirectusClient:
    """Client for interacting with Directus CMS"""
    
    def __init__(self, url: str = None, token: str = None):
        self.base_url = url or os.getenv('DIRECTUS_URL', get_directus_url())
        self.token = token or os.getenv('DIRECTUS_TOKEN')
        self.session = requests.Session()
        
        if self.token:
            self.session.headers.update({
                'Authorization': f'Bearer {self.token}',
                'Content-Type': 'application/json'
            })
    
    def authenticate(self, email: str, password: str) -> Dict[str, Any]:
        """Authenticate with Directus and get access token"""
        try:
            response = self.session.post(f'{self.base_url}/auth/login', json={
                'email': email,
                'password': password
            })
            response.raise_for_status()
            
            data = response.json()
            if data.get('data', {}).get('access_token'):
                self.token = data['data']['access_token']
                self.session.headers.update({
                    'Authorization': f'Bearer {self.token}',
                    'Content-Type': 'application/json'
                })
                logger.info("Successfully authenticated with Directus")
                return data
            else:
                raise Exception("No access token received")
                
        except Exception as e:
            logger.error(f"Directus authentication failed: {e}")
            raise
    
    def health_check(self) -> Dict[str, Any]:
        """Check Directus server health"""
        try:
            response = self.session.get(f'{self.base_url}/server/health')
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Directus health check failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def get_collections(self) -> List[Dict[str, Any]]:
        """Get all collections from Directus"""
        try:
            response = self.session.get(f'{self.base_url}/collections')
            response.raise_for_status()
            return response.json().get('data', [])
        except Exception as e:
            logger.error(f"Failed to get collections: {e}")
            return []
    
    def create_item(self, collection: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new item in a Directus collection"""
        try:
            response = self.session.post(f'{self.base_url}/items/{collection}', json=data)
            response.raise_for_status()
            result = response.json()
            logger.info(f"Created item in {collection}: {result.get('data', {}).get('id')}")
            return result
        except Exception as e:
            logger.error(f"Failed to create item in {collection}: {e}")
            raise
    
    def get_items(self, collection: str, query: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Get items from a Directus collection with optional query parameters"""
        try:
            params = query or {}
            response = self.session.get(f'{self.base_url}/items/{collection}', params=params)
            response.raise_for_status()
            return response.json().get('data', [])
        except Exception as e:
            logger.error(f"Failed to get items from {collection}: {e}")
            return []
    
    def get_item(self, collection: str, item_id: str, query: Dict[str, Any] = None) -> Dict[str, Any]:
        """Get a specific item from a Directus collection"""
        try:
            params = query or {}
            response = self.session.get(f'{self.base_url}/items/{collection}/{item_id}', params=params)
            response.raise_for_status()
            return response.json().get('data', {})
        except Exception as e:
            logger.error(f"Failed to get item {item_id} from {collection}: {e}")
            return {}
    
    def update_item(self, collection: str, item_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update an item in a Directus collection"""
        try:
            response = self.session.patch(f'{self.base_url}/items/{collection}/{item_id}', json=data)
            response.raise_for_status()
            result = response.json()
            logger.info(f"Updated item {item_id} in {collection}")
            return result
        except Exception as e:
            logger.error(f"Failed to update item {item_id} in {collection}: {e}")
            raise
    
    def delete_item(self, collection: str, item_id: str) -> bool:
        """Delete an item from a Directus collection"""
        try:
            response = self.session.delete(f'{self.base_url}/items/{collection}/{item_id}')
            response.raise_for_status()
            logger.info(f"Deleted item {item_id} from {collection}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete item {item_id} from {collection}: {e}")
            return False
    
    def upload_file(self, file_path: str, title: str = None, folder: str = None) -> Dict[str, Any]:
        """Upload a file to Directus"""
        try:
            with open(file_path, 'rb') as file:
                files = {'file': file}
                data = {}
                if title:
                    data['title'] = title
                if folder:
                    data['folder'] = folder
                
                # Remove Content-Type header for file upload
                headers = self.session.headers.copy()
                headers.pop('Content-Type', None)
                
                response = requests.post(
                    f'{self.base_url}/files',
                    files=files,
                    data=data,
                    headers=headers
                )
                response.raise_for_status()
                result = response.json()
                logger.info(f"Uploaded file: {result.get('data', {}).get('id')}")
                return result
        except Exception as e:
            logger.error(f"Failed to upload file {file_path}: {e}")
            raise
    
    def create_video_project(self, project_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a video project in Directus"""
        return self.create_item('video_projects', project_data)
    
    def get_video_projects(self, user_id: str = None) -> List[Dict[str, Any]]:
        """Get video projects from Directus"""
        query = {}
        if user_id:
            query['filter'] = {'user_id': {'_eq': user_id}}
        query['sort'] = '-created_at'
        return self.get_items('video_projects', query)
    
    def update_video_project(self, project_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update a video project in Directus"""
        return self.update_item('video_projects', project_id, data)
    
    def create_processing_job(self, job_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a processing job in Directus"""
        return self.create_item('processing_jobs', job_data)
    
    def update_processing_job(self, job_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Update a processing job in Directus"""
        return self.update_item('processing_jobs', job_id, data)
    
    def create_generated_clip(self, clip_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a generated clip record in Directus"""
        return self.create_item('generated_clips', clip_data)
    
    def create_ai_analysis(self, analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create an AI analysis record in Directus"""
        return self.create_item('ai_analysis', analysis_data)
    
    def get_viral_patterns(self, pattern_type: str = None, is_active: bool = True) -> List[Dict[str, Any]]:
        """Get viral patterns from Directus"""
        query = {'filter': {}}
        if pattern_type:
            query['filter']['type'] = {'_eq': pattern_type}
        if is_active is not None:
            query['filter']['is_active'] = {'_eq': is_active}
        query['sort'] = '-success_rate'
        return self.get_items('viral_patterns', query)
    
    def log_system_metric(self, metric_name: str, value: float, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """Log a system metric to Directus"""
        metric_data = {
            'metric_name': metric_name,
            'metric_value': value,
            'metric_metadata': metadata or {},
            'recorded_at': datetime.utcnow().isoformat()
        }
        return self.create_item('system_metrics', metric_data)
    
    def create_user_feedback(self, feedback_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create user feedback in Directus"""
        return self.create_item('user_feedback', feedback_data)
    
    def get_analytics_overview(self) -> Dict[str, Any]:
        """Get analytics overview from Directus"""
        try:
            response = self.session.get(f'{self.base_url}/items/analytics_overview')
            response.raise_for_status()
            data = response.json().get('data', [])
            return data[0] if data else {}
        except Exception as e:
            logger.error(f"Failed to get analytics overview: {e}")
            return {}
    
    def sync_processing_job(self, job_id: str, flask_job_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sync Flask processing job data to Directus"""
        try:
            # Convert Flask job format to Directus format
            directus_data = {
                'status': flask_job_data.get('status', 'pending'),
                'progress': flask_job_data.get('progress', 0),
                'current_stage': flask_job_data.get('current_stage', ''),
                'results': {
                    'clips': flask_job_data.get('clips', []),
                    'transcription_insights': flask_job_data.get('transcription_insights', {}),
                    'pattern_insights': flask_job_data.get('pattern_insights', {}),
                    'audio_analysis': flask_job_data.get('audio_analysis', {}),
                    'quality_prediction': flask_job_data.get('quality_prediction', {}),
                    'video_metadata': flask_job_data.get('video_metadata', {})
                }
            }
            
            if flask_job_data.get('status') == 'completed':
                directus_data['completed_at'] = datetime.utcnow().isoformat()
            elif flask_job_data.get('status') == 'processing' and not flask_job_data.get('started_at'):
                directus_data['started_at'] = datetime.utcnow().isoformat()
            
            if flask_job_data.get('error'):
                directus_data['error_message'] = flask_job_data['error']
            
            return self.update_processing_job(job_id, directus_data)
            
        except Exception as e:
            logger.error(f"Failed to sync processing job {job_id}: {e}")
            return {}


def get_directus_client() -> DirectusClient:
    """Get a configured Directus client instance"""
    return DirectusClient()


# Integration helper functions
def sync_flask_job_to_directus(job_id: str, flask_job_data: Dict[str, Any]) -> bool:
    """Helper function to sync Flask job data to Directus"""
    try:
        client = get_directus_client()
        client.sync_processing_job(job_id, flask_job_data)
        return True
    except Exception as e:
        logger.error(f"Failed to sync job {job_id} to Directus: {e}")
        return False


def log_processing_metrics_to_directus(job_data: Dict[str, Any]) -> bool:
    """Log processing metrics to Directus for analytics"""
    try:
        client = get_directus_client()
        
        # Log various metrics
        if job_data.get('status') == 'completed':
            processing_time = job_data.get('completed_at') - job_data.get('created_at', 0)
            client.log_system_metric('processing_time_seconds', processing_time)
            
            clips_count = len(job_data.get('clips', []))
            client.log_system_metric('clips_generated', clips_count)
            
            avg_viral_score = sum(clip.get('viral_score', 0) for clip in job_data.get('clips', [])) / max(clips_count, 1)
            client.log_system_metric('avg_viral_score', avg_viral_score)
        
        return True
    except Exception as e:
        logger.error(f"Failed to log processing metrics: {e}")
        return False