export type Platform = "youtube" | "tiktok" | "instagram"
export type JobStatus = "pending" | "processing" | "completed" | "failed" | "cancelled"
export type Priority = "low" | "medium" | "high" | "urgent"
export type AISystemType =
  | "intake"
  | "clip_selection"
  | "face_emotion"
  | "transcription"
  | "pattern_recognition"
  | "audio_intelligence"
  | "visual_learning"
  | "quality_prediction"
  | "platform_intelligence"
  | "viral_intelligence"

export interface User {
  name: string
  email: string
  avatarUrl: string
}

export interface Job {
  id: string
  name: string
  status: JobStatus
  progress: number
  createdAt: string
  viralScore?: number
  stage?: string
}

export interface Clip {
  id: string
  title: string
  description?: string
  thumbnailUrl: string
  videoUrl?: string
  duration: string
  viralScore: number
  platform: Platform
  createdAt: string
  views?: number
  likes?: number
  shares?: number
  engagementRate?: number
}

export interface SystemHealth {
  database: "online" | "offline" | "degraded"
  gpu: "online" | "offline" | "degraded"
  ai_models: "online" | "offline" | "degraded"
  learning_system: "online" | "offline" | "degraded"
  connection: "connected" | "disconnected"
}

export interface VideoUploadForm {
  platform_target: Platform
  priority: Priority
  ai_systems: AISystemType[]
}

export interface DailyPerformance {
  date: string
  views: number
  viralScore: number
}

export interface PlatformPerformance {
  platform: Platform
  views: number
  color: string
}

export interface TopClip extends Clip {
  views: number
  engagementRate: number
}

export interface Pattern {
  id: string
  name: string
  description: string
  type: "Hook" | "Transition" | "Audio" | "Visual"
  effectiveness: number
  usageCount: number
  platforms: Platform[]
}

export interface BillingPlan {
  name: string
  price: string
  features: string[]
}

export interface ApiKey {
  id: string
  key: string
  createdAt: string
  lastUsed: string
}

export interface TeamMember {
  id: string
  name: string
  email: string
  avatarUrl: string
  role: "Owner" | "Admin" | "Editor"
}

export interface Collection {
  id: string
  name: string
  description: string
  clipCount: number
  thumbnailUrls: string[]
}

export interface ABTest {
  id: string
  name: string
  status: "running" | "completed"
  winner?: "A" | "B" | "Tie"
  clipA: Clip
  clipB: Clip
  startDate: string
  endDate?: string
}

export interface FunnelStep {
  name: string
  value: number
}

export interface CalendarEvent {
  id: string
  date: Date
  clip: Clip
  caption: string
  status: "scheduled" | "posted" | "failed"
  isSuggestion: boolean
}

export interface Competitor {
  id: string
  name: string
  handle: string
  platform: Platform
  avatarUrl: string
  followerCount: number
  avgEngagementRate: number
}

export interface ContentIdea {
  id: string
  title: string
  description: string
  patterns: string[]
  viralScorePrediction: number
}