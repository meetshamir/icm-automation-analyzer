#!/usr/bin/env python3
"""
IcM Automation Analyzer V2 - Main Script

Generates automation opportunity reports for IcM incidents by analyzing data from Azure Table Storage.
Creates an HTML report showing tenant, team, and category-level automation potential.

Usage:
    python icm_analyzer_v2.py --tenant <TenantName> [--team <TeamName>] [--limit <N>]
"""

import argparse
import json
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from collections import defaultdict

from table_storage_repository import TableStorageIncidentRepository
from azure_openai_analyzer import AzureOpenAIAnalyzer
from config import get_config
from report_generator_v2 import ReportGenerator


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class IcMAutomationAnalyzerV2:
    """Main analyzer class for V2"""
    
    def __init__(self, tenant_name: str, team_name: Optional[str] = None, limit: Optional[int] = None, days: Optional[int] = None):
        self.tenant_name = tenant_name
        self.team_name = team_name
        self.limit = limit
        self.days = days
        
        # Initialize components
        config = get_config()
        self.repository = TableStorageIncidentRepository(
            account_url="https://icmsummarystorage.table.core.windows.net/",
            table_name="IcMAutomationAnalysis",
            enable_logging=True
        )
        self.ai_analyzer = AzureOpenAIAnalyzer(config.get_azure_openai_config())
        self.report_generator = ReportGenerator()
        
        logger.info(f"Initialized analyzer for tenant: {tenant_name}")
        if team_name:
            logger.info(f"Filtering for team: {team_name}")
        if limit:
            logger.info(f"Limiting results to: {limit} incidents")
        if days:
            logger.info(f"Filtering incidents from last {days} days")
    
    def fetch_incidents(self) -> List[Dict[str, Any]]:
        """Fetch incidents from Table Storage"""
        logger.info(f"Fetching incidents for tenant: {self.tenant_name}")
        
        try:
            incidents = self.repository.fetch_incidents(
                tenant_name=self.tenant_name,
                limit=self.limit,
                days=self.days
            )
            
            logger.info(f"Retrieved {len(incidents)} total incidents")
            
            # Filter by team if specified
            if self.team_name:
                incidents = [inc for inc in incidents if inc.get('OwningTeamName') == self.team_name]
                logger.info(f"Filtered to {len(incidents)} incidents for team {self.team_name}")
            
            return incidents
            
        except Exception as e:
            logger.error(f"Error fetching incidents: {e}")
            raise
    
    def organize_by_team(self, incidents: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """Organize incidents by team"""
        teams = defaultdict(list)
        
        for incident in incidents:
            team_name = incident.get('OwningTeamName', 'Unknown Team')
            teams[team_name].append(incident)
        
        logger.info(f"\n📊 TEAM ORGANIZATION:")
        for team_name, team_incidents in teams.items():
            manual_count = sum(1 for inc in team_incidents if inc.get('WasManuallyHandled', False))
            automated_count = sum(1 for inc in team_incidents if inc.get('WasAutomated', False))
            logger.info(f"   {team_name}: {len(team_incidents)} incidents ({manual_count} manual, {automated_count} automated)")
        
        logger.info(f"Organized incidents into {len(teams)} teams")
        return dict(teams)
    
    def calculate_incident_metrics(self, incidents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate summary metrics for incidents"""
        total_incidents = len(incidents)
        
        # Count by kind - mutually exclusive categories (priority: Noise > Automated > Manual)
        # Noise takes priority (even if also automated or manual)
        noise_count = sum(1 for inc in incidents if inc.get('IsNoise', False))
        
        # Automated: not noise AND was automated AND not manually handled
        automated_count = sum(1 for inc in incidents 
                            if not inc.get('IsNoise', False)
                            and inc.get('WasAutomated', False) 
                            and not inc.get('WasManuallyHandled', False))
        
        # Manual: not noise AND was manually handled
        manual_count = sum(1 for inc in incidents 
                         if not inc.get('IsNoise', False)
                         and inc.get('WasManuallyHandled', False))
        
        # Count incidents automated by SRE Agent (informational, can overlap with automated category)
        sre_agent_count = sum(1 for inc in incidents if inc.get('AutomatedBySREAgent', False))
        
        logger.info(f"\n📊 INCIDENT BREAKDOWN (mutually exclusive):")
        logger.info(f"   Total: {total_incidents}")
        logger.info(f"   Noise: {noise_count}")
        logger.info(f"   Automated: {automated_count}")
        logger.info(f"   Manual: {manual_count}")
        logger.info(f"   Sum: {noise_count + automated_count + manual_count}")
        logger.info(f"   SRE Agent: {sre_agent_count} (informational)")
        
        # Calculate totals
        total_human_effort = sum(inc.get('HumanEffortHours', 0) or 0 for inc in incidents)
        total_duration = sum(inc.get('DurationMinutes', 0) or 0 for inc in incidents)
        avg_ttm = (total_duration / total_incidents / 60) if total_incidents > 0 else 0
        
        # Filter for manual incidents only - automation opportunity only applies to manual incidents
        manual_incidents = [inc for inc in incidents if inc.get('WasManuallyHandled', False)]
        
        # Calculate automation opportunity (ONLY from manual incidents)
        # Debug: Log the first few manual incidents to see actual field values
        if manual_incidents:
            logger.info(f"\n🔍 DEBUG - Checking first 5 manual incidents for AutomationPotential values:")
            for inc in manual_incidents[:5]:
                inc_id = inc.get('RowKey', 'N/A')
                can_auto = inc.get('CanBeAutomated', False)
                auto_pot = inc.get('AutomationPotential', 'MISSING')
                logger.info(f"   {inc_id}: CanBeAutomated={can_auto}, AutomationPotential='{auto_pot}' (type: {type(auto_pot).__name__})")
        
        mostly_automatable = sum(1 for inc in manual_incidents 
                                if inc.get('CanBeAutomated', False) 
                                and inc.get('AutomationPotential', '').lower() == 'high')
        
        partially_automatable = sum(1 for inc in manual_incidents 
                                   if inc.get('CanBeAutomated', False) 
                                   and inc.get('AutomationPotential', '').lower() == 'low')
        
        # Debug: Check for incidents that should be partially automatable
        potential_partial = [inc for inc in manual_incidents 
                            if inc.get('CanBeAutomated', False) 
                            and inc.get('AutomationPotential', '').lower() == 'low']
        if potential_partial:
            logger.info(f"\n✅ Found {len(potential_partial)} partially automatable incidents:")
            for inc in potential_partial[:3]:
                logger.info(f"   - {inc.get('RowKey', 'N/A')}: AutomationPotential='{inc.get('AutomationPotential', 'N/A')}'")
        
        human_needed = sum(1 for inc in manual_incidents if not inc.get('CanBeAutomated', False))
        
        automatable_total = mostly_automatable + partially_automatable
        
        # Calculate hours reduction potential (ONLY from manual incidents)
        # For mostly automatable: 75% reduction, for partially: 50% reduction
        mostly_incidents = [inc for inc in manual_incidents 
                          if inc.get('CanBeAutomated', False) 
                          and inc.get('AutomationPotential', '').lower() == 'high']
        partial_incidents = [inc for inc in manual_incidents 
                           if inc.get('CanBeAutomated', False) 
                           and inc.get('AutomationPotential', '').lower() == 'low']
        
        mostly_effort = sum(inc.get('HumanEffortHours', 0) or 0 for inc in mostly_incidents)
        partial_effort = sum(inc.get('HumanEffortHours', 0) or 0 for inc in partial_incidents)
        
        hours_reduction = (mostly_effort * 0.75) + (partial_effort * 0.50)
        
        logger.info(f"💡 HOURS REDUCTION CALCULATION (from {manual_count} manual incidents):")
        logger.info(f"   Mostly Automatable: {mostly_automatable} incidents, {mostly_effort:.1f}h effort → {mostly_effort * 0.75:.1f}h reduction (75%)")
        logger.info(f"   Partially Automatable: {partially_automatable} incidents, {partial_effort:.1f}h effort → {partial_effort * 0.50:.1f}h reduction (50%)")
        logger.info(f"   Total Possible Reduction: {hours_reduction:.1f}h")
        
        # Calculate automation opportunity score (based on manual incidents)
        if manual_count > 0:
            automatable_pct = (automatable_total / manual_count) * 100
            if automatable_pct >= 70:
                automation_score = 'High'
            elif automatable_pct >= 40:
                automation_score = 'Medium'
            else:
                automation_score = 'Low'
        else:
            automation_score = 'Low'
        
        return {
            'total_incidents': total_incidents,
            'noise': noise_count,
            'automated': automated_count,
            'manual': manual_count,
            'sre_agent': sre_agent_count,
            'total_human_effort': round(total_human_effort, 1),
            'avg_ttm': round(avg_ttm, 1),
            'mostly_automatable': mostly_automatable,
            'partially_automatable': partially_automatable,
            'human_needed': human_needed,
            'automatable_total': automatable_total,
            'automation_score': automation_score,
            'hours_reduction': round(hours_reduction, 1)
        }
    
    def categorize_manual_incidents(self, incidents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Categorize manual incidents using AI and analyze automation potential"""
        # Filter for manual incidents only
        manual_incidents = [inc for inc in incidents if inc.get('WasManuallyHandled', False)]
        
        if not manual_incidents:
            logger.info("No manual incidents found to categorize")
            return []
        
        logger.info(f"Categorizing {len(manual_incidents)} manual incidents using AI")
        
        # Use AI to categorize by title
        categories = self._categorize_by_title(manual_incidents)
        
        # For each category, analyze automation potential
        for category in categories:
            category_incidents = category['incidents']
            
            # Sample up to 10 incidents per category for detailed AI analysis
            sample_incidents = category_incidents[:10]
            
            # Analyze automation potential for this category
            # Pass both full list (for metrics) and sample (for AI)
            automation_analysis = self._analyze_category_automation(
                category['name'],
                category_incidents,  # Full list for accurate metrics
                sample_incidents     # Sample for AI analysis
            )
            
            # Update category with analysis results
            category.update(automation_analysis)
        
        return categories
    
    def _categorize_by_title(self, manual_incidents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Use AI to categorize incidents by title patterns"""
        if not self.ai_analyzer.is_available():
            logger.warning("AI analyzer not available, using fallback categorization")
            return self._fallback_categorization(manual_incidents)
        
        logger.info(f"\n🤖 AI CATEGORIZATION - Processing {len(manual_incidents)} manual incidents")
        
        # Prepare incident titles for AI analysis
        incident_data = []
        for inc in manual_incidents:
            incident_info = {
                'IncidentId': inc.get('RowKey', ''),
                'Title': inc.get('Title', ''),
                'Severity': inc.get('Severity', 3),
                'DurationMinutes': inc.get('DurationMinutes', 0),
                'HumanEffortHours': inc.get('HumanEffortHours', 0)
            }
            incident_data.append(incident_info)
            logger.info(f"   📋 {incident_info['IncidentId']}: {incident_info['Title'][:80]}...")
        
        titles_text = "\n".join([f"{i+1}. {inc['Title']}" for i, inc in enumerate(incident_data)])
        
        prompt = f"""
        Analyze these manual incident titles and group them into 5-8 categories based on similar patterns, root causes, or problem types.
        
        IMPORTANT: Every incident from 1 to {len(manual_incidents)} must be assigned to exactly one category. Do not skip any incidents.
        
        Incident Titles:
        {titles_text}
        
        Return categories as JSON in this format:
        {{
            "categories": [
                {{
                    "name": "Category Name",
                    "description": "Description of the category",
                    "incident_indices": [1, 3, 5]
                }}
            ]
        }}
        
        Focus on grouping by:
        - Similar error types or failure modes
        - Common infrastructure components
        - Related service areas
        - Similar troubleshooting approaches needed
        
        Ensure ALL incidents (1-{len(manual_incidents)}) appear in the incident_indices across all categories.
        """
        
        try:
            response = self.ai_analyzer.client.chat.completions.create(
                model=self.ai_analyzer.config.deployment_name,
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing incident patterns and categorizing them by root cause and problem type."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=2000,
                temperature=0.2
            )
            
            result_text = response.choices[0].message.content
            result_json = json.loads(result_text)
            
            categories = []
            all_categorized_ids = set()
            duplicate_count = 0
            
            for cat_data in result_json.get('categories', []):
                # Get incidents for this category
                category_incidents = []
                for idx in cat_data.get('incident_indices', []):
                    if 1 <= idx <= len(manual_incidents):
                        incident = manual_incidents[idx-1]
                        incident_id = incident.get('RowKey', '')
                        
                        # Track if this incident was already categorized
                        if incident_id in all_categorized_ids:
                            duplicate_count += 1
                            logger.warning(f"   ⚠️ Duplicate: Incident {incident_id} appears in multiple categories")
                        else:
                            all_categorized_ids.add(incident_id)
                        
                        category_incidents.append(incident)
                
                if category_incidents:
                    categories.append({
                        'name': cat_data.get('name', 'Unknown'),
                        'description': cat_data.get('description', ''),
                        'incidents': category_incidents
                    })
            
            # Find uncategorized incidents and add them to "Other Issues"
            uncategorized_incidents = []
            for inc in manual_incidents:
                if inc.get('RowKey', '') not in all_categorized_ids:
                    uncategorized_incidents.append(inc)
                    logger.warning(f"   ⚠️ Uncategorized: {inc.get('RowKey', '')}")
            
            if uncategorized_incidents:
                logger.info(f"   Adding {len(uncategorized_incidents)} uncategorized incidents to 'Other Issues' category")
                # Check if "Other Issues" category already exists
                other_category = next((cat for cat in categories if 'other' in cat['name'].lower()), None)
                if other_category:
                    other_category['incidents'].extend(uncategorized_incidents)
                else:
                    categories.append({
                        'name': 'Other Issues',
                        'description': 'Miscellaneous incidents that don\'t fit other categories',
                        'incidents': uncategorized_incidents
                    })
            
            logger.info(f"\n✅ Created {len(categories)} categories from AI analysis")
            total_categorized = sum(len(cat['incidents']) for cat in categories)
            unique_categorized = len(all_categorized_ids) + len(uncategorized_incidents)
            logger.info(f"   Total incident slots in categories: {total_categorized}")
            logger.info(f"   Unique incidents categorized: {unique_categorized}")
            logger.info(f"   Manual incidents to categorize: {len(manual_incidents)}")
            if duplicate_count > 0:
                logger.warning(f"   ⚠️ {duplicate_count} duplicate assignments detected")
            if unique_categorized < len(manual_incidents):
                logger.warning(f"   ⚠️ {len(manual_incidents) - unique_categorized} incidents STILL not categorized - this is a bug!")
            
            for i, cat in enumerate(categories, 1):
                logger.info(f"   Category {i}: '{cat['name']}' - {len(cat['incidents'])} incidents")
            
            return categories
            
        except Exception as e:
            logger.error(f"Error in AI categorization: {e}")
            return self._fallback_categorization(manual_incidents)
    
    def _analyze_category_automation(self, category_name: str, 
                                    all_incidents: List[Dict[str, Any]],
                                    sample_incidents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze automation potential for a category using existing incident data
        
        Args:
            category_name: Name of the category
            all_incidents: Full list of incidents in the category (for accurate metrics)
            sample_incidents: Sample of incidents (for AI analysis to avoid token limits)
        """
        
        logger.info(f"\n🔍 ANALYZING CATEGORY: '{category_name}' ({len(all_incidents)} total incidents, analyzing {len(sample_incidents)} sample)")
        
        # Calculate metrics from ALL incidents for accuracy
        mostly_automatable = []
        partially_automatable = []
        human_needed = []
        
        tools_used = set()
        reasons_automatable = []
        reasons_partial = []
        reasons_human = []
        
        for inc in all_incidents:
            can_automate = inc.get('CanBeAutomated', False)
            automation_level = inc.get('AutomationPotential', '').lower()
            effort = inc.get('HumanEffortHours', 0) or 0
            inc_id = inc.get('RowKey', 'Unknown')
            
            logger.info(f"   🎫 {inc_id}:")
            logger.info(f"      CanBeAutomated={can_automate}, AutomationPotential={automation_level}, Effort={effort}h")
            
            # Categorize based on existing analysis
            if can_automate and automation_level == 'high':
                mostly_automatable.append(inc)
                logger.info(f"      → ✅ MOSTLY AUTOMATABLE (75% reduction = {effort * 0.75:.1f}h)")
                if inc.get('AutomationReasoning'):
                    reasons_automatable.append(inc['AutomationReasoning'])
                    logger.info(f"      Reason: {inc['AutomationReasoning'][:100]}...")
            elif can_automate and automation_level == 'low':
                partially_automatable.append(inc)
                logger.info(f"      → ⚠️ PARTIALLY AUTOMATABLE (50% reduction = {effort * 0.50:.1f}h)")
                if inc.get('AutomationReasoning'):
                    reasons_partial.append(inc['AutomationReasoning'])
                    logger.info(f"      Reason: {inc['AutomationReasoning'][:100]}...")
            else:
                human_needed.append(inc)
                logger.info(f"      → ❌ HUMAN NEEDED (0% reduction)")
                if inc.get('AutomationReasoning'):
                    reasons_human.append(inc['AutomationReasoning'])
                    logger.info(f"      Reason: {inc['AutomationReasoning'][:100]}...")
            
            # Collect tools used
            if inc.get('AutomationIndicators'):
                indicators = inc['AutomationIndicators']
                if isinstance(indicators, list):
                    tools_used.update(indicators)
                    logger.info(f"      Tools: {', '.join(indicators[:3])}")
        
        # Calculate totals for ALL incidents in category
        logger.info(f"\n💰 CATEGORY METRICS for '{category_name}':")
        logger.info(f"   Total incidents: {len(all_incidents)}")
        logger.info(f"   Mostly automatable: {len(mostly_automatable)}")
        logger.info(f"   Partially automatable: {len(partially_automatable)}")
        logger.info(f"   Human needed: {len(human_needed)}")
        
        total_human_effort = sum(inc.get('HumanEffortHours', 0) or 0 for inc in all_incidents)
        total_duration = sum(inc.get('DurationMinutes', 0) or 0 for inc in all_incidents)
        avg_ttm = (total_duration / len(all_incidents) / 60) if all_incidents else 0
        
        # Calculate hours reduction potential for category
        mostly_effort = sum(inc.get('HumanEffortHours', 0) or 0 for inc in mostly_automatable)
        partial_effort = sum(inc.get('HumanEffortHours', 0) or 0 for inc in partially_automatable)
        hours_reduction = (mostly_effort * 0.75) + (partial_effort * 0.50)
        
        logger.info(f"\n💰 CATEGORY HOURS REDUCTION for '{category_name}':")
        logger.info(f"   Mostly: {len(mostly_automatable)} incidents × {mostly_effort:.1f}h × 75% = {mostly_effort * 0.75:.1f}h")
        logger.info(f"   Partial: {len(partially_automatable)} incidents × {partial_effort:.1f}h × 50% = {partial_effort * 0.50:.1f}h")
        logger.info(f"   Total Reduction: {hours_reduction:.1f}h")
        
        # Determine overall automation opportunity
        total = len(sample_incidents)
        if total == 0:
            automation_opportunity = 'Low'
        else:
            automatable_pct = ((len(mostly_automatable) + len(partially_automatable)) / total) * 100
            if automatable_pct >= 70:
                automation_opportunity = 'High'
            elif automatable_pct >= 40:
                automation_opportunity = 'Medium'
            else:
                automation_opportunity = 'Low'
        
        # Generate AI-powered insights
        automation_insights = self._generate_automation_insights(category_name, sample_incidents)
        tools_scripts_summary = self._generate_tools_summary(category_name, sample_incidents)
        human_effort_summary = self._generate_human_effort_summary(category_name, sample_incidents)
        
        return {
            'total_incidents': len(all_incidents),
            'total_human_effort': round(total_human_effort, 1),
            'avg_ttm': round(avg_ttm, 1),
            'mostly_automatable_count': len(mostly_automatable),
            'partially_automatable_count': len(partially_automatable),
            'human_needed_count': len(human_needed),
            'automation_opportunity': automation_opportunity,
            'hours_reduction': round(hours_reduction, 1),
            'tools_used': list(tools_used),
            'reasons_automatable': reasons_automatable[:3],  # Top 3 reasons
            'reasons_partial': reasons_partial[:3],
            'reasons_human': reasons_human[:3],
            'automation_insights': automation_insights,
            'tools_scripts_summary': tools_scripts_summary,
            'human_effort_summary': human_effort_summary
        }
    
    def _generate_automation_insights(self, category_name: str, incidents: List[Dict[str, Any]]) -> str:
        """Generate AI-powered automation insights from CanBeAutomatedReasoning and WasManuallyHandledReason"""
        if not self.ai_analyzer.is_available():
            return "AI analysis not available"
        
        # Collect reasoning data
        automation_reasons = []
        manual_reasons = []
        
        for inc in incidents:
            if inc.get('CanBeAutomatedReasoning'):
                automation_reasons.append(inc['CanBeAutomatedReasoning'])
            if inc.get('WasManuallyHandledReason'):
                manual_reasons.append(inc['WasManuallyHandledReason'])
        
        if not automation_reasons and not manual_reasons:
            return "No automation reasoning data available"
        
        # Prepare data for AI
        reasons_text = ""
        if automation_reasons:
            reasons_text += "Automation Reasoning:\n" + "\n".join([f"- {r}" for r in automation_reasons[:5]])
        if manual_reasons:
            reasons_text += "\n\nManual Handling Reasons:\n" + "\n".join([f"- {r}" for r in manual_reasons[:5]])
        
        prompt = f"""Analyze the automation potential for incidents in category '{category_name}'.
        
{reasons_text}

Provide a concise 2-3 sentence summary explaining:
1. Why these incidents can or cannot be automated
2. Key patterns or blockers
3. Recommendations for automation

Keep it actionable and specific."""

        try:
            response = self.ai_analyzer.analyze_text(prompt)
            logger.info(f"   🤖 Generated automation insights for '{category_name}'")
            return response.strip()
        except Exception as e:
            logger.warning(f"Failed to generate automation insights: {e}")
            return "Unable to generate insights"
    
    def _generate_tools_summary(self, category_name: str, incidents: List[Dict[str, Any]]) -> str:
        """Generate AI-powered summary of tools and scripts from ActionsPerformed"""
        if not self.ai_analyzer.is_available():
            return "AI analysis not available"
        
        # Collect actions performed
        actions = []
        for inc in incidents:
            if inc.get('ActionsPerformed'):
                actions.append(inc['ActionsPerformed'])
        
        if not actions:
            return "No actions data available"
        
        actions_text = "\n".join([f"- {a}" for a in actions[:10]])
        
        prompt = f"""Summarize the tools and scripts used to resolve incidents in category '{category_name}'.

Actions Performed:
{actions_text}

Provide a concise 2-3 sentence summary highlighting:
1. Most common tools/scripts used
2. Automation opportunities identified
3. Patterns in resolution approaches

Be specific and actionable."""

        try:
            response = self.ai_analyzer.analyze_text(prompt)
            logger.info(f"   🔧 Generated tools summary for '{category_name}'")
            return response.strip()
        except Exception as e:
            logger.warning(f"Failed to generate tools summary: {e}")
            return "Unable to generate summary"
    
    def _generate_human_effort_summary(self, category_name: str, incidents: List[Dict[str, Any]]) -> str:
        """Generate AI-powered summary of human effort from HumanInterventions"""
        if not self.ai_analyzer.is_available():
            return "AI analysis not available"
        
        # Collect human interventions
        interventions = []
        for inc in incidents:
            if inc.get('HumanInterventions'):
                interventions.append(inc['HumanInterventions'])
        
        if not interventions:
            return "No human intervention data available"
        
        interventions_text = "\n".join([f"- {i}" for i in interventions[:10]])
        
        prompt = f"""Summarize the human effort required for incidents in category '{category_name}'.

Human Interventions:
{interventions_text}

Provide a concise 2-3 sentence summary highlighting:
1. Types of manual work required
2. Time-consuming activities
3. Areas where automation could reduce effort

Be specific and actionable."""

        try:
            response = self.ai_analyzer.analyze_text(prompt)
            logger.info(f"   👤 Generated human effort summary for '{category_name}'")
            return response.strip()
        except Exception as e:
            logger.warning(f"Failed to generate human effort summary: {e}")
            return "Unable to generate summary"
    
    def _fallback_categorization(self, manual_incidents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Fallback categorization using keyword matching"""
        logger.info("Using fallback categorization - grouping by keywords")
        categories_map = defaultdict(list)
        
        for inc in manual_incidents:
            title = inc.get('Title', '').lower()
            category_name = 'Other Issues'
            
            if any(word in title for word in ['timeout', 'slow', 'performance', 'latency']):
                category_name = 'Performance Issues'
            elif any(word in title for word in ['connection', 'network', 'dns', 'connectivity']):
                category_name = 'Connectivity Issues'
            elif any(word in title for word in ['certificate', 'ssl', 'auth', 'authentication']):
                category_name = 'Authentication/Certificate Issues'
            elif any(word in title for word in ['deployment', 'build', 'publish', 'release']):
                category_name = 'Deployment Issues'
            elif any(word in title for word in ['quota', 'capacity', 'limit', 'throttl']):
                category_name = 'Quota and Capacity Issues'
            elif any(word in title for word in ['memory', 'cpu', 'disk', 'resource']):
                category_name = 'Resource Issues'
            
            categories_map[category_name].append(inc)
        
        categories = []
        for name, incidents in categories_map.items():
            categories.append({
                'name': name,
                'description': f'Incidents related to {name.lower()}',
                'incidents': incidents
            })
        
        total_categorized = sum(len(cat['incidents']) for cat in categories)
        logger.info(f"Created {len(categories)} categories using fallback method")
        logger.info(f"   Total manual incidents: {len(manual_incidents)}")
        logger.info(f"   Total categorized: {total_categorized}")
        if total_categorized != len(manual_incidents):
            logger.warning(f"   ⚠️ Mismatch: {abs(total_categorized - len(manual_incidents))} incidents {'duplicated' if total_categorized > len(manual_incidents) else 'missing'}")
        
        for i, cat in enumerate(categories, 1):
            logger.info(f"   Category {i}: '{cat['name']}' - {len(cat['incidents'])} incidents")
        
        return categories
    
    def generate_report(self, tenant_data: Dict[str, Any]) -> str:
        """Generate HTML report"""
        logger.info("Generating HTML report")
        
        html_report = self.report_generator.generate(
            tenant_name=self.tenant_name,
            tenant_data=tenant_data
        )
        
        # Save report to file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"icm_automation_report_v2_{self.tenant_name.replace('/', '_')}_{timestamp}.html"
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html_report)
        
        logger.info(f"Report saved to: {filename}")
        return filename
    
    def run(self) -> str:
        """Main execution flow"""
        logger.info("Starting IcM Automation Analyzer V2")
        
        # Step 1: Fetch incidents
        all_incidents = self.fetch_incidents()
        
        if not all_incidents:
            logger.error("No incidents found")
            raise ValueError("No incidents found for the specified criteria")
        
        # Step 2: Organize by team
        teams_data = self.organize_by_team(all_incidents)
        
        # Step 3: Calculate tenant-level metrics
        tenant_metrics = self.calculate_incident_metrics(all_incidents)
        
        # Step 4: Process each team
        teams_processed = {}
        for team_name, team_incidents in teams_data.items():
            logger.info(f"Processing team: {team_name} ({len(team_incidents)} incidents)")
            
            # Calculate team metrics
            team_metrics = self.calculate_incident_metrics(team_incidents)
            
            # Categorize manual incidents
            categories = self.categorize_manual_incidents(team_incidents)
            
            teams_processed[team_name] = {
                'metrics': team_metrics,
                'categories': categories,
                'incidents': team_incidents
            }
        
        # Step 5: Build complete tenant data structure
        tenant_data = {
            'tenant_name': self.tenant_name,
            'total_teams': len(teams_processed),
            'metrics': tenant_metrics,
            'teams': teams_processed
        }
        
        # Step 6: Generate report
        report_file = self.generate_report(tenant_data)
        
        logger.info(f"Analysis complete! Report: {report_file}")
        return report_file


def get_available_tenants():
    """Get list of unique tenants from the table"""
    print("\n🔍 Fetching available tenants from table storage...\n")
    
    from table_storage_repository import TableStorageIncidentRepository
    repo = TableStorageIncidentRepository(
        account_url="https://icmsummarystorage.table.core.windows.net/",
        table_name="IcMAutomationAnalysis",
        enable_logging=False
    )
    
    try:
        # Query to get all partition keys (tenants)
        tenants = set()
        pages = repo._table_client.query_entities(
            query_filter="PartitionKey ne ''",  # Get all entities
            select=['PartitionKey'],
            results_per_page=1000
        ).by_page()
        
        count = 0
        for page in pages:
            for entity in page:
                tenant = entity.get('PartitionKey')
                if tenant:
                    tenants.add(tenant)
                count += 1
                # Limit to reasonable number to avoid long scans
                if count >= 10000:
                    break
            if count >= 10000:
                break
        
        return sorted(list(tenants))
    except Exception as e:
        print(f"❌ Error fetching tenants: {e}")
        return []


def interactive_mode():
    """Interactive mode for selecting parameters"""
    print("\n" + "="*80)
    print("🤖 IcM Automation Analyzer V2 - Interactive Mode")
    print("="*80)
    
    # Get and display available tenants
    tenants = get_available_tenants()
    
    if not tenants:
        print("❌ No tenants found in the table.")
        return None
    
    print(f"\n📋 Available Tenants ({len(tenants)}):")
    print("-" * 80)
    for idx, tenant in enumerate(tenants, 1):
        print(f"  {idx}. {tenant}")
    print("-" * 80)
    
    # Select tenant
    while True:
        tenant_input = input("\n👉 Enter tenant number or name (or 'q' to quit): ").strip()
        
        if tenant_input.lower() == 'q':
            print("Exiting...")
            return None
        
        # Check if it's a number
        if tenant_input.isdigit():
            idx = int(tenant_input)
            if 1 <= idx <= len(tenants):
                tenant_name = tenants[idx - 1]
                break
            else:
                print(f"❌ Invalid number. Please enter a number between 1 and {len(tenants)}")
        else:
            # Check if it matches a tenant name
            matching = [t for t in tenants if tenant_input.lower() in t.lower()]
            if len(matching) == 1:
                tenant_name = matching[0]
                break
            elif len(matching) > 1:
                print(f"❌ Multiple matches found: {matching}")
                print("Please be more specific or use the tenant number.")
            else:
                print(f"❌ No tenant found matching '{tenant_input}'")
    
    print(f"\n✅ Selected tenant: {tenant_name}")
    
    # Ask for filters
    print("\n" + "-"*80)
    print("📊 Optional Filters (press Enter to skip)")
    print("-"*80)
    
    # Team filter
    team_name = input("\n👉 Filter by team name (optional): ").strip()
    if not team_name:
        team_name = None
    else:
        print(f"   ✓ Team filter: {team_name}")
    
    # Limit filter
    limit = None
    limit_input = input("\n👉 Limit number of incidents (optional): ").strip()
    if limit_input:
        try:
            limit = int(limit_input)
            print(f"   ✓ Limit: {limit} incidents")
        except ValueError:
            print("   ⚠️  Invalid number, ignoring limit")
    
    # Days filter
    days = None
    days_input = input("\n👉 Filter by last X days (optional): ").strip()
    if days_input:
        try:
            days = int(days_input)
            print(f"   ✓ Days filter: Last {days} days")
        except ValueError:
            print("   ⚠️  Invalid number, ignoring days filter")
    
    print("\n" + "="*80)
    
    return {
        'tenant_name': tenant_name,
        'team_name': team_name,
        'limit': limit,
        'days': days
    }


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='IcM Automation Analyzer V2 - Generate automation opportunity reports',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Interactive mode (no arguments)
  python icm_analyzer_v2.py
  
  # Direct mode with all parameters
  python icm_analyzer_v2.py --tenant "App Service (Web Apps)" --days 7 --limit 100
        """
    )
    parser.add_argument(
        '--tenant',
        help='OwningTenantName to analyze (e.g., "App Service (Web Apps)")'
    )
    parser.add_argument(
        '--team',
        help='Optional: Filter by specific OwningTeamName'
    )
    parser.add_argument(
        '--limit',
        type=int,
        help='Optional: Limit number of incidents to process'
    )
    parser.add_argument(
        '--days',
        type=int,
        help='Optional: Filter incidents from the last X days (e.g., --days 7 for last 7 days)'
    )
    
    args = parser.parse_args()
    
    # If no tenant specified, enter interactive mode
    if not args.tenant:
        params = interactive_mode()
        if not params:
            return 0
        
        tenant_name = params['tenant_name']
        team_name = params['team_name']
        limit = params['limit']
        days = params['days']
    else:
        tenant_name = args.tenant
        team_name = args.team
        limit = args.limit
        days = args.days
    
    try:
        print(f"\n🚀 Starting analysis...")
        analyzer = IcMAutomationAnalyzerV2(
            tenant_name=tenant_name,
            team_name=team_name,
            limit=limit,
            days=days
        )
        
        report_file = analyzer.run()
        print(f"\n✅ Success! Report generated: {report_file}")
        
    except Exception as e:
        logger.error(f"Error running analyzer: {e}", exc_info=True)
        print(f"\n❌ Error: {e}")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
