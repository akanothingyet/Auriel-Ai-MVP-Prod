import React, { useState, useCallback, useRef, useEffect } from 'react'
import { Upload, Camera, Link, X, Pause, Play, FileVideo, AlertCircle, CheckCircle, Zap, Cpu, Clock, Database } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { cn } from '@/lib/utils'

interface ChunkInfo {
  chunkNumber: number
  size: number
  uploaded: boolean
  hash?: string
  retryCount: number
}

interface UploadFile {
  id: string
  file: File
  progress: number
  status: 'initializing' | 'uploading' | 'paused' | 'assembling' | 'completed' | 'error' | 'cancelled'
  speed: number // MB/s
  eta: number // seconds
  thumbnail?: string
  chunked: boolean
  chunks?: ChunkInfo[]
  uploadedChunks: number
  totalChunks: number
  sessionId?: string
  viralPotential?: number
  aiProcessingStatus?: 'pending' | 'analyzing' | 'completed'
  platformSuitability?: {
    tiktok: number
    youtube: number
    instagram: number
  }
}

interface VideoUploadZoneProps {
  onFileSelect: (files: File[]) => void
  acceptedFormats: string[]
  maxFileSize: number // bytes
  maxFiles: number
  className?: string
  enableBatchUpload?: boolean
  enableAIProcessing?: boolean
  trainingMode?: boolean
}

