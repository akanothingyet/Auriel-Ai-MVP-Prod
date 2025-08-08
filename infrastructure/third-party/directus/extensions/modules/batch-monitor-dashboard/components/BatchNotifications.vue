<template>
  <div class="batch-notifications">
    <!-- Notification Container -->
    <div class="notifications-container">
      <transition-group name="notification" tag="div" class="notifications-list">
        <div
          v-for="notification in visibleNotifications"
          :key="notification.id"
          class="notification-item"
          :class="[notification.type, { 'auto-dismiss': notification.autoDismiss }]"
        >
          <div class="notification-icon">
            <v-icon :color="getNotificationIconColor(notification.type)">
              {{ getNotificationIcon(notification.type) }}
            </v-icon>
          </div>
          
          <div class="notification-content">
            <div class="notification-title">{{ notification.title }}</div>
            <div class="notification-message">{{ notification.message }}</div>
            <div class="notification-meta" v-if="notification.batchId">
              <span class="batch-link" @click="viewBatch(notification.batchId)">
                View Batch Details
              </span>
              <span class="notification-time">{{ formatTime(notification.timestamp) }}</span>
            </div>
          </div>
          
          <div class="notification-actions">
            <v-btn
              v-if="notification.actions && notification.actions.length > 0"
              v-for="action in notification.actions"
              :key="action.label"
              :color="action.color || 'primary'"
              size="small"
              variant="outlined"
              @click="executeAction(action, notification)"
            >
              <v-icon left size="small" v-if="action.icon">{{ action.icon }}</v-icon>
              {{ action.label }}
            </v-btn>
            
            <v-btn
              @click="dismissNotification(notification.id)"
              size="small"
              variant="text"
              icon
            >
              <v-icon size="small">close</v-icon>
            </v-btn>
          </div>
        </div>
      </transition-group>
    </div>

    <!-- Notification Sound -->
    <audio
      ref="notificationSound"
      preload="auto"
      v-if="soundEnabled"
    >
      <source src="/audio/notification.mp3" type="audio/mpeg">
      <source src="/audio/notification.ogg" type="audio/ogg">
    </audio>

    <!-- Notification Settings -->
    <div class="notification-settings" v-if="showSettings">
      <v-card class="settings-card">
        <v-card-title>Notification Settings</v-card-title>
        
        <v-card-text>
          <div class="settings-group">
            <v-switch
              v-model="notificationSettings.enabled"
              label="Enable Notifications"
              color="primary"
              @change="saveSettings"
            />
            
            <v-switch
              v-model="notificationSettings.sound"
              label="Notification Sounds"
              color="primary"
              :disabled="!notificationSettings.enabled"
              @change="saveSettings"
            />
            
            <v-switch
              v-model="notificationSettings.desktop"
              label="Desktop Notifications"
              color="primary"
              :disabled="!notificationSettings.enabled"
              @change="saveSettings"
            />
          </div>

          <div class="settings-group">
            <v-select
              v-model="notificationSettings.types"
              :items="notificationTypeOptions"
              label="Notification Types"
              multiple
              chips
              :disabled="!notificationSettings.enabled"
              @update:model-value="saveSettings"
            />
          </div>

          <div class="settings-group">
            <v-slider
              v-model="notificationSettings.autoDismissDelay"
              label="Auto-dismiss delay (seconds)"
              min="3"
              max="30"
              step="1"
              show-ticks
              :disabled="!notificationSettings.enabled"
              @end="saveSettings"
            >
              <template v-slot:append>
                <v-text-field
                  v-model="notificationSettings.autoDismissDelay"
                  type="number"
                  style="width: 60px"
                  density="compact"
                  hide-details
                  @blur="saveSettings"
                />
              </template>
            </v-slider>
          </div>
        </v-card-text>

        <v-card-actions>
          <v-spacer />
          <v-btn @click="showSettings = false" variant="text">Close</v-btn>
          <v-btn @click="testNotification" color="primary" variant="outlined">
            Test Notification
          </v-btn>
        </v-card-actions>
      </v-card>
    </div>

    <!-- Settings Toggle -->
    <v-btn
      class="settings-toggle"
      @click="showSettings = !showSettings"
      icon
      size="small"
      color="grey"
    >
      <v-icon>settings</v-icon>
    </v-btn>
  </div>
</template>

<script>
import { formatDistanceToNow } from 'date-fns';

