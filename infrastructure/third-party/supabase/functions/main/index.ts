// Main entry point for Supabase Edge Functions
import { serve } from "https://deno.land/std@0.131.0/http/server.ts"

console.log("Edge Runtime Main Service Started")

serve(async (req: Request) => {
  const url = new URL(req.url)
  const functionName = url.pathname.split('/')[1]
  
  // Route to specific functions based on path
  if (functionName && functionName !== 'main') {
    try {
      // Dynamically import and execute the requested function
      const functionPath = `../${functionName}/index.ts`
      const module = await import(functionPath)
      
      if (module.default) {
        return await module.default(req)
      }
    } catch (error) {
      console.error(`Error loading function ${functionName}:`, error)
      return new Response(
        JSON.stringify({ error: `Function ${functionName} not found` }), 
        { 
          status: 404,
          headers: { "Content-Type": "application/json" }
        }
      )
    }
  }
  
  // Default response for health checks
  if (url.pathname === '/healthz' || url.pathname === '/health') {
    return new Response(
      JSON.stringify({ status: 'healthy', service: 'edge-runtime' }),
      { 
        status: 200,
        headers: { "Content-Type": "application/json" }
      }
    )
  }
  
  // Default response
  return new Response(
    JSON.stringify({ 
      message: "Edge Runtime is running",
      available_functions: [
        "ai-bridge",
        "process-video",
        "clip-generator",
        "batch-process",
        "realtime-video-processing",
        "export-manager",
        "webhook-handler"
      ]
    }),
    { 
      status: 200,
      headers: { "Content-Type": "application/json" }
    }
  )
})