export function VideoUploadZone({
  onFileSelect,
  acceptedFormats = ['.mp4', '.mov', '.avi', '.mkv', '.webm'],
  maxFileSize = 10 * 1024 * 1024 * 1024, // 10GB
  maxFiles = 50, // Increased for batch training
  className,
  enableBatchUpload = true,
  enableAIProcessing = true,
  trainingMode = false
}: VideoUploadZoneProps) {
  const [isDragOver, setIsDragOver] = useState(false)
  const [uploadFiles, setUploadFiles] = useState<UploadFile[]>([])
  const [isRecording, setIsRecording] = useState(false)
  const [activeTab, setActiveTab] = useState('upload')
  const [batchMode, setBatchMode] = useState(false)
  const [wsConnection, setWsConnection] = useState<WebSocket | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const urlInputRef = useRef<HTMLInputElement>(null)
  const batchFileInputRef = useRef<HTMLInputElement>(null)

  // WebSocket connection for real-time updates
  useEffect(() => {
    if (enableAIProcessing) {
      const ws = new WebSocket('ws://localhost:3004/upload-progress')
      setWsConnection(ws)

      ws.onmessage = (event) => {
        const data = JSON.parse(event.data)
        if (data.type === 'upload_progress') {
          updateUploadProgress(data.uploadId, data.progress, data.status)
        } else if (data.type === 'ai_analysis') {
          updateAIAnalysis(data.uploadId, data.analysis)
        }
      }

      return () => {
        ws.close()
      }
    }
  }, [enableAIProcessing])

  const updateUploadProgress = useCallback((uploadId: string, progress: number, status: string) => {
    setUploadFiles(prev => prev.map(f => 
      f.sessionId === uploadId 
        ? { ...f, progress, status: status as any }
        : f
    ))
  }, [])

  const updateAIAnalysis = useCallback((uploadId: string, analysis: any) => {
    setUploadFiles(prev => prev.map(f => 
      f.sessionId === uploadId 
        ? { 
            ...f, 
            aiProcessingStatus: 'completed',
            viralPotential: analysis.viral_potential?.overall_score || 0,
            platformSuitability: analysis.viral_potential?.platform_suitability || {}
          }
        : f
    ))
  }, [])

  const formatFileSize = useCallback((bytes: number) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }, [])

  const formatTime = useCallback((seconds: number) => {
    const mins = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${mins}:${secs.toString().padStart(2, '0')}`
  }, [])

  const validateFile = useCallback((file: File) => {
    const extension = '.' + file.name.split('.').pop()?.toLowerCase()
    
    if (!acceptedFormats.includes(extension)) {
      return { valid: false, error: `Unsupported format. Accepted: ${acceptedFormats.join(', ')}` }
    }
    
    if (file.size > maxFileSize) {
      return { valid: false, error: `File too large. Max size: ${formatFileSize(maxFileSize)}` }
    }
    
    return { valid: true }
  }, [acceptedFormats, maxFileSize, formatFileSize])

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(true)
  }, [])

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(false)
  }, [])

  const initializeChunkedUpload = useCallback(async (file: File): Promise<string> => {
    const response = await fetch('/api/upload/initialize', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        filename: file.name,
        totalSize: file.size,
        contentType: file.type,
        userId: 'current-user' // Replace with actual user ID
      })
    })
    
    if (!response.ok) {
      throw new Error('Failed to initialize chunked upload')
    }
    
    const data = await response.json()
    return data.uploadId
  }, [])

  const uploadChunk = useCallback(async (
    sessionId: string, 
    chunkNumber: number, 
    chunkData: ArrayBuffer
  ): Promise<void> => {
    const formData = new FormData()
    formData.append('chunk', new Blob([chunkData]))
    formData.append('chunkNumber', chunkNumber.toString())
    
    const response = await fetch(`/api/upload/chunk/${sessionId}`, {
      method: 'POST',
      body: formData
    })
    
    if (!response.ok) {
      throw new Error(`Failed to upload chunk ${chunkNumber}`)
    }
  }, [])

  const processFileUpload = useCallback(async (file: File) => {
    const chunkSize = 10 * 1024 * 1024 // 10MB chunks
    const totalChunks = Math.ceil(file.size / chunkSize)
    const isLargeFile = file.size > 100 * 1024 * 1024 // >100MB uses chunked upload
    
    const uploadFile: UploadFile = {
      id: Math.random().toString(36).substr(2, 9),
      file,
      progress: 0,
      status: 'initializing',
      speed: 0,
      eta: 0,
      thumbnail: file.type.startsWith('video/') ? URL.createObjectURL(file) : undefined,
      chunked: isLargeFile,
      chunks: isLargeFile ? Array.from({ length: totalChunks }, (_, i) => ({
        chunkNumber: i,
        size: Math.min(chunkSize, file.size - i * chunkSize),
        uploaded: false,
        retryCount: 0
      })) : undefined,
      uploadedChunks: 0,
      totalChunks: isLargeFile ? totalChunks : 1,
      aiProcessingStatus: enableAIProcessing ? 'pending' : undefined
    }

    setUploadFiles(prev => [...prev, uploadFile])

    try {
      if (isLargeFile) {
        // Chunked upload for large files
        const sessionId = await initializeChunkedUpload(file)
        uploadFile.sessionId = sessionId
        uploadFile.status = 'uploading'

        // Upload chunks in parallel (max 3 concurrent uploads)
        const semaphore = new Array(Math.min(3, totalChunks)).fill(null)
        let uploadedChunks = 0
        const startTime = Date.now()

        await Promise.all(
          semaphore.map(async (_, index) => {
            for (let i = index; i < totalChunks; i += semaphore.length) {
              const start = i * chunkSize
              const end = Math.min(start + chunkSize, file.size)
              const chunkData = await file.slice(start, end).arrayBuffer()

              await uploadChunk(sessionId, i, chunkData)
              
              uploadedChunks++
              const progress = (uploadedChunks / totalChunks) * 100
              const elapsed = (Date.now() - startTime) / 1000
              const speed = (uploadedChunks * chunkSize) / (1024 * 1024) / elapsed
              const eta = ((totalChunks - uploadedChunks) * chunkSize) / (speed * 1024 * 1024)

              setUploadFiles(prev => prev.map(f => 
                f.id === uploadFile.id 
                  ? { 
                      ...f, 
                      progress, 
                      uploadedChunks, 
                      speed, 
                      eta,
                      chunks: f.chunks?.map(chunk => 
                        chunk.chunkNumber === i 
                          ? { ...chunk, uploaded: true }
                          : chunk
                      )
                    }
                  : f
              ))
            }
          })
        )

        // Mark as assembling
        setUploadFiles(prev => prev.map(f => 
          f.id === uploadFile.id ? { ...f, status: 'assembling' } : f
        ))

        // Wait for assembly completion (via WebSocket)
      } else {
        // Regular upload for smaller files
        const formData = new FormData()
        formData.append('file', file)
        
        const response = await fetch('/api/upload/single', {
          method: 'POST',
          body: formData
        })

        if (response.ok) {
          setUploadFiles(prev => prev.map(f => 
            f.id === uploadFile.id 
              ? { ...f, status: 'completed', progress: 100 }
              : f
          ))
        }
      }

      // Trigger AI processing if enabled
      if (enableAIProcessing && uploadFile.sessionId) {
        setUploadFiles(prev => prev.map(f => 
          f.id === uploadFile.id 
            ? { ...f, aiProcessingStatus: 'analyzing' }
            : f
        ))

        fetch('/api/ai/analyze-video', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ uploadId: uploadFile.sessionId })
        })
      }
    } catch (error) {
      setUploadFiles(prev => prev.map(f => 
        f.id === uploadFile.id 
          ? { ...f, status: 'error' }
          : f
      ))
    }
  }, [initializeChunkedUpload, uploadChunk, enableAIProcessing])

  const handleDrop = useCallback(async (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(false)
    
    const files = Array.from(e.dataTransfer.files).filter(file => 
      file.type.startsWith('video/') || validateFile(file).valid
    )
    
    if (files.length > 0) {
      onFileSelect(files)
      
      // Process each file for upload
      for (const file of files) {
        await processFileUpload(file)
      }
    }
  }, [onFileSelect, validateFile, processFileUpload])

  const handleFileSelect = useCallback(() => {
    fileInputRef.current?.click()
  }, [])

  const handleFileChange = useCallback(async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || [])
    if (files.length > 0) {
      onFileSelect(files)
      
      // Process each file for upload
      for (const file of files) {
        await processFileUpload(file)
      }
    }
  }, [onFileSelect, processFileUpload])

  const handleBatchUpload = useCallback(() => {
    batchFileInputRef.current?.click()
  }, [])

  const handleBatchFileChange = useCallback(async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || [])
    if (files.length > 0) {
      setBatchMode(true)
      onFileSelect(files)
      
      // Process files in batches of 5 for better performance
      const batchSize = 5
      for (let i = 0; i < files.length; i += batchSize) {
        const batch = files.slice(i, i + batchSize)
        await Promise.all(batch.map(file => processFileUpload(file)))
      }
      setBatchMode(false)
    }
  }, [onFileSelect, processFileUpload])

  const togglePause = useCallback((id: string) => {
    setUploadFiles(prev => prev.map(f => 
      f.id === id 
        ? { ...f, status: f.status === 'uploading' ? 'paused' : 'uploading' }
        : f
    ))
  }, [])

  const removeFile = useCallback((id: string) => {
    setUploadFiles(prev => prev.filter(f => f.id !== id))
  }, [])

  const handleCameraRecord = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true })
      setIsRecording(true)
      // Camera recording logic would go here
      console.log('Camera recording started', stream)
    } catch (error) {
      console.error('Camera access denied:', error)
    }
  }, [])

  const handleUrlImport = useCallback(() => {
    const url = urlInputRef.current?.value
    if (url) {
      // URL import logic would go here
      console.log('Importing from URL:', url)
    }
  }, [])

  return (
    <div className={cn('space-y-6', className)}>
      {/* Enhanced Navigation Tabs */}
      <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
        <TabsList className="grid w-full grid-cols-4 bg-slate-800/60 backdrop-blur-sm">
          <TabsTrigger value="upload" className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-blue-500 data-[state=active]:to-purple-500">
            <Upload className="h-4 w-4 mr-2" />
            Upload
          </TabsTrigger>
          {enableBatchUpload && (
            <TabsTrigger value="batch" className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-green-500 data-[state=active]:to-teal-500">
              <Database className="h-4 w-4 mr-2" />
              Batch
            </TabsTrigger>
          )}
          <TabsTrigger value="camera" className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-red-500 data-[state=active]:to-pink-500">
            <Camera className="h-4 w-4 mr-2" />
            Record
          </TabsTrigger>
          <TabsTrigger value="url" className="data-[state=active]:bg-gradient-to-r data-[state=active]:from-orange-500 data-[state=active]:to-yellow-500">
            <Link className="h-4 w-4 mr-2" />
            URL
          </TabsTrigger>
        </TabsList>

        {/* Single File Upload */}
        <TabsContent value="upload">
          <Card className="bg-slate-800/60 backdrop-blur-sm border-2 border-dashed border-slate-600 hover:border-blue-400 transition-colors">
            <CardContent className="p-8">
              <div
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                className={cn(
                  'flex flex-col items-center justify-center space-y-6 py-12 rounded-lg transition-all duration-300',
                  isDragOver && 'bg-blue-500/10 border-blue-400 scale-105'
                )}
              >
                <div className="relative">
                  <Upload className={cn(
                    'h-16 w-16 transition-all duration-300',
                    isDragOver ? 'text-blue-400 scale-110' : 'text-slate-400'
                  )} />
                  {isDragOver && (
                    <div className="absolute inset-0 bg-blue-400 rounded-full animate-ping opacity-25" />
                  )}
                </div>
                
                <div className="text-center space-y-2">
                  <h3 className="text-xl font-semibold text-white">
                    {isDragOver ? 'Drop your videos here!' : 'Upload Videos with AI Processing'}
                  </h3>
                  <p className="text-slate-400 max-w-md">
                    Supports up to {formatFileSize(maxFileSize)} files with chunked upload for reliability.
                    {enableAIProcessing && ' AI analysis and viral potential scoring included.'}
                  </p>
                  <div className="flex items-center justify-center gap-4 text-xs text-slate-500">
                    <div className="flex items-center gap-1">
                      <Zap className="h-3 w-3" />
                      Chunked Upload
                    </div>
                    {enableAIProcessing && (
                      <div className="flex items-center gap-1">
                        <Cpu className="h-3 w-3" />
                        AI Analysis
                      </div>
                    )}
                    <div className="flex items-center gap-1">
                      <Clock className="h-3 w-3" />
                      Real-time Progress
                    </div>
                  </div>
                </div>

                <Button 
                  onClick={handleFileSelect} 
                  className="bg-gradient-to-r from-blue-500 to-purple-500 hover:from-blue-600 hover:to-purple-600"
                  size="lg"
                >
                  <Upload className="h-5 w-5 mr-2" />
                  Select Videos
                </Button>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Batch Upload */}
        {enableBatchUpload && (
          <TabsContent value="batch">
            <Card className="bg-slate-800/60 backdrop-blur-sm border-2 border-dashed border-green-600 hover:border-green-400 transition-colors">
              <CardContent className="p-8">
                <div className="flex flex-col items-center justify-center space-y-6 py-12 rounded-lg">
                  <div className="relative">
                    <Database className="h-16 w-16 text-green-400" />
                  </div>
                  
                  <div className="text-center space-y-2">
                    <h3 className="text-xl font-semibold text-white">
                      {trainingMode ? 'Training Dataset Upload' : 'Batch Video Processing'}
                    </h3>
                    <p className="text-slate-400 max-w-md">
                      Upload multiple videos simultaneously for {trainingMode ? 'model training' : 'batch processing'}.
                      Optimized for daily operations with up to {maxFiles} files.
                    </p>
                    <div className="flex items-center justify-center gap-4 text-xs text-slate-500">
                      <div className="flex items-center gap-1">
                        <Database className="h-3 w-3" />
                        Batch Processing
                      </div>
                      <div className="flex items-center gap-1">
                        <Cpu className="h-3 w-3" />
                        Parallel Upload
                      </div>
                      <div className="flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        Queue Management
                      </div>
                    </div>
                  </div>

                  <Button 
                    onClick={handleBatchUpload} 
                    className="bg-gradient-to-r from-green-500 to-teal-500 hover:from-green-600 hover:to-teal-600"
                    size="lg"
                    disabled={batchMode}
                  >
                    <Database className="h-5 w-5 mr-2" />
                    {batchMode ? 'Processing Batch...' : 'Select Multiple Videos'}
                  </Button>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        )}

        {/* Camera Recording */}
        <TabsContent value="camera">
          <Card className="bg-slate-800/60 backdrop-blur-sm border-2 border-dashed border-red-600 hover:border-red-400 transition-colors">
            <CardContent className="p-8">
              <div className="flex flex-col items-center justify-center space-y-6 py-12 rounded-lg">
                <div className="relative">
                  <Camera className="h-16 w-16 text-red-400" />
                  {isRecording && (
                    <div className="absolute -top-1 -right-1 h-4 w-4 bg-red-500 rounded-full animate-pulse" />
                  )}
                </div>
                
                <div className="text-center space-y-2">
                  <h3 className="text-xl font-semibold text-white">
                    Record Video Content
                  </h3>
                  <p className="text-slate-400 max-w-md">
                    Record directly from your camera with real-time preview and instant processing.
                  </p>
                </div>

                <Button 
                  onClick={handleCameraRecord} 
                  className="bg-gradient-to-r from-red-500 to-pink-500 hover:from-red-600 hover:to-pink-600"
                  size="lg"
                >
                  <Camera className="h-5 w-5 mr-2" />
                  {isRecording ? 'Stop Recording' : 'Start Recording'}
                </Button>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* URL Import */}
        <TabsContent value="url">
          <Card className="bg-slate-800/60 backdrop-blur-sm border-2 border-dashed border-orange-600 hover:border-orange-400 transition-colors">
            <CardContent className="p-8">
              <div className="flex flex-col items-center justify-center space-y-6 py-12 rounded-lg">
                <div className="relative">
                  <Link className="h-16 w-16 text-orange-400" />
                </div>
                
                <div className="text-center space-y-2">
                  <h3 className="text-xl font-semibold text-white">
                    Import from URL
                  </h3>
                  <p className="text-slate-400 max-w-md">
                    Import videos directly from URLs including YouTube, Vimeo, and direct video links.
                  </p>
                </div>

                <div className="flex gap-2 w-full max-w-md">
                  <input
                    ref={urlInputRef}
                    type="url"
                    placeholder="https://youtube.com/watch?v=..."
                    className="flex-1 px-4 py-2 bg-slate-700 border border-slate-600 rounded-md text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-orange-500 focus:border-transparent"
                  />
                  <Button 
                    onClick={handleUrlImport}
                    className="bg-gradient-to-r from-orange-500 to-yellow-500 hover:from-orange-600 hover:to-yellow-600"
                  >
                    <Link className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Enhanced Upload Queue */}
      {uploadFiles.length > 0 && (
        <Card className="bg-slate-800/60 backdrop-blur-sm border border-slate-700">
          <CardContent className="p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-white">Processing Queue</h3>
              <div className="flex items-center gap-2">
                <Badge variant="outline" className="border-blue-400 text-blue-300">
                  {uploadFiles.filter(f => f.status === 'uploading').length} uploading
                </Badge>
                {enableAIProcessing && (
                  <Badge variant="outline" className="border-purple-400 text-purple-300">
                    {uploadFiles.filter(f => f.aiProcessingStatus === 'analyzing').length} analyzing
                  </Badge>
                )}
                <Badge variant="outline" className="border-green-400 text-green-300">
                  {uploadFiles.filter(f => f.status === 'completed').length} completed
                </Badge>
              </div>
            </div>
            
            <div className="space-y-4">
              {uploadFiles.map((uploadFile) => (
                <Card key={uploadFile.id} className="bg-slate-700/50 border-slate-600 hover:bg-slate-700/70 transition-colors">
                  <CardContent className="p-4">
                    <div className="space-y-4">
                      {/* Header Row */}
                      <div className="flex items-center gap-4">
                        {/* Enhanced Thumbnail */}
                        <div className="relative">
                          {uploadFile.thumbnail ? (
                            <img 
                              src={uploadFile.thumbnail} 
                              alt="Video thumbnail"
                              className="w-20 h-14 object-cover rounded bg-slate-600"
                            />
                          ) : (
                            <div className="w-20 h-14 bg-slate-600 rounded flex items-center justify-center">
                              <FileVideo className="h-8 w-8 text-slate-400" />
                            </div>
                          )}
                          
                          {/* Status Indicators */}
                          {uploadFile.status === 'completed' && (
                            <CheckCircle className="absolute -top-1 -right-1 h-5 w-5 text-green-400 bg-slate-800 rounded-full" />
                          )}
                          {uploadFile.status === 'error' && (
                            <AlertCircle className="absolute -top-1 -right-1 h-5 w-5 text-red-400 bg-slate-800 rounded-full" />
                          )}
                          {uploadFile.chunked && (
                            <Badge className="absolute -bottom-1 -right-1 text-xs bg-blue-600 hover:bg-blue-600">
                              <Zap className="h-3 w-3 mr-1" />
                              Chunked
                            </Badge>
                          )}
                        </div>
                        
                        {/* File Info */}
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center justify-between mb-2">
                            <h4 className="text-sm font-medium text-white truncate pr-2">
                              {uploadFile.file.name}
                            </h4>
                            <div className="flex items-center gap-2">
                              <span className="text-sm text-slate-300">
                                {uploadFile.progress.toFixed(0)}%
                              </span>
                              {uploadFile.chunked && (
                                <span className="text-xs text-slate-500">
                                  {uploadFile.uploadedChunks}/{uploadFile.totalChunks} chunks
                                </span>
                              )}
                            </div>
                          </div>
                          
                          {/* Upload Progress */}
                          <Progress 
                            value={uploadFile.progress} 
                            className="h-2 mb-2 [&>div]:bg-gradient-to-r [&>div]:from-blue-500 [&>div]:to-purple-500"
                          />
                          
                          {/* Status and Metrics */}
                          <div className="flex items-center justify-between text-xs">
                            <div className="flex items-center gap-4 text-slate-400">
                              <span>Size: {formatFileSize(uploadFile.file.size)}</span>
                              {uploadFile.speed > 0 && (
                                <span>Speed: {uploadFile.speed.toFixed(1)} MB/s</span>
                              )}
                              {uploadFile.status === 'uploading' && uploadFile.eta > 0 && (
                                <span>ETA: {formatTime(uploadFile.eta)}</span>
                              )}
                            </div>
                            
                            <div className="flex items-center gap-2">
                              {/* Status Badge */}
                              <Badge 
                                variant="outline" 
                                className={cn(
                                  "text-xs",
                                  uploadFile.status === 'completed' && "border-green-400 text-green-300",
                                  uploadFile.status === 'uploading' && "border-blue-400 text-blue-300",
                                  uploadFile.status === 'paused' && "border-yellow-400 text-yellow-300",
                                  uploadFile.status === 'error' && "border-red-400 text-red-300",
                                  uploadFile.status === 'assembling' && "border-purple-400 text-purple-300"
                                )}
                              >
                                {uploadFile.status}
                              </Badge>
                            </div>
                          </div>
                        </div>
                        
                        {/* Controls */}
                        <div className="flex gap-2">
                          {uploadFile.status === 'uploading' && (
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() => togglePause(uploadFile.id)}
                              className="h-8 w-8 p-0 text-slate-400 hover:text-white"
                            >
                              <Pause className="h-4 w-4" />
                            </Button>
                          )}
                          {uploadFile.status === 'paused' && (
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() => togglePause(uploadFile.id)}
                              className="h-8 w-8 p-0 text-slate-400 hover:text-white"
                            >
                              <Play className="h-4 w-4" />
                            </Button>
                          )}
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => removeFile(uploadFile.id)}
                            className="h-8 w-8 p-0 text-slate-400 hover:text-red-400"
                          >
                            <X className="h-4 w-4" />
                          </Button>
                        </div>
                      </div>

                      {/* AI Processing & Analytics Section */}
                      {enableAIProcessing && uploadFile.aiProcessingStatus && (
                        <div className="border-t border-slate-600 pt-4">
                          <div className="flex items-center justify-between mb-3">
                            <h5 className="text-sm font-medium text-white flex items-center gap-2">
                              <Cpu className="h-4 w-4 text-purple-400" />
                              AI Analysis
                            </h5>
                            <Badge 
                              variant="outline" 
                              className={cn(
                                "text-xs",
                                uploadFile.aiProcessingStatus === 'completed' && "border-green-400 text-green-300",
                                uploadFile.aiProcessingStatus === 'analyzing' && "border-purple-400 text-purple-300 animate-pulse",
                                uploadFile.aiProcessingStatus === 'pending' && "border-yellow-400 text-yellow-300"
                              )}
                            >
                              {uploadFile.aiProcessingStatus}
                            </Badge>
                          </div>

                          {/* Viral Potential & Platform Suitability */}
                          {uploadFile.aiProcessingStatus === 'completed' && uploadFile.viralPotential !== undefined && (
                            <div className="grid grid-cols-2 gap-4">
                              {/* Viral Potential Score */}
                              <div className="space-y-2">
                                <div className="flex items-center justify-between">
                                  <span className="text-xs text-slate-400">Viral Potential</span>
                                  <span className="text-xs font-medium text-white">
                                    {(uploadFile.viralPotential * 100).toFixed(0)}%
                                  </span>
                                </div>
                                <Progress 
                                  value={uploadFile.viralPotential * 100} 
                                  className="h-1 [&>div]:bg-gradient-to-r [&>div]:from-pink-500 [&>div]:to-orange-500"
                                />
                              </div>

                              {/* Platform Suitability */}
                              <div className="space-y-1">
                                <span className="text-xs text-slate-400 block">Platform Fit</span>
                                <div className="flex gap-2">
                                  {uploadFile.platformSuitability && Object.entries(uploadFile.platformSuitability).map(([platform, score]) => (
                                    <Badge 
                                      key={platform}
                                      variant="outline" 
                                      className={cn(
                                        "text-xs px-2 py-1",
                                        score > 0.8 && "border-green-400 text-green-300",
                                        score > 0.6 && score <= 0.8 && "border-yellow-400 text-yellow-300",
                                        score <= 0.6 && "border-red-400 text-red-300"
                                      )}
                                    >
                                      {platform}: {(score * 100).toFixed(0)}%
                                    </Badge>
                                  ))}
                                </div>
                              </div>
                            </div>
                          )}

                          {uploadFile.aiProcessingStatus === 'analyzing' && (
                            <div className="flex items-center gap-2 text-sm text-slate-400">
                              <Cpu className="h-4 w-4 animate-pulse" />
                              Running 52 AI systems analysis...
                            </div>
                          )}
                        </div>
                      )}

                      {/* Chunked Upload Details */}
                      {uploadFile.chunked && uploadFile.chunks && uploadFile.status === 'uploading' && (
                        <div className="border-t border-slate-600 pt-4">
                          <div className="flex items-center justify-between mb-2">
                            <h5 className="text-sm font-medium text-white flex items-center gap-2">
                              <Zap className="h-4 w-4 text-blue-400" />
                              Chunk Progress
                            </h5>
                            <span className="text-xs text-slate-400">
                              {uploadFile.uploadedChunks} / {uploadFile.totalChunks} completed
                            </span>
                          </div>
                          <div className="grid grid-cols-10 gap-1">
                            {uploadFile.chunks.slice(0, 20).map((chunk) => (
                              <div
                                key={chunk.chunkNumber}
                                className={cn(
                                  "h-2 rounded-sm",
                                  chunk.uploaded ? "bg-green-500" : "bg-slate-600"
                                )}
                                title={`Chunk ${chunk.chunkNumber}: ${chunk.uploaded ? 'Uploaded' : 'Pending'}`}
                              />
                            ))}
                            {uploadFile.chunks.length > 20 && (
                              <div className="text-xs text-slate-400 col-span-10 text-center mt-1">
                                +{uploadFile.chunks.length - 20} more chunks
                              </div>
                            )}
                          </div>
                        </div>
                      )}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Hidden File Inputs */}
      <input
        ref={fileInputRef}
        type="file"
        multiple
        accept={acceptedFormats.join(',')}
        onChange={handleFileChange}
        className="hidden"
      />
      
      {enableBatchUpload && (
        <input
          ref={batchFileInputRef}
          type="file"
          multiple
          accept={acceptedFormats.join(',')}
          onChange={handleBatchFileChange}
          className="hidden"
          webkitdirectory=""
          directory=""
        />
      )}
    </div>
  )
}