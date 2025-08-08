import * as React from "react"
import { useState, useEffect, useCallback } from "react"
import {
  Bell,
  X,
  Check,
  Clock,
  Users,
  Brain,
  Video,
  AlertTriangle,
  CheckCircle,
  Info,
  Zap,
  Calendar,
  MessageSquare,
  Eye,
  Settings,
  Filter,
  Search,
  MoreVertical,
  Pin,
  Archive,
  Trash2,
  Volume2,
  VolumeX
} from "lucide-react"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Switch } from "@/components/ui/switch"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { ScrollArea } from "@/components/ui/scroll-area"
import { cn } from "@/lib/utils"

export interface TeamNotification {
  id: string
  type: 'session_started' | 'session_ended' | 'model_ready' | 'review_needed' | 'annotation_assigned' | 'deadline_approaching' | 'clip_approved' | 'clip_rejected' | 'training_complete' | 'system_alert' | 'team_message'
  title: string
  message: string
  priority: 'low' | 'medium' | 'high' | 'urgent'
  createdAt: Date
  readAt?: Date
  targetUsers?: string[]
  actionUrl?: string
  metadata?: {
    sessionId?: string
    modelId?: string
    videoId?: string
    clipId?: string
    userId?: string
    userName?: string
    avatar?: string
    progress?: number
    deadline?: Date
    [key: string]: any
  }
  actions?: NotificationAction[]
}

export interface NotificationAction {
  id: string
  label: string
  type: 'primary' | 'secondary' | 'destructive'
  handler: (notification: TeamNotification) => void
}

interface NotificationSettings {
  soundEnabled: boolean
  pushEnabled: boolean
  emailEnabled: boolean
  priority: {
    low: boolean
    medium: boolean
    high: boolean
    urgent: boolean
  }
  types: {
    session_started: boolean
    session_ended: boolean
    model_ready: boolean
    review_needed: boolean
    annotation_assigned: boolean
    deadline_approaching: boolean
    clip_approved: boolean
    clip_rejected: boolean
    training_complete: boolean
    system_alert: boolean
    team_message: boolean
  }
}

interface TeamNotificationCenterProps {
  notifications: TeamNotification[]
  currentUserId: string
  onMarkAsRead: (notificationId: string) => void
  onMarkAllAsRead: () => void
  onDeleteNotification: (notificationId: string) => void
  onClearAll: () => void
  onNotificationAction: (notificationId: string, actionId: string) => void
  onSettingsUpdate: (settings: NotificationSettings) => void
  settings?: NotificationSettings
  className?: string
}

const NotificationTypeIcon = ({ type }: { type: TeamNotification['type'] }) => {
  const iconMap = {
    session_started: <Brain className="h-4 w-4" />,
    session_ended: <CheckCircle className="h-4 w-4" />,
    model_ready: <Zap className="h-4 w-4" />,
    review_needed: <Eye className="h-4 w-4" />,
    annotation_assigned: <MessageSquare className="h-4 w-4" />,
    deadline_approaching: <Clock className="h-4 w-4" />,
    clip_approved: <CheckCircle className="h-4 w-4" />,
    clip_rejected: <X className="h-4 w-4" />,
    training_complete: <Brain className="h-4 w-4" />,
    system_alert: <AlertTriangle className="h-4 w-4" />,
    team_message: <Users className="h-4 w-4" />
  }
  
  return iconMap[type] || <Info className="h-4 w-4" />
}

const NotificationPriorityColor = ({ priority }: { priority: TeamNotification['priority'] }) => {
  const colorMap = {
    low: 'bg-gray-400',
    medium: 'bg-blue-500',
    high: 'bg-orange-500',
    urgent: 'bg-red-500'
  }
  
  return (
    <div className={cn("w-1 h-full rounded-l", colorMap[priority])} />
  )
}

