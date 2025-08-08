"""
Test Suite for Platform-Native Notifications
"""

import asyncio
import platform
import pytest
from unittest.mock import Mock, patch, AsyncMock
import json
from datetime import datetime

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent))

from backend.gui.notifications.platform_notifications import (
    PlatformNotificationManager,
    WindowsNotificationHandler,
    MacOSNotificationHandler,
    LinuxNotificationHandler,
    FallbackNotificationHandler
)


class TestPlatformNotificationManager:
    """Test platform notification manager"""
    
    @pytest.fixture
    def notification_manager(self):
        """Create notification manager with mocked handler"""
        manager = PlatformNotificationManager()
        manager.handler = Mock()
        manager.handler.send_notification = AsyncMock(return_value=True)
        return manager
    
    @pytest.mark.asyncio
    async def test_batch_completion_notification(self, notification_manager):
        """Test batch completion notification"""
        batch_info = {
            'batch_id': 'test_batch_001',
            'video_count': 10,
            'successful_videos': 10,
            'total_duration': 120.5
        }
        
        success = await notification_manager.notify_batch_completed(batch_info)
        
        assert success
        assert notification_manager.handler.send_notification.called
        
        # Check notification content
        call_args = notification_manager.handler.send_notification.call_args[0][0]
        assert call_args['type'] == 'batch_completed'
        assert call_args['title'] == 'Batch Processing Complete'
        assert 'Successfully processed 10 videos' in call_args['message']
        assert call_args['batch_id'] == 'test_batch_001'
        assert call_args['urgency'] == 'normal'
    
    @pytest.mark.asyncio
    async def test_batch_error_notification(self, notification_manager):
        """Test batch error notification"""
        batch_info = {
            'batch_id': 'test_batch_002',
            'video_count': 5
        }
        error_details = "GPU memory allocation failed"
        
        success = await notification_manager.notify_batch_error(batch_info, error_details)
        
        assert success
        assert notification_manager.handler.send_notification.called
        
        # Check notification content
        call_args = notification_manager.handler.send_notification.call_args[0][0]
        assert call_args['type'] == 'batch_error'
        assert call_args['title'] == 'Batch Processing Error'
        assert 'GPU memory allocation failed' in call_args['message']
        assert call_args['urgency'] == 'critical'
    
    @pytest.mark.asyncio
    async def test_batch_progress_notification(self, notification_manager):
        """Test batch progress notification"""
        batch_info = {
            'batch_id': 'test_batch_003',
            'video_count': 20
        }
        
        # Test 50% progress
        success = await notification_manager.notify_batch_progress(batch_info, 50.0)
        assert success
        
        # Test 75% progress
        success = await notification_manager.notify_batch_progress(batch_info, 75.0)
        assert success
        
        # Test that we sent 2 progress notifications
        assert notification_manager.handler.send_notification.call_count == 2
    
    @pytest.mark.asyncio
    async def test_notification_history(self, notification_manager):
        """Test notification history functionality"""
        batch_info = {
            'batch_id': 'test_batch_004',
            'video_count': 5,
            'successful_videos': 5,
            'total_duration': 30.0
        }
        
        # Send notification
        await notification_manager.notify_batch_completed(batch_info)
        
        # Check history
        history = notification_manager.get_notification_history()
        assert len(history) == 1
        assert history[0]['type'] == 'batch_completed'
        assert history[0]['batch_id'] == 'test_batch_004'
        
        # Clear history
        notification_manager.clear_notification_history()
        history = notification_manager.get_notification_history()
        assert len(history) == 0
    
    def test_message_formatting(self, notification_manager):
        """Test message formatting methods"""
        # Test successful batch completion
        batch_info = {
            'video_count': 10,
            'successful_videos': 10,
            'total_duration': 45.2
        }
        message = notification_manager._format_batch_completion_message(batch_info)
        assert "Successfully processed 10 videos in 45.2s" == message
        
        # Test partial success
        batch_info['successful_videos'] = 8
        message = notification_manager._format_batch_completion_message(batch_info)
        assert "Processed 8/10 videos in 45.2s (2 failed)" == message
        
        # Test error message
        error_details = "Connection timeout after 30 seconds"
        message = notification_manager._format_batch_error_message(batch_info, error_details)
        assert "Connection timeout after 30 seconds" in message
        
        # Test progress message
        message = notification_manager._format_batch_progress_message(batch_info, 75.0)
        assert "Processing batch: 7/10 videos (75% complete)" == message


