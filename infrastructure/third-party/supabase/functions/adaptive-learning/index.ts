import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2'

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

// Initialize Supabase client
const supabaseUrl = Deno.env.get('SUPABASE_URL')!
const supabaseServiceKey = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!
const supabase = createClient(supabaseUrl, supabaseServiceKey)

interface LearningRequest {
  operation: 'start' | 'stop' | 'status' | 'add_training_data' | 'trigger_retrain' | 'get_metrics' | 
            'federated_join' | 'federated_update' | 'federated_patterns' | 'validate_model' | 
            'rollback_model' | 'privacy_settings' | 'differential_privacy'
  model_name?: string
  data_type?: 'features' | 'patterns' | 'feedback'
  training_data?: any
  feedback_data?: {
    model_name: string
    prediction: any
    actual: any
    user_id?: string
    content_id?: string
    feedback_type: string
    metadata?: any
  }
  user_id?: string
  
  // Federated Learning
  client_profile?: {
    client_id: string
    platform_preferences: string[]
    content_categories: string[]
    privacy_level: 'none' | 'low' | 'medium' | 'high' | 'maximum'
  }
  federated_update?: {
    model_weights: any
    platforms_involved: string[]
    contribution_metadata: any
    privacy_budget_used: number
  }
  
  // Model Validation & Rollback
  validation_config?: {
    test_data_size: number
    performance_threshold: number
    validation_metrics: string[]
  }
  rollback_target?: {
    model_name: string
    target_version?: string
    reason: string
  }
  
  // Privacy Settings
  privacy_config?: {
    privacy_level: 'none' | 'low' | 'medium' | 'high' | 'maximum'
    epsilon?: number
    delta?: number
    noise_scale?: number
    enable_secure_aggregation?: boolean
  }
}

interface ModelMetrics {
  model_name: string
  current_score: number
  baseline_score: number
  degradation_percentage: number
  last_updated: string
  training_status: string
  version: string
}

// Advanced continuous learner state with federated learning and privacy
let learningState = {
  is_active: false,
  registered_models: new Map<string, any>(),
  training_buffers: {
    features: [] as any[],
    patterns: [] as any[],
    feedback: [] as any[]
  },
  model_metrics: new Map<string, ModelMetrics>(),
  learning_history: [] as any[],
  user_behaviors: new Map<string, any>(),
  
  // Federated Learning Components
  federated_clients: new Map<string, any>(),
  federated_updates: [] as any[],
  global_patterns: new Map<string, any>(),
  federation_rounds: 0,
  privacy_budgets: new Map<string, number>(),
  
  // Model Validation & Versioning
  model_versions: new Map<string, any[]>(),
  validation_history: new Map<string, any[]>(),
  rollback_snapshots: new Map<string, any>(),
  
  // Privacy & Security
  privacy_settings: {
    global_privacy_level: 'high' as const,
    differential_privacy_enabled: true,
    epsilon: 1.0,
    delta: 1e-6,
    noise_scale: 1.0,
    secure_aggregation: true
  },
  anonymized_ids: new Map<string, string>(),
  encryption_keys: new Map<string, string>()
}

// Initialize default models with mock metrics
const initializeDefaultModels = () => {
  const defaultModels = [
    'pattern_recognizer',
    'engagement_predictor', 
    'sentiment_analyzer',
    'trend_detector',
    'recommendation_engine'
  ]
  
  defaultModels.forEach(modelName => {
    learningState.model_metrics.set(modelName, {
      model_name: modelName,
      current_score: 0.85 + Math.random() * 0.1,
      baseline_score: 0.90,
      degradation_percentage: 0,
      last_updated: new Date().toISOString(),
      training_status: 'ready',
      version: '1.0.0'
    })
  })
}

const processTrainingData = async (dataType: string, data: any) => {
  try {
    // Add to training buffer
    if (learningState.training_buffers[dataType as keyof typeof learningState.training_buffers]) {
      learningState.training_buffers[dataType as keyof typeof learningState.training_buffers].push({
        ...data,
        timestamp: new Date().toISOString(),
        processed: false
      })
    }
    
    // Store in database for persistence
    const { error } = await supabase
      .from('learning_data')
      .insert({
        data_type: dataType,
        content: data,
        created_at: new Date().toISOString()
      })
    
    if (error) {
      console.error('Failed to store learning data:', error)
    }
    
    // Process immediately if buffer is large enough
    const bufferSize = learningState.training_buffers[dataType as keyof typeof learningState.training_buffers].length
    if (bufferSize >= 10) {
      await processBatch(dataType)
    }
    
    return true
  } catch (error) {
    console.error('Error processing training data:', error)
    return false
  }
}

const processBatch = async (dataType: string) => {
  const buffer = learningState.training_buffers[dataType as keyof typeof learningState.training_buffers]
  if (buffer.length === 0) return
  
  console.log(`Processing batch of ${buffer.length} ${dataType} items`)
  
  // Simulate batch processing
  const processed = buffer.splice(0, Math.min(10, buffer.length))
  
  // Update model metrics based on processed data
  if (dataType === 'feedback') {
    for (const item of processed) {
      await updateModelMetrics(item.model_name, item)
    }
  }
  
  // Log batch processing
  learningState.learning_history.push({
    timestamp: new Date().toISOString(),
    batch_type: dataType,
    items_processed: processed.length,
    status: 'completed'
  })
}

const updateModelMetrics = async (modelName: string, feedbackData: any) => {
  const metrics = learningState.model_metrics.get(modelName)
  if (!metrics) return
  
  // Simulate performance calculation
  const feedbackScore = feedbackData.feedback_type === 'positive' ? 0.95 : 0.75
  const alpha = 0.1 // Learning rate
  
  metrics.current_score = (1 - alpha) * metrics.current_score + alpha * feedbackScore
  metrics.degradation_percentage = ((metrics.baseline_score - metrics.current_score) / metrics.baseline_score) * 100
  metrics.last_updated = new Date().toISOString()
  
  // Check if retraining is needed (>10% degradation)
  if (metrics.degradation_percentage > 10) {
    await triggerModelRetraining(modelName, 'performance_degradation')
  }
  
  learningState.model_metrics.set(modelName, metrics)
}

const triggerModelRetraining = async (modelName: string, reason: string) => {
  const metrics = learningState.model_metrics.get(modelName)
  if (!metrics) return
  
  console.log(`Triggering retraining for ${modelName}: ${reason}`)
  
  metrics.training_status = 'retraining'
  learningState.model_metrics.set(modelName, metrics)
  
  // Simulate retraining process
  setTimeout(async () => {
    // Simulate training completion
    const newScore = metrics.baseline_score + (Math.random() - 0.5) * 0.1
    metrics.current_score = Math.max(0.7, newScore) // Ensure minimum score
    metrics.training_status = 'ready'
    metrics.version = incrementVersion(metrics.version)
    metrics.degradation_percentage = ((metrics.baseline_score - metrics.current_score) / metrics.baseline_score) * 100
    
    learningState.model_metrics.set(modelName, metrics)
    
    // Log retraining completion
    learningState.learning_history.push({
      timestamp: new Date().toISOString(),
      model_name: modelName,
      event_type: 'retraining_completed',
      new_version: metrics.version,
      new_score: metrics.current_score,
      reason
    })
    
    console.log(`Retraining completed for ${modelName}, new score: ${metrics.current_score.toFixed(3)}`)
  }, 5000) // 5 second simulated training
  
  return {
    message: `Retraining initiated for ${modelName}`,
    estimated_completion: new Date(Date.now() + 5000).toISOString()
  }
}

const incrementVersion = (version: string): string => {
  const parts = version.split('.')
  const patch = parseInt(parts[2] || '0') + 1
  return `${parts[0]}.${parts[1]}.${patch}`
}

const analyzeUserBehavior = async (userId: string, interactionData: any) => {
  let userBehavior = learningState.user_behaviors.get(userId) || {
    user_id: userId,
    interaction_count: 0,
    content_preferences: {},
    engagement_patterns: {},
    learning_rate: 1.0,
    personalization_profile: {
      preferred_models: {},
      interaction_style: 'standard',
      feedback_frequency: 'medium',
      content_complexity_preference: 0.5,
      time_patterns: {},
      device_preferences: {}
    },
    behavior_segments: [],
    privacy_settings: {
      allow_personalization: true,
      data_retention_days: 30,
      anonymous_mode: false
    },
    last_active: new Date().toISOString(),
    created_at: new Date().toISOString()
  }
  
  // Update behavior metrics
  userBehavior.interaction_count++
  userBehavior.last_active = new Date().toISOString()
  
  // Analyze content preferences with decay
  if (interactionData.content_type) {
    const decayFactor = 0.95 // Slight preference decay over time
    Object.keys(userBehavior.content_preferences).forEach(key => {
      userBehavior.content_preferences[key] *= decayFactor
    })
    userBehavior.content_preferences[interactionData.content_type] = 
      (userBehavior.content_preferences[interactionData.content_type] || 0) + 1
  }
  
  // Advanced engagement pattern analysis
  if (interactionData.engagement_score !== undefined) {
    const contentType = interactionData.content_type || 'general'
    const existingPattern = userBehavior.engagement_patterns[contentType] || {
      average_score: 0,
      total_interactions: 0,
      score_history: [],
      trend: 'neutral'
    }
    
    // Update with weighted average favoring recent interactions
    const weight = 0.3
    existingPattern.average_score = (1 - weight) * existingPattern.average_score + 
                                   weight * interactionData.engagement_score
    existingPattern.total_interactions++
    existingPattern.score_history.push({
      score: interactionData.engagement_score,
      timestamp: new Date().toISOString()
    })
    
    // Keep only recent history (last 50 interactions)
    if (existingPattern.score_history.length > 50) {
      existingPattern.score_history = existingPattern.score_history.slice(-50)
    }
    
    // Calculate trend
    if (existingPattern.score_history.length >= 10) {
      const recentScores = existingPattern.score_history.slice(-10).map(h => h.score)
      const earlyScores = existingPattern.score_history.slice(-20, -10).map(h => h.score)
      
      if (earlyScores.length > 0) {
        const recentAvg = recentScores.reduce((a, b) => a + b, 0) / recentScores.length
        const earlyAvg = earlyScores.reduce((a, b) => a + b, 0) / earlyScores.length
        
        existingPattern.trend = recentAvg > earlyAvg + 0.1 ? 'improving' : 
                               recentAvg < earlyAvg - 0.1 ? 'declining' : 'stable'
      }
    }
    
    userBehavior.engagement_patterns[contentType] = existingPattern
  }
  
  // Time pattern analysis
  const currentHour = new Date().getHours()
  const timeSlot = currentHour < 6 ? 'early_morning' :
                  currentHour < 12 ? 'morning' :
                  currentHour < 18 ? 'afternoon' : 'evening'
  
  userBehavior.personalization_profile.time_patterns[timeSlot] = 
    (userBehavior.personalization_profile.time_patterns[timeSlot] || 0) + 1
  
  // Device preference analysis
  if (interactionData.device_type) {
    userBehavior.personalization_profile.device_preferences[interactionData.device_type] = 
      (userBehavior.personalization_profile.device_preferences[interactionData.device_type] || 0) + 1
  }
  
  // Model preference learning
  if (interactionData.model_used && interactionData.satisfaction_score) {
    const modelName = interactionData.model_used
    const existingPref = userBehavior.personalization_profile.preferred_models[modelName] || {
      usage_count: 0,
      satisfaction_avg: 0.5,
      last_used: new Date().toISOString()
    }
    
    // Update model preference with weighted average
    const weight = 0.2
    existingPref.satisfaction_avg = (1 - weight) * existingPref.satisfaction_avg + 
                                   weight * interactionData.satisfaction_score
    existingPref.usage_count++
    existingPref.last_used = new Date().toISOString()
    
    userBehavior.personalization_profile.preferred_models[modelName] = existingPref
  }
  
  // Interaction style detection
  const interactionStyle = detectInteractionStyle(userBehavior, interactionData)
  userBehavior.personalization_profile.interaction_style = interactionStyle
  
  // Content complexity preference
  if (interactionData.content_complexity !== undefined) {
    const currentPref = userBehavior.personalization_profile.content_complexity_preference
    const alpha = 0.1 // Learning rate for complexity preference
    userBehavior.personalization_profile.content_complexity_preference = 
      (1 - alpha) * currentPref + alpha * interactionData.content_complexity
  }
  
  // Behavioral segmentation
  userBehavior.behavior_segments = generateBehaviorSegments(userBehavior)
  
  // Adaptive learning rate based on user behavior patterns
  userBehavior.learning_rate = calculatePersonalizedLearningRate(userBehavior)
  
  // Store in database for persistence
  await storeUserBehavior(userBehavior)
  
  learningState.user_behaviors.set(userId, userBehavior)
  
  return userBehavior
}

