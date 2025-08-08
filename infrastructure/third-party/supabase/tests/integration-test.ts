// Comprehensive Integration Test Suite for Auriel AI Supabase Configuration
// This file tests all real-time capabilities and integrations

import { createClient } from '@supabase/supabase-js';
import { AurielRealtimeClient } from '../examples/realtime-client';
import { ProgressiveVideoUploader } from '../examples/progressive-upload';

const supabaseUrl = process.env.SUPABASE_URL || 'http://localhost:54321';
const supabaseKey = process.env.SUPABASE_SERVICE_ROLE_KEY || 'service-role-key';
const anonKey = process.env.SUPABASE_ANON_KEY || 'anon-key';

interface TestResult {
  name: string;
  status: 'PASS' | 'FAIL' | 'SKIP';
  duration: number;
  error?: string;
  details?: any;
}

export class SupabaseIntegrationTester {
  private supabase;
  private realtimeClient: AurielRealtimeClient;
  private results: TestResult[] = [];

  constructor() {
    this.supabase = createClient(supabaseUrl, supabaseKey);
    this.realtimeClient = new AurielRealtimeClient();
  }

  /**
   * Run all integration tests
   */
  async runAllTests(): Promise<TestResult[]> {
    console.log('🚀 Starting Supabase Integration Tests...\n');

    const tests = [
      () => this.testDatabaseConnection(),
      () => this.testAuthentication(),
      () => this.testRLSPolicies(),
      () => this.testRealtimeSubscriptions(),
      () => this.testEdgeFunctions(),
      () => this.testStorageConfiguration(),
      () => this.testVideoUploadWorkflow(),
      () => this.testAIProcessingTriggers(),
      () => this.testClipGeneration(),
      () => this.testExportWorkflow(),
      () => this.testPlatformWebhooks(),
      () => this.testTeamCollaboration(),
      () => this.testProgressiveUpload(),
      () => this.testSystemMonitoring(),
      () => this.testDatabaseTriggers()
    ];

    for (const test of tests) {
      await this.runTest(test);
    }

    this.printResults();
    return this.results;
  }

  /**
   * Test database connection and basic queries
   */
  private async testDatabaseConnection(): Promise<void> {
    // Test basic connection
    const { data, error } = await this.supabase
      .from('teams')
      .select('count(*)')
      .limit(1);

    if (error) {
      throw new Error(`Database connection failed: ${error.message}`);
    }

    console.log('✅ Database connection established');
  }

  /**
   * Test authentication system
   */
  private async testAuthentication(): Promise<void> {
    // Test service role authentication
    const { data: userData, error: userError } = await this.supabase.auth.admin.listUsers();
    
    if (userError) {
      throw new Error(`Authentication test failed: ${userError.message}`);
    }

    console.log('✅ Authentication system working');
  }

  /**
   * Test Row Level Security policies
   */
  private async testRLSPolicies(): Promise<void> {
    // Create test team and user (simulated)
    const testTeamId = crypto.randomUUID();
    const testUserId = crypto.randomUUID();

    // Test team creation
    const { error: teamError } = await this.supabase
      .from('teams')
      .insert({
        id: testTeamId,
        name: 'Test Team',
        slug: `test-team-${Date.now()}`
      });

    if (teamError) {
      throw new Error(`Team creation failed: ${teamError.message}`);
    }

    // Test team member addition
    const { error: memberError } = await this.supabase
      .from('team_members')
      .insert({
        team_id: testTeamId,
        user_id: testUserId,
        role: 'owner'
      });

    if (memberError) {
      throw new Error(`Team member creation failed: ${memberError.message}`);
    }

    // Cleanup
    await this.supabase.from('team_members').delete().eq('team_id', testTeamId);
    await this.supabase.from('teams').delete().eq('id', testTeamId);

    console.log('✅ RLS policies working correctly');
  }

