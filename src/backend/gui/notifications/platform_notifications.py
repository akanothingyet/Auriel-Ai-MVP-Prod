"""
Platform-Native Notifications for Batch Processing Completion
Supports Windows, macOS, and Linux desktop environments
"""

import platform
import subprocess
import logging
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime
from pathlib import Path
import json


logger = logging.getLogger(__name__)


class PlatformNotificationManager:
    """Manages platform-native notifications for batch processing"""
    
    def __init__(self):
        self.current_platform = platform.system()
        self.notification_history = []
        self.max_history = 100
        
        # Initialize platform-specific handler
        if self.current_platform == 'Windows':
            self.handler = WindowsNotificationHandler()
        elif self.current_platform == 'Darwin':  # macOS
            self.handler = MacOSNotificationHandler()
        elif self.current_platform == 'Linux':
            self.handler = LinuxNotificationHandler()
        else:
            self.handler = FallbackNotificationHandler()
            logger.warning(f"Unsupported platform: {self.current_platform}, using fallback")
    
    async def notify_batch_completed(self, batch_info: Dict[str, Any]) -> bool:
        """Send notification when batch processing completes"""
        try:
            notification = {
                'type': 'batch_completed',
                'title': 'Batch Processing Complete',
                'message': self._format_batch_completion_message(batch_info),
                'timestamp': datetime.now().isoformat(),
                'batch_id': batch_info.get('batch_id', 'unknown'),
                'urgency': 'normal'
            }
            
            success = await self.handler.send_notification(notification)
            
            if success:
                self._add_to_history(notification)
                logger.info(f"Batch completion notification sent: {batch_info.get('batch_id')}")
            else:
                logger.error(f"Failed to send batch completion notification: {batch_info.get('batch_id')}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error sending batch completion notification: {e}")
            return False
    
    async def notify_batch_error(self, batch_info: Dict[str, Any], error_details: str) -> bool:
        """Send notification when batch processing encounters an error"""
        try:
            notification = {
                'type': 'batch_error',
                'title': 'Batch Processing Error',
                'message': self._format_batch_error_message(batch_info, error_details),
                'timestamp': datetime.now().isoformat(),
                'batch_id': batch_info.get('batch_id', 'unknown'),
                'urgency': 'critical'
            }
            
            success = await self.handler.send_notification(notification)
            
            if success:
                self._add_to_history(notification)
                logger.info(f"Batch error notification sent: {batch_info.get('batch_id')}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error sending batch error notification: {e}")
            return False
    
    async def notify_batch_progress(self, batch_info: Dict[str, Any], progress: float) -> bool:
        """Send progress notification for long-running batches"""
        try:
            if progress < 50.0:  # Only send progress notifications at 50% and 75%
                return True
            
            if progress < 75.0 and not self._should_send_progress_notification(batch_info['batch_id'], 50):
                return True
            
            if progress >= 75.0 and not self._should_send_progress_notification(batch_info['batch_id'], 75):
                return True
            
            notification = {
                'type': 'batch_progress',
                'title': 'Batch Processing Progress',
                'message': self._format_batch_progress_message(batch_info, progress),
                'timestamp': datetime.now().isoformat(),
                'batch_id': batch_info.get('batch_id', 'unknown'),
                'urgency': 'low'
            }
            
            success = await self.handler.send_notification(notification)
            
            if success:
                self._add_to_history(notification)
                self._mark_progress_notification_sent(batch_info['batch_id'], int(progress))
            
            return success
            
        except Exception as e:
            logger.error(f"Error sending batch progress notification: {e}")
            return False
    
    def _format_batch_completion_message(self, batch_info: Dict[str, Any]) -> str:
        """Format batch completion message"""
        video_count = batch_info.get('video_count', 0)
        duration = batch_info.get('total_duration', 0)
        success_count = batch_info.get('successful_videos', 0)
        
        if duration > 0:
            duration_str = f" in {duration:.1f}s"
        else:
            duration_str = ""
        
        if success_count == video_count:
            return f"Successfully processed {video_count} videos{duration_str}"
        else:
            failed_count = video_count - success_count
            return f"Processed {success_count}/{video_count} videos{duration_str} ({failed_count} failed)"
    
    def _format_batch_error_message(self, batch_info: Dict[str, Any], error_details: str) -> str:
        """Format batch error message"""
        batch_id = batch_info.get('batch_id', 'Unknown')
        video_count = batch_info.get('video_count', 0)
        
        return f"Batch {batch_id} failed processing {video_count} videos. Error: {error_details[:100]}"
    
    def _format_batch_progress_message(self, batch_info: Dict[str, Any], progress: float) -> str:
        """Format batch progress message"""
        video_count = batch_info.get('video_count', 0)
        processed = int(video_count * progress / 100)
        
        return f"Processing batch: {processed}/{video_count} videos ({progress:.0f}% complete)"
    
    def _should_send_progress_notification(self, batch_id: str, threshold: int) -> bool:
        """Check if progress notification should be sent"""
        # Check if we've already sent this progress notification
        for notification in self.notification_history:
            if (notification.get('batch_id') == batch_id and 
                notification.get('type') == 'batch_progress' and
                f"{threshold}%" in notification.get('message', '')):
                return False
        return True
    
    def _mark_progress_notification_sent(self, batch_id: str, progress: int):
        """Mark that a progress notification has been sent"""
        # This is handled by adding to history in the notification methods
        pass
    
    def _add_to_history(self, notification: Dict[str, Any]):
        """Add notification to history"""
        self.notification_history.append(notification)
        
        # Trim history if it gets too long
        if len(self.notification_history) > self.max_history:
            self.notification_history = self.notification_history[-self.max_history:]
    
    def get_notification_history(self) -> List[Dict[str, Any]]:
        """Get notification history"""
        return self.notification_history.copy()
    
    def clear_notification_history(self):
        """Clear notification history"""
        self.notification_history.clear()


