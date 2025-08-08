import React, { useState, useCallback, useEffect } from 'react'
import { 
  Settings, 
  Smartphone, 
  Monitor, 
  Video, 
  Music, 
  Palette, 
  Zap, 
  Target, 
  TrendingUp,
  Play,
  Download,
  Clock,
  CheckCircle,
  AlertTriangle,
  Info,
  Sparkles
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Slider } from '@/components/ui/slider'
import { Switch } from '@/components/ui/switch'
import { Label } from '@/components/ui/label'
import { cn } from '@/lib/utils'

interface PlatformPreset {
  id: string
  name: string
  icon: string
  color: string
  settings: {
    resolution: { width: number; height: number }
    aspectRatio: string
    fps: number
    bitrate: string
    maxBitrate: string
    codec: string
    audioCodec: string
    preset: string
    duration: {
      min: number
      max: number
      optimal: number
    }
  }
  optimizations: {
    id: string
    name: string
    description: string
    enabled: boolean
    impact: 'low' | 'medium' | 'high'
  }[]
  features: {
    captions: boolean
    thumbnails: boolean
    chapters: boolean
    endScreens: boolean
    hashtags: boolean
  }
  marketingTips: string[]
  viralFactors: {
    factor: string
    weight: number
    description: string
  }[]
}

interface PlatformOptimizationControlsProps {
  selectedClips: string[]
  onOptimizationStart: (platform: string, settings: any) => void
  onPreviewGenerate: (platform: string) => void
  className?: string
}

