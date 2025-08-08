import * as React from "react"
import { useState, useEffect, useCallback, useRef } from "react"
import {
  Play,
  Pause,
  SkipBack,
  SkipForward,
  Volume2,
  MessageCircle,
  Users,
  MousePointer,
  Eye,
  Scissors,
  ChevronLeft,
  ChevronRight,
  BookmarkPlus,
  Clock,
  User
} from "lucide-react"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Slider } from "@/components/ui/slider"
import { Textarea } from "@/components/ui/textarea"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import { cn } from "@/lib/utils"

interface VideoTimelineUser {
  id: string
  name: string
  avatar?: string
  color: string
  isOnline: boolean
  currentTime?: number
  isTyping?: boolean
}

interface VideoAnnotation {
  id: string
  userId: string
  timestamp: number
  type: 'comment' | 'bookmark' | 'clip_suggestion' | 'approval' | 'rejection'
  content: string
  position: { x: number; y: number }
  createdAt: Date
  resolved?: boolean
}

interface VideoClipSuggestion {
  id: string
  startTime: number
  endTime: number
  userId: string
  title: string
  description: string
  viralScore?: number
  status: 'pending' | 'approved' | 'rejected'
  votes: { userId: string; vote: 'up' | 'down' }[]
}

interface CollaborativeVideoTimelineProps {
  videoId: string
  videoUrl: string
  duration: number
  currentUser: VideoTimelineUser
  collaborators: VideoTimelineUser[]
  annotations: VideoAnnotation[]
  clipSuggestions: VideoClipSuggestion[]
  onTimeUpdate?: (time: number) => void
  onAddAnnotation?: (annotation: Omit<VideoAnnotation, 'id' | 'createdAt'>) => void
  onAddClipSuggestion?: (clip: Omit<VideoClipSuggestion, 'id' | 'status' | 'votes'>) => void
  onVoteClip?: (clipId: string, vote: 'up' | 'down') => void
  onApproveClip?: (clipId: string) => void
  onRejectClip?: (clipId: string) => void
}

const UserCursor = ({ user, position }: { user: VideoTimelineUser; position: { x: number; y: number } }) => (
  <div
    className="absolute pointer-events-none z-50 transition-all duration-200"
    style={{
      left: position.x,
      top: position.y,
      transform: 'translate(-50%, -100%)'
    }}
  >
    <div className="flex items-center gap-1 mb-1">
      <MousePointer className="h-4 w-4" style={{ color: user.color }} />
      <div className="bg-black/80 backdrop-blur-sm rounded px-2 py-1 text-xs text-white">
        {user.name}
      </div>
    </div>
  </div>
)

const AnnotationMarker = ({ 
  annotation, 
  onClick,
  user
}: { 
  annotation: VideoAnnotation; 
  onClick: () => void;
  user?: VideoTimelineUser;
}) => {
  const getIcon = () => {
    switch (annotation.type) {
      case 'comment':
        return <MessageCircle className="h-3 w-3" />
      case 'bookmark':
        return <BookmarkPlus className="h-3 w-3" />
      case 'clip_suggestion':
        return <Scissors className="h-3 w-3" />
      case 'approval':
        return <div className="h-3 w-3 rounded-full bg-green-500" />
      case 'rejection':
        return <div className="h-3 w-3 rounded-full bg-red-500" />
      default:
        return <MessageCircle className="h-3 w-3" />
    }
  }

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <button
            onClick={onClick}
            className="absolute z-20 p-1 rounded-full hover:scale-110 transition-transform"
            style={{
              backgroundColor: user?.color || '#3b82f6',
              top: '-8px',
              transform: 'translateX(-50%)'
            }}
          >
            {getIcon()}
          </button>
        </TooltipTrigger>
        <TooltipContent>
          <div className="max-w-xs">
            <p className="font-semibold">{user?.name || 'Unknown User'}</p>
            <p className="text-sm">{annotation.content}</p>
            <p className="text-xs text-gray-400">
              {new Date(annotation.createdAt).toLocaleTimeString()}
            </p>
          </div>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  )
}

