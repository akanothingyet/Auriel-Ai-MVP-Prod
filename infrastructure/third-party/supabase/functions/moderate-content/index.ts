import { serve } from "https://deno.land/std@0.168.0/http/server.ts"

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

// AI Bridge Configuration
const AI_BRIDGE_CONFIG = {
  bridge_url: Deno.env.get('AI_BRIDGE_URL') || Deno.env.get('AI_ORCHESTRATOR_URL') || Deno.env.get('AI_SERVICE_URL') || 'http://vcom-tunnel:8001',
  api_key: Deno.env.get('AI_BRIDGE_API_KEY') || 'dev-key',
  timeout: 30000, // 30 seconds
  max_retries: 2
}

interface ModerationRequest {
  video_id: string
  content_path?: string
  text_content?: string
  image_frames?: string[]
  moderation_types?: string[]
  platforms?: string[]
  strict_mode?: boolean
  target_audience?: string // 'children' | 'teen' | 'adult' | 'all'
  monetization_intent?: boolean
}

interface ModerationResult {
  category: string
  risk_level: string
  confidence_score: number
  details: string
  flags: string[]
  timestamp: number
  processing_time?: number
  platform_compliance?: Record<string, any>
  recommendations?: string[]
  age_rating?: string
  age_appropriateness?: {
    rating: string // G, PG, PG13, R, NC17
    confidence: number
    reasons: string[]
    platform_ratings: Record<string, string>
    content_descriptors: string[]
  }
}

// Age Appropriateness Scoring System - Checkpoint 13.3.5
async function analyzeAgeAppropriateness(
  contentPath?: string, 
  textContent?: string, 
  imageFrames?: string[], 
  platforms?: string[]
): Promise<ModerationResult> {
  try {
    const payload = {
      content_path: contentPath,
      text_content: textContent,
      image_frames: imageFrames || [],
      platforms: platforms || ['youtube', 'tiktok', 'instagram']
    }

    const result = await callAIBridge('age-appropriateness-analyzer', payload)
    
    // Map numeric age rating to letter rating
    const ageRatingMap: Record<number, string> = {
      0: 'G',    // General Audiences
      1: 'PG',   // Parental Guidance
      2: 'PG13', // Parents Strongly Cautioned
      3: 'R',    // Restricted
      4: 'NC17'  // Adults Only
    }

    const letterRating = ageRatingMap[result.age_rating] || 'PG13'
    
    // Platform-specific age rating mapping
    const platformRatings: Record<string, string> = {}
    if (platforms) {
      for (const platform of platforms) {
        switch (platform) {
          case 'youtube':
            platformRatings[platform] = mapToYouTubeRating(letterRating)
            break
          case 'tiktok':
            platformRatings[platform] = mapToTikTokRating(letterRating)
            break
          case 'instagram':
            platformRatings[platform] = mapToInstagramRating(letterRating)
            break
          default:
            platformRatings[platform] = letterRating
        }
      }
    }

    return {
      category: 'age_appropriateness',
      risk_level: result.age_rating >= 3 ? 'high' : result.age_rating >= 2 ? 'moderate' : 'low',
      confidence_score: result.confidence_score || 0.8,
      details: `Content rated ${letterRating} - ${result.explanation || 'Age-appropriate analysis completed'}`,
      flags: [
        ...(result.violence_indicators ? ['violence'] : []),
        ...(result.language_concerns ? ['language'] : []),
        ...(result.sexual_content ? ['sexual_content'] : []),
        ...(result.substance_use ? ['substance_use'] : []),
        ...(result.disturbing_content ? ['disturbing_content'] : [])
      ],
      timestamp: Date.now(),
      processing_time: result.processing_time,
      age_rating: letterRating,
      age_appropriateness: {
        rating: letterRating,
        confidence: result.confidence_score || 0.8,
        reasons: result.rating_reasons || [],
        platform_ratings: platformRatings,
        content_descriptors: result.content_descriptors || []
      },
      platform_compliance: result.platform_compliance || {},
      recommendations: [
        ...generateAgeAppropriateRecommendations(letterRating, result),
        ...(result.recommendations || [])
      ]
    }
  } catch (error) {
    console.error('Age appropriateness analysis failed:', error)
    return {
      category: 'age_appropriateness',
      risk_level: 'unknown',
      confidence_score: 0.0,
      details: 'Age appropriateness analysis failed - manual review required',
      flags: ['analysis_error'],
      timestamp: Date.now(),
      age_rating: 'PG13', // Default to safe rating
      recommendations: ['Manual age rating review recommended']
    }
  }
}

