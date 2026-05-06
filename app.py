from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
import requests
import os
import hashlib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)
CORS(app)

CEIPAL_SUBDOMAIN = 'talenthirecls8'
CEIPAL_API_KEY   = 'f10390a9b03e7a58669692d8e0993899d15f57f5984d1de7e1'
CEIPAL_USERNAME  = 'it@inteliblue.com'
CEIPAL_PASSWORD  = 'BRIrkI@8fi09874512'

ceipal_token = None

def get_ceipal_token():
    global ceipal_token
    url = f"https://{CEIPAL_SUBDOMAIN}.ceipal.com/index.php/APIController/v1/auth"
    
    # Try method 1: JSON body
    try:
        res = requests.post(url, json={
            'api_key': CEIPAL_API_KEY,
            'username': CEIPAL_USERNAME,
            'password': CEIPAL_PASSWORD
        }, timeout=15)
        print(f"Method1 status: {res.status_code}, body: {res.text[:300]}")
        if res.status_code == 200 and res.text.strip():
            data = res.json()
            token = data.get('access_token') or data.get('token') or data.get('data', {}).get('access_token')
            if token:
                ceipal_token = token
                return token
    except Exception as e:
        print(f"Method1 error: {e}")

    # Try method 2: Form data
    try:
        res = requests.post(url, data={
            'api_key': CEIPAL_API_KEY,
            'username': CEIPAL_USERNAME,
            'password': CEIPAL_PASSWORD
        }, timeout=15)
        print(f"Method2 status: {res.status_code}, body: {res.text[:300]}")
        if res.status_code == 200 and res.text.strip():
            data = res.json()
            token = data.get('access_token') or data.get('token') or data.get('data', {}).get('access_token')
            if token:
                ceipal_token = token
                return token
    except Exception as e:
        print(f"Method2 error: {e}")

    # Try method 3: MD5 hashed password
    try:
        md5_pass = hashlib.md5(CEIPAL_PASSWORD.encode()).hexdigest()
        res = requests.post(url, json={
            'api_key': CEIPAL_API_KEY,
            'username': CEIPAL_USERNAME,
            'password': md5_pass
        }, timeout=15)
        print(f"Method3 status: {res.status_code}, body: {res.text[:300]}")
        if res.status_code == 200 and res.text.strip():
            data = res.json()
            token = data.get('access_token') or data.get('token') or data.get('data', {}).get('access_token')
            if token:
                ceipal_token = token
                return token
    except Exception as e:
        print(f"Method3 error: {e}")

    return None

def ceipal_get(endpoint, params=None):
    global ceipal_token
    if not ceipal_token:
        get_ceipal_token()
    url = f"https://{CEIPAL_SUBDOMAIN}.ceipal.com/index.php/APIController/v1/{endpoint}"
    headers = {'Authorization': f'Bearer {ceipal_token}'}
    res = requests.get(url, headers=headers, params=params, timeout=15)
    if res.status_code == 401:
        get_ceipal_token()
        headers = {'Authorization': f'Bearer {ceipal_token}'}
        res = requests.get(url, headers=headers, params=params, timeout=15)
    if res.text.strip():
        return res.json()
    return {}

@app.route('/')
def index():
    return send_from_directory(BASE_DIR, 'index.html')

@app.route('/api/debug')
def debug():
    try:
        # Test raw auth response
        url = f"https://{CEIPAL_SUBDOMAIN}.ceipal.com/index.php/APIController/v1/auth"
        res = requests.post(url, json={
            'api_key': CEIPAL_API_KEY,
            'username': CEIPAL_USERNAME,
            'password': CEIPAL_PASSWORD
        }, timeout=15)
        return jsonify({
            'auth_status_code': res.status_code,
            'auth_response': res.text[:500],
            'auth_headers': dict(res.headers),
            'credentials_used': {
                'username': CEIPAL_USERNAME,
                'api_key_preview': CEIPAL_API_KEY[:15],
                'password_length': len(CEIPAL_PASSWORD)
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/candidates')
def get_candidates():
    try:
        data = ceipal_get('applicants')
        candidates = data.get('data') or data.get('applicants') or (data if isinstance(data, list) else [])
        return jsonify({'success': True, 'candidates': candidates, 'total': len(candidates)})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/requisitions')
def get_requisitions():
    try:
        data = ceipal_get('jobpostings')
        jobs = data.get('data') or data.get('jobs') or []
        return jsonify({'success': True, 'requisitions': jobs})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'service': 'Inteliblue Approval Dashboard'})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
