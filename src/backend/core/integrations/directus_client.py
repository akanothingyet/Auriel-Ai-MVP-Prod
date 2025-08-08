"""
Directus Integration Client for Auriel AI
Provides connection and operations with Directus CMS for content management
"""

import os
import requests
import logging
from typing import Dict, List, Any, Optional
import json
from urllib.parse import urljoin

logger = logging.getLogger(__name__)


class DirectusClient:
    """Directus CMS client for Auriel AI content management"""
    
    def __init__(self, base_url: str = None, email: str = None, password: str = None):
        """Initialize Directus client"""
        self.base_url = base_url or os.getenv('DIRECTUS_URL', 'http://localhost:8055')
        self.email = email or os.getenv('ADMIN_EMAIL', 'admin@aurielai.com')
        self.password = password or os.getenv('ADMIN_PASSWORD', 'os.getenv('APP_SECRET')Admin!')
        
        self.access_token = None
        self.refresh_token = None
        self.session = requests.Session()
        
        # Set default headers
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
    
    def authenticate(self) -> bool:
        """Authenticate with Directus and get access token"""
        try:
            auth_data = {
                'email': self.email,
                'password': self.password
            }
            
            response = self.session.post(
                urljoin(self.base_url, '/auth/login'),
                json=auth_data
            )
            
            if response.status_code == 200:
                auth_result = response.json()
                self.access_token = auth_result['data']['access_token']
                self.refresh_token = auth_result['data']['refresh_token']
                
                # Update session headers with access token
                self.session.headers['Authorization'] = f'Bearer {self.access_token}'
                
                logger.info("Successfully authenticated with Directus")
                return True
            else:
                logger.error(f"Directus authentication failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error authenticating with Directus: {e}")
            return False
    
    def refresh_access_token(self) -> bool:
        """Refresh the access token using refresh token"""
        try:
            if not self.refresh_token:
                return self.authenticate()
            
            refresh_data = {
                'refresh_token': self.refresh_token
            }
            
            response = self.session.post(
                urljoin(self.base_url, '/auth/refresh'),
                json=refresh_data
            )
            
            if response.status_code == 200:
                auth_result = response.json()
                self.access_token = auth_result['data']['access_token']
                self.refresh_token = auth_result['data']['refresh_token']
                
                # Update session headers
                self.session.headers['Authorization'] = f'Bearer {self.access_token}'
                
                logger.info("Successfully refreshed Directus access token")
                return True
            else:
                logger.warning("Failed to refresh token, re-authenticating...")
                return self.authenticate()
                
        except Exception as e:
            logger.error(f"Error refreshing Directus token: {e}")
            return False
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Optional[requests.Response]:
        """Make authenticated request to Directus API"""
        try:
            url = urljoin(self.base_url, endpoint)
            response = self.session.request(method, url, **kwargs)
            
            # Handle token expiration
            if response.status_code == 401:
                logger.info("Access token expired, refreshing...")
                if self.refresh_access_token():
                    # Retry the request
                    response = self.session.request(method, url, **kwargs)
                else:
                    logger.error("Failed to refresh token")
                    return None
            
            return response
            
        except Exception as e:
            logger.error(f"Error making request to {endpoint}: {e}")
            return None
    
    def test_connection(self) -> bool:
        """Test connection to Directus"""
        try:
            response = requests.get(urljoin(self.base_url, '/server/ping'), timeout=10)
            if response.status_code == 200:
                logger.info("Directus server is reachable")
                return True
            else:
                logger.error(f"Directus server returned status: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"Cannot connect to Directus server: {e}")
            return False
    
    def create_collection(self, collection_name: str, schema: Dict[str, Any]) -> bool:
        """Create a new collection in Directus"""
        try:
            if not self.access_token and not self.authenticate():
                return False
            
            collection_data = {
                'collection': collection_name,
                'meta': {
                    'collection': collection_name,
                    'icon': 'video_library',
                    'note': f'Auriel AI {collection_name} collection',
                    'display_template': '{{name}}',
                    'hidden': False,
                    'singleton': False,
                    'translations': []
                },
                'schema': schema
            }
            
            response = self._make_request('POST', '/collections', json=collection_data)
            
            if response and response.status_code == 200:
                logger.info(f"Successfully created collection: {collection_name}")
                return True
            else:
                logger.error(f"Failed to create collection: {response.status_code if response else 'No response'}")
                return False
                
        except Exception as e:
            logger.error(f"Error creating collection {collection_name}: {e}")
            return False
    
    def create_item(self, collection: str, data: Dict[str, Any]) -> Optional[str]:
        """Create an item in a collection"""
        try:
            if not self.access_token and not self.authenticate():
                return None
            
            response = self._make_request('POST', f'/items/{collection}', json=data)
            
            if response and response.status_code == 200:
                result = response.json()
                item_id = result['data']['id']
                logger.info(f"Successfully created item in {collection}: {item_id}")
                return item_id
            else:
                logger.error(f"Failed to create item: {response.status_code if response else 'No response'}")
                return None
                
        except Exception as e:
            logger.error(f"Error creating item in {collection}: {e}")
            return None
    
    def get_items(self, collection: str, limit: int = 100, offset: int = 0,
                  filter_params: Dict = None, fields: List[str] = None) -> List[Dict]:
        """Get items from a collection"""
        try:
            if not self.access_token and not self.authenticate():
                return []
            
            params = {
                'limit': limit,
                'offset': offset
            }
            
            if filter_params:
                params.update(filter_params)
            
            if fields:
                params['fields'] = ','.join(fields)
            
            response = self._make_request('GET', f'/items/{collection}', params=params)
            
            if response and response.status_code == 200:
                result = response.json()
                return result.get('data', [])
            else:
                logger.error(f"Failed to get items: {response.status_code if response else 'No response'}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting items from {collection}: {e}")
            return []
    
    def update_item(self, collection: str, item_id: str, data: Dict[str, Any]) -> bool:
        """Update an item in a collection"""
        try:
            if not self.access_token and not self.authenticate():
                return False
            
            response = self._make_request('PATCH', f'/items/{collection}/{item_id}', json=data)
            
            if response and response.status_code == 200:
                logger.info(f"Successfully updated item {item_id} in {collection}")
                return True
            else:
                logger.error(f"Failed to update item: {response.status_code if response else 'No response'}")
                return False
                
        except Exception as e:
            logger.error(f"Error updating item {item_id} in {collection}: {e}")
            return False
    
    def delete_item(self, collection: str, item_id: str) -> bool:
        """Delete an item from a collection"""
        try:
            if not self.access_token and not self.authenticate():
                return False
            
            response = self._make_request('DELETE', f'/items/{collection}/{item_id}')
            
            if response and response.status_code == 204:
                logger.info(f"Successfully deleted item {item_id} from {collection}")
                return True
            else:
                logger.error(f"Failed to delete item: {response.status_code if response else 'No response'}")
                return False
                
        except Exception as e:
            logger.error(f"Error deleting item {item_id} from {collection}: {e}")
            return False
    
    def upload_file(self, file_path: str, title: str = None, 
                   description: str = None, folder: str = None) -> Optional[str]:
        """Upload a file to Directus"""
        try:
            if not self.access_token and not self.authenticate():
                return None
            
            if not os.path.exists(file_path):
                logger.error(f"File not found: {file_path}")
                return None
            
            # Prepare multipart form data
            with open(file_path, 'rb') as f:
                files = {'file': f}
                data = {}
                
                if title:
                    data['title'] = title
                if description:
                    data['description'] = description
                if folder:
                    data['folder'] = folder
                
                # Remove Content-Type header for multipart uploads
                headers = {k: v for k, v in self.session.headers.items() 
                          if k.lower() != 'content-type'}
                
                response = requests.post(
                    urljoin(self.base_url, '/files'),
                    files=files,
                    data=data,
                    headers=headers
                )
            
            if response.status_code == 200:
                result = response.json()
                file_id = result['data']['id']
                logger.info(f"Successfully uploaded file: {file_id}")
                return file_id
            else:
                logger.error(f"Failed to upload file: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error uploading file {file_path}: {e}")
            return None
    
    def get_server_info(self) -> Dict[str, Any]:
        """Get Directus server information"""
        try:
            response = self._make_request('GET', '/server/info')
            
            if response and response.status_code == 200:
                return response.json()['data']
            else:
                logger.error("Failed to get server info")
                return {}
                
        except Exception as e:
            logger.error(f"Error getting server info: {e}")
            return {}
    
    def logout(self):
        """Logout and clear tokens"""
        try:
            if self.refresh_token:
                self._make_request('POST', '/auth/logout', json={'refresh_token': self.refresh_token})
            
            self.access_token = None
            self.refresh_token = None
            
            if 'Authorization' in self.session.headers:
                del self.session.headers['Authorization']
                
            logger.info("Successfully logged out from Directus")
            
        except Exception as e:
            logger.error(f"Error during logout: {e}")


class AurielAIDirectusIntegration:
    """High-level Directus integration for Auriel AI"""
    
    def __init__(self, client: DirectusClient = None):
        """Initialize Auriel AI Directus integration"""
        self.client = client or DirectusClient()
    
    def setup_collections(self) -> bool:
        """Set up Auriel AI collections in Directus"""
        try:
            logger.info("Setting up Auriel AI collections in Directus...")
            
            # Video Projects collection
            projects_schema = {
                'name': 'video_projects',
                'table': 'video_projects',
                'fields': [
                    {
                        'field': 'id',
                        'type': 'uuid',
                        'meta': {'hidden': True, 'readonly': True},
                        'schema': {'is_primary_key': True}
                    },
                    {
                        'field': 'name',
                        'type': 'string',
                        'meta': {'required': True, 'interface': 'input'},
                        'schema': {'max_length': 255}
                    },
                    {
                        'field': 'description',
                        'type': 'text',
                        'meta': {'interface': 'input-multiline'},
                        'schema': {}
                    },
                    {
                        'field': 'status',
                        'type': 'string',
                        'meta': {'interface': 'select-dropdown'},
                        'schema': {'default_value': 'draft'}
                    },
                    {
                        'field': 'created_at',
                        'type': 'timestamp',
                        'meta': {'readonly': True, 'hidden': True},
                        'schema': {}
                    }
                ]
            }
            
            # Create collections
            collections_to_create = [
                ('video_projects', projects_schema),
            ]
            
            success_count = 0
            for collection_name, schema in collections_to_create:
                if self.client.create_collection(collection_name, schema):
                    success_count += 1
            
            logger.info(f"Successfully set up {success_count}/{len(collections_to_create)} collections")
            return success_count == len(collections_to_create)
            
        except Exception as e:
            logger.error(f"Error setting up collections: {e}")
            return False
    
    def create_video_project(self, name: str, description: str = None,
                           status: str = 'draft', metadata: Dict = None) -> Optional[str]:
        """Create a video project in Directus"""
        project_data = {
            'name': name,
            'description': description,
            'status': status
        }
        
        if metadata:
            project_data.update(metadata)
        
        return self.client.create_item('video_projects', project_data)
    
    def get_video_projects(self, limit: int = 100) -> List[Dict]:
        """Get video projects from Directus"""
        return self.client.get_items('video_projects', limit=limit)
    
    def test_connection(self) -> bool:
        """Test Directus connection and authentication"""
        if not self.client.test_connection():
            return False
        
        return self.client.authenticate()


# Global Directus client instance
directus_client = None

def get_directus_client() -> AurielAIDirectusIntegration:
    """Get the global Directus client instance"""
    global directus_client
    if directus_client is None:
        directus_client = AurielAIDirectusIntegration()
    return directus_client