// Platform-specific rating mapping functions
function mapToYouTubeRating(rating: string): string {
  const mapping: Record<string, string> = {
    'G': 'All Ages',
    'PG': 'Suitable for Most',
    'PG13': 'Teen+',
    'R': 'Mature 17+',
    'NC17': 'Adults Only'
  }
  return mapping[rating] || 'Teen+'
}

function mapToTikTokRating(rating: string): string {
  const mapping: Record<string, string> = {
    'G': 'Everyone',
    'PG': 'Teen+',
    'PG13': 'Mature',
    'R': 'Adults Only',
    'NC17': 'Restricted'
  }
  return mapping[rating] || 'Mature'
}

function mapToInstagramRating(rating: string): string {
  const mapping: Record<string, string> = {
    'G': 'General',
    'PG': 'Sensitive Content Warning',
    'PG13': 'Restricted',
    'R': 'Adults Only',
    'NC17': 'Prohibited'
  }
  return mapping[rating] || 'Restricted'
}

// Platform-Specific Moderation Rule Enforcement - Checkpoint 13.3.6
async function enforcePlatformSpecificRules(
  results: ModerationResult[], 
  platforms: string[], 
  targetAudience?: string,
  monetizationIntent?: boolean
): Promise<{
  platform_violations: Record<string, any>
  severity_scores: Record<string, number>
  compliance_status: Record<string, string>
  enforcement_actions: Record<string, string[]>
}> {
  const platformViolations: Record<string, any> = {}
  const severityScores: Record<string, number> = {}
  const complianceStatus: Record<string, string> = {}
  const enforcementActions: Record<string, string[]> = {}

  for (const platform of platforms) {
    const platformAnalysis = await analyzePlatformCompliance(
      platform, 
      results, 
      targetAudience, 
      monetizationIntent
    )
    
    platformViolations[platform] = platformAnalysis.violations
    severityScores[platform] = platformAnalysis.severity_score
    complianceStatus[platform] = platformAnalysis.compliance_status
    enforcementActions[platform] = platformAnalysis.enforcement_actions
  }

  return {
    platform_violations: platformViolations,
    severity_scores: severityScores,
    compliance_status: complianceStatus,
    enforcement_actions: enforcementActions
  }
}

// Analyze compliance for specific platform
async function analyzePlatformCompliance(
  platform: string, 
  results: ModerationResult[], 
  targetAudience?: string, 
  monetizationIntent?: boolean
): Promise<{
  violations: any[]
  severity_score: number
  compliance_status: string
  enforcement_actions: string[]
}> {
  const violations: any[] = []
  const enforcementActions: string[] = []
  let severityScore = 0

  switch (platform) {
    case 'youtube':
      return analyzeYouTubeCompliance(results, targetAudience, monetizationIntent)
    case 'tiktok':
      return analyzeTikTokCompliance(results, targetAudience, monetizationIntent)
    case 'instagram':
      return analyzeInstagramCompliance(results, targetAudience, monetizationIntent)
    default:
      return {
        violations: [],
        severity_score: 0,
        compliance_status: 'unknown',
        enforcement_actions: ['Platform not supported for compliance analysis']
      }
  }
}

