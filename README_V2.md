# IcM Automation Analyzer V2

Version 2 of the IcM Automation Score analyzer - generates comprehensive HTML reports to identify automation opportunities for IcM incidents.

## Overview

This tool analyzes IcM incidents from Azure Table Storage and generates an interactive HTML report showing:
- **Tenant-level** automation opportunities
- **Team-level** breakdowns with collapsible sections
- **Category-level** analysis of manual incidents with AI-powered categorization
- Detailed automation potential assessment (Mostly Automatable, Partially Automatable, Human Needed)

## Features

✨ **Key Features:**
- Fetches incident data from Azure Table Storage (`IcMAutomationAnalysis` table)
- AI-powered categorization of manual incidents using Azure OpenAI
- Multi-level analysis: Tenant → Teams → Categories
- Interactive HTML report with collapsible sections
- Automation opportunity scoring (High/Medium/Low)
- Detailed incident breakdowns with clickable IcM links

## Prerequisites

1. **Python 3.8+**
2. **Azure Table Storage Access**
   - Table: `IcMAutomationAnalysis`
   - Storage Account: `icmsummarystorage.table.core.windows.net`
3. **Azure OpenAI Access**
   - Endpoint configured in `config.json`
   - API key with access to GPT-4 deployment

## Configuration

The tool uses `config.json` for configuration:

```json
{
    "azure_openai": {
        "endpoint": "https://ajsha-m8hlsw9m-swedencentral.openai.azure.com/",
        "api_key": "your-api-key-here",
        "api_version": "2025-01-01-preview",
        "deployment_name": "gpt-4.1",
        "temperature": 0.3,
        "max_retries": 3
    }
}
```

## Installation

```bash
# Activate virtual environment
.venv\Scripts\Activate.ps1

# Install dependencies (if not already installed)
pip install -r requirements.txt
```

## Usage

### Basic Usage

Analyze all incidents for a tenant:

```bash
python icm_analyzer_v2.py --tenant "App Service (Web Apps)"
```

### Filter by Team

Analyze incidents for a specific team:

```bash
python icm_analyzer_v2.py --tenant "App Service (Web Apps)" --team "APPSERVICEWEBAPPS\AntaresManagementLoop"
```

### Limit Results

Limit the number of incidents processed:

```bash
python icm_analyzer_v2.py --tenant "App Service (Web Apps)" --limit 100
```

### Combined Options

```bash
python icm_analyzer_v2.py --tenant "App Service (Web Apps)" --team "MyTeam" --limit 50
```

## Command Line Arguments

| Argument | Required | Description | Example |
|----------|----------|-------------|---------|
| `--tenant` | Yes | OwningTenantName to analyze | `"App Service (Web Apps)"` |
| `--team` | No | Filter by specific OwningTeamName | `"APPSERVICEWEBAPPS\AntaresManagementLoop"` |
| `--limit` | No | Limit number of incidents to process | `100` |

## Output

The tool generates an HTML report with filename format:
```
icm_automation_report_v2_<TenantName>_<Timestamp>.html
```

Example: `icm_automation_report_v2_App_Service__Web_Apps__20250930_143022.html`

## Report Structure

### 1. Tenant Overview
- **Header**: Tenant name, number of teams, total incidents
- **Incident Summary KPIs**: Total Incidents | Total Human Effort | Avg TTM
- **Kind of Incidents**: Noise | Automated | Manual
- **Automation Opportunity**: Automatable vs Human Needed (with High/Medium/Low score)

### 2. Team Analysis (Collapsible)
For each team:
- **Team Header**: Team Name | Total Incidents | Human Effort | Automation Opportunity
- **Team Details** (expand/collapse):
  - Incident Summary KPIs
  - Kind of Incidents
  - Automation Opportunity breakdown

### 3. Category Analysis (Collapsible)
For each category of manual incidents:
- **Category Header**: Category Name | Total Incidents | Human Effort | Avg TTM | Automation Opportunity
- **Category Details** (expand/collapse):
  - **Mostly Automatable**: Count + reasons
  - **Partially Automatable**: Count + reasons
  - **Human Needed**: Count + reasons
  - **Tools & Scripts Used**: List of detected automation tools
  - **Sample Incidents Table**: IcM links, titles, human effort, automation status