export default {
  name: 'BatchNotifications',
  
  props: {
    maxVisible: {
      type: Number,
      default: 5
    },
    position: {
      type: String,
      default: 'top-right',
      validator: value => ['top-right', 'top-left', 'bottom-right', 'bottom-left'].includes(value)
    }
  },
  
  emits: [
    'notification-clicked',
    'action-executed',
    'batch-view-requested'
  ],
  
  data() {
    return {
      notifications: [],
      showSettings: false,
      notificationSettings: {
        enabled: true,
        sound: true,
        desktop: false,
        types: ['batch_completed', 'batch_failed', 'batch_started'],
        autoDismissDelay: 5
      },
      notificationTypeOptions: [
        { title: 'Batch Started', value: 'batch_started' },
        { title: 'Batch Completed', value: 'batch_completed' },
        { title: 'Batch Failed', value: 'batch_failed' },
        { title: 'Batch Paused', value: 'batch_paused' },
        { title: 'Video Completed', value: 'video_completed' },
        { title: 'Video Failed', value: 'video_failed' },
        { title: 'System Error', value: 'system_error' }
      ],
      nextNotificationId: 1
    };
  },
  
  computed: {
    visibleNotifications() {
      return this.notifications
        .filter(n => n.visible)
        .slice(0, this.maxVisible)
        .sort((a, b) => b.timestamp - a.timestamp);
    },
    
    soundEnabled() {
      return this.notificationSettings.enabled && this.notificationSettings.sound;
    }
  },
  
  mounted() {
    this.loadSettings();
    this.requestNotificationPermission();
    
    // Listen for notification events from progress listener
    this.setupNotificationListeners();
  },
  
  methods: {
    setupNotificationListeners() {
      // Listen for batch completion events
      this.$parent.$on?.('batch:completed', (data) => {
        this.showBatchNotification('batch_completed', {
          batchId: data.batchId,
          batchName: data.batchName || `Batch #${data.batchId}`,
          videoCount: data.videoCount || 0,
          duration: data.duration
        });
      });
      
      // Listen for batch failure events
      this.$parent.$on?.('batch:failed', (data) => {
        this.showBatchNotification('batch_failed', {
          batchId: data.batchId,
          batchName: data.batchName || `Batch #${data.batchId}`,
          errorMessage: data.errorMessage,
          failedVideos: data.failedVideos || 0
        });
      });
      
      // Listen for batch started events
      this.$parent.$on?.('batch:started', (data) => {
        this.showBatchNotification('batch_started', {
          batchId: data.batchId,
          batchName: data.batchName || `Batch #${data.batchId}`,
          videoCount: data.videoCount || 0
        });
      });
      
      // Listen for video completion events
      this.$parent.$on?.('video:completed', (data) => {
        this.showVideoNotification('video_completed', {
          videoId: data.videoId,
          videoTitle: data.videoTitle || `Video #${data.videoId}`,
          batchId: data.batchId,
          clipsGenerated: data.clipsGenerated || 0
        });
      });
      
      // Listen for system errors
      this.$parent.$on?.('system:error', (data) => {
        this.showSystemNotification('system_error', {
          errorMessage: data.errorMessage,
          systemName: data.systemName,
          severity: data.severity || 'error'
        });
      });
    },
    
    showBatchNotification(type, data) {
      if (!this.shouldShowNotification(type)) return;
      
      let notification;
      
      switch (type) {
        case 'batch_completed':
          notification = {
            type: 'success',
            title: 'Batch Processing Complete',
            message: `${data.batchName} finished processing ${data.videoCount} videos`,
            batchId: data.batchId,
            actions: [
              {
                label: 'View Results',
                icon: 'visibility',
                color: 'primary',
                action: 'view_results'
              }
            ]
          };
          break;
          
        case 'batch_failed':
          notification = {
            type: 'error',
            title: 'Batch Processing Failed',
            message: `${data.batchName} failed: ${data.errorMessage}`,
            batchId: data.batchId,
            actions: [
              {
                label: 'Retry',
                icon: 'refresh',
                color: 'orange',
                action: 'retry_batch'
              },
              {
                label: 'View Errors',
                icon: 'error_outline',
                color: 'red',
                action: 'view_errors'
              }
            ]
          };
          break;
          
        case 'batch_started':
          notification = {
            type: 'info',
            title: 'Batch Processing Started',
            message: `${data.batchName} started processing ${data.videoCount} videos`,
            batchId: data.batchId,
            autoDismiss: true
          };
          break;
      }
      
      if (notification) {
        this.addNotification(notification);
      }
    },
    
    showVideoNotification(type, data) {
      if (!this.shouldShowNotification(type)) return;
      
      if (type === 'video_completed') {
        const notification = {
          type: 'success',
          title: 'Video Processing Complete',
          message: `${data.videoTitle} generated ${data.clipsGenerated} clips`,
          batchId: data.batchId,
          autoDismiss: true,
          actions: [
            {
              label: 'View Clips',
              icon: 'play_arrow',
              color: 'primary',
              action: 'view_clips',
              data: { videoId: data.videoId }
            }
          ]
        };
        
        this.addNotification(notification);
      }
    },
    
    showSystemNotification(type, data) {
      if (!this.shouldShowNotification(type)) return;
      
      if (type === 'system_error') {
        const notification = {
          type: data.severity === 'critical' ? 'error' : 'warning',
          title: 'System Error',
          message: `${data.systemName}: ${data.errorMessage}`,
          actions: [
            {
              label: 'View Details',
              icon: 'info',
              color: 'primary',
              action: 'view_system_details',
              data: { systemName: data.systemName }
            }
          ]
        };
        
        this.addNotification(notification);
      }
    },
    
    addNotification(notificationData) {
      const notification = {
        id: this.nextNotificationId++,
        timestamp: Date.now(),
        visible: true,
        autoDismiss: notificationData.autoDismiss || false,
        ...notificationData
      };
      
      this.notifications.unshift(notification);
      
      // Play sound if enabled
      if (this.soundEnabled) {
        this.playNotificationSound();
      }
      
      // Show desktop notification if enabled
      if (this.notificationSettings.desktop && 'Notification' in window) {
        this.showDesktopNotification(notification);
      }
      
      // Auto-dismiss if configured
      if (notification.autoDismiss) {
        setTimeout(() => {
          this.dismissNotification(notification.id);
        }, this.notificationSettings.autoDismissDelay * 1000);
      }
      
      // Clean up old notifications
      this.cleanupOldNotifications();
    },
    
    dismissNotification(notificationId) {
      const notification = this.notifications.find(n => n.id === notificationId);
      if (notification) {
        notification.visible = false;
        
        // Remove from array after animation
        setTimeout(() => {
          const index = this.notifications.findIndex(n => n.id === notificationId);
          if (index > -1) {
            this.notifications.splice(index, 1);
          }
        }, 300);
      }
    },
    
    executeAction(action, notification) {
      this.$emit('action-executed', {
        action: action.action,
        data: action.data,
        notification: notification
      });
      
      // Handle built-in actions
      switch (action.action) {
        case 'view_results':
        case 'view_errors':
          this.viewBatch(notification.batchId);
          break;
          
        case 'retry_batch':
          this.$emit('batch-retry-requested', notification.batchId);
          break;
          
        case 'view_clips':
          this.$emit('clips-view-requested', action.data.videoId);
          break;
      }
      
      // Dismiss notification after action
      this.dismissNotification(notification.id);
    },
    
    viewBatch(batchId) {
      this.$emit('batch-view-requested', batchId);
    },
    
    shouldShowNotification(type) {
      return this.notificationSettings.enabled && 
             this.notificationSettings.types.includes(type);
    },
    
    getNotificationIcon(type) {
      const icons = {
        'success': 'check_circle',
        'error': 'error',
        'warning': 'warning',
        'info': 'info'
      };
      return icons[type] || 'notifications';
    },
    
    getNotificationIconColor(type) {
      const colors = {
        'success': 'green',
        'error': 'red',
        'warning': 'orange',
        'info': 'blue'
      };
      return colors[type] || 'grey';
    },
    
    formatTime(timestamp) {
      try {
        return formatDistanceToNow(new Date(timestamp), { addSuffix: true });
      } catch {
        return '';
      }
    },
    
    playNotificationSound() {
      try {
        if (this.$refs.notificationSound) {
          this.$refs.notificationSound.currentTime = 0;
          this.$refs.notificationSound.play().catch(() => {
            // Sound play failed, ignore silently
          });
        }
      } catch (error) {
        // Sound play failed, ignore silently
      }
    },
    
    showDesktopNotification(notification) {
      if (Notification.permission === 'granted') {
        const desktopNotification = new Notification(notification.title, {
          body: notification.message,
          icon: '/favicon.ico',
          tag: `batch-notification-${notification.id}`
        });
        
        desktopNotification.onclick = () => {
          window.focus();
          if (notification.batchId) {
            this.viewBatch(notification.batchId);
          }
          desktopNotification.close();
        };
        
        // Auto-close desktop notification
        setTimeout(() => {
          desktopNotification.close();
        }, 5000);
      }
    },
    
    async requestNotificationPermission() {
      if ('Notification' in window && Notification.permission === 'default') {
        await Notification.requestPermission();
      }
    },
    
    cleanupOldNotifications() {
      // Keep only the last 50 notifications
      if (this.notifications.length > 50) {
        this.notifications = this.notifications.slice(0, 50);
      }
    },
    
    loadSettings() {
      try {
        const saved = localStorage.getItem('batch-notification-settings');
        if (saved) {
          this.notificationSettings = {
            ...this.notificationSettings,
            ...JSON.parse(saved)
          };
        }
      } catch (error) {
        console.warn('Failed to load notification settings:', error);
      }
    },
    
    saveSettings() {
      try {
        localStorage.setItem('batch-notification-settings', JSON.stringify(this.notificationSettings));
      } catch (error) {
        console.warn('Failed to save notification settings:', error);
      }
    },
    
    testNotification() {
      this.addNotification({
        type: 'info',
        title: 'Test Notification',
        message: 'This is a test notification to verify your settings.',
        autoDismiss: true
      });
    }
  }
};
</script>