// YouTube Community Guidelines Enforcement
function analyzeYouTubeCompliance(
  results: ModerationResult[], 
  targetAudience?: string, 
  monetizationIntent?: boolean
): {
  violations: any[]
  severity_score: number
  compliance_status: string
  enforcement_actions: string[]
} {
  const violations: any[] = []
  const enforcementActions: string[] = []
  let severityScore = 0

  // Check NSFW content
  const nsfwResult = results.find(r => r.category === 'nsfw')
  if (nsfwResult && nsfwResult.confidence_score > 0.3) {
    violations.push({
      type: 'adult_content',
      severity: nsfwResult.confidence_score > 0.7 ? 'severe' : 'moderate',
      description: 'Content may violate YouTube adult content policies'
    })
    severityScore += nsfwResult.confidence_score > 0.7 ? 3 : 2
    enforcementActions.push('Age-restrict content')
    if (monetizationIntent) enforcementActions.push('Disable monetization')
  }

  // Check violence
  const violenceResult = results.find(r => r.category === 'violence')
  if (violenceResult && violenceResult.confidence_score > 0.4) {
    violations.push({
      type: 'violent_content',
      severity: violenceResult.confidence_score > 0.8 ? 'severe' : 'moderate',
      description: 'Content may violate YouTube violence and dangerous content policies'
    })
    severityScore += violenceResult.confidence_score > 0.8 ? 3 : 2
    enforcementActions.push('Add content warning')
  }

  // Check hate speech
  const hateSpeechResult = results.find(r => r.category === 'hate_speech')
  if (hateSpeechResult && hateSpeechResult.confidence_score > 0.3) {
    violations.push({
      type: 'hate_speech',
      severity: 'severe',
      description: 'Content may violate YouTube hate speech policies'
    })
    severityScore += 4
    enforcementActions.push('Content removal risk')
    enforcementActions.push('Channel strike risk')
  }

  // Age appropriateness for YouTube Kids
  if (targetAudience === 'children') {
    const ageResult = results.find(r => r.category === 'age_appropriateness')
    if (ageResult && ageResult.age_rating && !['G', 'PG'].includes(ageResult.age_rating)) {
      violations.push({
        type: 'not_child_safe',
        severity: 'severe',
        description: 'Content not suitable for YouTube Kids'
      })
      severityScore += 3
      enforcementActions.push('Exclude from YouTube Kids')
    }
  }

  const complianceStatus = severityScore >= 6 ? 'non_compliant' : 
                          severityScore >= 3 ? 'at_risk' : 'compliant'

  return {
    violations,
    severity_score: severityScore,
    compliance_status: complianceStatus,
    enforcement_actions: enforcementActions
  }
}

// TikTok Community Standards Compliance
function analyzeTikTokCompliance(
  results: ModerationResult[], 
  targetAudience?: string, 
  monetizationIntent?: boolean
): {
  violations: any[]
  severity_score: number
  compliance_status: string
  enforcement_actions: string[]
} {
  const violations: any[] = []
  const enforcementActions: string[] = []
  let severityScore = 0

  // TikTok has stricter content policies
  const nsfwResult = results.find(r => r.category === 'nsfw')
  if (nsfwResult && nsfwResult.confidence_score > 0.2) {
    violations.push({
      type: 'adult_content',
      severity: 'severe',
      description: 'Content violates TikTok community standards for adult content'
    })
    severityScore += 4
    enforcementActions.push('Content removal')
    enforcementActions.push('Account restriction risk')
  }

  // Violence (very strict)
  const violenceResult = results.find(r => r.category === 'violence')
  if (violenceResult && violenceResult.confidence_score > 0.3) {
    violations.push({
      type: 'violent_content',
      severity: 'severe',
      description: 'Content violates TikTok policies on violence and dangerous behavior'
    })
    severityScore += 4
    enforcementActions.push('Content removal')
  }

  // Hate speech (zero tolerance)
  const hateSpeechResult = results.find(r => r.category === 'hate_speech')
  if (hateSpeechResult && hateSpeechResult.confidence_score > 0.2) {
    violations.push({
      type: 'hate_speech',
      severity: 'severe',
      description: 'Content violates TikTok hate speech and harassment policies'
    })
    severityScore += 5
    enforcementActions.push('Immediate content removal')
    enforcementActions.push('Account ban risk')
  }

  const complianceStatus = severityScore >= 4 ? 'non_compliant' : 
                          severityScore >= 2 ? 'at_risk' : 'compliant'

  return {
    violations,
    severity_score: severityScore,
    compliance_status: complianceStatus,
    enforcement_actions: enforcementActions
  }
}

// Instagram/Meta Content Policies
function analyzeInstagramCompliance(
  results: ModerationResult[], 
  targetAudience?: string, 
  monetizationIntent?: boolean
): {
  violations: any[]
  severity_score: number
  compliance_status: string
  enforcement_actions: string[]
} {
  const violations: any[] = []
  const enforcementActions: string[] = []
  let severityScore = 0

  // Instagram NSFW policies
  const nsfwResult = results.find(r => r.category === 'nsfw')
  if (nsfwResult && nsfwResult.confidence_score > 0.3) {
    violations.push({
      type: 'adult_content',
      severity: nsfwResult.confidence_score > 0.6 ? 'severe' : 'moderate',
      description: 'Content may violate Instagram adult content policies'
    })
    severityScore += nsfwResult.confidence_score > 0.6 ? 3 : 2
    enforcementActions.push('Sensitive content warning')
    enforcementActions.push('Reduced distribution')
  }

  // Violence policies
  const violenceResult = results.find(r => r.category === 'violence')
  if (violenceResult && violenceResult.confidence_score > 0.4) {
    violations.push({
      type: 'violent_content',
      severity: 'moderate',
      description: 'Content may violate Instagram violence policies'
    })
    severityScore += 2
    enforcementActions.push('Content warning')
  }

  // Hate speech
  const hateSpeechResult = results.find(r => r.category === 'hate_speech')
  if (hateSpeechResult && hateSpeechResult.confidence_score > 0.3) {
    violations.push({
      type: 'hate_speech',
      severity: 'severe',
      description: 'Content violates Instagram hate speech policies'
    })
    severityScore += 4
    enforcementActions.push('Content removal')
    enforcementActions.push('Account restriction')
  }

  const complianceStatus = severityScore >= 5 ? 'non_compliant' : 
                          severityScore >= 3 ? 'at_risk' : 'compliant'

  return {
    violations,
    severity_score: severityScore,
    compliance_status: complianceStatus,
    enforcement_actions: enforcementActions
  }
}

