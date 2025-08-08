import { serve } from "https://deno.land/std@0.168.0/http/server.ts"

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

interface HealthCheckResponse {
  status: 'healthy' | 'unhealthy' | 'degraded'
  timestamp: string
  ai_server: {
    url: string
    reachable: boolean
    response_time_ms?: number
    error?: string
  }
  edge_function: {
    name: string
    version: string
    environment: string
  }
  configuration: {
    ai_service_url: string
    docker_mode: boolean
    timeout_ms: number
  }
}

serve(async (req) => {
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders })
  }

  const startTime = Date.now()
  
  try {
    // Get configuration
    const isDocker = Deno.env.get('DOCKER_CONTAINER') === 'true'
    const aiServiceUrl = Deno.env.get('AI_SERVICE_URL') || 
                        Deno.env.get('AI_ORCHESTRATOR_URL') || 
                        Deno.env.get('AI_BRIDGE_URL') || 
                        'http://vcom-tunnel:8001'
    
    const timeout = parseInt(Deno.env.get('AI_REQUEST_TIMEOUT') || '10000')
    
    console.log(`Health check: Testing connection to AI server at ${aiServiceUrl}`)
    
    // Test AI server connection
    let aiServerReachable = false
    let aiServerError: string | undefined
    let aiResponseTime: number | undefined
    
    try {
      const controller = new AbortController()
      const timeoutId = setTimeout(() => controller.abort(), timeout)
      
      const aiStartTime = Date.now()
      const response = await fetch(`${aiServiceUrl}/health`, {
        method: 'GET',
        headers: {
          'Authorization': `Bearer ${Deno.env.get('AI_SERVICE_TOKEN') || 'default-token'}`
        },
        signal: controller.signal
      })
      
      clearTimeout(timeoutId)
      aiResponseTime = Date.now() - aiStartTime
      
      if (response.ok) {
        aiServerReachable = true
        const healthData = await response.json()
        console.log('AI server health response:', healthData)
      } else {
        aiServerError = `AI server returned status ${response.status}`
      }
    } catch (error) {
      aiServerError = error.message
      console.error('AI server health check failed:', error)
    }
    
    // Determine overall status
    const status: 'healthy' | 'unhealthy' | 'degraded' = 
      aiServerReachable ? 'healthy' : 'unhealthy'
    
    const response: HealthCheckResponse = {
      status,
      timestamp: new Date().toISOString(),
      ai_server: {
        url: aiServiceUrl,
        reachable: aiServerReachable,
        response_time_ms: aiResponseTime,
        error: aiServerError
      },
      edge_function: {
        name: 'ai-health-check',
        version: '1.0.0',
        environment: Deno.env.get('NODE_ENV') || 'development'
      },
      configuration: {
        ai_service_url: aiServiceUrl,
        docker_mode: isDocker,
        timeout_ms: timeout
      }
    }
    
    const totalTime = Date.now() - startTime
    console.log(`Health check completed in ${totalTime}ms - Status: ${status}`)
    
    return new Response(
      JSON.stringify(response, null, 2),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: status === 'healthy' ? 200 : 503
      }
    )
    
  } catch (error) {
    console.error('Health check error:', error)
    
    return new Response(
      JSON.stringify({ 
        status: 'unhealthy',
        error: error.message,
        timestamp: new Date().toISOString()
      }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 500 
      }
    )
  }
})