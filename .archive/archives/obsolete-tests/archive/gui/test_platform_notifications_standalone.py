"""
Test Suite for Platform-Native Notifications (Standalone Version)
"""

import asyncio
import platform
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


class NotificationTestSuite:
    """Comprehensive test suite for platform notifications"""
    
    def __init__(self):
        self.test_results = []
        self.total_tests = 0
        self.passed_tests = 0
    
    def run_test(self, test_name: str, test_func):
        """Run a single test and record results"""
        try:
            print(f"Running {test_name}...", end=" ")
            test_func()
            print("✓ PASSED")
            self.passed_tests += 1
            self.test_results.append({'name': test_name, 'status': 'PASSED'})
        except Exception as e:
            print(f"✗ FAILED: {e}")
            self.test_results.append({'name': test_name, 'status': 'FAILED', 'error': str(e)})
        finally:
            self.total_tests += 1
    
    async def run_async_test(self, test_name: str, test_func):
        """Run a single async test and record results"""
        try:
            print(f"Running {test_name}...", end=" ")
            await test_func()
            print("✓ PASSED")
            self.passed_tests += 1
            self.test_results.append({'name': test_name, 'status': 'PASSED'})
        except Exception as e:
            print(f"✗ FAILED: {e}")
            self.test_results.append({'name': test_name, 'status': 'FAILED', 'error': str(e)})
        finally:
            self.total_tests += 1
    
    def test_platform_detection(self):
        """Test platform detection and handler selection"""
        # Test current platform
        manager = PlatformNotificationManager()
        assert manager.current_platform in ['Windows', 'Darwin', 'Linux'] or isinstance(manager.handler, FallbackNotificationHandler)
        
        # Test handler selection logic
        with patch('platform.system', return_value='Windows'):
            manager = PlatformNotificationManager()
            assert isinstance(manager.handler, WindowsNotificationHandler)
        
        with patch('platform.system', return_value='Darwin'):
            manager = PlatformNotificationManager()
            assert isinstance(manager.handler, MacOSNotificationHandler)
        
        with patch('platform.system', return_value='Linux'):
            manager = PlatformNotificationManager()
            assert isinstance(manager.handler, LinuxNotificationHandler)
        
        with patch('platform.system', return_value='FreeBSD'):
            manager = PlatformNotificationManager()
            assert isinstance(manager.handler, FallbackNotificationHandler)
    
    async def test_batch_completion_notification(self):
        """Test batch completion notification"""
        manager = PlatformNotificationManager()
        manager.handler = Mock()
        manager.handler.send_notification = AsyncMock(return_value=True)
        
        batch_info = {
            'batch_id': 'test_batch_001',
            'video_count': 10,
            'successful_videos': 10,
            'total_duration': 120.5
        }
        
        success = await manager.notify_batch_completed(batch_info)
        
        assert success
        assert manager.handler.send_notification.called
        
        # Check notification content
        call_args = manager.handler.send_notification.call_args[0][0]
        assert call_args['type'] == 'batch_completed'
        assert call_args['title'] == 'Batch Processing Complete'
        assert 'Successfully processed 10 videos' in call_args['message']
        assert call_args['batch_id'] == 'test_batch_001'
        assert call_args['urgency'] == 'normal'
    
    async def test_batch_error_notification(self):
        """Test batch error notification"""
        manager = PlatformNotificationManager()
        manager.handler = Mock()
        manager.handler.send_notification = AsyncMock(return_value=True)
        
        batch_info = {
            'batch_id': 'test_batch_002',
            'video_count': 5
        }
        error_details = "GPU memory allocation failed"
        
        success = await manager.notify_batch_error(batch_info, error_details)
        
        assert success
        assert manager.handler.send_notification.called
        
        # Check notification content
        call_args = manager.handler.send_notification.call_args[0][0]
        assert call_args['type'] == 'batch_error'
        assert call_args['title'] == 'Batch Processing Error'
        assert 'GPU memory allocation failed' in call_args['message']
        assert call_args['urgency'] == 'critical'
    
    async def test_batch_progress_notification(self):
        """Test batch progress notification"""
        manager = PlatformNotificationManager()
        manager.handler = Mock()
        manager.handler.send_notification = AsyncMock(return_value=True)
        
        batch_info = {
            'batch_id': 'test_batch_003',
            'video_count': 20
        }
        
        # Test 50% progress
        success = await manager.notify_batch_progress(batch_info, 50.0)
        assert success
        
        # Test 75% progress
        success = await manager.notify_batch_progress(batch_info, 75.0)
        assert success
        
        # Test that we sent 2 progress notifications
        assert manager.handler.send_notification.call_count == 2
    
    async def test_notification_history(self):
        """Test notification history functionality"""
        manager = PlatformNotificationManager()
        manager.handler = Mock()
        manager.handler.send_notification = AsyncMock(return_value=True)
        
        batch_info = {
            'batch_id': 'test_batch_004',
            'video_count': 5,
            'successful_videos': 5,
            'total_duration': 30.0
        }
        
        # Send notification
        await manager.notify_batch_completed(batch_info)
        
        # Check history
        history = manager.get_notification_history()
        assert len(history) == 1
        assert history[0]['type'] == 'batch_completed'
        assert history[0]['batch_id'] == 'test_batch_004'
        
        # Clear history
        manager.clear_notification_history()
        history = manager.get_notification_history()
        assert len(history) == 0
    
    def test_message_formatting(self):
        """Test message formatting methods"""
        manager = PlatformNotificationManager()
        
        # Test successful batch completion
        batch_info = {
            'video_count': 10,
            'successful_videos': 10,
            'total_duration': 45.2
        }
        message = manager._format_batch_completion_message(batch_info)
        assert "Successfully processed 10 videos in 45.2s" == message
        
        # Test partial success
        batch_info['successful_videos'] = 8
        message = manager._format_batch_completion_message(batch_info)
        assert "Processed 8/10 videos in 45.2s (2 failed)" == message
        
        # Test error message
        error_details = "Connection timeout after 30 seconds"
        message = manager._format_batch_error_message(batch_info, error_details)
        assert "Connection timeout after 30 seconds" in message
        
        # Test progress message
        message = manager._format_batch_progress_message(batch_info, 75.0)
        assert "Processing batch: 7/10 videos (75% complete)" == message
    
    def test_windows_handler_initialization(self):
        """Test Windows notification handler"""
        handler = WindowsNotificationHandler()
        assert handler.app_id == "AurielAI.BatchProcessor"
    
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
    
    def print_summary(self):
        """Print test summary"""
        print(f"\n=== Platform Notification Test Summary ===")
        print(f"Total Tests: {self.total_tests}")
        print(f"Passed: {self.passed_tests}")
        print(f"Failed: {self.total_tests - self.passed_tests}")
        print(f"Success Rate: {(self.passed_tests / self.total_tests) * 100:.1f}%")
        
        if self.total_tests - self.passed_tests > 0:
            print(f"\nFailed Tests:")
            for result in self.test_results:
                if result['status'] == 'FAILED':
                    print(f"  - {result['name']}: {result.get('error', 'Unknown error')}")