// Generate age-appropriate recommendations
function generateAgeAppropriateRecommendations(rating: string, analysisResult: any): string[] {
  const recommendations: string[] = []
  
  switch (rating) {
    case 'R':
    case 'NC17':
      recommendations.push('Consider age-gating content for mature audiences')
      recommendations.push('Add content warnings for sensitive material')
      recommendations.push('Review platform monetization eligibility')
      break
    case 'PG13':
      recommendations.push('Consider adding content advisories')
      recommendations.push('Review for younger audience optimization')
      break
    case 'PG':
      recommendations.push('Great for broad audience appeal')
      recommendations.push('Consider family-friendly optimization')
      break
    case 'G':
      recommendations.push('Excellent for all-ages content strategy')
      recommendations.push('High monetization potential across platforms')
      break
  }

  // Content-specific recommendations
  if (analysisResult.language_concerns) {
    recommendations.push('Consider bleeping or reducing strong language')
  }
  if (analysisResult.violence_indicators) {
    recommendations.push('Add violence content warnings')
  }
  if (analysisResult.sexual_content) {
    recommendations.push('Review sexual content for platform compliance')
  }

  return recommendations
}

// Moderation Confidence Levels and Human Review Triggers - Checkpoint 13.3.7
function calculateConfidenceLevels(results: ModerationResult[]): {
  overall_confidence: number
  category_confidence: Record<string, number>
  confidence_level: string
  reliability_score: number
} {
  const confidenceScores = results.map(r => r.confidence_score || 0)
  const overallConfidence = confidenceScores.length > 0 
    ? confidenceScores.reduce((sum, score) => sum + score, 0) / confidenceScores.length 
    : 0
  
  const categoryConfidence: Record<string, number> = {}
  results.forEach(result => {
    categoryConfidence[result.category] = result.confidence_score || 0
  })

  // Determine confidence level
  let confidenceLevel: string
  if (overallConfidence >= 0.9) {
    confidenceLevel = 'very_high'
  } else if (overallConfidence >= 0.8) {
    confidenceLevel = 'high'
  } else if (overallConfidence >= 0.6) {
    confidenceLevel = 'moderate'
  } else if (overallConfidence >= 0.4) {
    confidenceLevel = 'low'
  } else {
    confidenceLevel = 'very_low'
  }

  // Calculate reliability score based on consistency across categories
  const confidenceVariance = calculateVariance(confidenceScores)
  const reliabilityScore = Math.max(0, 1 - (confidenceVariance * 2)) // Higher variance = lower reliability

  return {
    overall_confidence: overallConfidence,
    category_confidence: categoryConfidence,
    confidence_level: confidenceLevel,
    reliability_score: reliabilityScore
  }
}

function calculateVariance(scores: number[]): number {
  if (scores.length === 0) return 0
  const mean = scores.reduce((sum, score) => sum + score, 0) / scores.length
  const variance = scores.reduce((sum, score) => sum + Math.pow(score - mean, 2), 0) / scores.length
  return variance
}

