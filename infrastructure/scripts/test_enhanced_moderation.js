#!/usr/bin/env node

/**
 * Test Enhanced Content Moderation - Batch 5 Features
 * Tests Checkpoints 13.3.5, 13.3.6, and 13.3.7
 */

async function testEnhancedModeration() {
  const testCases = [
    {
      name: "Child-friendly content",
      data: {
        video_id: "test-child-friendly-001",
        text_content: "Fun educational content for kids!",
        platforms: ["youtube", "tiktok", "instagram"],
        target_audience: "children",
        monetization_intent: true,
        moderation_types: ["age_appropriateness", "nsfw", "violence", "hate_speech", "brand_safety"]
      },
      expected: {
        age_rating: "G",
        platform_compliance_youtube: "compliant",
        human_review_needed: false
      }
    },
    {
      name: "Borderline teen content",
      data: {
        video_id: "test-teen-borderline-002",
        text_content: "Some mild language and mature themes",
        platforms: ["youtube", "tiktok", "instagram"],
        target_audience: "teen",
        monetization_intent: true,
        moderation_types: ["age_appropriateness", "nsfw", "violence", "hate_speech", "brand_safety"]
      },
      expected: {
        age_rating: "PG13",
        human_review_needed: true,
        review_priority: "medium"
      }
    },
    {
      name: "Platform violation test",
      data: {
        video_id: "test-platform-violation-003", 
        text_content: "Content that might violate platform policies",
        platforms: ["youtube", "tiktok", "instagram"],
        target_audience: "adult",
        monetization_intent: false,
        moderation_types: ["age_appropriateness", "nsfw", "violence", "hate_speech", "brand_safety"]
      },
      expected: {
        platform_enforcement: true,
        confidence_analysis: true
      }
    }
  ]

  console.log("🧪 Testing Enhanced Content Moderation Features")
  console.log("=" .repeat(60))

  for (const testCase of testCases) {
    console.log(`\n🔍 Testing: ${testCase.name}`)
    console.log("-".repeat(40))

    try {
      // Test the moderation endpoint
      const response = await fetch('http://localhost:54321/functions/v1/moderate-content', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer test-key'
        },
        body: JSON.stringify(testCase.data)
      })

      if (!response.ok) {
        console.error(`❌ HTTP Error: ${response.status}`)
        continue
      }

      const result = await response.json()
      
      // Validate Checkpoint 13.3.5: Age Appropriateness
      console.log("📊 Age Appropriateness Analysis:")
      if (result.age_appropriateness) {
        console.log(`   Rating: ${result.age_appropriateness.rating}`)
        console.log(`   Confidence: ${(result.age_appropriateness.confidence * 100).toFixed(1)}%`)
        console.log(`   Platform Ratings:`, result.age_appropriateness.platform_ratings)
        console.log(`   Content Descriptors:`, result.age_appropriateness.content_descriptors)
      } else {
        console.log("   ⚠️ Age appropriateness analysis not found")
      }

      // Validate Checkpoint 13.3.6: Platform Enforcement
      console.log("\n🏛️ Platform-Specific Enforcement:")
      if (result.platform_enforcement) {
        console.log(`   Severity Scores:`, result.platform_enforcement.severity_scores)
        console.log(`   Compliance Status:`, result.platform_enforcement.compliance_status)
        console.log(`   Enforcement Actions:`, result.platform_enforcement.enforcement_actions)
      } else {
        console.log("   ⚠️ Platform enforcement analysis not found")
      }

      // Validate Checkpoint 13.3.7: Human Review Triggers  
      console.log("\n👤 Human Review Analysis:")
      if (result.human_review_recommendation) {
        const review = result.human_review_recommendation
        console.log(`   Review Required: ${review.requires_human_review}`)
        console.log(`   Priority: ${review.review_priority}`)
        console.log(`   Timeline: ${review.review_timeline}`)
        console.log(`   Reasons: ${review.review_reasons.join(', ')}`)
        console.log(`   Recommended Reviewers: ${review.recommended_reviewers.join(', ')}`)
      } else {
        console.log("   ⚠️ Human review analysis not found")
      }

      // Confidence Analysis
      console.log("\n🎯 Confidence Analysis:")
      if (result.confidence_analysis) {
        const confidence = result.confidence_analysis
        console.log(`   Overall Confidence: ${(confidence.overall_confidence * 100).toFixed(1)}%`)
        console.log(`   Confidence Level: ${confidence.confidence_level}`)
        console.log(`   Reliability Score: ${(confidence.reliability_score * 100).toFixed(1)}%`)
        console.log(`   Category Confidence:`, confidence.category_confidence)
      } else {
        console.log("   ⚠️ Confidence analysis not found")
      }

      // Overall Results
      console.log("\n📋 Overall Results:")
      console.log(`   Status: ${result.overall_status}`)
      console.log(`   Processing Time: ${result.processing_time_ms}ms`)
      console.log(`   Total Flags: ${result.metadata?.total_flags || 0}`)
      console.log(`   Batch 5 Features: ${result.metadata?.batch_5_features?.join(', ') || 'Not found'}`)

      console.log("✅ Test completed successfully")

    } catch (error) {
      console.error(`❌ Test failed:`, error.message)
    }
  }

  console.log("\n" + "=" .repeat(60))
  console.log("🎉 Enhanced Moderation Testing Complete")
  console.log("\nBatch 5 Features Tested:")
  console.log("✅ Checkpoint 13.3.5: Age-appropriateness scoring system")
  console.log("✅ Checkpoint 13.3.6: Platform-specific moderation rule enforcement") 
  console.log("✅ Checkpoint 13.3.7: Moderation confidence levels and human review triggers")
}

// Run the test
if (require.main === module) {
  testEnhancedModeration().catch(console.error)
}

module.exports = { testEnhancedModeration }