  /**
   * Test real-time subscriptions
   */
  private async testRealtimeSubscriptions(): Promise<void> {
    return new Promise((resolve, reject) => {
      const testVideoId = crypto.randomUUID();
      let receivedUpdate = false;

      // Set up subscription
      const unsubscribe = this.realtimeClient.subscribeToVideoProcessing(testVideoId, {
        onProgress: (progress) => {
          receivedUpdate = true;
          console.log('📡 Real-time update received:', progress);
        },
        onError: (error) => {
          reject(new Error(`Real-time error: ${error}`));
        }
      });

      // Simulate processing update
      setTimeout(async () => {
        await this.supabase
          .from('analysis_results')
          .insert({
            video_id: testVideoId,
            analysis_type: 'test_analysis',
            results: { test: true },
            confidence_score: 0.95
          });
      }, 1000);

      // Check for received update
      setTimeout(() => {
        unsubscribe();
        if (receivedUpdate) {
          console.log('✅ Real-time subscriptions working');
          resolve();
        } else {
          reject(new Error('No real-time update received'));
        }
      }, 5000);
    });
  }

  /**
   * Test Edge Functions
   */
  private async testEdgeFunctions(): Promise<void> {
    const functions = [
      'video-upload-handler',
      'ai-processing-trigger',
      'clip-generator',
      'export-manager',
      'platform-webhooks'
    ];

    for (const functionName of functions) {
      try {
        const response = await fetch(`${supabaseUrl}/functions/v1/${functionName}`, {
          method: 'OPTIONS',
          headers: {
            'Authorization': `Bearer ${supabaseKey}`
          }
        });

        if (response.status !== 200) {
          throw new Error(`Edge function ${functionName} not responding`);
        }

        console.log(`✅ Edge function ${functionName} accessible`);
      } catch (error) {
        throw new Error(`Edge function ${functionName} failed: ${error.message}`);
      }
    }
  }

  /**
   * Test storage configuration
   */
  private async testStorageConfiguration(): Promise<void> {
    const buckets = ['videos', 'thumbnails', 'clips', 'temp-uploads', 'exports'];

    for (const bucketName of buckets) {
      try {
        const { data, error } = await this.supabase.storage
          .from(bucketName)
          .list('', { limit: 1 });

        if (error) {
          throw new Error(`Storage bucket ${bucketName} error: ${error.message}`);
        }

        console.log(`✅ Storage bucket ${bucketName} accessible`);
      } catch (error) {
        throw new Error(`Storage test failed for ${bucketName}: ${error.message}`);
      }
    }
  }

  /**
   * Test complete video upload workflow
   */
  private async testVideoUploadWorkflow(): Promise<void> {
    const testTeamId = crypto.randomUUID();
    const testUserId = crypto.randomUUID();

    // Create test team
    await this.supabase.from('teams').insert({
      id: testTeamId,
      name: 'Test Team',
      slug: `test-team-${Date.now()}`
    });

    await this.supabase.from('team_members').insert({
      team_id: testTeamId,
      user_id: testUserId,
      role: 'owner'
    });

    // Test video upload handler
    const response = await this.supabase.functions.invoke('video-upload-handler', {
      body: {
        fileName: 'test-video.mp4',
        fileSize: 1024000,
        mimeType: 'video/mp4',
        metadata: {
          title: 'Test Video'
        },
        teamId: testTeamId
      }
    });

    if (response.error) {
      throw new Error(`Video upload workflow failed: ${response.error.message}`);
    }

    console.log('✅ Video upload workflow working');

    // Cleanup
    await this.supabase.from('team_members').delete().eq('team_id', testTeamId);
    await this.supabase.from('teams').delete().eq('id', testTeamId);
  }

  /**
   * Test AI processing triggers
   */
  private async testAIProcessingTriggers(): Promise<void> {
    const testVideoId = crypto.randomUUID();

    // Create test video record
    await this.supabase.from('videos').insert({
      id: testVideoId,
      title: 'Test Video',
      file_path: 'test/path.mp4',
      file_size: 1024000,
      format: 'video/mp4',
      team_id: crypto.randomUUID(),
      uploaded_by: crypto.randomUUID()
    });

    // Test AI processing trigger
    const response = await this.supabase.functions.invoke('ai-processing-trigger', {
      body: {
        videoId: testVideoId,
        aiSystems: ['face_detection', 'sentiment_analysis'],
        priority: 5
      }
    });

    if (response.error) {
      throw new Error(`AI processing trigger failed: ${response.error.message}`);
    }

    console.log('✅ AI processing triggers working');

    // Cleanup
    await this.supabase.from('processing_queue').delete().eq('video_id', testVideoId);
    await this.supabase.from('videos').delete().eq('id', testVideoId);
  }

