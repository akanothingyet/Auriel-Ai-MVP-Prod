import { serve } from "https://deno.land/std@0.168.0/http/server.ts"

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

// Model Version Manager Interface
interface ModelVersion {
  version: string
  model_name: string
  created_at: string
  model_hash: string
  status: 'created' | 'deployed' | 'rolled_back'
  metadata?: Record<string, any>
  parent_version?: string
}

interface ABTestConfig {
  test_id: string
  name: string
  description: string
  variant_a_model_id: string
  variant_b_model_id: string
  primary_metric: string
  secondary_metrics: string[]
  significance_level: number
  minimum_sample_size: number
  traffic_allocation: { A: number, B: number }
  effect_size_threshold: number
}

interface TestObservation {
  test_id: string
  variant: 'A' | 'B'
  user_id: string
  timestamp: string
  metrics: Record<string, number>
  metadata?: Record<string, any>
}

// In-memory storage for demo (in production, use proper database)
const modelVersions: Record<string, Record<string, ModelVersion>> = {}
const activeVersions: Record<string, string> = {}
const deploymentHistory: Record<string, any[]> = {}
const abTests: Record<string, ABTestConfig> = {}
const testData: Record<string, TestObservation[]> = {}

serve(async (req) => {
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders })
  }

  try {
    const url = new URL(req.url)
    const path = url.pathname
    const method = req.method

    // Model Version Management Endpoints
    if (path === '/model-versioning/create-version' && method === 'POST') {
      return await handleCreateVersion(req)
    }
    
    if (path === '/model-versioning/deploy-version' && method === 'POST') {
      return await handleDeployVersion(req)
    }
    
    if (path === '/model-versioning/rollback-version' && method === 'POST') {
      return await handleRollbackVersion(req)
    }
    
    if (path === '/model-versioning/list-versions' && method === 'GET') {
      return await handleListVersions(req)
    }
    
    if (path === '/model-versioning/compare-versions' && method === 'POST') {
      return await handleCompareVersions(req)
    }

    // A/B Testing Endpoints
    if (path === '/model-versioning/create-ab-test' && method === 'POST') {
      return await handleCreateABTest(req)
    }
    
    if (path === '/model-versioning/assign-variant' && method === 'POST') {
      return await handleAssignVariant(req)
    }
    
    if (path === '/model-versioning/record-observation' && method === 'POST') {
      return await handleRecordObservation(req)
    }
    
    if (path === '/model-versioning/analyze-test' && method === 'POST') {
      return await handleAnalyzeTest(req)
    }
    
    if (path === '/model-versioning/list-tests' && method === 'GET') {
      return await handleListTests(req)
    }

    // Health check
    if (path === '/model-versioning/health' && method === 'GET') {
      return new Response(
        JSON.stringify({ 
          status: 'healthy',
          timestamp: new Date().toISOString(),
          active_models: Object.keys(modelVersions).length,
          active_tests: Object.keys(abTests).length
        }),
        { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
      )
    }

    return new Response(
      JSON.stringify({ error: 'Endpoint not found' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 404 
      }
    )

  } catch (error) {
    console.error('Error:', error)
    return new Response(
      JSON.stringify({ error: 'Internal server error', details: error.message }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 500 
      }
    )
  }
})

// Model Version Management Handlers

