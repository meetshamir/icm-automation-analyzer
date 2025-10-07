#!/usr/bin/env python3
"""
Debug script to examine ChangedBy data format
"""

# Based on what I saw in the previous test output, let me instead analyze the logic
# by looking at the patterns in the classification output

# From the previous run, I saw these kinds of outputs:
sample_changed_by_data = [
    # Example 1: Team that had manual incidents  
    ['sshanmugam', 'haochidu', 'AntMonFunIcmConnector', 'IcMSystem'],
    
    # Example 2: Team that was classified as automated
    ['AntMonFunIcmConnector', 'IcMSystem', 'alertingbot', 'CN=wawsalertingicm...'],
    
    # Example 3: Mixed case
    ['john.doe@microsoft.com', 'AntMonFunIcmConnector', 'IcMSystem', 'automation-agent']
]

def analyze_human_detection(changed_by_list):
    """Analyze our current human detection logic"""
    if not changed_by_list:
        return 0.0, []
    
    # Current logic: look for '@' and exclude certain keywords
    human_aliases = [cb for cb in changed_by_list if '@' in cb and not any(keyword in cb.lower() for keyword in ['monitor', 'agent', 'automation', 'workflow', 'system'])]
    non_human_entries = len(changed_by_list) - len(human_aliases)
    automation_ratio = non_human_entries / len(changed_by_list)
    
    return automation_ratio, human_aliases

def improved_human_detection(changed_by_list):
    """Improved human detection logic"""
    if not changed_by_list:
        return 0.0, []
    
    human_aliases = []
    for cb in changed_by_list:
        cb_lower = cb.lower()
        
        # Clear human indicators
        if '@' in cb and 'microsoft.com' in cb_lower:
            human_aliases.append(cb)
        # Human-like usernames (not starting with system prefixes)
        elif (not cb_lower.startswith(('cn=', 'alerting', 'ant', 'icm', 'system', 'automation', 'monitor', 'bot', 'connector', 'workflow'))
              and not any(keyword in cb_lower for keyword in ['connector', 'system', 'bot', 'automation', 'monitor', 'agent', 'workflow'])
              and len(cb) > 3
              and not cb.isupper()):  # Avoid system acronyms
            human_aliases.append(cb)
    
    non_human_entries = len(changed_by_list) - len(human_aliases)
    automation_ratio = non_human_entries / len(changed_by_list) if changed_by_list else 0
    
    return automation_ratio, human_aliases

def main():
    print("Analyzing ChangedBy detection logic with sample data:\n")
    
    for i, sample in enumerate(sample_changed_by_data, 1):
        print(f"Example {i}: {sample}")
        
        # Current logic
        current_ratio, current_humans = analyze_human_detection(sample)
        print(f"  Current logic:")
        print(f"    Human aliases: {current_humans}")
        print(f"    Automation ratio: {current_ratio:.2f}")
        print(f"    Classification: {'automated' if current_ratio >= 0.9 else 'manual'}")
        
        # Improved logic
        improved_ratio, improved_humans = improved_human_detection(sample)
        print(f"  Improved logic:")
        print(f"    Human aliases: {improved_humans}")
        print(f"    Automation ratio: {improved_ratio:.2f}")
        print(f"    Classification: {'automated' if improved_ratio >= 0.9 else 'manual'}")
        print()

if __name__ == "__main__":
    main()