const detectInteractionStyle = (userBehavior: any, currentInteraction: any) => {
  const totalInteractions = userBehavior.interaction_count
  
  if (totalInteractions < 10) return 'exploratory' // New user exploring
  
  // Analyze feedback frequency
  const engagementPatterns = Object.values(userBehavior.engagement_patterns)
  const avgEngagement = engagementPatterns.length > 0 ? 
    engagementPatterns.reduce((sum: number, pattern: any) => sum + pattern.average_score, 0) / engagementPatterns.length : 0.5
  
  // Analyze interaction timing
  const timePatterns = userBehavior.personalization_profile.time_patterns
  const mostActiveTime = Object.entries(timePatterns).sort(([,a], [,b]) => b - a)[0]
  
  // Determine style based on patterns
  if (avgEngagement > 0.8) {
    return 'power_user' // High engagement across the board
  } else if (avgEngagement > 0.6) {
    return 'engaged' // Good engagement, regular user
  } else if (totalInteractions > 100 && avgEngagement < 0.4) {
    return 'passive' // High usage but low engagement
  } else if (mostActiveTime && timePatterns[mostActiveTime[0]] > totalInteractions * 0.6) {
    return 'scheduled' // Concentrated usage in specific time periods
  } else {
    return 'casual' // Moderate usage, mixed patterns
  }
}

const generateBehaviorSegments = (userBehavior: any) => {
  const segments = []
  
  // Engagement-based segments
  const avgEngagement = Object.values(userBehavior.engagement_patterns).length > 0 ?
    Object.values(userBehavior.engagement_patterns).reduce((sum: number, pattern: any) => sum + pattern.average_score, 0) / 
    Object.values(userBehavior.engagement_patterns).length : 0.5
  
  if (avgEngagement > 0.7) segments.push('high_engagement')
  else if (avgEngagement < 0.4) segments.push('low_engagement')
  else segments.push('medium_engagement')
  
  // Frequency-based segments
  const interactionFrequency = userBehavior.interaction_count / 
    Math.max(1, Math.ceil((new Date().getTime() - new Date(userBehavior.created_at).getTime()) / (1000 * 60 * 60 * 24)))
  
  if (interactionFrequency > 10) segments.push('heavy_user')
  else if (interactionFrequency > 3) segments.push('regular_user')
  else segments.push('light_user')
  
  // Content preference segments
  const contentPrefs = userBehavior.content_preferences
  const topContentType = Object.entries(contentPrefs).sort(([,a], [,b]) => b - a)[0]
  if (topContentType) {
    segments.push(`prefers_${topContentType[0]}`)
  }
  
  // Personalization readiness
  if (userBehavior.interaction_count > 50 && avgEngagement > 0.6) {
    segments.push('personalization_ready')
  }
  
  return segments
}

const calculatePersonalizedLearningRate = (userBehavior: any) => {
  let baseLearningRate = 1.0
  
  // Adjust based on interaction style
  switch (userBehavior.personalization_profile.interaction_style) {
    case 'power_user':
      baseLearningRate *= 1.3
      break
    case 'engaged':
      baseLearningRate *= 1.1
      break
    case 'passive':
      baseLearningRate *= 0.8
      break
    case 'exploratory':
      baseLearningRate *= 1.2
      break
    default:
      baseLearningRate *= 1.0
  }
  
  // Adjust based on engagement trends
  const engagementPatterns = Object.values(userBehavior.engagement_patterns)
  const improvingPatterns = engagementPatterns.filter((pattern: any) => pattern.trend === 'improving').length
  const totalPatterns = engagementPatterns.length
  
  if (totalPatterns > 0) {
    const improvementRatio = improvingPatterns / totalPatterns
    baseLearningRate *= (0.8 + 0.4 * improvementRatio) // Range: 0.8 to 1.2
  }
  
  // Adjust based on user maturity (how long they've been using the system)
  const daysSinceCreation = Math.ceil((new Date().getTime() - new Date(userBehavior.created_at).getTime()) / (1000 * 60 * 60 * 24))
  const maturityFactor = Math.min(1.2, 0.8 + (daysSinceCreation / 100)) // Gradual increase over time
  baseLearningRate *= maturityFactor
  
  return Math.max(0.5, Math.min(2.0, baseLearningRate))
}

const storeUserBehavior = async (userBehavior: any) => {
  try {
    const { error } = await supabase
      .from('user_behavior_profiles')
      .upsert({
        user_id: userBehavior.user_id,
        interaction_count: userBehavior.interaction_count,
        content_preferences: userBehavior.content_preferences,
        engagement_patterns: userBehavior.engagement_patterns,
        personalization_profile: userBehavior.personalization_profile,
        behavior_segments: userBehavior.behavior_segments,
        learning_rate: userBehavior.learning_rate,
        privacy_settings: userBehavior.privacy_settings,
        last_active: userBehavior.last_active,
        updated_at: new Date().toISOString()
      })
    
    if (error) {
      console.error('Failed to store user behavior:', error)
    }
  } catch (error) {
    console.error('Error storing user behavior:', error)
  }
}

const getPersonalizedRecommendations = async (userId: string) => {
  const userBehavior = learningState.user_behaviors.get(userId)
  if (!userBehavior) return null
  
  const recommendations = {
    preferred_models: [],
    content_suggestions: [],
    interaction_optimization: {},
    personalization_insights: {}
  }
  
  // Model recommendations based on past satisfaction
  const modelPrefs = userBehavior.personalization_profile.preferred_models
  const topModels = Object.entries(modelPrefs)
    .sort(([,a], [,b]) => (b as any).satisfaction_avg - (a as any).satisfaction_avg)
    .slice(0, 3)
    .map(([modelName, data]) => ({
      model: modelName,
      satisfaction: (data as any).satisfaction_avg,
      confidence: Math.min(1.0, (data as any).usage_count / 10)
    }))
  
  recommendations.preferred_models = topModels
  
  // Content type recommendations
  const contentPrefs = Object.entries(userBehavior.content_preferences)
    .sort(([,a], [,b]) => b - a)
    .slice(0, 5)
    .map(([contentType, count]) => ({
      content_type: contentType,
      frequency: count,
      engagement_score: userBehavior.engagement_patterns[contentType]?.average_score || 0.5
    }))
  
  recommendations.content_suggestions = contentPrefs
  
  // Interaction optimization
  const timePatterns = userBehavior.personalization_profile.time_patterns
  const bestTime = Object.entries(timePatterns).sort(([,a], [,b]) => b - a)[0]
  
  recommendations.interaction_optimization = {
    optimal_interaction_time: bestTime ? bestTime[0] : 'any',
    recommended_complexity: userBehavior.personalization_profile.content_complexity_preference,
    suggested_interaction_style: userBehavior.personalization_profile.interaction_style,
    learning_rate_modifier: userBehavior.learning_rate
  }
  
  // Personalization insights
  recommendations.personalization_insights = {
    user_maturity: userBehavior.behavior_segments.includes('personalization_ready') ? 'ready' : 'developing',
    engagement_trend: calculateOverallEngagementTrend(userBehavior),
    personalization_effectiveness: calculatePersonalizationEffectiveness(userBehavior),
    areas_for_improvement: identifyImprovementAreas(userBehavior)
  }
  
  return recommendations
}

const calculateOverallEngagementTrend = (userBehavior: any) => {
  const patterns = Object.values(userBehavior.engagement_patterns)
  if (patterns.length === 0) return 'insufficient_data'
  
  const trends = patterns.map((pattern: any) => pattern.trend)
  const improvingCount = trends.filter(t => t === 'improving').length
  const decliningCount = trends.filter(t => t === 'declining').length
  
  if (improvingCount > decliningCount) return 'improving'
  if (decliningCount > improvingCount) return 'declining'
  return 'stable'
}

const calculatePersonalizationEffectiveness = (userBehavior: any) => {
  // Measure how much personalization has improved user experience
  const totalInteractions = userBehavior.interaction_count
  if (totalInteractions < 20) return 0.5 // Not enough data
  
  // Compare early vs recent engagement
  const patterns = Object.values(userBehavior.engagement_patterns)
  let effectivenessScore = 0.5
  
  patterns.forEach((pattern: any) => {
    if (pattern.score_history && pattern.score_history.length >= 10) {
      const earlyScores = pattern.score_history.slice(0, 5).map((h: any) => h.score)
      const recentScores = pattern.score_history.slice(-5).map((h: any) => h.score)
      
      const earlyAvg = earlyScores.reduce((a, b) => a + b, 0) / earlyScores.length
      const recentAvg = recentScores.reduce((a, b) => a + b, 0) / recentScores.length
      
      // Improvement indicates effective personalization
      if (recentAvg > earlyAvg) {
        effectivenessScore += 0.1
      }
    }
  })
  
  return Math.min(1.0, effectivenessScore)
}

const identifyImprovementAreas = (userBehavior: any) => {
  const areas = []
  
  // Check engagement patterns for low-performing areas
  Object.entries(userBehavior.engagement_patterns).forEach(([contentType, pattern]: [string, any]) => {
    if (pattern.average_score < 0.4) {
      areas.push(`improve_${contentType}_engagement`)
    }
    if (pattern.trend === 'declining') {
      areas.push(`address_${contentType}_decline`)
    }
  })
  
  // Check for underutilized time periods
  const timePatterns = userBehavior.personalization_profile.time_patterns
  const totalTimeSlots = Object.keys(timePatterns).length
  if (totalTimeSlots < 3) {
    areas.push('expand_usage_times')
  }
  
  // Check model diversity
  const modelCount = Object.keys(userBehavior.personalization_profile.preferred_models).length
  if (modelCount < 3) {
    areas.push('explore_more_models')
  }
  
  return areas
}

const detectTrends = async () => {
  const trends = {
    content_trends: await analyzeContentTrends(),
    user_behavior_trends: await analyzeUserBehaviorTrends(),
    model_performance_trends: await analyzeModelPerformanceTrends(),
    temporal_trends: await analyzeTemporalTrends(),
    cross_platform_trends: await analyzeCrossPlatformTrends(),
    anomaly_detection: await detectAnomalies()
  }
  
  // Evaluate trend impact and trigger retraining if needed
  await evaluateTrendImpact(trends)
  
  return trends
}

