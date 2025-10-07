#!/usr/bin/env python3
"""
HTML Report Generator for IcM Automation Analyzer V2

Generates comprehensive HTML reports with tenant, team, and category breakdowns.
"""

from typing import Dict, List, Any
from datetime import datetime
import html


class ReportGenerator:
    """Generates HTML reports for automation analysis"""
    
    def __init__(self):
        self.report_date = datetime.now().strftime("%B %d, %Y")
    
    def generate(self, tenant_name: str, tenant_data: Dict[str, Any]) -> str:
        """Generate complete HTML report"""
        
        html_content = self._generate_html_structure(
            tenant_name=tenant_name,
            tenant_data=tenant_data
        )
        
        return html_content
    
    def _generate_html_structure(self, tenant_name: str, tenant_data: Dict[str, Any]) -> str:
        """Generate the complete HTML structure"""
        
        metrics = tenant_data.get('metrics', {})
        teams = tenant_data.get('teams', {})
        total_teams = tenant_data.get('total_teams', 0)
        
        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>IcM Automation Analysis - {html.escape(tenant_name)}</title>
    {self._generate_styles()}
</head>
<body>
    {self._generate_header(tenant_name, total_teams, metrics['total_incidents'])}
    
    <div class="container">
        {self._generate_tenant_overview(tenant_name, total_teams, metrics)}
        {self._generate_teams_section(teams)}
    </div>
    
    {self._generate_javascript()}
