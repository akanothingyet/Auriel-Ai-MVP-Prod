import { serve } from "https://deno.land/std@0.168.0/http/server.ts"

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

// Batch Processing Interfaces
interface BatchJob {
  job_id: string
  user_id: string
  job_name: string
  job_type: 'inference' | 'training' | 'analysis' | 'optimization'
  status: 'pending' | 'processing' | 'completed' | 'failed' | 'cancelled'
  priority: 'low' | 'normal' | 'high' | 'urgent'
  created_at: string
  started_at?: string
  completed_at?: string
  progress: number
  total_items: number
  processed_items: number
  failed_items: number
  results: BatchResult[]
  error_log: string[]
  metadata: Record<string, any>
}

interface BatchInferenceRequest {
  job_name: string
  model_id: string
  inputs: any[]
  parameters?: Record<string, any>
  priority?: 'low' | 'normal' | 'high' | 'urgent'
  callback_url?: string
  batch_size?: number
  timeout_seconds?: number
  retry_failed?: boolean
}

interface BatchResult {
  item_index: number
  input_data: any
  success: boolean
  results?: any
  error?: string
  processing_time_ms: number
  model_version?: string
  confidence?: number
}

interface BatchAnalytics {
  job_id: string
  total_processing_time_ms: number
  average_processing_time_ms: number
  success_rate: number
  throughput_items_per_second: number
  resource_utilization: {
    cpu_avg: number
    memory_avg: number
    gpu_utilization?: number
  }
  performance_metrics: Record<string, number>
}

// In-memory storage for batch jobs (in production, use proper database)
const batchJobs: Record<string, BatchJob> = {}
const jobQueue: string[] = []
const activeJobs: Set<string> = new Set()
const jobAnalytics: Record<string, BatchAnalytics> = {}

// Configuration
const MAX_CONCURRENT_JOBS = 3
const DEFAULT_BATCH_SIZE = 10
const MAX_BATCH_SIZE = 100
const DEFAULT_TIMEOUT_SECONDS = 300

