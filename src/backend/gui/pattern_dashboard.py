"""
Pattern Dashboard GUI
====================

Cross-platform web-based dashboard for pattern database visualization,
analytics, and management.
"""

from flask import Blueprint, render_template, jsonify, request, send_file
import json
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import plotly.graph_objs as go
import plotly.utils
from pathlib import Path
import io
import base64

from ..agents.ai_ml.patterns.enhanced_pattern_database import EnhancedPatternDatabase
from ..agents.ai_ml.patterns.pattern_performance_mapper import PatternPerformanceMapper
from ..agents.ai_ml.patterns.pattern_types import PatternCategory, PatternTypeRegistry
import logging

logger = logging.getLogger(__name__)

# Create Flask blueprint
pattern_dashboard = Blueprint('pattern_dashboard', __name__)

# Initialize pattern components
pattern_db = None
performance_mapper = None


def init_pattern_dashboard(db_path: Optional[Path] = None):
    """Initialize pattern dashboard components."""
    global pattern_db, performance_mapper
    
    pattern_db = EnhancedPatternDatabase(db_path)
    performance_mapper = PatternPerformanceMapper()
    
    logger.info("Pattern dashboard initialized")


@pattern_dashboard.route('/api/patterns/overview')
def get_pattern_overview():
    """Get pattern database overview statistics."""
    try:
        stats = pattern_db.get_statistics()
        
        # Add performance insights
        if performance_mapper.performance_history:
            total_uses = sum(len(history) for history in performance_mapper.performance_history.values())
            stats['total_pattern_uses'] = total_uses
        
        return jsonify({
            'success': True,
            'data': stats
        })
    except Exception as e:
        logger.error(f"Error getting pattern overview: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@pattern_dashboard.route('/api/patterns/search', methods=['POST'])
def search_patterns():
    """Search patterns with filters."""
    try:
        data = request.json
        category = data.get('category')
        filters = data.get('filters', {})
        limit = data.get('limit', 20)
        
        # Convert category string to enum
        if category:
            category = PatternCategory(category)
        
        # For demo, return mock data if no patterns exist
        if pattern_db.indices[category].ntotal == 0:
            return jsonify({
                'success': True,
                'data': {
                    'patterns': _get_demo_patterns(category, limit),
                    'total': limit
                }
            })
        
        # Create query embedding (simplified for demo)
        query_embedding = np.random.randn(pattern_db.dimensions[category])
        
        # Search patterns
        results = pattern_db.search_patterns(
            query_embedding=query_embedding,
            category=category,
            k=limit,
            filters=filters
        )
        
        return jsonify({
            'success': True,
            'data': {
                'patterns': results,
                'total': len(results)
            }
        })
    except Exception as e:
        logger.error(f"Error searching patterns: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@pattern_dashboard.route('/api/patterns/trending')
def get_trending_patterns():
    """Get trending patterns."""
    try:
        platform = request.args.get('platform')
        category = request.args.get('category')
        days = int(request.args.get('days', 7))
        
        # Convert category string to enum if provided
        if category:
            category = PatternCategory(category)
        
        trending = pattern_db.get_trending_patterns_by_category(
            category=category,
            platform=platform,
            time_window=days
        )
        
        # Add demo data if empty
        if not trending:
            trending = _get_demo_trending_patterns()
        
        return jsonify({
            'success': True,
            'data': trending
        })
    except Exception as e:
        logger.error(f"Error getting trending patterns: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@pattern_dashboard.route('/api/patterns/<pattern_id>')
def get_pattern_details(pattern_id: str):
    """Get detailed pattern information."""
    try:
        # Get pattern from database
        pattern = pattern_db.get_pattern(pattern_id)
        
        if not pattern:
            # Return demo pattern for testing
            pattern = _get_demo_pattern_details(pattern_id)
        
        # Add performance data if available
        if pattern_id in performance_mapper.performance_history:
            cross_platform = performance_mapper.analyze_cross_platform_performance(pattern_id)
            pattern['performance_analysis'] = cross_platform
        
        # Add correlated patterns
        correlations = performance_mapper.find_correlated_patterns(pattern_id)
        pattern['correlated_patterns'] = correlations[:5]  # Top 5
        
        return jsonify({
            'success': True,
            'data': pattern
        })
    except Exception as e:
        logger.error(f"Error getting pattern details: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@pattern_dashboard.route('/api/patterns/performance/<pattern_id>')
def get_pattern_performance(pattern_id: str):
    """Get pattern performance analytics."""
    try:
        # Analyze cross-platform performance
        analysis = performance_mapper.analyze_cross_platform_performance(pattern_id)
        
        # Add visualizations
        analysis['charts'] = {
            'performance_timeline': _create_performance_timeline(pattern_id),
            'platform_comparison': _create_platform_comparison(analysis),
            'metric_distribution': _create_metric_distribution(pattern_id)
        }
        
        return jsonify({
            'success': True,
            'data': analysis
        })
    except Exception as e:
        logger.error(f"Error getting pattern performance: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@pattern_dashboard.route('/api/patterns/categories')
def get_pattern_categories():
    """Get all pattern categories and types."""
    try:
        categories = {}
        
        for category in PatternCategory:
            categories[category.value] = {
                'name': category.value.replace('_', ' ').title(),
                'types': PatternTypeRegistry.get_all_types().get(category, []),
                'dimension': PatternTypeRegistry.get_pattern_dimensions().get(category, 128)
            }
        
        return jsonify({
            'success': True,
            'data': categories
        })
    except Exception as e:
        logger.error(f"Error getting pattern categories: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@pattern_dashboard.route('/api/patterns/failure-analysis')
def get_failure_analysis():
    """Get pattern failure analysis."""
    try:
        analysis = performance_mapper.analyze_failure_patterns()
        
        return jsonify({
            'success': True,
            'data': analysis
        })
    except Exception as e:
        logger.error(f"Error getting failure analysis: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@pattern_dashboard.route('/api/patterns/export', methods=['POST'])
def export_patterns():
    """Export patterns to file."""
    try:
        data = request.json
        category = data.get('category')
        min_score = data.get('min_success_score', 0.0)
        format_type = data.get('format', 'json')
        
        # Create export file
        output_path = Path(f"/tmp/patterns_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{format_type}")
        
        # Export patterns
        count = pattern_db.export_patterns(
            output_path=output_path,
            pattern_type=category,
            min_success_score=min_score
        )
        
        # Return file
        return send_file(
            output_path,
            as_attachment=True,
            download_name=f"patterns_export.{format_type}"
        )
    except Exception as e:
        logger.error(f"Error exporting patterns: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# Visualization helper functions
def _create_performance_timeline(pattern_id: str) -> str:
    """Create performance timeline chart."""
    history = performance_mapper.performance_history.get(pattern_id, [])
    
    if not history:
        # Demo data
        dates = [datetime.now() - timedelta(days=i) for i in range(30, 0, -1)]
        engagement = [0.1 + 0.05 * np.sin(i/5) + np.random.normal(0, 0.02) for i in range(30)]
        virality = [0.05 + 0.03 * np.sin(i/7) + np.random.normal(0, 0.01) for i in range(30)]
    else:
        dates = [datetime.fromisoformat(h['timestamp']) for h in history]
        engagement = [h['metrics'].get('engagement', 0) for h in history]
        virality = [h['metrics'].get('virality', 0) for h in history]
    
    # Create plotly figure
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=dates,
        y=engagement,
        mode='lines+markers',
        name='Engagement',
        line=dict(color='#FF6B6B', width=2)
    ))
    
    fig.add_trace(go.Scatter(
        x=dates,
        y=virality,
        mode='lines+markers',
        name='Virality',
        line=dict(color='#4ECDC4', width=2)
    ))
    
    fig.update_layout(
        title='Pattern Performance Over Time',
        xaxis_title='Date',
        yaxis_title='Score',
        height=400,
        template='plotly_dark'
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)


def _create_platform_comparison(analysis: Dict[str, Any]) -> str:
    """Create platform comparison chart."""
    platform_data = analysis.get('platform_analysis', {})
    
    if not platform_data:
        # Demo data
        platforms = ['TikTok', 'YouTube', 'Instagram']
        success_rates = [0.75, 0.60, 0.65]
        avg_engagement = [0.15, 0.10, 0.12]
    else:
        platforms = list(platform_data.keys())
        success_rates = [data['success_rate'] for data in platform_data.values()]
        avg_engagement = [data['avg_metrics'].get('engagement', 0) for data in platform_data.values()]
    
    # Create grouped bar chart
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        name='Success Rate',
        x=platforms,
        y=success_rates,
        marker_color='#FF6B6B'
    ))
    
    fig.add_trace(go.Bar(
        name='Avg Engagement',
        x=platforms,
        y=avg_engagement,
        marker_color='#4ECDC4'
    ))
    
    fig.update_layout(
        title='Platform Performance Comparison',
        xaxis_title='Platform',
        yaxis_title='Score',
        barmode='group',
        height=400,
        template='plotly_dark'
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)


def _create_metric_distribution(pattern_id: str) -> str:
    """Create metric distribution chart."""
    history = performance_mapper.performance_history.get(pattern_id, [])
    
    if not history:
        # Demo data
        engagement_vals = np.random.beta(2, 5, 100)
        virality_vals = np.random.beta(1.5, 8, 100)
    else:
        engagement_vals = [h['metrics'].get('engagement', 0) for h in history]
        virality_vals = [h['metrics'].get('virality', 0) for h in history]
    
    # Create box plot
    fig = go.Figure()
    
    fig.add_trace(go.Box(
        y=engagement_vals,
        name='Engagement',
        boxpoints='all',
        jitter=0.3,
        pointpos=-1.8,
        marker_color='#FF6B6B'
    ))
    
    fig.add_trace(go.Box(
        y=virality_vals,
        name='Virality',
        boxpoints='all',
        jitter=0.3,
        pointpos=-1.8,
        marker_color='#4ECDC4'
    ))
    
    fig.update_layout(
        title='Metric Distribution',
        yaxis_title='Score',
        showlegend=False,
        height=400,
        template='plotly_dark'
    )
    
    return json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)


# Demo data generators
def _get_demo_patterns(category: PatternCategory, limit: int) -> List[Dict[str, Any]]:
    """Generate demo patterns for testing."""
    patterns = []
    
    subcategories = PatternTypeRegistry.get_all_types().get(category, [])
    
    for i in range(min(limit, len(subcategories) * 2)):
        patterns.append({
            'pattern_id': f'demo_{category.value}_{i}',
            'category': category.value,
            'subcategory': subcategories[i % len(subcategories)],
            'name': f'{category.value.title()} Pattern {i+1}',
            'success_score': np.random.uniform(0.5, 0.95),
            'engagement_score': np.random.uniform(0.4, 0.9),
            'viral_score': np.random.uniform(0.3, 0.85),
            'usage_count': np.random.randint(10, 1000),
            'platforms': ['tiktok', 'instagram', 'youtube'],
            'tags': ['trending', 'effective', category.value]
        })
    
    return patterns


def _get_demo_trending_patterns() -> Dict[str, List[Dict[str, Any]]]:
    """Generate demo trending patterns."""
    trending = {}
    
    for category in PatternCategory:
        patterns = []
        for i in range(3):
            patterns.append({
                'pattern_id': f'trend_{category.value}_{i}',
                'category': category.value,
                'name': f'Trending {category.value.title()} {i+1}',
                'trend_score': np.random.uniform(0.7, 0.95),
                'recent_usage': np.random.randint(50, 500),
                'avg_recent_performance': np.random.uniform(0.6, 0.9)
            })
        trending[category.value] = patterns
    
    return trending


def _get_demo_pattern_details(pattern_id: str) -> Dict[str, Any]:
    """Generate demo pattern details."""
    return {
        'pattern_id': pattern_id,
        'category': 'visual',
        'subcategory': 'color_scheme',
        'name': 'Vibrant Contrast',
        'description': 'High contrast color scheme with vibrant primary colors',
        'success_score': 0.82,
        'engagement_score': 0.78,
        'viral_score': 0.75,
        'usage_count': 245,
        'confidence_score': 0.88,
        'platforms': ['tiktok', 'instagram'],
        'content_types': ['fashion', 'lifestyle', 'product'],
        'tags': ['colorful', 'eye-catching', 'modern'],
        'created_at': (datetime.now() - timedelta(days=30)).isoformat(),
        'updated_at': datetime.now().isoformat(),
        'metadata': {
            'color_palette': ['#FF6B6B', '#4ECDC4', '#45B7D1'],
            'contrast_ratio': 7.5,
            'saturation_level': 'high'
        }
    }


# Pattern dashboard page route
@pattern_dashboard.route('/patterns')
def pattern_dashboard_page():
    """Render pattern dashboard page."""
    return render_template('pattern_dashboard.html')


# HTML template for pattern dashboard
PATTERN_DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Pattern Recognition Database - Auriel AI</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0a0a0a;
            color: #e0e0e0;
            line-height: 1.6;
        }
        
        .dashboard-container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }
        
        .dashboard-header {
            background: linear-gradient(135deg, #1a1a1a 0%, #2d2d2d 100%);
            border-radius: 12px;
            padding: 30px;
            margin-bottom: 30px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.5);
        }
        
        .dashboard-title {
            font-size: 2.5em;
            font-weight: 700;
            background: linear-gradient(45deg, #FF6B6B, #4ECDC4);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 10px;
        }
        
        .dashboard-subtitle {
            color: #888;
            font-size: 1.1em;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .stat-card {
            background: #1a1a1a;
            border-radius: 12px;
            padding: 25px;
            border: 1px solid #333;
            transition: all 0.3s ease;
        }
        
        .stat-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 25px rgba(0,0,0,0.3);
            border-color: #4ECDC4;
        }
        
        .stat-label {
            color: #888;
            font-size: 0.9em;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 10px;
        }
        
        .stat-value {
            font-size: 2.5em;
            font-weight: 700;
            color: #4ECDC4;
        }
        
        .filter-section {
            background: #1a1a1a;
            border-radius: 12px;
            padding: 25px;
            margin-bottom: 30px;
            border: 1px solid #333;
        }
        
        .filter-controls {
            display: flex;
            gap: 15px;
            flex-wrap: wrap;
            align-items: center;
        }
        
        .filter-group {
            display: flex;
            flex-direction: column;
            gap: 5px;
        }
        
        .filter-label {
            font-size: 0.9em;
            color: #888;
        }
        
        select, input {
            background: #0a0a0a;
            border: 1px solid #333;
            color: #e0e0e0;
            padding: 10px 15px;
            border-radius: 8px;
            font-size: 1em;
            min-width: 200px;
            transition: all 0.3s ease;
        }
        
        select:hover, input:hover {
            border-color: #4ECDC4;
        }
        
        select:focus, input:focus {
            outline: none;
            border-color: #4ECDC4;
            box-shadow: 0 0 0 2px rgba(78, 205, 196, 0.2);
        }
        
        .btn {
            background: linear-gradient(45deg, #FF6B6B, #4ECDC4);
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 8px;
            font-size: 1em;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
        }
        
        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 15px rgba(78, 205, 196, 0.4);
        }
        
        .pattern-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .pattern-card {
            background: #1a1a1a;
            border-radius: 12px;
            padding: 20px;
            border: 1px solid #333;
            transition: all 0.3s ease;
            cursor: pointer;
        }
        
        .pattern-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 25px rgba(0,0,0,0.3);
            border-color: #4ECDC4;
        }
        
        .pattern-header {
            display: flex;
            justify-content: space-between;
            align-items: start;
            margin-bottom: 15px;
        }
        
        .pattern-name {
            font-size: 1.2em;
            font-weight: 600;
            color: #4ECDC4;
        }
        
        .pattern-category {
            background: rgba(78, 205, 196, 0.2);
            color: #4ECDC4;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.8em;
        }
        
        .pattern-metrics {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 10px;
            margin-top: 15px;
        }
        
        .metric {
            text-align: center;
        }
        
        .metric-label {
            font-size: 0.8em;
            color: #888;
        }
        
        .metric-value {
            font-size: 1.5em;
            font-weight: 600;
            color: #e0e0e0;
        }
        
        .chart-container {
            background: #1a1a1a;
            border-radius: 12px;
            padding: 25px;
            margin-bottom: 30px;
            border: 1px solid #333;
        }
        
        .tabs {
            display: flex;
            gap: 20px;
            margin-bottom: 30px;
            border-bottom: 2px solid #333;
        }
        
        .tab {
            padding: 15px 30px;
            background: none;
            border: none;
            color: #888;
            font-size: 1.1em;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            position: relative;
        }
        
        .tab.active {
            color: #4ECDC4;
        }
        
        .tab.active::after {
            content: '';
            position: absolute;
            bottom: -2px;
            left: 0;
            right: 0;
            height: 2px;
            background: #4ECDC4;
        }
        
        .loading {
            text-align: center;
            padding: 50px;
            color: #888;
        }
        
        .error {
            background: rgba(255, 107, 107, 0.1);
            border: 1px solid #FF6B6B;
            color: #FF6B6B;
            padding: 15px;
            border-radius: 8px;
            margin: 20px 0;
        }
        
        /* Mobile responsiveness */
        @media (max-width: 768px) {
            .dashboard-container {
                padding: 10px;
            }
            
            .dashboard-title {
                font-size: 2em;
            }
            
            .filter-controls {
                flex-direction: column;
                align-items: stretch;
            }
            
            .pattern-grid {
                grid-template-columns: 1fr;
            }
            
            .tabs {
                overflow-x: auto;
                -webkit-overflow-scrolling: touch;
            }
            
            .tab {
                padding: 10px 20px;
                white-space: nowrap;
            }
        }
    </style>
</head>
<body>
    <div class="dashboard-container">
        <div class="dashboard-header">
            <h1 class="dashboard-title">Pattern Recognition Database</h1>
            <p class="dashboard-subtitle">Discover, analyze, and optimize content patterns across platforms</p>
        </div>
        
        <!-- Statistics Overview -->
        <div class="stats-grid" id="stats-grid">
            <div class="stat-card">
                <div class="stat-label">Total Patterns</div>
                <div class="stat-value">--</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Categories</div>
                <div class="stat-value">--</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Success Rate</div>
                <div class="stat-value">--%</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Total Uses</div>
                <div class="stat-value">--</div>
            </div>
        </div>
        
        <!-- Navigation Tabs -->
        <div class="tabs">
            <button class="tab active" data-tab="browse">Browse Patterns</button>
            <button class="tab" data-tab="trending">Trending</button>
            <button class="tab" data-tab="analytics">Analytics</button>
            <button class="tab" data-tab="failures">Failure Analysis</button>
        </div>
        
        <!-- Tab Content -->
        <div id="tab-content">
            <!-- Browse Tab -->
            <div id="browse-tab" class="tab-content">
                <div class="filter-section">
                    <div class="filter-controls">
                        <div class="filter-group">
                            <label class="filter-label">Category</label>
                            <select id="category-filter">
                                <option value="">All Categories</option>
                            </select>
                        </div>
                        <div class="filter-group">
                            <label class="filter-label">Platform</label>
                            <select id="platform-filter">
                                <option value="">All Platforms</option>
                                <option value="tiktok">TikTok</option>
                                <option value="youtube">YouTube</option>
                                <option value="instagram">Instagram</option>
                            </select>
                        </div>
                        <div class="filter-group">
                            <label class="filter-label">Min Success Score</label>
                            <input type="range" id="success-filter" min="0" max="100" value="0">
                            <span id="success-value">0%</span>
                        </div>
                        <button class="btn" onclick="searchPatterns()">Search</button>
                    </div>
                </div>
                
                <div id="pattern-grid" class="pattern-grid">
                    <div class="loading">Loading patterns...</div>
                </div>
            </div>
            
            <!-- Trending Tab -->
            <div id="trending-tab" class="tab-content" style="display: none;">
                <div class="filter-section">
                    <div class="filter-controls">
                        <div class="filter-group">
                            <label class="filter-label">Time Period</label>
                            <select id="trending-period">
                                <option value="7">Last 7 days</option>
                                <option value="14">Last 14 days</option>
                                <option value="30">Last 30 days</option>
                            </select>
                        </div>
                        <button class="btn" onclick="loadTrending()">Update</button>
                    </div>
                </div>
                
                <div id="trending-content">
                    <div class="loading">Loading trending patterns...</div>
                </div>
            </div>
            
            <!-- Analytics Tab -->
            <div id="analytics-tab" class="tab-content" style="display: none;">
                <div class="chart-container">
                    <h3>Pattern Performance Timeline</h3>
                    <div id="timeline-chart"></div>
                </div>
                
                <div class="chart-container">
                    <h3>Platform Comparison</h3>
                    <div id="platform-chart"></div>
                </div>
                
                <div class="chart-container">
                    <h3>Category Distribution</h3>
                    <div id="category-chart"></div>
                </div>
            </div>
            
            <!-- Failure Analysis Tab -->
            <div id="failures-tab" class="tab-content" style="display: none;">
                <div id="failure-content">
                    <div class="loading">Loading failure analysis...</div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        // Global variables
        let currentPatterns = [];
        let categories = {};
        
        // Initialize dashboard
        $(document).ready(function() {
            loadOverview();
            loadCategories();
            searchPatterns();
            
            // Tab switching
            $('.tab').click(function() {
                $('.tab').removeClass('active');
                $(this).addClass('active');
                
                $('.tab-content').hide();
                $('#' + $(this).data('tab') + '-tab').show();
                
                // Load tab-specific content
                switch($(this).data('tab')) {
                    case 'trending':
                        loadTrending();
                        break;
                    case 'analytics':
                        loadAnalytics();
                        break;
                    case 'failures':
                        loadFailureAnalysis();
                        break;
                }
            });
            
            // Success score slider
            $('#success-filter').on('input', function() {
                $('#success-value').text($(this).val() + '%');
            });
        });
        
        // Load overview statistics
        function loadOverview() {
            $.get('/api/patterns/overview', function(response) {
                if (response.success) {
                    const data = response.data;
                    $('.stat-value').eq(0).text(data.total_patterns || 0);
                    $('.stat-value').eq(1).text(Object.keys(data.category_distribution || {}).length);
                    $('.stat-value').eq(2).text(Math.round((data.performance_metrics?.avg_success_score || 0) * 100) + '%');
                    $('.stat-value').eq(3).text(data.total_pattern_uses || 0);
                }
            });
        }
        
        // Load categories
        function loadCategories() {
            $.get('/api/patterns/categories', function(response) {
                if (response.success) {
                    categories = response.data;
                    const select = $('#category-filter');
                    Object.entries(categories).forEach(([key, value]) => {
                        select.append(`<option value="${key}">${value.name}</option>`);
                    });
                }
            });
        }
        
        // Search patterns
        function searchPatterns() {
            const filters = {
                category: $('#category-filter').val(),
                platform: $('#platform-filter').val(),
                min_success_score: $('#success-filter').val() / 100
            };
            
            $.post('/api/patterns/search', JSON.stringify({
                category: filters.category || null,
                filters: filters,
                limit: 20
            }), function(response) {
                if (response.success) {
                    displayPatterns(response.data.patterns);
                }
            }, 'json').fail(function() {
                $('#pattern-grid').html('<div class="error">Failed to load patterns</div>');
            });
        }
        
        // Display patterns
        function displayPatterns(patterns) {
            const grid = $('#pattern-grid');
            grid.empty();
            
            if (patterns.length === 0) {
                grid.html('<div class="loading">No patterns found</div>');
                return;
            }
            
            patterns.forEach(pattern => {
                const card = $(`
                    <div class="pattern-card" onclick="showPatternDetails('${pattern.pattern_id}')">
                        <div class="pattern-header">
                            <div class="pattern-name">${pattern.name}</div>
                            <div class="pattern-category">${pattern.subcategory}</div>
                        </div>
                        <div class="pattern-metrics">
                            <div class="metric">
                                <div class="metric-label">Success</div>
                                <div class="metric-value">${Math.round(pattern.success_score * 100)}%</div>
                            </div>
                            <div class="metric">
                                <div class="metric-label">Engagement</div>
                                <div class="metric-value">${Math.round(pattern.engagement_score * 100)}%</div>
                            </div>
                            <div class="metric">
                                <div class="metric-label">Uses</div>
                                <div class="metric-value">${pattern.usage_count}</div>
                            </div>
                        </div>
                    </div>
                `);
                grid.append(card);
            });
        }
        
        // Load trending patterns
        function loadTrending() {
            const days = $('#trending-period').val();
            
            $.get(`/api/patterns/trending?days=${days}`, function(response) {
                if (response.success) {
                    displayTrendingPatterns(response.data);
                }
            });
        }
        
        // Display trending patterns
        function displayTrendingPatterns(trendingByCategory) {
            const content = $('#trending-content');
            content.empty();
            
            Object.entries(trendingByCategory).forEach(([category, patterns]) => {
                if (patterns.length > 0) {
                    const section = $(`
                        <div class="chart-container">
                            <h3>${categories[category]?.name || category}</h3>
                            <div class="pattern-grid"></div>
                        </div>
                    `);
                    
                    const grid = section.find('.pattern-grid');
                    patterns.forEach(pattern => {
                        const card = $(`
                            <div class="pattern-card">
                                <div class="pattern-name">${pattern.name}</div>
                                <div class="pattern-metrics">
                                    <div class="metric">
                                        <div class="metric-label">Trend Score</div>
                                        <div class="metric-value">${Math.round(pattern.trend_score * 100)}</div>
                                    </div>
                                    <div class="metric">
                                        <div class="metric-label">Recent Uses</div>
                                        <div class="metric-value">${pattern.recent_usage}</div>
                                    </div>
                                </div>
                            </div>
                        `);
                        grid.append(card);
                    });
                    
                    content.append(section);
                }
            });
        }
        
        // Load analytics
        function loadAnalytics() {
            // This would load real analytics data
            // For demo, using placeholder charts
            Plotly.newPlot('timeline-chart', [{
                x: Array.from({length: 30}, (_, i) => new Date(Date.now() - i * 24 * 60 * 60 * 1000)),
                y: Array.from({length: 30}, () => Math.random() * 0.3 + 0.5),
                type: 'scatter',
                name: 'Average Success Rate'
            }], {
                template: 'plotly_dark',
                height: 300
            });
            
            Plotly.newPlot('platform-chart', [{
                x: ['TikTok', 'YouTube', 'Instagram'],
                y: [0.75, 0.60, 0.65],
                type: 'bar',
                marker: { color: '#4ECDC4' }
            }], {
                template: 'plotly_dark',
                height: 300
            });
            
            Plotly.newPlot('category-chart', [{
                values: [30, 25, 20, 15, 10],
                labels: ['Visual', 'Audio', 'Temporal', 'Emotional', 'Engagement'],
                type: 'pie',
                marker: {
                    colors: ['#FF6B6B', '#4ECDC4', '#45B7D1', '#F7DC6F', '#BB8FCE']
                }
            }], {
                template: 'plotly_dark',
                height: 300
            });
        }
        
        // Load failure analysis
        function loadFailureAnalysis() {
            $.get('/api/patterns/failure-analysis', function(response) {
                if (response.success) {
                    displayFailureAnalysis(response.data);
                }
            });
        }
        
        // Display failure analysis
        function displayFailureAnalysis(analysis) {
            const content = $('#failure-content');
            content.empty();
            
            // Consistent failures
            if (analysis.consistent_failures.length > 0) {
                const section = $(`
                    <div class="chart-container">
                        <h3>Consistently Failing Patterns</h3>
                        <div class="pattern-grid"></div>
                    </div>
                `);
                
                const grid = section.find('.pattern-grid');
                analysis.consistent_failures.forEach(failure => {
                    const card = $(`
                        <div class="pattern-card" style="border-color: #FF6B6B;">
                            <div class="pattern-name">${failure.pattern_id}</div>
                            <div class="metric">
                                <div class="metric-label">Failure Rate</div>
                                <div class="metric-value" style="color: #FF6B6B;">
                                    ${Math.round(failure.failure_rate * 100)}%
                                </div>
                            </div>
                            <div style="margin-top: 10px; font-size: 0.9em; color: #888;">
                                ${failure.common_issues.join(', ')}
                            </div>
                        </div>
                    `);
                    grid.append(card);
                });
                
                content.append(section);
            }
            
            // Improvement opportunities
            if (analysis.improvement_opportunities.length > 0) {
                const section = $(`
                    <div class="chart-container">
                        <h3>Improvement Opportunities</h3>
                        <ul style="list-style: none; padding: 0;">
                        </ul>
                    </div>
                `);
                
                const list = section.find('ul');
                analysis.improvement_opportunities.forEach(opp => {
                    list.append(`
                        <li style="margin-bottom: 15px; padding: 15px; background: rgba(78, 205, 196, 0.1); border-radius: 8px;">
                            <strong>${opp.pattern_id}</strong> - ${opp.action}
                            <div style="margin-top: 5px; color: #888;">${opp.reason}</div>
                        </li>
                    `);
                });
                
                content.append(section);
            }
        }
        
        // Show pattern details (would open modal or navigate to detail page)
        function showPatternDetails(patternId) {
            window.location.href = `/patterns/${patternId}`;
        }
    </script>
</body>
</html>
"""

# Save template to file for Flask to use
def save_template():
    """Save the HTML template to the templates directory."""
    template_dir = Path(__file__).parent / 'templates'
    template_dir.mkdir(exist_ok=True)
    
    template_path = template_dir / 'pattern_dashboard.html'
    with open(template_path, 'w') as f:
        f.write(PATTERN_DASHBOARD_TEMPLATE)
    
    logger.info(f"Pattern dashboard template saved to {template_path}")