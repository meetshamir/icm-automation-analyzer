# Quick Start Guide - IcM Automation Analyzer V2

## Run Your First Analysis

### 1. Basic Command
```bash
python icm_analyzer_v2.py --tenant "App Service (Web Apps)"
```

### 2. What Happens?
1. ✅ Connects to Azure Table Storage
2. 🔍 Fetches all incidents for the tenant
3. 📊 Organizes by teams
4. 🤖 AI categorizes manual incidents
5. 📝 Generates interactive HTML report

### 3. Open the Report
Look for a file like:
```
icm_automation_report_v2_App_Service__Web_Apps__20250930_143022.html
```

Double-click to open in your browser!

## Common Commands

```bash
# Analyze specific team
python icm_analyzer_v2.py --tenant "App Service (Web Apps)" --team "MyTeam"

# Limit results for testing
python icm_analyzer_v2.py --tenant "App Service (Web Apps)" --limit 50

# Combined
python icm_analyzer_v2.py --tenant "App Service (Web Apps)" --team "MyTeam" --limit 100
```

## Report Navigation

1. **Tenant Overview** - Top-level metrics visible immediately
2. **Click Team Headers** - Expand to see team details
3. **Click Category Headers** - Expand to see:
   - Automation breakdown
   - Tools used
   - Sample incidents with IcM links

## Troubleshooting

**No incidents found?**
- Check tenant name spelling (case-sensitive)
- Verify access to Azure Table Storage

**AI categorization not working?**
- Tool will use fallback keyword categorization
- Check Azure OpenAI config in `config.json`

**Report not generated?**
- Check console for error messages
- Ensure write permissions in directory

## Need Help?

See full documentation in `README_V2.md`
