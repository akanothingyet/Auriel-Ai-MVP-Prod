"""
Static Asset Cache - CDN and proxy-level static asset caching
============================================================

Provides intelligent caching for static assets (CSS, JS, images, fonts)
with CDN integration, version management, and optimization strategies.
"""

import logging
import hashlib
import os
import mimetypes
import gzip
import brotli
from typing import Dict, Optional, List, Tuple, Union, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import asyncio
import json

# Import existing cache infrastructure
from .redis_cache import RedisCache

logger = logging.getLogger(__name__)


class CompressionType(Enum):
    """Asset compression types"""
    NONE = "none"
    GZIP = "gzip"
    BROTLI = "br"


class AssetType(Enum):
    """Static asset types"""
    JAVASCRIPT = "javascript"
    CSS = "css"
    IMAGE = "image"
    FONT = "font"
    VIDEO = "video"
    AUDIO = "audio"
    DOCUMENT = "document"
    UNKNOWN = "unknown"


@dataclass
class AssetMetadata:
    """Metadata for cached static asset"""
    file_path: str
    content_type: str
    asset_type: AssetType
    file_size: int
    last_modified: datetime
    etag: str
    md5_hash: str
    compressed_versions: Dict[CompressionType, bytes]
    cache_control: str
    expires: datetime
    version: str = "1.0"


@dataclass
class CDNConfig:
    """CDN configuration"""
    enabled: bool = False
    base_url: str = ""
    api_key: Optional[str] = None
    purge_endpoint: Optional[str] = None
    zones: Dict[str, str] = None  # Asset type -> CDN zone mapping


