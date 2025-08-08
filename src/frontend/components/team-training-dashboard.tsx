import * as React from "react"
import { useState, useEffect, useCallback } from "react"
import {
  Calendar,
  Clock,
  Users,
  Brain,
  TrendingUp,
  TrendingDown,
  Play,
  Pause,
  BarChart3,
  PieChart,
  Target,
  Award,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Settings,
  Download,
  Upload,
  RefreshCw,
  MessageSquare,
  Video,
  Zap,
  Activity,
  Database,
  Cpu,
  Eye
} from "lucide-react"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Textarea } from "@/components/ui/textarea"
import { Input } from "@/components/ui/input"
import { Switch } from "@/components/ui/switch"
import { Slider } from "@/components/ui/slider"
import { cn } from "@/lib/utils"

interface TeamMember {
  id: string
  name: string
  role: 'trainer' | 'reviewer' | 'admin' | 'analyst'
  avatar?: string
  isOnline: boolean
  currentTask?: string
  performance: {
    accuracy: number
    speed: number
    contributions: number
  }
  specializations: string[]
}

interface TrainingSession {
  id: string
  name: string
  type: 'model_training' | 'data_annotation' | 'quality_review' | 'collaborative_review'
  status: 'scheduled' | 'active' | 'paused' | 'completed' | 'cancelled'
  startTime: Date
  endTime?: Date
  duration: number
  participants: string[]
  metrics: {
    progress: number
    accuracy: number
    samplesProcessed: number
    totalSamples: number
    avgProcessingTime: number
  }
  model?: {
    name: string
    version: string
    architecture: string
    performance: number
  }
}

interface ModelComparison {
  id: string
  modelA: {
    name: string
    version: string
    accuracy: number
    speed: number
    viralPrediction: number
  }
  modelB: {
    name: string
    version: string
    accuracy: number
    speed: number
    viralPrediction: number
  }
  testResults: {
    category: string
    scoreA: number
    scoreB: number
    winner: 'A' | 'B' | 'tie'
  }[]
  status: 'pending' | 'in_progress' | 'completed'
  assignedReviewers: string[]
}

interface DatasetAnnotation {
  id: string
  videoId: string
  videoTitle: string
  assignedTo: string[]
  status: 'pending' | 'in_progress' | 'review' | 'completed'
  annotations: {
    userId: string
    timestamp: number
    labels: string[]
    confidence: number
    notes?: string
  }[]
  consensusRequired: boolean
  disagreements: number
}

interface TeamTrainingDashboardProps {
  teamMembers: TeamMember[]
  currentUser: TeamMember
  activeSessions: TrainingSession[]
  scheduledSessions: TrainingSession[]
  modelComparisons: ModelComparison[]
  pendingAnnotations: DatasetAnnotation[]
  onStartSession?: (sessionId: string) => void
  onPauseSession?: (sessionId: string) => void
  onJoinSession?: (sessionId: string) => void
  onScheduleSession?: (session: Omit<TrainingSession, 'id' | 'metrics'>) => void
  onSubmitReview?: (comparisonId: string, review: any) => void
  onAnnotateData?: (annotationId: string, annotation: any) => void
}

