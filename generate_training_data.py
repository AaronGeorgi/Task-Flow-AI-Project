import csv
import random
import os

os.makedirs('training', exist_ok=True)
os.makedirs('models', exist_ok=True)
os.makedirs('ai', exist_ok=True)

random.seed(42)

categories = {
    'Strategy': [
        ("Finalize Q3 Roadmap Deck", "Prepare executive slide deck outlining strategic objectives, key results, and resource allocations for Q3 leadership review."),
        ("Corporate Governance Review", "Audit governance policies and board meeting schedule for upcoming fiscal year compliance."),
        ("Market Expansion Strategy", "Analyze market readiness and regulatory hurdles for expansion into European enterprise sectors."),
        ("Executive KPI Dashboard Prep", "Compile high-level strategic KPI data points for monthly executive committee review."),
        ("Competitive Landscape Analysis", "Evaluate top 5 competitor product features and market positioning changes in Q2.")
    ],
    'Growth': [
        ("Review Onboarding Flow Copy", "Audit user onboarding screens to improve sign-up activation rate and clarity."),
        ("Referral Program Launch", "Design and roll out referral reward mechanism for active workspace accounts."),
        ("Email Newsletter Overhaul", "Redesign weekly digest email template and improve click-through conversion rate."),
        ("Conversion Rate Optimization Test", "Run A/B test on pricing table layout to optimize enterprise tier upgrades."),
        ("Viral Loop Experiment Design", "Implement invite-a-teammate incentive modal inside task workspace view.")
    ],
    'Platform': [
        ("Fix Customer Authentication Issue", "Resolve timeout and token refresh failure in customer authentication microservice under high concurrency."),
        ("Fix Billing Webhook Retries", "Resolve timeout exception handling when Stripe webhooks fail under heavy load."),
        ("Database Indexing & Optimization", "Add compound indices to tasks table to speed up workspace search queries."),
        ("Microservice Containerization", "Dockerize background worker process and optimize container build image sizes."),
        ("OAuth2 Security Audit", "Verify token expiration, refresh handling, and scope checks across API endpoints.")
    ],
    'Design System': [
        ("Design New Empty States", "Create custom vector illustrations and encouraging copy for empty task lists."),
        ("Design Token Standardisation", "Extract raw hex colors and pixel values into scalable CSS design tokens."),
        ("Dark Theme Accessibility Audit", "Check contrast ratios across all dark mode UI components for WCAG AAA compliance."),
        ("Icon Library Expansion", "Add 25 new SVG icons for status badges, navigation menus, and task priorities."),
        ("Component Library V2 Release", "Refactor dropdowns, modals, and tooltips into modular reusable UI components.")
    ],
    'Ops': [
        ("Draft Investor Update", "Compile monthly progress report including MRR, active workspace metrics, and burn rate."),
        ("Financial Quarterly Reconciliation", "Reconcile vendor invoices against department operational budgets for Q2."),
        ("Vendor Contract Reviews", "Review SaaS software subscription renewals and negotiate enterprise pricing terms."),
        ("Office Network Security Upgrade", "Configure VLAN segregation and WPA3 enterprise encryption on office Wi-Fi."),
        ("Legal Compliance Checklist", "Ensure workspace privacy terms comply with updated regional data protection laws.")
    ],
    'Research': [
        ("Customer Interview Synthesis", "Synthesize feedback transcripts from 12 customer interviews regarding task filters."),
        ("User Testing Session Analysis", "Analyze screen recordings from usability testing of new calendar grid view."),
        ("Competitor Pricing Benchmark", "Map competitor tier limits, seat pricing, and feature paywalls."),
        ("Churn Factor Deep Dive", "Analyze cancelled account survey responses to identify top product friction points."),
        ("Usability Heuristic Evaluation", "Perform heuristic evaluation of task creation modal and list filtering controls.")
    ]
}

difficulties = ['Low', 'Medium', 'High']
priorities = ['Low', 'Medium', 'High', 'Urgent']

employees = [
    {"name": "Alex Morgan", "role": "Owner", "skills": ["strategy", "ops", "leadership", "management", "analytics", "finance"], "exp": 8, "cat": "Strategy", "avail": 100},
    {"name": "Priya Kapoor", "role": "Manager", "skills": ["research", "interviews", "analysis", "onboarding", "copy", "growth", "product"], "exp": 6, "cat": "Research", "avail": 75},
    {"name": "Diego Alvarez", "role": "Viewer", "skills": ["design", "ui", "ux", "figma", "prototype", "wireframe", "frontend"], "exp": 5, "cat": "Design System", "avail": 82},
    {"name": "Jordan Reyes", "role": "Viewer", "skills": ["growth", "seo", "marketing", "conversion", "analytics", "copy"], "exp": 4, "cat": "Growth", "avail": 90},
    {"name": "Marcus Feld", "role": "Viewer", "skills": ["platform", "analytics", "migration", "data", "backend", "python", "api", "authentication"], "exp": 7, "cat": "Platform", "avail": 82},
    {"name": "Sam Liu", "role": "Viewer", "skills": ["frontend", "javascript", "css", "testing", "documentation", "react", "qa"], "exp": 4, "cat": "Testing / QA", "avail": 82},
    {"name": "Elena Rostova", "role": "Viewer", "skills": ["operations", "reporting", "finance", "investor", "ops", "compliance"], "exp": 6, "cat": "Ops", "avail": 100},
    {"name": "Sarah Jenkins", "role": "Manager", "skills": ["development", "backend", "python", "api", "authentication", "debugging", "database"], "exp": 8, "cat": "Development", "avail": 90},
    {"name": "David Vance", "role": "Viewer", "skills": ["data analysis", "reporting", "sql", "python", "powerbi", "dashboards"], "exp": 5, "cat": "Data Analysis", "avail": 75},
    {"name": "Emily Chen", "role": "Viewer", "skills": ["testing", "qa", "automation", "cypress", "documentation", "support"], "exp": 3, "cat": "Testing / QA", "avail": 95}
]