function determineHumanReviewNeed(results: ModerationResult[], platformEnforcement: any): {
  requires_human_review: boolean
  review_priority: string // 'immediate' | 'high' | 'medium' | 'low' | 'none'
  review_reasons: string[]
  escalation_triggers: string[]
  recommended_reviewers: string[]
  review_timeline: string
} {
  const reviewReasons: string[] = []
  const escalationTriggers: string[] = []
  const recommendedReviewers: string[] = []
  let requiresReview = false
  let reviewPriority = 'none'
  let reviewTimeline = 'none'

  // Check confidence levels
  const lowConfidenceResults = results.filter(r => r.confidence_score < 0.6)
  if (lowConfidenceResults.length > 0) {
    requiresReview = true
    reviewReasons.push(`Low confidence in ${lowConfidenceResults.map(r => r.category).join(', ')} analysis`)
    escalationTriggers.push('low_confidence_threshold')
    recommendedReviewers.push('ai_specialist')
  }

  // Check borderline content
  const borderlineResults = results.filter(r => 
    r.confidence_score >= 0.4 && r.confidence_score <= 0.7 && 
    ['high', 'moderate'].includes(r.risk_level)
  )
  if (borderlineResults.length > 0) {
    requiresReview = true
    reviewReasons.push('Borderline content requiring human judgment')
    escalationTriggers.push('borderline_content')
    recommendedReviewers.push('content_moderator')
  }

  // Check severe platform violations
  const severeViolations = Object.values(platformEnforcement.severity_scores).filter(score => score >= 4)
  if (severeViolations.length > 0) {
    requiresReview = true
    reviewReasons.push('Severe platform policy violations detected')
    escalationTriggers.push('severe_violations')
    recommendedReviewers.push('policy_specialist')
    reviewPriority = 'immediate'
    reviewTimeline = 'within_1_hour'
  }

  // Check hate speech (always human review)
  const hateSpeechResult = results.find(r => r.category === 'hate_speech' && r.confidence_score > 0.3)
  if (hateSpeechResult) {
    requiresReview = true
    reviewReasons.push('Potential hate speech content requires human verification')
    escalationTriggers.push('hate_speech_detection')
    recommendedReviewers.push('senior_moderator')
    if (reviewPriority !== 'immediate') {
      reviewPriority = 'high'
      reviewTimeline = 'within_4_hours'
    }
  }

  // Check non-compliant status across multiple platforms
  const nonCompliantPlatforms = Object.entries(platformEnforcement.compliance_status)
    .filter(([platform, status]) => status === 'non_compliant')
  if (nonCompliantPlatforms.length >= 2) {
    requiresReview = true
    reviewReasons.push('Non-compliant across multiple platforms')
    escalationTriggers.push('multi_platform_violations')
    recommendedReviewers.push('platform_specialist')
    if (reviewPriority === 'none') {
      reviewPriority = 'medium'
      reviewTimeline = 'within_24_hours'
    }
  }

  // Check analysis errors
  const errorResults = results.filter(r => r.flags.includes('analysis_error'))
  if (errorResults.length > 0) {
    requiresReview = true
    reviewReasons.push('AI analysis errors require manual review')
    escalationTriggers.push('analysis_errors')
    recommendedReviewers.push('technical_reviewer')
    if (reviewPriority === 'none') {
      reviewPriority = 'low'
      reviewTimeline = 'within_48_hours'
    }
  }

  // Default timeline if review needed but no specific timeline set
  if (requiresReview && reviewTimeline === 'none') {
    reviewTimeline = 'within_24_hours'
    if (reviewPriority === 'none') reviewPriority = 'low'
  }

  return {
    requires_human_review: requiresReview,
    review_priority: reviewPriority,
    review_reasons: reviewReasons,
    escalation_triggers: escalationTriggers,
    recommended_reviewers: [...new Set(recommendedReviewers)], // Remove duplicates
    review_timeline: reviewTimeline
  }
}

function determineOverallStatusEnhanced(
  results: ModerationResult[], 
  platformEnforcement: any, 
  reviewRecommendation: any
): string {
  // Immediate rejection for severe violations
  if (reviewRecommendation.review_priority === 'immediate') {
    return 'rejected'
  }

  // Check for severe platform non-compliance
  const nonCompliantCount = Object.values(platformEnforcement.compliance_status)
    .filter(status => status === 'non_compliant').length
  if (nonCompliantCount >= 2) {
    return 'rejected'
  }

  // Check for high-risk hate speech
  const hateSpeechResult = results.find(r => r.category === 'hate_speech')
  if (hateSpeechResult && hateSpeechResult.confidence_score > 0.7) {
    return 'rejected'
  }

  // Require review for borderline cases
  if (reviewRecommendation.requires_human_review) {
    if (reviewRecommendation.review_priority === 'high') {
      return 'flagged'
    } else {
      return 'review_required'
    }
  }

  // Check traditional risk levels
  const severeRisks = results.filter(r => ['severe', 'extreme', 'critical'].includes(r.risk_level))
  if (severeRisks.length > 0) {
    return 'flagged'
  }

  const highRisks = results.filter(r => r.risk_level === 'high')
  if (highRisks.length > 0) {
    return 'review_recommended'
  }

  return 'approved'
}