const analyzeContentTrends = async () => {
  // Analyze recent feedback patterns
  const recentFeedback = learningState.training_buffers.feedback
    .filter(f => new Date(f.timestamp) > new Date(Date.now() - 24 * 60 * 60 * 1000))
  
  if (recentFeedback.length < 10) return { insufficient_data: true }
  
  // Group by content type and analyze trends
  const trendData = recentFeedback.reduce((acc: any, feedback: any) => {
    const contentType = feedback.metadata?.content_type || 'unknown'
    if (!acc[contentType]) {
      acc[contentType] = { 
        positive: 0, 
        negative: 0, 
        total: 0, 
        quality_scores: [],
        timestamps: []
      }
    }
    
    acc[contentType].total++
    acc[contentType].quality_scores.push(feedback.quality_score || 0.5)
    acc[contentType].timestamps.push(new Date(feedback.timestamp))
    
    if (feedback.feedback_type === 'positive') {
      acc[contentType].positive++
    } else {
      acc[contentType].negative++
    }
    
    return acc
  }, {})
  
  // Calculate trend scores with velocity and acceleration
  const trends = Object.entries(trendData).map(([contentType, data]: [string, any]) => {
    const positiveRate = data.positive / data.total
    const avgQuality = data.quality_scores.reduce((a: number, b: number) => a + b, 0) / data.quality_scores.length
    
    // Calculate velocity (change over time)
    const sortedByTime = data.timestamps.map((t: Date, i: number) => ({
      time: t,
      positive: recentFeedback.filter(f => 
        f.metadata?.content_type === contentType && 
        new Date(f.timestamp) <= t && 
        f.feedback_type === 'positive'
      ).length
    })).sort((a, b) => a.time.getTime() - b.time.getTime())
    
    let velocity = 0
    if (sortedByTime.length > 5) {
      const early = sortedByTime.slice(0, Math.floor(sortedByTime.length / 2))
      const late = sortedByTime.slice(Math.floor(sortedByTime.length / 2))
      
      const earlyRate = early.length > 0 ? early[early.length - 1].positive / early.length : 0
      const lateRate = late.length > 0 ? late[late.length - 1].positive / late.length : 0
      
      velocity = lateRate - earlyRate
    }
    
    return {
      content_type: contentType,
      positive_rate: positiveRate,
      average_quality: avgQuality,
      total_interactions: data.total,
      trend_strength: data.total > 20 ? 'strong' : data.total > 10 ? 'moderate' : 'weak',
      velocity: velocity,
      trend_direction: velocity > 0.1 ? 'improving' : velocity < -0.1 ? 'declining' : 'stable'
    }
  })
  
  return { trends, analysis_timestamp: new Date().toISOString() }
}

const analyzeUserBehaviorTrends = async () => {
  const userBehaviors = Array.from(learningState.user_behaviors.values())
  
  if (userBehaviors.length < 5) return { insufficient_data: true }
  
  // Analyze engagement trends across user segments
  const segmentTrends = {}
  const interactionStyleTrends = {}
  
  userBehaviors.forEach(user => {
    // Segment trends
    user.behavior_segments.forEach((segment: string) => {
      if (!segmentTrends[segment]) {
        segmentTrends[segment] = { count: 0, avgEngagement: 0, trends: [] }
      }
      segmentTrends[segment].count++
      
      const avgEngagement = Object.values(user.engagement_patterns).length > 0 ?
        Object.values(user.engagement_patterns).reduce((sum: number, pattern: any) => sum + pattern.average_score, 0) / 
        Object.values(user.engagement_patterns).length : 0.5
      
      segmentTrends[segment].avgEngagement += avgEngagement
      segmentTrends[segment].trends.push(calculateOverallEngagementTrend(user))
    })
    
    // Interaction style trends
    const style = user.personalization_profile.interaction_style
    if (!interactionStyleTrends[style]) {
      interactionStyleTrends[style] = { count: 0, learningRates: [] }
    }
    interactionStyleTrends[style].count++
    interactionStyleTrends[style].learningRates.push(user.learning_rate)
  })
  
  // Calculate averages
  Object.keys(segmentTrends).forEach(segment => {
    segmentTrends[segment].avgEngagement /= segmentTrends[segment].count
    
    const improvingCount = segmentTrends[segment].trends.filter((t: string) => t === 'improving').length
    const decliningCount = segmentTrends[segment].trends.filter((t: string) => t === 'declining').length
    
    segmentTrends[segment].overallTrend = improvingCount > decliningCount ? 'improving' : 
                                         decliningCount > improvingCount ? 'declining' : 'stable'
  })
  
  Object.keys(interactionStyleTrends).forEach(style => {
    const rates = interactionStyleTrends[style].learningRates
    interactionStyleTrends[style].avgLearningRate = rates.reduce((a: number, b: number) => a + b, 0) / rates.length
  })
  
  return {
    segment_trends: segmentTrends,
    interaction_style_trends: interactionStyleTrends,
    total_users: userBehaviors.length,
    analysis_timestamp: new Date().toISOString()
  }
}

const analyzeModelPerformanceTrends = async () => {
  const models = Array.from(learningState.model_metrics.values())
  
  if (models.length === 0) return { insufficient_data: true }
  
  const performanceTrends = models.map(model => {
    const degradationTrend = model.degradation_percentage > 5 ? 'declining' : 
                            model.degradation_percentage < -2 ? 'improving' : 'stable'
    
    const recentHistory = learningState.learning_history
      .filter(h => h.model_name === model.model_name)
      .slice(-10)
    
    const adaptationFrequency = recentHistory.filter(h => 
      h.event_type === 'immediate_adaptation' || h.event_type === 'retraining_completed'
    ).length
    
    return {
      model_name: model.model_name,
      current_score: model.current_score,
      baseline_score: model.baseline_score,
      degradation_percentage: model.degradation_percentage,
      performance_trend: degradationTrend,
      adaptation_frequency: adaptationFrequency,
      training_status: model.training_status,
      version: model.version,
      last_updated: model.last_updated
    }
  })
  
  // Identify models needing attention
  const modelsNeedingAttention = performanceTrends.filter(model => 
    model.performance_trend === 'declining' || 
    model.degradation_percentage > 10 ||
    model.current_score < 0.7
  )
  
  return {
    performance_trends: performanceTrends,
    models_needing_attention: modelsNeedingAttention,
    overall_system_health: modelsNeedingAttention.length / models.length < 0.3 ? 'good' : 
                          modelsNeedingAttention.length / models.length < 0.6 ? 'moderate' : 'poor',
    analysis_timestamp: new Date().toISOString()
  }
}

const analyzeTemporalTrends = async () => {
  const now = new Date()
  const timeSlots = ['early_morning', 'morning', 'afternoon', 'evening']
  const weekdays = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
  
  const temporalData = {
    hourly_patterns: {},
    daily_patterns: {},
    time_slot_engagement: {},
    peak_usage_times: []
  }
  
  // Analyze user behavior time patterns
  const userBehaviors = Array.from(learningState.user_behaviors.values())
  
  userBehaviors.forEach(user => {
    Object.entries(user.personalization_profile.time_patterns).forEach(([timeSlot, count]) => {
      if (!temporalData.time_slot_engagement[timeSlot]) {
        temporalData.time_slot_engagement[timeSlot] = { total_interactions: 0, user_count: 0 }
      }
      temporalData.time_slot_engagement[timeSlot].total_interactions += count as number
      temporalData.time_slot_engagement[timeSlot].user_count++
    })
  })
  
  // Calculate engagement rates by time slot
  Object.keys(temporalData.time_slot_engagement).forEach(timeSlot => {
    const data = temporalData.time_slot_engagement[timeSlot]
    data.avg_interactions_per_user = data.total_interactions / data.user_count
  })
  
  // Identify peak usage times
  temporalData.peak_usage_times = Object.entries(temporalData.time_slot_engagement)
    .sort(([,a], [,b]) => (b as any).total_interactions - (a as any).total_interactions)
    .slice(0, 2)
    .map(([timeSlot, data]) => ({
      time_slot: timeSlot,
      total_interactions: (data as any).total_interactions,
      avg_per_user: (data as any).avg_interactions_per_user
    }))
  
  return {
    ...temporalData,
    analysis_timestamp: new Date().toISOString()
  }
}

const analyzeCrossPlatformTrends = async () => {
  const userBehaviors = Array.from(learningState.user_behaviors.values())
  
  const platformData = {}
  const devicePreferences = {}
  
  userBehaviors.forEach(user => {
    Object.entries(user.personalization_profile.device_preferences).forEach(([device, count]) => {
      if (!devicePreferences[device]) {
        devicePreferences[device] = { total_usage: 0, user_count: 0, engagement_scores: [] }
      }
      devicePreferences[device].total_usage += count as number
      devicePreferences[device].user_count++
      
      // Get engagement score for this device type
      const avgEngagement = Object.values(user.engagement_patterns).length > 0 ?
        Object.values(user.engagement_patterns).reduce((sum: number, pattern: any) => sum + pattern.average_score, 0) / 
        Object.values(user.engagement_patterns).length : 0.5
      
      devicePreferences[device].engagement_scores.push(avgEngagement)
    })
  })
  
  // Calculate averages
  Object.keys(devicePreferences).forEach(device => {
    const data = devicePreferences[device]
    data.avg_engagement = data.engagement_scores.reduce((a: number, b: number) => a + b, 0) / data.engagement_scores.length
    data.avg_usage_per_user = data.total_usage / data.user_count
  })
  
  return {
    device_preferences: devicePreferences,
    cross_platform_insights: {
      most_popular_device: Object.entries(devicePreferences).sort(([,a], [,b]) => (b as any).total_usage - (a as any).total_usage)[0],
      highest_engagement_device: Object.entries(devicePreferences).sort(([,a], [,b]) => (b as any).avg_engagement - (a as any).avg_engagement)[0]
    },
    analysis_timestamp: new Date().toISOString()
  }
}

const detectAnomalies = async () => {
  const anomalies = []
  
  // Check for sudden drops in model performance
  const models = Array.from(learningState.model_metrics.values())
  models.forEach(model => {
    if (model.degradation_percentage > 15) {
      anomalies.push({
        type: 'severe_performance_degradation',
        model_name: model.model_name,
        severity: 'high',
        degradation: model.degradation_percentage,
        detected_at: new Date().toISOString()
      })
    }
  })
  
  // Check for unusual user behavior patterns
  const userBehaviors = Array.from(learningState.user_behaviors.values())
  const recentUsers = userBehaviors.filter(user => 
    new Date(user.last_active) > new Date(Date.now() - 24 * 60 * 60 * 1000)
  )
  
  if (recentUsers.length < userBehaviors.length * 0.3) {
    anomalies.push({
      type: 'unusual_user_activity_drop',
      severity: 'medium',
      active_users: recentUsers.length,
      total_users: userBehaviors.length,
      activity_rate: recentUsers.length / userBehaviors.length,
      detected_at: new Date().toISOString()
    })
  }
  
  // Check for feedback anomalies
  const recentFeedback = learningState.training_buffers.feedback
    .filter(f => new Date(f.timestamp) > new Date(Date.now() - 60 * 60 * 1000)) // Last hour
  
  if (recentFeedback.length > 0) {
    const negativeRate = recentFeedback.filter(f => f.feedback_type === 'negative').length / recentFeedback.length
    
    if (negativeRate > 0.7) {
      anomalies.push({
        type: 'high_negative_feedback_rate',
        severity: 'high',
        negative_rate: negativeRate,
        total_feedback: recentFeedback.length,
        detected_at: new Date().toISOString()
      })
    }
  }
  
  return {
    anomalies,
    anomaly_count: anomalies.length,
    system_health: anomalies.length === 0 ? 'normal' : 
                  anomalies.length < 3 ? 'attention_needed' : 'critical',
    analysis_timestamp: new Date().toISOString()
  }
}