# 1. Generate tasks_training_data.csv (250 records) without deadline_risk
task_rows = []
task_id = 1

for i in range(250):
    cat = random.choice(list(categories.keys()))
    title_template, desc_template = random.choice(categories[cat])
    
    variation_suffix = f" (Phase {random.randint(1, 4)})" if i % 3 == 0 else ""
    title = title_template + variation_suffix
    desc = desc_template + f" Priority focus on target deliverables and team milestone {i+1}."
    
    diff = random.choices(difficulties, weights=[0.3, 0.45, 0.25])[0]
    prio = random.choices(priorities, weights=[0.25, 0.35, 0.25, 0.15])[0]
    days_rem = random.randint(1, 14)
    emp = random.choice(employees)
    assignee = emp["name"]
    
    if diff == 'Low':
        est_hours = round(random.uniform(1.0, 4.0), 1)
    elif diff == 'Medium':
        est_hours = round(random.uniform(3.5, 8.0), 1)
    else:
        est_hours = round(random.uniform(6.0, 16.0), 1)
        
    cat_multiplier = 1.15 if cat in ['Platform', 'Strategy'] else (0.9 if cat in ['Design System', 'Ops'] else 1.0)
    diff_mult = 0.85 if diff == 'Low' else (1.05 if diff == 'Medium' else 1.35)
    prio_mult = 0.9 if prio == 'Urgent' else (0.95 if prio == 'High' else 1.05)
    noise = random.gauss(0, 0.4)
    
    actual_hours = max(0.5, round(est_hours * diff_mult * cat_multiplier * prio_mult + noise, 1))

    task_rows.append({
        'task_id': task_id,
        'task_title': title,
        'description': desc,
        'category': cat,
        'difficulty': diff,
        'priority': prio,
        'days_remaining': days_rem,
        'estimated_hours': est_hours,
        'assignee': assignee,
        'actual_hours': actual_hours
    })
    task_id += 1

fieldnames_tasks = ['task_id', 'task_title', 'description', 'category', 'difficulty', 'priority', 'days_remaining', 'estimated_hours', 'assignee', 'actual_hours']

with open('training/tasks_training_data.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames_tasks)
    writer.writeheader()
    writer.writerows(task_rows)

print(f"Successfully generated {len(task_rows)} records in training/tasks_training_data.csv")

# 2. Generate employee_task_history.csv (250 records for employee evaluation training)
history_rows = []
history_id = 1

for task in task_rows:
    for emp in employees:
        # Determine skill overlap
        desc_lower = (task['task_title'] + " " + task['description']).lower()
        matched_skills = [s for s in emp['skills'] if s in desc_lower]
        skill_match_ratio = min(1.0, len(matched_skills) / max(1, len(emp['skills'])))
        
        cat_match = 1 if (emp['cat'] == task['category'] or (emp['cat'] == 'Development' and task['category'] == 'Platform')) else 0
        exp_years = emp['exp']
        sim_tasks = random.randint(3, 20) if cat_match else random.randint(0, 5)
        
        # Base success rate for employee
        hist_success_rate = round(random.uniform(0.75, 0.98), 2)
        workload = random.randint(0, 3)
        avail = emp['avail']
        
        # Calculate target performance score (0 - 100)
        score = 50 + (cat_match * 20) + (skill_match_ratio * 15) + (exp_years * 1.5) + (sim_tasks * 0.5) + (hist_success_rate * 10) - (workload * 4) + (avail * 0.05) + random.gauss(0, 2)
        final_score = min(99.0, max(20.0, round(score, 1)))
        
        history_rows.append({
            'history_id': history_id,
            'employee_name': emp['name'],
            'task_id': task['task_id'],
            'category': task['category'],
            'difficulty': task['difficulty'],
            'priority': task['priority'],
            'estimated_hours': task['estimated_hours'],
            'skill_match_ratio': round(skill_match_ratio, 2),
            'category_match': cat_match,
            'experience_years': exp_years,
            'similar_tasks_count': sim_tasks,
            'historical_success_rate': hist_success_rate,
            'workload_active_tasks': workload,
            'availability_pct': avail,
            'suitability_score': final_score
        })
        history_id += 1

fieldnames_history = [
    'history_id', 'employee_name', 'task_id', 'category', 'difficulty', 'priority', 
    'estimated_hours', 'skill_match_ratio', 'category_match', 'experience_years', 
    'similar_tasks_count', 'historical_success_rate', 'workload_active_tasks', 
    'availability_pct', 'suitability_score'
]

with open('training/employee_task_history.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames_history)
    writer.writeheader()
    writer.writerows(history_rows)

print(f"Successfully generated {len(history_rows)} records in training/employee_task_history.csv")