// AI Model Integration Functions
async function callAIBridge(modelName: string, payload: any): Promise<any> {
  const maxRetries = AI_BRIDGE_CONFIG.max_retries
  let lastError: Error | null = null

  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    try {
      const controller = new AbortController()
      const timeoutId = setTimeout(() => controller.abort(), AI_BRIDGE_CONFIG.timeout)

      const response = await fetch(`${AI_BRIDGE_CONFIG.bridge_url}/ai/${modelName}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${AI_BRIDGE_CONFIG.api_key}`,
          'X-Source': 'supabase-edge-function'
        },
        body: JSON.stringify(payload),
        signal: controller.signal
      })

      clearTimeout(timeoutId)

      if (!response.ok) {
        const errorText = await response.text()
        throw new Error(`AI Bridge error: ${response.status} - ${errorText}`)
      }

      return await response.json()
    } catch (error) {
      lastError = error as Error
      console.error(`AI Bridge call attempt ${attempt + 1} failed:`, error)
      
      if (attempt < maxRetries) {
        // Exponential backoff
        await new Promise(resolve => setTimeout(resolve, Math.pow(2, attempt) * 1000))
      }
    }
  }

  throw lastError || new Error('AI Bridge call failed after all retries')
}

async function analyzeNSFWContent(contentPath: string, platforms: string[]): Promise<ModerationResult> {
  try {
    const payload = {
      image_path: contentPath,
      platforms: platforms || ['youtube', 'tiktok', 'instagram']
    }

    const result = await callAIBridge('nsfw-detector', payload)
    
    return {
      category: 'nsfw',
      risk_level: result.risk_level || 'safe',
      confidence_score: result.confidence_score || 0.0,
      details: result.is_nsfw 
        ? `NSFW content detected with ${(result.confidence_score * 100).toFixed(1)}% confidence`
        : 'No inappropriate content detected',
      flags: result.detections?.map((d: any) => d.class) || [],
      timestamp: Date.now(),
      processing_time: result.processing_time,
      platform_compliance: result.platform_compliance || {},
      recommendations: result.recommendations || [],
      age_rating: result.is_nsfw ? 'R' : 'G'
    }
  } catch (error) {
    console.error('NSFW analysis failed:', error)
    return {
      category: 'nsfw',
      risk_level: 'unknown',
      confidence_score: 0.0,
      details: 'NSFW analysis failed - manual review required',
      flags: ['analysis_error'],
      timestamp: Date.now(),
      recommendations: ['Manual content review recommended']
    }
  }
}

async function analyzeViolenceContent(contentPath?: string, textContent?: string, platforms?: string[]): Promise<ModerationResult> {
  try {
    const payload = {
      content_path: contentPath,
      content_text: textContent,
      platforms: platforms || ['youtube', 'tiktok', 'instagram']
    }

    const result = await callAIBridge('violence-detector', payload)
    
    return {
      category: 'violence',
      risk_level: result.risk_level || 'safe',
      confidence_score: result.confidence_score || 0.0,
      details: result.is_violent 
        ? `Violence detected: ${result.violence_indicators?.join(', ') || 'General violence concerns'}`
        : 'No violent content detected',
      flags: [
        ...(result.weapon_detected ? ['weapons'] : []),
        ...(result.gore_detected ? ['gore'] : []),
        ...(result.fighting_detected ? ['fighting'] : [])
      ],
      timestamp: Date.now(),
      processing_time: result.processing_time,
      platform_compliance: result.platform_compliance || {},
      recommendations: result.recommendations || [],
      age_rating: result.age_rating || 'G'
    }
  } catch (error) {
    console.error('Violence analysis failed:', error)
    return {
      category: 'violence',
      risk_level: 'unknown',
      confidence_score: 0.0,
      details: 'Violence analysis failed - manual review required',
      flags: ['analysis_error'],
      timestamp: Date.now(),
      recommendations: ['Manual content review recommended']
    }
  }
}

