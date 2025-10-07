#!/usr/bin/env python3
"""
Azure OpenAI Integration for IcM Automation Analyzer

This module provides intelligent analysis capabilities using Azure OpenAI for:
- Incident classification (noise/automated/manual)
- Incident categorization into meaningful buckets
- Automation potential assessment
- Root cause and mitigation analysis
"""

import json
import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
import openai
from openai import AzureOpenAI

from config import AzureOpenAIConfig, get_config

@dataclass
class IncidentClassification:
    """Result of incident classification analysis"""
    classification: str  # noise, automated, manual, fully_automatable, needs_review
    confidence: float
    reasoning: str
    keywords_found: List[str]

@dataclass
class IncidentCategory:
    """Incident category with automation analysis"""
    name: str
    description: str
    incident_count: int
    automation_potential: str  # fully_automatable, needs_review, manual
    confidence: float
    estimated_effort_hours: float
    review_reasons: List[str]
    sample_incidents: List[str]

@dataclass
class AutomationAssessment:
    """Detailed automation potential assessment"""
    is_automatable: bool
    automation_type: str  # fully_automatable, needs_review, manual
    confidence: float
    effort_reduction_hours: float
    required_tools: List[str]
    blocking_factors: List[str]
    automation_steps: List[str]

class AzureOpenAIAnalyzer:
    """Handles intelligent incident analysis using Azure OpenAI"""
    
    def __init__(self, config: Optional[AzureOpenAIConfig] = None):
        self.config = config or get_config().get_azure_openai_config()
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the Azure OpenAI client with built-in retry configuration"""
        if not self.config:
            print("Warning: Azure OpenAI not configured. Using fallback analysis.")
            return
        
        try:
            # Use OpenAI SDK's built-in retry functionality
            max_retries = getattr(self.config, 'max_retries', 3)
            
            self.client = AzureOpenAI(
                azure_endpoint=self.config.endpoint,
                api_key=self.config.api_key,
                api_version=self.config.api_version,
                max_retries=max_retries,
                timeout=60.0  # 60 second timeout
            )
            print(f"Azure OpenAI client initialized successfully with {max_retries} max retries")
        except Exception as e:
            print(f"Failed to initialize Azure OpenAI client: {e}")
            self.client = None
    
    def is_available(self) -> bool:
        """Check if Azure OpenAI is available"""
        return self.client is not None
    
    def analyze_text(self, prompt: str, max_tokens: int = 500) -> str:
        """
        Generic text analysis method using Azure OpenAI.
        
        Args:
            prompt: The prompt/question to send to the AI
            max_tokens: Maximum tokens in the response
            
        Returns:
            The AI-generated response text
        """
        if not self.is_available():
            return "AI analysis unavailable - Azure OpenAI not configured."
        
        try:
            response = self.client.chat.completions.create(
                model=self.config.deployment_name,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant analyzing incident data. Provide concise, actionable insights."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=max_tokens,
                temperature=0.3  # Lower temperature for more consistent, focused responses
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            return f"Error generating AI analysis: {str(e)}"
    
    def classify_incident(self, title: str, comments: List[str], severity: float, 
                         duration_minutes: int, changed_by_data: List[str] = None) -> IncidentClassification:
        """
        PHASE 1: Classify an incident as noise, automated, or manual based on ChangedBy and content analysis.
        """
        if not self.is_available():
            return self._fallback_classify_incident(title, comments, severity, duration_minutes, changed_by_data)
        
        # Clean and prepare the text
        cleaned_comments = [self._clean_text(comment) for comment in comments]
        comments_text = " ".join(cleaned_comments)
        
        # Analyze ChangedBy data for automation indicators
        changed_by_analysis = ""
        if changed_by_data:
            human_aliases = []
            for cb in changed_by_data:
                cb_lower = cb.lower()
                
                # Only count clear human indicators
                if '@' in cb and 'microsoft.com' in cb_lower:
                    # Definite human email
                    human_aliases.append(cb)
                elif (not cb_lower.startswith(('cn=', 'system', 'automation', 'icm'))
                      and not any(keyword in cb_lower for keyword in ['system', 'bot', 'automation', 'monitor', 'agent', 'connector', 'workflow', 'alert'])
                      and not cb.isupper()  # Exclude system acronyms
                      and len(cb) > 3  # Exclude short system codes
                      and cb.replace('-', '').replace('_', '').isalnum()):  # Valid username format
                    # Looks like a human username (conservative approach)
                    human_aliases.append(cb)
            
            non_human_entries = len(changed_by_data) - len(human_aliases)
            automation_ratio = non_human_entries / len(changed_by_data) if changed_by_data else 0
            
            changed_by_analysis = f"""
            ChangedBy Analysis:
            - Total entries: {len(changed_by_data)}
            - Human aliases detected: {len(human_aliases)}
            - Non-human/automated entries: {non_human_entries}
            - Automation ratio: {automation_ratio:.2f} (90%+ suggests automated)
            - ChangedBy entries: {changed_by_data[:5]}
            """
        
        prompt = f"""
        PHASE 1 CLASSIFICATION: Analyze this incident and classify it into one of these THREE categories only:
        
        - noise: Test incidents, wrong signals, false positives, someone specifically said "noise" or "ignore", 
                usually very few comments, self-healed without investigation
        - automated: Resolved by monitors, workflows, or agents. No real human involvement. 
                    Look for 90%+ non-human ChangedBy entries AND automated resolution patterns in comments
        - manual: Significant human interaction, multiple ChangedBy entries with human aliases, 
                 investigation, analysis, or troubleshooting required
        
        Incident Details:
        Title: {title}
        Severity: {severity}
        Duration: {duration_minutes} minutes
        Comments: {comments_text[:2000]}
        {changed_by_analysis}
        
        Focus on BOTH ChangedBy patterns AND comment content:
        
        AUTOMATED indicators:
        - Comments show system-generated messages only
        - No investigation, troubleshooting, or analysis described
        - Phrases like "automatically resolved", "auto-mitigated", "system marked as resolved"
        - No human discussion, questions, or decision-making
        - High automation ratio (90%+) in ChangedBy entries
        
        MANUAL indicators:
        - Comments show human investigation, analysis, or troubleshooting
        - Evidence of queries being run, logs being analyzed, decisions being made
        - Human communication patterns (@ mentions, questions, explanations)
        - Multiple people involved in resolution process
        
        Provide your analysis in JSON format:
        {{
            "classification": "noise, automated, or manual",
            "confidence": "float between 0 and 1",
            "reasoning": "brief explanation focusing on ChangedBy analysis and content patterns",
            "keywords_found": ["list of relevant keywords that influenced the decision"]
        }}
        """
        
        try:
            # OpenAI SDK automatically handles retries, rate limiting, and exponential backoff
            response = self.client.chat.completions.create(
                model=self.config.deployment_name,
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing Azure incident data and determining automation potential."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=self.config.max_tokens,
                temperature=self.config.temperature
            )
            
            result_text = response.choices[0].message.content
            print(f"Classify incident OpenAI response: {result_text[:200]}...")
            
            # Try to parse JSON with better error handling
            try:
                result_json = json.loads(result_text)
                if not isinstance(result_json, dict):
                    print(f"Error in classify_incident: Expected dict but got {type(result_json)}: {result_json}")
                    # Use fallback if response is not a dictionary
                    return IncidentClassification(
                        classification='manual',
                        confidence=0.5,
                        reasoning=f'AI analysis failed - unexpected response format: {type(result_json)}',
                        keywords_found=[]
                    )
            except json.JSONDecodeError as e:
                print(f"JSON parsing error in classify_incident: {e}")
                print(f"Response text: {result_text}")
                # Use fallback if JSON parsing fails
                return IncidentClassification(
                    classification='manual',
                    confidence=0.5,
                    reasoning=f'AI analysis failed - JSON decode error: {e}',
                    keywords_found=[]
                )
            
            return IncidentClassification(
                classification=result_json.get('classification', 'manual'),
                confidence=float(result_json.get('confidence', 0.5)),
                reasoning=result_json.get('reasoning', 'AI analysis completed'),
                keywords_found=result_json.get('keywords_found', [])
            )
            
        except Exception as e:
            print(f"Error in AI classification (after OpenAI SDK retries): {e}")
            return self._fallback_classify_incident(title, comments, severity, duration_minutes)
    
    def analyze_category_automation_potential(self, category_name: str, sample_incidents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        PHASE 2: Analyze if a category of MANUAL incidents can be automated or needs human intervention.
        Only called for incidents already classified as 'manual' in Phase 1.
        """
        if not self.is_available():
            return {
                "automation_potential": "human_needed",
                "confidence": 0.5,
                "reasoning": "AI analysis not available - defaulting to human needed",
                "automation_indicators": [],
                "human_needed_indicators": []
            }
        
        # Prepare sample incidents for analysis (take at least 5)
        incident_details = []
        for incident in sample_incidents[:10]:  # Analyze up to 10 for better assessment
            title = incident.get('title', '')
            comments = incident.get('comments', [])[:3]  # First 3 comments
            cleaned_comments = [self._clean_text(c) for c in comments]
            incident_details.append(f"Title: {title}\nComments: {' | '.join(cleaned_comments)[:500]}")
        
        prompt = f"""
        PHASE 2 ANALYSIS: Analyze if this category of MANUAL incidents can be automated or needs human intervention.
        
        Category: {category_name}
        Sample Incidents (these are already classified as MANUAL from Phase 1):
        
        {chr(10).join(incident_details)}
        
        Classify as either:
        - automatable: Can be resolved through queries, Geneva actions, scripts, monitoring tools, 
                      standard procedures, configuration changes, or known resolution steps
        - human_needed: Requires engagement with multiple people, RCA, code fixes, debugging, 
                       architecture review, extensive back-and-forth with support/customers
        
        Key indicators for AUTOMATABLE:
        - Running Kusto queries for data analysis
        - Geneva actions and monitoring operations  
        - Standard scripts or configuration changes
        - Known resolution patterns
        - Routine maintenance or cleanup tasks
        - Simple diagnostic procedures
        
        Key indicators for HUMAN_NEEDED:
        - Multiple people/teams coordination required
        - Root cause analysis (RCA) needed
        - Code fixes or development work
        - Architecture or design decisions
        - Complex debugging across systems
        - Extensive customer/support interaction
        - Escalations and handoffs between teams
        
        Provide analysis in JSON format:
        {{
            "automation_potential": "automatable or human_needed",
            "confidence": "float between 0 and 1",
            "reasoning": "detailed explanation of why this category can/cannot be automated",
            "automation_indicators": ["list of patterns suggesting automation is possible"],
            "human_needed_indicators": ["list of patterns requiring human intervention"]
        }}
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.config.deployment_name,
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing incident patterns to determine automation potential for manual incidents."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=self.config.max_tokens,
                temperature=0.1  # Lower temperature for more consistent analysis
            )
            
            result_text = response.choices[0].message.content
            print(f"Category automation analysis for '{category_name}': {result_text[:200]}...")
            
            try:
                result_json = json.loads(result_text)
                return result_json
            except json.JSONDecodeError as e:
                print(f"JSON parsing error in category automation analysis: {e}")
                return {
                    "automation_potential": "human_needed",
                    "confidence": 0.5,
                    "reasoning": f"AI analysis failed - JSON decode error: {e}",
                    "automation_indicators": [],
                    "human_needed_indicators": []
                }
                
        except Exception as e:
            print(f"Error in category automation analysis: {e}")
            return {
                "automation_potential": "human_needed",
                "confidence": 0.5,
                "reasoning": f"AI analysis failed - error: {e}",
                "automation_indicators": [],
                "human_needed_indicators": []
            }
    
    def categorize_incidents(self, incidents_data: List[Dict[str, Any]]) -> List[IncidentCategory]:
        """
        Categorize incidents into meaningful groups based on patterns
        """
        if not self.is_available():
            return self._fallback_categorize_incidents(incidents_data)
        
        # Prepare incident titles and descriptions for analysis
        incidents_text = []
        for incident in incidents_data[:50]:  # Analyze up to 50 incidents for categorization
            title = incident.get('title', '')
            comments = incident.get('comments', [])
            cleaned_comments = [self._clean_text(c) for c in comments[:2]]
            incident_summary = f"Title: {title} | Comments: {' '.join(cleaned_comments)[:200]}"
            incidents_text.append(incident_summary)
        
        prompt = f"""
        Analyze these incident patterns and group them into 5-8 meaningful categories.
        Focus on technical patterns, service components, and root cause types.
        
        Incidents to analyze:
        {chr(10).join(incidents_text[:30])}
        
        For each category, provide:
        - Clear, descriptive name
        - Brief description of the pattern
        - Automation potential assessment
        
        Respond in JSON format:
        {{
            "categories": [
                {{
                    "name": "Category Name",
                    "description": "What this category represents",
                    "automation_potential": "fully_automatable|needs_review|manual",
                    "confidence": "float 0-1",
                    "typical_patterns": ["pattern1", "pattern2"]
                }}
            ]
        }}
        """
        
        try:
            # OpenAI SDK automatically handles retries, rate limiting, and exponential backoff
            response = self.client.chat.completions.create(
                model=self.config.deployment_name,
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing incident patterns and identifying automation opportunities in Azure services."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=self.config.max_tokens,
                temperature=0.2
            )
            
            result_text = response.choices[0].message.content
            print(f"OpenAI response text: {result_text[:500]}...")
            
            # Try to parse JSON with better error handling
            try:
                result_json = json.loads(result_text)
                if not isinstance(result_json, dict):
                    print(f"Error: Expected dict but got {type(result_json)}: {result_json}")
                    raise ValueError(f"Invalid response format: expected dict, got {type(result_json)}")
            except json.JSONDecodeError as e:
                print(f"JSON parsing error: {e}")
                print(f"Response text: {result_text}")
                raise
            
            categories = []
            categories_data = result_json.get('categories', [])
            if not isinstance(categories_data, list):
                print(f"Error: Expected list for categories but got {type(categories_data)}: {categories_data}")
                categories_data = []
            
            for i, cat_data in enumerate(categories_data):
                # Validate that cat_data is a dictionary
                if not isinstance(cat_data, dict):
                    print(f"Error: Category {i} is not a dict: {type(cat_data)} = {cat_data}")
                    continue
                
                # Count incidents matching this category
                matching_incidents = self._match_incidents_to_category(
                    incidents_data, cat_data.get('typical_patterns', []), cat_data.get('name', '')
                )
                
                categories.append(IncidentCategory(
                    name=cat_data.get('name', 'Unknown'),
                    description=cat_data.get('description', ''),
                    incident_count=len(matching_incidents),
                    automation_potential=cat_data.get('automation_potential', 'needs_review'),
                    confidence=float(cat_data.get('confidence', 0.5)),
                    estimated_effort_hours=self._calculate_effort_reduction(matching_incidents),
                    review_reasons=[],
                    sample_incidents=matching_incidents[:3]
                ))
            
            return categories
            
        except Exception as e:
            print(f"Error in AI categorization (after OpenAI SDK retries): {e}")
            return self._fallback_categorize_incidents(incidents_data)
    
    def assess_automation_potential(self, category_name: str, sample_incidents: List[Dict[str, Any]]) -> AutomationAssessment:
        """
        Assess the automation potential for a category of incidents
        """
        if not self.is_available() or not sample_incidents:
            return self._fallback_automation_assessment(category_name, sample_incidents)
        
        # Prepare sample incident data
        samples_text = []
        for incident in sample_incidents[:5]:  # Analyze up to 5 samples
            title = incident.get('title', '')
            comments = incident.get('comments', [])
            cleaned_comments = [self._clean_text(c) for c in comments]
            sample_text = f"Title: {title} | Resolution: {' '.join(cleaned_comments)[:300]}"
            samples_text.append(sample_text)
        
        prompt = f"""
        Analyze these sample incidents from the "{category_name}" category and assess automation potential.
        
        Sample incidents:
        {chr(10).join(samples_text)}
        
        Determine:
        1. Can these be fully automated?
        2. What tools/technologies would be needed?
        3. What human tasks could be eliminated?
        4. What factors prevent full automation?
        5. Estimated effort reduction per incident
        
        Respond in JSON format:
        {{
            "is_automatable": true/false,
            "automation_type": "fully_automatable|needs_review|manual",
            "confidence": "float 0-1",
            "effort_reduction_hours": "float - hours saved per incident",
            "required_tools": ["Kusto", "App Insights", "Geneva", "etc"],
            "blocking_factors": ["factors that prevent automation"],
            "automation_steps": ["step1", "step2", "step3"]
        }}
        """
        
        try:
            # OpenAI SDK automatically handles retries, rate limiting, and exponential backoff
            response = self.client.chat.completions.create(
                model=self.config.deployment_name,
                messages=[
                    {"role": "system", "content": "You are an expert at Azure service automation and identifying opportunities to automate incident resolution."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=self.config.max_tokens,
                temperature=0.1
            )
            
            result_text = response.choices[0].message.content
            result_json = json.loads(result_text)
            
            return AutomationAssessment(
                is_automatable=result_json.get('is_automatable', False),
                automation_type=result_json.get('automation_type', 'needs_review'),
                confidence=float(result_json.get('confidence', 0.5)),
                effort_reduction_hours=float(result_json.get('effort_reduction_hours', 1.0)),
                required_tools=result_json.get('required_tools', []),
                blocking_factors=result_json.get('blocking_factors', []),
                automation_steps=result_json.get('automation_steps', [])
            )
            
        except Exception as e:
            print(f"Error in automation assessment (after OpenAI SDK retries): {e}")
            return self._fallback_automation_assessment(category_name, sample_incidents)
    
    def _clean_text(self, text: str) -> str:
        """Clean text by removing HTML tags and normalizing whitespace"""
        if not text:
            return ""
        
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s\.,!?;:()\-]', '', text)
        
        return text.strip()
    
    def _match_incidents_to_category(self, incidents: List[Dict[str, Any]], 
                                   patterns: List[str], category_name: str) -> List[str]:
        """Match incidents to a category based on patterns"""
        matched = []
        
        for incident in incidents:
            title = incident.get('title', '').lower()
            
            # Simple pattern matching - in real implementation this would be more sophisticated
            if any(pattern.lower() in title for pattern in patterns):
                matched.append(incident.get('incident_id', ''))
            elif any(keyword in title for keyword in category_name.lower().split()):
                matched.append(incident.get('incident_id', ''))
        
        return matched
    
    def _calculate_effort_reduction(self, incidents_data: List[Dict[str, Any]]) -> float:
        """Calculate actual effort reduction based on incident durations"""
        total_reduction_minutes = 0
        
        for incident in incidents_data:
            duration_minutes = incident.get('duration_minutes', 0) or 0
            
            # Classify incident to determine reduction potential
            # For simplicity in fallback, assume most incidents have some automation potential
            # In practice, this would use the actual classification logic
            total_reduction_minutes += duration_minutes * 0.7  # Assume 70% automation potential
        
        # Convert to hours
        return total_reduction_minutes / 60.0
    
    def _fallback_classify_incident(self, title: str, comments: List[str], 
                                  severity: float, duration_minutes: int, changed_by_data: List[str] = None) -> IncidentClassification:
        """Fallback classification using keyword matching"""
        all_text = (title + " " + " ".join(comments)).lower()
        
        # Basic keyword-based classification
        if any(keyword in all_text for keyword in ['false positive', 'duplicate', 'self resolved', 'noise']):
            return IncidentClassification('noise', 0.7, 'Keyword-based classification', ['noise indicators'])
        elif any(keyword in all_text for keyword in ['kusto', 'app insights', 'geneva', 'monitoring']):
            return IncidentClassification('fully_automatable', 0.6, 'Contains automation tools', ['automation tools'])
        elif len(comments) > 5 or 'investigation' in all_text:
            return IncidentClassification('needs_review', 0.6, 'Complex incident', ['complexity indicators'])
        else:
            return IncidentClassification('manual', 0.5, 'Default classification', [])
    
    def _fallback_categorize_incidents(self, incidents_data: List[Dict[str, Any]]) -> List[IncidentCategory]:
        """Fallback categorization using pattern matching"""
        categories = {}
        
        for incident in incidents_data:
            title = incident.get('title', '')
            
            # Simple categorization based on title patterns
            if 'quota' in title.lower() or 'capacity' in title.lower():
                category = 'Quota and Capacity Issues'
            elif 'premium' in title.lower() or 'datarole' in title.lower():
                category = 'ElasticPremium DataRole Issues'
            elif 'api' in title.lower() or 'hub' in title.lower():
                category = 'API and Hub Issues'
            elif 'ddos' in title.lower() or 'attack' in title.lower():
                category = 'Security and DDoS'
            elif 'static' in title.lower() or 'swa' in title.lower():
                category = 'Static Web Apps'
            elif 'linux' in title.lower():
                category = 'Linux Instance Issues'
            elif 'function' in title.lower():
                category = 'Azure Functions'
            elif 'billing' in title.lower() or 'usage' in title.lower():
                category = 'Billing and Usage'
            else:
                category = 'Other Issues'
            
            if category not in categories:
                categories[category] = []
            categories[category].append(incident)
        
        result = []
        for name, incidents in categories.items():
            # Calculate actual effort reduction based on incident durations
            actual_effort = self._calculate_effort_reduction(incidents)
            
            result.append(IncidentCategory(
                name=name,
                description=f"Incidents related to {name.lower()}",
                incident_count=len(incidents),
                automation_potential='needs_review',
                confidence=0.5,
                estimated_effort_hours=actual_effort,
                review_reasons=['Pattern-based categorization'],
                sample_incidents=[inc.get('incident_id', '') for inc in incidents[:3]]
            ))
        
        return result
    
    def _fallback_automation_assessment(self, category_name: str, 
                                      sample_incidents: List[Dict[str, Any]]) -> AutomationAssessment:
        """Fallback automation assessment using actual incident data"""
        # Calculate average effort reduction per incident based on actual durations
        total_duration = sum(inc.get('duration_minutes', 0) or 0 for inc in sample_incidents)
        avg_duration_hours = (total_duration / len(sample_incidents) / 60.0) if sample_incidents else 1.5
        
        return AutomationAssessment(
            is_automatable=True,
            automation_type='needs_review',
            confidence=0.5,
            effort_reduction_hours=avg_duration_hours * 0.7,  # Assume 70% automation potential
            required_tools=['Kusto', 'Monitoring'],
            blocking_factors=['Requires human judgment'],
            automation_steps=['Analyze patterns', 'Implement monitoring', 'Create automation rules']
        )
    
    def categorize_manual_incidents_by_title(self, manual_incidents: List[Dict[str, Any]]) -> List[IncidentCategory]:
        """
        Phase 2: Categorize manual incidents by title patterns
        """
        if not self.is_available():
            return self._fallback_categorize_by_title(manual_incidents)
        
        # Prepare incident titles for analysis
        incident_titles = [inc['title'] for inc in manual_incidents]
        titles_text = "\n".join([f"{i+1}. {title}" for i, title in enumerate(incident_titles)])
        
        prompt = f"""
        Analyze these manual incident titles and group them into categories based on similar patterns, root causes, or problem types.
        
        Incident Titles:
        {titles_text}
        
        Return categories as JSON in this format:
        {{
            "categories": [
                {{
                    "name": "Category Name",
                    "description": "Description of the category",
                    "typical_patterns": ["pattern1", "pattern2"],
                    "incident_indices": [1, 3, 5]
                }}
            ]
        }}
        
        Focus on grouping by:
        - Similar error types or failure modes
        - Common infrastructure components
        - Related service areas
        - Similar troubleshooting approaches needed
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.config.deployment_name,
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
            for cat_data in result_json.get('categories', []):
                # Get incidents for this category
                category_incidents = []
                for idx in cat_data.get('incident_indices', []):
                    if 1 <= idx <= len(manual_incidents):
                        category_incidents.append(manual_incidents[idx-1])
                
                categories.append(IncidentCategory(
                    name=cat_data.get('name', 'Unknown'),
                    description=cat_data.get('description', ''),
                    incident_count=len(category_incidents),
                    automation_potential='manual',  # Will be assessed in phase 3
                    confidence=1.0,
                    estimated_effort_hours=0,  # Will be calculated in phase 3
                    review_reasons=[],
                    sample_incidents=category_incidents
                ))
            
            return categories
            
        except Exception as e:
            print(f"Error in categorization: {e}")
            return self._fallback_categorize_by_title(manual_incidents)
    
    def assess_automation_potential_for_category(self, category: IncidentCategory) -> Dict[str, Any]:
        """
        Phase 3: Assess automation potential for a category using sample incidents
        """
        if not self.is_available():
            return self._fallback_automation_assessment_for_category(category)
        
        # Take up to 10 sample incidents
        sample_incidents = category.sample_incidents[:10]
        
        # Prepare incident details for analysis
        incident_details = []
        for i, inc in enumerate(sample_incidents):
            comments_text = " ".join(inc.get('comments', [])[:5])  # First 5 comments
            incident_details.append(f"""
            Incident {i+1}:
            Title: {inc.get('title', 'N/A')}
            Duration: {inc.get('duration_minutes', 0)} minutes
            Comments: {comments_text[:500]}...
            """)
        
        incidents_text = "\n".join(incident_details)
        
        prompt = f"""
        Analyze these {len(sample_incidents)} manual incidents from the category "{category.name}" and assess automation potential.
        
        {incidents_text}
        
        For each incident, determine if it is:
        - fully_automatable: Can be completely automated using standard tools
        - needs_review: Requires human judgment or complex analysis
        
        For incidents that need review, identify what specific human actions were required.
        
        Return as JSON:
        {{
            "overall_assessment": "fully_automatable" or "needs_review",
            "confidence": 0.0-1.0,
            "fully_automatable_count": number,
            "needs_review_count": number,
            "human_actions_required": ["action1", "action2"],
            "automation_opportunities": ["opportunity1", "opportunity2"],
            "required_tools": ["tool1", "tool2"]
        }}
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.config.deployment_name,
                messages=[
                    {"role": "system", "content": "You are an expert at assessing automation potential for incident resolution workflows."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1500,
                temperature=0.2
            )
            
            result_text = response.choices[0].message.content
            return json.loads(result_text)
            
        except Exception as e:
            print(f"Error in automation assessment: {e}")
            return self._fallback_automation_assessment_for_category(category)
    
    def _fallback_categorize_by_title(self, manual_incidents: List[Dict[str, Any]]) -> List[IncidentCategory]:
        """Fallback categorization using keyword matching"""
        # Simple keyword-based categorization
        categories = {}
        
        for inc in manual_incidents:
            title = inc.get('title', '').lower()
            category_name = 'Other'
            
            if any(word in title for word in ['timeout', 'slow', 'performance']):
                category_name = 'Performance Issues'
            elif any(word in title for word in ['connection', 'network', 'dns']):
                category_name = 'Connectivity Issues'
            elif any(word in title for word in ['certificate', 'ssl', 'auth']):
                category_name = 'Authentication/Certificate Issues'
            elif any(word in title for word in ['deployment', 'build', 'publish']):
                category_name = 'Deployment Issues'
            
            if category_name not in categories:
                categories[category_name] = []
            categories[category_name].append(inc)
        
        result = []
        for name, incidents in categories.items():
            result.append(IncidentCategory(
                name=name,
                description=f"Incidents related to {name.lower()}",
                incident_count=len(incidents),
                automation_potential='manual',
                confidence=0.5,
                estimated_effort_hours=0,
                review_reasons=[],
                sample_incidents=incidents
            ))
        
        return result
    
    def _fallback_automation_assessment_for_category(self, category: IncidentCategory) -> Dict[str, Any]:
        """Fallback automation assessment"""
        return {
            "overall_assessment": "needs_review",
            "confidence": 0.5,
            "fully_automatable_count": 0,
            "needs_review_count": len(category.sample_incidents),
            "human_actions_required": ["Manual investigation required"],
            "automation_opportunities": ["Pattern analysis", "Monitoring improvements"],
            "required_tools": ["Kusto", "Monitoring"]
        }