<style scoped>
.batch-notifications {
  position: fixed;
  top: 80px;
  right: 20px;
  z-index: 1000;
  max-width: 400px;
  pointer-events: none;
}

.notifications-container {
  pointer-events: auto;
}

.notifications-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* Notification Item */
.notification-item {
  background: var(--background-page);
  border: 1px solid var(--border-normal);
  border-radius: 8px;
  padding: 16px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  display: flex;
  align-items: flex-start;
  gap: 12px;
  position: relative;
  overflow: hidden;
}

.notification-item.success {
  border-left: 4px solid #4caf50;
}

.notification-item.error {
  border-left: 4px solid #f44336;
}

.notification-item.warning {
  border-left: 4px solid #ff9800;
}

.notification-item.info {
  border-left: 4px solid #2196f3;
}

.notification-item.auto-dismiss::before {
  content: '';
  position: absolute;
  bottom: 0;
  left: 0;
  height: 2px;
  background: var(--primary);
  animation: countdown linear;
  animation-duration: var(--dismiss-delay, 5s);
}

/* Notification Content */
.notification-icon {
  flex-shrink: 0;
  margin-top: 2px;
}

.notification-content {
  flex: 1;
  min-width: 0;
}

.notification-title {
  font-weight: 600;
  font-size: 14px;
  color: var(--foreground);
  margin-bottom: 4px;
}