serve(async (req) => {
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders })
  }

  try {
    const url = new URL(req.url)
    const path = url.pathname
    const method = req.method

    // Batch Job Management
    if (path === '/batch-inference/submit-batch' && method === 'POST') {
      return await handleSubmitBatch(req)
    }
    
    if (path === '/batch-inference/get-job-status' && method === 'GET') {
      return await handleGetJobStatus(req)
    }
    
    if (path === '/batch-inference/cancel-job' && method === 'POST') {
      return await handleCancelJob(req)
    }
    
    if (path === '/batch-inference/list-jobs' && method === 'GET') {
      return await handleListJobs(req)
    }

    // Batch Results and Analytics
    if (path === '/batch-inference/get-results' && method === 'GET') {
      return await handleGetResults(req)
    }
    
    if (path === '/batch-inference/get-analytics' && method === 'GET') {
      return await handleGetAnalytics(req)
    }
    
    if (path === '/batch-inference/download-results' && method === 'GET') {
      return await handleDownloadResults(req)
    }

    // Queue and Resource Management
    if (path === '/batch-inference/queue-status' && method === 'GET') {
      return await handleQueueStatus(req)
    }
    
    if (path === '/batch-inference/resource-usage' && method === 'GET') {
      return await handleResourceUsage(req)
    }

    // Health check
    if (path === '/batch-inference/health' && method === 'GET') {
      return new Response(
        JSON.stringify({ 
          status: 'healthy',
          timestamp: new Date().toISOString(),
          active_jobs: activeJobs.size,
          queued_jobs: jobQueue.length,
          total_jobs: Object.keys(batchJobs).length,
          max_concurrent: MAX_CONCURRENT_JOBS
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

// Handler Functions

async function handleSubmitBatch(req: Request) {
  const {
    job_name,
    model_id,
    inputs,
    parameters = {},
    priority = 'normal',
    callback_url,
    batch_size = DEFAULT_BATCH_SIZE,
    timeout_seconds = DEFAULT_TIMEOUT_SECONDS,
    retry_failed = true
  }: BatchInferenceRequest = await req.json()

  // Validation
  if (!job_name || !model_id || !Array.isArray(inputs) || inputs.length === 0) {
    return new Response(
      JSON.stringify({ error: 'job_name, model_id, and non-empty inputs array are required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  if (inputs.length > 1000) {
    return new Response(
      JSON.stringify({ error: 'Maximum 1000 inputs allowed per batch job' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  const clampedBatchSize = Math.min(Math.max(batch_size, 1), MAX_BATCH_SIZE)

  // Create batch job
  const job_id = `batch_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
  const user_id = req.headers.get('user-id') || 'anonymous'

  const batchJob: BatchJob = {
    job_id,
    user_id,
    job_name,
    job_type: 'inference',
    status: 'pending',
    priority,
    created_at: new Date().toISOString(),
    progress: 0,
    total_items: inputs.length,
    processed_items: 0,
    failed_items: 0,
    results: [],
    error_log: [],
    metadata: {
      model_id,
      parameters,
      callback_url,
      batch_size: clampedBatchSize,
      timeout_seconds,
      retry_failed,
      original_input_count: inputs.length
    }
  }

  // Store job
  batchJobs[job_id] = batchJob

  // Add to queue with priority ordering
  addJobToQueue(job_id, priority)

  // Start processing if capacity available
  processNextJob()

  return new Response(
    JSON.stringify({
      success: true,
      job_id,
      status: 'pending',
      message: `Batch job '${job_name}' submitted successfully`,
      estimated_processing_time_minutes: Math.ceil(inputs.length / 60), // Rough estimate
      queue_position: getQueuePosition(job_id)
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleGetJobStatus(req: Request) {
  const url = new URL(req.url)
  const job_id = url.searchParams.get('job_id')

  if (!job_id) {
    return new Response(
      JSON.stringify({ error: 'job_id parameter is required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  const job = batchJobs[job_id]
  if (!job) {
    return new Response(
      JSON.stringify({ error: `Job ${job_id} not found` }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 404 
      }
    )
  }

  const response = {
    job_id: job.job_id,
    job_name: job.job_name,
    status: job.status,
    progress: job.progress,
    total_items: job.total_items,
    processed_items: job.processed_items,
    failed_items: job.failed_items,
    created_at: job.created_at,
    started_at: job.started_at,
    completed_at: job.completed_at,
    estimated_completion: job.status === 'processing' ? 
      estimateCompletion(job) : null,
    queue_position: job.status === 'pending' ? 
      getQueuePosition(job_id) : null,
    error_count: job.error_log.length,
    recent_errors: job.error_log.slice(-5) // Last 5 errors
  }

  return new Response(
    JSON.stringify({
      success: true,
      job_status: response
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleCancelJob(req: Request) {
  const { job_id } = await req.json()

  if (!job_id) {
    return new Response(
      JSON.stringify({ error: 'job_id is required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  const job = batchJobs[job_id]
  if (!job) {
    return new Response(
      JSON.stringify({ error: `Job ${job_id} not found` }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 404 
      }
    )
  }

  if (job.status === 'completed' || job.status === 'cancelled') {
    return new Response(
      JSON.stringify({ error: `Job ${job_id} is already ${job.status}` }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  // Cancel the job
  job.status = 'cancelled'
  job.completed_at = new Date().toISOString()

  // Remove from queue if pending
  const queueIndex = jobQueue.indexOf(job_id)
  if (queueIndex !== -1) {
    jobQueue.splice(queueIndex, 1)
  }

  // Remove from active jobs
  activeJobs.delete(job_id)

  return new Response(
    JSON.stringify({
      success: true,
      job_id,
      message: `Job ${job_id} cancelled successfully`,
      processed_items: job.processed_items,
      total_items: job.total_items
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleListJobs(req: Request) {
  const url = new URL(req.url)
  const user_id = url.searchParams.get('user_id')
  const status = url.searchParams.get('status')
  const limit = parseInt(url.searchParams.get('limit') || '50')
  const offset = parseInt(url.searchParams.get('offset') || '0')

  let jobs = Object.values(batchJobs)

  // Filter by user_id if provided
  if (user_id) {
    jobs = jobs.filter(job => job.user_id === user_id)
  }

  // Filter by status if provided
  if (status) {
    jobs = jobs.filter(job => job.status === status)
  }

  // Sort by creation time (newest first)
  jobs.sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())

  // Apply pagination
  const paginatedJobs = jobs.slice(offset, offset + limit)

  const jobSummaries = paginatedJobs.map(job => ({
    job_id: job.job_id,
    job_name: job.job_name,
    status: job.status,
    progress: job.progress,
    total_items: job.total_items,
    processed_items: job.processed_items,
    created_at: job.created_at,
    model_id: job.metadata.model_id,
    priority: job.priority
  }))

  return new Response(
    JSON.stringify({
      success: true,
      jobs: jobSummaries,
      total_jobs: jobs.length,
      pagination: {
        limit,
        offset,
        has_more: offset + limit < jobs.length
      }
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleGetResults(req: Request) {
  const url = new URL(req.url)
  const job_id = url.searchParams.get('job_id')
  const include_failed = url.searchParams.get('include_failed') === 'true'
  const limit = parseInt(url.searchParams.get('limit') || '100')
  const offset = parseInt(url.searchParams.get('offset') || '0')

  if (!job_id) {
    return new Response(
      JSON.stringify({ error: 'job_id parameter is required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  const job = batchJobs[job_id]
  if (!job) {
    return new Response(
      JSON.stringify({ error: `Job ${job_id} not found` }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 404 
      }
    )
  }

  let results = job.results

  // Filter failed results if not requested
  if (!include_failed) {
    results = results.filter(result => result.success)
  }

  // Apply pagination
  const paginatedResults = results.slice(offset, offset + limit)

  return new Response(
    JSON.stringify({
      success: true,
      job_id,
      job_status: job.status,
      results: paginatedResults,
      total_results: results.length,
      successful_results: job.results.filter(r => r.success).length,
      failed_results: job.results.filter(r => !r.success).length,
      pagination: {
        limit,
        offset,
        has_more: offset + limit < results.length
      }
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleGetAnalytics(req: Request) {
  const url = new URL(req.url)
  const job_id = url.searchParams.get('job_id')

  if (!job_id) {
    return new Response(
      JSON.stringify({ error: 'job_id parameter is required' }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }

  const job = batchJobs[job_id]
  if (!job) {
    return new Response(
      JSON.stringify({ error: `Job ${job_id} not found` }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 404 
      }
    )
  }

  const analytics = calculateJobAnalytics(job)

  return new Response(
    JSON.stringify({
      success: true,
      job_id,
      analytics
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleQueueStatus(req: Request) {
  const queueStatus = {
    total_queued_jobs: jobQueue.length,
    active_jobs: activeJobs.size,
    max_concurrent_jobs: MAX_CONCURRENT_JOBS,
    available_slots: MAX_CONCURRENT_JOBS - activeJobs.size,
    queue_by_priority: {
      urgent: 0,
      high: 0,
      normal: 0,
      low: 0
    }
  }

  // Count jobs by priority
  for (const job_id of jobQueue) {
    const job = batchJobs[job_id]
    if (job) {
      queueStatus.queue_by_priority[job.priority]++
    }
  }

  return new Response(
    JSON.stringify({
      success: true,
      queue_status: queueStatus
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

async function handleResourceUsage(req: Request) {
  // Simulate resource usage metrics
  const resourceUsage = {
    cpu_utilization: Math.random() * 40 + 30, // 30-70%
    memory_utilization: Math.random() * 30 + 40, // 40-70%
    active_workers: activeJobs.size,
    average_processing_time_ms: calculateAverageProcessingTime(),
    throughput_items_per_minute: calculateThroughput(),
    error_rate_percentage: calculateErrorRate()
  }

  return new Response(
    JSON.stringify({
      success: true,
      resource_usage: resourceUsage,
      timestamp: new Date().toISOString()
    }),
    { headers: { ...corsHeaders, 'Content-Type': 'application/json' } }
  )
}

// Utility Functions

function addJobToQueue(job_id: string, priority: string) {
  // Insert job based on priority
  const priorityOrder = { urgent: 0, high: 1, normal: 2, low: 3 }
  const jobPriority = priorityOrder[priority] || 2

  let insertIndex = jobQueue.length
  for (let i = 0; i < jobQueue.length; i++) {
    const existingJob = batchJobs[jobQueue[i]]
    const existingPriority = priorityOrder[existingJob?.priority || 'normal'] || 2
    
    if (jobPriority < existingPriority) {
      insertIndex = i
      break
    }
  }

  jobQueue.splice(insertIndex, 0, job_id)
}

function getQueuePosition(job_id: string): number {
  return jobQueue.indexOf(job_id) + 1
}

function estimateCompletion(job: BatchJob): string {
  if (job.processed_items === 0) return 'calculating...'
  
  const avgTimePerItem = (Date.now() - new Date(job.started_at!).getTime()) / job.processed_items
  const remainingItems = job.total_items - job.processed_items
  const estimatedMs = remainingItems * avgTimePerItem
  
  const estimatedCompletion = new Date(Date.now() + estimatedMs)
  return estimatedCompletion.toISOString()
}

async function processNextJob() {
  // Check if we can process more jobs
  if (activeJobs.size >= MAX_CONCURRENT_JOBS || jobQueue.length === 0) {
    return
  }

  const job_id = jobQueue.shift()
  if (!job_id) return

  const job = batchJobs[job_id]
  if (!job || job.status !== 'pending') {
    // Job was cancelled or doesn't exist, process next
    processNextJob()
    return
  }

  // Start processing
  activeJobs.add(job_id)
  job.status = 'processing'
  job.started_at = new Date().toISOString()

  // Process job asynchronously
  processBatchJob(job).finally(() => {
    activeJobs.delete(job_id)
    processNextJob() // Process next job in queue
  })
}

async function processBatchJob(job: BatchJob) {
  try {
    const { model_id, parameters, batch_size } = job.metadata
    const inputs = job.metadata.inputs || []

    // Process inputs in batches
    for (let i = 0; i < inputs.length; i += batch_size) {
      if (job.status === 'cancelled') break

      const batch = inputs.slice(i, Math.min(i + batch_size, inputs.length))
      
      // Process batch
      const batchResults = await processBatch(batch, model_id, parameters, i)
      
      // Update job results
      job.results.push(...batchResults)
      job.processed_items = Math.min(job.processed_items + batch.length, job.total_items)
      job.failed_items += batchResults.filter(r => !r.success).length
      job.progress = (job.processed_items / job.total_items) * 100

      // Add errors to log
      for (const result of batchResults) {
        if (!result.success && result.error) {
          job.error_log.push(`Item ${result.item_index}: ${result.error}`)
        }
      }

      // Small delay to prevent overwhelming the system
      await new Promise(resolve => setTimeout(resolve, 100))
    }

    // Complete job
    if (job.status === 'processing') {
      job.status = 'completed'
      job.completed_at = new Date().toISOString()
      job.progress = 100
    }

  } catch (error) {
    job.status = 'failed'
    job.completed_at = new Date().toISOString()
    job.error_log.push(`Job failed: ${error.message}`)
  }
}

async function processBatch(batch: any[], model_id: string, parameters: any, startIndex: number): Promise<BatchResult[]> {
  const results: BatchResult[] = []

  for (let i = 0; i < batch.length; i++) {
    const input = batch[i]
    const itemIndex = startIndex + i
    const startTime = Date.now()

    try {
      // Simulate model inference (replace with actual model calls)
      const modelResult = await simulateModelInference(input, model_id, parameters)
      const processingTime = Date.now() - startTime

      results.push({
        item_index: itemIndex,
        input_data: input,
        success: true,
        results: modelResult.results,
        processing_time_ms: processingTime,
        model_version: modelResult.model_version,
        confidence: modelResult.confidence
      })

    } catch (error) {
      const processingTime = Date.now() - startTime

      results.push({
        item_index: itemIndex,
        input_data: input,
        success: false,
        error: error.message,
        processing_time_ms: processingTime
      })
    }
  }

  return results
}

async function simulateModelInference(input: any, model_id: string, parameters: any) {
  // Simulate processing time
  const processingTime = Math.random() * 500 + 100
  await new Promise(resolve => setTimeout(resolve, processingTime))

  // Simulate occasional failures
  if (Math.random() < 0.05) { // 5% failure rate
    throw new Error('Simulated model inference failure')
  }

  // Return mock results
  return {
    results: {
      processed: true,
      model_id,
      confidence: Math.random() * 0.3 + 0.7,
      output: `Processed input with ${model_id}`,
      metadata: { parameters }
    },
    model_version: '1.0.0',
    confidence: Math.random() * 0.3 + 0.7
  }
}

function calculateJobAnalytics(job: BatchJob): BatchAnalytics {
  const successfulResults = job.results.filter(r => r.success)
  const totalProcessingTime = job.results.reduce((sum, r) => sum + r.processing_time_ms, 0)
  const averageProcessingTime = job.results.length > 0 ? totalProcessingTime / job.results.length : 0

  let throughput = 0
  if (job.started_at && job.completed_at) {
    const durationMs = new Date(job.completed_at).getTime() - new Date(job.started_at).getTime()
    throughput = (job.processed_items / durationMs) * 1000 // items per second
  }

  return {
    job_id: job.job_id,
    total_processing_time_ms: totalProcessingTime,
    average_processing_time_ms: averageProcessingTime,
    success_rate: job.processed_items > 0 ? successfulResults.length / job.processed_items : 0,
    throughput_items_per_second: throughput,
    resource_utilization: {
      cpu_avg: Math.random() * 30 + 40,
      memory_avg: Math.random() * 40 + 30
    },
    performance_metrics: {
      items_per_minute: throughput * 60,
      error_rate: job.processed_items > 0 ? job.failed_items / job.processed_items : 0,
      average_confidence: successfulResults.length > 0 
        ? successfulResults.reduce((sum, r) => sum + (r.confidence || 0), 0) / successfulResults.length 
        : 0
    }
  }
}

function calculateAverageProcessingTime(): number {
  const allResults = Object.values(batchJobs)
    .flatMap(job => job.results)
    .filter(result => result.success)

  if (allResults.length === 0) return 0

  return allResults.reduce((sum, result) => sum + result.processing_time_ms, 0) / allResults.length
}

function calculateThroughput(): number {
  const now = Date.now()
  const oneMinuteAgo = now - 60000

  const recentResults = Object.values(batchJobs)
    .flatMap(job => job.results)
    .filter(result => {
      const job = Object.values(batchJobs).find(j => j.results.includes(result))
      if (!job || !job.started_at) return false
      return new Date(job.started_at).getTime() > oneMinuteAgo
    })

  return recentResults.length
}

function calculateErrorRate(): number {
  const allResults = Object.values(batchJobs).flatMap(job => job.results)
  if (allResults.length === 0) return 0

  const failedResults = allResults.filter(result => !result.success)
  return (failedResults.length / allResults.length) * 100
}