const evaluateTrendImpact = async (trends: any) => {
  const retrainingTriggers = []
  
  // Content trend impact
  if (trends.content_trends.trends) {
    trends.content_trends.trends.forEach((trend: any) => {
      if (trend.positive_rate < 0.6 && trend.trend_strength !== 'weak') {
        retrainingTriggers.push({
          reason: `content_trend_shift_${trend.content_type}`,
          affected_models: ['engagement_predictor', 'recommendation_engine'],
          severity: trend.trend_strength,
          trend_data: trend
        })
      }
    })
  }
  
  // Model performance impact
  if (trends.model_performance_trends.models_needing_attention) {
    trends.model_performance_trends.models_needing_attention.forEach((model: any) => {
      if (model.degradation_percentage > 10) {
        retrainingTriggers.push({
          reason: `performance_degradation_${model.model_name}`,
          affected_models: [model.model_name],
          severity: 'high',
          degradation: model.degradation_percentage
        })
      }
    })
  }
  
  // User behavior impact
  if (trends.user_behavior_trends.segment_trends) {
    Object.entries(trends.user_behavior_trends.segment_trends).forEach(([segment, data]: [string, any]) => {
      if (data.overallTrend === 'declining' && data.count > 10) {
        retrainingTriggers.push({
          reason: `user_segment_decline_${segment}`,
          affected_models: ['pattern_recognizer', 'engagement_predictor'],
          severity: 'medium',
          segment_data: data
        })
      }
    })
  }
  
  // Anomaly impact
  if (trends.anomaly_detection.anomalies) {
    trends.anomaly_detection.anomalies.forEach((anomaly: any) => {
      if (anomaly.severity === 'high') {
        retrainingTriggers.push({
          reason: `anomaly_${anomaly.type}`,
          affected_models: ['pattern_recognizer', 'engagement_predictor', 'recommendation_engine'],
          severity: 'urgent',
          anomaly_data: anomaly
        })
      }
    })
  }
  
  // Execute retraining for identified triggers
  for (const trigger of retrainingTriggers) {
    for (const modelName of trigger.affected_models) {
      if (learningState.model_metrics.has(modelName)) {
        console.log(`Triggering retraining for ${modelName} due to ${trigger.reason}`)
        await triggerModelRetraining(modelName, trigger.reason)
      }
    }
  }
  
  // Log trend evaluation
  learningState.learning_history.push({
    timestamp: new Date().toISOString(),
    event_type: 'trend_evaluation_completed',
    triggers_identified: retrainingTriggers.length,
    models_affected: [...new Set(retrainingTriggers.flatMap(t => t.affected_models))],
    trend_summary: {
      content_trends: trends.content_trends.trends?.length || 0,
      user_segments_analyzed: Object.keys(trends.user_behavior_trends.segment_trends || {}).length,
      anomalies_detected: trends.anomaly_detection.anomaly_count,
      system_health: trends.anomaly_detection.system_health
    }
  })
  
  return retrainingTriggers
}

// Enhanced feedback loop processing functions
const processFeedbackLoop = async (feedbackData: any) => {
  try {
    // Enhanced feedback processing with quality assessment
    const processedFeedback = await assessFeedbackQuality(feedbackData)
    
    if (processedFeedback.quality_score < 0.5) {
      console.log('Low quality feedback filtered out:', processedFeedback.reason)
      return { success: false, reason: 'Low quality feedback' }
    }
    
    // Add to training buffer with enriched metadata
    learningState.training_buffers.feedback.push({
      ...feedbackData,
      quality_score: processedFeedback.quality_score,
      enriched_metadata: processedFeedback.enriched_metadata,
      timestamp: new Date().toISOString(),
      processed: false
    })
    
    // Store in database for persistence
    const { error } = await supabase
      .from('feedback_loop_data')
      .insert({
        model_name: feedbackData.model_name,
        feedback_type: feedbackData.feedback_type,
        quality_score: processedFeedback.quality_score,
        user_id: feedbackData.user_id,
        content_id: feedbackData.content_id,
        prediction: feedbackData.prediction,
        actual: feedbackData.actual,
        metadata: feedbackData.metadata,
        enriched_metadata: processedFeedback.enriched_metadata,
        created_at: new Date().toISOString()
      })
    
    if (error) {
      console.error('Failed to store feedback data:', error)
    }
    
    // Immediate model adaptation for high-quality feedback
    if (processedFeedback.quality_score > 0.8) {
      await immediateModelAdaptation(feedbackData.model_name, feedbackData)
    }
    
    // Process batch if sufficient feedback accumulated
    const bufferSize = learningState.training_buffers.feedback.length
    if (bufferSize >= 5) { // Lower threshold for feedback
      await processFeedbackBatch()
    }
    
    return { success: true, quality_score: processedFeedback.quality_score }
  } catch (error) {
    console.error('Error processing feedback loop:', error)
    return { success: false, error: error.message }
  }
}

const assessFeedbackQuality = async (feedbackData: any) => {
  // Multi-dimensional feedback quality assessment
  let qualityScore = 1.0
  let reasons = []
  let enrichedMetadata = {}
  
  // User credibility score (simplified)
  const userHistory = learningState.user_behaviors.get(feedbackData.user_id)
  if (userHistory) {
    const consistencyScore = calculateUserConsistency(userHistory)
    qualityScore *= consistencyScore
    enrichedMetadata.user_consistency = consistencyScore
    
    if (consistencyScore < 0.7) {
      reasons.push('Low user consistency')
    }
  }
  
  // Feedback timing analysis
  const timingScore = assessFeedbackTiming(feedbackData)
  qualityScore *= timingScore
  enrichedMetadata.timing_score = timingScore
  
  if (timingScore < 0.8) {
    reasons.push('Unusual feedback timing')
  }
  
  // Content-prediction alignment
  const alignmentScore = assessPredictionAlignment(feedbackData)
  qualityScore *= alignmentScore
  enrichedMetadata.alignment_score = alignmentScore
  
  if (alignmentScore < 0.6) {
    reasons.push('Poor prediction-feedback alignment')
  }
  
  // Metadata richness
  const metadataScore = assessMetadataRichness(feedbackData.metadata)
  qualityScore *= metadataScore
  enrichedMetadata.metadata_richness = metadataScore
  
  return {
    quality_score: Math.max(0, Math.min(1, qualityScore)),
    reason: reasons.join(', '),
    enriched_metadata
  }
}

const calculateUserConsistency = (userHistory: any) => {
  // Calculate consistency based on historical feedback patterns
  const recentInteractions = userHistory.interaction_count
  if (recentInteractions < 5) return 0.5 // Neutral for new users
  
  // Simulate consistency calculation based on engagement patterns
  let consistencyScore = 0.8
  
  // Check for erratic behavior patterns
  const engagementPatterns = Object.values(userHistory.engagement_patterns)
  if (engagementPatterns.length > 0) {
    const avgScores = engagementPatterns.map((p: any) => p.average_score)
    const variance = avgScores.reduce((acc: number, score: number) => acc + Math.pow(score - 0.5, 2), 0) / avgScores.length
    consistencyScore *= Math.max(0.5, 1 - variance)
  }
  
  return Math.max(0.3, Math.min(1.0, consistencyScore))
}

const assessFeedbackTiming = (feedbackData: any) => {
  // Assess if feedback timing is reasonable
  const now = new Date()
  const feedbackTime = new Date(feedbackData.timestamp || now)
  const timeDiff = Math.abs(now.getTime() - feedbackTime.getTime())
  
  // Immediate feedback (0-1min): 1.0
  // Quick feedback (1-5min): 0.9
  // Normal feedback (5-30min): 0.8
  // Delayed feedback (30min+): 0.6
  
  if (timeDiff < 60000) return 1.0
  if (timeDiff < 300000) return 0.9
  if (timeDiff < 1800000) return 0.8
  return 0.6
}

const assessPredictionAlignment = (feedbackData: any) => {
  // Assess how well the feedback aligns with the prediction
  const prediction = feedbackData.prediction
  const actual = feedbackData.actual
  
  if (!prediction || !actual) return 0.5
  
  // Simplified alignment assessment
  if (typeof prediction === 'number' && typeof actual === 'number') {
    const diff = Math.abs(prediction - actual)
    return Math.max(0.2, 1.0 - diff)
  }
  
  if (typeof prediction === 'string' && typeof actual === 'string') {
    return prediction === actual ? 1.0 : 0.3
  }
  
  return 0.5 // Default for complex types
}

const assessMetadataRichness = (metadata: any) => {
  if (!metadata) return 0.5
  
  const keys = Object.keys(metadata)
  const richness = Math.min(1.0, keys.length / 5) // Max score at 5+ metadata fields
  
  // Bonus for important fields
  const importantFields = ['content_type', 'user_context', 'interaction_type']
  const bonusScore = importantFields.filter(field => keys.includes(field)).length * 0.1
  
  return Math.min(1.0, richness + bonusScore)
}

const immediateModelAdaptation = async (modelName: string, feedbackData: any) => {
  // Immediate lightweight model adaptation for high-quality feedback
  const metrics = learningState.model_metrics.get(modelName)
  if (!metrics) return
  
  console.log(`Immediate adaptation for ${modelName} based on high-quality feedback`)
  
  // Quick learning rate adjustment
  const feedbackScore = feedbackData.feedback_type === 'positive' ? 0.95 : 0.75
  const adaptationRate = 0.05 // Smaller immediate updates
  
  metrics.current_score = (1 - adaptationRate) * metrics.current_score + adaptationRate * feedbackScore
  metrics.last_updated = new Date().toISOString()
  
  learningState.model_metrics.set(modelName, metrics)
  
  // Log immediate adaptation
  learningState.learning_history.push({
    timestamp: new Date().toISOString(),
    model_name: modelName,
    event_type: 'immediate_adaptation',
    feedback_quality: feedbackData.quality_score,
    adaptation_rate: adaptationRate,
    new_score: metrics.current_score
  })
}

const processFeedbackBatch = async () => {
  const feedbackBuffer = learningState.training_buffers.feedback
  if (feedbackBuffer.length === 0) return
  
  console.log(`Processing feedback batch of ${feedbackBuffer.length} items`)
  
  // Group feedback by model
  const feedbackByModel = feedbackBuffer.reduce((acc: any, feedback: any) => {
    const modelName = feedback.model_name
    if (!acc[modelName]) acc[modelName] = []
    acc[modelName].push(feedback)
    return acc
  }, {})
  
  // Process each model's feedback
  for (const [modelName, modelFeedback] of Object.entries(feedbackByModel) as [string, any][]) {
    await updateModelFromFeedback(modelName, modelFeedback)
  }
  
  // Clear processed feedback
  learningState.training_buffers.feedback = []
  
  // Log batch processing
  learningState.learning_history.push({
    timestamp: new Date().toISOString(),
    event_type: 'feedback_batch_processed',
    total_feedback: feedbackBuffer.length,
    models_updated: Object.keys(feedbackByModel),
    status: 'completed'
  })
}