const platformPresets: PlatformPreset[] = [
  {
    id: 'tiktok',
    name: 'TikTok',
    icon: '🎵',
    color: 'from-pink-500 to-red-500',
    settings: {
      resolution: { width: 1080, height: 1920 },
      aspectRatio: '9:16',
      fps: 30,
      bitrate: '4M',
      maxBitrate: '6M',
      codec: 'h264_nvenc',
      audioCodec: 'aac',
      preset: 'veryfast',
      duration: { min: 3, max: 60, optimal: 15 }
    },
    optimizations: [
      { id: 'hook_optimization', name: 'Hook in First 3 Seconds', description: 'Optimize opening for immediate engagement', enabled: true, impact: 'high' },
      { id: 'vertical_framing', name: 'Vertical Framing', description: 'Optimize composition for 9:16 aspect ratio', enabled: true, impact: 'high' },
      { id: 'trending_audio', name: 'Trending Audio Sync', description: 'Sync with trending audio patterns', enabled: true, impact: 'medium' },
      { id: 'face_focus', name: 'Face-Centered Composition', description: 'Ensure faces are prominently featured', enabled: true, impact: 'medium' },
      { id: 'quick_cuts', name: 'Quick Cut Pacing', description: 'Optimize for short attention spans', enabled: false, impact: 'medium' }
    ],
    features: {
      captions: true,
      thumbnails: false,
      chapters: false,
      endScreens: false,
      hashtags: true
    },
    marketingTips: [
      'Use trending hashtags relevant to your content',
      'Post during peak hours (6-10 PM EST)',
      'Engage with comments quickly for better reach',
      'Create a strong hook in the first 3 seconds'
    ],
    viralFactors: [
      { factor: 'Trending Audio', weight: 0.25, description: 'Using popular or trending sounds' },
      { factor: 'Quick Engagement', weight: 0.3, description: 'Hook viewers in first 3 seconds' },
      { factor: 'Visual Appeal', weight: 0.2, description: 'High-quality, eye-catching visuals' },
      { factor: 'Relatability', weight: 0.25, description: 'Content that resonates with audience' }
    ]
  },
  {
    id: 'youtube',
    name: 'YouTube Shorts',
    icon: '📹',
    color: 'from-red-600 to-red-500',
    settings: {
      resolution: { width: 1080, height: 1920 },
      aspectRatio: '9:16',
      fps: 30,
      bitrate: '6M',
      maxBitrate: '10M',
      codec: 'h264_nvenc',
      audioCodec: 'aac',
      preset: 'faster',
      duration: { min: 15, max: 60, optimal: 30 }
    },
    optimizations: [
      { id: 'title_optimization', name: 'SEO Title Optimization', description: 'Optimize titles for YouTube search', enabled: true, impact: 'high' },
      { id: 'thumbnail_generation', name: 'Thumbnail Generation', description: 'Create eye-catching thumbnails', enabled: true, impact: 'high' },
      { id: 'description_seo', name: 'Description SEO', description: 'Optimize descriptions with keywords', enabled: true, impact: 'medium' },
      { id: 'end_screen', name: 'End Screen Elements', description: 'Add subscribe and related video prompts', enabled: false, impact: 'medium' }
    ],
    features: {
      captions: true,
      thumbnails: true,
      chapters: false,
      endScreens: true,
      hashtags: true
    },
    marketingTips: [
      'Use eye-catching thumbnails with high contrast',
      'Include keywords in title and description',
      'Add relevant hashtags (3-5 maximum)',
      'Create compelling titles under 60 characters'
    ],
    viralFactors: [
      { factor: 'Click-through Rate', weight: 0.3, description: 'Thumbnail and title effectiveness' },
      { factor: 'Retention Rate', weight: 0.4, description: 'How long viewers stay engaged' },
      { factor: 'SEO Optimization', weight: 0.2, description: 'Searchability and discoverability' },
      { factor: 'Engagement', weight: 0.1, description: 'Likes, comments, and shares' }
    ]
  },
  {
    id: 'instagram',
    name: 'Instagram Reels',
    icon: '📸',
    color: 'from-purple-600 to-pink-500',
    settings: {
      resolution: { width: 1080, height: 1920 },
      aspectRatio: '9:16',
      fps: 30,
      bitrate: '4M',
      maxBitrate: '7M',
      codec: 'h264_nvenc',
      audioCodec: 'aac',
      preset: 'fast',
      duration: { min: 3, max: 90, optimal: 30 }
    },
    optimizations: [
      { id: 'aesthetic_filters', name: 'Aesthetic Filters', description: 'Apply Instagram-style visual filters', enabled: true, impact: 'medium' },
      { id: 'story_structure', name: 'Story Structure', description: 'Optimize narrative flow for Reels', enabled: true, impact: 'high' },
      { id: 'music_sync', name: 'Music Synchronization', description: 'Sync cuts with beat drops', enabled: true, impact: 'high' },
      { id: 'text_overlays', name: 'Text Overlay Optimization', description: 'Add engaging text overlays', enabled: false, impact: 'medium' }
    ],
    features: {
      captions: true,
      thumbnails: true,
      chapters: false,
      endScreens: false,
      hashtags: true
    },
    marketingTips: [
      'Use trending Instagram audio and music',
      'Post consistently at optimal times',
      'Engage with your audience in comments',
      'Use relevant hashtags and location tags'
    ],
    viralFactors: [
      { factor: 'Visual Aesthetics', weight: 0.35, description: 'Instagram-style visual appeal' },
      { factor: 'Music Integration', weight: 0.25, description: 'Trending audio and music sync' },
      { factor: 'Storytelling', weight: 0.25, description: 'Compelling narrative structure' },
      { factor: 'Hashtag Strategy', weight: 0.15, description: 'Effective hashtag usage' }
    ]
  }
]

