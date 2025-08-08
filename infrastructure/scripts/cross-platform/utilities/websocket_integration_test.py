#!/usr/bin/env python3
"""
WebSocket Integration Test
========================

Test WebSocket connections for real-time communication in Auriel AI system.
"""

import asyncio
import json
import websockets
from datetime import datetime

async def test_websocket_connection():
    """Test WebSocket connection and real-time communication"""
    print("Testing WebSocket Integration...")
    
    results = {
        'timestamp': datetime.now().isoformat(),
        'tests': {},
        'overall_status': 'unknown'
    }
    
    # Test endpoints
    endpoints = {
        'upload_progress': 'ws://localhost:3004/upload-progress',
        'realtime_updates': 'ws://localhost:3004/realtime-updates',
        'general_test': 'ws://localhost:3004/test'
    }
    
    for endpoint_name, url in endpoints.items():
        print(f"  Testing {endpoint_name}...")
        
        try:
            async with websockets.connect(url) as websocket:
                # Test basic connection
                test_message = {
                    'type': 'test',
                    'endpoint': endpoint_name,
                    'timestamp': datetime.now().isoformat(),
                    'test_id': f'test_{endpoint_name}'
                }
                
                await websocket.send(json.dumps(test_message))
                
                # Wait for response
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    response_data = json.loads(response)
                    
                    results['tests'][endpoint_name] = {
                        'status': 'connected',
                        'response_received': True,
                        'response_data': response_data,
                        'url': url
                    }
                    print(f"    [+] {endpoint_name}: Connected and responsive")
                    
                    # Test ping/pong
                    ping_message = {'type': 'ping', 'timestamp': datetime.now().isoformat()}
                    await websocket.send(json.dumps(ping_message))
                    
                    pong_response = await asyncio.wait_for(websocket.recv(), timeout=3.0)
                    pong_data = json.loads(pong_response)
                    
                    if pong_data.get('type') == 'pong':
                        results['tests'][endpoint_name]['ping_pong'] = True
                        print(f"    [+] {endpoint_name}: Ping/Pong working")
                    
                except asyncio.TimeoutError:
                    results['tests'][endpoint_name] = {
                        'status': 'connected',
                        'response_received': False,
                        'url': url,
                        'note': 'Connected but no response within timeout'
                    }
                    print(f"    [!] {endpoint_name}: Connected but no response")
                    
        except websockets.exceptions.InvalidURI:
            results['tests'][endpoint_name] = {
                'status': 'invalid_uri',
                'url': url,
                'error': 'Invalid WebSocket URI'
            }
            print(f"    [-] {endpoint_name}: Invalid URI")
            
        except websockets.exceptions.ConnectionClosed:
            results['tests'][endpoint_name] = {
                'status': 'connection_closed',
                'url': url,
                'error': 'Connection closed immediately'
            }
            print(f"    [-] {endpoint_name}: Connection closed")
            
        except Exception as e:
            results['tests'][endpoint_name] = {
                'status': 'error',
                'url': url,
                'error': str(e)
            }
            print(f"    [-] {endpoint_name}: Error - {str(e)}")
    
    # Calculate overall status
    total_tests = len(results['tests'])
    successful_tests = sum(1 for test in results['tests'].values() 
                          if test.get('status') == 'connected')
    
    success_rate = (successful_tests / total_tests * 100) if total_tests > 0 else 0
    
    if success_rate >= 90:
        overall_status = 'EXCELLENT'
    elif success_rate >= 75:
        overall_status = 'GOOD'
    elif success_rate >= 50:
        overall_status = 'FAIR'
    else:
        overall_status = 'POOR'
    
    results['overall_status'] = {
        'status': overall_status,
        'success_rate': success_rate,
        'successful_tests': successful_tests,
        'total_tests': total_tests
    }
    
    # Print summary
    print(f"\nWebSocket Integration Summary:")
    print(f"Overall Status: {overall_status} ({success_rate:.1f}%)")
    print(f"Successful Tests: {successful_tests}/{total_tests}")
    
    for endpoint, result in results['tests'].items():
        status_icon = "[+]" if result.get('status') == 'connected' else "[-]"
        print(f"  {status_icon} {endpoint}: {result.get('status', 'unknown')}")
    
    # Save results
    with open('websocket_integration_results.json', 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\nDetailed results saved to: websocket_integration_results.json")
    
    return results

async def test_real_time_communication():
    """Test real-time communication patterns"""
    print("\nTesting Real-time Communication Patterns...")
    
    try:
        async with websockets.connect('ws://localhost:3004/test') as websocket:
            # Test upload progress simulation
            print("  Testing upload progress updates...")
            for progress in [25, 50, 75, 100]:
                message = {
                    'type': 'upload_progress',
                    'progress': progress,
                    'filename': 'test_video.mp4',
                    'timestamp': datetime.now().isoformat()
                }
                await websocket.send(json.dumps(message))
                
                response = await asyncio.wait_for(websocket.recv(), timeout=3.0)
                response_data = json.loads(response)
                print(f"    Progress {progress}%: {response_data.get('type', 'unknown')}")
            
            # Test video processing updates
            print("  Testing video processing updates...")
            processing_stages = ['uploading', 'analyzing', 'generating_clips', 'completed']
            for stage in processing_stages:
                message = {
                    'type': 'video_processing',
                    'stage': stage,
                    'timestamp': datetime.now().isoformat()
                }
                await websocket.send(json.dumps(message))
                
                response = await asyncio.wait_for(websocket.recv(), timeout=3.0)
                response_data = json.loads(response)
                print(f"    Stage {stage}: {response_data.get('type', 'unknown')}")
            
            print("  [+] Real-time communication patterns working")
            return True
            
    except Exception as e:
        print(f"  [-] Real-time communication test failed: {e}")
        return False

async def main():
    """Run all WebSocket integration tests"""
    print("=" * 60)
    print("WEBSOCKET INTEGRATION TESTS")
    print("=" * 60)
    
    # Test basic WebSocket connections
    websocket_results = await test_websocket_connection()
    
    # Test real-time communication patterns
    realtime_success = await test_real_time_communication()
    
    # Overall assessment
    print("\n" + "=" * 60)
    print("WEBSOCKET INTEGRATION ASSESSMENT")
    print("=" * 60)
    
    overall_status = websocket_results['overall_status']['status']
    success_rate = websocket_results['overall_status']['success_rate']
    
    print(f"WebSocket Status: {overall_status} ({success_rate:.1f}%)")
    print(f"Real-time Communication: {'WORKING' if realtime_success else 'FAILED'}")
    
    if success_rate >= 75 and realtime_success:
        print("INTEGRATION STATUS: READY FOR PRODUCTION")
        return True
    elif success_rate >= 50:
        print("INTEGRATION STATUS: FUNCTIONAL WITH ISSUES")
        return False
    else:
        print("INTEGRATION STATUS: CRITICAL ISSUES")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)