class TestNotificationHandlers:
    """Test individual notification handlers"""
    
    @pytest.mark.asyncio
    async def test_windows_handler_initialization(self):
        """Test Windows notification handler"""
        handler = WindowsNotificationHandler()
        assert handler.app_id == "AurielAI.BatchProcessor"
    
    @pytest.mark.asyncio
    async def test_macos_handler(self):
        """Test macOS notification handler"""
        handler = MacOSNotificationHandler()
        
        notification = {
            'title': 'Test Title',
            'message': 'Test Message',
            'urgency': 'normal'
        }
        
        # Mock the subprocess execution
        with patch('asyncio.create_subprocess_exec') as mock_subprocess:
            mock_process = Mock()
            mock_process.communicate = AsyncMock(return_value=(b'', b''))
            mock_process.returncode = 0
            mock_subprocess.return_value = mock_process
            
            success = await handler.send_notification(notification)
            assert success
            
            # Verify osascript was called
            mock_subprocess.assert_called_once()
            args = mock_subprocess.call_args[0]
            assert args[0] == 'osascript'
            assert 'Test Title' in args[2]
            assert 'Test Message' in args[2]
    
    @pytest.mark.asyncio
    async def test_linux_handler(self):
        """Test Linux notification handler"""
        handler = LinuxNotificationHandler()
        
        notification = {
            'title': 'Test Title',
            'message': 'Test Message',
            'urgency': 'normal'
        }
        
        # Mock successful notify-send
        with patch('asyncio.create_subprocess_exec') as mock_subprocess:
            mock_process = Mock()
            mock_process.communicate = AsyncMock(return_value=(b'', b''))
            mock_process.returncode = 0
            mock_subprocess.return_value = mock_process
            
            success = await handler.send_notification(notification)
            assert success
            
            # Verify notify-send was called
            mock_subprocess.assert_called_once()
            args = mock_subprocess.call_args[0]
            assert args[0] == 'notify-send'
            assert 'Test Title' in args
            assert 'Test Message' in args
    
    @pytest.mark.asyncio
    async def test_linux_handler_fallback_to_zenity(self):
        """Test Linux handler fallback to zenity"""
        handler = LinuxNotificationHandler()
        
        notification = {
            'title': 'Test Title',
            'message': 'Test Message',
            'urgency': 'normal'
        }
        
        # Mock notify-send failure and zenity success
        with patch('asyncio.create_subprocess_exec') as mock_subprocess:
            # First call (notify-send) fails
            # Second call (zenity) succeeds
            mock_subprocess.side_effect = [
                asyncio.create_subprocess_exec.__wrapped__('false'),  # notify-send fails
                Mock()  # zenity succeeds (we return True without waiting)
            ]
            
            # Mock FileNotFoundError for notify-send
            with patch.object(handler, '_send_notify_send', return_value=False):
                with patch.object(handler, '_send_zenity_notification', return_value=True):
                    success = await handler.send_notification(notification)
                    assert success
    
    @pytest.mark.asyncio
    async def test_fallback_handler(self):
        """Test fallback notification handler"""
        handler = FallbackNotificationHandler()
        
        notification = {
            'title': 'Test Title',
            'message': 'Test Message',
            'timestamp': datetime.now().isoformat(),
            'urgency': 'normal'
        }
        
        # Mock file operations
        with patch('builtins.open', create=True) as mock_open:
            mock_file = Mock()
            mock_open.return_value.__enter__.return_value = mock_file
            
            success = await handler.send_notification(notification)
            assert success
            
            # Verify file was written
            mock_open.assert_called_once()
            mock_file.write.assert_called_once()


class TestPlatformDetection:
    """Test platform detection and handler selection"""
    
    def test_platform_handler_selection(self):
        """Test that correct handler is selected for each platform"""
        # Mock Windows
        with patch('platform.system', return_value='Windows'):
            manager = PlatformNotificationManager()
            assert isinstance(manager.handler, WindowsNotificationHandler)
        
        # Mock macOS
        with patch('platform.system', return_value='Darwin'):
            manager = PlatformNotificationManager()
            assert isinstance(manager.handler, MacOSNotificationHandler)
        
        # Mock Linux
        with patch('platform.system', return_value='Linux'):
            manager = PlatformNotificationManager()
            assert isinstance(manager.handler, LinuxNotificationHandler)
        
        # Mock unsupported platform
        with patch('platform.system', return_value='FreeBSD'):
            manager = PlatformNotificationManager()
            assert isinstance(manager.handler, FallbackNotificationHandler)


