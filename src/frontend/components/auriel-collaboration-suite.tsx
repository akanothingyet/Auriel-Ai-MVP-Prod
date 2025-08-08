import * as React from "react"
import { useState, useEffect } from "react"
import { 
  Users, 
  Video, 
  Brain, 
  MessageSquare, 
  Settings, 
  Play,
  Pause,
  MonitorPlay,
  Activity,
  Bell,
  Zap,
  CheckCircle,
  AlertTriangle
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Badge } from "@/components/ui/badge"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Separator } from "@/components/ui/separator"
import { Toast } from "@/components/ui/toast"

// Import our collaboration components
import { CollaborativeVideoTimeline } from "./collaborative-video-timeline"
import { TeamTrainingDashboard } from "./team-training-dashboard"
import { TeamNotificationCenter } from "./team-notification-center"
import { CollaborationMonitoringDashboard } from "./collaboration-monitoring-dashboard"
import { useCollaboration } from "@/hooks/use-collaboration"
import { useAuth } from "@/auriel-ai-platform/src/services/AuthService"

interface AurielCollaborationSuiteProps {
  className?: string
  initialTab?: string
}

// Comprehensive example showcasing all collaboration features integrated
export function AurielCollaborationSuite({ 
  className, 
  initialTab = "dashboard" 
}: AurielCollaborationSuiteProps) {
  const [selectedTab, setSelectedTab] = useState(initialTab)
  const [isCollaborationActive, setIsCollaborationActive] = useState(false)
  const [systemStatus, setSystemStatus] = useState<'initializing' | 'ready' | 'error'>('initializing')

  // Initialize authentication and collaboration services
  const auth = useAuth()
  const collaboration = useCollaboration({
    authToken: auth.getWebSocketToken() || "demo_token",
    userId: auth.getUser()?.id || "demo_user",
    userName: auth.getUserProfile()?.name || "Demo User",
    userRole: (auth.getUserProfile()?.role as any) || "trainer",
    userAvatar: auth.getUserProfile()?.avatar_url,
    autoConnect: false
  })

  // System initialization
  useEffect(() => {
    const initializeSystem = async () => {
      try {
        // Wait for auth to initialize
        if (auth.isAuthenticated()) {
          // Connect to collaboration service
          collaboration.connect()
          setIsCollaborationActive(true)
          setSystemStatus('ready')
        } else {
          setSystemStatus('ready')
        }
      } catch (error) {
        console.error('Failed to initialize collaboration system:', error)
        setSystemStatus('error')
      }
    }

    initializeSystem()
  }, [auth.isAuthenticated()])

  // Mock data for comprehensive demonstration
  const mockTeamMembers = [
    {
      id: "user_1",
      name: auth.getUserProfile()?.name || "You",
      role: (auth.getUserProfile()?.role as any) || "trainer",
      avatar: auth.getUserProfile()?.avatar_url,
      isOnline: true,
      color: "#3B82F6",
      status: "available" as const,
      currentTask: "Reviewing viral moments",
      performance: { accuracy: 92, speed: 78, contributions: 45 },
      specializations: ["viral_detection", "audio_analysis"]
    },
    {
      id: "user_2",
      name: "Sarah Chen",
      role: "reviewer" as const,
      avatar: "/avatars/sarah.jpg",
      isOnline: true,
      color: "#EF4444",
      status: "reviewing" as const,
      currentTask: "Model evaluation",
      performance: { accuracy: 87, speed: 85, contributions: 38 },
      specializations: ["model_review", "quality_assurance"]
    },
    {
      id: "user_3",
      name: "Mike Rodriguez",
      role: "analyst" as const,
      avatar: "/avatars/mike.jpg",
      isOnline: true,
      color: "#10B981",
      status: "training" as const,
      currentTask: "Data annotation",
      performance: { accuracy: 91, speed: 73, contributions: 52 },
      specializations: ["data_analysis", "annotation"]
    },
    {
      id: "user_4",
      name: "Emma Thompson",
      role: "admin" as const,
      avatar: "/avatars/emma.jpg",
      isOnline: false,
      color: "#F59E0B",
      status: "available" as const,
      performance: { accuracy: 95, speed: 82, contributions: 67 },
      specializations: ["system_admin", "team_management"]
    }
  ]

  const mockActiveSessions = [
    {
      id: "session_1",
      name: "Viral Moment Detection Training",
      type: "model_training" as const,
      status: "active" as const,
      startTime: new Date(),
      duration: 120,
      participants: ["user_1", "user_2", "user_3"],
      metrics: {
        progress: 67,
        accuracy: 89.2,
        samplesProcessed: 1340,
        totalSamples: 2000,
        avgProcessingTime: 0.23
      },
      model: {
        name: "ViralMomentNet",
        version: "v2.3",
        architecture: "Transformer",
        performance: 91.5
      }
    }
  ]

  const mockNotifications = [
    {
      id: "notif_1",
      type: "model_ready" as const,
      title: "Model Training Complete",
      message: "ViralMomentNet v2.3 has completed training and achieved 91.5% accuracy",
      priority: "high" as const,
      createdAt: new Date(Date.now() - 120000),
      metadata: {
        modelId: "vm-net-v2.3",
        accuracy: 91.5,
        userName: "Training System"
      },
      actions: [
        {
          id: "review",
          label: "Review Model",
          type: "primary" as const,
          handler: () => console.log("Review model")
        },
        {
          id: "deploy",
          label: "Deploy",
          type: "secondary" as const,
          handler: () => console.log("Deploy model")
        }
      ]
    },
    {
      id: "notif_2",
      type: "session_started" as const,
      title: "Training Session Active",
      message: "Collaborative training session has 3 active participants",
      priority: "medium" as const,
      createdAt: new Date(Date.now() - 300000),
      metadata: {
        sessionId: "session_1",
        participantCount: 3
      }
    }
  ]

  const toggleCollaboration = () => {
    if (isCollaborationActive) {
      collaboration.disconnect()
      setIsCollaborationActive(false)
    } else {
      collaboration.connect()
      setIsCollaborationActive(true)
    }
  }

  const getSystemStatusBadge = () => {
    switch (systemStatus) {
      case 'initializing':
        return <Badge variant="secondary" className="animate-pulse">Initializing...</Badge>
      case 'ready':
        return <Badge variant="default" className="bg-green-500">System Ready</Badge>
      case 'error':
        return <Badge variant="destructive">System Error</Badge>
    }
  }

  const getConnectionStats = () => {
    if (!isCollaborationActive) {
      return { onlineUsers: 0, activeSessions: 0, notifications: 0 }
    }
    
    return {
      onlineUsers: mockTeamMembers.filter(m => m.isOnline).length,
      activeSessions: mockActiveSessions.length,
      notifications: mockNotifications.filter(n => !n.metadata?.read).length
    }
  }

  const stats = getConnectionStats()

  return (
    <div className={`space-y-6 ${className}`}>
      {/* Comprehensive Header with System Status */}
      <div className="bg-gradient-to-r from-blue-50 to-purple-50 rounded-lg p-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Auriel AI Collaboration Suite</h1>
            <p className="text-gray-600 mt-2">
              Complete real-time collaboration platform for AI model training and video processing teams
            </p>
            <div className="flex items-center gap-4 mt-4">
              {getSystemStatusBadge()}
              <div className="flex items-center gap-2 text-sm text-gray-600">
                <Users className="h-4 w-4" />
                <span>{auth.isAuthenticated() ? `Signed in as ${auth.getUserProfile()?.name}` : 'Not authenticated'}</span>
              </div>
            </div>
          </div>
          
          <div className="text-right">
            <div className="flex items-center gap-4 mb-4">
              <div className="text-center">
                <div className="text-2xl font-bold text-blue-600">{stats.onlineUsers}</div>
                <div className="text-sm text-gray-500">Online Users</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-green-600">{stats.activeSessions}</div>
                <div className="text-sm text-gray-500">Active Sessions</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-orange-600">{stats.notifications}</div>
                <div className="text-sm text-gray-500">Notifications</div>
              </div>
            </div>
            
            <div className="flex items-center gap-2">
              <div className={`w-3 h-3 rounded-full ${isCollaborationActive ? 'bg-green-500 animate-pulse' : 'bg-gray-400'}`} />
              <span className="text-sm text-gray-600 mr-4">
                {isCollaborationActive ? 'Collaboration Active' : 'Disconnected'}
              </span>
              
              <Button 
                onClick={toggleCollaboration}
                variant={isCollaborationActive ? "outline" : "default"}
                disabled={systemStatus !== 'ready'}
              >
                {isCollaborationActive ? (
                  <>
                    <Pause className="h-4 w-4 mr-2" />
                    Disconnect
                  </>
                ) : (
                  <>
                    <Play className="h-4 w-4 mr-2" />
                    Connect
                  </>
                )}
              </Button>
            </div>
          </div>
        </div>
      </div>

      {/* Real-time Status Indicators */}
      {isCollaborationActive && (
        <Card className="border-green-200 bg-green-50">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="flex items-center gap-2">
                  <CheckCircle className="h-5 w-5 text-green-600" />
                  <span className="font-semibold text-green-900">Real-time Collaboration Active</span>
                </div>
                <Separator orientation="vertical" className="h-6" />
                <div className="flex items-center gap-4">
                  <div className="flex items-center gap-1">
                    <Users className="h-4 w-4 text-green-600" />
                    <span className="text-sm text-green-700">{stats.onlineUsers} online</span>
                  </div>
                  <div className="flex items-center gap-1">
                    <Activity className="h-4 w-4 text-green-600" />
                    <span className="text-sm text-green-700">{stats.activeSessions} sessions</span>
                  </div>
                  <div className="flex items-center gap-1">
                    <Bell className="h-4 w-4 text-green-600" />
                    <span className="text-sm text-green-700">{stats.notifications} alerts</span>
                  </div>
                </div>
              </div>
              
              <div className="flex -space-x-2">
                {mockTeamMembers.filter(m => m.isOnline).map(member => (
                  <Avatar key={member.id} className="h-8 w-8 border-2 border-white">
                    <AvatarImage src={member.avatar} />
                    <AvatarFallback style={{ backgroundColor: member.color }}>
                      {member.name.charAt(0)}
                    </AvatarFallback>
                  </Avatar>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Feature Tabs */}
      <Tabs value={selectedTab} onValueChange={setSelectedTab}>
        <TabsList className="grid w-full grid-cols-5">
          <TabsTrigger value="dashboard" className="flex items-center gap-2">
            <Activity className="h-4 w-4" />
            Dashboard
          </TabsTrigger>
          <TabsTrigger value="video" className="flex items-center gap-2">
            <MonitorPlay className="h-4 w-4" />
            Video Timeline
          </TabsTrigger>
          <TabsTrigger value="training" className="flex items-center gap-2">
            <Brain className="h-4 w-4" />
            Team Training
          </TabsTrigger>
          <TabsTrigger value="notifications" className="flex items-center gap-2">
            <Bell className="h-4 w-4" />
            Notifications
          </TabsTrigger>
          <TabsTrigger value="monitoring" className="flex items-center gap-2">
            <Settings className="h-4 w-4" />
            Monitoring
          </TabsTrigger>
        </TabsList>

        <TabsContent value="dashboard" className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Quick Stats */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Activity className="h-5 w-5" />
                  System Overview
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between">
                  <span>Collaboration Health</span>
                  <Badge variant="default" className="bg-green-500">Excellent</Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span>Average Latency</span>
                  <Badge variant="secondary">42ms</Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span>Message Delivery</span>
                  <Badge variant="secondary">99.7%</Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span>System Uptime</span>
                  <Badge variant="secondary">99.9%</Badge>
                </div>
              </CardContent>
            </Card>

            {/* Team Status */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Users className="h-5 w-5" />
                  Team Status
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {mockTeamMembers.filter(m => m.isOnline).map(member => (
                  <div key={member.id} className="flex items-center gap-3">
                    <Avatar className="h-8 w-8">
                      <AvatarImage src={member.avatar} />
                      <AvatarFallback style={{ backgroundColor: member.color }}>
                        {member.name.charAt(0)}
                      </AvatarFallback>
                    </Avatar>
                    <div className="flex-1">
                      <div className="font-medium">{member.name}</div>
                      <div className="text-sm text-gray-500">{member.currentTask}</div>
                    </div>
                    <Badge 
                      variant="secondary" 
                      className={
                        member.status === 'training' ? 'bg-blue-100 text-blue-700' :
                        member.status === 'reviewing' ? 'bg-orange-100 text-orange-700' :
                        'bg-green-100 text-green-700'
                      }
                    >
                      {member.status}
                    </Badge>
                  </div>
                ))}
              </CardContent>
            </Card>

            {/* Recent Activity */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Zap className="h-5 w-5" />
                  Recent Activity
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {isCollaborationActive ? (
                  <>
                    <div className="flex items-center gap-3 p-2 bg-blue-50 rounded">
                      <div className="w-2 h-2 bg-blue-500 rounded-full animate-pulse" />
                      <span className="text-sm">Sarah is reviewing model performance</span>
                    </div>
                    <div className="flex items-center gap-3 p-2 bg-green-50 rounded">
                      <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
                      <span className="text-sm">Mike added new training annotations</span>
                    </div>
                    <div className="flex items-center gap-3 p-2 bg-orange-50 rounded">
                      <div className="w-2 h-2 bg-orange-500 rounded-full animate-pulse" />
                      <span className="text-sm">Training session at 67% completion</span>
                    </div>
                  </>
                ) : (
                  <div className="text-center py-8 text-gray-500">
                    <Activity className="h-12 w-12 mx-auto mb-4 text-gray-400" />
                    <p>Connect to see real-time activity</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Feature Highlights */}
          <Card>
            <CardHeader>
              <CardTitle>Collaboration Features</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                <div className="text-center p-4 border rounded-lg">
                  <MonitorPlay className="h-8 w-8 mx-auto mb-3 text-blue-500" />
                  <h3 className="font-semibold mb-2">Video Timeline</h3>
                  <p className="text-sm text-gray-600">Real-time collaborative video review with synchronized playback and annotations</p>
                </div>
                
                <div className="text-center p-4 border rounded-lg">
                  <Brain className="h-8 w-8 mx-auto mb-3 text-green-500" />
                  <h3 className="font-semibold mb-2">Team Training</h3>
                  <p className="text-sm text-gray-600">Shared training sessions with model evaluation and performance tracking</p>
                </div>
                
                <div className="text-center p-4 border rounded-lg">
                  <Bell className="h-8 w-8 mx-auto mb-3 text-orange-500" />
                  <h3 className="font-semibold mb-2">Smart Notifications</h3>
                  <p className="text-sm text-gray-600">Priority-based alerts and contextual team communication</p>
                </div>
                
                <div className="text-center p-4 border rounded-lg">
                  <Activity className="h-8 w-8 mx-auto mb-3 text-purple-500" />
                  <h3 className="font-semibold mb-2">Performance Monitoring</h3>
                  <p className="text-sm text-gray-600">Real-time system health and collaboration metrics</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="video" className="space-y-4">
          <CollaborativeVideoTimeline
            videoId="demo_video_1"
            videoUrl="/sample-video.mp4"
            duration={120}
            currentUser={mockTeamMembers[0]}
            collaborators={mockTeamMembers.slice(1)}
            annotations={[]}
            clipSuggestions={[]}
            onTimeUpdate={(time) => console.log("Video time:", time)}
            onAddAnnotation={(annotation) => console.log("New annotation:", annotation)}
            onAddClipSuggestion={(clip) => console.log("New clip suggestion:", clip)}
            onVoteClip={(clipId, vote) => console.log("Clip vote:", clipId, vote)}
            onApproveClip={(clipId) => console.log("Approve clip:", clipId)}
            onRejectClip={(clipId) => console.log("Reject clip:", clipId)}
          />
        </TabsContent>

        <TabsContent value="training" className="space-y-4">
          <TeamTrainingDashboard
            teamMembers={mockTeamMembers}
            currentUser={mockTeamMembers[0]}
            activeSessions={mockActiveSessions}
            scheduledSessions={[]}
            modelComparisons={[]}
            pendingAnnotations={[]}
            onStartSession={(sessionId) => console.log("Start session:", sessionId)}
            onJoinSession={(sessionId) => console.log("Join session:", sessionId)}
            onPauseSession={(sessionId) => console.log("Pause session:", sessionId)}
          />
        </TabsContent>

        <TabsContent value="notifications" className="space-y-4">
          <TeamNotificationCenter
            notifications={mockNotifications}
            currentUserId={mockTeamMembers[0].id}
            onMarkAsRead={(id) => console.log("Mark as read:", id)}
            onMarkAllAsRead={() => console.log("Mark all as read")}
            onDeleteNotification={(id) => console.log("Delete notification:", id)}
            onClearAll={() => console.log("Clear all notifications")}
            onNotificationAction={(notificationId, actionId) => console.log("Notification action:", notificationId, actionId)}
            onSettingsUpdate={(settings) => console.log("Update settings:", settings)}
          />
        </TabsContent>

        <TabsContent value="monitoring" className="space-y-4">
          <CollaborationMonitoringDashboard />
        </TabsContent>
      </Tabs>

      {/* Connection Status Footer */}
      <Card className="bg-gray-50">
        <CardContent className="p-4">
          <div className="flex items-center justify-between text-sm">
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2">
                <div className={`w-2 h-2 rounded-full ${isCollaborationActive ? 'bg-green-500' : 'bg-gray-400'}`} />
                <span>WebSocket: {isCollaborationActive ? 'Connected' : 'Disconnected'}</span>
              </div>
              <div className="flex items-center gap-2">
                <div className={`w-2 h-2 rounded-full ${auth.isAuthenticated() ? 'bg-green-500' : 'bg-gray-400'}`} />
                <span>Auth: {auth.isAuthenticated() ? 'Authenticated' : 'Not authenticated'}</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 rounded-full bg-green-500" />
                <span>Services: All systems operational</span>
              </div>
            </div>
            
            <div className="text-gray-500">
              Built for teams • Optimized for 20+ users • Real-time sync • Redis-powered
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}