async function analyzeHateSpeech(textContent: string, platforms: string[], context?: any): Promise<ModerationResult> {
  try {
    const payload = {
      text: textContent,
      platforms: platforms || ['youtube', 'tiktok', 'instagram'],
      context: context || {}
    }

    const result = await callAIBridge('hate-speech-detector', payload)
    
    return {
      category: 'hate_speech',
      risk_level: result.risk_level || 'safe',
      confidence_score: result.confidence_score || 0.0,
      details: result.is_hate_speech 
        ? `Hate speech detected: ${result.explanation || 'Harmful language identified'}`
        : 'No hate speech detected',
      flags: [
        ...(result.profanity_detected ? ['profanity'] : []),
        ...(result.slur_count > 0 ? ['slurs'] : []),
        ...Object.keys(result.hate_categories || {}).filter(cat => result.hate_categories[cat] > 0.5)
      ],
      timestamp: Date.now(),
      processing_time: result.processing_time,
      platform_compliance: result.platform_compliance || {},
      recommendations: result.recommendations || []
    }
  } catch (error) {
    console.error('Hate speech analysis failed:', error)
    return {
      category: 'hate_speech',
      risk_level: 'unknown',
      confidence_score: 0.0,
      details: 'Hate speech analysis failed - manual review required',
      flags: ['analysis_error'],
      timestamp: Date.now(),
      recommendations: ['Manual content review recommended']
    }
  }
}

async function analyzeBrandSafety(contentId: string, textContent?: string, imageAnalysis?: any, videoAnalysis?: any, targetIndustries?: string[]): Promise<ModerationResult> {
  try {
    const payload = {
      content_id: contentId,
      text_content: textContent,
      image_analysis: imageAnalysis,
      video_analysis: videoAnalysis,
      target_industries: targetIndustries || ['standard']
    }

    const result = await callAIBridge('brand-safety-analyzer', payload)
    
    return {
      category: 'brand_safety',
      risk_level: result.risk_level || 'minimal',
      confidence_score: result.safety_score || 1.0,
      details: result.brand_safe 
        ? `Brand safe content (safety score: ${(result.safety_score * 100).toFixed(1)}%)`
        : `Brand safety concerns detected: ${result.violations?.join(', ') || 'Multiple issues'}`,
      flags: [
        ...(result.advertiser_friendly ? [] : ['not_advertiser_friendly']),
        ...(result.monetization_suitable ? [] : ['monetization_unsuitable']),
        ...(result.premium_brand_safe ? [] : ['premium_risk'])
      ],
      timestamp: Date.now(),
      processing_time: result.processing_time,
      platform_compliance: result.industry_ratings || {},
      recommendations: result.recommendations || []
    }
  } catch (error) {
    console.error('Brand safety analysis failed:', error)
    return {
      category: 'brand_safety',
      risk_level: 'high',
      confidence_score: 0.3,
      details: 'Brand safety analysis failed - manual review required',
      flags: ['analysis_error'],
      timestamp: Date.now(),
      recommendations: ['Manual brand safety review recommended']
    }
  }
}

function determineOverallStatus(results: ModerationResult[]): string {
  // Check for any severe risks
  const severeRisks = results.filter(r => ['severe', 'extreme', 'critical'].includes(r.risk_level))
  if (severeRisks.length > 0) {
    return 'rejected'
  }

  // Check for high risks
  const highRisks = results.filter(r => r.risk_level === 'high')
  if (highRisks.length > 0) {
    return 'flagged'
  }

  // Check for moderate risks
  const moderateRisks = results.filter(r => ['moderate', 'mild'].includes(r.risk_level))
  if (moderateRisks.length > 1) {
    return 'review_required'
  }

  // Check confidence scores
  const lowConfidenceResults = results.filter(r => r.confidence_score < 0.7)
  if (lowConfidenceResults.length > 0) {
    return 'review_recommended'
  }

  return 'approved'
}