</body>
</html>"""
        
        return html_content
    
    def _generate_styles(self) -> str:
        """Generate CSS styles"""
        return """<style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background-color: #f5f7fa;
            color: #2c3e50;
            line-height: 1.6;
        }

        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 2rem;
            text-align: center;
            box-shadow: 0 4px 20px rgba(0,0,0,0.1);
        }

        .header h1 {
            font-size: 2.5rem;
            margin-bottom: 0.5rem;
            font-weight: 700;
        }

        .date-range {
            font-size: 1.2rem;
            opacity: 0.9;
            margin-bottom: 1rem;
        }

        .summary-stats {
            font-size: 1.1rem;
            font-weight: 500;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 2rem;
        }

        .overview-section {
            background: white;
            border-radius: 12px;
            padding: 2rem;
            margin-bottom: 2rem;
            box-shadow: 0 8px 32px rgba(0,0,0,0.1);
        }

        .overview-section h2 {
            color: #2c3e50;
            margin-bottom: 2rem;
            font-size: 1.8rem;
            border-bottom: 3px solid #4a90e2;
            padding-bottom: 0.5rem;
        }

        .kpi-container {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 2rem;
            margin-bottom: 2rem;
        }

        .kpi-card {
            background: white;
            border-radius: 12px;
            padding: 2rem;
            box-shadow: 0 4px 20px rgba(0,0,0,0.08);
            border-left: 4px solid #4a90e2;
        }

        .kpi-card.secondary {
            border-left-color: #7b68ee;
        }

        .kpi-card.accent {
            border-left-color: #50c878;
        }

        .kpi-title {
            font-size: 1.1rem;
            font-weight: 600;
            color: #2c3e50;
            margin-bottom: 1.5rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .kpi-metrics {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 1rem;
        }

        .kpi-metric {
            text-align: center;
        }

        .kpi-value {
            font-size: 2rem;
            font-weight: 700;
            color: #4a90e2;
            margin-bottom: 0.3rem;
        }

        .kpi-card.secondary .kpi-value {
            color: #7b68ee;
        }

        .kpi-card.accent .kpi-value {
            color: #50c878;
        }

        .kpi-label {
            font-size: 0.85rem;
            color: #6c757d;
            font-weight: 500;
        }

        .score-high {
            background: #d4edda;
            color: #155724;
            padding: 0.2rem 0.5rem;
            border-radius: 4px;
            font-weight: 600;
        }

        .score-medium {
            background: #fff3cd;
            color: #856404;
            padding: 0.2rem 0.5rem;
            border-radius: 4px;
            font-weight: 600;
        }

        .score-low {
            background: #f8d7da;
            color: #721c24;
            padding: 0.2rem 0.5rem;
            border-radius: 4px;
            font-weight: 600;
        }

        .teams-section {
            background: white;
            border-radius: 12px;
            padding: 2rem;
            margin-top: 2rem;
            box-shadow: 0 8px 32px rgba(0,0,0,0.1);
        }

        .teams-section h2 {
            margin-bottom: 1.5rem;
            color: #2c3e50;
            font-size: 2rem;
        }

        .team-section {
            background: white;
            border-radius: 12px;
            margin-bottom: 2rem;
            box-shadow: 0 8px 32px rgba(0,0,0,0.1);
            overflow: hidden;
        }

        .team-header {
            background: #4a90e2;
            color: white;
            padding: 1.5rem 2rem;
            cursor: pointer;
            display: flex;
            justify-content: space-between;
            align-items: center;
            transition: all 0.3s ease;
        }

        .team-header:hover {
            background: #3a7bc8;
        }

        .team-name {
            font-size: 1.4rem;
            font-weight: 600;
        }

        .team-stats {
            display: flex;
            gap: 2rem;
            font-size: 0.95rem;
            color: white;
        }

        .toggle-arrow {
            font-size: 1.2rem;
            transition: transform 0.3s ease;
        }

        .team-content {
            padding: 2rem;
            display: none;
        }

        .team-content.expanded {
            display: block;
        }

        .expanded .toggle-arrow {
            transform: rotate(180deg);
        }

        .category-card {
            background: white;
            border: 1px solid #e9ecef;
            border-radius: 8px;
            margin-bottom: 1rem;
            cursor: pointer;
            transition: all 0.3s ease;
        }

        .category-card:hover {
            border-color: #4a90e2;
            box-shadow: 0 2px 8px rgba(74, 144, 226, 0.15);
        }

        .category-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 1rem 1.5rem;
        }

        .category-name {
            font-size: 1.1rem;
            font-weight: 600;
            color: #2c3e50;
            margin-bottom: 0.5rem;
        }

        .category-summary {
            display: flex;
            gap: 1rem;
            font-size: 0.9rem;
            color: #6c757d;
        }

        .category-toggle {
            font-size: 0.8rem;
            color: #6c757d;
            transition: transform 0.3s ease;
        }

        .category-details {
            display: none;
            padding: 0 1.5rem 1rem 1.5rem;
            border-top: 1px solid #f0f0f0;
            background: #fafafa;
        }

        .category-details.expanded {
            display: block;
        }

        .automation-breakdown {
            margin-bottom: 1.5rem;
        }

        .breakdown-section {
            display: grid;
            grid-template-columns: 1fr 1fr 1fr;
            gap: 1rem;
            margin-top: 1rem;
        }

        .breakdown-card {
            background: white;
            border-radius: 8px;
            padding: 1.2rem;
            text-align: center;
            border: 1px solid #e9ecef;
        }

        .breakdown-card.mostly {
            border-left: 4px solid #28a745;
        }

        .breakdown-card.partially {
            border-left: 4px solid #ffc107;
        }

        .breakdown-card.human {
            border-left: 4px solid #dc3545;
        }

        .breakdown-value {
            font-size: 2rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
        }

        .breakdown-card.mostly .breakdown-value {
            color: #28a745;
        }

        .breakdown-card.partially .breakdown-value {
            color: #ffc107;
        }

        .breakdown-card.human .breakdown-value {
            color: #dc3545;
        }

        .breakdown-label {
            font-size: 0.9rem;
            font-weight: 600;
            margin-bottom: 0.5rem;
            color: #495057;
        }

        .breakdown-reasons {
            margin-top: 1rem;
            padding: 1rem;
            background: white;
            border-radius: 6px;
            font-size: 0.85rem;
            text-align: left;
        }

        .breakdown-reasons h5 {
            font-size: 0.9rem;
            margin-bottom: 0.5rem;
            color: #495057;
        }

        .breakdown-reasons ul {
            margin: 0;
            padding-left: 1.2rem;
            color: #6c757d;
        }

        .tools-analysis {
            background: #f8f9fa;
            border-radius: 8px;
            padding: 1.2rem;
            margin-bottom: 1.5rem;
            border-left: 4px solid #17a2b8;
        }

        .tools-analysis h5 {
            margin: 0 0 1rem 0;
            color: #495057;
            font-size: 1rem;
        }

        .tools-grid {
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
        }

        .tool-badge {
            background: #17a2b8;
            color: white;
            padding: 0.4rem 0.8rem;
            border-radius: 20px;
            font-size: 0.8rem;
            font-weight: 500;
        }

        .incidents-table {
            overflow-x: auto;
            margin-top: 1rem;
        }

        .incidents-table table {
            width: 100%;
            border-collapse: collapse;
            background: white;
            border-radius: 6px;
            overflow: hidden;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }

        .incidents-table th {
            background: #4a90e2;
            color: white;
            padding: 0.75rem;
            text-align: left;
            font-weight: 600;
            font-size: 0.9rem;
        }

        .incidents-table td {
            padding: 0.75rem;
            border-bottom: 1px solid #e9ecef;
            font-size: 0.85rem;
        }

        .incidents-table tr:hover {
            background: #f8f9fa;
        }

        .incident-link {
            color: #4a90e2;
            text-decoration: none;
            font-weight: 500;
            font-family: monospace;
        }

        .incident-link:hover {
            text-decoration: underline;
        }

        .ai-insights-section, .tools-scripts-section, .human-effort-section {
            margin-top: 1.5rem;
        }

        .insight-card {
            background: white;
            border-radius: 8px;
            padding: 1.2rem;
            border-left: 4px solid #4a90e2;
            box-shadow: 0 2px 8px rgba(0,0,0,0.05);
            margin-top: 0.5rem;
        }

        .insight-card p {
            margin: 0;
            line-height: 1.6;
            color: #2c3e50;
        }

        .tools-scripts-section .insight-card {
            border-left-color: #ff9800;
        }

        .human-effort-section .insight-card {
            border-left-color: #9c27b0;
        }

        @media (max-width: 768px) {
            .kpi-container {
                grid-template-columns: 1fr;
            }
            
            .breakdown-section {
                grid-template-columns: 1fr;
            }
        }
    </style>"""
    
    def _generate_header(self, tenant_name: str, total_teams: int, total_incidents: int) -> str:
        """Generate page header"""
        return f"""    <div class="header">
        <h1>IcM Automation Analysis Report</h1>
        <div class="date-range">Analysis Date: {self.report_date}</div>
        <div class="summary-stats">Tenant: {html.escape(tenant_name)} | Teams: {total_teams} | Total Incidents: {total_incidents}</div>
    </div>"""
    
    def _generate_tenant_overview(self, tenant_name: str, total_teams: int, metrics: Dict[str, Any]) -> str:
        """Generate tenant overview section"""
        
        automation_score_class = metrics['automation_score'].lower()
        
        return f"""        <div class="overview-section">
            <h2>Tenant Overview - {html.escape(tenant_name)} 
                <span style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 0.3rem 0.8rem; border-radius: 20px; font-size: 0.8em; margin-left: 1rem; box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);">
                    🤖 {metrics['sre_agent']} SRE Agent
                </span>
                <span class="score-{automation_score_class}" style="margin-left: 0.5rem; font-size: 0.8em;">
                    📊 {metrics['automation_score']} Automation Opportunity
                </span>
            </h2>
            
            <div class="kpi-container">
                <div class="kpi-card">
                    <div class="kpi-title">Incident Summary</div>
                    <div class="kpi-metrics">
                        <div class="kpi-metric">
                            <div class="kpi-value">{metrics['total_incidents']}</div>
                            <div class="kpi-label">Total Incidents</div>
                        </div>
                        <div class="kpi-metric">
                            <div class="kpi-value">{metrics['total_human_effort']}h</div>
                            <div class="kpi-label">Total Human Effort</div>
                        </div>
                        <div class="kpi-metric">
                            <div class="kpi-value">{metrics['avg_ttm']}h</div>
                            <div class="kpi-label">Avg TTM</div>
                        </div>
                    </div>
                </div>

                <div class="kpi-card secondary">
                    <div class="kpi-title">Kind of Incidents</div>
                    <div class="kpi-metrics">
                        <div class="kpi-metric">
                            <div class="kpi-value">{metrics['noise']}</div>
                            <div class="kpi-label">Noise</div>
                        </div>
                        <div class="kpi-metric">
                            <div class="kpi-value">{metrics['automated']}</div>
                            <div class="kpi-label">Automated</div>
                        </div>
                        <div class="kpi-metric">
                            <div class="kpi-value">{metrics['manual']}</div>
                            <div class="kpi-label">Manual</div>
                        </div>
                    </div>
                </div>

                <div class="kpi-card accent">
                    <div class="kpi-title">Automation Opportunity</div>
                    <div class="kpi-metrics">
                        <div class="kpi-metric">
                            <div class="kpi-value">{metrics['automatable_total']}</div>
                            <div class="kpi-label">Automatable</div>
                        </div>
                        <div class="kpi-metric">
                            <div class="kpi-value">{metrics['human_needed']}</div>
                            <div class="kpi-label">Human Needed</div>
                        </div>
                        <div class="kpi-metric">
                            <div class="kpi-value">{metrics['hours_reduction']}h</div>
                            <div class="kpi-label">Possible Reduction</div>
                        </div>
                    </div>
                </div>
            </div>
        </div>"""
    
    def _generate_teams_section(self, teams: Dict[str, Any]) -> str:
        """Generate teams section"""
        
        if not teams:
            return """        <div class="teams-section">
            <h2>Team Analysis</h2>
            <p>No teams found.</p>
        </div>"""
        
        teams_html = ""
        for team_name, team_data in teams.items():
            teams_html += self._generate_team_card(team_name, team_data)
        
        return f"""        <div class="teams-section">
            <h2>Team Analysis</h2>
            {teams_html}
        </div>"""
    
    def _generate_team_card(self, team_name: str, team_data: Dict[str, Any]) -> str:
        """Generate individual team card"""
        
        safe_team_id = team_name.replace('/', '_').replace('\\', '_').replace(' ', '_')
        metrics = team_data.get('metrics', {})
        categories = team_data.get('categories', [])
        
        automation_score_class = metrics['automation_score'].lower()
        
        categories_html = ""
        for i, category in enumerate(categories):
            categories_html += self._generate_category_card(safe_team_id, i, category)
        
        return f"""            <div class="team-section">
                <div class="team-header" onclick="toggleTeam('{safe_team_id}')">
                    <div class="team-info">
                        <div class="team-name">{html.escape(team_name)}
                            <span style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 0.2rem 0.6rem; border-radius: 15px; font-size: 0.7em; margin-left: 0.8rem; box-shadow: 0 2px 6px rgba(102, 126, 234, 0.3); font-weight: 600;">
                                🤖 {metrics['sre_agent']} SRE Agent
                            </span>
                            <span class="score-{automation_score_class}" style="margin-left: 0.5rem; font-size: 0.7em; padding: 0.2rem 0.6rem; border-radius: 15px; font-weight: 600;">
                                📊 {metrics['automation_score']} Automation Opportunity
                            </span>
                        </div>
                        <div class="team-stats">
                            <span>Total Incidents: {metrics['total_incidents']}</span>
                            <span>Human Effort: {metrics['total_human_effort']}h</span>
                        </div>
                    </div>
                    <div class="toggle-arrow" id="team-arrow-{safe_team_id}">▼</div>
                </div>
                
                <div class="team-content" id="team-content-{safe_team_id}">
                    <div class="kpi-container">
                        <div class="kpi-card">
                            <div class="kpi-title">Incident Summary</div>
                            <div class="kpi-metrics">
                                <div class="kpi-metric">
                                    <div class="kpi-value">{metrics['total_incidents']}</div>
                                    <div class="kpi-label">Total Incidents</div>
                                </div>
                                <div class="kpi-metric">
                                    <div class="kpi-value">{metrics['total_human_effort']}h</div>
                                    <div class="kpi-label">Total Human Effort</div>
                                </div>
                                <div class="kpi-metric">
                                    <div class="kpi-value">{metrics['avg_ttm']}h</div>
                                    <div class="kpi-label">Avg TTM</div>
                                </div>
                            </div>
                        </div>

                        <div class="kpi-card secondary">
                            <div class="kpi-title">Kind of Incidents</div>
                            <div class="kpi-metrics">
                                <div class="kpi-metric">
                                    <div class="kpi-value">{metrics['noise']}</div>
                                    <div class="kpi-label">Noise</div>
                                </div>
                                <div class="kpi-metric">
                                    <div class="kpi-value">{metrics['automated']}</div>
                                    <div class="kpi-label">Automated</div>
                                </div>
                                <div class="kpi-metric">
                                    <div class="kpi-value">{metrics['manual']}</div>
                                    <div class="kpi-label">Manual</div>
                                </div>
                            </div>
                        </div>

                        <div class="kpi-card accent">
                            <div class="kpi-title">Automation Opportunity</div>
                            <div class="kpi-metrics">
                                <div class="kpi-metric">
                                    <div class="kpi-value">{metrics['automatable_total']}</div>
                                    <div class="kpi-label">Automatable</div>
                                </div>
                                <div class="kpi-metric">
                                    <div class="kpi-value">{metrics['human_needed']}</div>
                                    <div class="kpi-label">Human Needed</div>
                                </div>
                                <div class="kpi-metric">
                                    <div class="kpi-value">{metrics['hours_reduction']}h</div>
                                    <div class="kpi-label">Possible Reduction</div>
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <h3 style="margin-top: 2rem; margin-bottom: 1rem; color: #2c3e50;">Categories</h3>
                    {categories_html if categories else '<p>No categories found.</p>'}
                </div>
            </div>"""
    
    def _generate_category_card(self, team_id: str, category_index: int, category: Dict[str, Any]) -> str:
        """Generate individual category card"""
        
        safe_category_id = f"{team_id}_cat_{category_index}"
        category_name = category.get('name', 'Unknown')
        total_incidents = category.get('total_incidents', 0)
        human_effort = category.get('total_human_effort', 0)
        avg_ttm = category.get('avg_ttm', 0)
        automation_opp = category.get('automation_opportunity', 'Low')
        
        mostly_count = category.get('mostly_automatable_count', 0)
        partially_count = category.get('partially_automatable_count', 0)
        human_count = category.get('human_needed_count', 0)
        
        tools_used = category.get('tools_used', [])
        reasons_mostly = category.get('reasons_automatable', [])
        reasons_partial = category.get('reasons_partial', [])
        reasons_human = category.get('reasons_human', [])
        
        automation_score_class = automation_opp.lower()
        
        # Generate tools section
        tools_html = ""
        if tools_used:
            tools_badges = "".join([f'<span class="tool-badge">{html.escape(tool)}</span>' for tool in tools_used[:10]])
            tools_html = f"""                        <div class="tools-analysis">
                            <h5>🔧 Tools & Scripts Used</h5>
                            <div class="tools-grid">
                                {tools_badges}
                            </div>
                        </div>"""
        
        # Generate reasons sections
        mostly_reasons_html = ""
        if reasons_mostly:
            reasons_list = "".join([f'<li>{html.escape(r[:200])}</li>' for r in reasons_mostly])
            mostly_reasons_html = f"""<div class="breakdown-reasons">
                                    <h5>Why it can be automated:</h5>
                                    <ul>{reasons_list}</ul>
                                </div>"""
        
        partial_reasons_html = ""
        if reasons_partial:
            reasons_list = "".join([f'<li>{html.escape(r[:200])}</li>' for r in reasons_partial])
            partial_reasons_html = f"""<div class="breakdown-reasons">
                                    <h5>Why it can be automated:</h5>
                                    <ul>{reasons_list}</ul>
                                </div>"""
        
        human_reasons_html = ""
        if reasons_human:
            reasons_list = "".join([f'<li>{html.escape(r[:200])}</li>' for r in reasons_human])
            human_reasons_html = f"""<div class="breakdown-reasons">
                                    <h5>Why it can't be automated:</h5>
                                    <ul>{reasons_list}</ul>
                                </div>"""
        
        # Generate incidents table
        incidents = category.get('incidents', [])[:10]  # Show first 10
        incidents_rows = ""
        for inc in incidents:
            incident_id = inc.get('RowKey', 'N/A')
            title = inc.get('Title', 'N/A')[:100]
            effort = inc.get('HumanEffortHours', 0)
            can_automate = inc.get('CanBeAutomated', False)
            auto_level = inc.get('AutomationPotential', 'N/A')
            
            automatable_label = 'Mostly' if (can_automate and auto_level == 'high') else ('Partially' if can_automate else 'Human Needed')
            
            incidents_rows += f"""                            <tr>
                                <td><a href="https://portal.microsofticm.com/imp/v5/incidents/details/{incident_id}/summary" target="_blank" class="incident-link">{incident_id}</a></td>
                                <td>{html.escape(title)}</td>
                                <td>{effort}h</td>
                                <td>{automatable_label}</td>
                            </tr>"""
        
        incidents_table = f"""                        <div class="incidents-table">
                            <h5 style="margin-bottom: 0.5rem; color: #2c3e50;">📋 Sample Incidents</h5>
                            <table>
                                <thead>
                                    <tr>
                                        <th>Incident ID</th>
                                        <th>Title</th>
                                        <th>Human Effort</th>
                                        <th>Automatable</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {incidents_rows}
                                </tbody>
                            </table>
                        </div>""" if incidents else ""
        
        return f"""                    <div class="category-card">
                        <div class="category-header" onclick="toggleCategory('{safe_category_id}')">
                            <div>
                                <div class="category-name">{html.escape(category_name)}</div>
                                <div class="category-summary">
                                    <span>{total_incidents} Total Incidents</span>
                                    <span>{human_effort}h Human Effort</span>
                                    <span>{avg_ttm}h Avg TTM</span>
                                    <span class="score-{automation_score_class}">Automation: {automation_opp}</span>
                                </div>
                            </div>
                            <div class="category-toggle" id="category-arrow-{safe_category_id}">▶</div>
                        </div>
                        
                        <div class="category-details" id="category-details-{safe_category_id}">
                            <div class="automation-breakdown">
                                <h4 style="margin-top: 1rem; margin-bottom: 0.5rem; color: #2c3e50;">Automation Breakdown</h4>
                                <div class="breakdown-section">
                                    <div class="breakdown-card mostly">
                                        <div class="breakdown-value">{mostly_count}</div>
                                        <div class="breakdown-label">Mostly Automatable</div>
                                        {mostly_reasons_html}
                                    </div>
                                    <div class="breakdown-card partially">
                                        <div class="breakdown-value">{partially_count}</div>
                                        <div class="breakdown-label">Partially Automatable</div>
                                        {partial_reasons_html}
                                    </div>
                                    <div class="breakdown-card human">
                                        <div class="breakdown-value">{human_count}</div>
                                        <div class="breakdown-label">Human Needed</div>
                                        {human_reasons_html}
                                    </div>
                                </div>
                            </div>
                            
                            {self._generate_ai_insights_section(category)}
                            {tools_html}
                            {incidents_table}
                        </div>
                    </div>"""
    
    def _generate_ai_insights_section(self, category: Dict[str, Any]) -> str:
        """Generate AI-powered insights sections"""
        automation_insights = category.get('automation_insights', '')
        tools_summary = category.get('tools_scripts_summary', '')
        human_effort_summary = category.get('human_effort_summary', '')
        
        sections_html = ""
        
        # Automation Insights Section
        if automation_insights and automation_insights not in ['AI analysis not available', 'No automation reasoning data available', 'Unable to generate insights']:
            sections_html += f"""
                            <div class="ai-insights-section">
                                <h4 style="margin-top: 1.5rem; margin-bottom: 0.5rem; color: #2c3e50;">🤖 Automation Insights</h4>
                                <div class="insight-card">
                                    <p>{html.escape(automation_insights)}</p>
                                </div>
                            </div>"""
        
        # Tools & Scripts Summary Section
        if tools_summary and tools_summary not in ['AI analysis not available', 'No actions data available', 'Unable to generate summary']:
            sections_html += f"""
                            <div class="tools-scripts-section">
                                <h4 style="margin-top: 1.5rem; margin-bottom: 0.5rem; color: #2c3e50;">🔧 Tools & Scripts Analysis</h4>
                                <div class="insight-card">
                                    <p>{html.escape(tools_summary)}</p>
                                </div>
                            </div>"""
        
        # Human Effort Analysis Section
        if human_effort_summary and human_effort_summary not in ['AI analysis not available', 'No human intervention data available', 'Unable to generate summary']:
            sections_html += f"""
                            <div class="human-effort-section">
                                <h4 style="margin-top: 1.5rem; margin-bottom: 0.5rem; color: #2c3e50;">👤 Human Effort Analysis</h4>
                                <div class="insight-card">
                                    <p>{html.escape(human_effort_summary)}</p>
                                </div>
                            </div>"""
        
        return sections_html
    
    def _generate_javascript(self) -> str:
        """Generate JavaScript for interactivity"""
        return """    <script>
        function toggleTeam(teamId) {
            const content = document.getElementById('team-content-' + teamId);
            const arrow = document.getElementById('team-arrow-' + teamId);
            
            if (content.classList.contains('expanded')) {
                content.classList.remove('expanded');
                arrow.textContent = '▼';
            } else {
                content.classList.add('expanded');
                arrow.textContent = '▲';
            }
        }

        function toggleCategory(categoryId) {
            const details = document.getElementById('category-details-' + categoryId);
            const arrow = document.getElementById('category-arrow-' + categoryId);
            
            if (details.classList.contains('expanded')) {
                details.classList.remove('expanded');
                arrow.textContent = '▶';
            } else {
                details.classList.add('expanded');
                arrow.textContent = '▼';
            }
        }
    </script>"""
