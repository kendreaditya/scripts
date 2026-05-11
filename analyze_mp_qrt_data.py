#!/usr/bin/env python3
"""
MP QRT Table Output Analyzer
Analyzes Proxy Consolidated Cap3 Rollup Ads Score data with weighted scoring
combining impression volume and 17 Action performance.
"""

import pandas as pd
import re
import numpy as np
from typing import Dict, List, Tuple
import argparse
from pathlib import Path


class MPQRTAnalyzer:
    def __init__(self, csv_path: str):
        """Initialize the analyzer with CSV file path."""
        self.csv_path = Path(csv_path)
        self.raw_data = None
        self.parsed_data = []
        
    def load_csv(self) -> pd.DataFrame:
        """Load and return the CSV file."""
        try:
            self.raw_data = pd.read_csv(self.csv_path)
            print(f"✅ Successfully loaded CSV with {len(self.raw_data)} rows")
            return self.raw_data
        except Exception as e:
            print(f"❌ Error loading CSV: {e}")
            return None
    
    def extract_proxy_consolidated_data(self) -> List[Dict]:
        """Extract data from Proxy Consolidated Cap3 Rollup section."""
        if self.raw_data is None:
            print("❌ No data loaded. Call load_csv() first.")
            return []
        
        # Find the start of Proxy Consolidated section
        proxy_start_idx = None
        proxy_end_idx = None
        
        for idx, row in self.raw_data.iterrows():
            if pd.notna(row.iloc[0]) and "Proxy Consolidated Cap3 Rollup Ads Score with fixed subsidy" in str(row.iloc[0]):
                proxy_start_idx = idx + 1  # Skip the header row
                print(f"✅ Found Proxy Consolidated section starting at row {proxy_start_idx}")
                break
        
        if proxy_start_idx is None:
            print("❌ Could not find Proxy Consolidated section")
            return []
        
        # Find the end of the section (next major breakdown)
        for idx in range(proxy_start_idx, len(self.raw_data)):
            if pd.notna(self.raw_data.iloc[idx, 0]) and "Breakdown" in str(self.raw_data.iloc[idx, 0]):
                if "Proxy Consolidated Cap3 Rollup Ads ScoreBreakdown" not in str(self.raw_data.iloc[idx, 0]):
                    proxy_end_idx = idx
                    break
        
        if proxy_end_idx is None:
            proxy_end_idx = len(self.raw_data)
        
        print(f"✅ Processing rows {proxy_start_idx} to {proxy_end_idx}")
        
        # Extract data from this section
        parsed_data = []
        
        for idx in range(proxy_start_idx, proxy_end_idx):
            row = self.raw_data.iloc[idx]
            
            # Skip empty rows or breakdown headers
            if pd.isna(row.iloc[0]) or "Breakdown" in str(row.iloc[0]) or str(row.iloc[0]).strip() == "":
                continue
            
            surface_name = str(row.iloc[0]).strip()
            
            # Skip 'Unspecified' entries
            if "Unspecified" in surface_name:
                continue
            
            try:
                # Parse 17 Action column (column index 4, which is "17Action")
                action_17_raw = str(row.iloc[4]) if len(row) > 4 else "N/A"
                
                # Extract percentage and impression weight from 17 Action
                impression_weight, performance_pct = self.parse_action_data(action_17_raw)
                
                if impression_weight > 0:  # Only include entries with valid data
                    parsed_data.append({
                        'surface': surface_name,
                        'impression_weight': impression_weight,
                        'performance_17_action': performance_pct,
                        'raw_17_action': action_17_raw
                    })
                    
            except Exception as e:
                print(f"⚠️ Error parsing row {idx} ({surface_name}): {e}")
                continue
        
        self.parsed_data = parsed_data
        print(f"✅ Successfully parsed {len(parsed_data)} surface entries")
        return parsed_data
    
    def parse_action_data(self, raw_data: str) -> Tuple[float, float]:
        """Parse raw action data to extract impression weight and performance percentage."""
        if pd.isna(raw_data) or str(raw_data).strip() in ["N/A", "No data", ""]:
            return 0.0, 0.0
        
        # Pattern to match: percentage[confidence_interval]weight↓ change
        # Example: "83.43%[64.82%, 102.25%]143.4240↓ -200.4071"
        pattern = r'(\d+\.?\d*)%\[[\d\.\s,%]+\](\d+\.?\d+)'
        
        match = re.search(pattern, str(raw_data))
        if match:
            performance_pct = float(match.group(1))
            impression_weight = float(match.group(2))
            return impression_weight, performance_pct
        
        # Fallback pattern for simpler cases
        simple_pattern = r'(\d+\.?\d*)%.*?(\d+\.?\d+)'
        simple_match = re.search(simple_pattern, str(raw_data))
        if simple_match:
            performance_pct = float(simple_match.group(1))
            # Try to find number after the percentage
            weight_pattern = r'\](\d+\.?\d+)'
            weight_match = re.search(weight_pattern, str(raw_data))
            if weight_match:
                impression_weight = float(weight_match.group(1))
                return impression_weight, performance_pct
        
        return 0.0, 0.0
    
    def calculate_weighted_scores(self, impression_weight_factor: float = 0.4, performance_weight_factor: float = 0.6) -> List[Dict]:
        """
        Calculate weighted scores combining impression volume and performance.
        
        Args:
            impression_weight_factor: How much to weight impression volume (0-1)
            performance_weight_factor: How much to weight performance (0-1)
            
        Returns:
            List of dictionaries with calculated scores
        """
        if not self.parsed_data:
            print("❌ No parsed data available. Run extract_proxy_consolidated_data() first.")
            return []
        
        # Normalize impression weights (0-1 scale)
        max_impressions = max(item['impression_weight'] for item in self.parsed_data)
        min_impressions = min(item['impression_weight'] for item in self.parsed_data)
        
        # Normalize performance (center around 100%, with worse performance getting lower scores)
        performances = [item['performance_17_action'] for item in self.parsed_data]
        
        scored_data = []
        
        for item in self.parsed_data:
            # Normalize impression weight (0-1)
            if max_impressions > min_impressions:
                normalized_impressions = (item['impression_weight'] - min_impressions) / (max_impressions - min_impressions)
            else:
                normalized_impressions = 1.0
            
            # Normalize performance (center around 100%)
            # Performance score: higher percentage = higher score, but also penalize severe underperformance
            performance_score = min(item['performance_17_action'] / 100.0, 1.5)  # Cap at 150%
            
            # Calculate weighted composite score
            composite_score = (impression_weight_factor * normalized_impressions + 
                             performance_weight_factor * performance_score)
            
            # Calculate impact score (impression weight * performance deviation from 100%)
            performance_impact = item['impression_weight'] * (item['performance_17_action'] / 100.0)
            
            scored_item = {
                **item,
                'normalized_impressions': normalized_impressions,
                'performance_score': performance_score,
                'composite_score': composite_score,
                'performance_impact': performance_impact
            }
            
            scored_data.append(scored_item)
        
        return scored_data
    
    def generate_performance_status(self, performance_pct: float) -> Tuple[str, str]:
        """Generate performance status and emoji based on percentage."""
        if performance_pct >= 120:
            return "🚀 Exceptional Performance", "exceptional"
        elif performance_pct >= 110:
            return "✅ Strong Performance", "strong"
        elif performance_pct >= 100:
            return "✅ Good Performance", "good"
        elif performance_pct >= 95:
            return "⚠️ Slight Underperformance", "slight_under"
        elif performance_pct >= 80:
            return "⚠️ Underperformance", "under"
        elif performance_pct >= 60:
            return "🔴 Significant Underperformance", "significant_under"
        else:
            return "🔴 **Severe Underperformance**", "severe_under"
    
    def generate_markdown_report(self, output_path: str = None) -> str:
        """Generate comprehensive markdown report."""
        if not self.parsed_data:
            return "❌ No data to generate report"
        
        # Calculate weighted scores
        scored_data = self.calculate_weighted_scores()
        
        # Sort by composite score (descending)
        scored_data.sort(key=lambda x: x['composite_score'], reverse=True)
        
        # Generate markdown
        markdown = []
        markdown.append("# MP QRT Analysis: Proxy Consolidated Cap3 Rollup Ads Score")
        markdown.append("## Weighted Ranking (Impression Volume + 17 Action Performance)")
        markdown.append("")
        markdown.append("*Ranking combines impression weight (40%) and performance (60%) for optimal prioritization*")
        markdown.append("")
        
        # Table header
        markdown.append("| Rank | Surface | Impressions | 17 Action | Status | Composite Score | Impact Score |")
        markdown.append("|------|---------|-------------|-----------|--------|----------------|--------------|")
        
        # Table rows
        for i, item in enumerate(scored_data, 1):
            status, _ = self.generate_performance_status(item['performance_17_action'])
            
            # Format numbers
            impressions_fmt = f"{item['impression_weight']:,.1f}"
            performance_fmt = f"**{item['performance_17_action']:.2f}%**"
            composite_fmt = f"{item['composite_score']:.3f}"
            impact_fmt = f"{item['performance_impact']:,.0f}"
            
            markdown.append(f"| {i} | {item['surface']} | {impressions_fmt} | {performance_fmt} | {status} | {composite_fmt} | {impact_fmt} |")
        
        # Add analysis sections
        markdown.append("")
        markdown.append("## Priority Analysis")
        markdown.append("")
        
        # Top performers by composite score
        markdown.append("### 🏆 Top Opportunities (High Impact + Good Performance)")
        top_performers = scored_data[:5]
        for i, item in enumerate(top_performers, 1):
            status, _ = self.generate_performance_status(item['performance_17_action'])
            markdown.append(f"{i}. **{item['surface']}**: {item['performance_17_action']:.1f}% performance, {item['impression_weight']:,.0f} impressions")
        
        markdown.append("")
        
        # Worst performers needing attention
        markdown.append("### 🚨 Critical Issues (High Impact + Poor Performance)")
        critical_issues = [item for item in scored_data if item['performance_17_action'] < 80 and item['impression_weight'] > 1000]
        critical_issues.sort(key=lambda x: x['impression_weight'], reverse=True)
        
        for i, item in enumerate(critical_issues[:5], 1):
            impact_loss = item['impression_weight'] * (1 - item['performance_17_action'] / 100)
            markdown.append(f"{i}. **{item['surface']}**: {item['performance_17_action']:.1f}% performance, {item['impression_weight']:,.0f} impressions (Impact Loss: {impact_loss:,.0f})")
        
        markdown.append("")
        
        # High volume analysis
        markdown.append("### 📊 High-Volume Surface Analysis")
        high_volume = [item for item in scored_data if item['impression_weight'] > 10000]
        high_volume.sort(key=lambda x: x['impression_weight'], reverse=True)
        
        markdown.append("| Surface | Impressions | Performance | Impact Score |")
        markdown.append("|---------|-------------|-------------|--------------|")
        
        for item in high_volume[:10]:
            impressions_fmt = f"{item['impression_weight']:,.0f}"
            performance_fmt = f"{item['performance_17_action']:.1f}%"
            impact_fmt = f"{item['performance_impact']:,.0f}"
            markdown.append(f"| {item['surface']} | {impressions_fmt} | {performance_fmt} | {impact_fmt} |")
        
        markdown.append("")
        
        # Summary statistics
        markdown.append("## Summary Statistics")
        markdown.append("")
        
        total_impressions = sum(item['impression_weight'] for item in scored_data)
        avg_performance = np.mean([item['performance_17_action'] for item in scored_data])
        weighted_avg_performance = sum(item['impression_weight'] * item['performance_17_action'] for item in scored_data) / total_impressions
        
        markdown.append(f"- **Total Impression Weight**: {total_impressions:,.0f}")
        markdown.append(f"- **Average Performance**: {avg_performance:.2f}%")
        markdown.append(f"- **Weighted Average Performance**: {weighted_avg_performance:.2f}%")
        markdown.append(f"- **Surfaces Analyzed**: {len(scored_data)}")
        
        # Performance distribution
        severe_under = len([x for x in scored_data if x['performance_17_action'] < 60])
        significant_under = len([x for x in scored_data if 60 <= x['performance_17_action'] < 80])
        under = len([x for x in scored_data if 80 <= x['performance_17_action'] < 95])
        good = len([x for x in scored_data if 95 <= x['performance_17_action'] < 110])
        strong = len([x for x in scored_data if x['performance_17_action'] >= 110])
        
        markdown.append("")
        markdown.append("### Performance Distribution")
        markdown.append(f"- 🔴 **Severe Underperformance** (<60%): {severe_under} surfaces")
        markdown.append(f"- 🔴 **Significant Underperformance** (60-80%): {significant_under} surfaces")
        markdown.append(f"- ⚠️ **Underperformance** (80-95%): {under} surfaces")
        markdown.append(f"- ✅ **Good Performance** (95-110%): {good} surfaces")
        markdown.append(f"- 🚀 **Strong Performance** (>110%): {strong} surfaces")
        
        report_text = "\n".join(markdown)
        
        # Save to file if path provided
        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(report_text)
            print(f"✅ Report saved to {output_path}")
        
        return report_text


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(description='Analyze MP QRT Table Output CSV')
    parser.add_argument('csv_path', help='Path to the CSV file')
    parser.add_argument('-o', '--output', help='Output markdown file path', 
                       default='mp_qrt_analysis_report.md')
    parser.add_argument('--impression-weight', type=float, default=0.4,
                       help='Weight for impression volume in composite score (0-1)')
    parser.add_argument('--performance-weight', type=float, default=0.6,
                       help='Weight for performance in composite score (0-1)')
    
    args = parser.parse_args()
    
    # Validate weights
    if abs(args.impression_weight + args.performance_weight - 1.0) > 0.01:
        print("⚠️ Warning: Impression weight and performance weight should sum to 1.0")
    
    # Initialize analyzer
    analyzer = MPQRTAnalyzer(args.csv_path)
    
    # Load and process data
    print("🔄 Loading CSV data...")
    if analyzer.load_csv() is None:
        return
    
    print("🔄 Extracting Proxy Consolidated data...")
    data = analyzer.extract_proxy_consolidated_data()
    
    if not data:
        print("❌ No data extracted. Check the CSV format.")
        return
    
    print("🔄 Generating report...")
    report = analyzer.generate_markdown_report(args.output)
    
    print("✅ Analysis complete!")
    print(f"📊 Analyzed {len(data)} surfaces")
    print(f"📄 Report saved to: {args.output}")


if __name__ == "__main__":
    main()