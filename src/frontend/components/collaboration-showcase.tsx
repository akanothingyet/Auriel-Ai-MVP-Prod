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
  MonitorPlay
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"

// Import our collaboration components
import { CollaborativeVideoTimeline } from "./collaborative-video-timeline"
import { TeamTrainingDashboard } from "./team-training-dashboard"
import { TeamNotificationCenter } from "./team-notification-center"
import { useCollaboration } from "@/hooks/use-collaboration"

// Mock data for demonstration
const mockUser = {
  id: "user_1",
  name: "Alex Johnson",
  role: "trainer" as const,
  avatar: "/avatars/alex.jpg",
  color: "#3B82F6",
  isOnline: true,
  status: "available" as const
}

const mockCollaborators = [
  {
    id: "user_2",
    name: "Sarah Chen",
    role: "reviewer" as const,
    avatar: "/avatars/sarah.jpg",
    color: "#EF4444",
    isOnline: true,
    currentTime: 45.2,
    status: "reviewing" as const
  },
  {
    id: "user_3",
    name: "Mike Rodriguez",
    role: "analyst" as const,
    avatar: "/avatars/mike.jpg",
    color: "#10B981",
    isOnline: true,
    currentTime: 32.1,
    status: "training" as const
  },
  {
    id: "user_4",
    name: "Emma Thompson",
    role: "admin" as const,
    avatar: "/avatars/emma.jpg",
    color: "#F59E0B",
    isOnline: false,
    status: "available" as const
  }
]

const mockAnnotations = [
  {
    id: "ann_1",
    userId: "user_2",
    videoId: "video_1",
    timestamp: 25.3,
    type: "comment" as const,
    content: "This transition looks great! Perfect for viral potential.",
    position: { x: 200, y: 150 },
    createdAt: new Date(Date.now() - 300000) // 5 minutes ago
  },
  {
    id: "ann_2",
    userId: "user_3",
    videoId: "video_1",
    timestamp: 47.8,
    type: "clip_suggestion" as const,
    content: "Strong emotional moment - this could be a standalone clip",
    position: { x: 350, y: 200 },
    createdAt: new Date(Date.now() - 120000) // 2 minutes ago
  }
]

const mockClipSuggestions = [
  {
    id: "clip_1",
    startTime: 15.0,
    endTime: 30.0,
    userId: "user_2",
    title: "Opening Hook",
    description: "Strong attention-grabbing moment",
    viralScore: 87,
    status: "approved" as const,
    votes: [
      { userId: "user_2", vote: "up" as const },
      { userId: "user_3", vote: "up" as const }
    ]
  },
  {
    id: "clip_2",
    startTime: 45.0,
    endTime: 60.0,
    userId: "user_3",
    title: "Key Insight",
    description: "Main value proposition",
    viralScore: 72,
    status: "pending" as const,
    votes: []
  }
]

const mockTrainingSessions = [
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
    type: "session_started" as const,
    title: "Training Session Started",
    message: "Viral Moment Detection Training has begun with 3 participants",
    priority: "medium" as const,
    createdAt: new Date(Date.now() - 600000), // 10 minutes ago
    metadata: {
      sessionId: "session_1",
      userName: "Alex Johnson"
    }
  },
  {
    id: "notif_2",
    type: "model_ready" as const,
    title: "Model Ready for Review",
    message: "ViralMomentNet v2.3 has completed training and needs validation",
    priority: "high" as const,
    createdAt: new Date(Date.now() - 180000), // 3 minutes ago
    readAt: undefined,
    actionUrl: "/models/vm-net-v2.3/review"
  },
  {
    id: "notif_3",
    type: "clip_approved" as const,
    title: "Clip Approved",
    message: "Your clip suggestion 'Opening Hook' was approved by the team",
    priority: "low" as const,
    createdAt: new Date(Date.now() - 60000), // 1 minute ago
    metadata: {
      clipId: "clip_1",
      videoId: "video_1"
    }
  }
]

interface CollaborationShowcaseProps {
  className?: string
}

