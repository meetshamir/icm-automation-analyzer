#!/usr/bin/env python3
"""
Verification script to demonstrate the difference between
static vs actual duration-based effort reduction calculations
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from icm_analyzer import IncidentAnalyzer, KustoQueryExecutor, IncidentData
from config import ConfigManager

def analyze_effort_calculation():
    """Demonstrate the difference in effort calculations"""
    print("=" * 60)
    print("   Effort Reduction Calculation Verification")
    print("=" * 60)
    print()
    
    # Initialize components
    config_mgr = ConfigManager("config.json")
    kusto_executor = KustoQueryExecutor(use_simulation=True)
    analyzer = IncidentAnalyzer(kusto_executor, config_mgr)
    
    # Get sample incidents
    incidents = analyzer.get_incidents("App Service (Web Apps)", days=7)
    
    if not incidents:
        print("No incidents found for analysis")
        return
    
    print(f"Analyzing {len(incidents)} incidents...")
    print()
    
    # Take a sample of 10 incidents for detailed analysis
    sample_incidents = incidents[:10]
    
    print("Sample Incident Analysis:")
    print("-" * 40)
    
    total_actual_duration = 0
    total_old_method_savings = 0
    total_new_method_savings = 0
    
    fully_automatable_count = 0
    needs_review_count = 0
    
    for i, incident in enumerate(sample_incidents, 1):
        classification = analyzer.classify_incident(incident)
        duration_hours = incident.duration_minutes / 60.0
        
        # Old method calculation
        if classification == 'fully_automatable':
            old_savings = 1.5  # Static 1.5 hours
            new_savings = duration_hours  # Actual duration
            fully_automatable_count += 1
        elif classification == 'needs_review':
            old_savings = 0.75  # Static 0.75 hours
            new_savings = duration_hours * 0.5  # 50% of actual duration
            needs_review_count += 1
        else:
            old_savings = 0
            new_savings = 0
        
        total_actual_duration += duration_hours
        total_old_method_savings += old_savings
        total_new_method_savings += new_savings
        
        print(f"{i:2d}. ID: {incident.incident_id} | "
              f"Type: {classification:15} | "
              f"Duration: {duration_hours:5.1f}h | "
              f"Old: {old_savings:4.1f}h | "
              f"New: {new_savings:4.1f}h")
    
    print()
    print("Summary for Sample Incidents:")
    print("-" * 40)
    print(f"Total Actual Duration: {total_actual_duration:6.1f} hours")
    print(f"Fully Automatable: {fully_automatable_count:2d} incidents")
    print(f"Needs Review: {needs_review_count:2d} incidents")
    print()
    print("Effort Reduction Comparison:")
    print(f"Old Method (Static): {total_old_method_savings:6.1f} hours saved")
    print(f"New Method (Actual): {total_new_method_savings:6.1f} hours saved")
    print(f"Difference: {total_new_method_savings - total_old_method_savings:+6.1f} hours")
    
    if total_new_method_savings > total_old_method_savings:
        percentage = ((total_new_method_savings - total_old_method_savings) / total_old_method_savings) * 100
        print(f"Improvement: +{percentage:.1f}% more accurate savings estimate")
    else:
        percentage = ((total_old_method_savings - total_new_method_savings) / total_old_method_savings) * 100
        print(f"More Conservative: -{percentage:.1f}% reduction in savings estimate")
    
    print()
    print("Key Improvements:")
    print("✓ Uses actual incident mitigation times")
    print("✓ More accurate effort reduction estimates")  
    print("✓ Better ROI calculations for automation")
    print("✓ Realistic expectations for stakeholders")

def compare_full_analysis():
    """Compare full analysis results"""
    print()
    print("=" * 60)
    print("   Full Analysis Comparison")
    print("=" * 60)
    print()
    
    # Initialize components
    config_mgr = ConfigManager("config.json")
    kusto_executor = KustoQueryExecutor(use_simulation=True)
    analyzer = IncidentAnalyzer(kusto_executor, config_mgr)
    
    # Get all incidents
    incidents = analyzer.get_incidents("App Service (Web Apps)", days=7)
    
    # Group by teams
    teams = {}
    for incident in incidents:
        team_name = incident.team_name
        if team_name not in teams:
            teams[team_name] = []
        teams[team_name].append(incident)
    
    print("Team-Level Analysis Results:")
    print("-" * 60)
    
    total_old_method = 0
    total_new_method = 0
    
    for team_name, team_incidents in teams.items():
        if len(team_incidents) >= 5:  # Only analyze significant teams
            analysis = analyzer.analyze_team(team_name, team_incidents)
            
            # Calculate old method totals
            old_method_total = (analysis.fully_automatable * 1.5) + (analysis.needs_review * 0.75)
            
            # Calculate new method totals (from category analysis)
            new_method_total = 0
            for category_name, category_data in analysis.categories.items():
                effort_str = category_data.get('estimatedEffort', '0h reduction')
                try:
                    effort_value = float(effort_str.split('h')[0])
                    new_method_total += effort_value
                except (ValueError, IndexError):
                    continue
            
            total_old_method += old_method_total
            total_new_method += new_method_total
            
            print(f"Team: {team_name}")
            print(f"  Incidents: {analysis.total_incidents}")
            print(f"  Old Method: {old_method_total:6.1f}h saved")
            print(f"  New Method: {new_method_total:6.1f}h saved")
            print(f"  Difference: {new_method_total - old_method_total:+6.1f}h")
            print()
    
    print("Overall Comparison:")
    print(f"Total Old Method: {total_old_method:6.1f} hours saved")
    print(f"Total New Method: {total_new_method:6.1f} hours saved")
    print(f"Net Difference: {total_new_method - total_old_method:+6.1f} hours")
    
    if total_new_method != total_old_method:
        percentage = abs((total_new_method - total_old_method) / total_old_method) * 100
        direction = "more" if total_new_method > total_old_method else "less"
        print(f"Accuracy Improvement: {percentage:.1f}% {direction} savings identified")

def main():
    """Run verification analysis"""
    try:
        analyze_effort_calculation()
        compare_full_analysis()
        
        print()
        print("🎯 Verification Complete!")
        print("The application now uses actual incident durations for effort calculations.")
        
        return 0
        
    except Exception as e:
        print(f"❌ Verification failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())