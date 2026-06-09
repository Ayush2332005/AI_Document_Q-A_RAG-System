import httpx

BASE = 'http://localhost:8000/api/v1'

# 1. Login
print('Step 1: Logging in...')
r = httpx.post(f'{BASE}/auth/login',
    json={'email': 'test@example.com', 'password': 'Test1234'})
print('Login status:', r.status_code)
token = r.json()['access_token']
print('Token OK')

headers = {'Authorization': f'Bearer {token}'}

# 2. Upload document
print('Step 2: Uploading document...')
with open(r'C:\Users\mehar\Downloads\rag-system-sqlite (1)\rag-system\text.txt', 'rb') as f:
    r2 = httpx.post(f'{BASE}/documents/upload',
        headers=headers,
        files={'file': ('test.txt', f, 'text/plain')},
        timeout=60)
print('Upload status:', r2.status_code)
print('Upload response:', r2.json())
doc_id = r2.json()['id']
print('Document ID:', doc_id)

# 3. Ask question
print('Step 3: Asking question...')
r3 = httpx.post(f'{BASE}/chat/ask',
    headers=headers,
    json={'question': 'What is machine learning?', 'document_id': doc_id},
    timeout=120)
print('Ask status:', r3.status_code)
result = r3.json()
print('Answer:', result.get('answer'))