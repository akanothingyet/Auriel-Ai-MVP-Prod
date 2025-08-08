import React, { useState, useMemo, useCallback, useEffect } from 'react'
import { 
  Play, 
  Pause, 
  TrendingUp, 
  Filter, 
  Search, 
  CheckCircle2, 
  Circle,
  Star,
  Clock,
  Eye,
  Heart,
  Share,
  Download,
  Settings,
  Brain,
  Zap,
  Target,
  Music,
  Camera,
  Palette,
  Award,
  BarChart3,
  Sparkles
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { 
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Checkbox } from '@/components/ui/checkbox'
import { cn } from '@/lib/utils'

interface AIClip {
  id: string
  title: string
  thumbnailUrl: string
  duration: number // seconds
  startTime: number
  endTime: number
  viralScore: number // 0-100
  confidence: number // 0-100
  platforms: {
    name: string
    score: number
    optimized: boolean
    aspectRatio: string
    recommendedSettings?: {
      resolution: string
      bitrate: string
      fps: number
    }
  }[]
  emotions: string[]
  keyframes: string[]
  engagementPrediction: {
    views: number
    likes: number
    shares: number
    comments: number
    retentionRate: number
    clickThroughRate: number
  }
  tags: string[]
  aiInsights: string[]
  aiAnalysis: {
    visualComplexity: number
    audioQuality: number
    pacing: number
    hookStrength: number
    contentDensity: number
    brandSafety: number
  }
  viralFactors: {
    factor: string
    score: number
    icon: string
    description: string
  }[]
  processingStatus: 'analyzing' | 'completed' | 'optimizing'
  generatedBy: string[] // Which AI systems generated this clip
}

interface ClipSelectionProps {
  videoTitle: string
  clips: AIClip[]
  selectedClips: string[]
  onClipSelect: (clipId: string) => void
  onClipDeselect: (clipId: string) => void
  onSelectAll: () => void
  onDeselectAll: () => void
  onContinue: () => void
  className?: string
}

const platformIcons: { [key: string]: string } = {
  'TikTok': '🎵',
  'YouTube Shorts': '📹',
  'Instagram Reels': '📸',
  'Facebook': '📘',
  'Twitter': '🐦',
  'LinkedIn': '💼'
}

const defaultClips: AIClip[] = [
  {
    id: '1',
    title: 'Sunset Beach Walk',
    thumbnailUrl: '/api/placeholder/300/200',
    duration: 15,
    startTime: 45,
    endTime: 60,
    viralScore: 95,
    confidence: 92,
    platforms: [
      { 
        name: 'TikTok', 
        score: 95, 
        optimized: true, 
        aspectRatio: '9:16',
        recommendedSettings: { resolution: '1080x1920', bitrate: '4M', fps: 30 }
      },
      { 
        name: 'Instagram Reels', 
        score: 89, 
        optimized: true, 
        aspectRatio: '9:16',
        recommendedSettings: { resolution: '1080x1920', bitrate: '3.5M', fps: 30 }
      },
      { 
        name: 'YouTube Shorts', 
        score: 87, 
        optimized: false, 
        aspectRatio: '9:16',
        recommendedSettings: { resolution: '1080x1920', bitrate: '6M', fps: 30 }
      }
    ],
    emotions: ['joy', 'peaceful', 'romantic'],
    keyframes: ['/api/placeholder/100/60', '/api/placeholder/100/60'],
    engagementPrediction: { 
      views: 125000, 
      likes: 8900, 
      shares: 1200, 
      comments: 450,
      retentionRate: 0.89,
      clickThroughRate: 0.034
    },
    tags: ['sunset', 'beach', 'golden hour', 'nature'],
    aiInsights: ['Perfect golden hour lighting', 'Strong emotional appeal', 'High retention potential'],
    aiAnalysis: {
      visualComplexity: 0.78,
      audioQuality: 0.85,
      pacing: 0.92,
      hookStrength: 0.96,
      contentDensity: 0.73,
      brandSafety: 0.98
    },
    viralFactors: [
      { factor: 'Golden Hour', score: 95, icon: '🌅', description: 'Perfect lighting conditions' },
      { factor: 'Emotional Appeal', score: 89, icon: '❤️', description: 'Strong emotional resonance' },
      { factor: 'Visual Quality', score: 92, icon: '📸', description: 'High production value' },
      { factor: 'Trending Topic', score: 87, icon: '🔥', description: 'Beach content is trending' }
    ],
    processingStatus: 'completed',
    generatedBy: ['Scene Detection AI', 'Viral Potential Predictor', 'Color Analysis System']
  },
  {
    id: '2',
    title: 'Beach Fun Activities',
    thumbnailUrl: '/api/placeholder/300/200',
    duration: 30,
    startTime: 120,
    endTime: 150,
    viralScore: 89,
    confidence: 85,
    platforms: [
      { name: 'TikTok', score: 91, optimized: true, aspectRatio: '9:16' },
      { name: 'Instagram Reels', score: 88, optimized: true, aspectRatio: '9:16' },
      { name: 'YouTube Shorts', score: 85, optimized: false, aspectRatio: '9:16' }
    ],
    emotions: ['excitement', 'joy', 'playful'],
    keyframes: ['/api/placeholder/100/60', '/api/placeholder/100/60'],
    engagementPrediction: { views: 89000, likes: 6200, shares: 890, comments: 320 },
    tags: ['beach', 'fun', 'friends', 'activities'],
    aiInsights: ['High engagement content', 'Good pacing', 'Multiple focal points']
  },
  {
    id: '3',
    title: 'Dog Playing in Waves',
    thumbnailUrl: '/api/placeholder/300/200',
    duration: 45,
    startTime: 200,
    endTime: 245,
    viralScore: 87,
    confidence: 90,
    platforms: [
      { name: 'TikTok', score: 89, optimized: true, aspectRatio: '9:16' },
      { name: 'Instagram Reels', score: 85, optimized: true, aspectRatio: '9:16' },
      { name: 'Facebook', score: 82, optimized: false, aspectRatio: '16:9' }
    ],
    emotions: ['joy', 'playful', 'cute'],
    keyframes: ['/api/placeholder/100/60', '/api/placeholder/100/60'],
    engagementPrediction: { views: 156000, likes: 12000, shares: 2100, comments: 890 },
    tags: ['dog', 'pets', 'beach', 'waves', 'cute'],
    aiInsights: ['Animal content performs well', 'Cute factor high', 'Shareable moment']
  }
]

export function ClipSelectionInterface({
  videoTitle = 'vacation_video.mp4',
  clips = defaultClips,
  selectedClips = [],
  onClipSelect,
  onClipDeselect,
  onSelectAll,
  onDeselectAll,
  onContinue,
  className
}: ClipSelectionProps) {
  const [searchQuery, setSearchQuery] = useState('')
  const [platformFilter, setPlatformFilter] = useState('all')
  const [confidenceFilter, setConfidenceFilter] = useState('all')
  const [sortBy, setSortBy] = useState('viral_score')
  const [playingClip, setPlayingClip] = useState<string | null>(null)
  const [selectedClipDetails, setSelectedClipDetails] = useState<string | null>(null)
  const [wsConnection, setWsConnection] = useState<WebSocket | null>(null)

  // WebSocket connection for real-time clip updates
  useEffect(() => {
    const ws = new WebSocket('ws://localhost:3004/clip-analysis')
    setWsConnection(ws)

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      if (data.type === 'clip_update') {
        // Update clip data with new AI analysis results
      }
    }

    return () => {
      ws.close()
    }
  }, [])

  const filteredAndSortedClips = useMemo(() => {
    let filtered = clips.filter(clip => {
      // Search filter
      if (searchQuery && !clip.title.toLowerCase().includes(searchQuery.toLowerCase()) &&
          !clip.tags.some(tag => tag.toLowerCase().includes(searchQuery.toLowerCase()))) {
        return false
      }

      // Platform filter
      if (platformFilter !== 'all' && !clip.platforms.some(p => p.name === platformFilter)) {
        return false
      }

      // Confidence filter
      if (confidenceFilter === 'high' && clip.confidence < 80) return false
      if (confidenceFilter === 'medium' && (clip.confidence < 60 || clip.confidence >= 80)) return false
      if (confidenceFilter === 'low' && clip.confidence >= 60) return false

      return true
    })

    // Sort clips
    filtered.sort((a, b) => {
      switch (sortBy) {
        case 'viral_score':
          return b.viralScore - a.viralScore
        case 'confidence':
          return b.confidence - a.confidence
        case 'duration':
          return a.duration - b.duration
        case 'start_time':
          return a.startTime - b.startTime
        default:
          return 0
      }
    })

    return filtered
  }, [clips, searchQuery, platformFilter, confidenceFilter, sortBy])

  const handleClipToggle = useCallback((clipId: string) => {
    if (selectedClips.includes(clipId)) {
      onClipDeselect?.(clipId)
    } else {
      onClipSelect?.(clipId)
    }
  }, [selectedClips, onClipSelect, onClipDeselect])

  const formatDuration = (seconds: number) => {
    const mins = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${mins}:${secs.toString().padStart(2, '0')}`
  }

  const formatNumber = (num: number) => {
    if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`
    if (num >= 1000) return `${(num / 1000).toFixed(1)}K`
    return num.toString()
  }

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 80) return 'text-green-400 bg-green-400/10'
    if (confidence >= 60) return 'text-yellow-400 bg-yellow-400/10'
    return 'text-red-400 bg-red-400/10'
  }

  return (
    <div className={cn('space-y-6', className)}>
      {/* Header */}
      <Card className="bg-slate-800/60 backdrop-blur-sm border border-slate-700">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-white">
                AI Clip Recommendations
              </CardTitle>
              <p className="text-slate-400 mt-1">
                Found {clips.length} potential viral clips from {videoTitle}
              </p>
            </div>
            <Badge variant="outline" className="border-green-400 text-green-300">
              Confidence: High
            </Badge>
          </div>
        </CardHeader>
      </Card>

      {/* Filters and Controls */}
      <Card className="bg-slate-800/60 backdrop-blur-sm border border-slate-700">
        <CardContent className="p-4">
          <div className="flex flex-col lg:flex-row gap-4 items-start lg:items-center justify-between">
            <div className="flex flex-col sm:flex-row gap-3 flex-1">
              <div className="relative flex-1 max-w-xs">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-slate-400" />
                <Input
                  placeholder="Search clips..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-10 bg-slate-700 border-slate-600 text-white placeholder-slate-400"
                />
              </div>
              
              <Select value={platformFilter} onValueChange={setPlatformFilter}>
                <SelectTrigger className="w-40 bg-slate-700 border-slate-600 text-white">
                  <SelectValue placeholder="All Platforms" />
                </SelectTrigger>
                <SelectContent className="bg-slate-800 border-slate-700">
                  <SelectItem value="all">All Platforms</SelectItem>
                  <SelectItem value="TikTok">TikTok</SelectItem>
                  <SelectItem value="Instagram Reels">Instagram</SelectItem>
                  <SelectItem value="YouTube Shorts">YouTube</SelectItem>
                  <SelectItem value="Facebook">Facebook</SelectItem>
                </SelectContent>
              </Select>

              <Select value={confidenceFilter} onValueChange={setConfidenceFilter}>
                <SelectTrigger className="w-40 bg-slate-700 border-slate-600 text-white">
                  <SelectValue placeholder="All Confidence" />
                </SelectTrigger>
                <SelectContent className="bg-slate-800 border-slate-700">
                  <SelectItem value="all">All Confidence</SelectItem>
                  <SelectItem value="high">High (80%+)</SelectItem>
                  <SelectItem value="medium">Medium (60-79%)</SelectItem>
                  <SelectItem value="low">Low (<60%)</SelectItem>
                </SelectContent>
              </Select>

              <Select value={sortBy} onValueChange={setSortBy}>
                <SelectTrigger className="w-40 bg-slate-700 border-slate-600 text-white">
                  <SelectValue placeholder="Sort by" />
                </SelectTrigger>
                <SelectContent className="bg-slate-800 border-slate-700">
                  <SelectItem value="viral_score">Viral Score</SelectItem>
                  <SelectItem value="confidence">Confidence</SelectItem>
                  <SelectItem value="duration">Duration</SelectItem>
                  <SelectItem value="start_time">Timeline</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="flex items-center gap-3">
              <span className="text-sm text-slate-400">
                Selected: {selectedClips.length} clips
              </span>
              {selectedClips.length > 0 ? (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={onDeselectAll}
                  className="border-slate-600 text-slate-300 hover:bg-slate-700"
                >
                  Deselect All
                </Button>
              ) : (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={onSelectAll}
                  className="border-slate-600 text-slate-300 hover:bg-slate-700"
                >
                  Select All
                </Button>
              )}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Clips Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
        {filteredAndSortedClips.map((clip) => {
          const isSelected = selectedClips.includes(clip.id)
          const isPlaying = playingClip === clip.id
          
          return (
            <Card 
              key={clip.id}
              className={cn(
                'bg-slate-800/60 backdrop-blur-sm border transition-all duration-300 cursor-pointer hover:scale-105',
                isSelected ? 'border-blue-400 shadow-lg shadow-blue-400/20' : 'border-slate-700 hover:border-slate-600'
              )}
              onClick={() => handleClipToggle(clip.id)}
            >
              <CardContent className="p-0">
                {/* Thumbnail */}
                <div className="relative aspect-video bg-slate-700 rounded-t-lg overflow-hidden">
                  <div className="absolute inset-0 bg-gradient-to-br from-blue-500/20 to-purple-500/20" />
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="text-6xl">🎬</div>
                  </div>
                  
                  {/* Play/Pause Button */}
                  <div className="absolute inset-0 flex items-center justify-center opacity-0 hover:opacity-100 transition-opacity bg-black/30">
                    <Button 
                      size="lg"
                      className="rounded-full bg-white/20 backdrop-blur-sm border-0 hover:bg-white/30"
                      onClick={(e) => {
                        e.stopPropagation()
                        setPlayingClip(isPlaying ? null : clip.id)
                      }}
                    >
                      {isPlaying ? <Pause className="h-6 w-6" /> : <Play className="h-6 w-6" />}
                    </Button>
                  </div>
                  
                  {/* Selection Indicator */}
                  <div className="absolute top-3 left-3">
                    {isSelected ? (
                      <CheckCircle2 className="h-6 w-6 text-blue-400 bg-white rounded-full" />
                    ) : (
                      <Circle className="h-6 w-6 text-white/70 hover:text-white" />
                    )}
                  </div>
                  
                  {/* Duration */}
                  <Badge className="absolute top-3 right-3 bg-black/60 text-white">
                    {formatDuration(clip.duration)}
                  </Badge>
                  
                  {/* Viral Score */}
                  <Badge className="absolute bottom-3 right-3 bg-gradient-to-r from-orange-500 to-red-500 text-white">
                    <TrendingUp className="h-3 w-3 mr-1" />
                    {clip.viralScore}%
                  </Badge>
                </div>

                {/* Content */}
                <div className="p-4 space-y-3">
                  <div>
                    <h3 className="font-semibold text-white mb-1">{clip.title}</h3>
                    <p className="text-xs text-slate-400">
                      {formatDuration(clip.startTime)} - {formatDuration(clip.endTime)}
                    </p>
                  </div>

                  {/* Confidence and Metrics */}
                  <div className="flex items-center justify-between">
                    <Badge className={cn('text-xs', getConfidenceColor(clip.confidence))}>
                      {clip.confidence}% confidence
                    </Badge>
                    <div className="flex items-center gap-1 text-xs text-slate-400">
                      <Eye className="h-3 w-3" />
                      {formatNumber(clip.engagementPrediction.views)}
                    </div>
                  </div>

                  {/* Platform Recommendations */}
                  <div className="flex flex-wrap gap-1">
                    {clip.platforms.slice(0, 3).map((platform) => (
                      <Badge 
                        key={platform.name}
                        variant="outline"
                        className={cn(
                          'text-xs',
                          platform.optimized 
                            ? 'border-green-400 text-green-300' 
                            : 'border-slate-600 text-slate-400'
                        )}
                      >
                        {platformIcons[platform.name]} {platform.name}
                      </Badge>
                    ))}
                  </div>

                  {/* Engagement Prediction */}
                  <div className="grid grid-cols-3 gap-2 text-xs text-slate-400">
                    <div className="flex items-center gap-1">
                      <Heart className="h-3 w-3" />
                      {formatNumber(clip.engagementPrediction.likes)}
                    </div>
                    <div className="flex items-center gap-1">
                      <Share className="h-3 w-3" />
                      {formatNumber(clip.engagementPrediction.shares)}
                    </div>
                    <div className="flex items-center gap-1">
                      <Star className="h-3 w-3" />
                      {formatNumber(clip.engagementPrediction.comments)}
                    </div>
                  </div>

                  {/* Viral Factors */}
                  {clip.viralFactors && clip.viralFactors.length > 0 && (
                    <div className="pt-2 border-t border-slate-600">
                      <div className="flex items-center gap-2 mb-2">
                        <Brain className="h-3 w-3 text-purple-400" />
                        <span className="text-xs font-medium text-white">Viral Factors</span>
                      </div>
                      <div className="grid grid-cols-2 gap-1">
                        {clip.viralFactors.slice(0, 2).map((factor, index) => (
                          <div key={index} className="flex items-center gap-1 text-xs">
                            <span>{factor.icon}</span>
                            <span className="text-slate-300 truncate">{factor.factor}</span>
                            <span className="text-green-400 ml-auto">{factor.score}%</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* AI Analysis Scores */}
                  {clip.aiAnalysis && (
                    <div className="pt-2 border-t border-slate-600">
                      <div className="flex items-center gap-2 mb-2">
                        <Sparkles className="h-3 w-3 text-blue-400" />
                        <span className="text-xs font-medium text-white">AI Analysis</span>
                      </div>
                      <div className="grid grid-cols-3 gap-2 text-xs">
                        <div className="text-center">
                          <div className={cn(
                            "text-xs font-medium",
                            clip.aiAnalysis.hookStrength > 0.8 ? "text-green-400" : 
                            clip.aiAnalysis.hookStrength > 0.6 ? "text-yellow-400" : "text-red-400"
                          )}>
                            {Math.round(clip.aiAnalysis.hookStrength * 100)}%
                          </div>
                          <div className="text-slate-400">Hook</div>
                        </div>
                        <div className="text-center">
                          <div className={cn(
                            "text-xs font-medium",
                            clip.aiAnalysis.pacing > 0.8 ? "text-green-400" : 
                            clip.aiAnalysis.pacing > 0.6 ? "text-yellow-400" : "text-red-400"
                          )}>
                            {Math.round(clip.aiAnalysis.pacing * 100)}%
                          </div>
                          <div className="text-slate-400">Pace</div>
                        </div>
                        <div className="text-center">
                          <div className={cn(
                            "text-xs font-medium",
                            clip.aiAnalysis.brandSafety > 0.9 ? "text-green-400" : 
                            clip.aiAnalysis.brandSafety > 0.7 ? "text-yellow-400" : "text-red-400"
                          )}>
                            {Math.round(clip.aiAnalysis.brandSafety * 100)}%
                          </div>
                          <div className="text-slate-400">Safe</div>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Generated By AI Systems */}
                  {clip.generatedBy && clip.generatedBy.length > 0 && (
                    <div className="pt-2 border-t border-slate-600">
                      <div className="flex items-center gap-2 mb-1">
                        <Zap className="h-3 w-3 text-orange-400" />
                        <span className="text-xs font-medium text-white">Generated by AI</span>
                      </div>
                      <div className="flex flex-wrap gap-1">
                        {clip.generatedBy.slice(0, 2).map((system, index) => (
                          <Badge 
                            key={index}
                            variant="outline" 
                            className="text-xs border-orange-400 text-orange-300 px-1 py-0"
                          >
                            {system}
                          </Badge>
                        ))}
                        {clip.generatedBy.length > 2 && (
                          <Badge variant="outline" className="text-xs border-slate-400 text-slate-300 px-1 py-0">
                            +{clip.generatedBy.length - 2}
                          </Badge>
                        )}
                      </div>
                    </div>
                  )}

                  {/* AI Insights */}
                  {clip.aiInsights.length > 0 && (
                    <div className="pt-2 border-t border-slate-600">
                      <p className="text-xs text-blue-300 italic">
                        "{clip.aiInsights[0]}"
                      </p>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          )
        })}
      </div>

      {/* Action Bar */}
      {selectedClips.length > 0 && (
        <Card className="bg-slate-800/60 backdrop-blur-sm border border-slate-700 sticky bottom-4 shadow-lg">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <span className="text-white font-medium">
                  {selectedClips.length} clips selected
                </span>
                <div className="flex items-center gap-2 text-sm text-slate-400">
                  <Clock className="h-4 w-4" />
                  Est. export time: {Math.ceil(selectedClips.length * 1.5)} minutes
                </div>
              </div>
              
              <div className="flex gap-3">
                <Button 
                  variant="outline"
                  className="border-slate-600 text-slate-300 hover:bg-slate-700"
                >
                  <Settings className="h-4 w-4 mr-2" />
                  Preview Selected
                </Button>
                <Button 
                  onClick={onContinue}
                  className="bg-gradient-to-r from-blue-500 to-purple-500 hover:from-blue-600 hover:to-purple-600"
                >
                  Continue to Timeline Editor
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Empty State */}
      {filteredAndSortedClips.length === 0 && (
        <Card className="bg-slate-800/60 backdrop-blur-sm border border-slate-700">
          <CardContent className="p-12 text-center">
            <Search className="h-12 w-12 text-slate-400 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-white mb-2">No clips found</h3>
            <p className="text-slate-400">
              Try adjusting your filters or search terms to find more clips.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  )
}