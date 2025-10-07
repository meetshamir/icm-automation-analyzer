# IcM Automation Analyzer V2 - Summary

## 🎉 What's Been Created

### Core Components

1. **icm_analyzer_v2.py** - Main analyzer script
   - Command-line interface with --tenant, --team, --limit options
   - Fetches incidents from Azure Table Storage
   - AI-powered categorization of manual incidents
   - Calculates tenant, team, and category-level metrics
   - Generates interactive HTML reports

2. **report_generator_v2.py** - HTML report generator
   - Creates comprehensive, responsive HTML reports
   - Collapsible sections for teams and categories
   - KPI cards matching the sample report design
   - Interactive JavaScript for expand/collapse functionality
   - Incident tables with hyperlinks to IcM portal

3. **test_v2_setup.py** - Configuration test script
   - Validates Azure Table Storage connectivity
   - Tests Azure OpenAI API access
   - Verifies configuration settings
   - Provides diagnostic information

### Documentation

4. **README_V2.md** - Complete documentation
   - Feature overview
   - Installation instructions
   - Detailed usage examples
   - Architecture explanation
   - Troubleshooting guide

5. **QUICKSTART_V2.md** - Quick start guide
   - Fast-track instructions for first-time users
   - Common command examples
   - Report navigation tips

## 🚀 How to Use

### 1. Test Your Setup
```bash
python test_v2_setup.py
```

### 2. Run Your First Analysis
```bash
python icm_analyzer_v2.py --tenant "App Service (Web Apps)" --limit 20
```

### 3. Open the Generated Report
Look for: `icm_automation_report_v2_*.html`

## 📊 Report Structure

```
Tenant Overview
├── Incident Summary (Total | Human Effort | Avg TTM)
├── Kind of Incidents (Noise | Automated | Manual)
└── Automation Opportunity (High/Medium/Low)

Team Analysis (Collapsible)
├── Team Header (Name | Incidents | Effort | Score)
└── Team Details
    ├── Incident Summary KPIs
    ├── Kind of Incidents
    ├── Automation Opportunity
    └── Categories (Collapsible)
        ├── Category Header (Name | Incidents | Effort | TTM | Score)
        └── Category Details
            ├── Mostly Automatable (count + reasons)
            ├── Partially Automatable (count + reasons)
            ├── Human Needed (count + reasons)
            ├── Tools & Scripts Used
            └── Sample Incidents Table (with IcM links)
```

## 🔑 Key Features

✨ **Data Source**: Azure Table Storage (IcMAutomationAnalysis)
✨ **AI Categorization**: Azure OpenAI GPT-4 for intelligent grouping
✨ **Multi-Level Analysis**: Tenant → Team → Category hierarchy
✨ **Automation Scoring**: High/Medium/Low based on automation potential
✨ **Interactive UI**: Collapsible sections for easy navigation
✨ **Direct Links**: Clickable IcM incident URLs

## 📋 Automation Classification

### From Table Storage Fields:
- **Mostly Automatable** = `CanBeAutomated=true` + `AutomationPotentialLabel='high'`
- **Partially Automatable** = `CanBeAutomated=true` + `AutomationPotentialLabel='low'`
- **Human Needed** = `CanBeAutomated=false`

### Scoring Logic:
- **High**: ≥70% automatable
- **Medium**: 40-69% automatable
- **Low**: <40% automatable

## 🛠️ Technical Stack

- **Python 3.8+**
- **Azure Table Storage** (azure-data-tables)
- **Azure OpenAI** (openai SDK)
- **Azure Identity** (DefaultAzureCredential)

## 📁 Files Created

```
IcM Automation Analyzer/
├── icm_analyzer_v2.py          # Main analyzer script
├── report_generator_v2.py      # HTML report generator
├── test_v2_setup.py            # Setup validation script
├── README_V2.md                # Full documentation
├── QUICKSTART_V2.md            # Quick start guide
└── V2_SUMMARY.md               # This file
```

## 🔄 Reusing Existing Components

The V2 analyzer leverages these existing modules:
- `table_storage_repository.py` - Azure Table Storage access
- `azure_openai_analyzer.py` - AI analysis capabilities
- `config.py` - Configuration management
- `config.json` - Azure credentials and settings

## ✅ Ready to Go!

Your IcM Automation Analyzer V2 is ready to use. Follow these steps:

1. **Test Setup**: `python test_v2_setup.py`
2. **Run Analysis**: `python icm_analyzer_v2.py --tenant "Your Tenant" --limit 50`
3. **View Report**: Open the generated HTML file in your browser

## 🎯 Example Commands

```bash
# Quick test with limited data
python icm_analyzer_v2.py --tenant "App Service (Web Apps)" --limit 20

# Full tenant analysis
python icm_analyzer_v2.py --tenant "App Service (Web Apps)"

# Specific team analysis
python icm_analyzer_v2.py --tenant "App Service (Web Apps)" --team "APPSERVICEWEBAPPS\AntaresManagementLoop"

# Combined filters
python icm_analyzer_v2.py --tenant "App Service (Web Apps)" --team "MyTeam" --limit 100
```

## 📞 Support

For questions or issues:
1. Check README_V2.md for detailed documentation
2. Run test_v2_setup.py for diagnostics
3. Review error messages in console output

---

**Happy Analyzing! 🎉**