const NotificationCard = ({ 
  notification, 
  onMarkAsRead, 
  onDelete, 
  onAction, 
  showActions = true 
}: {
  notification: TeamNotification
  onMarkAsRead: (id: string) => void
  onDelete: (id: string) => void
  onAction: (notificationId: string, actionId: string) => void
  showActions?: boolean
}) => {
  const [isExpanded, setIsExpanded] = useState(false)
  const isUnread = !notification.readAt
  
  const formatTimeAgo = (date: Date) => {
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffMins = Math.floor(diffMs / 60000)
    const diffHours = Math.floor(diffMs / 3600000)
    const diffDays = Math.floor(diffMs / 86400000)
    
    if (diffMins < 1) return 'Just now'
    if (diffMins < 60) return `${diffMins}m ago`
    if (diffHours < 24) return `${diffHours}h ago`
    return `${diffDays}d ago`
  }

  return (
    <Card className={cn(
      "relative overflow-hidden transition-all duration-200 hover:shadow-md",
      isUnread && "bg-blue-50 border-blue-200",
      notification.priority === 'urgent' && "ring-2 ring-red-200"
    )}>
      <NotificationPriorityColor priority={notification.priority} />
      
      <CardContent className="p-4 pl-6">
        <div className="flex items-start gap-3">
          <div className={cn(
            "p-2 rounded-lg flex-shrink-0",
            notification.priority === 'urgent' && "bg-red-100 text-red-600",
            notification.priority === 'high' && "bg-orange-100 text-orange-600",
            notification.priority === 'medium' && "bg-blue-100 text-blue-600",
            notification.priority === 'low' && "bg-gray-100 text-gray-600"
          )}>
            <NotificationTypeIcon type={notification.type} />
          </div>
          
          <div className="flex-1 min-w-0">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <h4 className={cn(
                  "font-semibold text-sm",
                  isUnread && "text-gray-900",
                  !isUnread && "text-gray-700"
                )}>
                  {notification.title}
                </h4>
                <p className="text-sm text-gray-600 mt-1 line-clamp-2">
                  {notification.message}
                </p>
              </div>
              
              <div className="flex items-center gap-2 ml-3">
                {isUnread && (
                  <div className="w-2 h-2 bg-blue-500 rounded-full" />
                )}
                <span className="text-xs text-gray-500 whitespace-nowrap">
                  {formatTimeAgo(notification.createdAt)}
                </span>
                
                {showActions && (
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="ghost" size="sm" className="h-6 w-6 p-0">
                        <MoreVertical className="h-3 w-3" />
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                      {isUnread && (
                        <DropdownMenuItem onClick={() => onMarkAsRead(notification.id)}>
                          <Check className="h-3 w-3 mr-2" />
                          Mark as read
                        </DropdownMenuItem>
                      )}
                      <DropdownMenuItem onClick={() => setIsExpanded(!isExpanded)}>
                        <Eye className="h-3 w-3 mr-2" />
                        {isExpanded ? 'Collapse' : 'Expand'}
                      </DropdownMenuItem>
                      <DropdownMenuSeparator />
                      <DropdownMenuItem 
                        onClick={() => onDelete(notification.id)}
                        className="text-red-600"
                      >
                        <Trash2 className="h-3 w-3 mr-2" />
                        Delete
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                )}
              </div>
            </div>
            
            {/* Metadata Display */}
            {(isExpanded || notification.metadata) && (
              <div className="mt-3 space-y-2">
                {notification.metadata?.userName && (
                  <div className="flex items-center gap-2">
                    <Avatar className="h-5 w-5">
                      <AvatarImage src={notification.metadata.avatar} />
                      <AvatarFallback>{notification.metadata.userName.charAt(0)}</AvatarFallback>
                    </Avatar>
                    <span className="text-xs text-gray-600">{notification.metadata.userName}</span>
                  </div>
                )}
                
                {notification.metadata?.progress !== undefined && (
                  <div className="flex items-center gap-2">
                    <div className="flex-1 bg-gray-200 rounded-full h-1.5">
                      <div 
                        className="bg-blue-500 h-1.5 rounded-full transition-all duration-300"
                        style={{ width: `${notification.metadata.progress}%` }}
                      />
                    </div>
                    <span className="text-xs text-gray-600">{notification.metadata.progress}%</span>
                  </div>
                )}
                
                {notification.metadata?.deadline && (
                  <div className="flex items-center gap-2 text-xs text-gray-600">
                    <Calendar className="h-3 w-3" />
                    <span>Due: {new Date(notification.metadata.deadline).toLocaleDateString()}</span>
                  </div>
                )}
              </div>
            )}
            
            {/* Action Buttons */}
            {notification.actions && notification.actions.length > 0 && (
              <div className="flex gap-2 mt-3">
                {notification.actions.map(action => (
                  <Button
                    key={action.id}
                    size="sm"
                    variant={action.type === 'primary' ? 'default' : action.type === 'destructive' ? 'destructive' : 'outline'}
                    onClick={() => onAction(notification.id, action.id)}
                  >
                    {action.label}
                  </Button>
                ))}
              </div>
            )}
            
            {/* Quick Action for URL */}
            {notification.actionUrl && (
              <div className="mt-3">
                <Button size="sm" variant="outline" asChild>
                  <a href={notification.actionUrl} target="_blank" rel="noopener noreferrer">
                    View Details
                  </a>
                </Button>
              </div>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

const NotificationSettings = ({ 
  settings, 
  onUpdate 
}: { 
  settings: NotificationSettings;
  onUpdate: (settings: NotificationSettings) => void;
}) => {
  const handleToggle = (path: string, value: boolean) => {
    const keys = path.split('.')
    const updatedSettings = { ...settings }
    
    if (keys.length === 1) {
      ;(updatedSettings as any)[keys[0]] = value
    } else if (keys.length === 2) {
      ;(updatedSettings as any)[keys[0]][keys[1]] = value
    }
    
    onUpdate(updatedSettings)
  }

  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-semibold mb-4">Notification Preferences</h3>
        
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              {settings.soundEnabled ? <Volume2 className="h-4 w-4" /> : <VolumeX className="h-4 w-4" />}
              <span>Sound notifications</span>
            </div>
            <Switch
              checked={settings.soundEnabled}
              onCheckedChange={(value) => handleToggle('soundEnabled', value)}
            />
          </div>
          
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Bell className="h-4 w-4" />
              <span>Push notifications</span>
            </div>
            <Switch
              checked={settings.pushEnabled}
              onCheckedChange={(value) => handleToggle('pushEnabled', value)}
            />
          </div>
        </div>
      </div>
      
      <div>
        <h4 className="font-semibold mb-3">Priority Levels</h4>
        <div className="space-y-2">
          {Object.entries(settings.priority).map(([priority, enabled]) => (
            <div key={priority} className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className={cn(
                  "w-3 h-3 rounded-full",
                  priority === 'urgent' && "bg-red-500",
                  priority === 'high' && "bg-orange-500",
                  priority === 'medium' && "bg-blue-500",
                  priority === 'low' && "bg-gray-500"
                )} />
                <span className="capitalize">{priority}</span>
              </div>
              <Switch
                checked={enabled}
                onCheckedChange={(value) => handleToggle(`priority.${priority}`, value)}
              />
            </div>
          ))}
        </div>
      </div>
      
      <div>
        <h4 className="font-semibold mb-3">Notification Types</h4>
        <div className="space-y-2">
          {Object.entries(settings.types).map(([type, enabled]) => (
            <div key={type} className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <NotificationTypeIcon type={type as TeamNotification['type']} />
                <span>{type.replace('_', ' ')}</span>
              </div>
              <Switch
                checked={enabled}
                onCheckedChange={(value) => handleToggle(`types.${type}`, value)}
              />
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

export function TeamNotificationCenter({
  notifications,
  currentUserId,
  onMarkAsRead,
  onMarkAllAsRead,
  onDeleteNotification,
  onClearAll,
  onNotificationAction,
  onSettingsUpdate,
  settings = {
    soundEnabled: true,
    pushEnabled: true,
    emailEnabled: false,
    priority: { low: true, medium: true, high: true, urgent: true },
    types: {
      session_started: true,
      session_ended: true,
      model_ready: true,
      review_needed: true,
      annotation_assigned: true,
      deadline_approaching: true,
      clip_approved: true,
      clip_rejected: true,
      training_complete: true,
      system_alert: true,
      team_message: true
    }
  },
  className
}: TeamNotificationCenterProps) {
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedTab, setSelectedTab] = useState('all')
  const [priorityFilter, setPriorityFilter] = useState<TeamNotification['priority'] | 'all'>('all')
  const [typeFilter, setTypeFilter] = useState<TeamNotification['type'] | 'all'>('all')

  // Filter notifications based on current filters
  const filteredNotifications = notifications.filter(notification => {
    // Search filter
    if (searchQuery) {
      const query = searchQuery.toLowerCase()
      if (!notification.title.toLowerCase().includes(query) && 
          !notification.message.toLowerCase().includes(query)) {
        return false
      }
    }
    
    // Tab filter
    if (selectedTab === 'unread' && notification.readAt) return false
    if (selectedTab === 'urgent' && notification.priority !== 'urgent') return false
    
    // Priority filter
    if (priorityFilter !== 'all' && notification.priority !== priorityFilter) return false
    
    // Type filter
    if (typeFilter !== 'all' && notification.type !== typeFilter) return false
    
    // Settings filter - check if notification type is enabled
    if (!settings.types[notification.type]) return false
    if (!settings.priority[notification.priority]) return false
    
    return true
  })

  const unreadCount = notifications.filter(n => !n.readAt).length
  const urgentCount = notifications.filter(n => n.priority === 'urgent' && !n.readAt).length

  // Play notification sound for new notifications
  useEffect(() => {
    if (settings.soundEnabled && notifications.length > 0) {
      const latestNotification = notifications[0]
      const isVeryRecent = new Date().getTime() - latestNotification.createdAt.getTime() < 5000 // 5 seconds
      
      if (!latestNotification.readAt && isVeryRecent) {
        // Create and play notification sound
        const audio = new Audio('/notification-sound.mp3')
        audio.volume = 0.3
        audio.play().catch(() => {
          // Silently handle audio play failures
        })
      }
    }
  }, [notifications, settings.soundEnabled])

  return (
    <div className={cn("space-y-4", className)}>
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="relative">
            <Bell className="h-6 w-6" />
            {unreadCount > 0 && (
              <Badge 
                variant="destructive" 
                className="absolute -top-2 -right-2 h-5 w-5 flex items-center justify-center p-0 text-xs"
              >
                {unreadCount > 99 ? '99+' : unreadCount}
              </Badge>
            )}
          </div>
          <div>
            <h2 className="text-xl font-semibold">Notifications</h2>
            <p className="text-sm text-gray-600">
              {unreadCount} unread{urgentCount > 0 && `, ${urgentCount} urgent`}
            </p>
          </div>
        </div>
        
        <div className="flex items-center gap-2">
          {unreadCount > 0 && (
            <Button variant="outline" size="sm" onClick={onMarkAllAsRead}>
              <Check className="h-4 w-4 mr-2" />
              Mark all read
            </Button>
          )}
          <Button variant="outline" size="sm" onClick={onClearAll}>
            <Trash2 className="h-4 w-4 mr-2" />
            Clear all
          </Button>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="flex-1">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
            <Input
              placeholder="Search notifications..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10"
            />
          </div>
        </div>
        
        <div className="flex gap-2">
          <Select value={priorityFilter} onValueChange={(value: any) => setPriorityFilter(value)}>
            <SelectTrigger className="w-32">
              <SelectValue placeholder="Priority" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Priorities</SelectItem>
              <SelectItem value="urgent">Urgent</SelectItem>
              <SelectItem value="high">High</SelectItem>
              <SelectItem value="medium">Medium</SelectItem>
              <SelectItem value="low">Low</SelectItem>
            </SelectContent>
          </Select>
          
          <Select value={typeFilter} onValueChange={(value: any) => setTypeFilter(value)}>
            <SelectTrigger className="w-40">
              <SelectValue placeholder="Type" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Types</SelectItem>
              <SelectItem value="session_started">Sessions</SelectItem>
              <SelectItem value="model_ready">Models</SelectItem>
              <SelectItem value="review_needed">Reviews</SelectItem>
              <SelectItem value="annotation_assigned">Annotations</SelectItem>
              <SelectItem value="clip_approved">Clips</SelectItem>
              <SelectItem value="system_alert">System</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>

      {/* Tabs */}
      <Tabs value={selectedTab} onValueChange={setSelectedTab}>
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="all">
            All ({notifications.length})
          </TabsTrigger>
          <TabsTrigger value="unread">
            Unread ({unreadCount})
          </TabsTrigger>
          <TabsTrigger value="urgent">
            Urgent ({urgentCount})
          </TabsTrigger>
          <TabsTrigger value="settings">
            <Settings className="h-4 w-4" />
          </TabsTrigger>
        </TabsList>

        <TabsContent value="all" className="mt-4">
          <ScrollArea className="h-96">
            <div className="space-y-3">
              {filteredNotifications.length === 0 ? (
                <Card>
                  <CardContent className="p-8 text-center">
                    <Bell className="h-12 w-12 mx-auto text-gray-400 mb-4" />
                    <h3 className="font-semibold text-gray-900 mb-2">No notifications</h3>
                    <p className="text-gray-600">You're all caught up!</p>
                  </CardContent>
                </Card>
              ) : (
                filteredNotifications.map(notification => (
                  <NotificationCard
                    key={notification.id}
                    notification={notification}
                    onMarkAsRead={onMarkAsRead}
                    onDelete={onDeleteNotification}
                    onAction={onNotificationAction}
                  />
                ))
              )}
            </div>
          </ScrollArea>
        </TabsContent>

        <TabsContent value="unread" className="mt-4">
          <ScrollArea className="h-96">
            <div className="space-y-3">
              {filteredNotifications.filter(n => !n.readAt).map(notification => (
                <NotificationCard
                  key={notification.id}
                  notification={notification}
                  onMarkAsRead={onMarkAsRead}
                  onDelete={onDeleteNotification}
                  onAction={onNotificationAction}
                />
              ))}
            </div>
          </ScrollArea>
        </TabsContent>

        <TabsContent value="urgent" className="mt-4">
          <ScrollArea className="h-96">
            <div className="space-y-3">
              {filteredNotifications.filter(n => n.priority === 'urgent').map(notification => (
                <NotificationCard
                  key={notification.id}
                  notification={notification}
                  onMarkAsRead={onMarkAsRead}
                  onDelete={onDeleteNotification}
                  onAction={onNotificationAction}
                />
              ))}
            </div>
          </ScrollArea>
        </TabsContent>

        <TabsContent value="settings" className="mt-4">
          <Card>
            <CardHeader>
              <CardTitle>Notification Settings</CardTitle>
            </CardHeader>
            <CardContent>
              <NotificationSettings settings={settings} onUpdate={onSettingsUpdate} />
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}