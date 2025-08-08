import json
import subprocess
import os
from typing import Dict, Any, Optional, List

class AurielMCPClient:
    """MCP Client for connecting Auriel AI to Supabase"""
    
    def __init__(self):
        # Get the MCP server path relative to src/core
        src_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        project_root = os.path.dirname(src_dir)
        self.server_path = os.path.join(project_root, 'mcp-server', 'server.js')
        
        # Verify server exists
        if not os.path.exists(self.server_path):
            raise FileNotFoundError(f"MCP server not found at {self.server_path}")
    
    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """Call an MCP tool and return the result"""
        # Create request
        request = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            },
            "id": 1
        }
        
        # Run MCP server and send request with UTF-8 encoding
        process = subprocess.Popen(
            ['node', self.server_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8',  # Force UTF-8 encoding
            errors='replace'   # Replace errors instead of failing
        )
        
        # Send request and get response
        try:
            stdout, stderr = process.communicate(input=json.dumps(request), timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            raise Exception("MCP server timeout")
        
        # Debug output
        if stderr:
            print(f"MCP Server stderr: {stderr}")
        
        # Parse response
        if not stdout:
            raise Exception("No response from MCP server")
            
        try:
            # Split stdout by lines and find the JSON response
            lines = stdout.strip().split('\n')
            response_line = None
            
            # Look for a line that starts with '{'
            for line in lines:
                line = line.strip()
                if line.startswith('{') and 'jsonrpc' in line:
                    response_line = line
                    break
            
            if not response_line:
                print(f"Raw stdout: {stdout}")
                raise Exception("No valid JSON response found")
            
            response = json.loads(response_line)
            
            if 'error' in response:
                raise Exception(f"MCP Error: {response['error'].get('message', 'Unknown error')}")
            
            # Extract the actual data from the response
            if 'result' in response and 'content' in response['result']:
                content = response['result']['content'][0]['text']
                return json.loads(content)
            else:
                return response.get('result', {})
                
        except json.JSONDecodeError as e:
            print(f"Failed to parse JSON: {e}")
            print(f"Response line: {response_line if 'response_line' in locals() else 'Not found'}")
            raise Exception("Failed to parse MCP response")
    
    def list_tools(self) -> List[Dict]:
        """List available MCP tools"""
        request = {
            "jsonrpc": "2.0",
            "method": "tools/list",
            "params": {},
            "id": 1
        }
        
        process = subprocess.Popen(
            ['node', self.server_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        
        try:
            stdout, stderr = process.communicate(input=json.dumps(request), timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            raise Exception("MCP server timeout")
        
        if stderr:
            print(f"MCP Server stderr: {stderr}")
        
        lines = stdout.strip().split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('{') and 'jsonrpc' in line:
                response = json.loads(line)
                if 'error' in response:
                    raise Exception(f"MCP Error: {response['error'].get('message', 'Unknown error')}")
                return response.get('result', {}).get('tools', [])
        
        return []
    
    def upload_video_record(self, user_id: str, filename: str, storage_path: str, 
                          file_size_mb: float, platforms: List[str] = None) -> Dict:
        """Create a video record in the database"""
        if platforms is None:
            platforms = ['tiktok', 'instagram']
            
        return self.call_tool('upload_video_record', {
            'user_id': user_id,
            'original_filename': filename,
            'storage_path': storage_path,
            'file_size_mb': file_size_mb,
            'platforms': platforms
        })
    
    def get_training_videos(self, user_id: str) -> List[Dict]:
        """Get user's training videos for AI learning"""
        return self.call_tool('get_training_videos', {
            'user_id': user_id
        })
    
    def save_analysis_results(self, video_id: str, analyzer_type: str, 
                            results: Dict, confidence: float = 0.95) -> Dict:
        """Save AI analysis results"""
        return self.call_tool('save_analysis_results', {
            'video_id': video_id,
            'analyzer_type': analyzer_type,
            'results': results,
            'confidence': confidence
        })
    
    def update_video_status(self, video_id: str, status: str) -> Dict:
        """Update video processing status"""
        valid_statuses = ['uploading', 'queued', 'processing', 'completed', 'failed']
        if status not in valid_statuses:
            raise ValueError(f"Invalid status. Must be one of: {valid_statuses}")
            
        return self.call_tool('update_video_status', {
            'video_id': video_id,
            'status': status
        })
    
    def get_training_video_details(self, video_id: str, include_analysis: bool = False) -> Dict:
        """Get detailed training video with performance metrics"""
        return self.call_tool('get_training_video_details', {
            'video_id': video_id,
            'include_analysis': include_analysis
        })
    
    def get_learned_patterns(self, user_id: str, pattern_type: str = 'all', limit: int = 100) -> List[Dict]:
        """Get learned patterns for a user"""
        return self.call_tool('get_learned_patterns', {
            'user_id': user_id,
            'pattern_type': pattern_type,
            'limit': limit
        })
    
    def store_extracted_patterns(self, video_id: str, patterns: List[Dict], 
                               pattern_type: str, user_id: Optional[str] = None) -> Dict:
        """Store patterns extracted from training videos"""
        args = {
            'video_id': video_id,
            'patterns': patterns,
            'pattern_type': pattern_type
        }
        if user_id:
            args['user_id'] = user_id
        return self.call_tool('store_extracted_patterns', args)
    
    def upload_training_video(self, user_id: str, storage_path: str, 
                            original_filename: str, platform: str,
                            performance_metrics: Dict[str, Any]) -> Dict:
        """Upload a training video record with performance metrics"""
        return self.call_tool('upload_training_video', {
            'user_id': user_id,
            'storage_path': storage_path,
            'original_filename': original_filename,
            'platform': platform,
            'views': performance_metrics.get('views', 0),
            'likes': performance_metrics.get('likes', 0),
            'shares': performance_metrics.get('shares', 0),
            'engagement_rate': performance_metrics.get('engagement_rate', 0),
            'viral_score': performance_metrics.get('viral_score', 0)
        })
    
    def test_connection(self) -> bool:
        """Test if MCP server is accessible"""
        try:
            # First, list available tools
            tools = self.list_tools()
            print(f"Available tools: {[tool['name'] for tool in tools]}")
            
            # Then try a simple operation with a valid UUID
            import uuid
            test_uuid = str(uuid.uuid4())
            result = self.get_training_videos(test_uuid)
            print(f"Connection test result: {result}")
            return True
        except Exception as e:
            print(f"Connection test failed: {e}")
            return False

# Singleton instance
_mcp_client = None

def get_mcp_client() -> AurielMCPClient:
    """Get singleton MCP client instance"""
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = AurielMCPClient()
    return _mcp_client

# Example usage
if __name__ == "__main__":
    # Test the MCP client
    try:
        mcp = get_mcp_client()
        
        print("Testing MCP connection...")
        print(f"MCP Server path: {mcp.server_path}")
        
        if mcp.test_connection():
            print("✓ MCP connection successful!")
        else:
            print("✗ MCP connection failed!")
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()