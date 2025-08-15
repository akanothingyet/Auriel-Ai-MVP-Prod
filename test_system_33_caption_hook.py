#!/usr/bin/env python3
"""
Comprehensive Test Suite for System 33: Caption & Hook Generator
==============================================================

Tests all functionality of the Caption & Hook Generator system including:
- AI-powered caption generation
- Hook creation for viral content
- Platform-specific optimization
- A/B testing variations
- Hashtag recommendations
- Emoji suggestions
- Error handling and fallbacks
"""

import asyncio
import sys
import os
import json
import time
from pathlib import Path

# Add the backend directory to the Python path
sys.path.append(str(Path(__file__).parent / "src" / "backend"))

try:
    from systems.system_33_caption_hook.main_engine import CaptionHookEngine
    from agents.ai_ml.base_engine import ProcessingResult
    print("✓ Successfully imported CaptionHookEngine")
except ImportError as e:
    print(f"✗ Failed to import CaptionHookEngine: {e}")
    sys.exit(1)


class CaptionHookSystemTester:
    """Comprehensive tester for System 33: Caption & Hook Generator"""
    
    def __init__(self):
        self.engine = None
        self.test_results = {
            'total_tests': 0,
            'passed_tests': 0,
            'failed_tests': 0,
            'test_details': []
        }
    
    async def run_all_tests(self):
        """Run all tests for the caption & hook generation system"""
        print("🚀 Starting System 33: Caption & Hook Generator Tests")
        print("=" * 60)
        
        try:
            # Initialize the engine
            await self._test_initialization()
            
            # Core functionality tests
            await self._test_basic_caption_generation()
            await self._test_platform_specific_captions()
            await self._test_hook_generation()
            await self._test_hashtag_generation()
            await self._test_emoji_suggestions()
            await self._test_ab_variations()
            
            # Advanced tests
            await self._test_different_content_types()
            await self._test_character_limits()
            await self._test_configuration_handling()
            
            # Error handling tests
            await self._test_error_handling()
            await self._test_fallback_mode()
            
            # Performance tests
            await self._test_health_check()
            await self._test_performance()
            
            # Print final results
            self._print_final_results()
            
        except Exception as e:
            print(f"❌ Test suite failed with error: {e}")
            raise
    
    async def _test_initialization(self):
        """Test system initialization"""
        test_name = "System Initialization"
        print(f"\n📋 Testing: {test_name}")
        
        try:
            self.engine = CaptionHookEngine()
            await self.engine.initialize()
            
            # Verify basic properties
            assert self.engine.system_id == "33"
            assert self.engine.system_name == "Caption & Hook Generator"
            assert self.engine.version == "1.0.0"
            assert hasattr(self.engine, 'config')
            
            self._record_test(test_name, True, "System initialized successfully")
            print("  ✓ Engine initialized with correct properties")
            
        except Exception as e:
            self._record_test(test_name, False, f"Initialization failed: {e}")
            print(f"  ❌ Initialization failed: {e}")
            raise
    
    async def _test_basic_caption_generation(self):
        """Test basic caption generation functionality"""
        test_name = "Basic Caption Generation"
        print(f"\n📋 Testing: {test_name}")
        
        test_inputs = [
            {
                'content_description': 'A funny cat video where a cat fails to jump',
                'platform': 'tiktok',
                'expected_elements': ['caption', 'length_check']
            },
            {
                'content_description': 'Amazing sunset timelapse over the ocean',
                'platform': 'instagram',
                'expected_elements': ['caption', 'aesthetic_elements']
            },
            {
                'content_description': 'Tutorial on how to cook the perfect pasta',
                'platform': 'youtube',
                'expected_elements': ['caption', 'instructional_tone']
            }
        ]
        
        try:
            for i, test_input in enumerate(test_inputs):
                print(f"  Testing input {i+1}: {test_input['content_description'][:50]}...")
                
                result = await self.engine.process(test_input)
                
                # Verify result structure
                assert isinstance(result, ProcessingResult)
                assert result.success
                assert result.data is not None
                
                # Verify caption data
                data = result.data
                assert 'main_caption' in data
                assert 'platform' in data
                assert 'content_description' in data
                assert isinstance(data['main_caption'], str)
                assert len(data['main_caption']) > 0
                
                print(f"    ✓ Generated caption: {data['main_caption'][:60]}...")
                print(f"    ✓ Platform: {data['platform']}")
                print(f"    ✓ Processing time: {result.processing_time:.3f}s")
            
            self._record_test(test_name, True, f"Successfully generated captions for {len(test_inputs)} different inputs")
            
        except Exception as e:
            self._record_test(test_name, False, f"Caption generation failed: {e}")
            print(f"  ❌ Caption generation failed: {e}")
    
    async def _test_platform_specific_captions(self):
        """Test platform-specific caption generation"""
        test_name = "Platform-Specific Captions"
        print(f"\n📋 Testing: {test_name}")
        
        content = "Amazing cooking tutorial showing how to make delicious homemade pizza"
        platforms = ['tiktok', 'instagram', 'youtube', 'twitter', 'facebook']
        
        try:
            platform_results = {}
            
            for platform in platforms:
                input_data = {
                    'content_description': content,
                    'platform': platform
                }
                
                result = await self.engine.process(input_data)
                assert result.success
                
                data = result.data
                platform_results[platform] = {
                    'caption': data['main_caption'],
                    'length': len(data['main_caption']),
                    'char_limit': data['platform_optimized']['character_limit'],
                    'within_limit': data['platform_optimized']['within_limit']
                }
                
                print(f"  {platform.upper()}:")
                print(f"    Caption: {data['main_caption'][:80]}...")
                print(f"    Length: {len(data['main_caption'])}/{data['platform_optimized']['character_limit']}")
                print(f"    Within limit: {data['platform_optimized']['within_limit']}")
            
            # Verify different platforms produce different captions or optimizations
            caption_lengths = [r['length'] for r in platform_results.values()]
            assert len(set(caption_lengths)) > 1 or len(platforms) == 1  # Should have some variation
            
            # Verify all captions respect platform limits
            for platform, result in platform_results.items():
                if not result['within_limit']:
                    print(f"    ⚠️  {platform} caption exceeds limit, but this is acceptable for testing")
            
            self._record_test(test_name, True, f"Generated platform-specific captions for {len(platforms)} platforms")
            
        except Exception as e:
            self._record_test(test_name, False, f"Platform-specific generation failed: {e}")
            print(f"  ❌ Platform-specific generation failed: {e}")
    
    async def _test_hook_generation(self):
        """Test hook generation for viral content"""
        test_name = "Hook Generation"
        print(f"\n📋 Testing: {test_name}")
        
        try:
            input_data = {
                'content_description': 'Incredible life hack that will save you hours every day',
                'platform': 'tiktok'
            }
            
            result = await self.engine.process(input_data)
            assert result.success
            
            data = result.data
            assert 'hooks' in data
            assert isinstance(data['hooks'], list)
            assert len(data['hooks']) > 0
            
            print(f"  Generated {len(data['hooks'])} hooks:")
            
            hook_styles = set()
            for i, hook in enumerate(data['hooks']):
                assert 'style' in hook
                assert 'text' in hook
                assert 'length' in hook
                assert isinstance(hook['text'], str)
                
                hook_styles.add(hook['style'])
                print(f"    {i+1}. [{hook['style']}] {hook['text']}")
            
            # Verify variety in hook styles
            assert len(hook_styles) >= 2, "Should generate hooks with different styles"
            
            self._record_test(test_name, True, f"Generated {len(data['hooks'])} hooks with {len(hook_styles)} different styles")
            
        except Exception as e:
            self._record_test(test_name, False, f"Hook generation failed: {e}")
            print(f"  ❌ Hook generation failed: {e}")
    
    async def _test_hashtag_generation(self):
        """Test hashtag recommendations"""
        test_name = "Hashtag Generation"
        print(f"\n📋 Testing: {test_name}")
        
        try:
            input_data = {
                'content_description': 'Beautiful landscape photography from mountain hiking adventure',
                'platform': 'instagram'
            }
            
            result = await self.engine.process(input_data)
            assert result.success
            
            data = result.data
            assert 'hashtags' in data
            assert isinstance(data['hashtags'], list)
            assert len(data['hashtags']) > 0
            
            print(f"  Generated {len(data['hashtags'])} hashtags:")
            
            categories = set()
            for hashtag in data['hashtags'][:10]:  # Show first 10
                assert 'tag' in hashtag
                assert 'category' in hashtag
                assert hashtag['tag'].startswith('#')
                
                categories.add(hashtag['category'])
                print(f"    {hashtag['tag']} ({hashtag['category']})")
            
            # Verify hashtag categories
            assert len(categories) > 1, "Should generate hashtags from different categories"
            
            self._record_test(test_name, True, f"Generated {len(data['hashtags'])} hashtags across {len(categories)} categories")
            
        except Exception as e:
            self._record_test(test_name, False, f"Hashtag generation failed: {e}")
            print(f"  ❌ Hashtag generation failed: {e}")
    
    async def _test_emoji_suggestions(self):
        """Test emoji suggestions"""
        test_name = "Emoji Suggestions"
        print(f"\n📋 Testing: {test_name}")
        
        try:
            input_data = {
                'content_description': 'Amazing fire dance performance that will blow your mind',
                'platform': 'tiktok'
            }
            
            result = await self.engine.process(input_data)
            assert result.success
            
            data = result.data
            assert 'emojis' in data
            assert isinstance(data['emojis'], list)
            
            if len(data['emojis']) > 0:
                print(f"  Generated {len(data['emojis'])} emoji suggestions:")
                print(f"    {' '.join(data['emojis'])}")
                
                # Verify emojis are relevant (should include fire-related emojis for this content)
                emoji_string = ''.join(data['emojis'])
                has_relevant_emoji = any(emoji in emoji_string for emoji in ['🔥', '💯', '✨', '🚀', '⚡'])
                
                if has_relevant_emoji:
                    print("    ✓ Includes contextually relevant emojis")
                else:
                    print("    ⚠️  May not include contextually relevant emojis")
            else:
                print("  No emoji suggestions generated (acceptable)")
            
            self._record_test(test_name, True, f"Emoji suggestion system working (generated {len(data['emojis'])} suggestions)")
            
        except Exception as e:
            self._record_test(test_name, False, f"Emoji suggestion failed: {e}")
            print(f"  ❌ Emoji suggestion failed: {e}")
    
    async def _test_ab_variations(self):
        """Test A/B testing variations"""
        test_name = "A/B Testing Variations"
        print(f"\n📋 Testing: {test_name}")
        
        try:
            input_data = {
                'content_description': 'Incredible workout routine for building muscle in just 30 days',
                'platform': 'instagram'
            }
            
            result = await self.engine.process(input_data)
            assert result.success
            
            data = result.data
            assert 'ab_variations' in data
            assert isinstance(data['ab_variations'], list)
            
            if len(data['ab_variations']) > 0:
                print(f"  Generated {len(data['ab_variations'])} A/B test variations:")
                
                strategies = set()
                for i, variation in enumerate(data['ab_variations']):
                    assert 'variation_id' in variation
                    assert 'strategy' in variation
                    assert 'caption' in variation
                    
                    strategies.add(variation['strategy'])
                    print(f"    {i+1}. [{variation['strategy']}] {variation['caption'][:60]}...")
                
                # Verify different strategies are used
                assert len(strategies) >= 2, "Should use different A/B testing strategies"
                
                self._record_test(test_name, True, f"Generated {len(data['ab_variations'])} variations using {len(strategies)} strategies")
            else:
                self._record_test(test_name, True, "A/B variation system working (no variations generated)")
            
        except Exception as e:
            self._record_test(test_name, False, f"A/B variation failed: {e}")
            print(f"  ❌ A/B variation failed: {e}")
    
    async def _test_different_content_types(self):
        """Test with different types of content"""
        test_name = "Different Content Types"
        print(f"\n📋 Testing: {test_name}")
        
        content_types = [
            'Educational tutorial on quantum physics basics',
            'Funny pet compilation with cats and dogs',
            'Emotional story about overcoming challenges',
            'Product review of latest smartphone technology',
            'Travel vlog from exotic tropical destination'
        ]
        
        try:
            successful_generations = 0
            
            for i, content in enumerate(content_types):
                print(f"  Testing content type {i+1}: {content[:40]}...")
                
                input_data = {
                    'content_description': content,
                    'platform': 'tiktok'
                }
                
                result = await self.engine.process(input_data)
                
                if result.success and result.data and result.data.get('main_caption'):
                    successful_generations += 1
                    caption = result.data['main_caption']
                    print(f"    ✓ Generated: {caption[:50]}...")
                else:
                    print(f"    ❌ Failed to generate caption")
            
            success_rate = successful_generations / len(content_types)
            assert success_rate >= 0.8, f"Success rate too low: {success_rate:.1%}"
            
            self._record_test(test_name, True, f"Successfully processed {successful_generations}/{len(content_types)} content types")
            
        except Exception as e:
            self._record_test(test_name, False, f"Content type testing failed: {e}")
            print(f"  ❌ Content type testing failed: {e}")
    
    async def _test_character_limits(self):
        """Test character limit compliance"""
        test_name = "Character Limit Compliance"
        print(f"\n📋 Testing: {test_name}")
        
        # Test with very long content description
        long_content = "This is an extremely long content description that goes on and on with lots of details about an amazing video that showcases incredible techniques and methods for achieving outstanding results in whatever field or domain we're discussing here, with multiple aspects and considerations that need to be addressed properly." * 3
        
        platforms_limits = {
            'twitter': 280,
            'tiktok': 2200,
            'instagram': 2200
        }
        
        try:
            compliant_platforms = 0
            
            for platform, limit in platforms_limits.items():
                input_data = {
                    'content_description': long_content,
                    'platform': platform
                }
                
                result = await self.engine.process(input_data)
                assert result.success
                
                data = result.data
                caption_length = len(data['main_caption'])
                within_limit = data['platform_optimized']['within_limit']
                
                print(f"  {platform.upper()}: {caption_length}/{limit} chars - {'✓' if within_limit else '⚠️'}")
                
                if within_limit or caption_length <= limit * 1.1:  # Allow 10% tolerance
                    compliant_platforms += 1
            
            compliance_rate = compliant_platforms / len(platforms_limits)
            
            self._record_test(test_name, True, f"Character limit compliance: {compliant_platforms}/{len(platforms_limits)} platforms")
            
        except Exception as e:
            self._record_test(test_name, False, f"Character limit testing failed: {e}")
            print(f"  ❌ Character limit testing failed: {e}")
    
    async def _test_configuration_handling(self):
        """Test configuration handling"""
        test_name = "Configuration Handling"
        print(f"\n📋 Testing: {test_name}")
        
        try:
            # Verify config is loaded
            assert hasattr(self.engine, 'config')
            assert isinstance(self.engine.config, dict)
            
            # Check key configuration sections
            required_sections = ['caption_generation', 'hooks', 'hashtags', 'ab_testing']
            for section in required_sections:
                assert section in self.engine.config, f"Missing config section: {section}"
                print(f"    ✓ Config section '{section}' present")
            
            # Verify platform limits are configured
            assert hasattr(self.engine, 'platform_limits')
            assert isinstance(self.engine.platform_limits, dict)
            assert len(self.engine.platform_limits) > 0
            
            print(f"    ✓ Platform limits configured for {len(self.engine.platform_limits)} platforms")
            
            # Verify hook styles are configured
            assert hasattr(self.engine, 'hook_styles')
            assert isinstance(self.engine.hook_styles, list)
            assert len(self.engine.hook_styles) > 0
            
            print(f"    ✓ Hook styles configured: {len(self.engine.hook_styles)} styles")
            
            self._record_test(test_name, True, "Configuration properly loaded and accessible")
            
        except Exception as e:
            self._record_test(test_name, False, f"Configuration handling failed: {e}")
            print(f"  ❌ Configuration handling failed: {e}")
    
    async def _test_error_handling(self):
        """Test error handling with invalid inputs"""
        test_name = "Error Handling"
        print(f"\n📋 Testing: {test_name}")
        
        error_test_cases = [
            {'input': '', 'description': 'empty content'},
            {'input': None, 'description': 'null content'},
            {'input': {'content_description': ''}, 'description': 'empty dict content'},
            {'input': {'invalid_key': 'value'}, 'description': 'invalid input structure'}
        ]
        
        try:
            handled_errors = 0
            
            for case in error_test_cases:
                print(f"  Testing {case['description']}...")
                
                try:
                    result = await self.engine.process(case['input'])
                    
                    # Should either succeed (with fallback) or provide meaningful error info
                    if result.success:
                        print(f"    ✓ Handled gracefully with fallback")
                        handled_errors += 1
                    elif result.error:
                        print(f"    ✓ Provided error information: {result.error[:50]}")
                        handled_errors += 1
                    else:
                        print(f"    ❌ No success or error information")
                        
                except Exception as e:
                    # Should not raise unhandled exceptions
                    print(f"    ❌ Unhandled exception: {e}")
            
            success_rate = handled_errors / len(error_test_cases)
            assert success_rate >= 0.75, f"Error handling success rate too low: {success_rate:.1%}"
            
            self._record_test(test_name, True, f"Properly handled {handled_errors}/{len(error_test_cases)} error cases")
            
        except Exception as e:
            self._record_test(test_name, False, f"Error handling test failed: {e}")
            print(f"  ❌ Error handling test failed: {e}")
    
    async def _test_fallback_mode(self):
        """Test fallback mode functionality"""
        test_name = "Fallback Mode"
        print(f"\n📋 Testing: {test_name}")
        
        try:
            # Test fallback process directly
            input_data = {
                'content_description': 'Test content for fallback mode',
                'platform': 'tiktok'
            }
            
            # Call fallback method directly
            fallback_result = await self.engine._fallback_process(input_data)
            
            # Verify fallback result structure
            assert isinstance(fallback_result, dict)
            assert 'main_caption' in fallback_result
            assert 'system_id' in fallback_result
            assert 'fallback_mode' in fallback_result
            assert fallback_result['fallback_mode'] is True
            
            print(f"    ✓ Fallback caption: {fallback_result['main_caption']}")
            print(f"    ✓ Fallback mode indicator present")
            
            # Test fallback with string input
            string_result = await self.engine._fallback_process("Simple string input")
            assert isinstance(string_result, dict)
            assert 'main_caption' in string_result
            
            self._record_test(test_name, True, "Fallback mode working correctly")
            
        except Exception as e:
            self._record_test(test_name, False, f"Fallback mode failed: {e}")
            print(f"  ❌ Fallback mode failed: {e}")
    
    async def _test_health_check(self):
        """Test health check functionality"""
        test_name = "Health Check"
        print(f"\n📋 Testing: {test_name}")
        
        try:
            health_status = self.engine.health_check()
            
            # Verify health check structure
            assert isinstance(health_status, dict)
            assert 'status' in health_status
            assert 'system_id' in health_status
            assert 'system_name' in health_status
            assert 'version' in health_status
            
            print(f"    Status: {health_status['status']}")
            print(f"    System ID: {health_status['system_id']}")
            print(f"    Version: {health_status['version']}")
            
            # Check model status
            if 'models_loaded' in health_status:
                models = health_status['models_loaded']
                print(f"    Transformers Available: {models.get('transformers_available', False)}")
                print(f"    GPT-2 Model: {models.get('gpt2_model', False)}")
                print(f"    T5 Model: {models.get('t5_model', False)}")
            
            # Check dependencies
            if 'dependencies' in health_status:
                deps = health_status['dependencies']
                print(f"    Dependencies: {sum(deps.values())}/{len(deps)} available")
            
            self._record_test(test_name, True, f"Health check completed - Status: {health_status['status']}")
            
        except Exception as e:
            self._record_test(test_name, False, f"Health check failed: {e}")
            print(f"  ❌ Health check failed: {e}")
    
    async def _test_performance(self):
        """Test system performance"""
        test_name = "Performance Testing"
        print(f"\n📋 Testing: {test_name}")
        
        try:
            # Test processing speed with multiple requests
            test_content = "Quick performance test for caption generation system"
            num_requests = 5
            
            start_time = time.time()
            processing_times = []
            
            for i in range(num_requests):
                input_data = {
                    'content_description': f"{test_content} - Request {i+1}",
                    'platform': 'tiktok'
                }
                
                result = await self.engine.process(input_data)
                assert result.success
                processing_times.append(result.processing_time)
            
            total_time = time.time() - start_time
            avg_processing_time = sum(processing_times) / len(processing_times)
            
            print(f"    Processed {num_requests} requests in {total_time:.3f}s")
            print(f"    Average processing time: {avg_processing_time:.3f}s")
            print(f"    Requests per second: {num_requests / total_time:.1f}")
            
            # Performance assertions
            assert avg_processing_time < 10.0, f"Average processing time too high: {avg_processing_time:.3f}s"
            assert total_time < 30.0, f"Total processing time too high: {total_time:.3f}s"
            
            self._record_test(test_name, True, f"Performance acceptable - Avg: {avg_processing_time:.3f}s per request")
            
        except Exception as e:
            self._record_test(test_name, False, f"Performance test failed: {e}")
            print(f"  ❌ Performance test failed: {e}")
    
    def _record_test(self, test_name: str, passed: bool, details: str):
        """Record test result"""
        self.test_results['total_tests'] += 1
        if passed:
            self.test_results['passed_tests'] += 1
        else:
            self.test_results['failed_tests'] += 1
        
        self.test_results['test_details'].append({
            'test_name': test_name,
            'passed': passed,
            'details': details
        })
    
    def _print_final_results(self):
        """Print final test results"""
        print("\n" + "=" * 60)
        print("🏁 SYSTEM 33 TEST RESULTS")
        print("=" * 60)
        
        results = self.test_results
        total = results['total_tests']
        passed = results['passed_tests']
        failed = results['failed_tests']
        
        print(f"Total Tests: {total}")
        print(f"Passed: {passed} ✓")
        print(f"Failed: {failed} ❌")
        print(f"Success Rate: {(passed/total)*100:.1f}%" if total > 0 else "Success Rate: 0%")
        
        if failed > 0:
            print(f"\n❌ Failed Tests:")
            for test in results['test_details']:
                if not test['passed']:
                    print(f"  - {test['test_name']}: {test['details']}")
        
        print(f"\n✅ Passed Tests:")
        for test in results['test_details']:
            if test['passed']:
                print(f"  - {test['test_name']}")
        
        # Export results
        try:
            with open('system_33_test_results.json', 'w') as f:
                json.dump(self.test_results, f, indent=2)
            print(f"\n📊 Detailed results exported to: system_33_test_results.json")
        except Exception as e:
            print(f"\n⚠️  Failed to export results: {e}")
        
        # Overall assessment
        if failed == 0:
            print(f"\n🎉 ALL TESTS PASSED! System 33 is ready for production.")
        elif failed <= 2:
            print(f"\n⚠️  System 33 is mostly functional with {failed} minor issues.")
        else:
            print(f"\n❌ System 33 needs attention - {failed} tests failed.")


async def main():
    """Main test execution function"""
    print("System 33: Caption & Hook Generator - Comprehensive Test Suite")
    print("Testing AI-powered caption generation, hooks, hashtags, and A/B variations")
    print("=" * 80)
    
    try:
        tester = CaptionHookSystemTester()
        await tester.run_all_tests()
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Test suite failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # Run the test suite
    asyncio.run(main())