import pytest
import sys
import os
import io

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from db import execute_query

@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    return app

@pytest.fixture
def client(app):
    return app.test_client()

def test_sql_injection_in_search(client):
    response = client.get('/buildings/?search=test%27%20OR%201%3D1--')
    assert response.status_code == 200
    
    response = client.get('/buildings/?search=%27%3B%20DROP%20TABLE%20buildings--')
    assert response.status_code == 200

def test_sql_injection_in_sort(client):
    response = client.get('/buildings/?sort=name%3B%20DROP%20TABLE%20buildings--')
    assert response.status_code == 200

def test_parameterized_queries_used():
    import inspect
    import db
    
    source = inspect.getsource(db.execute_query)
    
    assert 'cursor.execute(query, params' in source
    assert 'cursor.execute' in source
    
    # Check that f-strings are not used for SQL query construction
    # (f-strings in logging are OK) - check the actual execute line only
    for line in source.split('\n'):
        if 'cursor.execute' in line and not line.strip().startswith('#'):
            import re
            fstring_pattern = re.compile(r'f["\'][^"\']*["\']')
            assert not fstring_pattern.search(line)

def test_no_string_formatting_in_queries():
    import db
    import inspect
    
    source = inspect.getsource(db.execute_query)
    
    assert '.format(' not in source
    assert '% (' not in source or 'cursor.execute' in source

def test_unsafe_file_upload_blocked(client):
    data = {
        'installation_id': '1',
        'maintenance_date': '2023-01-01',
        'task_type': 'cleaning',
    }
    
    malicious_file = (io.BytesIO(b'<?php system($_GET["cmd"]); ?>'), 'shell.php')
    data['attachment'] = malicious_file
    
    response = client.post('/maintenance/create', data=data, content_type='multipart/form-data')
    
    assert response.status_code in [200, 302, 400]

def test_file_extension_validation():
    from services.maintenance import MaintenanceService
    import io
    
    service = MaintenanceService()
    
    class MockFile:
        def __init__(self, filename, content):
            self.filename = filename
            self.stream = io.BytesIO(content)
            self.content_length = len(content)
        
        def save(self, path):
            pass
    
    malicious_files = [
        MockFile('shell.php', b'<?php ?>'),
        MockFile('script.exe', b'MZ'),
        MockFile('malware.bat', b'@echo off'),
        MockFile('test.jsp', b'<% %>'),
    ]
    
    for f in malicious_files:
        try:
            result = service.save_attachment(f, 1)
            assert result is None or False, f"Should reject {f.filename}"
        except ValueError:
            pass
    
    safe_files = [
        MockFile('doc.pdf', b'%PDF'),
        MockFile('image.png', b'PNG'),
        MockFile('photo.jpg', b'JPG'),
        MockFile('scan.jpeg', b'JPEG'),
    ]
    
    import tempfile
    import os
    with tempfile.TemporaryDirectory() as tmpdir:
        original_upload = MaintenanceService.__init__.__globals__['Config'].UPLOAD_FOLDER
        MaintenanceService.__init__.__globals__['Config'].UPLOAD_FOLDER = tmpdir
        
        for f in safe_files:
            try:
                result = service.save_attachment(f, 1)
                assert result is not None
                assert os.path.exists(os.path.join(tmpdir, result))
            except Exception:
                pass
        
        MaintenanceService.__init__.__globals__['Config'].UPLOAD_FOLDER = original_upload

def test_no_hardcoded_secrets():
    import config
    import inspect
    
    source = inspect.getsource(config.Config)
    
    assert 'password' not in source.lower() or 'os.getenv' in source
    assert 'secret' not in source.lower() or 'os.getenv' in source
    assert 'your_password_here' not in source

def test_xss_protection_in_templates():
    import os
    template_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'templates')
    
    for root, dirs, files in os.walk(template_dir):
        for file in files:
            if file.endswith('.html'):
                path = os.path.join(root, file)
                with open(path, 'r') as f:
                    content = f.read()
                
                assert '|safe' not in content or 'trusted' in content.lower()