import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app

@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    return app

@pytest.fixture
def client(app):
    return app.test_client()

def test_dashboard_route(client):
    response = client.get('/')
    assert response.status_code == 200
    assert b'Dashboard' in response.data or b'RainHarvest' in response.data

def test_buildings_list_route(client):
    response = client.get('/buildings/')
    assert response.status_code == 200
    assert b'Buildings' in response.data

def test_buildings_create_get(client):
    response = client.get('/buildings/create')
    assert response.status_code == 200
    assert b'Add Building' in response.data

def test_catchment_areas_list(client):
    response = client.get('/catchment-areas/')
    assert response.status_code == 200
    assert b'Catchment' in response.data

def test_tanks_list(client):
    response = client.get('/tanks/')
    assert response.status_code == 200
    assert b'Tanks' in response.data

def test_installations_list(client):
    response = client.get('/installations/')
    assert response.status_code == 200
    assert b'Installation' in response.data

def test_rainfall_list(client):
    response = client.get('/rainfall/')
    assert response.status_code == 200
    assert b'Rainfall' in response.data

def test_water_collection_list(client):
    response = client.get('/water-collection/')
    assert response.status_code == 200
    assert b'Water Collection' in response.data

def test_maintenance_list(client):
    response = client.get('/maintenance/')
    assert response.status_code == 200
    assert b'Maintenance' in response.data

def test_estimator_route(client):
    response = client.get('/estimator/')
    assert response.status_code == 200
    assert b'Estimator' in response.data

def test_compare_route(client):
    response = client.get('/compare/')
    assert response.status_code == 200
    assert b'Compare' in response.data

def test_import_export_route(client):
    response = client.get('/import-export/')
    assert response.status_code == 200
    assert b'Import' in response.data or b'Export' in response.data

def test_health_route(client):
    response = client.get('/health')
    assert response.status_code in [200, 503]
    data = response.get_json()
    assert 'connected' in data
    assert 'version' in data

def test_health_ui_route(client):
    response = client.get('/health/ui')
    assert response.status_code == 200
    assert b'Health' in response.data

def test_404_route(client):
    response = client.get('/nonexistent-page')
    assert response.status_code == 404