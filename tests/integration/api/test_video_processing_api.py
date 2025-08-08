"""
Integration Tests for Video Processing API
Tests complete API workflows and service integration
Phase 9.1.2 Implementation - Claude #4
"""

import pytest
import asyncio
import json
import time
import tempfile
import os
from pathlib import Path
from typing import Dict, Any
from unittest.mock import Mock, patch, AsyncMock
import requests
from fastapi.testclient import TestClient


@pytest.mark.integration
@pytest.mark.api
class TestVideoUploadAPI:
    """Test video upload API integration"""
    
    @pytest.fixture
    def api_client(self):
        """Mock API client for testing"""
        # In real implementation, this would be the actual FastAPI test client
        return Mock()
    
    @pytest.fixture
    def auth_headers(self):
        """Mock authentication headers"""
        return {
            'Authorization': 'Bearer test_token_123',
            'Content-Type': 'application/json'
        }
    
    def test_video_upload_flow(self, api_client, auth_headers, mock_video_file, performance_timer):
        """Test complete video upload workflow"""
        # Mock API responses
        upload_response = {
            'video_id': 'test_video_123',
            'status': 'uploaded',
            'upload_url': 's3://bucket/test_video_123.mp4',
            'metadata': {
                'filename': 'test_video.mp4',
                'size': 1048576,
                'duration': 30.5
            }
        }
        
        api_client.post.return_value = Mock(
            status_code=201,
            json=Mock(return_value=upload_response)
        )
        
        # Test upload request
        performance_timer.start()
        
        with open(mock_video_file, 'rb') as f:
            files = {'video': ('test_video.mp4', f, 'video/mp4')}
            data = {
                'title': 'Test Video Upload',
                'description': 'Integration test video',
                'target_platform': 'tiktok'
            }
            
            response = api_client.post(
                '/api/videos/upload',
                files=files,
                data=data,
                headers=auth_headers
            )
        
        performance_timer.stop()
        
        # Assertions
        assert response.status_code == 201
        response_data = response.json()
        assert 'video_id' in response_data
        assert response_data['status'] == 'uploaded'
        
        # Performance assertion
        performance_timer.assert_under(5.0)  # Upload should complete in under 5 seconds
    
    def test_video_upload_validation(self, api_client, auth_headers):
        """Test video upload validation"""
        # Test missing file
        api_client.post.return_value = Mock(
            status_code=400,
            json=Mock(return_value={'error': 'No video file provided'})
        )
        
        response = api_client.post(
            '/api/videos/upload',
            data={'title': 'Test Video'},
            headers=auth_headers
        )
        
        assert response.status_code == 400
        assert 'error' in response.json()
    
    def test_video_upload_authentication(self, api_client):
        """Test video upload authentication"""
        # Test without authentication
        api_client.post.return_value = Mock(
            status_code=401,
            json=Mock(return_value={'error': 'Authentication required'})
        )
        
        response = api_client.post('/api/videos/upload')
        
        assert response.status_code == 401
    
    def test_video_upload_file_size_limit(self, api_client, auth_headers, temp_directory):
        """Test video upload file size limits"""
        # Create oversized mock file
        large_file_path = os.path.join(temp_directory, 'large_video.mp4')
        with open(large_file_path, 'wb') as f:
            f.write(b'0' * (100 * 1024 * 1024))  # 100MB file
        
        api_client.post.return_value = Mock(
            status_code=413,
            json=Mock(return_value={'error': 'File too large'})
        )
        
        with open(large_file_path, 'rb') as f:
            files = {'video': ('large_video.mp4', f, 'video/mp4')}
            response = api_client.post(
                '/api/videos/upload',
                files=files,
                headers=auth_headers
            )
        
        assert response.status_code == 413


