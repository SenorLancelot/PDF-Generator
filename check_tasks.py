#!/usr/bin/env python3
"""
Simple script to check if Celery tasks are properly registered
"""

from tasks.celery_app import celery_app

print("=== Registered Celery Tasks ===")
for task_name in sorted(celery_app.tasks.keys()):
    if not task_name.startswith('celery.'):  # Skip built-in tasks
        print(f"✓ {task_name}")

print(f"\nTotal registered tasks: {len([t for t in celery_app.tasks.keys() if not t.startswith('celery.')])}")

# Check if our specific task is registered
target_task = 'tasks.pdf_tasks.generate_pdf_task'
if target_task in celery_app.tasks:
    print(f"✅ Target task '{target_task}' is registered!")
else:
    print(f"❌ Target task '{target_task}' is NOT registered!")
    print("Available tasks:")
    for task in celery_app.tasks.keys():
        if 'pdf' in task.lower():
            print(f"  - {task}")
