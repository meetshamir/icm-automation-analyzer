# Azure Table Storage Fields Reference

## IcMAutomationAnalysis Table Fields Used in icm_analyzer_v2.py

### 1. Identity/Key Fields
- **`RowKey`** *(String)* - Unique incident ID
- **`PartitionKey`** *(String)* - Tenant name (e.g., "App Service (Web Apps)")
- **`OwningTeamName`** *(String)* - Team that owns the incident (e.g., "APPSERVICEWEBAPPS\AntaresManagementLoop")

### 2. Classification Fields
- **`IsNoise`** *(Boolean)* - Whether incident is noise (false positive, test, etc.)
- **`WasAutomated`** *(Boolean)* - Whether incident was handled automatically without manual intervention
- **`WasManuallyHandled`** *(Boolean)* - Whether incident required manual human intervention

### 3. Automation Analysis Fields
- **`CanBeAutomated`** *(Boolean)* - Whether the incident can potentially be automated
- **`AutomationPotential`** *(String: "high" | "low")* - Level of automation potential
  - `"high"` = 75% reduction in hours (mostly automatable)
  - `"low"` = 50% reduction in hours (partially automatable)
- **`AutomationReasoning`** *(String)* - Why it can/cannot be automated (general reasoning)
- **`CanBeAutomatedReasoning`** *(String)* - Detailed reasoning for automation potential
- **`AutomationIndicators`** *(List/Array of Strings)* - Tools, scripts, or automation used (e.g., ["AppLens", "Geneva Actions"])

### 4. Manual Handling Fields
- **`WasManuallyHandledReason`** *(String)* - Explanation of why manual handling was required
- **`ActionsPerformed`** *(String)* - Description of actions taken during incident resolution
- **`HumanInterventions`** *(String)* - Detailed description of human interventions required

### 5. Metrics Fields
- **`HumanEffortHours`** *(Float/Number)* - Total hours spent by humans on this incident
- **`DurationMinutes`** *(Integer)* - Total incident duration in minutes (Time to Mitigate)

### 6. Incident Details
- **`Title`** *(String)* - Incident title/description

---

## Field Usage Summary

### Incident Classification Logic:
```python
# Noise incidents
is_noise = incident.get('IsNoise', False)

# Automated incidents (no manual handling)
is_automated = incident.get('WasAutomated', False) and not incident.get('WasManuallyHandled', False)

# Manual incidents (require human intervention)
is_manual = incident.get('WasManuallyHandled', False)
```

### Automation Opportunity Logic:
```python
# Only applies to manual incidents
if incident.get('WasManuallyHandled', False):
    if incident.get('CanBeAutomated', False):
        if incident.get('AutomationPotential', '').lower() == 'high':
            # 75% hours reduction (mostly automatable)
            hours_saved = incident['HumanEffortHours'] * 0.75
        elif incident.get('AutomationPotential', '').lower() == 'low':
            # 50% hours reduction (partially automatable)
            hours_saved = incident['HumanEffortHours'] * 0.50
    else:
        # Human needed - no automation possible
        hours_saved = 0
```

### Metrics Calculation:
```python
# Average Time to Mitigate (TTM)
avg_ttm_hours = sum(inc['DurationMinutes'] for inc in incidents) / len(incidents) / 60

# Total Human Effort
total_effort = sum(inc['HumanEffortHours'] for inc in incidents)

# Hours Reduction Potential (only from manual incidents)
mostly_automatable_effort = sum(inc['HumanEffortHours'] for inc in manual_incidents 
                                if inc['AutomationPotential'] == 'high')
mostly_reduction = mostly_automatable_effort * 0.75

partially_automatable_effort = sum(inc['HumanEffortHours'] for inc in manual_incidents 
                                   if inc['AutomationPotential'] == 'low')
partially_reduction = partially_automatable_effort * 0.50

total_reduction = mostly_reduction + partially_reduction
```

---

## Version History
- **v2.0** (2025-09-30): Fixed `IsNoise` field name (was incorrectly using `WasNoise`)
- **v2.0** (2025-09-30): Added support for passing full incident lists to category analysis
- **v2.0** (2025-09-30): Fixed automation opportunity to only count manual incidents