class BaseNotificationHandler:
    """Base class for platform-specific notification handlers"""
    
    async def send_notification(self, notification: Dict[str, Any]) -> bool:
        """Send platform-specific notification"""
        raise NotImplementedError("Subclasses must implement send_notification")
    
    def _get_urgency_priority(self, urgency: str) -> str:
        """Convert urgency to platform-specific priority"""
        urgency_map = {
            'low': 'low',
            'normal': 'normal',
            'critical': 'critical'
        }
        return urgency_map.get(urgency, 'normal')


class WindowsNotificationHandler(BaseNotificationHandler):
    """Windows toast notification handler"""
    
    def __init__(self):
        self.app_id = "AurielAI.BatchProcessor"
        
    async def send_notification(self, notification: Dict[str, Any]) -> bool:
        """Send Windows toast notification"""
        try:
            # Try using Windows Toast notifications
            success = await self._send_toast_notification(notification)
            
            if not success:
                # Fallback to system tray balloon
                success = await self._send_balloon_notification(notification)
            
            return success
            
        except Exception as e:
            logger.error(f"Windows notification error: {e}")
            return False
    
    async def _send_toast_notification(self, notification: Dict[str, Any]) -> bool:
        """Send Windows 10+ toast notification"""
        try:
            # PowerShell script for toast notification
            ps_script = f'''
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.UI.Notifications.ToastNotification, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null

$APP_ID = "{self.app_id}"

$template = @"
<toast>
    <visual>
        <binding template="ToastGeneric">
            <text>{notification['title']}</text>
            <text>{notification['message']}</text>
        </binding>
    </visual>
</toast>
"@

$xml = New-Object Windows.Data.Xml.Dom.XmlDocument
$xml.LoadXml($template)
$toast = New-Object Windows.UI.Notifications.ToastNotification $xml
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($APP_ID).Show($toast)
'''
            
            process = await asyncio.create_subprocess_exec(
                'powershell', '-Command', ps_script,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            return process.returncode == 0
            
        except Exception as e:
            logger.warning(f"Toast notification failed: {e}")
            return False
    
    async def _send_balloon_notification(self, notification: Dict[str, Any]) -> bool:
        """Send system tray balloon notification"""
        try:
            # PowerShell script for balloon notification
            ps_script = f'''
Add-Type -AssemblyName System.Windows.Forms
$notify = New-Object System.Windows.Forms.NotifyIcon
$notify.Icon = [System.Drawing.SystemIcons]::Information
$notify.Visible = $true
$notify.ShowBalloonTip(5000, "{notification['title']}", "{notification['message']}", [System.Windows.Forms.ToolTipIcon]::Info)
Start-Sleep -Seconds 6
$notify.Dispose()
'''
            
            process = await asyncio.create_subprocess_exec(
                'powershell', '-Command', ps_script,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            return process.returncode == 0
            
        except Exception as e:
            logger.warning(f"Balloon notification failed: {e}")
            return False


class MacOSNotificationHandler(BaseNotificationHandler):
    """macOS notification handler using osascript"""
    
    async def send_notification(self, notification: Dict[str, Any]) -> bool:
        """Send macOS notification"""
        try:
            title = notification['title']
            message = notification['message']
            
            # Use osascript to send notification
            script = f'''
display notification "{message}" with title "{title}" sound name "Glass"
'''
            
            process = await asyncio.create_subprocess_exec(
                'osascript', '-e', script,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                return True
            else:
                logger.warning(f"macOS notification failed: {stderr.decode()}")
                return False
                
        except Exception as e:
            logger.error(f"macOS notification error: {e}")
            return False


class LinuxNotificationHandler(BaseNotificationHandler):
    """Linux notification handler using libnotify/notify-send"""
    
    async def send_notification(self, notification: Dict[str, Any]) -> bool:
        """Send Linux notification"""
        try:
            title = notification['title']
            message = notification['message']
            urgency = self._get_urgency_priority(notification.get('urgency', 'normal'))
            
            # Try notify-send first
            success = await self._send_notify_send(title, message, urgency)
            
            if not success:
                # Try zenity as fallback
                success = await self._send_zenity_notification(title, message)
            
            return success
            
        except Exception as e:
            logger.error(f"Linux notification error: {e}")
            return False
    
    async def _send_notify_send(self, title: str, message: str, urgency: str) -> bool:
        """Send notification using notify-send"""
        try:
            process = await asyncio.create_subprocess_exec(
                'notify-send', 
                '--urgency', urgency,
                '--icon', 'video-x-generic',
                '--app-name', 'Auriel AI',
                title, message,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            return process.returncode == 0
            
        except FileNotFoundError:
            logger.warning("notify-send not found")
            return False
        except Exception as e:
            logger.warning(f"notify-send failed: {e}")
            return False
    
    async def _send_zenity_notification(self, title: str, message: str) -> bool:
        """Send notification using zenity"""
        try:
            full_message = f"{title}\n\n{message}"
            
            process = await asyncio.create_subprocess_exec(
                'zenity', '--info', '--text', full_message, '--title', 'Auriel AI',
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            # Don't wait for zenity to close (user interaction)
            return True
            
        except FileNotFoundError:
            logger.warning("zenity not found")
            return False
        except Exception as e:
            logger.warning(f"zenity failed: {e}")
            return False


class FallbackNotificationHandler(BaseNotificationHandler):
    """Fallback notification handler for unsupported platforms"""
    
    async def send_notification(self, notification: Dict[str, Any]) -> bool:
        """Fallback notification (just log)"""
        try:
            timestamp = notification['timestamp']
            title = notification['title']
            message = notification['message']
            
            # Log the notification
            logger.info(f"NOTIFICATION [{timestamp}] {title}: {message}")
            
            # Try to write to a notifications file
            notifications_file = Path("./notifications.log")
            with open(notifications_file, 'a', encoding='utf-8') as f:
                f.write(f"[{timestamp}] {title}: {message}\n")
            
            return True
            
        except Exception as e:
            logger.error(f"Fallback notification error: {e}")
            return False


# Integration functions for batch processing
async def notify_batch_completed(batch_info: Dict[str, Any]) -> bool:
    """Convenience function to notify batch completion"""
    manager = PlatformNotificationManager()
    return await manager.notify_batch_completed(batch_info)


async def notify_batch_error(batch_info: Dict[str, Any], error_details: str) -> bool:
    """Convenience function to notify batch error"""
    manager = PlatformNotificationManager()
    return await manager.notify_batch_error(batch_info, error_details)


async def notify_batch_progress(batch_info: Dict[str, Any], progress: float) -> bool:
    """Convenience function to notify batch progress"""
    manager = PlatformNotificationManager()
    return await manager.notify_batch_progress(batch_info, progress)


# Example usage and testing
async def test_notifications():
    """Test notification system"""
    manager = PlatformNotificationManager()
    
    # Test batch completion notification
    batch_info = {
        'batch_id': 'test_batch_001',
        'video_count': 5,
        'successful_videos': 5,
        'total_duration': 45.2
    }
    
    print("Testing batch completion notification...")
    success = await manager.notify_batch_completed(batch_info)
    print(f"Batch completion notification: {'✓' if success else '✗'}")
    
    await asyncio.sleep(2)
    
    # Test batch error notification
    print("Testing batch error notification...")
    success = await manager.notify_batch_error(batch_info, "GPU memory allocation failed")
    print(f"Batch error notification: {'✓' if success else '✗'}")
    
    await asyncio.sleep(2)
    
    # Test batch progress notification
    print("Testing batch progress notification...")
    success = await manager.notify_batch_progress(batch_info, 75.0)
    print(f"Batch progress notification: {'✓' if success else '✗'}")
    
    # Show notification history
    history = manager.get_notification_history()
    print(f"\nNotification history: {len(history)} notifications sent")


if __name__ == "__main__":
    asyncio.run(test_notifications())