const ClipSuggestionTrack = ({ 
  clip, 
  duration, 
  onVote, 
  onApprove, 
  onReject,
  user
}: {
  clip: VideoClipSuggestion;
  duration: number;
  onVote: (vote: 'up' | 'down') => void;
  onApprove: () => void;
  onReject: () => void;
  user?: VideoTimelineUser;
}) => {
  const leftPercent = (clip.startTime / duration) * 100
  const widthPercent = ((clip.endTime - clip.startTime) / duration) * 100

  const getStatusColor = () => {
    switch (clip.status) {
      case 'approved':
        return 'bg-green-500/30 border-green-500'
      case 'rejected':
        return 'bg-red-500/30 border-red-500'
      default:
        return 'bg-blue-500/30 border-blue-500'
    }
  }

  const upVotes = clip.votes.filter(v => v.vote === 'up').length
  const downVotes = clip.votes.filter(v => v.vote === 'down').length

  return (
    <div
      className={cn("absolute h-6 rounded border-2 flex items-center justify-between px-2 cursor-pointer", getStatusColor())}
      style={{
        left: `${leftPercent}%`,
        width: `${widthPercent}%`,
        minWidth: '60px'
      }}
    >
      <div className="flex items-center gap-1">
        <Scissors className="h-3 w-3" />
        <span className="text-xs font-medium truncate">{clip.title}</span>
      </div>
      
      <div className="flex items-center gap-1">
        {clip.viralScore && (
          <Badge variant="secondary" className="text-xs py-0 px-1">
            {clip.viralScore}%
          </Badge>
        )}
        <div className="flex items-center gap-0.5 text-xs">
          <button onClick={() => onVote('up')} className="hover:text-green-400">
            ↑{upVotes}
          </button>
          <button onClick={() => onVote('down')} className="hover:text-red-400">
            ↓{downVotes}
          </button>
        </div>
      </div>
    </div>
  )
}

