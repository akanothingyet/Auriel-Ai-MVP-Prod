#!/usr/bin/env python3
"""
Test Coverage Report Generator
Generates comprehensive test coverage reports and tracks progress toward 95% target
"""

import os
import sys
import json
import subprocess
import datetime
from pathlib import Path
from typing import Dict, List, Any
import xml.etree.ElementTree as ET


class CoverageReportGenerator:
    """Generate and track test coverage reports"""
    
    def __init__(self, project_root: str = None):
        self.project_root = Path(project_root) if project_root else Path.cwd()
        self.reports_dir = self.project_root / "test-reports"
        self.reports_dir.mkdir(exist_ok=True)
        
    def run_coverage_analysis(self) -> Dict[str, Any]:
        """Run comprehensive coverage analysis"""
        print("🔍 Running comprehensive test coverage analysis...")
        
        results = {
            "timestamp": datetime.datetime.now().isoformat(),
            "overall_coverage": 0.0,
            "coverage_by_category": {},
            "file_coverage": {},
            "missing_coverage": [],
            "target_progress": {},
            "recommendations": []
        }
        
        # Run unit tests with coverage
        print("📊 Running unit tests...")
        unit_result = self._run_coverage_command([
            "pytest", "tests/unit", "-v", "-m", "unit",
            "--cov=src", "--cov-report=xml:unit-coverage.xml",
            "--cov-report=json:unit-coverage.json",
            "--cov-report=term-missing"
        ])
        
        # Run integration tests with coverage
        print("🔗 Running integration tests...")
        integration_result = self._run_coverage_command([
            "pytest", "tests/integration", "-v", "-m", "integration", 
            "--cov=src", "--cov-append",
            "--cov-report=xml:integration-coverage.xml",
            "--cov-report=json:integration-coverage.json"
        ])
        
        # Run security tests with coverage
        print("🔒 Running security tests...")
        security_result = self._run_coverage_command([
            "pytest", "tests/unit/security", "tests/integration/security", 
            "-v", "-m", "security",
            "--cov=src", "--cov-append",
            "--cov-report=xml:security-coverage.xml",
            "--cov-report=json:security-coverage.json"
        ])
        
        # Generate combined coverage report
        print("📈 Generating combined coverage report...")
        combined_result = self._run_coverage_command([
            "coverage", "combine"
        ])
        
        final_result = self._run_coverage_command([
            "coverage", "report", "--show-missing", "--format=json"
        ])
        
        if final_result['success']:
            try:
                coverage_data = json.loads(final_result['output'])
                results.update(self._parse_coverage_data(coverage_data))
            except json.JSONDecodeError:
                print("⚠️ Warning: Could not parse coverage JSON output")
        
        # Analyze file-by-file coverage
        results["file_coverage"] = self._analyze_file_coverage()
        
        # Calculate progress toward targets
        results["target_progress"] = self._calculate_target_progress(results)
        
        # Generate recommendations
        results["recommendations"] = self._generate_recommendations(results)
        
        return results
    
    def _run_coverage_command(self, command: List[str]) -> Dict[str, Any]:
        """Run a coverage command and capture results"""
        try:
            result = subprocess.run(
                command,
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            return {
                "success": result.returncode == 0,
                "output": result.stdout,
                "error": result.stderr,
                "returncode": result.returncode
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "output": "",
                "error": "Command timed out",
                "returncode": -1
            }
        except Exception as e:
            return {
                "success": False,
                "output": "",
                "error": str(e),
                "returncode": -1
            }
    
    def _parse_coverage_data(self, coverage_data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse coverage data from JSON report"""
        totals = coverage_data.get('totals', {})
        
        return {
            "overall_coverage": totals.get('percent_covered', 0.0),
            "lines_covered": totals.get('covered_lines', 0),
            "lines_total": totals.get('num_statements', 0),
            "lines_missing": totals.get('missing_lines', 0),
            "branches_covered": totals.get('covered_branches', 0),
            "branches_total": totals.get('num_branches', 0)
        }
    
    def _analyze_file_coverage(self) -> Dict[str, Any]:
        """Analyze coverage for individual files"""
        file_coverage = {}
        
        # Look for XML coverage reports
        xml_files = [
            "coverage.xml",
            "unit-coverage.xml", 
            "integration-coverage.xml",
            "security-coverage.xml"
        ]
        
        for xml_file in xml_files:
            xml_path = self.project_root / xml_file
            if xml_path.exists():
                try:
                    tree = ET.parse(xml_path)
                    root = tree.getroot()
                    
                    for package in root.findall('.//package'):
                        for class_elem in package.findall('classes/class'):
                            filename = class_elem.get('filename', '')
                            if filename and filename.startswith('src/'):
                                line_rate = float(class_elem.get('line-rate', 0))
                                branch_rate = float(class_elem.get('branch-rate', 0))
                                
                                file_coverage[filename] = {
                                    "line_coverage": line_rate * 100,
                                    "branch_coverage": branch_rate * 100,
                                    "combined_coverage": (line_rate + branch_rate) / 2 * 100
                                }
                except ET.ParseError:
                    print(f"⚠️ Warning: Could not parse {xml_file}")
        
        return file_coverage
    
    def _calculate_target_progress(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate progress toward coverage targets"""
        targets = {
            "overall": 95.0,
            "video_processing": 95.0,
            "ai_orchestration": 95.0,
            "security_modules": 98.0,
            "api_endpoints": 90.0
        }
        
        current_coverage = results.get("overall_coverage", 0.0)
        
        progress = {}
        for target_name, target_value in targets.items():
            progress[target_name] = {
                "target": target_value,
                "current": current_coverage if target_name == "overall" else 0.0,
                "progress_percent": (current_coverage / target_value * 100) if target_value > 0 else 0,
                "remaining": max(0, target_value - current_coverage)
            }
        
        return progress
    
    def _generate_recommendations(self, results: Dict[str, Any]) -> List[str]:
        """Generate recommendations to improve coverage"""
        recommendations = []
        overall_coverage = results.get("overall_coverage", 0.0)
        
        if overall_coverage < 50:
            recommendations.append("🚨 CRITICAL: Coverage is below 50%. Focus on basic unit tests for core modules.")
        elif overall_coverage < 80:
            recommendations.append("⚠️ Coverage is below 80%. Add unit tests for uncovered functions and classes.")
        elif overall_coverage < 95:
            recommendations.append("📈 Good progress! Focus on edge cases and error handling to reach 95% target.")
        else:
            recommendations.append("🎉 Excellent coverage! Maintain quality with integration and performance tests.")
        
        # Analyze file coverage for specific recommendations
        file_coverage = results.get("file_coverage", {})
        low_coverage_files = [
            filename for filename, coverage in file_coverage.items()
            if coverage.get("combined_coverage", 0) < 70
        ]
        
        if low_coverage_files:
            recommendations.append(
                f"🎯 Priority files needing coverage: {', '.join(low_coverage_files[:5])}"
            )
        
        # Module-specific recommendations
        if "video_processing" in str(low_coverage_files):
            recommendations.append("📹 Add video processing pipeline tests (upload, conversion, analysis)")
        
        if "ai_ml" in str(low_coverage_files) or "orchestration" in str(low_coverage_files):
            recommendations.append("🤖 Add AI orchestration tests (model loading, inference, resource management)")
        
        if "security" in str(low_coverage_files):
            recommendations.append("🔒 Add security tests (input validation, authentication, authorization)")
        
        if "api" in str(low_coverage_files):
            recommendations.append("🌐 Add API integration tests (endpoints, error handling, authentication)")
        
        return recommendations
    
    def generate_html_report(self, results: Dict[str, Any]) -> str:
        """Generate HTML coverage report"""
        html_path = self.reports_dir / f"coverage-report-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}.html"
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Auriel AI Test Coverage Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background: #2c3e50; color: white; padding: 20px; margin-bottom: 20px; }}
                .metric {{ display: inline-block; margin: 10px; padding: 15px; border-radius: 5px; }}
                .excellent {{ background: #27ae60; color: white; }}
                .good {{ background: #f39c12; color: white; }}
                .poor {{ background: #e74c3c; color: white; }}
                .recommendation {{ background: #ecf0f1; padding: 10px; margin: 5px 0; border-left: 4px solid #3498db; }}
                table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                th, td {{ padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }}
                th {{ background: #34495e; color: white; }}
                .progress-bar {{ width: 100%; height: 20px; background: #ecf0f1; border-radius: 10px; }}
                .progress-fill {{ height: 100%; background: #3498db; border-radius: 10px; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>🎯 Auriel AI Test Coverage Report</h1>
                <p>Generated: {results['timestamp']}</p>
            </div>
            
            <div class="metrics">
                <div class="metric {'excellent' if results.get('overall_coverage', 0) >= 90 else 'good' if results.get('overall_coverage', 0) >= 70 else 'poor'}">
                    <h3>Overall Coverage</h3>
                    <h2>{results.get('overall_coverage', 0):.1f}%</h2>
                </div>
                <div class="metric">
                    <h3>Lines Covered</h3>
                    <h2>{results.get('lines_covered', 0)}</h2>
                </div>
                <div class="metric">
                    <h3>Total Lines</h3>
                    <h2>{results.get('lines_total', 0)}</h2>
                </div>
            </div>
            
            <h2>📊 Target Progress</h2>
            <table>
                <tr><th>Category</th><th>Target</th><th>Current</th><th>Progress</th></tr>
                {''.join([
                    f"<tr><td>{name.replace('_', ' ').title()}</td><td>{data['target']:.1f}%</td><td>{data['current']:.1f}%</td><td><div class='progress-bar'><div class='progress-fill' style='width: {min(100, data['progress_percent']):.0f}%'></div></div></td></tr>"
                    for name, data in results.get('target_progress', {}).items()
                ])}
            </table>
            
            <h2>📋 Recommendations</h2>
            {''.join([f"<div class='recommendation'>{rec}</div>" for rec in results.get('recommendations', [])])}
            
            <h2>📁 File Coverage Details</h2>
            <table>
                <tr><th>File</th><th>Line Coverage</th><th>Branch Coverage</th><th>Combined</th></tr>
                {''.join([
                    f"<tr><td>{filename}</td><td>{data.get('line_coverage', 0):.1f}%</td><td>{data.get('branch_coverage', 0):.1f}%</td><td>{data.get('combined_coverage', 0):.1f}%</td></tr>"
                    for filename, data in results.get('file_coverage', {}).items()
                ])}
            </table>
        </body>
        </html>
        """
        
        with open(html_path, 'w') as f:
            f.write(html_content)
        
        return str(html_path)
    
    def save_json_report(self, results: Dict[str, Any]) -> str:
        """Save results as JSON report"""
        json_path = self.reports_dir / f"coverage-data-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
        
        with open(json_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        return str(json_path)
    
    def print_summary(self, results: Dict[str, Any]):
        """Print coverage summary to console"""
        print("\n" + "="*60)
        print("🎯 AURIEL AI TEST COVERAGE SUMMARY")
        print("="*60)
        
        overall = results.get('overall_coverage', 0.0)
        print(f"📊 Overall Coverage: {overall:.1f}%")
        
        if overall >= 95:
            print("🎉 EXCELLENT: Coverage target achieved!")
        elif overall >= 80:
            print("📈 GOOD: Making strong progress toward target")
        elif overall >= 50:
            print("⚠️ MODERATE: Significant work needed")
        else:
            print("🚨 CRITICAL: Immediate attention required")
        
        print(f"📏 Lines Covered: {results.get('lines_covered', 0):,} / {results.get('lines_total', 0):,}")
        
        # Target progress
        print("\n📈 TARGET PROGRESS:")
        for name, data in results.get('target_progress', {}).items():
            progress = data.get('progress_percent', 0)
            print(f"  {name.replace('_', ' ').title()}: {progress:.1f}% ({data.get('current', 0):.1f}% / {data.get('target', 0):.1f}%)")
        
        # Top recommendations
        print(f"\n💡 TOP RECOMMENDATIONS:")
        for i, rec in enumerate(results.get('recommendations', [])[:3], 1):
            print(f"  {i}. {rec}")
        
        print("\n" + "="*60)


def main():
    """Main function"""
    if len(sys.argv) > 1:
        project_root = sys.argv[1]
    else:
        project_root = None
    
    generator = CoverageReportGenerator(project_root)
    
    try:
        print("🚀 Starting comprehensive coverage analysis...")
        results = generator.run_coverage_analysis()
        
        # Generate reports
        html_path = generator.generate_html_report(results)
        json_path = generator.save_json_report(results)
        
        # Print summary
        generator.print_summary(results)
        
        print(f"\n📄 Reports generated:")
        print(f"  HTML: {html_path}")
        print(f"  JSON: {json_path}")
        
        # Exit with non-zero if coverage is below threshold
        if results.get('overall_coverage', 0) < 80:
            print("\n❌ Coverage below 80% threshold")
            sys.exit(1)
        else:
            print("\n✅ Coverage meets minimum threshold")
            sys.exit(0)
            
    except KeyboardInterrupt:
        print("\n⚠️ Coverage analysis interrupted")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Coverage analysis failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()