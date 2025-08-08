import React, { useState, useEffect, useCallback } from 'react'
import { 
  CheckCircle, 
  Clock, 
  AlertTriangle, 
  Cpu, 
  Zap, 
  Brain, 
  Eye, 
  Mic, 
  Music,
  TrendingUp,
  Activity,
  Database,
  Target,
  Play,
  Pause,
  Settings,
  Sparkles,
  Camera,
  FileVideo,
  Headphones,
  Palette
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { cn } from '@/lib/utils'

interface ProcessingStage {
  id: string
  name: string
  description: string
  status: 'pending' | 'processing' | 'completed' | 'error'
  progress: number
  duration: number // seconds
  estimatedDuration: number
  icon: React.ElementType
}

interface AISystem {
  id: string
  name: string
  status: 'idle' | 'processing' | 'error' | 'offline'
  progress: number
  currentTask?: string
  icon: React.ElementType
  category: 'vision' | 'audio' | 'analysis' | 'prediction'
}

interface PreviewFrame {
  id: string
  timestamp: number
  thumbnailUrl: string
  analysisType: string
  confidence: number
}

interface AIProcessingDashboardProps {
  videoId: string
  videoTitle: string
  videoSize: number
  processingStages: ProcessingStage[]
  aiSystems: AISystem[]
  previewFrames: PreviewFrame[]
  overallProgress: number
  estimatedCompletion: Date
  onPauseProcessing?: () => void
  onCancelProcessing?: () => void
  className?: string
}

const defaultStages: ProcessingStage[] = [
  {
    id: 'upload',
    name: 'Upload',
    description: 'File upload and validation',
    status: 'completed',
    progress: 100,
    duration: 15,
    estimatedDuration: 15,
    icon: CheckCircle
  },
  {
    id: 'analysis',
    name: 'Video Analysis',
    description: 'Basic video properties and scene detection',
    status: 'processing',
    progress: 75,
    duration: 45,
    estimatedDuration: 60,
    icon: Eye
  },
  {
    id: 'audio',
    name: 'Audio Processing',
    description: 'Speech recognition and audio analysis',
    status: 'processing',
    progress: 30,
    duration: 20,
    estimatedDuration: 40,
    icon: Mic
  },
  {
    id: 'ai_detection',
    name: 'AI Clip Detection',
    description: 'Identifying viral moments and key scenes',
    status: 'pending',
    progress: 0,
    duration: 0,
    estimatedDuration: 90,
    icon: Brain
  },
  {
    id: 'viral_analysis',
    name: 'Viral Score Analysis',
    description: 'Predicting engagement and viral potential',
    status: 'pending',
    progress: 0,
    duration: 0,
    estimatedDuration: 30,
    icon: TrendingUp
  }
]

// Complete 52 AI systems for world-class video processing
const defaultAISystems: AISystem[] = [
  // Vision Systems (15 systems)
  { id: 'face_detection', name: 'Face Detection Engine', status: 'processing', progress: 85, currentTask: 'Analyzing expressions', icon: Eye, category: 'vision' },
  { id: 'scene_detection', name: 'Scene Detection AI', status: 'processing', progress: 90, currentTask: 'Detecting transitions', icon: Camera, category: 'vision' },
  { id: 'object_recognition', name: 'Object Recognition', status: 'processing', progress: 70, currentTask: 'Identifying objects', icon: Target, category: 'vision' },
  { id: 'motion_analysis', name: 'Motion Analysis Engine', status: 'idle', progress: 0, icon: Activity, category: 'vision' },
  { id: 'color_analysis', name: 'Color Analysis System', status: 'processing', progress: 55, currentTask: 'Analyzing color palette', icon: Palette, category: 'vision' },
  { id: 'facial_emotion', name: 'Facial Emotion Detector', status: 'idle', progress: 0, icon: Sparkles, category: 'vision' },
  { id: 'text_recognition', name: 'Text Recognition OCR', status: 'processing', progress: 40, currentTask: 'Reading text overlays', icon: FileVideo, category: 'vision' },
  { id: 'frame_quality', name: 'Frame Quality Assessor', status: 'processing', progress: 65, currentTask: 'Quality analysis', icon: Zap, category: 'vision' },
  { id: 'visual_effects', name: 'Visual Effects Detector', status: 'idle', progress: 0, icon: Sparkles, category: 'vision' },
  { id: 'lighting_analysis', name: 'Lighting Analysis AI', status: 'idle', progress: 0, icon: Eye, category: 'vision' },
  { id: 'composition_analyzer', name: 'Composition Analyzer', status: 'idle', progress: 0, icon: Camera, category: 'vision' },
  { id: 'blur_detection', name: 'Blur Detection System', status: 'idle', progress: 0, icon: Target, category: 'vision' },
  { id: 'depth_estimation', name: 'Depth Estimation AI', status: 'idle', progress: 0, icon: Activity, category: 'vision' },
  { id: 'object_tracking', name: 'Object Tracking Engine', status: 'idle', progress: 0, icon: Target, category: 'vision' },
  { id: 'visual_similarity', name: 'Visual Similarity Detector', status: 'idle', progress: 0, icon: Eye, category: 'vision' },

  // Audio Systems (15 systems)
  { id: 'speech_analysis', name: 'Speech Analysis Engine', status: 'processing', progress: 60, currentTask: 'Transcribing audio', icon: Mic, category: 'audio' },
  { id: 'music_detection', name: 'Music Detection AI', status: 'processing', progress: 75, currentTask: 'Identifying music', icon: Music, category: 'audio' },
  { id: 'audio_quality', name: 'Audio Quality Assessor', status: 'idle', progress: 0, icon: Headphones, category: 'audio' },
  { id: 'voice_emotion', name: 'Voice Emotion Analyzer', status: 'idle', progress: 0, icon: Brain, category: 'audio' },
  { id: 'sound_effects', name: 'Sound Effects Detector', status: 'idle', progress: 0, icon: Zap, category: 'audio' },
  { id: 'audio_transcription', name: 'Audio Transcription AI', status: 'processing', progress: 80, currentTask: 'Generating subtitles', icon: FileVideo, category: 'audio' },
  { id: 'music_sync', name: 'Music Synchronization', status: 'error', progress: 0, currentTask: 'Connection timeout', icon: Music, category: 'audio' },
  { id: 'audio_enhancement', name: 'Audio Enhancement AI', status: 'idle', progress: 0, icon: Sparkles, category: 'audio' },
  { id: 'speaker_identification', name: 'Speaker ID System', status: 'idle', progress: 0, icon: Mic, category: 'audio' },
  { id: 'tempo_detection', name: 'Tempo Detection Engine', status: 'idle', progress: 0, icon: Activity, category: 'audio' },
  { id: 'audio_fingerprint', name: 'Audio Fingerprinting', status: 'idle', progress: 0, icon: Target, category: 'audio' },
  { id: 'noise_reduction', name: 'Noise Reduction AI', status: 'idle', progress: 0, icon: Headphones, category: 'audio' },
  { id: 'audio_separation', name: 'Audio Source Separator', status: 'idle', progress: 0, icon: Music, category: 'audio' },
  { id: 'loudness_analysis', name: 'Loudness Analyzer', status: 'idle', progress: 0, icon: Zap, category: 'audio' },
  { id: 'audio_classification', name: 'Audio Classification AI', status: 'idle', progress: 0, icon: Brain, category: 'audio' },

  // Analysis Systems (12 systems)
  { id: 'content_moderation', name: 'Content Moderation AI', status: 'processing', progress: 95, currentTask: 'Safety check complete', icon: CheckCircle, category: 'analysis' },
  { id: 'sentiment_analysis', name: 'Sentiment Analysis Engine', status: 'idle', progress: 0, icon: Brain, category: 'analysis' },
  { id: 'engagement_predictor', name: 'Engagement Predictor', status: 'idle', progress: 0, icon: TrendingUp, category: 'analysis' },
  { id: 'quality_assessment', name: 'Quality Assessment AI', status: 'processing', progress: 45, currentTask: 'Analyzing video quality', icon: Zap, category: 'analysis' },
  { id: 'brand_safety', name: 'Brand Safety Scanner', status: 'processing', progress: 100, currentTask: 'Scan complete', icon: CheckCircle, category: 'analysis' },
  { id: 'copyright_detection', name: 'Copyright Detector', status: 'idle', progress: 0, icon: AlertTriangle, category: 'analysis' },
  { id: 'trend_analysis', name: 'Trend Analysis Engine', status: 'idle', progress: 0, icon: TrendingUp, category: 'analysis' },
  { id: 'audience_analysis', name: 'Audience Analyzer', status: 'idle', progress: 0, icon: Target, category: 'analysis' },
  { id: 'content_classification', name: 'Content Classifier', status: 'processing', progress: 60, currentTask: 'Categorizing content', icon: Database, category: 'analysis' },
  { id: 'language_detection', name: 'Language Detection AI', status: 'idle', progress: 0, icon: Brain, category: 'analysis' },
  { id: 'cultural_analysis', name: 'Cultural Context Analyzer', status: 'idle', progress: 0, icon: Eye, category: 'analysis' },
  { id: 'accessibility_check', name: 'Accessibility Checker', status: 'idle', progress: 0, icon: CheckCircle, category: 'analysis' },

  // Prediction Systems (10 systems)
  { id: 'viral_predictor', name: 'Viral Potential Predictor', status: 'idle', progress: 0, icon: TrendingUp, category: 'prediction' },
  { id: 'performance_predictor', name: 'Performance Predictor', status: 'idle', progress: 0, icon: Activity, category: 'prediction' },
  { id: 'platform_optimizer', name: 'Platform Optimizer AI', status: 'idle', progress: 0, icon: Target, category: 'prediction' },
  { id: 'timing_predictor', name: 'Optimal Timing Predictor', status: 'idle', progress: 0, icon: Clock, category: 'prediction' },
  { id: 'thumbnail_scorer', name: 'Thumbnail Score Predictor', status: 'idle', progress: 0, icon: Camera, category: 'prediction' },
  { id: 'retention_predictor', name: 'Retention Predictor', status: 'idle', progress: 0, icon: TrendingUp, category: 'prediction' },
  { id: 'conversion_predictor', name: 'Conversion Rate Predictor', status: 'idle', progress: 0, icon: Target, category: 'prediction' },
  { id: 'reach_estimator', name: 'Reach Estimator AI', status: 'idle', progress: 0, icon: Activity, category: 'prediction' },
  { id: 'engagement_forecaster', name: 'Engagement Forecaster', status: 'idle', progress: 0, icon: TrendingUp, category: 'prediction' },
  { id: 'monetization_predictor', name: 'Monetization Predictor', status: 'idle', progress: 0, icon: Database, category: 'prediction' }
]

export function AIProcessingDashboard({
  videoId,
  videoTitle = 'vacation_video.mp4',
  videoSize = 2.4 * 1024 * 1024 * 1024,
  processingStages = defaultStages,
  aiSystems = defaultAISystems,
  previewFrames = [],
  overallProgress = 65,
  estimatedCompletion = new Date(Date.now() + 3 * 60 * 1000),
  onPauseProcessing,
  onCancelProcessing,
  className
}: AIProcessingDashboardProps) {
  const [currentTime, setCurrentTime] = useState(new Date())
  const [selectedSystem, setSelectedSystem] = useState<string | null>(null)
  const [wsConnection, setWsConnection] = useState<WebSocket | null>(null)
  const [orchestrationMetrics, setOrchestrationMetrics] = useState({
    totalSystems: 52,
    activeSystems: aiSystems.filter(s => s.status === 'processing').length,
    completedSystems: aiSystems.filter(s => s.status === 'idle').length,
    errorSystems: aiSystems.filter(s => s.status === 'error').length,
    averageAccuracy: 0.943,
    throughput: 1247, // jobs per hour
    efficiency: 94.2
  })

  useEffect(() => {
    const timer = setInterval(() => setCurrentTime(new Date()), 1000)
    return () => clearInterval(timer)
  }, [])

  // WebSocket connection for real-time AI orchestration updates
  useEffect(() => {
    const ws = new WebSocket('ws://localhost:8002/ai-orchestration')
    setWsConnection(ws)

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      
      if (data.type === 'orchestration_metrics') {
        setOrchestrationMetrics(prev => ({ ...prev, ...data.metrics }))
      } else if (data.type === 'system_status_update') {
        // Update individual AI system status
        // This would trigger re-render with new system states
      }
    }

    return () => {
      ws.close()
    }
  }, [])

  const pauseSystem = useCallback(async (systemId: string) => {
    try {
      await fetch(`/api/ai/systems/${systemId}/pause`, { method: 'POST' })
      // Update local state optimistically
    } catch (error) {
      console.error('Failed to pause system:', error)
    }
  }, [])

  const resumeSystem = useCallback(async (systemId: string) => {
    try {
      await fetch(`/api/ai/systems/${systemId}/resume`, { method: 'POST' })
      // Update local state optimistically
    } catch (error) {
      console.error('Failed to resume system:', error)
    }
  }, [])

  const getSystemsByCategory = (category: string) => {
    return aiSystems.filter(system => system.category === category)
  }

  const formatFileSize = (bytes: number) => {
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    if (bytes === 0) return '0 Bytes'
    const i = Math.floor(Math.log(bytes) / Math.log(1024))
    return Math.round(bytes / Math.pow(1024, i) * 100) / 100 + ' ' + sizes[i]
  }

  const formatTimeRemaining = (date: Date) => {
    const diff = Math.max(0, date.getTime() - currentTime.getTime())
    const minutes = Math.floor(diff / 60000)
    const seconds = Math.floor((diff % 60000) / 1000)
    return `${minutes}:${seconds.toString().padStart(2, '0')}`
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed': return <CheckCircle className="h-4 w-4 text-green-400" />
      case 'processing': return <div className="h-4 w-4 rounded-full bg-blue-400 animate-pulse" />
      case 'error': return <AlertTriangle className="h-4 w-4 text-red-400" />
      default: return <Clock className="h-4 w-4 text-slate-400" />
    }
  }

  const getSystemStatusColor = (status: string) => {
    switch (status) {
      case 'processing': return 'text-blue-400 bg-blue-400/10'
      case 'idle': return 'text-green-400 bg-green-400/10'
      case 'error': return 'text-red-400 bg-red-400/10'
      case 'offline': return 'text-slate-400 bg-slate-400/10'
      default: return 'text-slate-400 bg-slate-400/10'
    }
  }

  const currentStage = processingStages.find(stage => stage.status === 'processing')
  const completedStages = processingStages.filter(stage => stage.status === 'completed').length
  const totalStages = processingStages.length

  return (
    <div className={cn('space-y-6', className)}>
      {/* Enhanced System Overview */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        <Card className="bg-slate-800/60 backdrop-blur-sm border-slate-700">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-blue-500/20 rounded-lg">
                <Brain className="h-5 w-5 text-blue-400" />
              </div>
              <div>
                <p className="text-sm text-slate-400">Total AI Systems</p>
                <p className="text-2xl font-bold text-white">{orchestrationMetrics.totalSystems}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-slate-800/60 backdrop-blur-sm border-slate-700">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-green-500/20 rounded-lg">
                <Zap className="h-5 w-5 text-green-400" />
              </div>
              <div>
                <p className="text-sm text-slate-400">Active Systems</p>
                <p className="text-2xl font-bold text-white">{orchestrationMetrics.activeSystems}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-slate-800/60 backdrop-blur-sm border-slate-700">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-purple-500/20 rounded-lg">
                <Target className="h-5 w-5 text-purple-400" />
              </div>
              <div>
                <p className="text-sm text-slate-400">Accuracy</p>
                <p className="text-2xl font-bold text-white">
                  {(orchestrationMetrics.averageAccuracy * 100).toFixed(1)}%
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-slate-800/60 backdrop-blur-sm border-slate-700">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-orange-500/20 rounded-lg">
                <Activity className="h-5 w-5 text-orange-400" />
              </div>
              <div>
                <p className="text-sm text-slate-400">Throughput</p>
                <p className="text-2xl font-bold text-white">{orchestrationMetrics.throughput}/hr</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="bg-slate-800/60 backdrop-blur-sm border-slate-700">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-red-500/20 rounded-lg">
                <TrendingUp className="h-5 w-5 text-red-400" />
              </div>
              <div>
                <p className="text-sm text-slate-400">Efficiency</p>
                <p className="text-2xl font-bold text-white">{orchestrationMetrics.efficiency}%</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Main Progress Header */}
      <Card className="bg-slate-800/60 backdrop-blur-sm border border-slate-700">
        <CardContent className="p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-xl font-semibold text-white mb-1">
                AI Processing: {videoTitle}
              </h2>
              <p className="text-slate-400">
                Size: {formatFileSize(videoSize)} | {orchestrationMetrics.activeSystems} AI systems active
              </p>
            </div>
            <div className="text-right">
              <div className="text-2xl font-bold text-white">{overallProgress}%</div>
              <div className="text-sm text-slate-400">
                ETA: {formatTimeRemaining(estimatedCompletion)}
              </div>
            </div>
          </div>
          
          <Progress 
            value={overallProgress} 
            className="h-3 mb-4 [&>div]:bg-gradient-to-r [&>div]:from-blue-500 [&>div]:to-purple-500"
          />
          
          <div className="flex gap-3">
            <Button 
              variant="outline" 
              size="sm"
              onClick={onPauseProcessing}
              className="border-slate-600 text-slate-300 hover:bg-slate-700"
            >
              <Pause className="h-4 w-4 mr-2" />
              Pause Processing
            </Button>
            <Button 
              variant="outline" 
              size="sm"
              onClick={onCancelProcessing}
              className="border-red-600 text-red-400 hover:bg-red-900/20"
            >
              <AlertTriangle className="h-4 w-4 mr-2" />
              Cancel
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Enhanced AI Systems Dashboard */}
      <Tabs defaultValue="systems" className="w-full">
        <TabsList className="grid w-full grid-cols-4 bg-slate-800/60 backdrop-blur-sm">
          <TabsTrigger value="systems" className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-blue-500 data-[state=active]:to-purple-500">
            <Brain className="h-4 w-4 mr-2" />
            AI Systems
          </TabsTrigger>
          <TabsTrigger value="pipeline" className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-green-500 data-[state=active]:to-teal-500">
            <Activity className="h-4 w-4 mr-2" />
            Pipeline
          </TabsTrigger>
          <TabsTrigger value="analytics" className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-purple-500 data-[state=active]:to-pink-500">
            <TrendingUp className="h-4 w-4 mr-2" />
            Analytics
          </TabsTrigger>
          <TabsTrigger value="resources" className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-orange-500 data-[state=active]:to-red-500">
            <Cpu className="h-4 w-4 mr-2" />
            Resources
          </TabsTrigger>
        </TabsList>

        {/* AI Systems Overview by Category */}
        <TabsContent value="systems">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {['vision', 'audio', 'analysis', 'prediction'].map(category => (
              <Card key={category} className="bg-slate-800/60 backdrop-blur-sm border-slate-700">
                <CardHeader>
                  <CardTitle className="text-white capitalize flex items-center gap-2">
                    {category === 'vision' && <Eye className="h-5 w-5 text-blue-400" />}
                    {category === 'audio' && <Headphones className="h-5 w-5 text-green-400" />}
                    {category === 'analysis' && <Brain className="h-5 w-5 text-purple-400" />}
                    {category === 'prediction' && <Target className="h-5 w-5 text-orange-400" />}
                    {category} Systems ({getSystemsByCategory(category).length})
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {getSystemsByCategory(category).slice(0, 8).map(system => {
                    const Icon = system.icon
                    return (
                      <div key={system.id} className="flex items-center justify-between p-3 bg-slate-700/30 rounded-lg hover:bg-slate-700/50 transition-colors">
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2 mb-1">
                            <Icon className="h-4 w-4 text-slate-400" />
                            <h4 className="text-sm font-medium text-white truncate">{system.name}</h4>
                            <Badge
                              variant="outline"
                              className={cn(
                                "text-xs ml-auto",
                                system.status === 'processing' && "border-green-400 text-green-300",
                                system.status === 'idle' && "border-slate-400 text-slate-300",
                                system.status === 'error' && "border-red-400 text-red-300"
                              )}
                            >
                              {system.status}
                            </Badge>
                          </div>
                          
                          {system.status === 'processing' && (
                            <div className="space-y-1">
                              <Progress 
                                value={system.progress} 
                                className="h-1 [&>div]:bg-gradient-to-r [&>div]:from-green-500 [&>div]:to-teal-500"
                              />
                              <p className="text-xs text-slate-400">{system.currentTask}</p>
                            </div>
                          )}
                        </div>
                        
                        <div className="flex gap-1 ml-2">
                          {system.status === 'processing' ? (
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() => pauseSystem(system.id)}
                              className="h-8 w-8 p-0 text-slate-400 hover:text-orange-400"
                            >
                              <Pause className="h-3 w-3" />
                            </Button>
                          ) : (
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() => resumeSystem(system.id)}
                              className="h-8 w-8 p-0 text-slate-400 hover:text-green-400"
                            >
                              <Play className="h-3 w-3" />
                            </Button>
                          )}
                          <Button
                            size="sm"
                            variant="ghost"
                            className="h-8 w-8 p-0 text-slate-400 hover:text-blue-400"
                          >
                            <Settings className="h-3 w-3" />
                          </Button>
                        </div>
                      </div>
                    )
                  })}
                  {getSystemsByCategory(category).length > 8 && (
                    <div className="text-center">
                      <Button variant="ghost" size="sm" className="text-slate-400 hover:text-white">
                        View all {getSystemsByCategory(category).length} systems
                      </Button>
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </TabsContent>

        {/* Processing Pipeline Tab */}
        <TabsContent value="pipeline">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Processing Pipeline */}
            <Card className="lg:col-span-2 bg-slate-800/60 backdrop-blur-sm border border-slate-700">
          <CardHeader>
            <CardTitle className="text-white">Processing Pipeline</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {processingStages.map((stage, index) => {
              const Icon = stage.icon
              const isActive = stage.status === 'processing'
              const isCompleted = stage.status === 'completed'
              const hasError = stage.status === 'error'
              
              return (
                <div 
                  key={stage.id}
                  className={cn(
                    'flex items-center gap-4 p-4 rounded-lg border transition-all duration-300',
                    isActive && 'border-blue-400 bg-blue-400/5 shadow-lg shadow-blue-400/10',
                    isCompleted && 'border-green-400/50 bg-green-400/5',
                    hasError && 'border-red-400/50 bg-red-400/5',
                    !isActive && !isCompleted && !hasError && 'border-slate-600 bg-slate-700/30'
                  )}
                >
                  <div className={cn(
                    'flex items-center justify-center w-12 h-12 rounded-full',
                    isActive && 'bg-blue-400/20 text-blue-400',
                    isCompleted && 'bg-green-400/20 text-green-400',
                    hasError && 'bg-red-400/20 text-red-400',
                    !isActive && !isCompleted && !hasError && 'bg-slate-600/50 text-slate-400'
                  )}>
                    <Icon className="h-6 w-6" />
                  </div>
                  
                  <div className="flex-1">
                    <div className="flex items-center justify-between mb-1">
                      <h3 className="font-medium text-white">{stage.name}</h3>
                      <div className="flex items-center gap-2">
                        {getStatusIcon(stage.status)}
                        {stage.status === 'processing' && (
                          <span className="text-sm text-slate-300">{stage.progress}%</span>
                        )}
                      </div>
                    </div>
                    <p className="text-sm text-slate-400 mb-2">{stage.description}</p>
                    {stage.status === 'processing' && (
                      <Progress 
                        value={stage.progress} 
                        className="h-1 [&>div]:bg-gradient-to-r [&>div]:from-blue-500 [&>div]:to-purple-500"
                      />
                    )}
                    {stage.status === 'completed' && (
                      <div className="text-xs text-green-400">
                        Completed in {stage.duration}s
                      </div>
                    )}
                  </div>
                </div>
              )
            })}
          </CardContent>
        </Card>

        {/* Preview Frames */}
        <Card className="bg-slate-800/60 backdrop-blur-sm border border-slate-700">
          <CardHeader>
            <CardTitle className="text-white">Preview Frames</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 gap-3">
              {Array.from({ length: 6 }, (_, i) => (
                <div 
                  key={i}
                  className="aspect-video bg-slate-700 rounded-lg flex items-center justify-center relative overflow-hidden"
                >
                  <div className="absolute inset-0 bg-gradient-to-br from-blue-500/20 to-purple-500/20 animate-pulse" />
                  <div className="text-xs text-slate-400 text-center">
                    Frame {i + 1}
                    <br />
                    {(i * 0.5).toFixed(1)}s
                  </div>
                </div>
              ))}
            </div>
            <p className="text-xs text-slate-400 mt-3 text-center">
              Auto-updating as analysis completes
            </p>
          </CardContent>
        </Card>
      </div>

      {/* AI Systems Status */}
      <Card className="bg-slate-800/60 backdrop-blur-sm border border-slate-700">
        <CardHeader>
          <CardTitle className="text-white flex items-center justify-between">
            AI Systems Status
            <Badge variant="outline" className="border-blue-400 text-blue-300">
              {aiSystems.filter(s => s.status === 'processing').length} active
            </Badge>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
            {aiSystems.map((system) => {
              const Icon = system.icon
              const statusColor = getSystemStatusColor(system.status)
              
              return (
                <div 
                  key={system.id}
                  className={cn(
                    'p-4 rounded-lg border transition-all duration-300',
                    system.status === 'processing' && 'border-blue-400/50 bg-blue-400/5',
                    system.status === 'idle' && 'border-slate-600 bg-slate-700/30',
                    system.status === 'error' && 'border-red-400/50 bg-red-400/5',
                    system.status === 'offline' && 'border-slate-600 bg-slate-800/50'
                  )}
                >
                  <div className="flex items-center gap-3 mb-3">
                    <div className={cn('p-2 rounded-lg', statusColor)}>
                      <Icon className="h-4 w-4" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <h3 className="text-sm font-medium text-white truncate">
                        {system.name}
                      </h3>
                      <p className="text-xs text-slate-400 capitalize">
                        {system.status}
                      </p>
                    </div>
                  </div>
                  
                  {system.status === 'processing' && (
                    <>
                      <Progress 
                        value={system.progress} 
                        className="h-1 mb-2 [&>div]:bg-gradient-to-r [&>div]:from-blue-500 [&>div]:to-purple-500"
                      />
                      <p className="text-xs text-slate-400">
                        {system.currentTask}
                      </p>
                    </>
                  )}
                  
                  {system.status === 'error' && (
                    <p className="text-xs text-red-400">
                      {system.currentTask}
                    </p>
                  )}
                </div>
              )
            })}
          </div>
        </CardContent>
      </Card>

            {/* Preview Frames */}
            <Card className="bg-slate-800/60 backdrop-blur-sm border border-slate-700">
              <CardHeader>
                <CardTitle className="text-white">AI Analysis Preview</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 gap-3">
                  {Array.from({ length: 6 }, (_, i) => (
                    <div 
                      key={i}
                      className="aspect-video bg-slate-700 rounded-lg flex items-center justify-center relative overflow-hidden"
                    >
                      <div className="absolute inset-0 bg-gradient-to-br from-blue-500/20 to-purple-500/20 animate-pulse" />
                      <div className="text-xs text-slate-400 text-center">
                        Frame {i + 1}
                        <br />
                        {(i * 0.5).toFixed(1)}s
                      </div>
                    </div>
                  ))}
                </div>
                <p className="text-xs text-slate-400 mt-3 text-center">
                  Auto-updating as AI analysis completes
                </p>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* Analytics Tab */}
        <TabsContent value="analytics">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card className="bg-slate-800/60 backdrop-blur-sm border-slate-700">
              <CardHeader>
                <CardTitle className="text-white">AI Performance Metrics</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-slate-400">Overall Efficiency</span>
                    <span className="text-sm font-medium text-white">{orchestrationMetrics.efficiency}%</span>
                  </div>
                  <Progress value={orchestrationMetrics.efficiency} className="h-2 [&>div]:bg-gradient-to-r [&>div]:from-blue-500 [&>div]:to-purple-500" />
                  
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-slate-400">System Accuracy</span>
                    <span className="text-sm font-medium text-white">{(orchestrationMetrics.averageAccuracy * 100).toFixed(1)}%</span>
                  </div>
                  <Progress value={orchestrationMetrics.averageAccuracy * 100} className="h-2 [&>div]:bg-gradient-to-r [&>div]:from-green-500 [&>div]:to-teal-500" />
                  
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-slate-400">Error Rate</span>
                    <span className="text-sm font-medium text-white">0.8%</span>
                  </div>
                  <Progress value={0.8} className="h-2 [&>div]:bg-gradient-to-r [&>div]:from-red-600 [&>div]:to-red-400" />
                </div>
              </CardContent>
            </Card>

            <Card className="bg-slate-800/60 backdrop-blur-sm border-slate-700">
              <CardHeader>
                <CardTitle className="text-white">Daily Statistics</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-slate-400">Videos Processed</span>
                    <span className="text-sm font-medium text-white">1,247</span>
                  </div>
                  
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-slate-400">Clips Generated</span>
                    <span className="text-sm font-medium text-white">8,529</span>
                  </div>
                  
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-slate-400">AI Analysis Hours</span>
                    <span className="text-sm font-medium text-white">52.3 hrs</span>
                  </div>

                  <div className="flex items-center justify-between">
                    <span className="text-sm text-slate-400">Storage Used</span>
                    <span className="text-sm font-medium text-white">2.8 TB</span>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* System Resources Tab */}
        <TabsContent value="resources">
          <Card className="bg-slate-800/60 backdrop-blur-sm border border-slate-700">
            <CardHeader>
              <CardTitle className="text-white">System Resources</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <Cpu className="h-4 w-4 text-slate-400" />
                      <span className="text-sm text-white">CPU Usage</span>
                    </div>
                    <span className="text-sm text-slate-300">80%</span>
                  </div>
                  <Progress 
                    value={80} 
                    className="h-2 [&>div]:bg-gradient-to-r [&>div]:from-blue-500 [&>div]:to-purple-500"
                  />
                </div>
                
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <Zap className="h-4 w-4 text-slate-400" />
                      <span className="text-sm text-white">GPU Usage</span>
                    </div>
                    <span className="text-sm text-slate-300">65%</span>
                  </div>
                  <Progress 
                    value={65} 
                    className="h-2 [&>div]:bg-gradient-to-r [&>div]:from-blue-500 [&>div]:to-purple-500"
                  />
                </div>
                
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <Database className="h-4 w-4 text-slate-400" />
                      <span className="text-sm text-white">Memory</span>
                    </div>
                    <span className="text-sm text-slate-300">12/32 GB</span>
                  </div>
                  <Progress 
                    value={37.5} 
                    className="h-2 [&>div]:bg-gradient-to-r [&>div]:from-blue-500 [&>div]:to-purple-500"
                  />
                </div>
              </div>
              
              <div className="flex items-center justify-between mt-4 pt-4 border-t border-slate-600">
                <span className="text-sm text-slate-400">
                  Queue: 3 jobs waiting | Storage: 450GB available
                </span>
                <Badge variant="outline" className="border-green-400 text-green-300">
                  {orchestrationMetrics.totalSystems} systems operational
                </Badge>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}