const TeamMemberCard = ({ member, isCurrentUser }: { member: TeamMember; isCurrentUser: boolean }) => (
  <Card className={cn("transition-all duration-200", isCurrentUser && "ring-2 ring-blue-500")}>
    <CardContent className="p-4">
      <div className="flex items-center gap-3">
        <div className="relative">
          <Avatar className="h-10 w-10">
            <AvatarImage src={member.avatar} />
            <AvatarFallback>{member.name.charAt(0)}</AvatarFallback>
          </Avatar>
          <div className={cn(
            "absolute -bottom-1 -right-1 h-3 w-3 rounded-full border-2 border-white",
            member.isOnline ? "bg-green-500" : "bg-gray-400"
          )} />
        </div>
        
        <div className="flex-1">
          <div className="flex items-center gap-2">
            <h4 className="font-semibold">{member.name}</h4>
            {isCurrentUser && <Badge variant="secondary">You</Badge>}
          </div>
          <p className="text-sm text-gray-600 capitalize">{member.role}</p>
          {member.currentTask && (
            <p className="text-xs text-blue-600 mt-1">{member.currentTask}</p>
          )}
        </div>
        
        <div className="text-right">
          <div className="flex items-center gap-1 text-xs">
            <Target className="h-3 w-3" />
            <span>{member.performance.accuracy}%</span>
          </div>
          <div className="flex items-center gap-1 text-xs">
            <Zap className="h-3 w-3" />
            <span>{member.performance.speed}/hr</span>
          </div>
        </div>
      </div>
      
      <div className="mt-3 space-y-2">
        <div className="flex flex-wrap gap-1">
          {member.specializations.map(spec => (
            <Badge key={spec} variant="outline" className="text-xs">
              {spec}
            </Badge>
          ))}
        </div>
        
        <div className="grid grid-cols-3 gap-2 text-xs">
          <div>
            <div className="text-gray-500">Accuracy</div>
            <Progress value={member.performance.accuracy} className="h-1" />
          </div>
          <div>
            <div className="text-gray-500">Speed</div>
            <Progress value={member.performance.speed} className="h-1" />
          </div>
          <div>
            <div className="text-gray-500">Contributions</div>
            <div className="font-semibold">{member.performance.contributions}</div>
          </div>
        </div>
      </div>
    </CardContent>
  </Card>
)