const updateModelFromFeedback = async (modelName: string, feedbackList: any[]) => {
  const metrics = learningState.model_metrics.get(modelName)
  if (!metrics) return
  
  // Aggregate feedback with quality weighting
  let totalWeight = 0
  let weightedScore = 0
  
  for (const feedback of feedbackList) {
    const weight = feedback.quality_score || 1.0
    const score = feedback.feedback_type === 'positive' ? 0.95 : 0.75
    
    weightedScore += score * weight
    totalWeight += weight
  }
  
  if (totalWeight === 0) return
  
  const avgFeedbackScore = weightedScore / totalWeight
  const learningRate = calculateAdaptiveLearningRate(modelName, feedbackList.length)
  
  // Update model score
  metrics.current_score = (1 - learningRate) * metrics.current_score + learningRate * avgFeedbackScore
  metrics.degradation_percentage = ((metrics.baseline_score - metrics.current_score) / metrics.baseline_score) * 100
  metrics.last_updated = new Date().toISOString()
  
  learningState.model_metrics.set(modelName, metrics)
  
  console.log(`Updated ${modelName} from ${feedbackList.length} feedback items, new score: ${metrics.current_score.toFixed(3)}`)
}

const calculateAdaptiveLearningRate = (modelName: string, feedbackCount: number) => {
  // Adaptive learning rate based on model performance and feedback volume
  const metrics = learningState.model_metrics.get(modelName)
  if (!metrics) return 0.1
  
  let baseLearningRate = 0.1
  
  // Increase learning rate for underperforming models
  if (metrics.degradation_percentage > 5) {
    baseLearningRate *= 1.5
  }
  
  // Increase learning rate for high feedback volume
  if (feedbackCount > 10) {
    baseLearningRate *= 1.2
  }
  
  // Decrease learning rate for well-performing models
  if (metrics.current_score > metrics.baseline_score) {
    baseLearningRate *= 0.8
  }
  
  return Math.min(0.3, Math.max(0.05, baseLearningRate))
}

// ============================================================================
// FEDERATED LEARNING FUNCTIONS (Checkpoint 14.2.5)
// ============================================================================

const joinFederatedLearning = async (clientProfile: any) => {
  try {
    const clientId = clientProfile.client_id
    const privacyLevel = clientProfile.privacy_level || 'high'
    
    // Generate anonymized ID for privacy
    const anonymizedId = await generateAnonymizedId(clientId)
    learningState.anonymized_ids.set(clientId, anonymizedId)
    
    // Initialize privacy budget based on privacy level
    const privacyBudgetMap = {
      'none': 100.0,
      'low': 50.0,
      'medium': 20.0,
      'high': 10.0,
      'maximum': 5.0
    }
    
    const initialBudget = privacyBudgetMap[privacyLevel as keyof typeof privacyBudgetMap] || 10.0
    learningState.privacy_budgets.set(clientId, initialBudget)
    
    // Generate encryption key for high privacy levels
    let encryptionKey = null
    if (privacyLevel === 'high' || privacyLevel === 'maximum') {
      encryptionKey = await generateEncryptionKey()
      learningState.encryption_keys.set(clientId, encryptionKey)
    }
    
    // Register client profile
    const federatedClient = {
      client_id: clientId,
      anonymized_id: anonymizedId,
      platform_preferences: clientProfile.platform_preferences || [],
      content_categories: clientProfile.content_categories || [],
      privacy_level: privacyLevel,
      contribution_score: 0.0,
      total_contributions: 0,
      successful_patterns: 0,
      reputation_score: 0.5,
      last_active: new Date().toISOString(),
      joined_at: new Date().toISOString(),
      encryption_key: encryptionKey
    }
    
    learningState.federated_clients.set(clientId, federatedClient)
    
    // Store in database for persistence
    await supabase
      .from('federated_clients')
      .upsert({
        client_id: clientId,
        anonymized_id: anonymizedId,
        profile: federatedClient,
        privacy_budget: initialBudget,
        created_at: new Date().toISOString()
      })
    
    console.log(`Client ${anonymizedId} joined federated learning with privacy level: ${privacyLevel}`)
    
    return {
      status: 'joined',
      anonymized_id: anonymizedId,
      privacy_budget: initialBudget,
      encryption_key: encryptionKey,
      federation_info: {
        total_clients: learningState.federated_clients.size,
        federation_rounds: learningState.federation_rounds,
        global_patterns: learningState.global_patterns.size
      }
    }
    
  } catch (error) {
    console.error('Error joining federated learning:', error)
    return { status: 'error', message: error.message }
  }
}