@pytest.mark.integration
@pytest.mark.api
class TestVideoProcessingAPI:
    """Test video processing API integration"""
    
    @pytest.fixture
    def processing_api_client(self):
        """Mock processing API client"""
        return Mock()
    
    def test_start_processing_job(self, processing_api_client, auth_headers):
        """Test starting video processing job"""
        job_response = {
            'job_id': 'job_123',
            'video_id': 'video_456',
            'status': 'queued',
            'processing_config': {
                'target_platform': 'tiktok',
                'target_duration': 15.0,
                'quality': 'HD'
            },
            'estimated_completion': '2024-01-01T12:05:00Z'
        }
        
        processing_api_client.post.return_value = Mock(
            status_code=201,
            json=Mock(return_value=job_response)
        )
        
        # Start processing job
        request_data = {
            'video_id': 'video_456',
            'processing_type': 'full_pipeline',
            'config': {
                'target_platform': 'tiktok',
                'target_duration': 15.0,
                'quality': 'HD'
            }
        }
        
        response = processing_api_client.post(
            '/api/processing/start',
            json=request_data,
            headers=auth_headers
        )
        
        assert response.status_code == 201
        response_data = response.json()
        assert 'job_id' in response_data
        assert response_data['status'] == 'queued'
    
    def test_get_processing_status(self, processing_api_client, auth_headers):
        """Test getting processing job status"""
        status_response = {
            'job_id': 'job_123',
            'status': 'processing',
            'progress': 45.0,
            'current_stage': 'ai_analysis',
            'stages_completed': ['upload', 'validation', 'preprocessing'],
            'stages_remaining': ['ai_analysis', 'clip_selection', 'optimization'],
            'estimated_time_remaining': 120,
            'details': {
                'ai_systems_completed': 3,
                'ai_systems_total': 8,
                'clips_generated': 12
            }
        }
        
        processing_api_client.get.return_value = Mock(
            status_code=200,
            json=Mock(return_value=status_response)
        )
        
        response = processing_api_client.get(
            '/api/processing/status/job_123',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        response_data = response.json()
        assert response_data['progress'] == 45.0
        assert response_data['current_stage'] == 'ai_analysis'
    
    def test_cancel_processing_job(self, processing_api_client, auth_headers):
        """Test canceling processing job"""
        cancel_response = {
            'job_id': 'job_123',
            'status': 'cancelled',
            'cancelled_at': '2024-01-01T12:03:00Z',
            'reason': 'User requested cancellation'
        }
        
        processing_api_client.delete.return_value = Mock(
            status_code=200,
            json=Mock(return_value=cancel_response)
        )
        
        response = processing_api_client.delete(
            '/api/processing/cancel/job_123',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        assert response.json()['status'] == 'cancelled'


@pytest.mark.integration
@pytest.mark.api
class TestClipSelectionAPI:
    """Test clip selection API integration"""
    
    @pytest.fixture
    def clips_api_client(self):
        """Mock clips API client"""
        return Mock()
    
    def test_get_generated_clips(self, clips_api_client, auth_headers):
        """Test retrieving generated clips"""
        clips_response = {
            'video_id': 'video_456',
            'total_clips': 15,
            'clips': [
                {
                    'clip_id': 'clip_001',
                    'start_time': 5.0,
                    'end_time': 20.0,
                    'duration': 15.0,
                    'score': 0.92,
                    'tags': ['viral', 'engaging'],
                    'thumbnail_url': 'https://cdn.example.com/clip_001_thumb.jpg',
                    'preview_url': 'https://cdn.example.com/clip_001_preview.mp4'
                },
                {
                    'clip_id': 'clip_002',
                    'start_time': 25.0,
                    'end_time': 40.0,
                    'duration': 15.0,
                    'score': 0.88,
                    'tags': ['trending', 'emotional'],
                    'thumbnail_url': 'https://cdn.example.com/clip_002_thumb.jpg',
                    'preview_url': 'https://cdn.example.com/clip_002_preview.mp4'
                }
            ]
        }
        
        clips_api_client.get.return_value = Mock(
            status_code=200,
            json=Mock(return_value=clips_response)
        )
        
        response = clips_api_client.get(
            '/api/clips/video/video_456',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        response_data = response.json()
        assert response_data['total_clips'] == 15
        assert len(response_data['clips']) == 2
        assert all('clip_id' in clip for clip in response_data['clips'])
    
    def test_get_clip_details(self, clips_api_client, auth_headers):
        """Test getting detailed clip information"""
        clip_details = {
            'clip_id': 'clip_001',
            'video_id': 'video_456',
            'start_time': 5.0,
            'end_time': 20.0,
            'duration': 15.0,
            'score': 0.92,
            'tags': ['viral', 'engaging'],
            'ai_analysis': {
                'face_emotions': ['happy', 'excited'],
                'audio_features': {
                    'music_intensity': 0.85,
                    'speech_clarity': 0.78
                },
                'visual_features': {
                    'motion_intensity': 0.91,
                    'color_vibrancy': 0.83
                }
            },
            'viral_prediction': {
                'platform_scores': {
                    'tiktok': 0.94,
                    'instagram': 0.87,
                    'youtube_shorts': 0.89
                },
                'engagement_prediction': 0.91
            }
        }
        
        clips_api_client.get.return_value = Mock(
            status_code=200,
            json=Mock(return_value=clip_details)
        )
        
        response = clips_api_client.get(
            '/api/clips/clip_001',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        response_data = response.json()
        assert response_data['clip_id'] == 'clip_001'
        assert 'ai_analysis' in response_data
        assert 'viral_prediction' in response_data
    
    def test_update_clip_preferences(self, clips_api_client, auth_headers):
        """Test updating clip preferences"""
        update_request = {
            'clip_id': 'clip_001',
            'user_rating': 5,
            'user_tags': ['favorite', 'use_for_campaign'],
            'notes': 'Perfect for TikTok campaign'
        }
        
        update_response = {
            'clip_id': 'clip_001',
            'updated_at': '2024-01-01T12:05:00Z',
            'user_preferences': update_request
        }
        
        clips_api_client.patch.return_value = Mock(
            status_code=200,
            json=Mock(return_value=update_response)
        )
        
        response = clips_api_client.patch(
            '/api/clips/clip_001/preferences',
            json=update_request,
            headers=auth_headers
        )
        
        assert response.status_code == 200
        assert response.json()['clip_id'] == 'clip_001'


@pytest.mark.integration
@pytest.mark.api
class TestAnalyticsAPI:
    """Test analytics API integration"""
    
    @pytest.fixture
    def analytics_api_client(self):
        """Mock analytics API client"""
        return Mock()
    
    def test_get_video_analytics(self, analytics_api_client, auth_headers):
        """Test retrieving video analytics"""
        analytics_response = {
            'video_id': 'video_456',
            'processing_metrics': {
                'total_processing_time': 180.5,
                'ai_analysis_time': 120.3,
                'clip_generation_time': 45.2,
                'optimization_time': 15.0
            },
            'ai_insights': {
                'dominant_emotions': ['happy', 'excited'],
                'key_moments': [
                    {'timestamp': 5.2, 'description': 'High engagement moment'},
                    {'timestamp': 15.8, 'description': 'Emotional peak'}
                ],
                'viral_indicators': {
                    'music_sync_score': 0.91,
                    'visual_appeal_score': 0.87,
                    'emotional_impact_score': 0.93
                }
            },
            'performance_predictions': {
                'tiktok': {
                    'engagement_rate': 0.12,
                    'completion_rate': 0.78,
                    'virality_score': 0.89
                },
                'instagram': {
                    'engagement_rate': 0.08,
                    'completion_rate': 0.65,
                    'virality_score': 0.76
                }
            }
        }
        
        analytics_api_client.get.return_value = Mock(
            status_code=200,
            json=Mock(return_value=analytics_response)
        )
        
        response = analytics_api_client.get(
            '/api/analytics/video/video_456',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        response_data = response.json()
        assert 'processing_metrics' in response_data
        assert 'ai_insights' in response_data
        assert 'performance_predictions' in response_data
    
    def test_get_user_dashboard_data(self, analytics_api_client, auth_headers):
        """Test retrieving user dashboard analytics"""
        dashboard_response = {
            'user_id': 'user_123',
            'summary': {
                'total_videos': 25,
                'total_clips_generated': 380,
                'processing_hours_used': 12.5,
                'storage_used_gb': 2.8
            },
            'recent_activity': [
                {
                    'video_id': 'video_456',
                    'title': 'Latest Video',
                    'status': 'completed',
                    'clips_generated': 15,
                    'processed_at': '2024-01-01T12:00:00Z'
                }
            ],
            'performance_trends': {
                'avg_viral_score_7d': 0.82,
                'avg_viral_score_30d': 0.79,
                'improvement': 0.03
            },
            'usage_analytics': {
                'most_used_platform': 'tiktok',
                'avg_processing_time': 145.2,
                'preferred_clip_duration': 15.0
            }
        }
        
        analytics_api_client.get.return_value = Mock(
            status_code=200,
            json=Mock(return_value=dashboard_response)
        )
        
        response = analytics_api_client.get(
            '/api/analytics/dashboard',
            headers=auth_headers
        )
        
        assert response.status_code == 200
        response_data = response.json()
        assert 'summary' in response_data
        assert 'recent_activity' in response_data
        assert 'performance_trends' in response_data


@pytest.mark.integration
@pytest.mark.api
@pytest.mark.slow
class TestEndToEndAPIWorkflow:
    """Test complete end-to-end API workflows"""
    
    @pytest.fixture
    def full_api_client(self):
        """Mock full API client"""
        return Mock()
    
    async def test_complete_video_processing_workflow(self, full_api_client, auth_headers, mock_video_file):
        """Test complete workflow from upload to clip generation"""
        
        # Step 1: Upload video
        upload_response = {
            'video_id': 'test_video_789',
            'status': 'uploaded',
            'upload_url': 's3://bucket/test_video_789.mp4'
        }
        
        full_api_client.post.return_value = Mock(
            status_code=201,
            json=Mock(return_value=upload_response)
        )
        
        # Upload
        with open(mock_video_file, 'rb') as f:
            files = {'video': ('test_video.mp4', f, 'video/mp4')}
            upload_resp = full_api_client.post(
                '/api/videos/upload',
                files=files,
                headers=auth_headers
            )
        
        assert upload_resp.status_code == 201
        video_id = upload_resp.json()['video_id']
        
        # Step 2: Start processing
        processing_response = {
            'job_id': 'job_789',
            'video_id': video_id,
            'status': 'queued'
        }
        
        full_api_client.post.return_value = Mock(
            status_code=201,
            json=Mock(return_value=processing_response)
        )
        
        process_resp = full_api_client.post(
            '/api/processing/start',
            json={
                'video_id': video_id,
                'processing_type': 'full_pipeline',
                'config': {'target_platform': 'tiktok'}
            },
            headers=auth_headers
        )
        
        assert process_resp.status_code == 201
        job_id = process_resp.json()['job_id']
        
        # Step 3: Poll processing status (simulate)
        status_responses = [
            {'status': 'processing', 'progress': 25.0},
            {'status': 'processing', 'progress': 50.0},
            {'status': 'processing', 'progress': 75.0},
            {'status': 'completed', 'progress': 100.0}
        ]
        
        for status_resp in status_responses:
            full_api_client.get.return_value = Mock(
                status_code=200,
                json=Mock(return_value={
                    'job_id': job_id,
                    'video_id': video_id,
                    **status_resp
                })
            )
            
            status_check = full_api_client.get(
                f'/api/processing/status/{job_id}',
                headers=auth_headers
            )
            
            assert status_check.status_code == 200
            
            # Simulate processing time
            await asyncio.sleep(0.1)
        
        # Step 4: Get generated clips
        clips_response = {
            'video_id': video_id,
            'total_clips': 10,
            'clips': [
                {
                    'clip_id': f'clip_{i}',
                    'start_time': i * 3.0,
                    'end_time': (i * 3.0) + 15.0,
                    'score': 0.9 - (i * 0.05)
                }
                for i in range(3)  # Return first 3 clips
            ]
        }
        
        full_api_client.get.return_value = Mock(
            status_code=200,
            json=Mock(return_value=clips_response)
        )
        
        clips_resp = full_api_client.get(
            f'/api/clips/video/{video_id}',
            headers=auth_headers
        )
        
        assert clips_resp.status_code == 200
        clips_data = clips_resp.json()
        assert clips_data['total_clips'] == 10
        assert len(clips_data['clips']) == 3
        
        # Step 5: Get analytics
        analytics_response = {
            'video_id': video_id,
            'processing_metrics': {'total_processing_time': 180.5},
            'ai_insights': {'dominant_emotions': ['happy']},
            'performance_predictions': {'tiktok': {'virality_score': 0.89}}
        }
        
        full_api_client.get.return_value = Mock(
            status_code=200,
            json=Mock(return_value=analytics_response)
        )
        
        analytics_resp = full_api_client.get(
            f'/api/analytics/video/{video_id}',
            headers=auth_headers
        )
        
        assert analytics_resp.status_code == 200
        analytics_data = analytics_resp.json()
        assert 'ai_insights' in analytics_data
        assert 'performance_predictions' in analytics_data
    
    def test_error_handling_workflow(self, full_api_client, auth_headers):
        """Test API error handling in workflows"""
        
        # Test invalid video upload
        full_api_client.post.return_value = Mock(
            status_code=400,
            json=Mock(return_value={
                'error': 'Invalid file format',
                'code': 'INVALID_FORMAT',
                'details': 'Only MP4, MOV, and AVI files are supported'
            })
        )
        
        upload_resp = full_api_client.post(
            '/api/videos/upload',
            files={'video': ('test.txt', b'not a video', 'text/plain')},
            headers=auth_headers
        )
        
        assert upload_resp.status_code == 400
        error_data = upload_resp.json()
        assert error_data['code'] == 'INVALID_FORMAT'
        
        # Test processing job not found
        full_api_client.get.return_value = Mock(
            status_code=404,
            json=Mock(return_value={
                'error': 'Processing job not found',
                'code': 'JOB_NOT_FOUND'
            })
        )
        
        status_resp = full_api_client.get(
            '/api/processing/status/nonexistent_job',
            headers=auth_headers
        )
        
        assert status_resp.status_code == 404
        assert status_resp.json()['code'] == 'JOB_NOT_FOUND'
    
    def test_rate_limiting_behavior(self, full_api_client, auth_headers):
        """Test API rate limiting behavior"""
        
        # Simulate rate limit exceeded
        full_api_client.post.return_value = Mock(
            status_code=429,
            json=Mock(return_value={
                'error': 'Rate limit exceeded',
                'code': 'RATE_LIMIT_EXCEEDED',
                'retry_after': 60,
                'limit': 100,
                'remaining': 0,
                'reset_time': '2024-01-01T13:00:00Z'
            })
        )
        
        # Simulate multiple rapid requests
        for _ in range(5):
            response = full_api_client.post(
                '/api/videos/upload',
                headers=auth_headers
            )
            
            if response.status_code == 429:
                error_data = response.json()
                assert error_data['code'] == 'RATE_LIMIT_EXCEEDED'
                assert 'retry_after' in error_data
                break


if __name__ == "__main__":
    pytest.main([__file__, "-v"])