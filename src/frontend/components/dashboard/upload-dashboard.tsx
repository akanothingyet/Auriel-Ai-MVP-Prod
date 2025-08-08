"use client"

import { useState, useCallback, useRef, useEffect } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Progress } from "@/components/ui/progress"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { ScrollArea } from "@/components/ui/scroll-area"
import { motion, AnimatePresence } from "framer-motion"
import { 
  Upload, 
  File, 
  X, 
  CheckCircle, 
  AlertCircle, 
  Play, 
  Pause, 
  RotateCcw,
  FolderOpen,
  Settings,
  Info,
  Video,
  Clock,
  Zap,
  FileVideo,
  Sparkles
} from "lucide-react"
import { videoService, type VideoFile } from "@/lib/auriel-client"
import { useRealTimeProcessing } from "@/lib/websocket"

// Extend the VideoFile interface for upload-specific data
interface UploadFile {
  id: string
  file: File
  progress: number
  status: 'pending' | 'uploading' | 'processing' | 'completed' | 'error' | 'paused'
  totalBytes: number
  uploadedBytes: number
  videoId?: string
  processingStartedAt?: Date
  completedAt?: Date
  errorMessage?: string
  estimatedTime?: number
  metadata?: {
    duration?: string
    size: string
    type: string
    resolution?: string
    fps?: number
    bitrate?: number
  }
  resumable?: boolean
  uploadId?: string
}

interface UploadSettings {
  processImmediately: boolean
  analysisType: 'basic' | 'advanced' | 'comprehensive'
  outputFormat: 'mp4' | 'webm' | 'avi'
  quality: 'low' | 'medium' | 'high' | 'ultra'
  extractAudio: boolean
  generateThumbnails: boolean
  detectScenes: boolean
}

