"""Cross-Platform GUI Components for Duration Intelligence.

Provides reusable UI components for duration analysis, optimization, and A/B testing
that work across desktop and mobile platforms.
"""

from flask import jsonify, render_template_string
from typing import Dict, List, Any, Optional
import json
from datetime import datetime


class DurationUIComponents:
    """Reusable UI components for duration intelligence."""
    
    @staticmethod
    def duration_timeline_component(
        current_duration: float,
        optimal_duration: float,
        story_endpoints: List[float],
        platform_limits: Dict[str, tuple],
        is_mobile: bool = False
    ) -> str:
        """Create interactive duration timeline component."""
        
        component_html = f"""
        <div class="duration-timeline-container {'mobile' if is_mobile else 'desktop'}">
            <h3 class="timeline-title">Duration Analysis Timeline</h3>
            
            <div class="timeline-wrapper">
                <div class="timeline-track">
                    <div class="current-duration-marker" style="left: {(current_duration / max(story_endpoints + [current_duration])) * 100}%;">
                        <span class="marker-label">Current: {current_duration:.0f}s</span>
                    </div>
                    
                    <div class="optimal-duration-marker" style="left: {(optimal_duration / max(story_endpoints + [optimal_duration])) * 100}%;">
                        <span class="marker-label">Optimal: {optimal_duration:.0f}s</span>
                    </div>
                    
                    {' '.join([f'''
                    <div class="story-endpoint-marker" style="left: {(endpoint / max(story_endpoints + [optimal_duration])) * 100}%;">
                        <span class="endpoint-label">{endpoint:.0f}s</span>
                    </div>
                    ''' for endpoint in story_endpoints])}
                </div>
                
                <div class="timeline-scale">
                    <span class="scale-start">0s</span>
                    <span class="scale-end">{max(story_endpoints + [optimal_duration]):.0f}s</span>
                </div>
            </div>
            
            <div class="platform-limits">
                {' '.join([f'''
                <div class="platform-limit-row">
                    <span class="platform-name">{platform}:</span>
                    <span class="limit-range">{limits[0]:.0f}s - {limits[1]:.0f}s</span>
                </div>
                ''' for platform, limits in platform_limits.items()])}
            </div>
        </div>
        
        <style>
            .duration-timeline-container {{
                background: var(--card-bg, #1a1a1a);
                border-radius: 12px;
                padding: 20px;
                margin: 20px 0;
            }}
            
            .duration-timeline-container.mobile {{
                padding: 15px;
                margin: 15px 0;
            }}
            
            .timeline-title {{
                color: var(--text-primary, #ffffff);
                margin-bottom: 20px;
                font-size: {'16px' if is_mobile else '18px'};
            }}
            
            .timeline-wrapper {{
                position: relative;
                height: {'80px' if is_mobile else '100px'};
                margin: 20px 0;
            }}
            
            .timeline-track {{
                position: absolute;
                top: 50%;
                left: 0;
                right: 0;
                height: 4px;
                background: var(--border-color, #333);
                transform: translateY(-50%);
            }}
            
            .current-duration-marker,
            .optimal-duration-marker,
            .story-endpoint-marker {{
                position: absolute;
                top: 50%;
                transform: translate(-50%, -50%);
                width: {'12px' if is_mobile else '16px'};
                height: {'12px' if is_mobile else '16px'};
                border-radius: 50%;
                cursor: pointer;
                transition: all 0.3s ease;
            }}
            
            .current-duration-marker {{
                background: var(--warning-color, #ff9800);
                z-index: 3;
            }}
            
            .optimal-duration-marker {{
                background: var(--success-color, #4caf50);
                z-index: 2;
            }}
            
            .story-endpoint-marker {{
                background: var(--primary-color, #00d4ff);
                z-index: 1;
                width: {'8px' if is_mobile else '10px'};
                height: {'8px' if is_mobile else '10px'};
            }}
            
            .marker-label,
            .endpoint-label {{
                position: absolute;
                bottom: {'20px' if is_mobile else '25px'};
                left: 50%;
                transform: translateX(-50%);
                font-size: {'10px' if is_mobile else '12px'};
                color: var(--text-secondary, #aaa);
                white-space: nowrap;
                background: var(--card-bg, #1a1a1a);
                padding: 2px 6px;
                border-radius: 4px;
            }}
            
            .timeline-scale {{
                position: absolute;
                bottom: 0;
                left: 0;
                right: 0;
                display: flex;
                justify-content: space-between;
                font-size: {'10px' if is_mobile else '12px'};
                color: var(--text-secondary, #888);
            }}
            
            .platform-limits {{
                display: {'block' if is_mobile else 'flex'};
                gap: {'10px' if is_mobile else '20px'};
                margin-top: 20px;
                flex-wrap: wrap;
            }}
            
            .platform-limit-row {{
                display: flex;
                align-items: center;
                gap: 10px;
                padding: {'8px 0' if is_mobile else '0'};
            }}
            
            .platform-name {{
                font-weight: 600;
                color: var(--text-primary, #fff);
                text-transform: capitalize;
                min-width: {'80px' if is_mobile else '100px'};
            }}
            
            .limit-range {{
                color: var(--text-secondary, #aaa);
                font-size: {'12px' if is_mobile else '14px'};
            }}
            
            @media (hover: hover) {{
                .current-duration-marker:hover,
                .optimal-duration-marker:hover,
                .story-endpoint-marker:hover {{
                    transform: translate(-50%, -50%) scale(1.2);
                }}
            }}
        </style>
        """
        
        return component_html
    
    @staticmethod
    def engagement_curve_chart(
        engagement_data: List[float],
        duration: float,
        is_mobile: bool = False
    ) -> str:
        """Create engagement curve visualization."""
        
        # Sample points for smooth curve
        sample_points = min(len(engagement_data), 50 if is_mobile else 100)
        step = max(1, len(engagement_data) // sample_points)
        sampled_data = engagement_data[::step]
        
        component_html = f"""
        <div class="engagement-curve-container {'mobile' if is_mobile else 'desktop'}">
            <h3 class="curve-title">Predicted Engagement Curve</h3>
            
            <div class="curve-chart" id="engagementCurveChart"></div>
            
            <div class="curve-stats">
                <div class="stat-item">
                    <span class="stat-label">Average:</span>
                    <span class="stat-value">{sum(engagement_data) / len(engagement_data) * 100:.1f}%</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Peak:</span>
                    <span class="stat-value">{max(engagement_data) * 100:.1f}%</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Drop-off:</span>
                    <span class="stat-value">{(engagement_data[0] - engagement_data[-1]) * 100:.1f}%</span>
                </div>
            </div>
        </div>
        
        <script>
            (function() {{
                const container = document.getElementById('engagementCurveChart');
                const data = {json.dumps(sampled_data)};
                const duration = {duration};
                
                // Create SVG chart
                const width = container.offsetWidth;
                const height = {'200' if is_mobile else '300'};
                const padding = {'30' if is_mobile else '40'};
                
                const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
                svg.setAttribute('width', width);
                svg.setAttribute('height', height);
                svg.style.width = '100%';
                svg.style.height = height + 'px';
                
                // Scales
                const xScale = (i) => padding + (i / (data.length - 1)) * (width - 2 * padding);
                const yScale = (val) => height - padding - (val * (height - 2 * padding));
                
                // Grid lines
                for (let i = 0; i <= 10; i++) {{
                    const y = padding + (i / 10) * (height - 2 * padding);
                    const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
                    line.setAttribute('x1', padding);
                    line.setAttribute('x2', width - padding);
                    line.setAttribute('y1', y);
                    line.setAttribute('y2', y);
                    line.setAttribute('stroke', '#333');
                    line.setAttribute('stroke-width', '1');
                    line.setAttribute('opacity', '0.3');
                    svg.appendChild(line);
                }}
                
                // Create path
                const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                let pathData = `M ${{xScale(0)}} ${{yScale(data[0])}}`;
                
                for (let i = 1; i < data.length; i++) {{
                    pathData += ` L ${{xScale(i)}} ${{yScale(data[i])}}`;
                }}
                
                path.setAttribute('d', pathData);
                path.setAttribute('fill', 'none');
                path.setAttribute('stroke', '#00d4ff');
                path.setAttribute('stroke-width', '2');
                svg.appendChild(path);
                
                // Add gradient fill
                const gradient = document.createElementNS('http://www.w3.org/2000/svg', 'linearGradient');
                gradient.setAttribute('id', 'engagementGradient');
                gradient.setAttribute('x1', '0%');
                gradient.setAttribute('y1', '0%');
                gradient.setAttribute('x2', '0%');
                gradient.setAttribute('y2', '100%');
                
                const stop1 = document.createElementNS('http://www.w3.org/2000/svg', 'stop');
                stop1.setAttribute('offset', '0%');
                stop1.setAttribute('stop-color', '#00d4ff');
                stop1.setAttribute('stop-opacity', '0.3');
                gradient.appendChild(stop1);
                
                const stop2 = document.createElementNS('http://www.w3.org/2000/svg', 'stop');
                stop2.setAttribute('offset', '100%');
                stop2.setAttribute('stop-color', '#00d4ff');
                stop2.setAttribute('stop-opacity', '0');
                gradient.appendChild(stop2);
                
                svg.appendChild(gradient);
                
                // Fill area
                const fillPath = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                fillPath.setAttribute('d', pathData + ` L ${{width - padding}} ${{height - padding}} L ${{padding}} ${{height - padding}} Z`);
                fillPath.setAttribute('fill', 'url(#engagementGradient)');
                svg.appendChild(fillPath);
                
                // Axes
                const xAxis = document.createElementNS('http://www.w3.org/2000/svg', 'line');
                xAxis.setAttribute('x1', padding);
                xAxis.setAttribute('x2', width - padding);
                xAxis.setAttribute('y1', height - padding);
                xAxis.setAttribute('y2', height - padding);
                xAxis.setAttribute('stroke', '#666');
                xAxis.setAttribute('stroke-width', '2');
                svg.appendChild(xAxis);
                
                const yAxis = document.createElementNS('http://www.w3.org/2000/svg', 'line');
                yAxis.setAttribute('x1', padding);
                yAxis.setAttribute('x2', padding);
                yAxis.setAttribute('y1', padding);
                yAxis.setAttribute('y2', height - padding);
                yAxis.setAttribute('stroke', '#666');
                yAxis.setAttribute('stroke-width', '2');
                svg.appendChild(yAxis);
                
                // Labels
                const timeLabels = [0, duration / 2, duration];
                timeLabels.forEach((time, i) => {{
                    const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
                    text.setAttribute('x', xScale(i * (data.length - 1) / 2));
                    text.setAttribute('y', height - padding + 20);
                    text.setAttribute('text-anchor', 'middle');
                    text.setAttribute('fill', '#888');
                    text.setAttribute('font-size', {'10' if is_mobile else '12'});
                    text.textContent = time.toFixed(0) + 's';
                    svg.appendChild(text);
                }});
                
                container.appendChild(svg);
            }})();
        </script>
        
        <style>
            .engagement-curve-container {{
                background: var(--card-bg, #1a1a1a);
                border-radius: 12px;
                padding: {'15px' if is_mobile else '20px'};
                margin: {'15px 0' if is_mobile else '20px 0'};
            }}
            
            .curve-title {{
                color: var(--text-primary, #ffffff);
                margin-bottom: {'15px' if is_mobile else '20px'};
                font-size: {'16px' if is_mobile else '18px'};
            }}
            
            .curve-chart {{
                width: 100%;
                height: {'200px' if is_mobile else '300px'};
                margin-bottom: {'15px' if is_mobile else '20px'};
            }}
            
            .curve-stats {{
                display: flex;
                justify-content: space-around;
                flex-wrap: {'wrap' if is_mobile else 'nowrap'};
                gap: {'10px' if is_mobile else '20px'};
            }}
            
            .stat-item {{
                display: flex;
                flex-direction: column;
                align-items: center;
                flex: {'1 1 100%' if is_mobile else '1'};
            }}
            
            .stat-label {{
                font-size: {'12px' if is_mobile else '14px'};
                color: var(--text-secondary, #888);
                margin-bottom: 4px;
            }}
            
            .stat-value {{
                font-size: {'18px' if is_mobile else '20px'};
                font-weight: 600;
                color: var(--primary-color, #00d4ff);
            }}
        </style>
        """
        
        return component_html
    
    @staticmethod
    def ab_test_variants_card(
        variants: List[Dict[str, Any]],
        current_results: Optional[Dict[str, Dict[str, float]]] = None,
        is_mobile: bool = False
    ) -> str:
        """Create A/B test variants display card."""
        
        component_html = f"""
        <div class="ab-test-card {'mobile' if is_mobile else 'desktop'}">
            <h3 class="ab-test-title">Duration A/B Test Variants</h3>
            
            <div class="variants-grid">
                {' '.join([f'''
                <div class="variant-card {'winner' if current_results and variant['variant_id'] == current_results.get('winner') else ''}">
                    <div class="variant-header">
                        <span class="variant-name">Variant {i + 1}</span>
                        {'<span class="winner-badge">Winner</span>' if current_results and variant['variant_id'] == current_results.get('winner') else ''}
                    </div>
                    
                    <div class="variant-duration">
                        <span class="duration-value">{variant['duration']:.0f}s</span>
                        <span class="duration-change">{'+' if variant['duration'] > variants[0]['duration'] else ''}{((variant['duration'] / variants[0]['duration'] - 1) * 100):.0f}%</span>
                    </div>
                    
                    <div class="variant-rationale">
                        {variant['rationale']}
                    </div>
                    
                    {f'''
                    <div class="variant-metrics">
                        <div class="metric-row">
                            <span class="metric-label">Completion:</span>
                            <span class="metric-value">{current_results[variant['variant_id']].get('completion_rate', 0) * 100:.1f}%</span>
                        </div>
                        <div class="metric-row">
                            <span class="metric-label">Engagement:</span>
                            <span class="metric-value">{current_results[variant['variant_id']].get('engagement_score', 0) * 100:.1f}%</span>
                        </div>
                    </div>
                    ''' if current_results and variant['variant_id'] in current_results else ''}
                    
                    <button class="export-variant-btn" data-variant-id="{variant['variant_id']}" data-duration="{variant['duration']}">
                        Export This Duration
                    </button>
                </div>
                ''' for i, variant in enumerate(variants)])}
            </div>
            
            <div class="test-controls">
                <button class="refresh-results-btn">Refresh Results</button>
                <button class="complete-test-btn">Complete Test</button>
            </div>
        </div>
        
        <style>
            .ab-test-card {{
                background: var(--card-bg, #1a1a1a);
                border-radius: 12px;
                padding: {'15px' if is_mobile else '20px'};
                margin: {'15px 0' if is_mobile else '20px 0'};
            }}
            
            .ab-test-title {{
                color: var(--text-primary, #ffffff);
                margin-bottom: {'15px' if is_mobile else '20px'};
                font-size: {'16px' if is_mobile else '18px'};
            }}
            
            .variants-grid {{
                display: grid;
                grid-template-columns: {'1fr' if is_mobile else 'repeat(auto-fit, minmax(250px, 1fr))'};
                gap: {'15px' if is_mobile else '20px'};
                margin-bottom: {'20px' if is_mobile else '30px'};
            }}
            
            .variant-card {{
                background: var(--surface-bg, #2a2a2a);
                border: 2px solid var(--border-color, #333);
                border-radius: 8px;
                padding: {'15px' if is_mobile else '20px'};
                transition: all 0.3s ease;
            }}
            
            .variant-card.winner {{
                border-color: var(--success-color, #4caf50);
                box-shadow: 0 0 20px rgba(76, 175, 80, 0.3);
            }}
            
            .variant-header {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: {'10px' if is_mobile else '15px'};
            }}
            
            .variant-name {{
                font-weight: 600;
                color: var(--text-primary, #fff);
                font-size: {'14px' if is_mobile else '16px'};
            }}
            
            .winner-badge {{
                background: var(--success-color, #4caf50);
                color: white;
                padding: 2px 8px;
                border-radius: 4px;
                font-size: {'10px' if is_mobile else '12px'};
                font-weight: 600;
            }}
            
            .variant-duration {{
                display: flex;
                align-items: baseline;
                gap: 10px;
                margin-bottom: {'10px' if is_mobile else '15px'};
            }}
            
            .duration-value {{
                font-size: {'24px' if is_mobile else '28px'};
                font-weight: 700;
                color: var(--primary-color, #00d4ff);
            }}
            
            .duration-change {{
                font-size: {'14px' if is_mobile else '16px'};
                color: var(--text-secondary, #888);
            }}
            
            .variant-rationale {{
                font-size: {'12px' if is_mobile else '14px'};
                color: var(--text-secondary, #aaa);
                margin-bottom: {'10px' if is_mobile else '15px'};
                line-height: 1.4;
            }}
            
            .variant-metrics {{
                background: var(--card-bg, #1a1a1a);
                border-radius: 6px;
                padding: {'10px' if is_mobile else '12px'};
                margin-bottom: {'10px' if is_mobile else '15px'};
            }}
            
            .metric-row {{
                display: flex;
                justify-content: space-between;
                margin-bottom: 6px;
            }}
            
            .metric-row:last-child {{
                margin-bottom: 0;
            }}
            
            .metric-label {{
                font-size: {'12px' if is_mobile else '13px'};
                color: var(--text-secondary, #888);
            }}
            
            .metric-value {{
                font-size: {'12px' if is_mobile else '13px'};
                font-weight: 600;
                color: var(--text-primary, #fff);
            }}
            
            .export-variant-btn {{
                width: 100%;
                padding: {'8px' if is_mobile else '10px'};
                background: var(--primary-color, #00d4ff);
                color: var(--button-text, #000);
                border: none;
                border-radius: 6px;
                font-size: {'12px' if is_mobile else '14px'};
                font-weight: 600;
                cursor: pointer;
                transition: all 0.3s ease;
            }}
            
            .export-variant-btn:hover {{
                background: var(--primary-hover, #00a8cc);
                transform: translateY(-1px);
            }}
            
            .test-controls {{
                display: flex;
                gap: {'10px' if is_mobile else '15px'};
                justify-content: center;
            }}
            
            .refresh-results-btn,
            .complete-test-btn {{
                padding: {'10px 20px' if is_mobile else '12px 24px'};
                background: transparent;
                color: var(--primary-color, #00d4ff);
                border: 2px solid var(--primary-color, #00d4ff);
                border-radius: 6px;
                font-size: {'14px' if is_mobile else '16px'};
                font-weight: 600;
                cursor: pointer;
                transition: all 0.3s ease;
            }}
            
            .complete-test-btn {{
                background: var(--primary-color, #00d4ff);
                color: var(--button-text, #000);
            }}
            
            .refresh-results-btn:hover,
            .complete-test-btn:hover {{
                transform: translateY(-2px);
                box-shadow: 0 4px 12px rgba(0, 212, 255, 0.3);
            }}
        </style>
        
        <script>
            // Handle variant export
            document.querySelectorAll('.export-variant-btn').forEach(btn => {{
                btn.addEventListener('click', function() {{
                    const variantId = this.dataset.variantId;
                    const duration = this.dataset.duration;
                    
                    // Trigger export event
                    window.dispatchEvent(new CustomEvent('exportDurationVariant', {{
                        detail: {{ variantId, duration }}
                    }}));
                }});
            }});
            
            // Handle test controls
            document.querySelector('.refresh-results-btn')?.addEventListener('click', function() {{
                window.dispatchEvent(new CustomEvent('refreshABTestResults'));
            }});
            
            document.querySelector('.complete-test-btn')?.addEventListener('click', function() {{
                if (confirm('Complete this A/B test and apply the winning variant?')) {{
                    window.dispatchEvent(new CustomEvent('completeABTest'));
                }}
            }});
        </script>
        """
        
        return component_html
    
    @staticmethod
    def duration_insights_panel(
        insights: List[str],
        optimization_path: List[str],
        confidence_score: float,
        is_mobile: bool = False
    ) -> str:
        """Create insights and optimization panel."""
        
        component_html = f"""
        <div class="duration-insights-panel {'mobile' if is_mobile else 'desktop'}">
            <div class="insights-header">
                <h3 class="insights-title">Duration Intelligence Insights</h3>
                <div class="confidence-indicator">
                    <span class="confidence-label">Confidence:</span>
                    <div class="confidence-bar">
                        <div class="confidence-fill" style="width: {confidence_score * 100}%;"></div>
                    </div>
                    <span class="confidence-value">{confidence_score * 100:.0f}%</span>
                </div>
            </div>
            
            <div class="insights-content">
                <div class="insights-section">
                    <h4 class="section-title">Key Insights</h4>
                    <ul class="insights-list">
                        {' '.join([f'<li class="insight-item">{insight}</li>' for insight in insights])}
                    </ul>
                </div>
                
                <div class="optimization-section">
                    <h4 class="section-title">Optimization Steps</h4>
                    <ol class="optimization-steps">
                        {' '.join([f'''
                        <li class="step-item">
                            <span class="step-number">{i + 1}</span>
                            <span class="step-text">{step}</span>
                        </li>
                        ''' for i, step in enumerate(optimization_path)])}
                    </ol>
                </div>
            </div>
            
            <div class="actions-row">
                <button class="apply-optimization-btn">Apply Optimization</button>
                <button class="export-report-btn">Export Report</button>
            </div>
        </div>
        
        <style>
            .duration-insights-panel {{
                background: var(--card-bg, #1a1a1a);
                border-radius: 12px;
                padding: {'15px' if is_mobile else '20px'};
                margin: {'15px 0' if is_mobile else '20px 0'};
            }}
            
            .insights-header {{
                display: {'block' if is_mobile else 'flex'};
                justify-content: space-between;
                align-items: {'stretch' if is_mobile else 'center'};
                margin-bottom: {'20px' if is_mobile else '25px'};
            }}
            
            .insights-title {{
                color: var(--text-primary, #ffffff);
                font-size: {'16px' if is_mobile else '18px'};
                margin-bottom: {'15px' if is_mobile else '0'};
            }}
            
            .confidence-indicator {{
                display: flex;
                align-items: center;
                gap: 10px;
            }}
            
            .confidence-label {{
                font-size: {'12px' if is_mobile else '14px'};
                color: var(--text-secondary, #888);
            }}
            
            .confidence-bar {{
                width: {'80px' if is_mobile else '100px'};
                height: 8px;
                background: var(--surface-bg, #2a2a2a);
                border-radius: 4px;
                overflow: hidden;
            }}
            
            .confidence-fill {{
                height: 100%;
                background: linear-gradient(90deg, #ff6b6b 0%, #ffd93d 50%, #4caf50 100%);
                transition: width 0.3s ease;
            }}
            
            .confidence-value {{
                font-size: {'12px' if is_mobile else '14px'};
                font-weight: 600;
                color: var(--text-primary, #fff);
                min-width: 40px;
                text-align: right;
            }}
            
            .insights-content {{
                display: {'block' if is_mobile else 'grid'};
                grid-template-columns: 1fr 1fr;
                gap: {'20px' if is_mobile else '30px'};
                margin-bottom: {'20px' if is_mobile else '25px'};
            }}
            
            .insights-section,
            .optimization-section {{
                margin-bottom: {'20px' if is_mobile else '0'};
            }}
            
            .section-title {{
                font-size: {'14px' if is_mobile else '16px'};
                font-weight: 600;
                color: var(--text-primary, #fff);
                margin-bottom: {'10px' if is_mobile else '15px'};
            }}
            
            .insights-list {{
                list-style: none;
                padding: 0;
                margin: 0;
            }}
            
            .insight-item {{
                position: relative;
                padding-left: 20px;
                margin-bottom: {'8px' if is_mobile else '10px'};
                font-size: {'12px' if is_mobile else '14px'};
                color: var(--text-secondary, #ddd);
                line-height: 1.5;
            }}
            
            .insight-item::before {{
                content: '•';
                position: absolute;
                left: 0;
                color: var(--primary-color, #00d4ff);
                font-size: 20px;
                line-height: 1;
            }}
            
            .optimization-steps {{
                list-style: none;
                padding: 0;
                margin: 0;
            }}
            
            .step-item {{
                display: flex;
                align-items: flex-start;
                margin-bottom: {'12px' if is_mobile else '15px'};
            }}
            
            .step-number {{
                flex-shrink: 0;
                width: {'24px' if is_mobile else '28px'};
                height: {'24px' if is_mobile else '28px'};
                background: var(--primary-color, #00d4ff);
                color: var(--button-text, #000);
                border-radius: 50%;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: {'12px' if is_mobile else '14px'};
                font-weight: 600;
                margin-right: {'10px' if is_mobile else '12px'};
            }}
            
            .step-text {{
                font-size: {'12px' if is_mobile else '14px'};
                color: var(--text-secondary, #ddd);
                line-height: 1.5;
                flex: 1;
            }}
            
            .actions-row {{
                display: flex;
                gap: {'10px' if is_mobile else '15px'};
                justify-content: center;
            }}
            
            .apply-optimization-btn,
            .export-report-btn {{
                padding: {'10px 20px' if is_mobile else '12px 24px'};
                border-radius: 6px;
                font-size: {'14px' if is_mobile else '16px'};
                font-weight: 600;
                cursor: pointer;
                transition: all 0.3s ease;
                border: none;
            }}
            
            .apply-optimization-btn {{
                background: var(--primary-color, #00d4ff);
                color: var(--button-text, #000);
            }}
            
            .export-report-btn {{
                background: transparent;
                color: var(--primary-color, #00d4ff);
                border: 2px solid var(--primary-color, #00d4ff);
            }}
            
            .apply-optimization-btn:hover,
            .export-report-btn:hover {{
                transform: translateY(-2px);
                box-shadow: 0 4px 12px rgba(0, 212, 255, 0.3);
            }}
        </style>
        
        <script>
            document.querySelector('.apply-optimization-btn')?.addEventListener('click', function() {{
                window.dispatchEvent(new CustomEvent('applyDurationOptimization'));
            }});
            
            document.querySelector('.export-report-btn')?.addEventListener('click', function() {{
                window.dispatchEvent(new CustomEvent('exportDurationReport'));
            }});
        </script>
        """
        
        return component_html


class DurationAnalyticsAPI:
    """API endpoints for duration analytics."""
    
    @staticmethod
    def get_duration_analysis(video_id: str) -> Dict[str, Any]:
        """Get duration analysis for a video."""
        # This would integrate with the actual duration intelligence system
        return {
            'video_id': video_id,
            'optimal_duration': 300.0,
            'current_duration': 420.0,
            'confidence_score': 0.85,
            'story_endpoints': [120.0, 240.0, 300.0, 360.0],
            'platform_recommendations': {
                'youtube': 300.0,
                'tiktok': 60.0,
                'instagram_reels': 30.0
            },
            'engagement_curve': [0.9, 0.85, 0.8, 0.75, 0.7, 0.65, 0.6],
            'insights': [
                "Content identified as 'tutorial' - typical duration 480s",
                "Natural story endpoints at: 120s, 240s, 300s",
                "Consider quicker payoffs for hooks",
                "Loop opportunities at: 30s, 60s"
            ],
            'optimization_path': [
                "Trim video to 300 seconds",
                "Duration aligns with natural story endpoint",
                "Optimize for YouTube specifications",
                "Place strong hook within first 3 seconds",
                "Run A/B tests with duration variants"
            ]
        }
    
    @staticmethod
    def get_ab_test_status(test_id: str) -> Dict[str, Any]:
        """Get A/B test status and results."""
        return {
            'test_id': test_id,
            'status': 'active',
            'variants': [
                {
                    'variant_id': 'variant_1',
                    'duration': 300.0,
                    'rationale': 'Control - Base predicted duration'
                },
                {
                    'variant_id': 'variant_2',
                    'duration': 240.0,
                    'rationale': 'Shorter for higher completion rate'
                },
                {
                    'variant_id': 'variant_3',
                    'duration': 360.0,
                    'rationale': 'Longer for more detail and watch time'
                }
            ],
            'current_results': {
                'variant_1': {
                    'completion_rate': 0.75,
                    'engagement_score': 0.82
                },
                'variant_2': {
                    'completion_rate': 0.85,
                    'engagement_score': 0.88
                },
                'variant_3': {
                    'completion_rate': 0.65,
                    'engagement_score': 0.78
                }
            },
            'winner': 'variant_2'
        }