export function PlatformOptimizationControls({
  selectedClips = [],
  onOptimizationStart,
  onPreviewGenerate,
  className
}: PlatformOptimizationControlsProps) {
  const [selectedPlatform, setSelectedPlatform] = useState<string>('tiktok')
  const [optimizationSettings, setOptimizationSettings] = useState<Record<string, any>>({})
  const [isOptimizing, setIsOptimizing] = useState(false)
  const [optimizationProgress, setOptimizationProgress] = useState(0)
  const [previewGenerated, setPreviewGenerated] = useState(false)
  
  const currentPreset = platformPresets.find(p => p.id === selectedPlatform) || platformPresets[0]

  // Initialize settings from current preset
  useEffect(() => {
    const preset = platformPresets.find(p => p.id === selectedPlatform)
    if (preset) {
      const settings = {
        ...preset.settings,
        optimizations: preset.optimizations.reduce((acc, opt) => ({
          ...acc,
          [opt.id]: opt.enabled
        }), {})
      }
      setOptimizationSettings(settings)
    }
  }, [selectedPlatform])

  const handleOptimizationToggle = useCallback((optimizationId: string, enabled: boolean) => {
    setOptimizationSettings(prev => ({
      ...prev,
      optimizations: {
        ...prev.optimizations,
        [optimizationId]: enabled
      }
    }))
  }, [])

  const handleStartOptimization = useCallback(async () => {
    setIsOptimizing(true)
    setOptimizationProgress(0)
    
    try {
      // Simulate optimization progress
      const interval = setInterval(() => {
        setOptimizationProgress(prev => {
          if (prev >= 100) {
            clearInterval(interval)
            setIsOptimizing(false)
            return 100
          }
          return prev + Math.random() * 15
        })
      }, 500)

      await onOptimizationStart?.(selectedPlatform, optimizationSettings)
    } catch (error) {
      setIsOptimizing(false)
      console.error('Optimization failed:', error)
    }
  }, [selectedPlatform, optimizationSettings, onOptimizationStart])

  const handleGeneratePreview = useCallback(async () => {
    try {
      await onPreviewGenerate?.(selectedPlatform)
      setPreviewGenerated(true)
    } catch (error) {
      console.error('Preview generation failed:', error)
    }
  }, [selectedPlatform, onPreviewGenerate])

  const getOptimizationImpactColor = (impact: string) => {
    switch (impact) {
      case 'high': return 'text-red-400 bg-red-400/10'
      case 'medium': return 'text-yellow-400 bg-yellow-400/10'
      case 'low': return 'text-green-400 bg-green-400/10'
      default: return 'text-slate-400 bg-slate-400/10'
    }
  }

  return (
    <div className={cn('space-y-6', className)}>
      {/* Platform Selection */}
      <Card className="bg-slate-800/60 backdrop-blur-sm border-slate-700">
        <CardHeader>
          <CardTitle className="text-white flex items-center gap-2">
            <Target className="h-5 w-5 text-blue-400" />
            Platform Optimization
          </CardTitle>
          <p className="text-slate-400">
            Optimize {selectedClips.length} selected clips for specific platforms
          </p>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            {platformPresets.map((platform) => (
              <Card
                key={platform.id}
                className={cn(
                  'cursor-pointer transition-all duration-300 hover:scale-105',
                  selectedPlatform === platform.id 
                    ? 'border-blue-400 shadow-lg shadow-blue-400/20 bg-blue-400/5' 
                    : 'border-slate-600 hover:border-slate-500'
                )}
                onClick={() => setSelectedPlatform(platform.id)}
              >
                <CardContent className="p-4 text-center">
                  <div className="text-3xl mb-2">{platform.icon}</div>
                  <h3 className="font-semibold text-white mb-1">{platform.name}</h3>
                  <p className="text-xs text-slate-400">
                    {platform.settings.aspectRatio} • {platform.settings.duration.optimal}s optimal
                  </p>
                  <Badge 
                    className={cn(
                      'mt-2 text-white',
                      `bg-gradient-to-r ${platform.color}`
                    )}
                  >
                    {selectedPlatform === platform.id ? 'Selected' : 'Select'}
                  </Badge>
                </CardContent>
              </Card>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Platform-Specific Settings */}
      <Tabs defaultValue="settings" className="w-full">
        <TabsList className="grid w-full grid-cols-4 bg-slate-800/60">
          <TabsTrigger value="settings">Settings</TabsTrigger>
          <TabsTrigger value="optimizations">Optimizations</TabsTrigger>
          <TabsTrigger value="viral">Viral Factors</TabsTrigger>
          <TabsTrigger value="marketing">Marketing</TabsTrigger>
        </TabsList>

        {/* Technical Settings */}
        <TabsContent value="settings">
          <Card className="bg-slate-800/60 backdrop-blur-sm border-slate-700">
            <CardHeader>
              <CardTitle className="text-white flex items-center gap-2">
                <Settings className="h-5 w-5 text-blue-400" />
                Technical Settings for {currentPreset.name}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Video Settings */}
                <div className="space-y-4">
                  <h3 className="text-white font-medium flex items-center gap-2">
                    <Video className="h-4 w-4 text-green-400" />
                    Video Settings
                  </h3>
                  
                  <div className="space-y-3 text-sm">
                    <div className="flex justify-between items-center">
                      <span className="text-slate-400">Resolution</span>
                      <span className="text-white">
                        {currentPreset.settings.resolution.width}x{currentPreset.settings.resolution.height}
                      </span>
                    </div>
                    
                    <div className="flex justify-between items-center">
                      <span className="text-slate-400">Aspect Ratio</span>
                      <Badge variant="outline" className="border-blue-400 text-blue-300">
                        {currentPreset.settings.aspectRatio}
                      </Badge>
                    </div>
                    
                    <div className="flex justify-between items-center">
                      <span className="text-slate-400">Frame Rate</span>
                      <span className="text-white">{currentPreset.settings.fps} fps</span>
                    </div>
                    
                    <div className="flex justify-between items-center">
                      <span className="text-slate-400">Bitrate</span>
                      <span className="text-white">{currentPreset.settings.bitrate}</span>
                    </div>
                  </div>
                </div>

                {/* Audio Settings */}
                <div className="space-y-4">
                  <h3 className="text-white font-medium flex items-center gap-2">
                    <Music className="h-4 w-4 text-purple-400" />
                    Audio Settings
                  </h3>
                  
                  <div className="space-y-3 text-sm">
                    <div className="flex justify-between items-center">
                      <span className="text-slate-400">Codec</span>
                      <span className="text-white">{currentPreset.settings.audioCodec.toUpperCase()}</span>
                    </div>
                    
                    <div className="flex justify-between items-center">
                      <span className="text-slate-400">Quality</span>
                      <Badge variant="outline" className="border-green-400 text-green-300">
                        High
                      </Badge>
                    </div>
                  </div>
                </div>
              </div>

              {/* Duration Settings */}
              <div className="space-y-4">
                <h3 className="text-white font-medium flex items-center gap-2">
                  <Clock className="h-4 w-4 text-orange-400" />
                  Duration Guidelines
                </h3>
                
                <div className="bg-slate-700/30 rounded-lg p-4">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm text-slate-400">Optimal Duration</span>
                    <span className="text-white font-medium">{currentPreset.settings.duration.optimal}s</span>
                  </div>
                  <div className="relative">
                    <div className="flex justify-between text-xs text-slate-500 mb-1">
                      <span>Min: {currentPreset.settings.duration.min}s</span>
                      <span>Max: {currentPreset.settings.duration.max}s</span>
                    </div>
                    <div className="w-full bg-slate-600 rounded-full h-2">
                      <div 
                        className="bg-gradient-to-r from-green-500 to-blue-500 h-2 rounded-full"
                        style={{ 
                          width: `${(currentPreset.settings.duration.optimal / currentPreset.settings.duration.max) * 100}%` 
                        }}
                      />
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* AI Optimizations */}
        <TabsContent value="optimizations">
          <Card className="bg-slate-800/60 backdrop-blur-sm border-slate-700">
            <CardHeader>
              <CardTitle className="text-white flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-purple-400" />
                AI-Powered Optimizations
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {currentPreset.optimizations.map((optimization) => (
                <div key={optimization.id} className="flex items-center justify-between p-4 bg-slate-700/30 rounded-lg">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-1">
                      <Switch
                        checked={optimizationSettings.optimizations?.[optimization.id] ?? optimization.enabled}
                        onCheckedChange={(checked) => handleOptimizationToggle(optimization.id, checked)}
                      />
                      <h4 className="text-white font-medium">{optimization.name}</h4>
                      <Badge className={cn('text-xs', getOptimizationImpactColor(optimization.impact))}>
                        {optimization.impact} impact
                      </Badge>
                    </div>
                    <p className="text-sm text-slate-400 ml-11">{optimization.description}</p>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Viral Factors */}
        <TabsContent value="viral">
          <Card className="bg-slate-800/60 backdrop-blur-sm border-slate-700">
            <CardHeader>
              <CardTitle className="text-white flex items-center gap-2">
                <TrendingUp className="h-5 w-5 text-red-400" />
                Viral Success Factors
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {currentPreset.viralFactors.map((factor, index) => (
                <div key={index} className="p-4 bg-slate-700/30 rounded-lg">
                  <div className="flex items-center justify-between mb-2">
                    <h4 className="text-white font-medium">{factor.factor}</h4>
                    <Badge variant="outline" className="border-red-400 text-red-300">
                      {Math.round(factor.weight * 100)}% weight
                    </Badge>
                  </div>
                  <p className="text-sm text-slate-400">{factor.description}</p>
                  <div className="mt-2">
                    <Progress 
                      value={factor.weight * 100} 
                      className="h-2 [&>div]:bg-gradient-to-r [&>div]:from-red-500 [&>div]:to-orange-500"
                    />
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Marketing Tips */}
        <TabsContent value="marketing">
          <Card className="bg-slate-800/60 backdrop-blur-sm border-slate-700">
            <CardHeader>
              <CardTitle className="text-white flex items-center gap-2">
                <Zap className="h-5 w-5 text-yellow-400" />
                Marketing Tips for {currentPreset.name}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {currentPreset.marketingTips.map((tip, index) => (
                <div key={index} className="flex items-start gap-3 p-3 bg-slate-700/30 rounded-lg">
                  <Info className="h-4 w-4 text-blue-400 mt-0.5 flex-shrink-0" />
                  <p className="text-sm text-slate-300">{tip}</p>
                </div>
              ))}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Action Buttons */}
      <Card className="bg-slate-800/60 backdrop-blur-sm border-slate-700">
        <CardContent className="p-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <span className="text-white font-medium">
                Ready to optimize {selectedClips.length} clips for {currentPreset.name}
              </span>
              {optimizationProgress > 0 && optimizationProgress < 100 && (
                <div className="flex items-center gap-2">
                  <Progress value={optimizationProgress} className="w-32 h-2" />
                  <span className="text-sm text-slate-400">{Math.round(optimizationProgress)}%</span>
                </div>
              )}
            </div>
            
            <div className="flex gap-3">
              <Button 
                variant="outline"
                onClick={handleGeneratePreview}
                disabled={selectedClips.length === 0 || isOptimizing}
                className="border-slate-600 text-slate-300 hover:bg-slate-700"
              >
                <Play className="h-4 w-4 mr-2" />
                Generate Preview
              </Button>
              <Button 
                onClick={handleStartOptimization}
                disabled={selectedClips.length === 0 || isOptimizing}
                className={cn(
                  'text-white',
                  `bg-gradient-to-r ${currentPreset.color} hover:opacity-90`
                )}
              >
                {isOptimizing ? (
                  <>
                    <Sparkles className="h-4 w-4 mr-2 animate-spin" />
                    Optimizing...
                  </>
                ) : (
                  <>
                    <Download className="h-4 w-4 mr-2" />
                    Start Optimization
                  </>
                )}
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}