## Automation Classification Logic

The tool uses the following logic from Table Storage data:

### Incident Types
- **Noise**: `WasNoise = true`
- **Automated**: `WasAutomated = true AND WasManuallyHandled = false`
- **Manual**: `WasManuallyHandled = true`

### Automation Potential
- **Mostly Automatable**: `CanBeAutomated = true AND AutomationPotentialLabel = 'high'`
- **Partially Automatable**: `CanBeAutomated = true AND AutomationPotentialLabel = 'low'`
- **Human Needed**: `CanBeAutomated = false`

### Automation Opportunity Score
- **High**: ≥70% of incidents are automatable
- **Medium**: 40-69% of incidents are automatable
- **Low**: <40% of incidents are automatable

## AI Categorization

For manual incidents (`WasManuallyHandled = true`), the tool:

1. **Groups by Title Patterns**: Uses Azure OpenAI to categorize incidents into 5-8 buckets based on similar patterns
2. **Samples Incidents**: Takes up to 10 sample incidents per category
3. **Analyzes Automation Potential**: Evaluates each category using existing `CanBeAutomated` and `AutomationPotentialLabel` fields
4. **Extracts Insights**: Pulls automation reasoning, tools used, and reasons from incident data

## Architecture

```
icm_analyzer_v2.py (Main Script)
    ├── table_storage_repository.py (Data Access)
    ├── azure_openai_analyzer.py (AI Analysis)
    ├── report_generator_v2.py (HTML Generation)
    └── config.py (Configuration)
```

## Key Components

### IcMAutomationAnalyzerV2
Main orchestrator that:
- Fetches incidents from Table Storage
- Organizes by team
- Calculates metrics
- Performs AI categorization
- Generates HTML report

### TableStorageIncidentRepository
Handles Azure Table Storage access:
- Connects using DefaultAzureCredential
- Queries by PartitionKey (tenant name)
- Supports filtering and limits

### AzureOpenAIAnalyzer
AI-powered analysis:
- Categorizes manual incidents by title patterns
- Groups similar incidents into categories
- Uses GPT-4 for intelligent pattern recognition

### ReportGenerator
HTML report generation:
- Creates interactive, responsive HTML
- Collapsible sections for teams and categories
- KPI cards and visualizations
- Incident tables with IcM hyperlinks

## Troubleshooting

### Authentication Issues
Ensure you have proper Azure credentials configured:
```bash
az login
```

### No Incidents Found
Check:
- Tenant name is correct (case-sensitive)
- Team name matches exactly (if filtering by team)
- Table Storage has data for the specified tenant

### AI Categorization Fails
The tool has fallback logic:
- If Azure OpenAI is unavailable, uses keyword-based categorization
- Check `config.json` for correct OpenAI endpoint and API key

### Report Not Generated
Check logs for errors:
- Ensure write permissions in current directory
- Verify all dependencies are installed

## Example Workflow

```bash
# 1. Activate environment
.venv\Scripts\Activate.ps1

# 2. Run analysis for a tenant
python icm_analyzer_v2.py --tenant "App Service (Web Apps)"

# 3. Open generated HTML report in browser
# File: icm_automation_report_v2_App_Service__Web_Apps__20250930_143022.html
```

## Differences from V1

| Feature | V1 | V2 |
|---------|----|----|
| Data Source | Kusto queries | Azure Table Storage |
| Report Structure | Team-focused | Tenant → Team → Category hierarchy |
| Categorization | Pre-defined | AI-powered dynamic categorization |
| Manual Incidents | Limited analysis | Detailed category breakdowns |
| Automation Scoring | Team-level only | Tenant, Team, and Category levels |
| Interactivity | Basic | Enhanced collapsible sections |

## Support

For issues or questions, contact the IcM Automation team.

## License

Internal Microsoft Tool