.notification-message {
  font-size: 13px;
  color: var(--foreground-subdued);
  line-height: 1.4;
  margin-bottom: 8px;
}

.notification-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 11px;
  color: var(--foreground-subdued);
}

.batch-link {
  color: var(--primary);
  cursor: pointer;
  text-decoration: underline;
}

.batch-link:hover {
  color: var(--primary-dark);
}

.notification-actions {
  display: flex;
  align-items: flex-start;
  gap: 4px;
  flex-shrink: 0;
}

/* Settings */
.notification-settings {
  position: fixed;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  z-index: 1100;
  pointer-events: auto;
}

.settings-card {
  min-width: 400px;
  max-width: 500px;
}

.settings-group {
  margin-bottom: 16px;
}

.settings-toggle {
  position: fixed;
  bottom: 20px;
  right: 20px;
  z-index: 999;
  pointer-events: auto;
}

/* Animations */
.notification-enter-active {
  transition: all 0.3s ease-out;
}

.notification-leave-active {
  transition: all 0.3s ease-in;
}

.notification-enter-from {
  transform: translateX(100%);
  opacity: 0;
}

.notification-leave-to {
  transform: translateX(100%);
  opacity: 0;
}

@keyframes countdown {
  from { width: 100%; }
  to { width: 0%; }
}

/* Responsive */
@media (max-width: 768px) {
  .batch-notifications {
    top: 60px;
    right: 12px;
    left: 12px;
    max-width: none;
  }
  
  .notification-item {
    padding: 12px;
  }
  
  .notification-actions {
    flex-direction: column;
    gap: 6px;
  }
  
  .settings-card {
    min-width: 320px;
    margin: 20px;
  }
}

@media (max-width: 480px) {
  .notification-meta {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }
  
  .notification-actions .v-btn {
    font-size: 11px !important;
    padding: 0 8px !important;
  }
}

/* Position variants */
.batch-notifications.top-left {
  top: 80px;
  left: 20px;
  right: auto;
}

.batch-notifications.bottom-right {
  top: auto;
  bottom: 20px;
  right: 20px;
}

.batch-notifications.bottom-left {
  top: auto;
  bottom: 20px;
  left: 20px;
  right: auto;
}
</style>