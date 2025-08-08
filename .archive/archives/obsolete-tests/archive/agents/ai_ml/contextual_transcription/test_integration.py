"""
Integration tests for Contextual Transcription Intelligence System
"""

import pytest
from backend.agents.ai_ml.contextual_transcription.contextual_transcription_intelligence import (
    ContextualTranscriptionIntelligence
)


class TestIntegration:
    """Integration tests for the complete system"""
    
    @pytest.fixture
    def intelligence(self):
        """Create intelligence instance"""
        return ContextualTranscriptionIntelligence()
        
    @pytest.fixture
    def viral_transcript(self):
        """Highly viral transcript example"""
        return """
        🚨 WAIT! You NEED to see this before it's too late! 
        
        I just discovered the CRAZIEST secret that literally NOBODY is talking about.
        This ONE SIMPLE TRICK increased my views by 500% overnight - I'm not even joking!
        
        Here's what happened: Last week I was struggling to get even 100 views on my
        videos. I tried EVERYTHING - posting at different times, using trending sounds,
        following all the "guru" advice. Nothing worked. I was about to give up.
        
        But then I stumbled upon this INSANE pattern that top creators use but never
        share. It's so simple you'll kick yourself for not thinking of it sooner.
        
        The secret? It's all about the first 3 seconds. If you don't hook them 
        immediately, you've already lost. Here's exactly what I do now:
        
        1. Start with a BOLD statement or question
        2. Create immediate curiosity 
        3. Promise value but don't give it away yet
        
        My engagement went through the ROOF! 📈 Comments are pouring in, shares are
        exploding, and my follower count doubled in just 48 hours!
        
        Want to know the EXACT formula I use? Drop a "YES" in the comments and I'll
        share my complete breakdown in the next video!
        
        But seriously, you HAVE to try this TODAY. Don't wait until tomorrow because
        the algorithm changes fast and this might not work forever.
        
        SMASH that follow button for more game-changing tips like this! And please
        share this with someone who needs to hear it. You could literally change
        their life! 💯
        
        What viral tips have worked for YOU? Let me know below! 👇
        
        #viral #contentcreator #socialmediatips #growth #algorithm
        """
        
    @pytest.fixture
    def educational_transcript(self):
        """Educational content transcript"""
        return """
        Understanding Neural Networks: A Beginner's Guide
        
        Today, we'll explore how neural networks actually work. Neural networks are
        computing systems inspired by the biological neural networks in our brains.
        
        Let's start with the basics. A neural network consists of layers of 
        interconnected nodes, or "neurons." Each connection has a weight that 
        determines its importance.
        
        The three main types of layers are:
        1. Input layer - receives the initial data
        2. Hidden layers - process the information
        3. Output layer - produces the final result
        
        When data flows through the network, each neuron performs a simple calculation:
        it multiplies inputs by weights, adds a bias, and applies an activation function.
        
        This process, called forward propagation, continues until we get an output.
        If the output is wrong, the network adjusts its weights through a process
        called backpropagation.
        
        Real-world applications include image recognition, natural language processing,
        and recommendation systems. Companies like Netflix and Spotify use neural
        networks to suggest content you might enjoy.
        
        To learn more about implementing neural networks, check out frameworks like
        TensorFlow or PyTorch. Start with simple examples and gradually increase
        complexity as you understand the concepts better.
        
        What questions do you have about neural networks? Leave them in the comments
        and I'll address them in future videos.
        """
        
    def test_viral_content_analysis(self, intelligence, viral_transcript):
        """Test analysis of highly viral content"""
        result = intelligence.analyze_transcript(viral_transcript, platform='tiktok')
        
        # Should score very high
        assert result['overall_score']['overall'] > 0.7
        assert result['overall_score']['virality_potential'] > 0.7
        
        # Should detect many viral elements
        analyses = result['analyses']
        assert len(analyses['viral_phrases']['viral_phrases']) > 5
        assert len(analyses['hooks']['all_hooks']) > 3
        assert len(analyses['ctas']['ctas_found']) > 3
        assert analyses['shareability']['overall_score'] > 0.7
        
        # Should have trending elements
        assert len(analyses['trending_terms']['trending_terms_found']) > 0
        
    def test_educational_content_analysis(self, intelligence, educational_transcript):
        """Test analysis of educational content"""
        result = intelligence.analyze_transcript(
            educational_transcript, 
            platform='youtube',
            content_type='educational'
        )
        
        # Should score moderately
        assert 0.3 < result['overall_score']['overall'] < 0.7
        
        # Should detect educational patterns
        analyses = result['analyses']
        assert analyses['shareability']['factors']['practical_value'] > 0.6
        assert analyses['shareability']['factors']['clarity'] > 0.6
        
        # Should have fewer viral elements but good structure
        assert len(analyses['viral_phrases']['viral_phrases']) < 5
        assert analyses['shareability']['factors']['narrative_quality'] > 0.5
        
    def test_platform_optimization_flow(self, intelligence, viral_transcript):
        """Test complete platform optimization workflow"""
        # Analyze for original platform
        tiktok_analysis = intelligence.analyze_transcript(
            viral_transcript, platform='tiktok'
        )
        
        # Optimize for different platform
        optimization_result = intelligence.optimize_transcript(
            viral_transcript,
            source_platform='tiktok',
            target_platform='linkedin'
        )
        
        # Should show changes
        assert len(optimization_result['changes_made']) > 0
        
        # LinkedIn optimization should reduce informal language
        assert optimization_result['after_analysis']['analyses'][
            'platform_vocabulary']['compatibility_scores']['linkedin'] > \
               optimization_result['before_analysis']['analyses'][
            'platform_vocabulary']['compatibility_scores'].get('linkedin', 0)
               
    def test_multi_platform_comparison(self, intelligence, viral_transcript):
        """Test comparing same content across platforms"""
        platforms = ['tiktok', 'youtube', 'instagram', 'twitter', 'linkedin']
        results = {}
        
        for platform in platforms:
            results[platform] = intelligence.analyze_transcript(
                viral_transcript, platform=platform
            )
            
        # TikTok should score highest for this viral content
        tiktok_score = results['tiktok']['overall_score']['virality_potential']
        linkedin_score = results['linkedin']['overall_score']['virality_potential']
        
        assert tiktok_score > linkedin_score
        
        # Each platform should have different recommendations
        tiktok_recs = set(results['tiktok']['recommendations']['high_priority'])
        youtube_recs = set(results['youtube']['recommendations']['high_priority'])
        
        # Some recommendations should be different
        assert tiktok_recs != youtube_recs or len(tiktok_recs) == 0
        
    def test_content_improvement_workflow(self, intelligence):
        """Test iterative content improvement"""
        # Start with weak content
        weak_content = """
        Hello everyone. Today I want to talk about something. 
        It's interesting. You might like it. 
        Please watch my video. Thank you.
        """
        
        # Initial analysis
        initial_result = intelligence.analyze_transcript(weak_content)
        initial_score = initial_result['overall_score']['overall']
        
        # Should score low
        assert initial_score < 0.3
        
        # Should have many recommendations
        all_recommendations = (
            initial_result['recommendations']['high_priority'] +
            initial_result['recommendations']['medium_priority']
        )
        assert len(all_recommendations) > 5
        
        # Check specific weaknesses identified
        assert len(initial_result['analyses']['hooks']['all_hooks']) == 0
        assert len(initial_result['analyses']['viral_phrases']['viral_phrases']) == 0
        assert len(initial_result['analyses']['ctas']['ctas_found']) == 0
        
    def test_real_time_optimization_suggestions(self, intelligence, viral_transcript):
        """Test real-time optimization suggestions"""
        result = intelligence.analyze_transcript(viral_transcript)
        
        # Quick wins should be actionable
        quick_wins = result['recommendations']['quick_wins']
        assert len(quick_wins) > 0
        
        for win in quick_wins:
            assert isinstance(win, str)
            # Should contain actionable verbs
            assert any(action in win.lower() for action in ['add', 'remove', 'change', 'include'])
            
    def test_performance_feedback_learning(self, intelligence, educational_transcript):
        """Test learning from performance feedback"""
        # Initial analysis
        initial_result = intelligence.analyze_transcript(educational_transcript)
        
        # Simulate performance data
        performance_data = {
            'engagement': 0.8,
            'retention': 0.9,
            'shares': 0.6,
            'comments': 0.7
        }
        
        # Analyze with performance data
        learned_result = intelligence.analyze_transcript(
            educational_transcript,
            performance_data=performance_data
        )
        
        # Should complete without errors
        assert learned_result is not None
        
    def test_comprehensive_report_generation(self, intelligence, viral_transcript):
        """Test comprehensive report generation"""
        result = intelligence.analyze_transcript(viral_transcript, platform='tiktok')
        report = result['optimization_report']
        
        # Executive summary should reflect high viral potential
        assert 'excellent' in report['executive_summary'].lower() or \
               'strong' in report['executive_summary'].lower()
               
        # Should identify multiple strengths
        assert len(report['strengths']) >= 3
        
        # Action plan should be prioritized
        if report['action_plan']:
            assert all('priority' in action for action in report['action_plan'])
            assert all('effort' in action for action in report['action_plan'])
            assert all('impact' in action for action in report['action_plan'])
            
    def test_edge_cases(self, intelligence):
        """Test edge cases and error handling"""
        # Very short transcript
        short_transcript = "Buy now!"
        result = intelligence.analyze_transcript(short_transcript)
        assert result is not None
        
        # Only questions
        questions_only = "What? Why? How? When? Where?"
        result = intelligence.analyze_transcript(questions_only)
        assert result is not None
        
        # Only emojis
        emojis_only = "😀 😂 🔥 💯 🚀"
        result = intelligence.analyze_transcript(emojis_only)
        assert result is not None
        
        # Mixed languages (should still process)
        mixed_lang = "Hello world! Bonjour! 你好!"
        result = intelligence.analyze_transcript(mixed_lang)
        assert result is not None