"""
Supabase Integration Client for Auriel AI
Provides connection and operations with Supabase for real-time data and authentication
"""

import os
import logging
from typing import Dict, List, Any, Optional, Union
import json
import requests
from urllib.parse import urljoin
import jwt
from datetime import datetime, timedelta
from backend.core.service_discovery import get_supabase_url

logger = logging.getLogger(__name__)


class SupabaseClient:
    """Supabase client for Auriel AI real-time operations and authentication"""
    
    def __init__(self, url: str = None, anon_key: str = None, service_key: str = None):
        """Initialize Supabase client"""
        self.url = url or os.getenv('SUPABASE_URL', get_supabase_url())
        self.anon_key = anon_key or os.getenv('SUPABASE_ANON_KEY', '')
        self.service_key = service_key or os.getenv('SUPABASE_SERVICE_ROLE_KEY', '')
        
        self.session = requests.Session()
        self.access_token = None
        
        # Set default headers
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'apikey': self.anon_key
        })
    
    def test_connection(self) -> bool:
        """Test connection to Supabase"""
        try:
            response = requests.get(urljoin(self.url, '/rest/v1/'), timeout=10)
            if response.status_code in [200, 404]:  # 404 is expected for root endpoint
                logger.info("Supabase server is reachable")
                return True
            else:
                logger.error(f"Supabase server returned status: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"Cannot connect to Supabase server: {e}")
            return False
    
    def authenticate_with_email(self, email: str, password: str) -> Optional[Dict]:
        """Authenticate user with email and password"""
        try:
            auth_data = {
                'email': email,
                'password': password
            }
            
            response = self.session.post(
                urljoin(self.url, '/auth/v1/token?grant_type=password'),
                json=auth_data
            )
            
            if response.status_code == 200:
                auth_result = response.json()
                self.access_token = auth_result.get('access_token')
                
                # Update session headers with access token
                if self.access_token:
                    self.session.headers['Authorization'] = f'Bearer {self.access_token}'
                
                logger.info("Successfully authenticated with Supabase")
                return auth_result
            else:
                logger.error(f"Supabase authentication failed: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error authenticating with Supabase: {e}")
            return None
    
    def sign_up_user(self, email: str, password: str, metadata: Dict = None) -> Optional[Dict]:
        """Sign up a new user"""
        try:
            signup_data = {
                'email': email,
                'password': password
            }
            
            if metadata:
                signup_data['data'] = metadata
            
            response = self.session.post(
                urljoin(self.url, '/auth/v1/signup'),
                json=signup_data
            )
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"Successfully created user: {email}")
                return result
            else:
                logger.error(f"User signup failed: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error signing up user: {e}")
            return None
    
    def _make_request(self, method: str, endpoint: str, use_service_key: bool = False, **kwargs) -> Optional[requests.Response]:
        """Make request to Supabase API"""
        try:
            url = urljoin(self.url, endpoint)
            
            # Use service key for admin operations
            headers = kwargs.get('headers', {})
            if use_service_key and self.service_key:
                headers['Authorization'] = f'Bearer {self.service_key}'
                headers['apikey'] = self.service_key
            
            kwargs['headers'] = headers
            
            response = self.session.request(method, url, **kwargs)
            return response
            
        except Exception as e:
            logger.error(f"Error making request to {endpoint}: {e}")
            return None
    
    def insert_data(self, table: str, data: Union[Dict, List[Dict]], 
                   use_service_key: bool = False) -> Optional[List[Dict]]:
        """Insert data into a Supabase table"""
        try:
            response = self._make_request(
                'POST', 
                f'/rest/v1/{table}',
                use_service_key=use_service_key,
                json=data,
                headers={'Prefer': 'return=representation'}
            )
            
            if response and response.status_code == 201:
                result = response.json()
                logger.info(f"Successfully inserted data into {table}")
                return result
            else:
                logger.error(f"Failed to insert data: {response.status_code if response else 'No response'}")
                if response:
                    logger.error(f"Response: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error inserting data into {table}: {e}")
            return None
    
    def select_data(self, table: str, columns: str = '*', filters: Dict = None,
                   limit: int = None, offset: int = None, 
                   use_service_key: bool = False) -> Optional[List[Dict]]:
        """Select data from a Supabase table"""
        try:
            params = {'select': columns}
            
            if filters:
                for key, value in filters.items():
                    params[key] = value
            
            if limit:
                params['limit'] = limit
            
            if offset:
                params['offset'] = offset
            
            response = self._make_request(
                'GET',
                f'/rest/v1/{table}',
                use_service_key=use_service_key,
                params=params
            )
            
            if response and response.status_code == 200:
                result = response.json()
                return result
            else:
                logger.error(f"Failed to select data: {response.status_code if response else 'No response'}")
                return None
                
        except Exception as e:
            logger.error(f"Error selecting data from {table}: {e}")
            return None
    
    def update_data(self, table: str, data: Dict, filters: Dict,
                   use_service_key: bool = False) -> Optional[List[Dict]]:
        """Update data in a Supabase table"""
        try:
            params = {}
            for key, value in filters.items():
                params[key] = value
            
            response = self._make_request(
                'PATCH',
                f'/rest/v1/{table}',
                use_service_key=use_service_key,
                json=data,
                params=params,
                headers={'Prefer': 'return=representation'}
            )
            
            if response and response.status_code == 200:
                result = response.json()
                logger.info(f"Successfully updated data in {table}")
                return result
            else:
                logger.error(f"Failed to update data: {response.status_code if response else 'No response'}")
                return None
                
        except Exception as e:
            logger.error(f"Error updating data in {table}: {e}")
            return None
    
    def delete_data(self, table: str, filters: Dict, use_service_key: bool = False) -> bool:
        """Delete data from a Supabase table"""
        try:
            params = {}
            for key, value in filters.items():
                params[key] = value
            
            response = self._make_request(
                'DELETE',
                f'/rest/v1/{table}',
                use_service_key=use_service_key,
                params=params
            )
            
            if response and response.status_code == 204:
                logger.info(f"Successfully deleted data from {table}")
                return True
            else:
                logger.error(f"Failed to delete data: {response.status_code if response else 'No response'}")
                return False
                
        except Exception as e:
            logger.error(f"Error deleting data from {table}: {e}")
            return False
    
    def upload_file(self, bucket: str, file_path: str, storage_path: str,
                   content_type: str = None, use_service_key: bool = True) -> Optional[Dict]:
        """Upload file to Supabase Storage"""
        try:
            if not os.path.exists(file_path):
                logger.error(f"File not found: {file_path}")
                return None
            
            with open(file_path, 'rb') as f:
                headers = {}
                if content_type:
                    headers['Content-Type'] = content_type
                
                if use_service_key and self.service_key:
                    headers['Authorization'] = f'Bearer {self.service_key}'
                
                response = requests.post(
                    urljoin(self.url, f'/storage/v1/object/{bucket}/{storage_path}'),
                    data=f.read(),
                    headers=headers
                )
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"Successfully uploaded file to {bucket}/{storage_path}")
                return result
            else:
                logger.error(f"Failed to upload file: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error uploading file: {e}")
            return None
    
    def get_public_url(self, bucket: str, file_path: str) -> str:
        """Get public URL for a file in Supabase Storage"""
        return urljoin(self.url, f'/storage/v1/object/public/{bucket}/{file_path}')
    
    def create_signed_url(self, bucket: str, file_path: str, expires_in: int = 3600,
                         use_service_key: bool = True) -> Optional[str]:
        """Create signed URL for private file access"""
        try:
            sign_data = {
                'expiresIn': expires_in
            }
            
            response = self._make_request(
                'POST',
                f'/storage/v1/object/sign/{bucket}/{file_path}',
                use_service_key=use_service_key,
                json=sign_data
            )
            
            if response and response.status_code == 200:
                result = response.json()
                signed_url = result.get('signedURL')
                if signed_url:
                    return urljoin(self.url, signed_url)
            
            logger.error("Failed to create signed URL")
            return None
            
        except Exception as e:
            logger.error(f"Error creating signed URL: {e}")
            return None
    
    def create_bucket(self, bucket_name: str, public: bool = False,
                     use_service_key: bool = True) -> bool:
        """Create a new storage bucket"""
        try:
            bucket_data = {
                'name': bucket_name,
                'public': public
            }
            
            response = self._make_request(
                'POST',
                '/storage/v1/bucket',
                use_service_key=use_service_key,
                json=bucket_data
            )
            
            if response and response.status_code == 200:
                logger.info(f"Successfully created bucket: {bucket_name}")
                return True
            else:
                logger.error(f"Failed to create bucket: {response.status_code if response else 'No response'}")
                return False
                
        except Exception as e:
            logger.error(f"Error creating bucket {bucket_name}: {e}")
            return False
    
    def get_storage_info(self) -> Dict[str, Any]:
        """Get storage information"""
        try:
            response = self._make_request('GET', '/storage/v1/bucket', use_service_key=True)
            
            if response and response.status_code == 200:
                return response.json()
            else:
                logger.error("Failed to get storage info")
                return {}
                
        except Exception as e:
            logger.error(f"Error getting storage info: {e}")
            return {}