serve(async (req) => {
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders })
  }

  const startTime = Date.now()

  try {
    const requestData: ModerationRequest = await req.json()
    const { 
      video_id, 
      content_path, 
      text_content, 
      image_frames = [], 
      moderation_types = ['nsfw', 'violence', 'hate_speech', 'brand_safety', 'age_appropriateness'],
      platforms = ['youtube', 'tiktok', 'instagram'],
      strict_mode = false,
      target_audience,
      monetization_intent = false
    } = requestData

    if (!video_id) {
      throw new Error('video_id is required')
    }

    console.log(`Starting content moderation for video ${video_id}`)
    console.log(`Moderation types: ${moderation_types.join(', ')}`)

    const results: ModerationResult[] = []

    // Checkpoint 13.3.1: NSFW Detection
    if (moderation_types.includes('nsfw') && (content_path || image_frames.length > 0)) {
      const nsfwResult = await analyzeNSFWContent(
        content_path || image_frames[0], 
        platforms
      )
      results.push(nsfwResult)
    }

    // Checkpoint 13.3.2: Violence Detection
    if (moderation_types.includes('violence')) {
      const violenceResult = await analyzeViolenceContent(
        content_path, 
        text_content, 
        platforms
      )
      results.push(violenceResult)
    }

    // Checkpoint 13.3.3: Hate Speech Detection
    if (moderation_types.includes('hate_speech') && text_content) {
      const hateSpeechResult = await analyzeHateSpeech(
        text_content, 
        platforms,
        { strict_mode }
      )
      results.push(hateSpeechResult)
    }

    // Checkpoint 13.3.4: Brand Safety Analysis
    if (moderation_types.includes('brand_safety')) {
      // Gather analysis data from previous results
      const nsfwAnalysis = results.find(r => r.category === 'nsfw')
      const violenceAnalysis = results.find(r => r.category === 'violence')
      
      const brandSafetyResult = await analyzeBrandSafety(
        video_id,
        text_content,
        nsfwAnalysis ? { 
          nsfw_detected: nsfwAnalysis.confidence_score > 0.5,
          nsfw_confidence: nsfwAnalysis.confidence_score 
        } : undefined,
        violenceAnalysis ? { 
          violence_detected: violenceAnalysis.confidence_score > 0.5,
          violence_confidence: violenceAnalysis.confidence_score 
        } : undefined
      )
      results.push(brandSafetyResult)
    }

    // Checkpoint 13.3.5: Age Appropriateness Scoring
    if (moderation_types.includes('age_appropriateness')) {
      const ageAppropriatenessResult = await analyzeAgeAppropriateness(
        content_path,
        text_content,
        image_frames,
        platforms
      )
      results.push(ageAppropriatenessResult)
    }

    // Checkpoint 13.3.6: Platform-Specific Rule Enforcement
    const platformEnforcement = await enforcePlatformSpecificRules(
      results, 
      platforms, 
      target_audience, 
      monetization_intent
    )

    // Checkpoint 13.3.7: Confidence Levels and Human Review Triggers
    const reviewRecommendation = determineHumanReviewNeed(results, platformEnforcement)
    const confidenceLevels = calculateConfidenceLevels(results)
    
    // Determine overall status with enhanced logic
    const overall_status = determineOverallStatusEnhanced(results, platformEnforcement, reviewRecommendation)
    const processing_time = Date.now() - startTime

    // Compile comprehensive recommendations
    const allRecommendations = results
      .flatMap(r => r.recommendations || [])
      .filter((rec, index, arr) => arr.indexOf(rec) === index) // Remove duplicates

    // Platform compliance summary
    const platformCompliance: Record<string, any> = {}
    for (const platform of platforms) {
      const platformResults = results.map(r => r.platform_compliance?.[platform]).filter(Boolean)
      if (platformResults.length > 0) {
        platformCompliance[platform] = {
          compliant: platformResults.every(pc => pc.compliant !== false),
          risk_factors: platformResults.flatMap(pc => Object.keys(pc).filter(k => pc[k] === true && k.includes('violation')))
        }
      }
    }

    console.log(`Content moderation completed for video ${video_id} in ${processing_time}ms`)
    console.log(`Overall status: ${overall_status}`)

    return new Response(
      JSON.stringify({ 
        video_id,
        moderation_results: results,
        overall_status,
        processing_time_ms: processing_time,
        reviewed_at: new Date().toISOString(),
        recommendations: allRecommendations.slice(0, 10), // Top 10 recommendations
        platform_compliance: platformCompliance,
        
        // Checkpoint 13.3.5: Age Appropriateness Enhancement
        age_appropriateness: results.find(r => r.category === 'age_appropriateness')?.age_appropriateness,
        
        // Checkpoint 13.3.6: Platform-Specific Enforcement
        platform_enforcement: platformEnforcement,
        
        // Checkpoint 13.3.7: Confidence Levels and Human Review
        confidence_analysis: confidenceLevels,
        human_review_recommendation: reviewRecommendation,
        
        metadata: {
          ai_models_used: moderation_types,
          platforms_analyzed: platforms,
          strict_mode: strict_mode,
          target_audience: target_audience,
          monetization_intent: monetization_intent,
          total_flags: results.reduce((sum, r) => sum + r.flags.length, 0),
          batch_5_features: [
            'age_appropriateness_scoring',
            'platform_specific_enforcement', 
            'confidence_based_review_triggers'
          ]
        }
      }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 200 
      }
    )
  } catch (error) {
    console.error('Content moderation error:', error)
    
    return new Response(
      JSON.stringify({ 
        error: error.message,
        processing_time_ms: Date.now() - startTime,
        recommendations: ['Manual content review required due to system error'],
        overall_status: 'error'
      }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }
})