export function CollaborationShowcase({ className }: CollaborationShowcaseProps) {
  const [selectedTab, setSelectedTab] = useState("timeline")
  const [isCollaborationActive, setIsCollaborationActive] = useState(false)

  // Initialize collaboration service
  const collaboration = useCollaboration({
    authToken: "demo_token_123",
    userId: mockUser.id,
    userName: mockUser.name,
    userRole: mockUser.role,
    userAvatar: mockUser.avatar,
    autoConnect: false // Don't auto-connect for demo
  })

  // Mock collaboration handlers
  const handleVideoTimeUpdate = (time: number) => {
    console.log("Video time updated:", time)
    if (isCollaborationActive) {
      collaboration.syncVideoTime("video_1", time)
    }
  }

  const handleAddAnnotation = (annotation: any) => {
    console.log("Adding annotation:", annotation)
    if (isCollaborationActive) {
      collaboration.addAnnotation(annotation)
    }
  }

  const handleAddClipSuggestion = (clip: any) => {
    console.log("Adding clip suggestion:", clip)
    // In real implementation, this would create the clip via API
  }

  const handleVoteClip = (clipId: string, vote: 'up' | 'down') => {
    console.log("Voting on clip:", clipId, vote)
    // In real implementation, this would submit vote via API
  }

  const handleStartSession = (sessionId: string) => {
    console.log("Starting session:", sessionId)
    if (isCollaborationActive) {
      collaboration.startModelTraining(sessionId, { modelType: "viral_detection" })
    }
  }

  const handleJoinSession = (sessionId: string) => {
    console.log("Joining session:", sessionId)
    if (isCollaborationActive) {
      collaboration.joinTrainingSession(sessionId)
    }
  }

  const handleMarkNotificationRead = (notificationId: string) => {
    console.log("Marking notification as read:", notificationId)
  }

  const handleNotificationAction = (notificationId: string, actionId: string) => {
    console.log("Notification action:", notificationId, actionId)
  }

  const toggleCollaboration = () => {
    if (isCollaborationActive) {
      collaboration.disconnect()
      setIsCollaborationActive(false)
    } else {
      collaboration.connect()
      setIsCollaborationActive(true)
    }
  }

  return (
    <div className={`space-y-6 ${className}`}>
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Real-time Team Collaboration</h1>
          <p className="text-gray-600 mt-2">
            Experience seamless team coordination for daily model training and video processing operations
          </p>
        </div>
        
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2">
            <div className={`w-3 h-3 rounded-full ${isCollaborationActive ? 'bg-green-500' : 'bg-gray-400'}`} />
            <span className="text-sm text-gray-600">
              {isCollaborationActive ? 'Connected' : 'Disconnected'}
            </span>
          </div>
          
          <Button 
            onClick={toggleCollaboration}
            variant={isCollaborationActive ? "outline" : "default"}
          >
            {isCollaborationActive ? (
              <>
                <Pause className="h-4 w-4 mr-2" />
                Disconnect
              </>
            ) : (
              <>
                <Play className="h-4 w-4 mr-2" />
                Start Collaboration
              </>
            )}
          </Button>
        </div>
      </div>

      {/* Connection Status */}
      {isCollaborationActive && (
        <Card className="border-green-200 bg-green-50">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Users className="h-5 w-5 text-green-600" />
                <div>
                  <h4 className="font-semibold text-green-900">Collaboration Active</h4>
                  <p className="text-sm text-green-700">
                    Connected to team workspace with {mockCollaborators.filter(u => u.isOnline).length + 1} members online
                  </p>
                </div>
              </div>
              
              <div className="flex items-center gap-4">
                <Badge variant="secondary" className="bg-green-100 text-green-700">
                  {collaboration.state.connectionStats.onlineUsersCount} Online
                </Badge>
                <Badge variant="secondary" className="bg-blue-100 text-blue-700">
                  {collaboration.state.connectionStats.activeSessionsCount} Active Sessions
                </Badge>
                <Badge variant="secondary" className="bg-orange-100 text-orange-700">
                  {collaboration.state.connectionStats.unreadNotificationsCount} Notifications
                </Badge>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Main Collaboration Interface */}
      <Tabs value={selectedTab} onValueChange={setSelectedTab}>
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="timeline" className="flex items-center gap-2">
            <MonitorPlay className="h-4 w-4" />
            Video Timeline
          </TabsTrigger>
          <TabsTrigger value="training" className="flex items-center gap-2">
            <Brain className="h-4 w-4" />
            Team Training
          </TabsTrigger>
          <TabsTrigger value="notifications" className="flex items-center gap-2">
            <MessageSquare className="h-4 w-4" />
            Notifications
          </TabsTrigger>
          <TabsTrigger value="settings" className="flex items-center gap-2">
            <Settings className="h-4 w-4" />
            Settings
          </TabsTrigger>
        </TabsList>

        <TabsContent value="timeline" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Video className="h-5 w-5" />
                Collaborative Video Review
              </CardTitle>
            </CardHeader>
            <CardContent>
              <CollaborativeVideoTimeline
                videoId="video_1"
                videoUrl="/sample-video.mp4"
                duration={120}
                currentUser={mockUser}
                collaborators={mockCollaborators}
                annotations={mockAnnotations}
                clipSuggestions={mockClipSuggestions}
                onTimeUpdate={handleVideoTimeUpdate}
                onAddAnnotation={handleAddAnnotation}
                onAddClipSuggestion={handleAddClipSuggestion}
                onVoteClip={handleVoteClip}
                onApproveClip={(clipId) => console.log("Approving clip:", clipId)}
                onRejectClip={(clipId) => console.log("Rejecting clip:", clipId)}
              />
            </CardContent>
          </Card>

          {/* Real-time Activity Feed */}
          <Card>
            <CardHeader>
              <CardTitle>Real-time Team Activity</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {isCollaborationActive ? (
                  <>
                    <div className="flex items-center gap-3 p-3 bg-blue-50 rounded-lg">
                      <div className="w-2 h-2 bg-blue-500 rounded-full animate-pulse" />
                      <span className="text-sm">Sarah is reviewing the timeline at 0:45</span>
                    </div>
                    <div className="flex items-center gap-3 p-3 bg-green-50 rounded-lg">
                      <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
                      <span className="text-sm">Mike added a new annotation at 0:47</span>
                    </div>
                    <div className="flex items-center gap-3 p-3 bg-orange-50 rounded-lg">
                      <div className="w-2 h-2 bg-orange-500 rounded-full animate-pulse" />
                      <span className="text-sm">Training session progress: 67% complete</span>
                    </div>
                  </>
                ) : (
                  <div className="text-center py-8 text-gray-500">
                    <Users className="h-12 w-12 mx-auto mb-4 text-gray-400" />
                    <p>Connect to see real-time team activity</p>
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="training" className="space-y-4">
          <TeamTrainingDashboard
            teamMembers={[mockUser, ...mockCollaborators]}
            currentUser={mockUser}
            activeSessions={mockTrainingSessions}
            scheduledSessions={[]}
            modelComparisons={[]}
            pendingAnnotations={[]}
            onStartSession={handleStartSession}
            onJoinSession={handleJoinSession}
            onPauseSession={(sessionId) => console.log("Pausing session:", sessionId)}
          />
        </TabsContent>

        <TabsContent value="notifications" className="space-y-4">
          <TeamNotificationCenter
            notifications={mockNotifications}
            currentUserId={mockUser.id}
            onMarkAsRead={handleMarkNotificationRead}
            onMarkAllAsRead={() => console.log("Marking all as read")}
            onDeleteNotification={(id) => console.log("Deleting notification:", id)}
            onClearAll={() => console.log("Clearing all notifications")}
            onNotificationAction={handleNotificationAction}
            onSettingsUpdate={(settings) => console.log("Updating settings:", settings)}
          />
        </TabsContent>

        <TabsContent value="settings" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Collaboration Settings</CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              <div>
                <h4 className="font-semibold mb-3">Connection Status</h4>
                <div className="grid grid-cols-2 gap-4">
                  <div className="p-3 border rounded-lg">
                    <div className="text-sm text-gray-500">WebSocket Status</div>
                    <div className={`font-medium ${collaboration.state.isConnected ? 'text-green-600' : 'text-red-600'}`}>
                      {collaboration.state.isConnected ? 'Connected' : 'Disconnected'}
                    </div>
                  </div>
                  <div className="p-3 border rounded-lg">
                    <div className="text-sm text-gray-500">Connection Health</div>
                    <div className={`font-medium ${collaboration.getConnectionHealth() ? 'text-green-600' : 'text-red-600'}`}>
                      {collaboration.getConnectionHealth() ? 'Healthy' : 'Unhealthy'}
                    </div>
                  </div>
                </div>
              </div>

              <Separator />

              <div>
                <h4 className="font-semibold mb-3">Features Overview</h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="p-4 border rounded-lg">
                    <h5 className="font-medium mb-2">Real-time Video Collaboration</h5>
                    <ul className="text-sm text-gray-600 space-y-1">
                      <li>• Synchronized video playback</li>
                      <li>• Live cursor tracking</li>
                      <li>• Real-time annotations</li>
                      <li>• Collaborative clip selection</li>
                    </ul>
                  </div>
                  
                  <div className="p-4 border rounded-lg">
                    <h5 className="font-medium mb-2">Team Training Dashboard</h5>
                    <ul className="text-sm text-gray-600 space-y-1">
                      <li>• Shared training sessions</li>
                      <li>• Model comparison tools</li>
                      <li>• Team performance tracking</li>
                      <li>• Collaborative evaluation</li>
                    </ul>
                  </div>
                  
                  <div className="p-4 border rounded-lg">
                    <h5 className="font-medium mb-2">Smart Notifications</h5>
                    <ul className="text-sm text-gray-600 space-y-1">
                      <li>• Priority-based filtering</li>
                      <li>• Real-time team updates</li>
                      <li>• Action-oriented alerts</li>
                      <li>• Contextual messaging</li>
                    </ul>
                  </div>
                  
                  <div className="p-4 border rounded-lg">
                    <h5 className="font-medium mb-2">Performance Optimized</h5>
                    <ul className="text-sm text-gray-600 space-y-1">
                      <li>• Supports 20+ concurrent users</li>
                      <li>• Redis-backed session management</li>
                      <li>• Efficient data synchronization</li>
                      <li>• WebSocket with fallback support</li>
                    </ul>
                  </div>
                </div>
              </div>

              <Separator />

              <div>
                <h4 className="font-semibold mb-3">Technical Implementation</h4>
                <div className="bg-gray-50 p-4 rounded-lg">
                  <pre className="text-sm text-gray-700">
{`// Real-time collaboration features:
• WebSocket server (port 3004) for live communication
• Redis pub/sub for scalable message distribution  
• JWT authentication with role-based permissions
• Cursor tracking and user presence indicators
• Real-time video synchronization across team members
• Collaborative annotation system with conflict resolution
• Team training session management with live progress
• Smart notification system with priority filtering
• Voice comment support for enhanced communication
• Optimized for 20+ concurrent users with Redis clustering`}
                  </pre>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}