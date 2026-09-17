import app
import json

client = app.app.test_client()

# Test analyze task endpoint
res1 = client.post('/api/ai/analyze-task', json={
    'title': 'Prepare Student Performance Report',
    'description': 'Analyze student performance data and prepare a detailed report.',
    'difficulty': 'High',
    'priority': 'High',
    'due_date': '2026-09-15',
    'estimated_hours': 5
})

print("Analyze Task Status:", res1.status_code)
print("Analyze Task Payload:", json.dumps(res1.get_json(), indent=2))

# Test insights endpoint
res2 = client.get('/api/ai/insights')
print("AI Insights Status:", res2.status_code)
print("AI Insights Payload Summary:", json.dumps(res2.get_json()['summary'], indent=2))