const TrainingSessionCard = ({ 
  session, 
  onStart, 
  onPause, 
  onJoin 
}: { 
  session: TrainingSession;
  onStart?: () => void;
  onPause?: () => void;
  onJoin?: () => void;
}) => {
  const getStatusColor = () => {
    switch (session.status) {
      case 'active':
        return 'bg-green-500'
      case 'paused':
        return 'bg-yellow-500'
      case 'scheduled':
        return 'bg-blue-500'
      case 'completed':
        return 'bg-gray-500'
      case 'cancelled':
        return 'bg-red-500'
      default:
        return 'bg-gray-400'
    }
  }

  const getTypeIcon = () => {
    switch (session.type) {
      case 'model_training':
        return <Brain className="h-4 w-4" />
      case 'data_annotation':
        return <Database className="h-4 w-4" />
      case 'quality_review':
        return <Eye className="h-4 w-4" />
      case 'collaborative_review':
        return <Users className="h-4 w-4" />
      default:
        return <Activity className="h-4 w-4" />
    }
  }

  return (
    <Card>
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            {getTypeIcon()}
            <CardTitle className="text-base">{session.name}</CardTitle>
          </div>
          <Badge className={cn("text-white", getStatusColor())}>
            {session.status}
          </Badge>
        </div>
      </CardHeader>
      
      <CardContent className="space-y-3">
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <div className="text-gray-500">Start Time</div>
            <div className="font-medium">
              {session.startTime.toLocaleTimeString()}
            </div>
          </div>
          <div>
            <div className="text-gray-500">Duration</div>
            <div className="font-medium">{session.duration}min</div>
          </div>
        </div>
        
        {session.status === 'active' && (
          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span>Progress</span>
              <span>{session.metrics.progress}%</span>
            </div>
            <Progress value={session.metrics.progress} />
            
            <div className="grid grid-cols-2 gap-4 text-xs">
              <div>
                <div className="text-gray-500">Samples</div>
                <div>{session.metrics.samplesProcessed}/{session.metrics.totalSamples}</div>
              </div>
              <div>
                <div className="text-gray-500">Accuracy</div>
                <div>{session.metrics.accuracy}%</div>
              </div>
            </div>
          </div>
        )}
        
        <div className="flex items-center gap-2">
          <Users className="h-3 w-3" />
          <div className="flex -space-x-1">
            {session.participants.slice(0, 3).map((participantId, index) => (
              <Avatar key={participantId} className="h-6 w-6 border-2 border-white">
                <AvatarFallback className="text-xs">
                  {index + 1}
                </AvatarFallback>
              </Avatar>
            ))}
            {session.participants.length > 3 && (
              <div className="h-6 w-6 rounded-full bg-gray-200 border-2 border-white flex items-center justify-center text-xs">
                +{session.participants.length - 3}
              </div>
            )}
          </div>
        </div>
        
        <div className="flex gap-2">
          {session.status === 'scheduled' && (
            <Button size="sm" onClick={onStart} className="flex-1">
              <Play className="h-3 w-3 mr-1" />
              Start
            </Button>
          )}
          {session.status === 'active' && (
            <Button size="sm" variant="outline" onClick={onPause} className="flex-1">
              <Pause className="h-3 w-3 mr-1" />
              Pause
            </Button>
          )}
          <Button size="sm" variant="outline" onClick={onJoin} className="flex-1">
            Join
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}

const ModelComparisonCard = ({ 
  comparison, 
  onSubmitReview 
}: { 
  comparison: ModelComparison;
  onSubmitReview?: (review: any) => void;
}) => {
  const [selectedWinner, setSelectedWinner] = useState<'A' | 'B' | null>(null)
  const [reviewNotes, setReviewNotes] = useState('')

  const handleSubmitReview = () => {
    if (selectedWinner && onSubmitReview) {
      onSubmitReview({
        winner: selectedWinner,
        notes: reviewNotes,
        timestamp: new Date()
      })
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <BarChart3 className="h-5 w-5" />
          Model Comparison #{comparison.id.slice(-4)}
        </CardTitle>
      </CardHeader>
      
      <CardContent className="space-y-4">
        <div className="grid grid-cols-2 gap-4">
          {/* Model A */}
          <div className="space-y-2">
            <h4 className="font-semibold text-blue-600">Model A</h4>
            <div className="text-sm">
              <div>{comparison.modelA.name} v{comparison.modelA.version}</div>
              <div className="text-gray-500">Accuracy: {comparison.modelA.accuracy}%</div>
              <div className="text-gray-500">Speed: {comparison.modelA.speed}ms</div>
              <div className="text-gray-500">Viral Prediction: {comparison.modelA.viralPrediction}%</div>
            </div>
          </div>
          
          {/* Model B */}
          <div className="space-y-2">
            <h4 className="font-semibold text-green-600">Model B</h4>
            <div className="text-sm">
              <div>{comparison.modelB.name} v{comparison.modelB.version}</div>
              <div className="text-gray-500">Accuracy: {comparison.modelB.accuracy}%</div>
              <div className="text-gray-500">Speed: {comparison.modelB.speed}ms</div>
              <div className="text-gray-500">Viral Prediction: {comparison.modelB.viralPrediction}%</div>
            </div>
          </div>
        </div>
        
        {/* Test Results */}
        <div className="space-y-2">
          <h5 className="font-medium">Test Results</h5>
          {comparison.testResults.map((result, index) => (
            <div key={index} className="flex items-center justify-between p-2 bg-gray-50 rounded">
              <span className="text-sm">{result.category}</span>
              <div className="flex items-center gap-2">
                <Badge variant="outline" className={cn(
                  result.winner === 'A' && "bg-blue-100 text-blue-700",
                  result.winner === 'B' && "bg-green-100 text-green-700"
                )}>
                  A: {result.scoreA} vs B: {result.scoreB}
                </Badge>
                {result.winner !== 'tie' && (
                  <Badge className={cn(
                    result.winner === 'A' ? "bg-blue-500" : "bg-green-500"
                  )}>
                    {result.winner} Wins
                  </Badge>
                )}
              </div>
            </div>
          ))}
        </div>
        
        {/* Review Section */}
        {comparison.status === 'completed' && (
          <div className="space-y-3 pt-3 border-t">
            <h5 className="font-medium">Submit Review</h5>
            <div className="flex gap-2">
              <Button
                size="sm"
                variant={selectedWinner === 'A' ? "default" : "outline"}
                onClick={() => setSelectedWinner('A')}
                className="flex-1"
              >
                Choose Model A
              </Button>
              <Button
                size="sm"
                variant={selectedWinner === 'B' ? "default" : "outline"}
                onClick={() => setSelectedWinner('B')}
                className="flex-1"
              >
                Choose Model B
              </Button>
            </div>
            <Textarea
              placeholder="Review notes and reasoning..."
              value={reviewNotes}
              onChange={(e) => setReviewNotes(e.target.value)}
              rows={3}
            />
            <Button
              onClick={handleSubmitReview}
              disabled={!selectedWinner}
              className="w-full"
            >
              Submit Review
            </Button>
          </div>
        )}
        
        {/* Assigned Reviewers */}
        <div className="flex items-center gap-2 text-sm text-gray-500">
          <Users className="h-3 w-3" />
          <span>Reviewers: {comparison.assignedReviewers.length}</span>
        </div>
      </CardContent>
    </Card>
  )
}

const AnnotationTaskCard = ({ 
  annotation, 
  onSubmitAnnotation 
}: { 
  annotation: DatasetAnnotation;
  onSubmitAnnotation?: (data: any) => void;
}) => {
  const [selectedLabels, setSelectedLabels] = useState<string[]>([])
  const [confidence, setConfidence] = useState([80])
  const [notes, setNotes] = useState('')

  const availableLabels = ['viral_moment', 'transition', 'highlight', 'boring', 'fast_paced', 'emotional']

  const handleSubmitAnnotation = () => {
    onSubmitAnnotation?.({
      labels: selectedLabels,
      confidence: confidence[0],
      notes,
      timestamp: Date.now()
    })
  }

  const getStatusColor = () => {
    switch (annotation.status) {
      case 'pending':
        return 'bg-gray-500'
      case 'in_progress':
        return 'bg-blue-500'
      case 'review':
        return 'bg-yellow-500'
      case 'completed':
        return 'bg-green-500'
      default:
        return 'bg-gray-400'
    }
  }

  return (
    <Card>
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardTitle className="text-base flex items-center gap-2">
            <Video className="h-4 w-4" />
            {annotation.videoTitle}
          </CardTitle>
          <Badge className={cn("text-white", getStatusColor())}>
            {annotation.status}
          </Badge>
        </div>
      </CardHeader>
      
      <CardContent className="space-y-4">
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <div className="text-gray-500">Assigned To</div>
            <div className="font-medium">{annotation.assignedTo.length} members</div>
          </div>
          <div>
            <div className="text-gray-500">Disagreements</div>
            <div className={cn(
              "font-medium",
              annotation.disagreements > 0 ? "text-red-600" : "text-green-600"
            )}>
              {annotation.disagreements}
            </div>
          </div>
        </div>
        
        {annotation.status === 'in_progress' && (
          <div className="space-y-3 pt-3 border-t">
            <h5 className="font-medium">Add Annotation</h5>
            
            <div>
              <div className="text-sm mb-2">Labels</div>
              <div className="flex flex-wrap gap-1">
                {availableLabels.map(label => (
                  <Button
                    key={label}
                    size="sm"
                    variant={selectedLabels.includes(label) ? "default" : "outline"}
                    onClick={() => {
                      setSelectedLabels(prev =>
                        prev.includes(label)
                          ? prev.filter(l => l !== label)
                          : [...prev, label]
                      )
                    }}
                    className="text-xs"
                  >
                    {label.replace('_', ' ')}
                  </Button>
                ))}
              </div>
            </div>
            
            <div>
              <div className="text-sm mb-2">Confidence: {confidence[0]}%</div>
              <Slider
                value={confidence}
                onValueChange={setConfidence}
                max={100}
                min={1}
                step={1}
              />
            </div>
            
            <Textarea
              placeholder="Additional notes..."
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              rows={2}
            />
            
            <Button
              onClick={handleSubmitAnnotation}
              disabled={selectedLabels.length === 0}
              className="w-full"
            >
              Submit Annotation
            </Button>
          </div>
        )}
        
        {annotation.annotations.length > 0 && (
          <div className="space-y-2">
            <h6 className="text-sm font-medium">Existing Annotations</h6>
            {annotation.annotations.slice(0, 2).map((ann, index) => (
              <div key={index} className="text-xs p-2 bg-gray-50 rounded">
                <div className="flex justify-between mb-1">
                  <span>User {ann.userId.slice(-4)}</span>
                  <span>{ann.confidence}% confidence</span>
                </div>
                <div className="flex flex-wrap gap-1">
                  {ann.labels.map(label => (
                    <Badge key={label} variant="secondary" className="text-xs">
                      {label}
                    </Badge>
                  ))}
                </div>
              </div>
            ))}
            {annotation.annotations.length > 2 && (
              <div className="text-xs text-gray-500">
                +{annotation.annotations.length - 2} more annotations
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  )
}

export function TeamTrainingDashboard({
  teamMembers,
  currentUser,
  activeSessions,
  scheduledSessions,
  modelComparisons,
  pendingAnnotations,
  onStartSession,
  onPauseSession,
  onJoinSession,
  onScheduleSession,
  onSubmitReview,
  onAnnotateData
}: TeamTrainingDashboardProps) {
  const [selectedTab, setSelectedTab] = useState('overview')
  const [isCreatingSession, setIsCreatingSession] = useState(false)

  const totalActiveSessions = activeSessions.length
  const totalOnlineMembers = teamMembers.filter(m => m.isOnline).length
  const avgTeamAccuracy = teamMembers.reduce((acc, m) => acc + m.performance.accuracy, 0) / teamMembers.length
  const pendingTasks = pendingAnnotations.filter(a => a.status === 'pending').length

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Team Training Center</h1>
          <p className="text-gray-600">
            Collaborative AI model training and evaluation dashboard
          </p>
        </div>
        <div className="flex items-center gap-4">
          <div className="text-right">
            <div className="text-sm text-gray-500">Today's Progress</div>
            <div className="font-semibold">{avgTeamAccuracy.toFixed(1)}% Avg Accuracy</div>
          </div>
          <Button onClick={() => setIsCreatingSession(true)}>
            <Calendar className="h-4 w-4 mr-2" />
            Schedule Session
          </Button>
        </div>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-blue-100 rounded-lg">
                <Activity className="h-5 w-5 text-blue-600" />
              </div>
              <div>
                <div className="text-2xl font-bold">{totalActiveSessions}</div>
                <div className="text-sm text-gray-500">Active Sessions</div>
              </div>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-green-100 rounded-lg">
                <Users className="h-5 w-5 text-green-600" />
              </div>
              <div>
                <div className="text-2xl font-bold">{totalOnlineMembers}</div>
                <div className="text-sm text-gray-500">Online Members</div>
              </div>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-yellow-100 rounded-lg">
                <Clock className="h-5 w-5 text-yellow-600" />
              </div>
              <div>
                <div className="text-2xl font-bold">{pendingTasks}</div>
                <div className="text-sm text-gray-500">Pending Tasks</div>
              </div>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-purple-100 rounded-lg">
                <Target className="h-5 w-5 text-purple-600" />
              </div>
              <div>
                <div className="text-2xl font-bold">{avgTeamAccuracy.toFixed(1)}%</div>
                <div className="text-sm text-gray-500">Team Accuracy</div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Main Content Tabs */}
      <Tabs value={selectedTab} onValueChange={setSelectedTab}>
        <TabsList className="grid w-full grid-cols-5">
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="sessions">Training Sessions</TabsTrigger>
          <TabsTrigger value="models">Model Evaluation</TabsTrigger>
          <TabsTrigger value="annotations">Data Annotation</TabsTrigger>
          <TabsTrigger value="team">Team Performance</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Active Sessions */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Brain className="h-5 w-5" />
                  Active Training Sessions
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {activeSessions.slice(0, 3).map(session => (
                  <div key={session.id} className="flex items-center justify-between p-3 border rounded-lg">
                    <div>
                      <div className="font-medium">{session.name}</div>
                      <div className="text-sm text-gray-500">{session.metrics.progress}% complete</div>
                    </div>
                    <div className="flex items-center gap-2">
                      <Progress value={session.metrics.progress} className="w-20" />
                      <Button size="sm" variant="outline" onClick={() => onJoinSession?.(session.id)}>
                        Join
                      </Button>
                    </div>
                  </div>
                ))}
                {activeSessions.length === 0 && (
                  <div className="text-center py-8 text-gray-500">
                    No active sessions. Start a new training session to begin.
                  </div>
                )}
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
                {teamMembers.filter(m => m.isOnline).slice(0, 4).map(member => (
                  <div key={member.id} className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <Avatar className="h-8 w-8">
                        <AvatarImage src={member.avatar} />
                        <AvatarFallback>{member.name.charAt(0)}</AvatarFallback>
                      </Avatar>
                      <div>
                        <div className="font-medium">{member.name}</div>
                        <div className="text-sm text-gray-500">{member.currentTask || 'Available'}</div>
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-sm font-medium">{member.performance.accuracy}%</div>
                      <div className="text-xs text-gray-500">accuracy</div>
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="sessions" className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-semibold">Training Sessions</h2>
            <div className="flex gap-2">
              <Select defaultValue="all">
                <SelectTrigger className="w-40">
                  <SelectValue placeholder="Filter sessions" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Sessions</SelectItem>
                  <SelectItem value="active">Active</SelectItem>
                  <SelectItem value="scheduled">Scheduled</SelectItem>
                  <SelectItem value="completed">Completed</SelectItem>
                </SelectContent>
              </Select>
              <Button variant="outline">
                <RefreshCw className="h-4 w-4 mr-2" />
                Refresh
              </Button>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {[...activeSessions, ...scheduledSessions].map(session => (
              <TrainingSessionCard
                key={session.id}
                session={session}
                onStart={() => onStartSession?.(session.id)}
                onPause={() => onPauseSession?.(session.id)}
                onJoin={() => onJoinSession?.(session.id)}
              />
            ))}
          </div>
        </TabsContent>

        <TabsContent value="models" className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-semibold">Model Evaluation & Comparison</h2>
            <Button variant="outline">
              <Download className="h-4 w-4 mr-2" />
              Export Results
            </Button>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {modelComparisons.map(comparison => (
              <ModelComparisonCard
                key={comparison.id}
                comparison={comparison}
                onSubmitReview={(review) => onSubmitReview?.(comparison.id, review)}
              />
            ))}
          </div>
        </TabsContent>

        <TabsContent value="annotations" className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-semibold">Data Annotation Tasks</h2>
            <div className="flex gap-2">
              <Badge variant="outline">
                {pendingAnnotations.filter(a => a.status === 'pending').length} Pending
              </Badge>
              <Badge variant="outline">
                {pendingAnnotations.filter(a => a.status === 'in_progress').length} In Progress
              </Badge>
              <Badge variant="outline">
                {pendingAnnotations.filter(a => a.status === 'review').length} In Review
              </Badge>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {pendingAnnotations.map(annotation => (
              <AnnotationTaskCard
                key={annotation.id}
                annotation={annotation}
                onSubmitAnnotation={(data) => onAnnotateData?.(annotation.id, data)}
              />
            ))}
          </div>
        </TabsContent>

        <TabsContent value="team" className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-semibold">Team Performance</h2>
            <Select defaultValue="week">
              <SelectTrigger className="w-32">
                <SelectValue placeholder="Time period" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="day">Today</SelectItem>
                <SelectItem value="week">This Week</SelectItem>
                <SelectItem value="month">This Month</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {teamMembers.map(member => (
              <TeamMemberCard
                key={member.id}
                member={member}
                isCurrentUser={member.id === currentUser.id}
              />
            ))}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  )
}