class StaticAssetCache:
    """
    Comprehensive static asset caching with CDN integration,
    compression, and intelligent invalidation strategies.
    """
    
    # Asset type patterns
    ASSET_PATTERNS = {
        AssetType.JAVASCRIPT: ['.js', '.mjs', '.jsx'],
        AssetType.CSS: ['.css', '.scss', '.sass', '.less'],
        AssetType.IMAGE: ['.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.ico'],
        AssetType.FONT: ['.woff', '.woff2', '.ttf', '.otf', '.eot'],
        AssetType.VIDEO: ['.mp4', '.webm', '.avi', '.mov', '.wmv'],
        AssetType.AUDIO: ['.mp3', '.wav', '.ogg', '.aac', '.m4a'],
        AssetType.DOCUMENT: ['.pdf', '.doc', '.docx', '.txt', '.md']
    }
    
    # Default cache durations by asset type (in seconds)
    DEFAULT_CACHE_DURATIONS = {
        AssetType.JAVASCRIPT: 31536000,  # 1 year (with versioning)
        AssetType.CSS: 31536000,         # 1 year (with versioning)
        AssetType.IMAGE: 2592000,        # 30 days
        AssetType.FONT: 31536000,        # 1 year (rarely change)
        AssetType.VIDEO: 604800,         # 1 week
        AssetType.AUDIO: 604800,         # 1 week
        AssetType.DOCUMENT: 86400,       # 1 day
        AssetType.UNKNOWN: 3600          # 1 hour
    }
    
    def __init__(self, 
                 redis_cache: RedisCache,
                 static_root: str,
                 cdn_config: Optional[CDNConfig] = None):
        self.redis_cache = redis_cache
        self.static_root = Path(static_root)
        self.cdn_config = cdn_config or CDNConfig()
        
        # Asset metadata cache
        self.asset_metadata: Dict[str, AssetMetadata] = {}
        
        # Compression settings
        self.enable_compression = True
        self.min_compression_size = 1024  # Don't compress files smaller than 1KB
        self.compression_level = 6  # Balance between compression ratio and speed
        
        # Statistics
        self.stats = {
            'assets_served': 0,
            'cache_hits': 0,
            'cache_misses': 0,
            'compressed_responses': 0,
            'cdn_hits': 0,
            'bytes_saved_compression': 0
        }
        
        # Initialize asset scanning
        self._scan_static_assets()
        
        logger.info(f"StaticAssetCache initialized with {len(self.asset_metadata)} assets")
    
    def _determine_asset_type(self, file_path: str) -> AssetType:
        """Determine asset type from file extension"""
        file_ext = Path(file_path).suffix.lower()
        
        for asset_type, extensions in self.ASSET_PATTERNS.items():
            if file_ext in extensions:
                return asset_type
        
        return AssetType.UNKNOWN
    
    def _generate_etag(self, file_path: str, file_stats: os.stat_result) -> str:
        """Generate ETag for file"""
        # Use file path, size, and modification time for ETag
        etag_data = f"{file_path}:{file_stats.st_size}:{file_stats.st_mtime}"
        return f'"{hashlib.md5(etag_data.encode()).hexdigest()}"'
    
    def _calculate_md5(self, content: bytes) -> str:
        """Calculate MD5 hash of file content"""
        return hashlib.md5(content).hexdigest()
    
    def _compress_content(self, content: bytes, compression_types: List[CompressionType]) -> Dict[CompressionType, bytes]:
        """Compress content using specified compression types"""
        compressed_versions = {CompressionType.NONE: content}
        
        if not self.enable_compression or len(content) < self.min_compression_size:
            return compressed_versions
        
        for comp_type in compression_types:
            try:
                if comp_type == CompressionType.GZIP:
                    compressed = gzip.compress(content, compresslevel=self.compression_level)
                    # Only keep if compression is beneficial (at least 10% reduction)
                    if len(compressed) < len(content) * 0.9:
                        compressed_versions[comp_type] = compressed
                        
                elif comp_type == CompressionType.BROTLI:
                    compressed = brotli.compress(content, quality=self.compression_level)
                    if len(compressed) < len(content) * 0.9:
                        compressed_versions[comp_type] = compressed
                        
            except Exception as e:
                logger.warning(f"Failed to compress with {comp_type.value}: {e}")
        
        return compressed_versions
    
    def _scan_static_assets(self):
        """Scan and index all static assets"""
        if not self.static_root.exists():
            logger.warning(f"Static root directory does not exist: {self.static_root}")
            return
        
        logger.info(f"Scanning static assets in {self.static_root}")
        
        for file_path in self.static_root.rglob('*'):
            if file_path.is_file():
                try:
                    self._index_asset(str(file_path))
                except Exception as e:
                    logger.error(f"Error indexing asset {file_path}: {e}")
        
        logger.info(f"Indexed {len(self.asset_metadata)} static assets")
    
    def _index_asset(self, file_path: str):
        """Index a single static asset"""
        path_obj = Path(file_path)
        
        if not path_obj.exists():
            return
        
        # Get file stats
        file_stats = path_obj.stat()
        
        # Determine asset type and content type
        asset_type = self._determine_asset_type(file_path)
        content_type, _ = mimetypes.guess_type(file_path)
        content_type = content_type or 'application/octet-stream'
        
        # Read file content
        with open(path_obj, 'rb') as f:
            content = f.read()
        
        # Generate metadata
        etag = self._generate_etag(file_path, file_stats)
        md5_hash = self._calculate_md5(content)
        
        # Determine appropriate compression types
        compression_types = [CompressionType.GZIP]
        if asset_type in [AssetType.JAVASCRIPT, AssetType.CSS, AssetType.DOCUMENT]:
            compression_types.append(CompressionType.BROTLI)
        
        # Compress content
        compressed_versions = self._compress_content(content, compression_types)
        
        # Calculate cache duration
        cache_duration = self.DEFAULT_CACHE_DURATIONS.get(asset_type, 3600)
        expires = datetime.now() + timedelta(seconds=cache_duration)
        
        # Build cache control header
        if asset_type in [AssetType.JAVASCRIPT, AssetType.CSS, AssetType.FONT]:
            cache_control = f"public, max-age={cache_duration}, immutable"
        else:
            cache_control = f"public, max-age={cache_duration}"
        
        # Create asset metadata
        relative_path = str(path_obj.relative_to(self.static_root))
        metadata = AssetMetadata(
            file_path=relative_path,
            content_type=content_type,
            asset_type=asset_type,
            file_size=file_stats.st_size,
            last_modified=datetime.fromtimestamp(file_stats.st_mtime),
            etag=etag,
            md5_hash=md5_hash,
            compressed_versions=compressed_versions,
            cache_control=cache_control,
            expires=expires
        )
        
        self.asset_metadata[relative_path] = metadata
        
        # Cache in Redis for persistence
        self._cache_asset_metadata(relative_path, metadata)
    
    def _cache_asset_metadata(self, asset_path: str, metadata: AssetMetadata):
        """Cache asset metadata in Redis"""
        cache_data = {
            'file_path': metadata.file_path,
            'content_type': metadata.content_type,
            'asset_type': metadata.asset_type.value,
            'file_size': metadata.file_size,
            'last_modified': metadata.last_modified.isoformat(),
            'etag': metadata.etag,
            'md5_hash': metadata.md5_hash,
            'cache_control': metadata.cache_control,
            'expires': metadata.expires.isoformat(),
            'version': metadata.version
        }
        
        # Don't cache the actual compressed content in Redis - too large
        # Store metadata only and compress on-demand
        
        self.redis_cache.set("static_asset_metadata", asset_path, cache_data, ttl=86400)
    
    def get_asset(self, asset_path: str, accept_encoding: str = "") -> Optional[Dict[str, Any]]:
        """
        Get static asset with appropriate compression and caching headers
        
        Returns:
            Dict with 'content', 'headers', 'status_code' if found, None otherwise
        """
        # Normalize path
        asset_path = asset_path.lstrip('/')
        
        # Check if asset exists in metadata
        metadata = self.asset_metadata.get(asset_path)
        if not metadata:
            # Try to load from Redis cache
            cached_metadata = self.redis_cache.get("static_asset_metadata", asset_path)
            if cached_metadata:
                metadata = self._deserialize_metadata(cached_metadata)
                self.asset_metadata[asset_path] = metadata
        
        if not metadata:
            self.stats['cache_misses'] += 1
            return None
        
        # Check if file still exists and hasn't been modified
        full_path = self.static_root / metadata.file_path
        if not full_path.exists():
            # Asset was deleted, remove from cache
            self._remove_asset_from_cache(asset_path)
            return None
        
        file_stats = full_path.stat()
        current_modified = datetime.fromtimestamp(file_stats.st_mtime)
        
        if current_modified > metadata.last_modified:
            # File was modified, re-index
            self._index_asset(str(full_path))
            metadata = self.asset_metadata[asset_path]
        
        # Determine best compression type based on Accept-Encoding
        compression_type = self._choose_compression(accept_encoding, metadata.compressed_versions.keys())
        
        # Get compressed content
        if compression_type in metadata.compressed_versions:
            content = metadata.compressed_versions[compression_type]
            if compression_type != CompressionType.NONE:
                self.stats['compressed_responses'] += 1
                self.stats['bytes_saved_compression'] += metadata.file_size - len(content)
        else:
            # Fallback to uncompressed
            content = metadata.compressed_versions[CompressionType.NONE]
        
        # Build response headers
        headers = {
            'Content-Type': metadata.content_type,
            'Content-Length': str(len(content)),
            'ETag': metadata.etag,
            'Last-Modified': metadata.last_modified.strftime('%a, %d %b %Y %H:%M:%S GMT'),
            'Cache-Control': metadata.cache_control,
            'Expires': metadata.expires.strftime('%a, %d %b %Y %H:%M:%S GMT')
        }
        
        # Add compression header if compressed
        if compression_type != CompressionType.NONE:
            headers['Content-Encoding'] = compression_type.value
            # Add Vary header to indicate compression varies by Accept-Encoding
            headers['Vary'] = 'Accept-Encoding'
        
        # Add security headers for certain asset types
        if metadata.asset_type == AssetType.JAVASCRIPT:
            headers['X-Content-Type-Options'] = 'nosniff'
        
        self.stats['assets_served'] += 1
        self.stats['cache_hits'] += 1
        
        return {
            'content': content,
            'headers': headers,
            'status_code': 200
        }
    
    def _choose_compression(self, accept_encoding: str, available_compressions: List[CompressionType]) -> CompressionType:
        """Choose best compression type based on Accept-Encoding header"""
        if not accept_encoding:
            return CompressionType.NONE
        
        accept_encoding = accept_encoding.lower()
        
        # Prefer Brotli if available and supported
        if CompressionType.BROTLI in available_compressions and 'br' in accept_encoding:
            return CompressionType.BROTLI
        
        # Fall back to Gzip
        if CompressionType.GZIP in available_compressions and 'gzip' in accept_encoding:
            return CompressionType.GZIP
        
        return CompressionType.NONE
    
    def _deserialize_metadata(self, cached_data: Dict[str, Any]) -> AssetMetadata:
        """Deserialize asset metadata from cache"""
        return AssetMetadata(
            file_path=cached_data['file_path'],
            content_type=cached_data['content_type'],
            asset_type=AssetType(cached_data['asset_type']),
            file_size=cached_data['file_size'],
            last_modified=datetime.fromisoformat(cached_data['last_modified']),
            etag=cached_data['etag'],
            md5_hash=cached_data['md5_hash'],
            compressed_versions={},  # Will be populated on-demand
            cache_control=cached_data['cache_control'],
            expires=datetime.fromisoformat(cached_data['expires']),
            version=cached_data.get('version', '1.0')
        )
    
    def _remove_asset_from_cache(self, asset_path: str):
        """Remove asset from cache"""
        if asset_path in self.asset_metadata:
            del self.asset_metadata[asset_path]
        
        # Remove from Redis
        cache_key = f"static_asset_metadata:{asset_path}"
        self.redis_cache.redis.delete(cache_key)
    
    def handle_conditional_request(self, asset_path: str, if_none_match: str = None, 
                                 if_modified_since: str = None) -> Optional[Dict[str, Any]]:
        """Handle conditional requests (If-None-Match, If-Modified-Since)"""
        metadata = self.asset_metadata.get(asset_path)
        if not metadata:
            return None
        
        # Check If-None-Match (ETag)
        if if_none_match and if_none_match == metadata.etag:
            return {
                'status_code': 304,  # Not Modified
                'headers': {
                    'ETag': metadata.etag,
                    'Cache-Control': metadata.cache_control,
                    'Expires': metadata.expires.strftime('%a, %d %b %Y %H:%M:%S GMT')
                },
                'content': b''
            }
        
        # Check If-Modified-Since
        if if_modified_since:
            try:
                client_date = datetime.strptime(if_modified_since, '%a, %d %b %Y %H:%M:%S GMT')
                if metadata.last_modified <= client_date:
                    return {
                        'status_code': 304,
                        'headers': {
                            'ETag': metadata.etag,
                            'Last-Modified': metadata.last_modified.strftime('%a, %d %b %Y %H:%M:%S GMT'),
                            'Cache-Control': metadata.cache_control
                        },
                        'content': b''
                    }
            except ValueError:
                pass  # Invalid date format
        
        return None
    
    def invalidate_asset(self, asset_path: str):
        """Invalidate a specific asset"""
        asset_path = asset_path.lstrip('/')
        
        # Remove from memory cache
        if asset_path in self.asset_metadata:
            del self.asset_metadata[asset_path]
        
        # Remove from Redis
        self.redis_cache.invalidate(f"static_asset_metadata:{asset_path}", reason="asset_invalidation")
        
        # Purge from CDN if configured
        if self.cdn_config.enabled:
            self._purge_from_cdn(asset_path)
        
        logger.info(f"Invalidated static asset: {asset_path}")
    
    def invalidate_by_pattern(self, pattern: str):
        """Invalidate assets matching a pattern"""
        matching_assets = [
            asset_path for asset_path in self.asset_metadata.keys()
            if pattern in asset_path
        ]
        
        for asset_path in matching_assets:
            self.invalidate_asset(asset_path)
        
        logger.info(f"Invalidated {len(matching_assets)} assets matching pattern: {pattern}")
    
    def _purge_from_cdn(self, asset_path: str):
        """Purge asset from CDN"""
        if not self.cdn_config.purge_endpoint:
            return
        
        try:
            import requests
            
            purge_url = f"{self.cdn_config.purge_endpoint}/purge"
            headers = {}
            
            if self.cdn_config.api_key:
                headers['Authorization'] = f"Bearer {self.cdn_config.api_key}"
            
            data = {
                'files': [f"{self.cdn_config.base_url}/{asset_path}"]
            }
            
            response = requests.post(purge_url, json=data, headers=headers, timeout=10)
            
            if response.status_code == 200:
                logger.info(f"Successfully purged {asset_path} from CDN")
            else:
                logger.warning(f"CDN purge failed for {asset_path}: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Error purging {asset_path} from CDN: {e}")
    
    def refresh_asset_cache(self):
        """Refresh the entire asset cache"""
        logger.info("Refreshing static asset cache...")
        
        # Clear current cache
        self.asset_metadata.clear()
        
        # Re-scan assets
        self._scan_static_assets()
        
        logger.info(f"Asset cache refreshed with {len(self.asset_metadata)} assets")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get static asset cache statistics"""
        stats = dict(self.stats)
        
        # Add asset type breakdown
        asset_type_counts = {}
        total_size = 0
        
        for metadata in self.asset_metadata.values():
            asset_type = metadata.asset_type.value
            asset_type_counts[asset_type] = asset_type_counts.get(asset_type, 0) + 1
            total_size += metadata.file_size
        
        stats['asset_type_counts'] = asset_type_counts
        stats['total_assets'] = len(self.asset_metadata)
        stats['total_size_mb'] = total_size / (1024 * 1024)
        
        # Calculate hit rate
        total_requests = stats['cache_hits'] + stats['cache_misses']
        if total_requests > 0:
            stats['hit_rate'] = stats['cache_hits'] / total_requests
        else:
            stats['hit_rate'] = 0.0
        
        return stats
    
    def optimize_assets(self):
        """Optimize asset serving performance"""
        logger.info("Optimizing static asset cache...")
        
        # Remove expired metadata
        now = datetime.now()
        expired_assets = [
            asset_path for asset_path, metadata in self.asset_metadata.items()
            if metadata.expires < now
        ]
        
        for asset_path in expired_assets:
            self._remove_asset_from_cache(asset_path)
        
        # Log optimization results
        if expired_assets:
            logger.info(f"Removed {len(expired_assets)} expired asset entries")
        
        logger.info("Static asset cache optimization completed")


def create_static_asset_middleware(asset_cache: StaticAssetCache, url_prefix: str = '/static/'):
    """
    Create middleware for serving static assets
    
    Example usage with Flask:
        app.wsgi_app = create_static_asset_middleware(asset_cache)(app.wsgi_app)
    """
    def static_middleware(app):
        def middleware(environ, start_response):
            path_info = environ.get('PATH_INFO', '')
            
            # Check if this is a static asset request
            if path_info.startswith(url_prefix):
                asset_path = path_info[len(url_prefix):]
                
                # Handle conditional requests
                if_none_match = environ.get('HTTP_IF_NONE_MATCH')
                if_modified_since = environ.get('HTTP_IF_MODIFIED_SINCE')
                
                if if_none_match or if_modified_since:
                    conditional_response = asset_cache.handle_conditional_request(
                        asset_path, if_none_match, if_modified_since
                    )
                    if conditional_response:
                        status = f"{conditional_response['status_code']} Not Modified"
                        headers = list(conditional_response['headers'].items())
                        start_response(status, headers)
                        return [conditional_response['content']]
                
                # Get asset
                accept_encoding = environ.get('HTTP_ACCEPT_ENCODING', '')
                asset_response = asset_cache.get_asset(asset_path, accept_encoding)
                
                if asset_response:
                    status = f"{asset_response['status_code']} OK"
                    headers = list(asset_response['headers'].items())
                    start_response(status, headers)
                    return [asset_response['content']]
            
            # Not a static asset request, pass through
            return app(environ, start_response)
        
        return middleware
    return static_middleware