class AurielAISupabaseIntegration:
    """High-level Supabase integration for Auriel AI"""
    
    def __init__(self, client: SupabaseClient = None):
        """Initialize Auriel AI Supabase integration"""
        self.client = client or SupabaseClient()
    
    def setup_storage(self) -> bool:
        """Set up storage buckets for Auriel AI"""
        try:
            logger.info("Setting up Auriel AI storage buckets in Supabase...")
            
            buckets_to_create = [
                ('videos', False),  # Private bucket for original videos
                ('thumbnails', True),  # Public bucket for thumbnails
                ('processed', False),  # Private bucket for processed content
                ('exports', True),  # Public bucket for final exports
            ]
            
            success_count = 0
            for bucket_name, public in buckets_to_create:
                if self.client.create_bucket(bucket_name, public):
                    success_count += 1
            
            logger.info(f"Successfully set up {success_count}/{len(buckets_to_create)} storage buckets")
            return success_count == len(buckets_to_create)
            
        except Exception as e:
            logger.error(f"Error setting up storage: {e}")
            return False
    
    def save_video_project(self, project_data: Dict) -> Optional[str]:
        """Save video project to Supabase"""
        result = self.client.insert_data('video_projects', project_data, use_service_key=True)
        if result:
            return result[0].get('id')
        return None
    
    def get_video_projects(self, user_id: str = None, limit: int = 100) -> List[Dict]:
        """Get video projects from Supabase"""
        filters = {}
        if user_id:
            filters['user_id'] = f'eq.{user_id}'
        
        result = self.client.select_data('video_projects', filters=filters, limit=limit)
        return result or []
    
    def save_processing_job(self, job_data: Dict) -> Optional[str]:
        """Save processing job to Supabase"""
        result = self.client.insert_data('processing_jobs', job_data, use_service_key=True)
        if result:
            return result[0].get('id')
        return None
    
    def update_job_progress(self, job_id: str, progress: int, status: str = None,
                          output_data: Dict = None) -> bool:
        """Update processing job progress"""
        update_data = {'progress_percent': progress}
        
        if status:
            update_data['status'] = status
        if output_data:
            update_data['output_data'] = output_data
        
        result = self.client.update_data(
            'processing_jobs', 
            update_data, 
            {'id': f'eq.{job_id}'}, 
            use_service_key=True
        )
        
        return result is not None
    
    def upload_video_file(self, file_path: str, project_id: str, file_name: str = None) -> Optional[str]:
        """Upload video file to Supabase Storage"""
        if not file_name:
            file_name = os.path.basename(file_path)
        
        storage_path = f"{project_id}/{file_name}"
        
        result = self.client.upload_file(
            'videos', 
            file_path, 
            storage_path, 
            content_type='video/mp4'
        )
        
        if result:
            return storage_path
        return None
    
    def get_video_url(self, storage_path: str, signed: bool = True) -> Optional[str]:
        """Get URL for video file"""
        if signed:
            return self.client.create_signed_url('videos', storage_path, expires_in=3600)
        else:
            return self.client.get_public_url('videos', storage_path)
    
    def test_connection(self) -> bool:
        """Test Supabase connection"""
        return self.client.test_connection()
    
    def get_status(self) -> Dict[str, Any]:
        """Get Supabase status information"""
        status = {
            'connected': self.test_connection(),
            'storage_info': self.client.get_storage_info()
        }
        
        # Test database access
        try:
            projects = self.client.select_data('video_projects', limit=1)
            status['database_accessible'] = projects is not None
        except:
            status['database_accessible'] = False
        
        return status


# Global Supabase client instance
supabase_client = None

def get_supabase_client() -> AurielAISupabaseIntegration:
    """Get the global Supabase client instance"""
    global supabase_client
    if supabase_client is None:
        supabase_client = AurielAISupabaseIntegration()
    return supabase_client