async def run_notification_tests():
    """Run comprehensive notification tests"""
    print("=== Platform Notification System Test Suite ===\n")
    
    suite = NotificationTestSuite()
    
    # Platform detection tests
    suite.run_test("Platform Detection", suite.test_platform_detection)
    
    # Notification functionality tests
    await suite.run_async_test("Batch Completion Notification", suite.test_batch_completion_notification)
    await suite.run_async_test("Batch Error Notification", suite.test_batch_error_notification)
    await suite.run_async_test("Batch Progress Notification", suite.test_batch_progress_notification)
    await suite.run_async_test("Notification History", suite.test_notification_history)
    
    # Message formatting tests
    suite.run_test("Message Formatting", suite.test_message_formatting)
    
    # Handler tests
    suite.run_test("Windows Handler Initialization", suite.test_windows_handler_initialization)
    await suite.run_async_test("macOS Handler", suite.test_macos_handler)
    await suite.run_async_test("Linux Handler", suite.test_linux_handler)
    await suite.run_async_test("Fallback Handler", suite.test_fallback_handler)
    
    # Error handling tests
    await suite.run_async_test("Notification Failure Handling", suite.test_notification_failure_handling)
    await suite.run_async_test("Exception Handling", suite.test_exception_handling)
    
    # Print results
    suite.print_summary()
    
    return suite.passed_tests == suite.total_tests


async def test_real_notification_functionality():
    """Test actual notification functionality (without mocking)"""
    print("\n=== Real Notification Functionality Test ===")
    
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
    
    # Test actual notification (will fail gracefully if tools not available)
    test_batch_info = {
        'batch_id': 'test_001',
        'video_count': 3,
        'successful_videos': 3,
        'total_duration': 15.0
    }
    
    print("Testing actual notification sending...")
    success = await manager.notify_batch_completed(test_batch_info)
    if success:
        print("✓ Real notification sent successfully")
    else:
        print("⚠ Real notification failed (expected in test environment)")
    
    print("=== Real Notification Test Complete ===")


if __name__ == "__main__":
    async def main():
        # Run comprehensive test suite
        all_passed = await run_notification_tests()
        
        # Run real functionality test
        await test_real_notification_functionality()
        
        if all_passed:
            print("\n🎉 All notification tests passed!")
        else:
            print("\n⚠ Some notification tests failed - see details above")
    
    asyncio.run(main())