import { NextRequest, NextResponse } from 'next/server'

export async function POST(request: NextRequest) {
  console.log('Video upload handler called')
  console.log('Method:', request.method)
  console.log('URL:', request.url)
  console.log('Headers:', Object.fromEntries(request.headers.entries()))
  
  try {
    const contentType = request.headers.get('content-type')
    console.log('Content-Type:', contentType)
    
    if (contentType?.includes('application/json')) {
      // Handle JSON requests (initialize/finalize)
      const body = await request.json()
      console.log('Received JSON body:', body)
      
      if (body.action === 'initialize') {
        console.log('Processing initialize request for file:', body.filename)
        
        // Validate required fields
        if (!body.filename || !body.totalSize || !body.userId) {
          console.error('Missing required fields:', { filename: body.filename, totalSize: body.totalSize, userId: body.userId })
          return NextResponse.json(
            { error: 'Missing required fields: filename, totalSize, userId' },
            { status: 400 }
          )
        }
        
        const uploadId = `upload_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
        console.log('Generated uploadId:', uploadId)
        
        const response = {
          uploadId,
          message: 'Upload initialized (mock)',
          filename: body.filename,
          totalSize: body.totalSize,
          userId: body.userId
        }
        
        console.log('Sending initialize response:', response)
        return NextResponse.json(response)
      }
      
      if (body.action === 'finalize') {
        console.log('Processing finalize request for uploadId:', body.uploadId)
        
        const response = {
          success: true,
          videoId: body.videoId,
          uploadId: body.uploadId,
          message: 'Upload finalized (mock)'
        }
        
        console.log('Sending finalize response:', response)
        return NextResponse.json(response)
      }
      
      console.error('Unknown action:', body.action)
      return NextResponse.json({ error: `Unknown action: ${body.action}` }, { status: 400 })
    } else {
      // Handle form data (chunk upload)
      console.log('Processing chunk upload (form data)')
      const formData = await request.formData()
      const chunk = formData.get('chunk') as File
      const chunkNumber = formData.get('chunkNumber') as string
      
      console.log(`Chunk upload: chunk ${chunkNumber} (${chunk?.size} bytes)`)
      
      if (!chunk || !chunkNumber) {
        console.error('Missing chunk or chunkNumber in form data')
        return NextResponse.json(
          { error: 'Missing chunk or chunkNumber' },
          { status: 400 }
        )
      }
      
      const response = {
        success: true,
        chunkNumber: parseInt(chunkNumber),
        chunkSize: chunk.size,
        message: 'Chunk uploaded (mock)'
      }
      
      console.log('Sending chunk response:', response)
      return NextResponse.json(response)
    }
  } catch (error) {
    console.error('Video upload handler error:', error)
    const errorMessage = error instanceof Error ? error.message : 'Unknown error'
    console.error('Error details:', errorMessage)
    
    return NextResponse.json(
      { 
        error: 'Request failed', 
        details: errorMessage,
        timestamp: new Date().toISOString()
      },
      { status: 500 }
    )
  }
}

// Also handle GET requests for debugging
export async function GET(request: NextRequest) {
  console.log('GET request to video-upload-handler')
  return NextResponse.json({
    status: 'active',
    endpoint: '/api/supabase/video-upload-handler',
    methods: ['POST'],
    timestamp: new Date().toISOString()
  })
}