export function CollaborativeVideoTimeline({
  videoId,
  videoUrl,
  duration,
  currentUser,
  collaborators,
  annotations,
  clipSuggestions,
  onTimeUpdate,
  onAddAnnotation,
  onAddClipSuggestion,
  onVoteClip,
  onApproveClip,
  onRejectClip
}: CollaborativeVideoTimelineProps) {
  const [currentTime, setCurrentTime] = useState(0)
  const [isPlaying, setIsPlaying] = useState(false)
  const [volume, setVolume] = useState(1)
  const [showAnnotationPanel, setShowAnnotationPanel] = useState(false)
  const [selectedAnnotation, setSelectedAnnotation] = useState<VideoAnnotation | null>(null)
  const [newAnnotationContent, setNewAnnotationContent] = useState('')
  const [newAnnotationType, setNewAnnotationType] = useState<VideoAnnotation['type']>('comment')
  const [cursorPositions, setCursorPositions] = useState<Record<string, { x: number; y: number }>>({})
  const [clipCreationMode, setClipCreationMode] = useState(false)
  const [clipStartTime, setClipStartTime] = useState<number | null>(null)
  const [clipEndTime, setClipEndTime] = useState<number | null>(null)

  const videoRef = useRef<HTMLVideoElement>(null)
  const timelineRef = useRef<HTMLDivElement>(null)
  const [typingUsers, setTypingUsers] = useState<Set<string>>(new Set())

  // Handle video time updates
  const handleTimeUpdate = useCallback(() => {
    if (videoRef.current) {
      const time = videoRef.current.currentTime
      setCurrentTime(time)
      onTimeUpdate?.(time)
    }
  }, [onTimeUpdate])

  // Handle play/pause
  const togglePlayPause = useCallback(() => {
    if (videoRef.current) {
      if (isPlaying) {
        videoRef.current.pause()
      } else {
        videoRef.current.play()
      }
      setIsPlaying(!isPlaying)
    }
  }, [isPlaying])

  // Handle timeline clicks
  const handleTimelineClick = useCallback((event: React.MouseEvent) => {
    if (timelineRef.current && videoRef.current) {
      const rect = timelineRef.current.getBoundingClientRect()
      const clickX = event.clientX - rect.left
      const percentage = clickX / rect.width
      const newTime = percentage * duration
      
      videoRef.current.currentTime = newTime
      setCurrentTime(newTime)
    }
  }, [duration])

  // Handle mouse movement for cursor tracking
  const handleMouseMove = useCallback((event: React.MouseEvent) => {
    // In a real implementation, this would broadcast cursor position via WebSocket
    const rect = event.currentTarget.getBoundingClientRect()
    const x = event.clientX - rect.left
    const y = event.clientY - rect.top
    
    // Simulate cursor position update
    setCursorPositions(prev => ({
      ...prev,
      [currentUser.id]: { x, y }
    }))
  }, [currentUser.id])

  // Handle annotation creation
  const handleAddAnnotation = useCallback((event: React.MouseEvent) => {
    if (event.ctrlKey || event.metaKey) {
      const rect = event.currentTarget.getBoundingClientRect()
      const x = event.clientX - rect.left
      const y = event.clientY - rect.top
      
      const annotation: Omit<VideoAnnotation, 'id' | 'createdAt'> = {
        userId: currentUser.id,
        timestamp: currentTime,
        type: newAnnotationType,
        content: newAnnotationContent || 'New annotation',
        position: { x, y }
      }
      
      onAddAnnotation?.(annotation)
      setNewAnnotationContent('')
      setShowAnnotationPanel(false)
    }
  }, [currentTime, currentUser.id, newAnnotationType, newAnnotationContent, onAddAnnotation])

  // Handle clip creation
  const handleClipCreation = useCallback(() => {
    if (clipStartTime !== null && clipEndTime !== null) {
      const clip: Omit<VideoClipSuggestion, 'id' | 'status' | 'votes'> = {
        startTime: clipStartTime,
        endTime: clipEndTime,
        userId: currentUser.id,
        title: `Clip ${Math.floor(clipStartTime)}-${Math.floor(clipEndTime)}s`,
        description: 'Auto-generated clip suggestion'
      }
      
      onAddClipSuggestion?.(clip)
      setClipCreationMode(false)
      setClipStartTime(null)
      setClipEndTime(null)
    }
  }, [clipStartTime, clipEndTime, currentUser.id, onAddClipSuggestion])

  // Format time display
  const formatTime = (time: number) => {
    const minutes = Math.floor(time / 60)
    const seconds = Math.floor(time % 60)
    return `${minutes}:${seconds.toString().padStart(2, '0')}`
  }

  // Get timeline progress percentage
  const progressPercent = (currentTime / duration) * 100

  return (
    <div className="w-full space-y-4">
      {/* Video Player */}
      <Card className="bg-black">
        <CardContent className="p-0 relative">
          <video
            ref={videoRef}
            src={videoUrl}
            className="w-full aspect-video"
            onTimeUpdate={handleTimeUpdate}
            onLoadedMetadata={() => {
              if (videoRef.current) {
                videoRef.current.volume = volume
              }
            }}
            onClick={togglePlayPause}
            onMouseMove={handleMouseMove}
            onDoubleClick={handleAddAnnotation}
          />
          
          {/* User Cursors */}
          {collaborators.map(user => {
            const position = cursorPositions[user.id]
            return position && user.isOnline ? (
              <UserCursor key={user.id} user={user} position={position} />
            ) : null
          })}
          
          {/* Video Annotations */}
          {annotations.map(annotation => {
            const user = collaborators.find(u => u.id === annotation.userId)
            return (
              <div
                key={annotation.id}
                className="absolute z-30"
                style={{
                  left: annotation.position.x,
                  top: annotation.position.y,
                  transform: 'translate(-50%, -50%)'
                }}
              >
                <AnnotationMarker
                  annotation={annotation}
                  user={user}
                  onClick={() => {
                    setSelectedAnnotation(annotation)
                    setShowAnnotationPanel(true)
                  }}
                />
              </div>
            )
          })}
          
          {/* Video Controls Overlay */}
          <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/80 to-transparent p-4">
            <div className="flex items-center gap-4">
              <Button
                variant="ghost"
                size="sm"
                onClick={togglePlayPause}
                className="text-white hover:bg-white/20"
              >
                {isPlaying ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
              </Button>
              
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  if (videoRef.current) {
                    videoRef.current.currentTime = Math.max(0, currentTime - 10)
                  }
                }}
                className="text-white hover:bg-white/20"
              >
                <SkipBack className="h-4 w-4" />
              </Button>
              
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  if (videoRef.current) {
                    videoRef.current.currentTime = Math.min(duration, currentTime + 10)
                  }
                }}
                className="text-white hover:bg-white/20"
              >
                <SkipForward className="h-4 w-4" />
              </Button>
              
              <div className="flex items-center gap-2">
                <Volume2 className="h-4 w-4 text-white" />
                <Slider
                  value={[volume * 100]}
                  onValueChange={([value]) => {
                    const newVolume = value / 100
                    setVolume(newVolume)
                    if (videoRef.current) {
                      videoRef.current.volume = newVolume
                    }
                  }}
                  max={100}
                  step={1}
                  className="w-24"
                />
              </div>
              
              <div className="flex-1" />
              
              <div className="text-white text-sm">
                {formatTime(currentTime)} / {formatTime(duration)}
              </div>
              
              <Button
                variant={clipCreationMode ? "default" : "ghost"}
                size="sm"
                onClick={() => setClipCreationMode(!clipCreationMode)}
                className="text-white hover:bg-white/20"
              >
                <Scissors className="h-4 w-4" />
              </Button>
              
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setShowAnnotationPanel(!showAnnotationPanel)}
                className="text-white hover:bg-white/20"
              >
                <MessageCircle className="h-4 w-4" />
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Timeline and Collaboration Controls */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Clock className="h-5 w-5" />
              Collaborative Timeline
            </CardTitle>
            <div className="flex items-center gap-2">
              <Users className="h-4 w-4" />
              <div className="flex -space-x-2">
                {collaborators.filter(u => u.isOnline).map(user => (
                  <Avatar key={user.id} className="h-6 w-6 border-2 border-white">
                    <AvatarImage src={user.avatar} />
                    <AvatarFallback style={{ backgroundColor: user.color }}>
                      {user.name.charAt(0)}
                    </AvatarFallback>
                  </Avatar>
                ))}
              </div>
              <Badge variant="outline">
                {collaborators.filter(u => u.isOnline).length} online
              </Badge>
            </div>
          </div>
        </CardHeader>
        
        <CardContent className="space-y-4">
          {/* Main Timeline */}
          <div className="relative">
            <div
              ref={timelineRef}
              className="h-12 bg-slate-200 rounded-lg cursor-pointer relative overflow-hidden"
              onClick={handleTimelineClick}
            >
              {/* Progress Bar */}
              <div
                className="absolute left-0 top-0 h-full bg-gradient-to-r from-blue-500 to-purple-500 rounded-lg transition-all duration-200"
                style={{ width: `${progressPercent}%` }}
              />
              
              {/* Current Time Indicator */}
              <div
                className="absolute top-0 h-full w-1 bg-red-500 z-10"
                style={{ left: `${progressPercent}%` }}
              />
              
              {/* Annotation Markers */}
              {annotations.map(annotation => {
                const leftPercent = (annotation.timestamp / duration) * 100
                const user = collaborators.find(u => u.id === annotation.userId)
                return (
                  <div
                    key={annotation.id}
                    className="absolute top-1/2 -translate-y-1/2"
                    style={{ left: `${leftPercent}%` }}
                  >
                    <AnnotationMarker
                      annotation={annotation}
                      user={user}
                      onClick={() => {
                        setSelectedAnnotation(annotation)
                        setShowAnnotationPanel(true)
                        if (videoRef.current) {
                          videoRef.current.currentTime = annotation.timestamp
                        }
                      }}
                    />
                  </div>
                )
              })}
              
              {/* Collaborator Time Indicators */}
              {collaborators.map(user => {
                if (!user.isOnline || !user.currentTime) return null
                const leftPercent = (user.currentTime / duration) * 100
                return (
                  <TooltipProvider key={user.id}>
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <div
                          className="absolute top-0 h-full w-0.5 z-20"
                          style={{
                            left: `${leftPercent}%`,
                            backgroundColor: user.color
                          }}
                        />
                      </TooltipTrigger>
                      <TooltipContent>
                        <p>{user.name} - {formatTime(user.currentTime)}</p>
                      </TooltipContent>
                    </Tooltip>
                  </TooltipProvider>
                )
              })}
            </div>
          </div>
          
          {/* Clip Suggestions Track */}
          {clipSuggestions.length > 0 && (
            <div className="relative h-8">
              <div className="text-sm font-medium mb-1">Clip Suggestions</div>
              <div className="relative h-6 bg-slate-100 rounded">
                {clipSuggestions.map(clip => {
                  const user = collaborators.find(u => u.id === clip.userId)
                  return (
                    <ClipSuggestionTrack
                      key={clip.id}
                      clip={clip}
                      duration={duration}
                      user={user}
                      onVote={(vote) => onVoteClip?.(clip.id, vote)}
                      onApprove={() => onApproveClip?.(clip.id)}
                      onReject={() => onRejectClip?.(clip.id)}
                    />
                  )
                })}
              </div>
            </div>
          )}
          
          {/* Clip Creation Mode */}
          {clipCreationMode && (
            <Card className="border-dashed border-2 border-blue-300">
              <CardContent className="p-4">
                <div className="space-y-4">
                  <div className="text-sm font-medium">Create New Clip Suggestion</div>
                  <div className="flex items-center gap-4">
                    <Button
                      variant={clipStartTime === null ? "default" : "secondary"}
                      size="sm"
                      onClick={() => setClipStartTime(currentTime)}
                    >
                      Set Start ({clipStartTime !== null ? formatTime(clipStartTime) : '--:--'})
                    </Button>
                    <Button
                      variant={clipEndTime === null ? "default" : "secondary"}
                      size="sm"
                      onClick={() => setClipEndTime(currentTime)}
                    >
                      Set End ({clipEndTime !== null ? formatTime(clipEndTime) : '--:--'})
                    </Button>
                    <Button
                      onClick={handleClipCreation}
                      disabled={clipStartTime === null || clipEndTime === null}
                      size="sm"
                    >
                      Create Clip
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}
        </CardContent>
      </Card>

      {/* Annotation Panel */}
      {showAnnotationPanel && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center justify-between">
              <span>Annotations & Comments</span>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setShowAnnotationPanel(false)}
              >
                <ChevronRight className="h-4 w-4" />
              </Button>
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* New Annotation Input */}
            <div className="space-y-2">
              <div className="flex gap-2">
                <select
                  value={newAnnotationType}
                  onChange={(e) => setNewAnnotationType(e.target.value as VideoAnnotation['type'])}
                  className="px-3 py-1 border rounded text-sm"
                >
                  <option value="comment">Comment</option>
                  <option value="bookmark">Bookmark</option>
                  <option value="clip_suggestion">Clip Suggestion</option>
                </select>
                <Input
                  placeholder="Add annotation... (Ctrl+Click on video to place)"
                  value={newAnnotationContent}
                  onChange={(e) => setNewAnnotationContent(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && newAnnotationContent.trim()) {
                      const annotation: Omit<VideoAnnotation, 'id' | 'createdAt'> = {
                        userId: currentUser.id,
                        timestamp: currentTime,
                        type: newAnnotationType,
                        content: newAnnotationContent,
                        position: { x: 50, y: 50 } // Default position
                      }
                      onAddAnnotation?.(annotation)
                      setNewAnnotationContent('')
                    }
                  }}
                />
              </div>
            </div>

            {/* Existing Annotations */}
            <div className="space-y-2 max-h-60 overflow-y-auto">
              {annotations
                .sort((a, b) => b.createdAt.getTime() - a.createdAt.getTime())
                .map(annotation => {
                  const user = collaborators.find(u => u.id === annotation.userId)
                  return (
                    <div
                      key={annotation.id}
                      className="flex gap-3 p-3 border rounded-lg hover:bg-slate-50 cursor-pointer"
                      onClick={() => {
                        if (videoRef.current) {
                          videoRef.current.currentTime = annotation.timestamp
                        }
                      }}
                    >
                      <Avatar className="h-8 w-8">
                        <AvatarImage src={user?.avatar} />
                        <AvatarFallback style={{ backgroundColor: user?.color }}>
                          {user?.name?.charAt(0) || '?'}
                        </AvatarFallback>
                      </Avatar>
                      <div className="flex-1 space-y-1">
                        <div className="flex items-center gap-2">
                          <span className="font-medium text-sm">{user?.name || 'Unknown'}</span>
                          <Badge variant="outline" className="text-xs">
                            {annotation.type}
                          </Badge>
                          <span className="text-xs text-slate-500">
                            {formatTime(annotation.timestamp)}
                          </span>
                        </div>
                        <p className="text-sm">{annotation.content}</p>
                        <p className="text-xs text-slate-400">
                          {new Date(annotation.createdAt).toLocaleString()}
                        </p>
                      </div>
                    </div>
                  )
                })}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Typing Indicators */}
      {typingUsers.size > 0 && (
        <div className="flex items-center gap-2 text-sm text-slate-500">
          <User className="h-4 w-4" />
          {Array.from(typingUsers).map(userId => {
            const user = collaborators.find(u => u.id === userId)
            return user?.name
          }).filter(Boolean).join(', ')} {typingUsers.size === 1 ? 'is' : 'are'} typing...
        </div>
      )}
    </div>
  )
}