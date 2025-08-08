import { NextRequest, NextResponse } from 'next/server'

export async function POST(request: NextRequest) {
  try {
    const formData = await request.formData()
    const file = formData.get('file') as File
    const videoId = formData.get('videoId') as string

    if (!file) {
      return NextResponse.json({ error: 'No file provided' }, { status: 400 })
    }

    console.log(`Forwarding upload: ${file.name} (${file.size} bytes) with ID: ${videoId}`)

    // Forward to the actual backend server
    const backendUrl = process.env.NEXT_PUBLIC_AI_SERVER_URL || 'http://localhost:8000'
    const backendFormData = new FormData()
    backendFormData.append('file', file)
    if (videoId) {
      backendFormData.append('videoId', videoId)
    }

    const backendResponse = await fetch(`${backendUrl}/api/v1/storage/upload/direct`, {
      method: 'POST',
      body: backendFormData
    })

    if (!backendResponse.ok) {
      const errorText = await backendResponse.text()
      console.error(`Backend upload failed: ${backendResponse.status} ${backendResponse.statusText}`, errorText)
      
      let errorMessage = `Backend upload failed (${backendResponse.status}: ${backendResponse.statusText})`
      if (errorText) {
        try {
          const parsedError = JSON.parse(errorText)
          errorMessage += ` - ${parsedError.detail || parsedError.error || parsedError.message || errorText}`
        } catch {
          errorMessage += ` - ${errorText}`
        }
      }
      
      return NextResponse.json({ error: errorMessage }, { status: backendResponse.status })
    }

    const result = await backendResponse.json()
    console.log('Backend upload successful:', result)
    
    return NextResponse.json(result)
  } catch (error) {
    console.error('Upload proxy error:', error)
    return NextResponse.json(
      { error: 'Upload failed', details: error instanceof Error ? error.message : 'Unknown error' },
      { status: 500 }
    )
  }
}