class TestIntegrationFunctions:
    """Test convenience integration functions"""
    
    @pytest.mark.asyncio
    async def test_convenience_functions(self):
        """Test convenience functions for batch notifications"""
        batch_info = {
            'batch_id': 'test_batch_005',
            'video_count': 3,
            'successful_videos': 3,
            'total_duration': 15.0
        }
        
        # Mock the notification manager
        with patch('src.gui.notifications.platform_notifications.PlatformNotificationManager') as mock_manager_class:
            mock_manager = Mock()
            mock_manager.notify_batch_completed = AsyncMock(return_value=True)
            mock_manager.notify_batch_error = AsyncMock(return_value=True)
            mock_manager.notify_batch_progress = AsyncMock(return_value=True)
            mock_manager_class.return_value = mock_manager
            
            # Import functions after mocking
            from backend.gui.notifications.platform_notifications import (
                notify_batch_completed,
                notify_batch_error,
                notify_batch_progress
            )
            
            # Test batch completion
            success = await notify_batch_completed(batch_info)
            assert success
            mock_manager.notify_batch_completed.assert_called_once_with(batch_info)
            
            # Test batch error
            success = await notify_batch_error(batch_info, "Test error")
            assert success
            mock_manager.notify_batch_error.assert_called_once_with(batch_info, "Test error")
            
            # Test batch progress
            success = await notify_batch_progress(batch_info, 50.0)
            assert success
            mock_manager.notify_batch_progress.assert_called_once_with(batch_info, 50.0)


class TestErrorHandling:
    """Test error handling in notification system"""
    
    @pytest.mark.asyncio
    async def test_notification_failure_handling(self):
        """Test handling of notification failures"""
        manager = PlatformNotificationManager()
        manager.handler = Mock()
        manager.handler.send_notification = AsyncMock(return_value=False)
        
        batch_info = {
            'batch_id': 'test_batch_006',
            'video_count': 1
        }
        
        # Test that failures are handled gracefully
        success = await manager.notify_batch_completed(batch_info)
        assert not success
        
        # History should still be empty since notification failed
        history = manager.get_notification_history()
        assert len(history) == 0
    
    @pytest.mark.asyncio
    async def test_exception_handling(self):
        """Test exception handling in notifications"""
        manager = PlatformNotificationManager()
        manager.handler = Mock()
        manager.handler.send_notification = AsyncMock(side_effect=Exception("Test exception"))
        
        batch_info = {
            'batch_id': 'test_batch_007',
            'video_count': 1
        }
        
        # Test that exceptions are handled gracefully
        success = await manager.notify_batch_completed(batch_info)
        assert not success


# Standalone test runner
async def run_notification_tests():
    """Run notification tests standalone"""
    print("Testing Platform Notification System...")
    
    # Test notification manager initialization
    manager = PlatformNotificationManager()
    print(f"✓ Initialized manager for platform: {manager.current_platform}")
    print(f"✓ Handler type: {type(manager.handler).__name__}")
    
    # Test message formatting
    batch_info = {
        'video_count': 5,
        'successful_videos': 5,
        'total_duration': 30.0
    }
    
    completion_msg = manager._format_batch_completion_message(batch_info)
    print(f"✓ Completion message: {completion_msg}")
    
    error_msg = manager._format_batch_error_message(batch_info, "Test error")
    print(f"✓ Error message: {error_msg}")
    
    progress_msg = manager._format_batch_progress_message(batch_info, 75.0)
    print(f"✓ Progress message: {progress_msg}")
    
    # Test notification history
    manager._add_to_history({
        'type': 'test',
        'title': 'Test',
        'message': 'Test message',
        'timestamp': datetime.now().isoformat()
    })
    
    history = manager.get_notification_history()
    print(f"✓ History tracking: {len(history)} notifications")
    
    manager.clear_notification_history()
    history = manager.get_notification_history()
    print(f"✓ History clearing: {len(history)} notifications")
    
    print("\n=== Platform Notification Tests Complete ===")


if __name__ == "__main__":
    asyncio.run(run_notification_tests())