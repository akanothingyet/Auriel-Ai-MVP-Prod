"""
Supabase Integration Client for Auriel AI
Provides real-time database and authentication services
"""

import os
import json
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
import logging
from supabase import create_client, Client
from postgrest.exceptions import APIError

logger = logging.getLogger(__name__)

class SupabaseClient:
    """Client for interacting with Supabase backend services"""
    
    def __init__(self, url: str = None, key: str = None, service_key: str = None):
        self.url = url or os.getenv('SUPABASE_URL')
        self.anon_key = key or os.getenv('SUPABASE_ANON_KEY')
        self.service_key = service_key or os.getenv('SUPABASE_SERVICE_KEY')
        
        if not self.url or not self.anon_key:
            logger.warning("Supabase URL and anonymous key not provided - client will have limited functionality")
            self.client = None
            self.admin_client = None
            return
        
        # Create client with anonymous key for general operations
        self.client: Client = create_client(self.url, self.anon_key)
        
        # Create admin client with service key for privileged operations
        if self.service_key:
            self.admin_client: Client = create_client(self.url, self.service_key)
        else:
            self.admin_client = None
            logger.warning("No service key provided - admin operations will be limited")
    
    def health_check(self) -> Dict[str, Any]:
        """Check Supabase connection health"""
        if not self.client:
            return {
                'status': 'not_configured',
                'connected': False,
                'message': 'Supabase not configured'
            }
            
        try:
            # Simple query to test connection
            result = self.client.table('users').select('id').limit(1).execute()
            return {
                'status': 'healthy',
                'connected': True,
                'message': 'Successfully connected to Supabase'
            }
        except Exception as e:
            logger.error(f"Supabase health check failed: {e}")
            return {
                'status': 'unhealthy',
                'connected': False,
                'error': str(e)
            }
    
    def authenticate_user(self, email: str, password: str) -> Dict[str, Any]:
        """Authenticate user with Supabase Auth"""
        try:
            response = self.client.auth.sign_in_with_password({
                'email': email,
                'password': password
            })
            
            if response.user:
                logger.info(f"User authenticated: {response.user.id}")
                return {
                    'success': True,
                    'user': response.user,
                    'session': response.session
                }
            else:
                return {
                    'success': False,
                    'error': 'Authentication failed'
                }
                
        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def create_user(self, email: str, password: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """Create a new user account"""
        try:
            response = self.client.auth.sign_up({
                'email': email,
                'password': password,
                'options': {
                    'data': metadata or {}
                }
            })
            
            if response.user:
                logger.info(f"User created: {response.user.id}")
                return {
                    'success': True,
                    'user': response.user,
                    'session': response.session
                }
            else:
                return {
                    'success': False,
                    'error': 'User creation failed'
                }
                
        except Exception as e:
            logger.error(f"User creation failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_user_profile(self, user_id: str) -> Dict[str, Any]:
        """Get user profile from users table"""
        try:
            result = self.client.table('users').select('*').eq('id', user_id).single().execute()
            return result.data or {}
        except Exception as e:
            logger.error(f"Failed to get user profile {user_id}: {e}")
            return {}
    
    def create_video_project(self, project_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a video project in Supabase"""
        try:
            result = self.client.table('video_projects').insert(project_data).execute()
            if result.data:
                logger.info(f"Created video project: {result.data[0]['id']}")
                return result.data[0]
            return {}
        except APIError as e:
            logger.error(f"Failed to create video project: {e}")
            raise
    
    def get_video_projects(self, user_id: str = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Get video projects from Supabase"""
        try:
            query = self.client.table('video_projects').select('*').order('created_at', desc=True).limit(limit)
            
            if user_id:
                query = query.eq('user_id', user_id)
            
            result = query.execute()
            return result.data or []
        except Exception as e:
            logger.error(f"Failed to get video projects: {e}")
            return []
    
    def update_video_project(self, project_id: str, update_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update a video project in Supabase"""
        try:
            update_data['updated_at'] = datetime.utcnow().isoformat()
            result = self.client.table('video_projects').update(update_data).eq('id', project_id).execute()
            if result.data:
                logger.info(f"Updated video project: {project_id}")
                return result.data[0]
            return {}
        except Exception as e:
            logger.error(f"Failed to update video project {project_id}: {e}")
            raise
    
    def create_processing_job(self, job_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a processing job in Supabase"""
        try:
            result = self.client.table('processing_jobs').insert(job_data).execute()
            if result.data:
                logger.info(f"Created processing job: {result.data[0]['id']}")
                return result.data[0]
            return {}
        except Exception as e:
            logger.error(f"Failed to create processing job: {e}")
            raise
    
    def update_processing_job(self, job_id: str, update_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update a processing job in Supabase"""
        try:
            update_data['updated_at'] = datetime.utcnow().isoformat()
            result = self.client.table('processing_jobs').update(update_data).eq('id', job_id).execute()
            if result.data:
                logger.info(f"Updated processing job: {job_id}")
                return result.data[0]
            return {}
        except Exception as e:
            logger.error(f"Failed to update processing job {job_id}: {e}")
            raise
    
    def get_processing_job(self, job_id: str) -> Dict[str, Any]:
        """Get a processing job from Supabase"""
        try:
            result = self.client.table('processing_jobs').select('*').eq('id', job_id).single().execute()
            return result.data or {}
        except Exception as e:
            logger.error(f"Failed to get processing job {job_id}: {e}")
            return {}
    
    def create_generated_clips(self, clips_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Create multiple generated clips in Supabase"""
        try:
            result = self.client.table('generated_clips').insert(clips_data).execute()
            if result.data:
                logger.info(f"Created {len(result.data)} clips")
                return result.data
            return []
        except Exception as e:
            logger.error(f"Failed to create clips: {e}")
            raise
    
    def get_generated_clips(self, video_project_id: str = None, processing_job_id: str = None) -> List[Dict[str, Any]]:
        """Get generated clips from Supabase"""
        try:
            query = self.client.table('generated_clips').select('*').order('viral_score', desc=True)
            
            if video_project_id:
                query = query.eq('video_project_id', video_project_id)
            if processing_job_id:
                query = query.eq('processing_job_id', processing_job_id)
            
            result = query.execute()
            return result.data or []
        except Exception as e:
            logger.error(f"Failed to get clips: {e}")
            return []
    
    def create_ai_analysis(self, analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create an AI analysis record in Supabase"""
        try:
            result = self.client.table('ai_analysis').insert(analysis_data).execute()
            if result.data:
                logger.info(f"Created AI analysis: {result.data[0]['id']}")
                return result.data[0]
            return {}
        except Exception as e:
            logger.error(f"Failed to create AI analysis: {e}")
            raise
    
    def get_ai_analysis(self, video_project_id: str, analysis_type: str = None) -> List[Dict[str, Any]]:
        """Get AI analysis results from Supabase"""
        try:
            query = self.client.table('ai_analysis').select('*').eq('video_project_id', video_project_id).order('created_at', desc=True)
            
            if analysis_type:
                query = query.eq('analysis_type', analysis_type)
            
            result = query.execute()
            return result.data or []
        except Exception as e:
            logger.error(f"Failed to get AI analysis: {e}")
            return []
    
    def get_viral_patterns(self, pattern_type: str = None, active_only: bool = True) -> List[Dict[str, Any]]:
        """Get viral patterns from Supabase"""
        try:
            query = self.client.table('viral_patterns').select('*').order('success_rate', desc=True)
            
            if pattern_type:
                query = query.eq('type', pattern_type)
            if active_only:
                query = query.eq('is_active', True)
            
            result = query.execute()
            return result.data or []
        except Exception as e:
            logger.error(f"Failed to get viral patterns: {e}")
            return []
    
    def log_system_metric(self, metric_name: str, metric_value: float, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """Log a system metric to Supabase"""
        try:
            metric_data = {
                'metric_name': metric_name,
                'metric_value': metric_value,
                'metric_metadata': metadata or {},
                'recorded_at': datetime.utcnow().isoformat()
            }
            result = self.client.table('system_metrics').insert(metric_data).execute()
            if result.data:
                return result.data[0]
            return {}
        except Exception as e:
            logger.error(f"Failed to log metric {metric_name}: {e}")
            return {}
    
    def create_user_feedback(self, feedback_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create user feedback in Supabase"""
        try:
            result = self.client.table('user_feedback').insert(feedback_data).execute()
            if result.data:
                logger.info(f"Created user feedback: {result.data[0]['id']}")
                return result.data[0]
            return {}
        except Exception as e:
            logger.error(f"Failed to create user feedback: {e}")
            raise
    
    def get_analytics_overview(self) -> Dict[str, Any]:
        """Get analytics overview from Supabase"""
        try:
            # Use the analytics view
            result = self.client.table('analytics_overview').select('*').execute()
            data = result.data
            return data[0] if data else {}
        except Exception as e:
            logger.error(f"Failed to get analytics overview: {e}")
            return {}
    
    def subscribe_to_processing_jobs(self, callback_fn):
        """Subscribe to real-time updates for processing jobs"""
        try:
            def handle_postgres_changes(payload):
                logger.info(f"Processing job update: {payload}")
                callback_fn(payload)
            
            # Subscribe to processing_jobs table changes
            subscription = self.client.table('processing_jobs').on('*', handle_postgres_changes).subscribe()
            return subscription
        except Exception as e:
            logger.error(f"Failed to subscribe to processing jobs: {e}")
            return None
    
    def upload_file(self, bucket_name: str, file_path: str, file_data: bytes, content_type: str = None) -> Dict[str, Any]:
        """Upload a file to Supabase Storage"""
        try:
            result = self.client.storage.from_(bucket_name).upload(file_path, file_data, {'content-type': content_type} if content_type else {})
            if hasattr(result, 'error') and result.error:
                raise Exception(result.error.message)
            
            logger.info(f"Uploaded file to {bucket_name}/{file_path}")
            return {'success': True, 'path': file_path}
        except Exception as e:
            logger.error(f"Failed to upload file: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_file_url(self, bucket_name: str, file_path: str) -> str:
        """Get public URL for a file in Supabase Storage"""
        try:
            result = self.client.storage.from_(bucket_name).get_public_url(file_path)
            return result
        except Exception as e:
            logger.error(f"Failed to get file URL: {e}")
            return ""
    
    def sync_flask_job_to_supabase(self, job_id: str, flask_job_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sync Flask processing job data to Supabase"""
        try:
            # Convert Flask job format to Supabase format
            supabase_data = {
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
                supabase_data['completed_at'] = datetime.utcnow().isoformat()
            elif flask_job_data.get('status') == 'processing' and not flask_job_data.get('started_at'):
                supabase_data['started_at'] = datetime.utcnow().isoformat()
            
            if flask_job_data.get('error'):
                supabase_data['error_message'] = flask_job_data['error']
            
            return self.update_processing_job(job_id, supabase_data)
            
        except Exception as e:
            logger.error(f"Failed to sync processing job {job_id}: {e}")
            return {}


def get_supabase_client() -> SupabaseClient:
    """Get a configured Supabase client instance"""
    return SupabaseClient()


# Integration helper functions
def sync_flask_job_to_supabase(job_id: str, flask_job_data: Dict[str, Any]) -> bool:
    """Helper function to sync Flask job data to Supabase"""
    try:
        client = get_supabase_client()
        client.sync_flask_job_to_supabase(job_id, flask_job_data)
        return True
    except Exception as e:
        logger.error(f"Failed to sync job {job_id} to Supabase: {e}")
        return False


def create_video_project_in_supabase(project_data: Dict[str, Any]) -> Optional[str]:
    """Create a video project in Supabase and return the ID"""
    try:
        client = get_supabase_client()
        result = client.create_video_project(project_data)
        return result.get('id')
    except Exception as e:
        logger.error(f"Failed to create video project in Supabase: {e}")
        return None