export function UploadDashboard() {
  const [files, setFiles] = useState<UploadFile[]>([])
  const [isDragOver, setIsDragOver] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)
  
  // Real-time processing status for active uploads
  const [activeVideoIds, setActiveVideoIds] = useState<string[]>([])
  
  // Load initial queue from video service (if available)
  useEffect(() => {
    try {
      const queue = videoService.getUploadQueue?.() || []
      setFiles(queue)
      setActiveVideoIds(queue.filter(f => f.videoId).map(f => f.videoId!))
    } catch (error) {
      console.log('No existing upload queue available')
    }
    
    // Prevent default drag behavior on document
    const handleDocumentDragOver = (e: DragEvent) => {
      e.preventDefault()
      e.stopPropagation()
    }
    
    const handleDocumentDrop = (e: DragEvent) => {
      e.preventDefault()
      e.stopPropagation()
    }
    
    document.addEventListener('dragover', handleDocumentDragOver)
    document.addEventListener('drop', handleDocumentDrop)
    
    return () => {
      document.removeEventListener('dragover', handleDocumentDragOver)
      document.removeEventListener('drop', handleDocumentDrop)
    }
  }, [])
  
  const [settings, setSettings] = useState<UploadSettings>({
    processImmediately: true,
    analysisType: 'advanced',
    outputFormat: 'mp4',
    quality: 'high',
    extractAudio: false,
    generateThumbnails: true,
    detectScenes: true
  })

  const [projectName, setProjectName] = useState("")
  const [description, setDescription] = useState("")

  const supportedFormats = ['mp4', 'avi', 'mov', 'wmv', 'flv', 'webm', 'mkv', '3gp']
  const maxFileSize = 10 * 1024 * 1024 * 1024 // 10GB

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    e.dataTransfer.dropEffect = 'copy'
    setIsDragOver(true)
  }, [])

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(false)
  }, [])

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragOver(false)
    
    const droppedFiles = Array.from(e.dataTransfer.files)
    if (droppedFiles.length > 0) {
      handleFiles(droppedFiles)
    }
  }, [])

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      const selectedFiles = Array.from(e.target.files)
      handleFiles(selectedFiles)
    }
  }

  const estimateProcessingTime = (fileSize: number): number => {
    // Estimate based on file size (rough approximation)
    const gbSize = fileSize / (1024 * 1024 * 1024)
    const baseTime = 5 // 5 minutes base
    const timePerGb = 10 // 10 minutes per GB
    return Math.round(baseTime + (gbSize * timePerGb))
  }

  const validateFile = (file: File): { valid: boolean; error?: string } => {
    const extension = file.name.toLowerCase().split('.').pop()
    
    if (!extension || !supportedFormats.includes(extension)) {
      return { 
        valid: false, 
        error: `File type .${extension} is not supported. Please use: ${supportedFormats.join(', ')}`
      }
    }
    
    if (file.size > maxFileSize) {
      return { 
        valid: false, 
        error: `File size (${formatFileSize(file.size)}) exceeds maximum limit of 10GB`
      }
    }
    
    return { valid: true }
  }

  const handleFiles = (selectedFiles: File[]) => {
    const processedFiles: UploadFile[] = []
    const errors: string[] = []

    selectedFiles.forEach(file => {
      const validation = validateFile(file)
      
      if (validation.valid) {
        const estimatedTime = estimateProcessingTime(file.size)
        processedFiles.push({
          id: Math.random().toString(36).substr(2, 9),
          file,
          progress: 0,
          status: 'pending',
          totalBytes: file.size,
          uploadedBytes: 0,
          estimatedTime,
          metadata: {
            size: formatFileSize(file.size),
            type: file.type || 'video/unknown'
          },
          resumable: file.size > 5 * 1024 * 1024 // Enable resumable for files > 5MB
        })
      } else {
        errors.push(`${file.name}: ${validation.error}`)
      }
    })

    if (errors.length > 0) {
      // Show error notification (you would implement this with your notification system)
      console.error('File validation errors:', errors)
    }

    setFiles(prev => [...prev, ...processedFiles])
  }

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  const removeFile = (id: string) => {
    setFiles(prev => prev.filter(file => file.id !== id))
  }

  const realUpload = async (fileId: string) => {
    const file = files.find(f => f.id === fileId)
    if (!file) return

    try {
      setFiles(prev => prev.map(f => 
        f.id === fileId ? { ...f, status: 'uploading', progress: 0 } : f
      ))

      const metadata = {
        title: file.file.name,
        description: description,
        tags: [projectName].filter(Boolean)
      }

      // Use current user ID (mock for now - should come from auth)
      const userId = 'current-user-id'
      
      const videoFile = await videoService.uploadVideo(
        file.file,
        userId,
        (progress) => {
          // Update progress in local state
          setFiles(prev => prev.map(f => 
            f.id === fileId ? { 
              ...f, 
              progress, 
              status: 'uploading',
              uploadedBytes: Math.round((file.file.size * progress) / 100)
            } : f
          ))
        }
      )

      // Update file with video ID and processing status
      setFiles(prev => prev.map(f => 
        f.id === fileId ? { 
          ...f, 
          videoId: videoFile.id, 
          status: 'processing',
          progress: 100,
          processingStartedAt: new Date()
        } : f
      ))

      // Add to active video IDs for real-time updates
      setActiveVideoIds(prev => [...prev, videoFile.id])

    } catch (error) {
      console.error('Upload failed:', error)
      setFiles(prev => prev.map(f => 
        f.id === fileId ? { 
          ...f, 
          status: 'error',
          errorMessage: error instanceof Error ? error.message : 'Upload failed'
        } : f
      ))
      setUploadError(error instanceof Error ? error.message : 'Upload failed')
    }
  }

  const startUpload = async () => {
    if (files.length === 0) return
    
    setIsUploading(true)
    setUploadError(null)
    
    try {
      // Upload files sequentially to avoid overwhelming the server
      for (const file of files.filter(f => f.status === 'pending')) {
        await realUpload(file.id)
      }
    } catch (error) {
      console.error('Batch upload failed:', error)
      setUploadError('Some uploads failed. Please check individual files and retry.')
    } finally {
      setIsUploading(false)
    }
  }

  const retryUpload = (id: string) => {
    setFiles(prev => prev.map(f => 
      f.id === id ? { ...f, status: 'pending', errorMessage: undefined } : f
    ))
    realUpload(id)
  }

  const pauseUpload = (id: string) => {
    setFiles(prev => prev.map(file => 
      file.id === id ? { ...file, status: 'paused' } : file
    ))
  }

  const resumeUpload = (id: string) => {
    setFiles(prev => prev.map(file => 
      file.id === id ? { ...file, status: 'pending' } : file
    ))
    realUpload(id)
  }

  const clearCompleted = () => {
    const completedIds = files.filter(f => f.status === 'completed').map(f => f.id)
    completedIds.forEach(id => {
      try {
        videoService.removeUpload?.(id)
      } catch (error) {
        console.log('No removeUpload method available')
      }
    })
    setFiles(prev => prev.filter(file => file.status !== 'completed'))
  }

  // Real-time processing hook
  const { subscribeToProcessingStatus } = useRealTimeProcessing()

  // Real-time processing updates for active videos
  useEffect(() => {
    if (activeVideoIds.length === 0) return

    const unsubscribers: (() => void)[] = []

    activeVideoIds.forEach(videoId => {
      const unsubscribe = subscribeToProcessingStatus(videoId, (status) => {
        setFiles(prev => prev.map(f => 
          f.videoId === videoId ? {
            ...f,
            status: status.status === 'completed' ? 'completed' : 
                   status.status === 'failed' ? 'error' : 'processing',
            progress: status.status === 'completed' ? 100 : f.progress,
            errorMessage: status.error_message,
            completedAt: status.completed_at ? new Date(status.completed_at) : undefined
          } : f
        ))
      })
      unsubscribers.push(unsubscribe)
    })

    return () => {
      unsubscribers.forEach(unsubscribe => unsubscribe())
    }
  }, [activeVideoIds, subscribeToProcessingStatus])

  // Show upload error alert
  useEffect(() => {
    if (uploadError) {
      setTimeout(() => setUploadError(null), 5000) // Clear after 5 seconds
    }
  }, [uploadError])

  const getStatusIcon = (status: UploadFile['status']) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="h-4 w-4 text-green-500" />
      case 'error':
        return <AlertCircle className="h-4 w-4 text-red-500" />
      case 'uploading':
      case 'processing':
        return <div className="h-4 w-4 animate-spin rounded-full border-2 border-blue-500 border-t-transparent" />
      default:
        return <File className="h-4 w-4 text-gray-500" />
    }
  }

  const getStatusBadge = (status: UploadFile['status']) => {
    switch (status) {
      case 'completed':
        return <Badge variant="outline" className="bg-green-50 text-green-700 border-green-200">Completed</Badge>
      case 'error':
        return <Badge variant="destructive">Error</Badge>
      case 'uploading':
        return <Badge variant="outline" className="bg-blue-50 text-blue-700 border-blue-200">Uploading</Badge>
      case 'processing':
        return <Badge variant="outline" className="bg-yellow-50 text-yellow-700 border-yellow-200">Processing</Badge>
      case 'paused':
        return <Badge variant="outline" className="bg-gray-50 text-gray-700 border-gray-200">Paused</Badge>
      default:
        return <Badge variant="secondary">Pending</Badge>
    }
  }

  const totalProgress = files.length > 0 
    ? files.reduce((sum, file) => sum + file.progress, 0) / files.length 
    : 0

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      {uploadError && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{uploadError}</AlertDescription>
        </Alert>
      )}
      
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-gray-900">Upload Videos</h1>
          <p className="text-gray-600">Upload and process your video content with AI analysis</p>
        </div>
        {files.length > 0 && (
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2 text-sm text-gray-600">
              <span className="flex items-center">
                <FileVideo className="h-4 w-4 mr-1" />
                {files.filter(f => f.status === 'pending').length} pending
              </span>
              <span>•</span>
              <span className="flex items-center">
                <Zap className="h-4 w-4 mr-1" />
                {files.filter(f => f.status === 'uploading' || f.status === 'processing').length} active
              </span>
              <span>•</span>
              <span className="flex items-center">
                <CheckCircle className="h-4 w-4 mr-1" />
                {files.filter(f => f.status === 'completed').length} completed
              </span>
            </div>
            <div className="flex space-x-2">
              <Button 
                variant="outline" 
                onClick={clearCompleted}
                disabled={!files.some(f => f.status === 'completed')}
              >
                Clear Completed
              </Button>
              <Button 
                onClick={startUpload} 
                disabled={isUploading || files.every(f => f.status !== 'pending')}
                className="min-w-[140px]"
              >
                {isUploading ? (
                  <span className="flex items-center">
                    <div className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent mr-2" />
                    Uploading...
                  </span>
                ) : (
                  'Start Upload'
                )}
              </Button>
            </div>
          </div>
        )}
      </div>

      <Tabs defaultValue="upload" className="space-y-4">
        <TabsList>
          <TabsTrigger value="upload">Upload</TabsTrigger>
          <TabsTrigger value="settings">Settings</TabsTrigger>
          <TabsTrigger value="queue">Queue ({files.length})</TabsTrigger>
        </TabsList>

        <TabsContent value="upload" className="space-y-4">
          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Upload Files</CardTitle>
                <CardDescription>
                  Drag and drop your video files here or click to browse
                </CardDescription>
              </CardHeader>
              <CardContent>
                <motion.div
                  className={`relative border-2 border-dashed rounded-lg p-8 text-center transition-all duration-300 bg-white cursor-pointer ${
                    isDragOver ? 'border-blue-500 bg-blue-50 scale-105' : 'border-gray-300 hover:border-gray-400'
                  }`}
                  onDragOver={handleDragOver}
                  onDragEnter={handleDragOver}
                  onDragLeave={handleDragLeave}
                  onDrop={handleDrop}
                  onClick={() => fileInputRef.current?.click()}
                  role="button"
                  tabIndex={0}
                  onKeyPress={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      fileInputRef.current?.click()
                    }
                  }}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                >
                  <AnimatePresence>
                    {isDragOver && (
                      <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className="absolute inset-0 rounded-lg bg-blue-500/10 flex items-center justify-center"
                      >
                        <motion.div
                          animate={{ scale: [1, 1.2, 1] }}
                          transition={{ repeat: Infinity, duration: 2 }}
                        >
                          <FileVideo className="h-24 w-24 text-blue-500" />
                        </motion.div>
                      </motion.div>
                    )}
                  </AnimatePresence>
                  
                  <div className="relative z-10">
                    <div className="flex justify-center mb-4">
                      <motion.div
                        animate={isDragOver ? { y: [-5, 5, -5] } : {}}
                        transition={{ repeat: Infinity, duration: 2 }}
                      >
                        <Upload className="h-12 w-12 text-gray-400" />
                      </motion.div>
                    </div>
                    
                    <p className="text-lg font-medium mb-2">Drop video files here</p>
                    <p className="text-sm text-gray-600 mb-4">
                      or click to browse from your computer
                    </p>
                    
                    <Button 
                      onClick={(e) => {
                        e.stopPropagation()
                        fileInputRef.current?.click()
                      }}
                      className="group"
                    >
                      <FolderOpen className="h-4 w-4 mr-2 group-hover:scale-110 transition-transform" />
                      Browse Files
                    </Button>
                    
                    <input
                      ref={fileInputRef}
                      type="file"
                      multiple
                      accept="video/*"
                      onChange={handleFileSelect}
                      className="hidden"
                    />
                    
                    <div className="mt-6 grid grid-cols-2 gap-4 text-xs text-gray-600">
                      <div className="flex items-center justify-center space-x-1">
                        <Video className="h-4 w-4" />
                        <span>Formats: {supportedFormats.slice(0, 3).join(', ')}...</span>
                      </div>
                      <div className="flex items-center justify-center space-x-1">
                        <Zap className="h-4 w-4" />
                        <span>Max: 10GB per file</span>
                      </div>
                    </div>
                  </div>
                </motion.div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Project Information</CardTitle>
                <CardDescription>
                  Add details about your video upload project
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="project-name">Project Name</Label>
                  <Input
                    id="project-name"
                    placeholder="Enter project name"
                    value={projectName}
                    onChange={(e) => setProjectName(e.target.value)}
                  />
                </div>
                
                <div className="space-y-2">
                  <Label htmlFor="description">Description</Label>
                  <Textarea
                    id="description"
                    placeholder="Describe your video project"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    rows={3}
                  />
                </div>
                
                <Alert>
                  <Info className="h-4 w-4" />
                  <AlertDescription>
                    Adding project information helps organize your uploads and improves AI analysis accuracy.
                  </AlertDescription>
                </Alert>
              </CardContent>
            </Card>
          </div>

          {files.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Batch Upload Progress</CardTitle>
                <CardDescription>
                  Managing {files.length} files in queue
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="font-medium text-gray-900">Overall Progress</span>
                    <span className="text-gray-600">{Math.round(totalProgress)}%</span>
                  </div>
                  <Progress value={totalProgress} className="h-3" />
                </div>
                
                <div className="grid grid-cols-3 gap-4 pt-2">
                  <div className="text-center">
                    <div className="text-2xl font-bold text-blue-600">
                      {files.filter(f => f.status === 'uploading').length}
                    </div>
                    <div className="text-xs text-gray-600">Uploading</div>
                  </div>
                  <div className="text-center">
                    <div className="text-2xl font-bold text-yellow-600">
                      {files.filter(f => f.status === 'processing').length}
                    </div>
                    <div className="text-xs text-gray-600">Processing</div>
                  </div>
                  <div className="text-center">
                    <div className="text-2xl font-bold text-green-600">
                      {files.filter(f => f.status === 'completed').length}
                    </div>
                    <div className="text-xs text-gray-600">Completed</div>
                  </div>
                </div>
                
                {files.some(f => f.estimatedTime) && (
                  <div className="pt-2 border-t">
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-gray-600">Estimated total time</span>
                      <span className="font-medium flex items-center text-gray-900">
                        <Clock className="h-4 w-4 mr-1" />
                        ~{files.reduce((sum, f) => sum + (f.estimatedTime || 0), 0)} min
                      </span>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="settings" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Processing Settings</CardTitle>
              <CardDescription>
                Configure how your videos will be processed
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid gap-6 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="analysis-type">Analysis Type</Label>
                  <Select 
                    value={settings.analysisType} 
                    onValueChange={(value: any) => setSettings(prev => ({ ...prev, analysisType: value }))}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="basic">Basic Analysis</SelectItem>
                      <SelectItem value="advanced">Advanced Analysis</SelectItem>
                      <SelectItem value="comprehensive">Comprehensive Analysis</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="quality">Processing Quality</Label>
                  <Select 
                    value={settings.quality} 
                    onValueChange={(value: any) => setSettings(prev => ({ ...prev, quality: value }))}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="low">Low (Fast)</SelectItem>
                      <SelectItem value="medium">Medium</SelectItem>
                      <SelectItem value="high">High (Recommended)</SelectItem>
                      <SelectItem value="ultra">Ultra (Slow)</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="output-format">Output Format</Label>
                  <Select 
                    value={settings.outputFormat} 
                    onValueChange={(value: any) => setSettings(prev => ({ ...prev, outputFormat: value }))}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="mp4">MP4 (Recommended)</SelectItem>
                      <SelectItem value="webm">WebM</SelectItem>
                      <SelectItem value="avi">AVI</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div className="space-y-4">
                <div className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    id="process-immediately"
                    checked={settings.processImmediately}
                    onChange={(e) => setSettings(prev => ({ ...prev, processImmediately: e.target.checked }))}
                    className="rounded"
                  />
                  <Label htmlFor="process-immediately">Process immediately after upload</Label>
                </div>

                <div className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    id="generate-thumbnails"
                    checked={settings.generateThumbnails}
                    onChange={(e) => setSettings(prev => ({ ...prev, generateThumbnails: e.target.checked }))}
                    className="rounded"
                  />
                  <Label htmlFor="generate-thumbnails">Generate thumbnails</Label>
                </div>

                <div className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    id="detect-scenes"
                    checked={settings.detectScenes}
                    onChange={(e) => setSettings(prev => ({ ...prev, detectScenes: e.target.checked }))}
                    className="rounded"
                  />
                  <Label htmlFor="detect-scenes">Detect scene changes</Label>
                </div>

                <div className="flex items-center space-x-2">
                  <input
                    type="checkbox"
                    id="extract-audio"
                    checked={settings.extractAudio}
                    onChange={(e) => setSettings(prev => ({ ...prev, extractAudio: e.target.checked }))}
                    className="rounded"
                  />
                  <Label htmlFor="extract-audio">Extract audio track</Label>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="queue" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Upload Queue</CardTitle>
              <CardDescription>
                Manage your video upload queue
              </CardDescription>
            </CardHeader>
            <CardContent>
              {files.length === 0 ? (
                <div className="text-center py-8">
                  <Upload className="h-12 w-12 mx-auto mb-4 text-gray-400" />
                  <p className="text-gray-600">No files in queue</p>
                </div>
              ) : (
                <ScrollArea className="h-96">
                  <div className="space-y-4">
                    {files.map((file) => (
                      <div key={file.id} className="flex items-center justify-between p-4 border rounded-lg">
                        <div className="flex items-center space-x-4 flex-1">
                          {getStatusIcon(file.status)}
                          <div className="flex-1 min-w-0">
                            <div className="font-medium truncate">{file.file.name}</div>
                            <div className="text-sm text-gray-600 flex items-center space-x-2">
                              <span>{file.metadata?.size}</span>
                              <span>•</span>
                              <span>{file.metadata?.type}</span>
                              {file.estimatedTime && (
                                <>
                                  <span>•</span>
                                  <span className="flex items-center">
                                    <Clock className="h-3 w-3 mr-1" />
                                    ~{file.estimatedTime} min
                                  </span>
                                </>
                              )}
                            </div>
                            {(file.status === 'uploading' || file.status === 'processing') && (
                              <div className="mt-2 space-y-1">
                                <Progress value={file.progress} className="h-2" />
                                <div className="flex justify-between text-xs text-gray-600">
                                  <span>
                                    {file.status === 'uploading' 
                                      ? `${formatFileSize(file.uploadedBytes || 0)} / ${formatFileSize(file.totalBytes || 0)}`
                                      : 'Processing video...'}
                                  </span>
                                  <span>{Math.round(file.progress)}%</span>
                                </div>
                              </div>
                            )}
                            {file.errorMessage && (
                              <Alert className="mt-2 py-2" variant="destructive">
                                <AlertCircle className="h-4 w-4" />
                                <AlertDescription className="text-sm">
                                  {file.errorMessage}
                                </AlertDescription>
                              </Alert>
                            )}
                          </div>
                        </div>
                        <div className="flex items-center space-x-2">
                          {getStatusBadge(file.status)}
                          {file.status === 'error' && (
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => retryUpload(file.id)}
                              title="Retry upload"
                            >
                              <RotateCcw className="h-4 w-4" />
                            </Button>
                          )}
                          {file.status === 'uploading' && file.resumable && (
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => pauseUpload(file.id)}
                              title="Pause upload"
                            >
                              <Pause className="h-4 w-4" />
                            </Button>
                          )}
                          {file.status === 'paused' && (
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => resumeUpload(file.id)}
                              title="Resume upload"
                            >
                              <Play className="h-4 w-4" />
                            </Button>
                          )}
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => removeFile(file.id)}
                            title="Remove file"
                          >
                            <X className="h-4 w-4" />
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                </ScrollArea>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}