#!/usr/bin/env python3
"""
AI-Powered Edge Functions Runner for Auriel AI
Full implementation with pattern detection, moderation, and viral scoring
"""

import os
import sys
import json
import asyncio
import logging
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
import psycopg2
from psycopg2.extras import RealDictCursor
import redis

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import AI processors
from ai_processors import pattern_detector, content_moderator, viral_scorer, clip_generator

app = Flask(__name__)
CORS(app)

# Database connection
DATABASE_URL = os.getenv('DATABASE_URL', 'postgres://postgres:os.getenv('APP_SECRET')@auriel-postgres:5432/auriel_ai_db')
REDIS_URL = os.getenv('REDIS_URL', 'redis://auriel-redis:6379')

# Initialize Redis
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

def get_db_connection():
    """Get database connection"""
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)

@app.route('/functions/v1/health', methods=['GET'])
def health():
    """Health check endpoint"""
    try:
        # Check database connection
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        
        # Check Redis connection
        redis_client.ping()
        
        return jsonify({
            'status': 'healthy',
            'service': 'edge-functions-ai',
            'version': '1.0.0',
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 500

@app.route('/functions/v1/process-video', methods=['POST'])
def process_video():
    """Process video through complete AI pipeline"""
    try:
        data = request.get_json()
        video_id = data.get('video_id')
        video_metadata = data.get('metadata', {})
        
        if not video_id:
            return jsonify({'status': 'error', 'message': 'video_id required'}), 400
        
        logger.info(f"Processing video: {video_id}")
        
        # Update processing status
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE videos 
                    SET status = 'processing', 
                        processing_started_at = NOW() 
                    WHERE id = %s
                """, (video_id,))
                conn.commit()
        
        # Run AI analysis pipeline
        results = {}
        
        # 1. Pattern Detection
        pattern_analysis = pattern_detector.analyze(video_metadata)
        results['pattern_analysis'] = pattern_analysis
        
        # 2. Content Moderation
        moderation_result = content_moderator.analyze(video_metadata)
        results['moderation'] = moderation_result
        
        # 3. Viral Scoring
        viral_prediction = viral_scorer.predict(video_metadata, pattern_analysis)
        results['viral_prediction'] = viral_prediction
        
        # 4. Clip Generation
        suggested_clips = clip_generator.suggest_clips(video_metadata, pattern_analysis)
        results['suggested_clips'] = suggested_clips
        
        # Store results in database
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # Insert analysis results
                cur.execute("""
                    INSERT INTO analysis_results 
                    (video_id, analysis_type, results, confidence_score, created_at)
                    VALUES (%s, %s, %s, %s, NOW())
                """, (
                    video_id,
                    'complete_analysis',
                    json.dumps(results),
                    viral_prediction['viral_score']
                ))
                
                # Update video status
                cur.execute("""
                    UPDATE videos 
                    SET status = %s,
                        processing_completed_at = NOW(),
                        metadata = metadata || %s
                    WHERE id = %s
                """, (
                    'blocked' if moderation_result['action_required'] == 'block' else 'completed',
                    json.dumps({
                        'viral_score': viral_prediction['viral_score'],
                        'safety_status': 'safe' if moderation_result['safe'] else 'flagged'
                    }),
                    video_id
                ))
                
                # Create clips if safe
                if moderation_result['safe'] and suggested_clips:
                    for clip in suggested_clips:
                        cur.execute("""
                            INSERT INTO clips 
                            (video_id, start_time, end_time, clip_type, metadata, created_at)
                            VALUES (%s, %s, %s, %s, %s, NOW())
                        """, (
                            video_id,
                            clip['start_time'],
                            clip['end_time'],
                            clip['type'],
                            json.dumps(clip)
                        ))
                
                conn.commit()
        
        # Cache results
        cache_key = f"analysis:{video_id}"
        redis_client.setex(cache_key, 3600, json.dumps(results))
        
        # Queue for further processing if viral
        if viral_prediction['viral_probability'] in ['high', 'very_high']:
            redis_client.lpush('viral_videos_queue', video_id)
        
        logger.info(f"Completed processing video: {video_id}")
        
        return jsonify({
            'status': 'success',
            'video_id': video_id,
            'results': results,
            'processing_time': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error processing video {video_id}: {e}")
        
        # Update video status to error
        try:
            with get_db_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        UPDATE videos 
                        SET status = 'error',
                            error_message = %s
                        WHERE id = %s
                    """, (str(e), video_id))
                    conn.commit()
        except:
            pass
        
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/functions/v1/analyze-pattern', methods=['POST'])
def analyze_pattern():
    """Analyze video for viral patterns"""
    try:
        data = request.get_json()
        video_id = data.get('video_id')
        metadata = data.get('metadata', {})
        
        # Check cache first
        cache_key = f"pattern:{video_id}"
        cached = redis_client.get(cache_key)
        if cached:
            return jsonify({
                'status': 'success',
                'source': 'cache',
                'analysis': json.loads(cached)
            })
        
        # Run pattern analysis
        analysis = pattern_detector.analyze(metadata)
        
        # Cache results
        redis_client.setex(cache_key, 1800, json.dumps(analysis))
        
        return jsonify({
            'status': 'success',
            'source': 'computed',
            'analysis': analysis
        })
        
    except Exception as e:
        logger.error(f"Pattern analysis error: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/functions/v1/moderate-content', methods=['POST'])
def moderate_content():
    """Content moderation endpoint"""
    try:
        data = request.get_json()
        video_id = data.get('video_id')
        metadata = data.get('metadata', {})
        
        # Run moderation
        moderation = content_moderator.analyze(metadata)
        
        # Store if violations found
        if not moderation['safe']:
            with get_db_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO content_moderation_logs
                        (video_id, violations, action_taken, created_at)
                        VALUES (%s, %s, %s, NOW())
                    """, (
                        video_id,
                        json.dumps(moderation['violations']),
                        moderation['action_required']
                    ))
                    conn.commit()
        
        return jsonify({
            'status': 'success',
            'moderation': moderation
        })
        
    except Exception as e:
        logger.error(f"Moderation error: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/functions/v1/predict-viral', methods=['POST'])
def predict_viral():
    """Viral prediction endpoint"""
    try:
        data = request.get_json()
        video_id = data.get('video_id')
        metadata = data.get('metadata', {})
        pattern_analysis = data.get('pattern_analysis', {})
        
        # Get pattern analysis if not provided
        if not pattern_analysis:
            pattern_analysis = pattern_detector.analyze(metadata)
        
        # Run viral prediction
        prediction = viral_scorer.predict(metadata, pattern_analysis)
        
        # Store high-potential videos
        if prediction['viral_probability'] in ['high', 'very_high']:
            with get_db_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO viral_predictions
                        (video_id, viral_score, predictions, created_at)
                        VALUES (%s, %s, %s, NOW())
                        ON CONFLICT (video_id) 
                        DO UPDATE SET 
                            viral_score = EXCLUDED.viral_score,
                            predictions = EXCLUDED.predictions,
                            updated_at = NOW()
                    """, (
                        video_id,
                        prediction['viral_score'],
                        json.dumps(prediction)
                    ))
                    conn.commit()
        
        return jsonify({
            'status': 'success',
            'prediction': prediction
        })
        
    except Exception as e:
        logger.error(f"Viral prediction error: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/functions/v1/generate-clips', methods=['POST'])
def generate_clips():
    """Generate clip suggestions for a video"""
    try:
        data = request.get_json()
        video_id = data.get('video_id')
        metadata = data.get('metadata', {})
        pattern_analysis = data.get('pattern_analysis', {})
        
        # Get pattern analysis if not provided
        if not pattern_analysis:
            pattern_analysis = pattern_detector.analyze(metadata)
        
        # Generate clip suggestions
        clips = clip_generator.suggest_clips(metadata, pattern_analysis)
        
        # Store suggestions
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                for clip in clips:
                    cur.execute("""
                        INSERT INTO clip_suggestions
                        (video_id, clip_type, start_time, end_time, metadata, created_at)
                        VALUES (%s, %s, %s, %s, %s, NOW())
                    """, (
                        video_id,
                        clip['type'],
                        clip['start_time'],
                        clip['end_time'],
                        json.dumps(clip)
                    ))
                conn.commit()
        
        return jsonify({
            'status': 'success',
            'clips': clips,
            'count': len(clips)
        })
        
    except Exception as e:
        logger.error(f"Clip generation error: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/functions/v1/batch-process', methods=['POST'])
def batch_process():
    """Process multiple videos in batch"""
    try:
        data = request.get_json()
        video_ids = data.get('video_ids', [])
        
        if not video_ids:
            return jsonify({'status': 'error', 'message': 'video_ids required'}), 400
        
        # Queue videos for processing
        for video_id in video_ids:
            redis_client.lpush('video_processing_queue', json.dumps({
                'video_id': video_id,
                'queued_at': datetime.utcnow().isoformat()
            }))
        
        return jsonify({
            'status': 'success',
            'queued': len(video_ids),
            'message': f'Queued {len(video_ids)} videos for processing'
        })
        
    except Exception as e:
        logger.error(f"Batch processing error: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

if __name__ == '__main__':
    port = int(os.getenv('PORT', 54322))
    logger.info(f"Starting AI-Powered Edge Functions on port {port}")
    app.run(host='0.0.0.0', port=port, debug=False)