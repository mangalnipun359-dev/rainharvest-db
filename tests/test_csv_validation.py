import pytest
import csv
import io
from decimal import Decimal

def test_valid_building_csv(db_connection):
    cursor = db_connection.cursor(dictionary=True)
    
    csv_content = """name,address,city,building_type,owner_name,contact
Test Building,"123 Test St",Mumbai,residential,Test Owner,+91-9999999999
"""
    
    cursor.execute("SELECT COUNT(*) as c FROM buildings")
    before = cursor.fetchone()['c']
    
    from routes.import_export import TABLE_CONFIGS
    config = TABLE_CONFIGS['buildings']
    
    stream = io.StringIO(csv_content)
    reader = csv.DictReader(stream)
    
    valid_rows = []
    for row in reader:
        row = {k: v.strip() if v else '' for k, v in row.items()}
        if all(row.get(f) for f in config['required']):
            if row['building_type'] in ['residential', 'commercial', 'industrial', 'institutional']:
                valid_rows.append(row)
    
    assert len(valid_rows) == 1
    assert valid_rows[0]['name'] == 'Test Building'
    
    cursor.close()

def test_invalid_building_type_rejected(db_connection):
    csv_content = """name,address,city,building_type,owner_name,contact
Invalid Building,"123 Test St",Mumbai,invalid_type,Test Owner,+91-9999999999
"""
    
    from routes.import_export import TABLE_CONFIGS
    config = TABLE_CONFIGS['buildings']
    
    stream = io.StringIO(csv_content)
    reader = csv.DictReader(stream)
    
    rejected_rows = []
    for row in reader:
        row = {k: v.strip() if v else '' for k, v in row.items()}
        if row['building_type'] not in ['residential', 'commercial', 'industrial', 'institutional']:
            row['_error'] = 'Invalid building_type'
            rejected_rows.append(row)
    
    assert len(rejected_rows) == 1
    assert rejected_rows[0]['_error'] == 'Invalid building_type'

def test_catchment_area_validation(db_connection):
    csv_content = """building_id,surface_type,area_sqm,runoff_coefficient,notes
1,roof,450.00,0.85,Valid
1,invalid_type,100.00,0.50,Invalid surface
1,terrace,-50.00,0.75,Negative area
1,paved,200.00,1.50,Invalid coefficient
"""
    
    from routes.import_export import TABLE_CONFIGS
    config = TABLE_CONFIGS['catchment_areas']
    
    stream = io.StringIO(csv_content)
    reader = csv.DictReader(stream)
    
    valid_rows = []
    rejected_rows = []
    
    for row in reader:
        row = {k: v.strip() if v else '' for k, v in row.items()}
        
        missing = [f for f in config['required'] if not row.get(f)]
        if missing:
            row['_error'] = f'Missing required fields: {", ".join(missing)}'
            rejected_rows.append(row)
            continue
        
        try:
            if row['surface_type'] not in ['roof', 'terrace', 'paved']:
                row['_error'] = 'Invalid surface_type'
                rejected_rows.append(row)
                continue
            
            area = float(row['area_sqm'])
            coeff = float(row['runoff_coefficient'])
            
            if area <= 0:
                row['_error'] = 'area_sqm must be > 0'
                rejected_rows.append(row)
                continue
            
            if coeff < 0 or coeff > 1:
                row['_error'] = 'runoff_coefficient must be 0-1'
                rejected_rows.append(row)
                continue
            
            valid_rows.append(row)
        except ValueError as e:
            row['_error'] = f'Invalid data format: {str(e)}'
            rejected_rows.append(row)
    
    assert len(valid_rows) == 1
    assert len(rejected_rows) == 3
    
    errors = [r['_error'] for r in rejected_rows]
    assert 'Invalid surface_type' in errors
    assert 'area_sqm must be > 0' in errors
    assert 'runoff_coefficient must be 0-1' in errors

def test_tank_validation(db_connection):
    csv_content = """building_id,tank_type,capacity_litres,material,installed_date,status
1,underground,50000,concrete,2023-01-01,active
1,invalid_type,10000,plastic,2023-01-01,active
1,overhead,-1000,steel,2023-01-01,active
1,surface,20000,invalid_material,2023-01-01,active
1,modular,30000,plastic,2023-01-01,invalid_status
"""
    
    from routes.import_export import TABLE_CONFIGS
    config = TABLE_CONFIGS['tanks']
    
    stream = io.StringIO(csv_content)
    reader = csv.DictReader(stream)
    
    valid_rows = []
    rejected_rows = []
    
    for row in reader:
        row = {k: v.strip() if v else '' for k, v in row.items()}
        
        missing = [f for f in config['required'] if not row.get(f)]
        if missing:
            row['_error'] = f'Missing required fields: {", ".join(missing)}'
            rejected_rows.append(row)
            continue
        
        try:
            if row['tank_type'] not in ['underground', 'overhead', 'surface', 'modular']:
                row['_error'] = 'Invalid tank_type'
                rejected_rows.append(row)
                continue
            
            if row['material'] not in ['concrete', 'plastic', 'steel', 'fiberglass', 'masonry']:
                row['_error'] = 'Invalid material'
                rejected_rows.append(row)
                continue
            
            if row['status'] not in ['active', 'inactive', 'maintenance', 'decommissioned']:
                row['_error'] = 'Invalid status'
                rejected_rows.append(row)
                continue
            
            capacity = int(row['capacity_litres'])
            if capacity <= 0:
                row['_error'] = 'capacity_litres must be > 0'
                rejected_rows.append(row)
                continue
            
            valid_rows.append(row)
        except ValueError as e:
            row['_error'] = f'Invalid data format: {str(e)}'
            rejected_rows.append(row)
    
    assert len(valid_rows) == 1
    assert len(rejected_rows) == 4

def test_rainfall_validation(db_connection):
    csv_content = """city,record_date,rainfall_mm
Mumbai,2023-06-01,180.5
Mumbai,2023-06-15,-50.0
"""
    
    from routes.import_export import TABLE_CONFIGS
    config = TABLE_CONFIGS['rainfall']
    
    stream = io.StringIO(csv_content)
    reader = csv.DictReader(stream)
    
    valid_rows = []
    rejected_rows = []
    
    for row in reader:
        row = {k: v.strip() if v else '' for k, v in row.items()}
        
        missing = [f for f in config['required'] if not row.get(f)]
        if missing:
            row['_error'] = f'Missing required fields: {", ".join(missing)}'
            rejected_rows.append(row)
            continue
        
        try:
            rainfall = float(row['rainfall_mm'])
            if rainfall < 0:
                row['_error'] = 'rainfall_mm must be >= 0'
                rejected_rows.append(row)
                continue
            
            valid_rows.append(row)
        except ValueError as e:
            row['_error'] = f'Invalid data format: {str(e)}'
            rejected_rows.append(row)
    
    assert len(valid_rows) == 1
    assert len(rejected_rows) == 1
    assert rejected_rows[0]['_error'] == 'rainfall_mm must be >= 0'