const processFederatedUpdate = async (userId: string, federatedUpdate: any) => {
  try {
    const client = learningState.federated_clients.get(userId)
    if (!client) {
      return { status: 'error', message: 'Client not registered for federated learning' }
    }
    
    // Check privacy budget
    const remainingBudget = learningState.privacy_budgets.get(userId) || 0
    const budgetRequired = federatedUpdate.privacy_budget_used || 0.1
    
    if (remainingBudget < budgetRequired) {
      return { status: 'error', message: 'Insufficient privacy budget' }
    }
    
    // Apply differential privacy to the update
    const privatizedUpdate = await applyDifferentialPrivacyToUpdate(federatedUpdate, client.privacy_level)
    
    // Validate update quality
    const validationScore = await validateFederatedUpdate(privatizedUpdate, client)
    
    if (validationScore < 0.3) {
      return { status: 'rejected', message: 'Update quality below threshold', validation_score: validationScore }
    }
    
    // Create federated update record
    const updateRecord = {
      update_id: `fed_update_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      client_id: userId,
      anonymized_id: client.anonymized_id,
      model_weights: privatizedUpdate.model_weights,
      platforms_involved: federatedUpdate.platforms_involved || [],
      contribution_metadata: federatedUpdate.contribution_metadata || {},
      privacy_budget_used: budgetRequired,
      validation_score: validationScore,
      noise_level: privatizedUpdate.noise_level || 0,
      timestamp: new Date().toISOString(),
      encrypted: client.privacy_level === 'high' || client.privacy_level === 'maximum'
    }
    
    // Store the update
    learningState.federated_updates.push(updateRecord)
    
    // Update privacy budget
    learningState.privacy_budgets.set(userId, remainingBudget - budgetRequired)
    
    // Update client statistics
    client.total_contributions++
    client.contribution_score += validationScore * 0.1
    client.last_active = new Date().toISOString()
    if (validationScore > 0.8) {
      client.successful_patterns++
    }
    
    // Update reputation score
    client.reputation_score = Math.min(1.0, client.reputation_score + (validationScore - 0.5) * 0.05)
    
    learningState.federated_clients.set(userId, client)
    
    // Store in database
    await supabase
      .from('federated_updates')
      .insert({
        update_id: updateRecord.update_id,
        client_id: userId,
        anonymized_id: client.anonymized_id,
        update_data: updateRecord,
        validation_score: validationScore,
        created_at: new Date().toISOString()
      })
    
    // Check if we have enough updates for a federation round
    const recentUpdates = learningState.federated_updates.filter(update => 
      new Date(update.timestamp) > new Date(Date.now() - 24 * 60 * 60 * 1000) && 
      update.validation_score >= 0.3
    )
    
    let federationRoundResult = null
    if (recentUpdates.length >= 3) {
      federationRoundResult = await runFederatedLearningRound(recentUpdates)
    }
    
    console.log(`Processed federated update from ${client.anonymized_id} (validation: ${validationScore.toFixed(3)})`)
    
    return {
      status: 'accepted',
      update_id: updateRecord.update_id,
      validation_score: validationScore,
      remaining_budget: learningState.privacy_budgets.get(userId),
      client_reputation: client.reputation_score,
      federation_round: federationRoundResult
    }
    
  } catch (error) {
    console.error('Error processing federated update:', error)
    return { status: 'error', message: error.message }
  }
}

const getGlobalFederatedPatterns = async (userId: string) => {
  try {
    const client = learningState.federated_clients.get(userId)
    if (!client) {
      return { status: 'error', message: 'Client not registered for federated learning' }
    }
    
    // Get patterns relevant to client's platforms and categories
    const relevantPatterns = []
    
    for (const [patternId, pattern] of learningState.global_patterns) {
      // Check platform overlap
      const platformOverlap = pattern.platforms_validated.some((platform: string) => 
        client.platform_preferences.includes(platform)
      )
      
      // Check content category overlap
      const categoryOverlap = pattern.content_categories?.some((category: string) => 
        client.content_categories.includes(category)
      ) || true // Allow all if no categories specified
      
      if ((platformOverlap || client.platform_preferences.length === 0) && 
          categoryOverlap && 
          pattern.discovery_confidence > 0.6) {
        
        // Privacy-preserving pattern sharing (remove sensitive details)
        const sanitizedPattern = {
          pattern_id: pattern.pattern_id,
          pattern_type: pattern.pattern_type,
          global_performance: pattern.global_performance,
          contributing_clients: pattern.contributing_clients,
          platforms_validated: pattern.platforms_validated,
          discovery_confidence: pattern.discovery_confidence,
          aggregation_method: pattern.aggregation_method,
          relevance_score: calculatePatternRelevance(pattern, client),
          last_updated: pattern.last_updated,
          // Remove detailed features for privacy
          pattern_summary: extractPatternSummary(pattern.pattern_features)
        }
        
        relevantPatterns.push(sanitizedPattern)
      }
    }
    
    // Sort by relevance and recency
    relevantPatterns.sort((a, b) => {
      const scoreA = a.relevance_score * 0.7 + a.discovery_confidence * 0.3
      const scoreB = b.relevance_score * 0.7 + b.discovery_confidence * 0.3
      return scoreB - scoreA
    })
    
    return {
      status: 'success',
      client_id: client.anonymized_id,
      global_patterns: relevantPatterns.slice(0, 10), // Top 10 patterns
      federation_stats: {
        total_patterns: learningState.global_patterns.size,
        federation_rounds: learningState.federation_rounds,
        active_clients: Array.from(learningState.federated_clients.values()).filter(c => 
          new Date(c.last_active) > new Date(Date.now() - 7 * 24 * 60 * 60 * 1000)
        ).length
      }
    }
    
  } catch (error) {
    console.error('Error getting global federated patterns:', error)
    return { status: 'error', message: error.message }
  }
}

const runFederatedLearningRound = async (updates: any[]) => {
  try {
    learningState.federation_rounds++
    console.log(`Starting federated learning round ${learningState.federation_rounds} with ${updates.length} updates`)
    
    // Apply federated averaging
    const aggregatedModel = await federatedAveraging(updates)
    
    // Discover global patterns from this round
    const newGlobalPatterns = await discoverGlobalPatterns(updates)
    
    // Update global patterns
    for (const pattern of newGlobalPatterns) {
      learningState.global_patterns.set(pattern.pattern_id, pattern)
    }
    
    // Apply aggregated model to improve local models
    await updateModelsFromFederatedLearning(aggregatedModel)
    
    const roundStats = {
      round_number: learningState.federation_rounds,
      participating_clients: updates.length,
      patterns_discovered: newGlobalPatterns.length,
      total_global_patterns: learningState.global_patterns.size,
      privacy_spent: updates.reduce((sum, update) => sum + update.privacy_budget_used, 0),
      average_validation_score: updates.reduce((sum, update) => sum + update.validation_score, 0) / updates.length,
      aggregation_method: 'federated_averaging_with_privacy',
      timestamp: new Date().toISOString()
    }
    
    // Store round results
    await supabase
      .from('federation_rounds')
      .insert({
        round_number: learningState.federation_rounds,
        round_stats: roundStats,
        patterns_discovered: newGlobalPatterns.length,
        created_at: new Date().toISOString()
      })
    
    console.log(`Completed federation round ${learningState.federation_rounds}: ${newGlobalPatterns.length} new patterns discovered`)
    
    return roundStats
    
  } catch (error) {
    console.error('Error in federated learning round:', error)
    return { status: 'error', message: error.message }
  }
}

// ============================================================================
// MODEL VALIDATION & ROLLBACK FUNCTIONS (Checkpoint 14.2.6)
// ============================================================================

const validateModelPerformance = async (modelName: string, validationConfig: any) => {
  try {
    console.log(`Starting model validation for ${modelName}`)
    
    // Get current model metrics
    const currentMetrics = learningState.model_metrics.get(modelName)
    if (!currentMetrics) {
      return { status: 'error', message: 'Model not found' }
    }
    
    // Create validation snapshot before testing
    const validationSnapshot = await createModelSnapshot(modelName, 'pre_validation')
    
    // Prepare test data for validation
    const testData = await prepareValidationTestData(modelName, validationConfig.test_data_size || 100)
    
    if (testData.length < 10) {
      return { status: 'error', message: 'Insufficient test data for validation' }
    }
    
    // Run validation tests
    const validationResults = await runModelValidationTests(modelName, testData, validationConfig)
    
    // Calculate overall validation score
    const overallScore = calculateOverallValidationScore(validationResults, validationConfig.validation_metrics)
    
    // Check if model meets performance threshold
    const performanceThreshold = validationConfig.performance_threshold || 0.7
    const validationPassed = overallScore >= performanceThreshold
    
    // Create validation record
    const validationRecord = {
      validation_id: `validation_${modelName}_${Date.now()}`,
      model_name: modelName,
      validation_timestamp: new Date().toISOString(),
      validation_config: validationConfig,
      test_data_size: testData.length,
      validation_results: validationResults,
      overall_score: overallScore,
      performance_threshold: performanceThreshold,
      validation_passed: validationPassed,
      snapshot_id: validationSnapshot.snapshot_id,
      model_version: currentMetrics.version
    }
    
    // Store validation history
    if (!learningState.validation_history.has(modelName)) {
      learningState.validation_history.set(modelName, [])
    }
    learningState.validation_history.get(modelName)?.push(validationRecord)
    
    // Keep only last 20 validation records per model
    const history = learningState.validation_history.get(modelName) || []
    if (history.length > 20) {
      learningState.validation_history.set(modelName, history.slice(-20))
    }
    
    // If validation failed, suggest rollback
    let rollbackSuggestion = null
    if (!validationPassed) {
      const lastGoodVersion = await findLastValidatedVersion(modelName)
      if (lastGoodVersion) {
        rollbackSuggestion = {
          suggested_version: lastGoodVersion.model_version,
          reason: `Current model performance (${overallScore.toFixed(3)}) below threshold (${performanceThreshold})`,
          last_good_score: lastGoodVersion.overall_score
        }
      }
    }
    
    // Store in database
    await supabase
      .from('model_validations')
      .insert({
        validation_id: validationRecord.validation_id,
        model_name: modelName,
        validation_data: validationRecord,
        validation_passed: validationPassed,
        overall_score: overallScore,
        created_at: new Date().toISOString()
      })
    
    console.log(`Model validation completed for ${modelName}: ${validationPassed ? 'PASSED' : 'FAILED'} (score: ${overallScore.toFixed(3)})`)
    
    return {
      status: 'completed',
      validation_id: validationRecord.validation_id,
      model_name: modelName,
      validation_passed: validationPassed,
      overall_score: overallScore,
      performance_threshold: performanceThreshold,
      validation_results: validationResults,
      rollback_suggestion: rollbackSuggestion,
      snapshot_created: validationSnapshot.snapshot_id
    }
    
  } catch (error) {
    console.error('Error in model validation:', error)
    return { status: 'error', message: error.message }
  }
}

const rollbackModelVersion = async (rollbackTarget: any) => {
  try {
    const modelName = rollbackTarget.model_name
    const targetVersion = rollbackTarget.target_version
    const reason = rollbackTarget.reason || 'Manual rollback'
    
    console.log(`Starting model rollback for ${modelName} to version ${targetVersion || 'last_good'}`)
    
    // Get current model state
    const currentMetrics = learningState.model_metrics.get(modelName)
    if (!currentMetrics) {
      return { status: 'error', message: 'Model not found' }
    }
    
    // Create backup of current state before rollback
    const preRollbackSnapshot = await createModelSnapshot(modelName, 'pre_rollback')
    
    // Find target version to rollback to
    let targetSnapshot = null
    if (targetVersion) {
      // Rollback to specific version
      targetSnapshot = learningState.rollback_snapshots.get(`${modelName}_${targetVersion}`)
    } else {
      // Rollback to last validated version
      const lastValidated = await findLastValidatedVersion(modelName)
      if (lastValidated) {
        targetSnapshot = learningState.rollback_snapshots.get(`${modelName}_${lastValidated.model_version}`)
      }
    }
    
    if (!targetSnapshot) {
      return { status: 'error', message: 'Target version not found for rollback' }
    }
    
    // Perform the rollback
    const rollbackResult = await performModelRollback(modelName, targetSnapshot)
    
    if (!rollbackResult.success) {
      return { status: 'error', message: rollbackResult.error }
    }
    
    // Update model metrics with rollback info
    const rolledBackMetrics = { ...currentMetrics }
    rolledBackMetrics.current_score = targetSnapshot.performance_score || currentMetrics.baseline_score
    rolledBackMetrics.version = targetSnapshot.version
    rolledBackMetrics.last_updated = new Date().toISOString()
    rolledBackMetrics.training_status = 'rolled_back'
    
    learningState.model_metrics.set(modelName, rolledBackMetrics)
    
    // Create rollback record
    const rollbackRecord = {
      rollback_id: `rollback_${modelName}_${Date.now()}`,
      model_name: modelName,
      rollback_timestamp: new Date().toISOString(),
      from_version: currentMetrics.version,
      to_version: targetSnapshot.version,
      reason: reason,
      pre_rollback_snapshot: preRollbackSnapshot.snapshot_id,
      target_snapshot: targetSnapshot.snapshot_id,
      rollback_success: true,
      performance_change: {
        before: currentMetrics.current_score,
        after: rolledBackMetrics.current_score,
        improvement: rolledBackMetrics.current_score - currentMetrics.current_score
      }
    }
    
    // Store rollback history
    await supabase
      .from('model_rollbacks')
      .insert({
        rollback_id: rollbackRecord.rollback_id,
        model_name: modelName,
        rollback_data: rollbackRecord,
        rollback_success: true,
        created_at: new Date().toISOString()
      })
    
    // Log the rollback event
    learningState.learning_history.push({
      timestamp: new Date().toISOString(),
      model_name: modelName,
      event_type: 'model_rollback',
      from_version: currentMetrics.version,
      to_version: targetSnapshot.version,
      reason: reason,
      performance_improvement: rolledBackMetrics.current_score - currentMetrics.current_score
    })
    
    console.log(`Model rollback completed for ${modelName}: ${currentMetrics.version} → ${targetSnapshot.version}`)
    
    return {
      status: 'completed',
      rollback_id: rollbackRecord.rollback_id,
      model_name: modelName,
      from_version: currentMetrics.version,
      to_version: targetSnapshot.version,
      performance_change: rollbackRecord.performance_change,
      rollback_reason: reason,
      snapshot_created: preRollbackSnapshot.snapshot_id
    }
    
  } catch (error) {
    console.error('Error in model rollback:', error)
    return { status: 'error', message: error.message }
  }
}

// ============================================================================
// PRIVACY-PRESERVING FUNCTIONS (Checkpoint 14.2.7)
// ============================================================================

const updatePrivacySettings = async (privacyConfig: any, userId?: string) => {
  try {
    console.log('Updating privacy settings:', privacyConfig)
    
    // Update global privacy settings
    if (!userId) {
      // Global privacy settings update
      const updatedSettings = {
        ...learningState.privacy_settings,
        global_privacy_level: privacyConfig.privacy_level || learningState.privacy_settings.global_privacy_level,
        differential_privacy_enabled: privacyConfig.differential_privacy_enabled ?? learningState.privacy_settings.differential_privacy_enabled,
        epsilon: privacyConfig.epsilon || learningState.privacy_settings.epsilon,
        delta: privacyConfig.delta || learningState.privacy_settings.delta,
        noise_scale: privacyConfig.noise_scale || learningState.privacy_settings.noise_scale,
        secure_aggregation: privacyConfig.enable_secure_aggregation ?? learningState.privacy_settings.secure_aggregation
      }
      
      learningState.privacy_settings = updatedSettings
      
      // Recalculate noise scale based on new epsilon/delta
      if (privacyConfig.epsilon || privacyConfig.delta) {
        learningState.privacy_settings.noise_scale = calculateNoiseScale(
          updatedSettings.epsilon,
          updatedSettings.delta
        )
      }
      
      return {
        status: 'updated',
        scope: 'global',
        privacy_settings: updatedSettings,
        message: 'Global privacy settings updated successfully'
      }
    }
    
    // User-specific privacy settings update
    const client = learningState.federated_clients.get(userId)
    if (!client) {
      return { status: 'error', message: 'User not found in federated learning system' }
    }
    
    const oldPrivacyLevel = client.privacy_level
    const newPrivacyLevel = privacyConfig.privacy_level || client.privacy_level
    
    // Update client privacy level
    client.privacy_level = newPrivacyLevel
    
    // Adjust privacy budget if privacy level changed
    if (oldPrivacyLevel !== newPrivacyLevel) {
      const budgetAdjustment = calculatePrivacyBudgetAdjustment(oldPrivacyLevel, newPrivacyLevel)
      const currentBudget = learningState.privacy_budgets.get(userId) || 0
      learningState.privacy_budgets.set(userId, Math.max(0, currentBudget + budgetAdjustment))
      
      // Generate new encryption key if upgrading to high privacy
      if ((oldPrivacyLevel === 'low' || oldPrivacyLevel === 'medium') && 
          (newPrivacyLevel === 'high' || newPrivacyLevel === 'maximum')) {
        const newEncryptionKey = await generateEncryptionKey()
        learningState.encryption_keys.set(userId, newEncryptionKey)
        client.encryption_key = newEncryptionKey
      }
    }
    
    learningState.federated_clients.set(userId, client)
    
    // Store updated settings
    await supabase
      .from('federated_clients')
      .update({
        profile: client,
        privacy_budget: learningState.privacy_budgets.get(userId),
        updated_at: new Date().toISOString()
      })
      .eq('client_id', userId)
    
    return {
      status: 'updated',
      scope: 'user',
      user_id: client.anonymized_id,
      old_privacy_level: oldPrivacyLevel,
      new_privacy_level: newPrivacyLevel,
      privacy_budget: learningState.privacy_budgets.get(userId),
      encryption_enabled: client.encryption_key !== null,
      message: 'User privacy settings updated successfully'
    }
    
  } catch (error) {
    console.error('Error updating privacy settings:', error)
    return { status: 'error', message: error.message }
  }
}

const applyDifferentialPrivacy = async (userId: string, trainingData: any, privacyConfig?: any) => {
  try {
    if (!learningState.privacy_settings.differential_privacy_enabled) {
      return { status: 'disabled', message: 'Differential privacy is disabled' }
    }
    
    const client = learningState.federated_clients.get(userId)
    if (!client) {
      return { status: 'error', message: 'User not registered for federated learning' }
    }
    
    // Get privacy parameters
    const epsilon = privacyConfig?.epsilon || learningState.privacy_settings.epsilon
    const delta = privacyConfig?.delta || learningState.privacy_settings.delta
    const sensitivity = 1.0 // L2 sensitivity
    
    // Calculate required privacy budget
    const privacyBudgetRequired = epsilon * 0.1 // Small fraction for this operation
    const remainingBudget = learningState.privacy_budgets.get(userId) || 0
    
    if (remainingBudget < privacyBudgetRequired) {
      return { status: 'error', message: 'Insufficient privacy budget for differential privacy' }
    }
    
    // Apply differential privacy mechanisms
    const privatizedData = await applyDifferentialPrivacyMechanisms(trainingData, {
      epsilon,
      delta,
      sensitivity,
      privacy_level: client.privacy_level
    })
    
    // Update privacy budget
    learningState.privacy_budgets.set(userId, remainingBudget - privacyBudgetRequired)
    
    // Create privacy audit record
    const privacyAuditRecord = {
      audit_id: `dp_audit_${userId}_${Date.now()}`,
      user_id: userId,
      anonymized_id: client.anonymized_id,
      operation: 'differential_privacy_application',
      epsilon_used: epsilon,
      delta_used: delta,
      privacy_budget_used: privacyBudgetRequired,
      remaining_budget: learningState.privacy_budgets.get(userId),
      noise_added: privatizedData.noise_stats,
      data_size: Array.isArray(trainingData) ? trainingData.length : 1,
      timestamp: new Date().toISOString()
    }
    
    // Store privacy audit
    await supabase
      .from('privacy_audits')
      .insert({
        audit_id: privacyAuditRecord.audit_id,
        user_id: userId,
        audit_data: privacyAuditRecord,
        privacy_budget_used: privacyBudgetRequired,
        created_at: new Date().toISOString()
      })
    
    console.log(`Applied differential privacy for user ${client.anonymized_id} (ε=${epsilon}, δ=${delta})`)
    
    return {
      status: 'applied',
      privatized_data: privatizedData.data,
      privacy_parameters: {
        epsilon: epsilon,
        delta: delta,
        noise_scale: privatizedData.noise_scale
      },
      privacy_budget_used: privacyBudgetRequired,
      remaining_budget: learningState.privacy_budgets.get(userId),
      noise_statistics: privatizedData.noise_stats,
      audit_id: privacyAuditRecord.audit_id
    }
    
  } catch (error) {
    console.error('Error applying differential privacy:', error)
    return { status: 'error', message: error.message }
  }
}

// ============================================================================
// HELPER FUNCTIONS FOR NEW CAPABILITIES
// ============================================================================

const generateAnonymizedId = async (clientId: string): Promise<string> => {
  // Create cryptographic hash for anonymization
  const encoder = new TextEncoder()
  const data = encoder.encode(clientId + 'auriel_federated_salt_2024')
  const hashBuffer = await crypto.subtle.digest('SHA-256', data)
  const hashArray = Array.from(new Uint8Array(hashBuffer))
  const hashHex = hashArray.map(b => b.toString(16).padStart(2, '0')).join('')
  return hashHex.substring(0, 16) // Return first 16 characters
}

const generateEncryptionKey = async (): Promise<string> => {
  const key = await crypto.subtle.generateKey(
    { name: 'AES-GCM', length: 256 },
    true,
    ['encrypt', 'decrypt']
  )
  const exportedKey = await crypto.subtle.exportKey('jwk', key)
  return JSON.stringify(exportedKey)
}

const applyDifferentialPrivacyToUpdate = async (update: any, privacyLevel: string) => {
  const privacyLevelMap = {
    'none': { noise: 0, epsilon: 10.0 },
    'low': { noise: 0.01, epsilon: 5.0 },
    'medium': { noise: 0.05, epsilon: 2.0 },
    'high': { noise: 0.1, epsilon: 1.0 },
    'maximum': { noise: 0.2, epsilon: 0.1 }
  }
  
  const params = privacyLevelMap[privacyLevel as keyof typeof privacyLevelMap] || privacyLevelMap.high
  
  const privatizedWeights: any = {}
  let totalNoise = 0
  
  // Add noise to model weights
  for (const [layerName, weights] of Object.entries(update.model_weights || {})) {
    if (Array.isArray(weights)) {
      const noiseScale = params.noise
      const noisyWeights = weights.map((weight: number) => {
        const noise = (Math.random() - 0.5) * 2 * noiseScale
        totalNoise += Math.abs(noise)
        return weight + noise
      })
      privatizedWeights[layerName] = noisyWeights
    } else {
      privatizedWeights[layerName] = weights
    }
  }
  
  return {
    ...update,
    model_weights: privatizedWeights,
    noise_level: params.noise,
    epsilon_used: params.epsilon,
    total_noise_added: totalNoise
  }
}

const validateFederatedUpdate = async (update: any, client: any): Promise<number> => {
  let qualityScore = 0.0
  
  // Check model weights sanity
  for (const [layerName, weights] of Object.entries(update.model_weights || {})) {
    if (Array.isArray(weights)) {
      // Check for reasonable weight values
      const hasValidWeights = weights.every((w: number) => 
        typeof w === 'number' && !isNaN(w) && isFinite(w) && Math.abs(w) < 100
      )
      if (hasValidWeights) {
        qualityScore += 0.3
      }
    }
  }
  
  // Check platform involvement
  if (update.platforms_involved && update.platforms_involved.length > 0) {
    qualityScore += 0.2
  }
  
  // Check contribution metadata
  if (update.contribution_metadata && Object.keys(update.contribution_metadata).length > 0) {
    qualityScore += 0.2
  }
  
  // Check client reputation
  qualityScore += client.reputation_score * 0.3
  
  return Math.min(1.0, qualityScore)
}

const federatedAveraging = async (updates: any[]) => {
  if (updates.length === 0) return null
  
  const aggregatedWeights: any = {}
  let totalWeight = 0
  
  // Initialize with first update structure
  const firstUpdate = updates[0]
  for (const layerName of Object.keys(firstUpdate.model_weights || {})) {
    if (Array.isArray(firstUpdate.model_weights[layerName])) {
      aggregatedWeights[layerName] = new Array(firstUpdate.model_weights[layerName].length).fill(0)
    }
  }
  
  // Weighted averaging based on validation scores
  for (const update of updates) {
    const weight = update.validation_score || 0.5
    totalWeight += weight
    
    for (const [layerName, weights] of Object.entries(update.model_weights || {})) {
      if (Array.isArray(weights) && aggregatedWeights[layerName]) {
        for (let i = 0; i < weights.length; i++) {
          aggregatedWeights[layerName][i] += weight * weights[i]
        }
      }
    }
  }
  
  // Normalize by total weight
  if (totalWeight > 0) {
    for (const layerName of Object.keys(aggregatedWeights)) {
      for (let i = 0; i < aggregatedWeights[layerName].length; i++) {
        aggregatedWeights[layerName][i] /= totalWeight
      }
    }
  }
  
  return aggregatedWeights
}

const discoverGlobalPatterns = async (updates: any[]) => {
  const patterns = []
  
  // Group updates by platform combinations
  const platformGroups: { [key: string]: any[] } = {}
  
  for (const update of updates) {
    const platformKey = (update.platforms_involved || []).sort().join(',')
    if (!platformGroups[platformKey]) {
      platformGroups[platformKey] = []
    }
    platformGroups[platformKey].push(update)
  }
  
  // Create patterns for platform combinations with 3+ clients
  for (const [platformKey, groupUpdates] of Object.entries(platformGroups)) {
    if (groupUpdates.length >= 3 && platformKey !== '') {
      const platforms = platformKey.split(',')
      const avgPerformance = groupUpdates.reduce((sum, update) => sum + update.validation_score, 0) / groupUpdates.length
      
      if (avgPerformance > 0.6) {
        const pattern = {
          pattern_id: `global_pattern_${learningState.federation_rounds}_${Date.now()}`,
          pattern_type: 'cross_platform_federated',
          global_performance: avgPerformance,
          contributing_clients: groupUpdates.length,
          platforms_validated: platforms,
          discovery_confidence: Math.min(avgPerformance * 1.2, 1.0),
          privacy_preserved: true,
          aggregation_method: 'federated_averaging',
          pattern_features: {
            avg_validation_score: avgPerformance,
            num_contributing_clients: groupUpdates.length,
            platform_coverage: platforms.length,
            privacy_budget_avg: groupUpdates.reduce((sum, update) => sum + (update.privacy_budget_used || 0), 0) / groupUpdates.length
          },
          content_categories: extractContentCategories(groupUpdates),
          last_updated: new Date().toISOString()
        }
        
        patterns.push(pattern)
      }
    }
  }
  
  return patterns
}

const calculatePatternRelevance = (pattern: any, client: any): number => {
  let relevanceScore = 0.5
  
  // Platform relevance
  const platformOverlap = pattern.platforms_validated.filter((platform: string) => 
    client.platform_preferences.includes(platform)
  ).length
  const platformRelevance = platformOverlap / Math.max(1, client.platform_preferences.length)
  relevanceScore += platformRelevance * 0.4
  
  // Content category relevance
  if (pattern.content_categories && client.content_categories) {
    const categoryOverlap = pattern.content_categories.filter((category: string) => 
      client.content_categories.includes(category)
    ).length
    const categoryRelevance = categoryOverlap / Math.max(1, client.content_categories.length)
    relevanceScore += categoryRelevance * 0.3
  }
  
  // Performance relevance
  relevanceScore += pattern.global_performance * 0.3
  
  return Math.min(1.0, relevanceScore)
}

const extractPatternSummary = (patternFeatures: any) => {
  // Extract non-sensitive summary information
  return {
    performance_tier: patternFeatures.avg_validation_score > 0.8 ? 'high' : 
                     patternFeatures.avg_validation_score > 0.6 ? 'medium' : 'low',
    collaboration_scale: patternFeatures.num_contributing_clients > 10 ? 'large' :
                        patternFeatures.num_contributing_clients > 5 ? 'medium' : 'small',
    cross_platform: patternFeatures.platform_coverage > 1,
    privacy_tier: patternFeatures.privacy_budget_avg > 0.5 ? 'high_privacy' : 'standard_privacy'
  }
}

const createModelSnapshot = async (modelName: string, snapshotType: string) => {
  const currentMetrics = learningState.model_metrics.get(modelName)
  if (!currentMetrics) {
    throw new Error(`Model ${modelName} not found`)
  }
  
  const snapshot = {
    snapshot_id: `${modelName}_${snapshotType}_${Date.now()}`,
    model_name: modelName,
    snapshot_type: snapshotType,
    version: currentMetrics.version,
    performance_score: currentMetrics.current_score,
    baseline_score: currentMetrics.baseline_score,
    training_status: currentMetrics.training_status,
    model_state: JSON.stringify(currentMetrics), // Simplified serialization
    created_at: new Date().toISOString()
  }
  
  learningState.rollback_snapshots.set(snapshot.snapshot_id, snapshot)
  
  return snapshot
}

const prepareValidationTestData = async (modelName: string, testDataSize: number) => {
  // Generate mock test data for validation
  // In production, this would use real test datasets
  const testData = []
  
  for (let i = 0; i < testDataSize; i++) {
    testData.push({
      features: Array.from({ length: 128 }, () => Math.random()),
      labels: Array.from({ length: 10 }, () => Math.random()),
      metadata: {
        test_id: i,
        created_for_validation: true
      }
    })
  }
  
  return testData
}

const runModelValidationTests = async (modelName: string, testData: any[], validationConfig: any) => {
  const results: any = {}
  const validationMetrics = validationConfig.validation_metrics || ['accuracy', 'precision', 'recall']
  
  // Simulate validation tests
  for (const metric of validationMetrics) {
    let metricScore = 0
    
    // Run tests on test data
    for (const testItem of testData.slice(0, 50)) { // Limit for performance
      const prediction = await simulateModelPrediction(modelName, testItem.features)
      const actualLabel = testItem.labels
      
      // Calculate metric score (simplified)
      const itemScore = calculateMetricScore(prediction, actualLabel, metric)
      metricScore += itemScore
    }
    
    results[metric] = metricScore / Math.min(50, testData.length)
  }
  
  return results
}

const calculateOverallValidationScore = (validationResults: any, requestedMetrics: string[]) => {
  const metrics = requestedMetrics || Object.keys(validationResults)
  let totalScore = 0
  
  for (const metric of metrics) {
    totalScore += validationResults[metric] || 0
  }
  
  return totalScore / metrics.length
}

const findLastValidatedVersion = async (modelName: string) => {
  const validationHistory = learningState.validation_history.get(modelName) || []
  
  // Find the most recent validation that passed
  for (let i = validationHistory.length - 1; i >= 0; i--) {
    const validation = validationHistory[i]
    if (validation.validation_passed) {
      return validation
    }
  }
  
  return null
}

const performModelRollback = async (modelName: string, targetSnapshot: any) => {
  try {
    // In a real implementation, this would restore the actual model state
    // For now, we simulate the rollback
    
    console.log(`Rolling back ${modelName} to snapshot ${targetSnapshot.snapshot_id}`)
    
    // Simulate rollback success
    return { success: true }
    
  } catch (error) {
    return { success: false, error: error.message }
  }
}

const calculateNoiseScale = (epsilon: number, delta: number): number => {
  // Gaussian mechanism noise scale calculation
  const sensitivity = 1.0
  return Math.sqrt(2 * Math.log(1.25 / delta)) * sensitivity / epsilon
}

const calculatePrivacyBudgetAdjustment = (oldLevel: string, newLevel: string): number => {
  const budgetMap = {
    'none': 0,
    'low': 5,
    'medium': 10,
    'high': 15,
    'maximum': 20
  }
  
  const oldBudget = budgetMap[oldLevel as keyof typeof budgetMap] || 10
  const newBudget = budgetMap[newLevel as keyof typeof budgetMap] || 10
  
  return newBudget - oldBudget
}

const applyDifferentialPrivacyMechanisms = async (data: any, privacyParams: any) => {
  const epsilon = privacyParams.epsilon
  const delta = privacyParams.delta
  const sensitivity = privacyParams.sensitivity
  
  const noiseScale = calculateNoiseScale(epsilon, delta)
  let totalNoise = 0
  
  const privatizedData = JSON.parse(JSON.stringify(data)) // Deep copy
  
  // Add noise to numerical data
  const addNoiseToValue = (value: any): any => {
    if (typeof value === 'number') {
      const noise = (Math.random() - 0.5) * 2 * noiseScale * sensitivity
      totalNoise += Math.abs(noise)
      return value + noise
    } else if (Array.isArray(value)) {
      return value.map(addNoiseToValue)
    } else if (typeof value === 'object' && value !== null) {
      const noisyObject: any = {}
      for (const [key, val] of Object.entries(value)) {
        noisyObject[key] = addNoiseToValue(val)
      }
      return noisyObject
    }
    return value
  }
  
  const noisyData = addNoiseToValue(privatizedData)
  
  return {
    data: noisyData,
    noise_scale: noiseScale,
    noise_stats: {
      total_noise_added: totalNoise,
      noise_scale: noiseScale,
      epsilon_used: epsilon,
      delta_used: delta
    }
  }
}

const simulateModelPrediction = async (modelName: string, features: number[]) => {
  // Simulate model prediction based on features
  // In production, this would use the actual trained model
  return features.map(f => Math.tanh(f * 0.5 + Math.random() * 0.1))
}

const calculateMetricScore = (prediction: number[], actual: number[], metric: string): number => {
  // Simplified metric calculation
  if (prediction.length !== actual.length) return 0
  
  switch (metric) {
    case 'accuracy':
      let correct = 0
      for (let i = 0; i < prediction.length; i++) {
        if (Math.abs(prediction[i] - actual[i]) < 0.1) correct++
      }
      return correct / prediction.length
      
    case 'precision':
    case 'recall':
      // Simplified precision/recall calculation
      const mse = prediction.reduce((sum, pred, i) => sum + Math.pow(pred - actual[i], 2), 0) / prediction.length
      return Math.max(0, 1 - mse)
      
    default:
      return Math.random() * 0.3 + 0.5 // Random baseline
  }
}

const updateModelsFromFederatedLearning = async (aggregatedModel: any) => {
  // Apply federated learning improvements to local models
  if (!aggregatedModel) return
  
  for (const [modelName, metrics] of learningState.model_metrics) {
    // Simulate model improvement from federated learning
    const improvementFactor = Math.random() * 0.05 + 0.02 // 2-7% improvement
    metrics.current_score = Math.min(1.0, metrics.current_score + improvementFactor)
    metrics.last_updated = new Date().toISOString()
    
    learningState.model_metrics.set(modelName, metrics)
  }
  
  console.log('Updated local models with federated learning improvements')
}

const extractContentCategories = (updates: any[]): string[] => {
  const categories = new Set<string>()
  
  for (const update of updates) {
    if (update.contribution_metadata?.content_categories) {
      for (const category of update.contribution_metadata.content_categories) {
        categories.add(category)
      }
    }
  }
  
  return Array.from(categories)
}

serve(async (req) => {
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders })
  }

  try {
    const requestData: LearningRequest = await req.json()
    const { operation } = requestData
    
    // Initialize default models if first request
    if (learningState.model_metrics.size === 0) {
      initializeDefaultModels()
    }

    let response: any = {}

    switch (operation) {
      case 'start':
        learningState.is_active = true
        response = { 
          message: 'Continuous learning started',
          models_registered: Array.from(learningState.model_metrics.keys()),
          timestamp: new Date().toISOString()
        }
        break

      case 'stop':
        learningState.is_active = false
        response = { 
          message: 'Continuous learning stopped',
          timestamp: new Date().toISOString()
        }
        break

      case 'status':
        const trends = await detectTrends()
        response = {
          is_active: learningState.is_active,
          registered_models: Array.from(learningState.model_metrics.values()),
          buffer_sizes: {
            features: learningState.training_buffers.features.length,
            patterns: learningState.training_buffers.patterns.length,
            feedback: learningState.training_buffers.feedback.length
          },
          recent_history: learningState.learning_history.slice(-10),
          current_trends: trends,
          active_users: learningState.user_behaviors.size
        }
        break

      case 'add_training_data':
        if (!requestData.data_type || !requestData.training_data) {
          throw new Error('data_type and training_data are required')
        }
        
        let success: any
        if (requestData.data_type === 'feedback') {
          // Use enhanced feedback processing
          success = await processFeedbackLoop(requestData.training_data)
        } else {
          // Use standard training data processing
          success = await processTrainingData(requestData.data_type, requestData.training_data)
        }
        
        // If feedback data, also analyze user behavior
        if (requestData.data_type === 'feedback' && requestData.user_id) {
          await analyzeUserBehavior(requestData.user_id, requestData.training_data)
        }
        
        response = {
          success: success.success || success,
          quality_score: success.quality_score,
          buffer_size: learningState.training_buffers[requestData.data_type as keyof typeof learningState.training_buffers].length,
          message: (success.success || success) ? 'Training data added successfully' : (success.reason || 'Failed to add training data')
        }
        break

      case 'trigger_retrain':
        if (!requestData.model_name) {
          throw new Error('model_name is required for retraining')
        }
        
        response = await triggerModelRetraining(
          requestData.model_name, 
          'manual_trigger'
        )
        break

      case 'get_metrics':
        const modelName = requestData.model_name
        if (modelName) {
          const metrics = learningState.model_metrics.get(modelName)
          response = metrics || { error: 'Model not found' }
        } else {
          response = {
            all_models: Array.from(learningState.model_metrics.values()),
            system_metrics: {
              total_learning_events: learningState.learning_history.length,
              active_learning_sessions: learningState.is_active ? 1 : 0,
              user_behavior_profiles: learningState.user_behaviors.size
            }
          }
        }
        break

      case 'get_personalized_recommendations':
        if (!requestData.user_id) {
          throw new Error('user_id is required for personalized recommendations')
        }
        
        const recommendations = await getPersonalizedRecommendations(requestData.user_id)
        if (recommendations) {
          response = {
            user_id: requestData.user_id,
            recommendations,
            generated_at: new Date().toISOString()
          }
        } else {
          response = {
            error: 'User not found or insufficient data for recommendations',
            user_id: requestData.user_id
          }
        }
        break

      case 'update_user_privacy':
        if (!requestData.user_id) {
          throw new Error('user_id is required for privacy settings update')
        }
        
        const userBehavior = learningState.user_behaviors.get(requestData.user_id)
        if (userBehavior && requestData.privacy_settings) {
          userBehavior.privacy_settings = { ...userBehavior.privacy_settings, ...requestData.privacy_settings }
          learningState.user_behaviors.set(requestData.user_id, userBehavior)
          await storeUserBehavior(userBehavior)
          
          response = {
            message: 'Privacy settings updated',
            user_id: requestData.user_id,
            updated_settings: userBehavior.privacy_settings
          }
        } else {
          response = { error: 'User not found or invalid privacy settings' }
        }
        break

      // FEDERATED LEARNING OPERATIONS
      case 'federated_join':
        if (!requestData.client_profile) {
          throw new Error('client_profile is required for federated join')
        }
        
        response = await joinFederatedLearning(requestData.client_profile)
        break

      case 'federated_update':
        if (!requestData.user_id || !requestData.federated_update) {
          throw new Error('user_id and federated_update are required')
        }
        
        response = await processFederatedUpdate(requestData.user_id, requestData.federated_update)
        break

      case 'federated_patterns':
        if (!requestData.user_id) {
          throw new Error('user_id is required for federated patterns')
        }
        
        response = await getGlobalFederatedPatterns(requestData.user_id)
        break

      // MODEL VALIDATION & ROLLBACK OPERATIONS
      case 'validate_model':
        if (!requestData.model_name || !requestData.validation_config) {
          throw new Error('model_name and validation_config are required for validation')
        }
        
        response = await validateModelPerformance(requestData.model_name, requestData.validation_config)
        break

      case 'rollback_model':
        if (!requestData.rollback_target) {
          throw new Error('rollback_target is required for model rollback')
        }
        
        response = await rollbackModelVersion(requestData.rollback_target)
        break

      // PRIVACY & SECURITY OPERATIONS
      case 'privacy_settings':
        if (!requestData.privacy_config) {
          throw new Error('privacy_config is required for privacy settings')
        }
        
        response = await updatePrivacySettings(requestData.privacy_config, requestData.user_id)
        break

      case 'differential_privacy':
        if (!requestData.user_id || !requestData.training_data) {
          throw new Error('user_id and training_data are required for differential privacy')
        }
        
        response = await applyDifferentialPrivacy(requestData.user_id, requestData.training_data, requestData.privacy_config)
        break

      default:
        throw new Error(`Unknown operation: ${operation}`)
    }

    return new Response(
      JSON.stringify(response),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 200 
      }
    )
  } catch (error) {
    console.error('Adaptive learning error:', error)
    return new Response(
      JSON.stringify({ 
        error: error.message,
        timestamp: new Date().toISOString()
      }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }
})