async function handleCreateVersion(req: Request) {
  const { model_name, model_config, metadata, is_initial = false } = await req.json()
  
  if (!model_name || !model_config) {
    return new Response(
      JSON.stringify({ error: 'model_name and model_config are required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  // Initialize model versions if not exists
  if (!modelVersions[model_name]) {
    modelVersions[model_name] = {}
    deploymentHistory[model_name] = []
  }

  // Generate version number
  const version = generateNextVersion(model_name, is_initial)
  
  // Calculate model hash (simplified)
  const model_hash = await calculateModelHash(model_config)
  
  // Create version info
  const versionInfo: ModelVersion = {
    version,
    model_name,
    created_at: new Date().toISOString(),
    model_hash,
    status: 'created',
    metadata: metadata || {},
    parent_version: activeVersions[model_name]
  }
  
  // Store version
  modelVersions[model_name][version] = versionInfo
  
  // Set as active if initial
  if (is_initial) {
    activeVersions[model_name] = version
  }

  return new Response(
    JSON.stringify({
      success: true,
      version_info: versionInfo,
      message: `Created version ${version} for model '${model_name}'`
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleDeployVersion(req: Request) {
  const { model_name, version, deployment_config } = await req.json()
  
  if (!model_name || !version) {
    return new Response(
      JSON.stringify({ error: 'model_name and version are required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  if (!modelVersions[model_name] || !modelVersions[model_name][version]) {
    return new Response(
      JSON.stringify({ error: 'Model or version not found' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 404 
      }
    )
  }

  // Update version status
  const versionInfo = modelVersions[model_name][version]
  versionInfo.status = 'deployed'
  
  // Update active version
  const previousVersion = activeVersions[model_name]
  activeVersions[model_name] = version
  
  // Record deployment
  const deploymentRecord = {
    version,
    deployed_at: new Date().toISOString(),
    previous_version: previousVersion,
    deployment_config: deployment_config || {}
  }
  
  if (!deploymentHistory[model_name]) {
    deploymentHistory[model_name] = []
  }
  deploymentHistory[model_name].push(deploymentRecord)

  return new Response(
    JSON.stringify({
      success: true,
      deployed_version: version,
      previous_version: previousVersion,
      message: `Deployed version ${version} for model '${model_name}'`
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleRollbackVersion(req: Request) {
  const { model_name, target_version } = await req.json()
  
  if (!model_name) {
    return new Response(
      JSON.stringify({ error: 'model_name is required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  const history = deploymentHistory[model_name]
  if (!history || history.length === 0) {
    return new Response(
      JSON.stringify({ error: 'No deployment history found' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  let rollbackVersion = target_version
  if (!rollbackVersion) {
    // Find previous version
    if (history.length >= 2) {
      rollbackVersion = history[history.length - 2].version
    } else {
      return new Response(
        JSON.stringify({ error: 'No previous version to rollback to' }),
        { 
          headers: { ...corsHeaders, 'Content-Type': 'application/json' },
          status: 400 
        }
      )
    }
  }

  // Deploy the rollback version
  const currentVersion = activeVersions[model_name]
  activeVersions[model_name] = rollbackVersion
  
  // Record rollback
  const rollbackRecord = {
    version: rollbackVersion,
    deployed_at: new Date().toISOString(),
    previous_version: currentVersion,
    rollback: true,
    rollback_reason: 'Manual rollback',
    rollback_from: currentVersion
  }
  
  history.push(rollbackRecord)

  return new Response(
    JSON.stringify({
      success: true,
      rolled_back_to: rollbackVersion,
      rolled_back_from: currentVersion,
      message: `Rolled back model '${model_name}' to version ${rollbackVersion}`
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleListVersions(req: Request) {
  const url = new URL(req.url)
  const model_name = url.searchParams.get('model_name')
  
  if (!model_name) {
    return new Response(
      JSON.stringify({ error: 'model_name parameter is required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  if (!modelVersions[model_name]) {
    return new Response(
      JSON.stringify({ 
        model_name,
        versions: [],
        active_version: null,
        message: 'Model not found'
      }),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    )
  }

  const versions = Object.values(modelVersions[model_name])
  const activeVersion = activeVersions[model_name]
  
  // Sort versions by creation time
  versions.sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
  
  // Add active flag
  const versionsWithActive = versions.map(v => ({
    ...v,
    is_active: v.version === activeVersion
  }))

  return new Response(
    JSON.stringify({
      model_name,
      versions: versionsWithActive,
      active_version: activeVersion,
      total_versions: versions.length
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleCompareVersions(req: Request) {
  const { model_name, version1, version2 } = await req.json()
  
  if (!model_name || !version1 || !version2) {
    return new Response(
      JSON.stringify({ error: 'model_name, version1, and version2 are required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  if (!modelVersions[model_name]) {
    return new Response(
      JSON.stringify({ error: 'Model not found' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 404 
      }
    )
  }

  const versions = modelVersions[model_name]
  if (!versions[version1] || !versions[version2]) {
    return new Response(
      JSON.stringify({ error: 'One or both versions not found' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 404 
      }
    )
  }

  const v1 = versions[version1]
  const v2 = versions[version2]
  
  // Calculate time difference
  const timeDiff = (new Date(v2.created_at).getTime() - new Date(v1.created_at).getTime()) / (1000 * 60 * 60) // hours
  
  const comparison = {
    version1: version1,
    version2: version2,
    created_at_diff_hours: timeDiff,
    hash_changed: v1.model_hash !== v2.model_hash,
    status_comparison: {
      version1_status: v1.status,
      version2_status: v2.status
    },
    metadata_diff: compareMetadata(v1.metadata || {}, v2.metadata || {})
  }

  return new Response(
    JSON.stringify({
      success: true,
      model_name,
      comparison
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

// A/B Testing Handlers

async function handleCreateABTest(req: Request) {
  const {
    test_id,
    name,
    description,
    variant_a_model_id,
    variant_b_model_id,
    primary_metric,
    secondary_metrics = [],
    significance_level = 0.05,
    minimum_sample_size = 100,
    traffic_allocation = { A: 0.5, B: 0.5 },
    effect_size_threshold = 0.05
  } = await req.json()

  if (!test_id || !name || !variant_a_model_id || !variant_b_model_id || !primary_metric) {
    return new Response(
      JSON.stringify({ error: 'Missing required fields' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  if (abTests[test_id]) {
    return new Response(
      JSON.stringify({ error: `Test ${test_id} already exists` }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  if (variant_a_model_id === variant_b_model_id) {
    return new Response(
      JSON.stringify({ error: 'Variant models must be different' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  if (Math.abs(traffic_allocation.A + traffic_allocation.B - 1.0) > 0.01) {
    return new Response(
      JSON.stringify({ error: 'Traffic allocation must sum to 1.0' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  const config: ABTestConfig = {
    test_id,
    name,
    description,
    variant_a_model_id,
    variant_b_model_id,
    primary_metric,
    secondary_metrics,
    significance_level,
    minimum_sample_size,
    traffic_allocation,
    effect_size_threshold
  }

  abTests[test_id] = config
  testData[test_id] = []

  // Power analysis (simplified)
  const baseline_rate = 0.1 // Default assumption
  const required_sample_size = calculateSampleSize(baseline_rate, effect_size_threshold, significance_level)
  
  const power_analysis = {
    estimated_baseline: baseline_rate,
    required_sample_size_per_variant: required_sample_size,
    estimated_test_duration_days: required_sample_size / (100 * Math.min(traffic_allocation.A, traffic_allocation.B)),
    minimum_detectable_effect: effect_size_threshold
  }

  return new Response(
    JSON.stringify({
      success: true,
      test_id,
      status: 'created',
      power_analysis,
      message: 'A/B test created successfully'
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleAssignVariant(req: Request) {
  const { test_id, user_id } = await req.json()
  
  if (!test_id || !user_id) {
    return new Response(
      JSON.stringify({ error: 'test_id and user_id are required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  if (!abTests[test_id]) {
    return new Response(
      JSON.stringify({ error: `Test ${test_id} not found` }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 404 
      }
    )
  }

  const config = abTests[test_id]
  
  // Hash-based assignment for consistency
  const hash = await simpleHash(`${test_id}_${user_id}`)
  const assignment_value = (hash % 100) / 100.0
  
  let variant: 'A' | 'B'
  let model_id: string
  
  if (assignment_value < config.traffic_allocation.A) {
    variant = 'A'
    model_id = config.variant_a_model_id
  } else {
    variant = 'B'
    model_id = config.variant_b_model_id
  }

  return new Response(
    JSON.stringify({
      success: true,
      test_id,
      user_id,
      variant,
      model_id
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleRecordObservation(req: Request) {
  const { test_id, variant, user_id, metrics, metadata } = await req.json()
  
  if (!test_id || !variant || !user_id || !metrics) {
    return new Response(
      JSON.stringify({ error: 'test_id, variant, user_id, and metrics are required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  if (!abTests[test_id]) {
    return new Response(
      JSON.stringify({ error: `Test ${test_id} not found` }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 404 
      }
    )
  }

  const observation: TestObservation = {
    test_id,
    variant,
    user_id,
    timestamp: new Date().toISOString(),
    metrics,
    metadata: metadata || {}
  }

  if (!testData[test_id]) {
    testData[test_id] = []
  }
  
  testData[test_id].push(observation)

  return new Response(
    JSON.stringify({
      success: true,
      total_observations: testData[test_id].length
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleAnalyzeTest(req: Request) {
  const { test_id } = await req.json()
  
  if (!test_id) {
    return new Response(
      JSON.stringify({ error: 'test_id is required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  if (!abTests[test_id] || !testData[test_id]) {
    return new Response(
      JSON.stringify({ error: `Test ${test_id} not found or has no data` }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 404 
      }
    )
  }

  const config = abTests[test_id]
  const observations = testData[test_id]

  if (observations.length < config.minimum_sample_size) {
    return new Response(
      JSON.stringify({
        success: true,
        status: 'insufficient_data',
        current_observations: observations.length,
        required_observations: config.minimum_sample_size,
        message: 'Insufficient data for analysis'
      }),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    )
  }

  // Separate observations by variant
  const variantA = observations.filter(obs => obs.variant === 'A')
  const variantB = observations.filter(obs => obs.variant === 'B')

  if (!variantA.length || !variantB.length) {
    return new Response(
      JSON.stringify({
        success: true,
        status: 'insufficient_data',
        message: 'Need observations from both variants'
      }),
      { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
    )
  }

  // Analyze primary metric
  const primaryMetric = config.primary_metric
  const valuesA = variantA
    .filter(obs => primaryMetric in obs.metrics)
    .map(obs => obs.metrics[primaryMetric])
  const valuesB = variantB
    .filter(obs => primaryMetric in obs.metrics)
    .map(obs => obs.metrics[primaryMetric])

  if (!valuesA.length || !valuesB.length) {
    return new Response(
      JSON.stringify({
        success: false,
        error: `Primary metric ${primaryMetric} not found in observations`
      }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  // Perform significance test (simplified)
  const testResult = performSimpleSignificanceTest(valuesA, valuesB, config.significance_level)
  
  // Determine winner
  let winner = null
  let testResultStatus = 'no_significant_difference'
  
  if (testResult.significant) {
    if (testResult.means.B > testResult.means.A) {
      winner = 'B'
      testResultStatus = 'variant_b_wins'
    } else {
      winner = 'A'
      testResultStatus = 'variant_a_wins'
    }
  }

  // Check practical significance
  const practicallySignificant = testResult.effect_size >= config.effect_size_threshold

  // Generate recommendations
  const recommendations = []
  if (testResult.significant && practicallySignificant) {
    recommendations.push(`Variant ${winner} shows statistically and practically significant improvement`)
    recommendations.push(`Consider promoting model ${winner === 'A' ? config.variant_a_model_id : config.variant_b_model_id}`)
  } else if (testResult.significant && !practicallySignificant) {
    recommendations.push('Statistically significant but effect size is small')
    recommendations.push('Consider longer test duration for more reliable results')
  } else {
    recommendations.push('No significant difference detected')
    recommendations.push('Continue testing or investigate test setup')
  }

  return new Response(
    JSON.stringify({
      success: true,
      test_id,
      test_result: testResultStatus,
      winner,
      primary_metric_analysis: testResult,
      sample_sizes: {
        A: variantA.length,
        B: variantB.length
      },
      effect_size_threshold: config.effect_size_threshold,
      practically_significant: practicallySignificant,
      recommendations,
      analysis_timestamp: new Date().toISOString()
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleListTests(req: Request) {
  const testsSummary = Object.values(abTests).map(config => {
    const observationsCount = testData[config.test_id]?.length || 0
    const progress = Math.min(100, (observationsCount / config.minimum_sample_size) * 100)
    
    return {
      test_id: config.test_id,
      name: config.name,
      variant_a_model: config.variant_a_model_id,
      variant_b_model: config.variant_b_model_id,
      observations: observationsCount,
      progress_percentage: progress,
      primary_metric: config.primary_metric
    }
  })

  return new Response(
    JSON.stringify({
      success: true,
      active_tests_count: Object.keys(abTests).length,
      tests: testsSummary
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

// Utility Functions

function generateNextVersion(modelName: string, isInitial: boolean): string {
  if (isInitial) {
    return "1.0.0"
  }
  
  if (!modelVersions[modelName] || Object.keys(modelVersions[modelName]).length === 0) {
    return "1.0.0"
  }
  
  // Get latest version
  const versions = Object.keys(modelVersions[modelName])
  const latest = versions.reduce((latest, current) => {
    const latestParts = latest.split('.').map(Number)
    const currentParts = current.split('.').map(Number)
    
    for (let i = 0; i < 3; i++) {
      if (currentParts[i] > latestParts[i]) return current
      if (currentParts[i] < latestParts[i]) return latest
    }
    return latest
  })
  
  // Increment patch version
  const [major, minor, patch] = latest.split('.').map(Number)
  return `${major}.${minor}.${patch + 1}`
}

async function calculateModelHash(modelConfig: any): Promise<string> {
  // Simple hash calculation (in production, use actual model parameters)
  const configStr = JSON.stringify(modelConfig)
  const encoder = new TextEncoder()
  const data = encoder.encode(configStr)
  const hashBuffer = await crypto.subtle.digest('SHA-256', data)
  const hashArray = Array.from(new Uint8Array(hashBuffer))
  return hashArray.map(b => b.toString(16).padStart(2, '0')).join('').substring(0, 16)
}

function compareMetadata(meta1: Record<string, any>, meta2: Record<string, any>): Record<string, any> {
  const allKeys = new Set([...Object.keys(meta1), ...Object.keys(meta2)])
  const diff: Record<string, any> = {}
  
  for (const key of allKeys) {
    if (!(key in meta1)) {
      diff[key] = { added: meta2[key] }
    } else if (!(key in meta2)) {
      diff[key] = { removed: meta1[key] }
    } else if (meta1[key] !== meta2[key]) {
      diff[key] = { old: meta1[key], new: meta2[key] }
    }
  }
  
  return diff
}

async function simpleHash(str: string): Promise<number> {
  const encoder = new TextEncoder()
  const data = encoder.encode(str)
  const hashBuffer = await crypto.subtle.digest('SHA-256', data)
  const hashArray = Array.from(new Uint8Array(hashBuffer))
  return hashArray.reduce((hash, byte) => ((hash << 5) - hash + byte) & 0xffffffff, 0) >>> 0
}

function calculateSampleSize(baselineRate: number, effectSize: number, alpha: number): number {
  // Simplified sample size calculation
  if (baselineRate > 0 && baselineRate < 1) {
    const p1 = baselineRate
    const p2 = Math.min(Math.max(baselineRate * (1 + effectSize), 0.01), 0.99)
    const pPool = (p1 + p2) / 2
    const se = Math.sqrt(2 * pPool * (1 - pPool))
    
    // Z-scores (approximation)
    const zAlpha = 1.96 // 95% confidence
    const zBeta = 0.84  // 80% power
    
    const n = Math.pow((zAlpha + zBeta) * se / (p2 - p1), 2)
    return Math.ceil(n)
  }
  
  // For continuous metrics
  const cohenD = effectSize / 2
  const zAlpha = 1.96
  const zBeta = 0.84
  
  const n = 2 * Math.pow((zAlpha + zBeta) / cohenD, 2)
  return Math.ceil(n)
}

function performSimpleSignificanceTest(valuesA: number[], valuesB: number[], alpha: number) {
  const nA = valuesA.length
  const nB = valuesB.length
  
  if (nA < 10 || nB < 10) {
    return {
      test_type: 'insufficient_data',
      p_value: 1.0,
      significant: false,
      means: { A: 0, B: 0 },
      effect_size: 0
    }
  }
  
  const meanA = valuesA.reduce((sum, val) => sum + val, 0) / nA
  const meanB = valuesB.reduce((sum, val) => sum + val, 0) / nB
  
  const varA = valuesA.reduce((sum, val) => sum + Math.pow(val - meanA, 2), 0) / (nA - 1)
  const varB = valuesB.reduce((sum, val) => sum + Math.pow(val - meanB, 2), 0) / (nB - 1)
  
  // Simple t-test approximation
  const pooledSE = Math.sqrt(varA / nA + varB / nB)
  const tStat = (meanB - meanA) / pooledSE
  
  // Rough p-value approximation (for large samples)
  const pValue = 2 * (1 - normCDF(Math.abs(tStat)))
  
  // Effect size (relative difference)
  const effectSize = Math.abs(meanB - meanA) / Math.max(Math.abs(meanA), 1e-6)
  
  return {
    test_type: 'simple_t_test',
    p_value: pValue,
    significant: pValue < alpha,
    means: { A: meanA, B: meanB },
    effect_size: effectSize
  }
}

function normCDF(x: number): number {
  // Approximation of normal CDF
  if (x < 0) return 1 - normCDF(-x)
  
  const t = 1 / (1 + 0.2316419 * x)
  const y = t * (0.319381530 + t * (-0.356563782 + t * (1.781477937 + 
                                                       t * (-1.821255978 + 1.330274429 * t))))
  return 1 - y * Math.exp(-x * x / 2) / Math.sqrt(2 * Math.PI)
}