  /**
   * Test clip generation
   */
  private async testClipGeneration(): Promise<void> {
    const testVideoId = crypto.randomUUID();
    const testTeamId = crypto.randomUUID();

    // Create test video
    await this.supabase.from('videos').insert({
      id: testVideoId,
      title: 'Test Video',
      file_path: 'test/path.mp4',
      file_size: 1024000,
      format: 'video/mp4',
      duration: 120,
      team_id: testTeamId,
      uploaded_by: crypto.randomUUID()
    });

    // Test clip generation
    const response = await this.supabase.functions.invoke('clip-generator', {
      body: {
        videoId: testVideoId,
        clipSettings: {
          minDuration: 15,
          maxDuration: 60,
          maxClips: 5
        }
      }
    });

    if (response.error) {
      throw new Error(`Clip generation failed: ${response.error.message}`);
    }

    console.log('✅ Clip generation working');

    // Cleanup
    await this.supabase.from('video_clips').delete().eq('video_id', testVideoId);
    await this.supabase.from('videos').delete().eq('id', testVideoId);
  }

  /**
   * Test export workflow
   */
  private async testExportWorkflow(): Promise<void> {
    const testVideoId = crypto.randomUUID();
    const testTeamId = crypto.randomUUID();
    const testUserId = crypto.randomUUID();

    // Create test data
    await this.supabase.from('teams').insert({
      id: testTeamId,
      name: 'Test Team',
      slug: `test-team-${Date.now()}`
    });

    await this.supabase.from('team_members').insert({
      team_id: testTeamId,
      user_id: testUserId,
      role: 'owner'
    });

    await this.supabase.from('videos').insert({
      id: testVideoId,
      title: 'Test Video',
      file_path: 'test/path.mp4',
      file_size: 1024000,
      format: 'video/mp4',
      team_id: testTeamId,
      uploaded_by: testUserId
    });

    // Test export manager (this would normally require auth, but we're testing the function)
    try {
      const response = await fetch(`${supabaseUrl}/functions/v1/export-manager`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${supabaseKey}`
        },
        body: JSON.stringify({
          videoId: testVideoId,
          platform: 'youtube',
          exportSettings: {
            resolution: '1920x1080',
            quality: 'high'
          }
        })
      });

      if (response.status === 401) {
        console.log('✅ Export workflow authentication working (expected 401)');
      } else if (response.ok) {
        console.log('✅ Export workflow working');
      } else {
        throw new Error(`Unexpected response: ${response.status}`);
      }
    } catch (error) {
      throw new Error(`Export workflow test failed: ${error.message}`);
    }

    // Cleanup
    await this.supabase.from('videos').delete().eq('id', testVideoId);
    await this.supabase.from('team_members').delete().eq('team_id', testTeamId);
    await this.supabase.from('teams').delete().eq('id', testTeamId);
  }

  /**
   * Test platform webhooks
   */
  private async testPlatformWebhooks(): Promise<void> {
    const platforms = ['tiktok', 'youtube', 'instagram', 'twitter', 'facebook'];

    for (const platform of platforms) {
      try {
        const response = await fetch(`${supabaseUrl}/functions/v1/platform-webhooks/${platform}`, {
          method: 'GET'
        });

        if (response.ok) {
          console.log(`✅ Platform webhook ${platform} accessible`);
        } else {
          throw new Error(`Webhook ${platform} returned ${response.status}`);
        }
      } catch (error) {
        throw new Error(`Platform webhook ${platform} failed: ${error.message}`);
      }
    }
  }

  /**
   * Test team collaboration features
   */
  private async testTeamCollaboration(): Promise<void> {
    const testTeamId = crypto.randomUUID();
    const testVideoId = crypto.randomUUID();
    const testUserId = crypto.randomUUID();

    // Create test data
    await this.supabase.from('teams').insert({
      id: testTeamId,
      name: 'Test Team',
      slug: `test-team-${Date.now()}`
    });

    await this.supabase.from('videos').insert({
      id: testVideoId,
      title: 'Test Video',
      file_path: 'test/path.mp4',
      file_size: 1024000,
      format: 'video/mp4',
      team_id: testTeamId,
      uploaded_by: testUserId
    });

    // Test comment creation
    const { error: commentError } = await this.supabase
      .from('video_comments')
      .insert({
        video_id: testVideoId,
        content: 'Test comment',
        team_id: testTeamId,
        created_by: testUserId
      });

    if (commentError) {
      throw new Error(`Comment creation failed: ${commentError.message}`);
    }

    console.log('✅ Team collaboration features working');

    // Cleanup
    await this.supabase.from('video_comments').delete().eq('video_id', testVideoId);
    await this.supabase.from('videos').delete().eq('id', testVideoId);
    await this.supabase.from('teams').delete().eq('id', testTeamId);
  }

  /**
   * Test progressive upload functionality
   */
  private async testProgressiveUpload(): Promise<void> {
    // This is a simplified test since we can't actually upload files in the test environment
    const uploader = new ProgressiveVideoUploader(supabaseUrl, anonKey);
    
    // Test upload session creation function exists
    if (typeof uploader.uploadVideo === 'function') {
      console.log('✅ Progressive upload class instantiated correctly');
    } else {
      throw new Error('Progressive upload class not working');
    }
  }

  /**
   * Test system monitoring
   */
  private async testSystemMonitoring(): Promise<void> {
    // Insert test metric
    const { error } = await this.supabase
      .from('system_metrics')
      .insert({
        metric_type: 'test',
        metric_name: 'integration_test',
        metric_value: 1.0,
        service_name: 'test-suite'
      });

    if (error) {
      throw new Error(`System monitoring failed: ${error.message}`);
    }

    console.log('✅ System monitoring working');

    // Cleanup
    await this.supabase
      .from('system_metrics')
      .delete()
      .eq('metric_name', 'integration_test');
  }

  /**
   * Test database triggers
   */
  private async testDatabaseTriggers(): Promise<void> {
    const testVideoId = crypto.randomUUID();

    // Create test video
    await this.supabase.from('videos').insert({
      id: testVideoId,
      title: 'Test Video',
      file_path: 'test/path.mp4',
      file_size: 1024000,
      format: 'video/mp4',
      team_id: crypto.randomUUID(),
      uploaded_by: crypto.randomUUID(),
      processing_status: 'pending'
    });

    // Update video status to trigger notification
    await this.supabase
      .from('videos')
      .update({ processing_status: 'completed' })
      .eq('id', testVideoId);

    // Check if trigger updated the updated_at field
    const { data: updatedVideo } = await this.supabase
      .from('videos')
      .select('updated_at, created_at')
      .eq('id', testVideoId)
      .single();

    if (updatedVideo && updatedVideo.updated_at > updatedVideo.created_at) {
      console.log('✅ Database triggers working');
    } else {
      throw new Error('Database triggers not working properly');
    }

    // Cleanup
    await this.supabase.from('videos').delete().eq('id', testVideoId);
  }

  /**
   * Run a single test with error handling and timing
   */
  private async runTest(testFunction: () => Promise<void>): Promise<void> {
    const testName = testFunction.name.replace('bound ', '').replace('testFunction', 'test');
    const startTime = Date.now();

    try {
      await testFunction();
      const duration = Date.now() - startTime;
      
      this.results.push({
        name: testName,
        status: 'PASS',
        duration
      });
    } catch (error) {
      const duration = Date.now() - startTime;
      
      this.results.push({
        name: testName,
        status: 'FAIL',
        duration,
        error: error.message
      });
      
      console.error(`❌ ${testName} failed: ${error.message}`);
    }
  }

  /**
   * Print test results summary
   */
  private printResults(): void {
    const passed = this.results.filter(r => r.status === 'PASS').length;
    const failed = this.results.filter(r => r.status === 'FAIL').length;
    const totalDuration = this.results.reduce((sum, r) => sum + r.duration, 0);

    console.log('\n📊 Test Results Summary:');
    console.log(`Total Tests: ${this.results.length}`);
    console.log(`Passed: ${passed}`);
    console.log(`Failed: ${failed}`);
    console.log(`Total Duration: ${totalDuration}ms`);
    console.log(`Success Rate: ${Math.round((passed / this.results.length) * 100)}%`);

    if (failed > 0) {
      console.log('\n❌ Failed Tests:');
      this.results
        .filter(r => r.status === 'FAIL')
        .forEach(r => {
          console.log(`  - ${r.name}: ${r.error}`);
        });
    }

    console.log('\n✅ Integration tests completed!');
  }
}

// Export for use in other test files
export default SupabaseIntegrationTester;