import csv
import os
import io
from datetime import datetime
from flask import Blueprint, render_template, request, flash, redirect, url_for, send_file, make_response
from services.buildings import building_service
from services.rainfall import rainfall_service
from services.catchment_areas import catchment_service
from services.tanks import tank_service
from services.installations import installation_service
from services.water_collection import water_collection_service
from services.maintenance import maintenance_service
from config import Config

bp = Blueprint('import_export', __name__)

TABLE_CONFIGS = {
    'buildings': {
        'service': building_service,
        'fields': ['building_id', 'name', 'address', 'city', 'building_type', 'owner_name', 'contact', 'created_at'],
        'required': ['name', 'address', 'city', 'building_type']
    },
    'catchment_areas': {
        'service': catchment_service,
        'fields': ['catchment_id', 'building_id', 'surface_type', 'area_sqm', 'runoff_coefficient', 'notes', 'created_at'],
        'required': ['building_id', 'surface_type', 'area_sqm', 'runoff_coefficient']
    },
    'tanks': {
        'service': tank_service,
        'fields': ['tank_id', 'building_id', 'tank_type', 'capacity_litres', 'material', 'installed_date', 'status', 'created_at'],
        'required': ['building_id', 'tank_type', 'capacity_litres', 'material']
    },
    'rainfall': {
        'service': rainfall_service,
        'fields': ['rainfall_id', 'city', 'record_date', 'rainfall_mm', 'created_at'],
        'required': ['city', 'record_date', 'rainfall_mm']
    }
}

@bp.route('/')
def index():
    return render_template('import_export/index.html', tables=list(TABLE_CONFIGS.keys()))

@bp.route('/export/<table_name>')
def export(table_name):
    if table_name not in TABLE_CONFIGS:
        flash('Invalid table name', 'error')
        return redirect(url_for('import_export.index'))
    
    config = TABLE_CONFIGS[table_name]
    service = config['service']
    fields = config['fields']
    
    data = service.export_csv()
    
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    
    for row in data:
        writer.writerow({k: row.get(k, '') for k in fields})
    
    output.seek(0)
    
    filename = f"{table_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=filename
    )

@bp.route('/import/<table_name>', methods=['GET', 'POST'])
def import_csv(table_name):
    if table_name not in TABLE_CONFIGS:
        flash('Invalid table name', 'error')
        return redirect(url_for('import_export.index'))
    
    config = TABLE_CONFIGS[table_name]
    service = config['service']
    required = config['required']
    fields = config['fields']
    
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file uploaded', 'error')
            return redirect(request.url)
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(request.url)
        
        if not file.filename.endswith('.csv'):
            flash('Only CSV files are allowed', 'error')
            return redirect(request.url)
        
        try:
            stream = io.StringIO(file.stream.read().decode('utf-8'))
            reader = csv.DictReader(stream)
            
            valid_rows = []
            rejected_rows = []
            
            for row_num, row in enumerate(reader, start=2):
                row = {k: v.strip() if v else '' for k, v in row.items()}
                
                missing = [f for f in required if not row.get(f)]
                if missing:
                    row['_error'] = f'Missing required fields: {", ".join(missing)}'
                    rejected_rows.append(row)
                    continue
                
                try:
                    if table_name == 'buildings':
                        if row['building_type'] not in ['residential', 'commercial', 'industrial', 'institutional']:
                            row['_error'] = 'Invalid building_type'
                            rejected_rows.append(row)
                            continue
                    
                    elif table_name == 'catchment_areas':
                        if row['surface_type'] not in ['roof', 'terrace', 'paved']:
                            row['_error'] = 'Invalid surface_type'
                            rejected_rows.append(row)
                            continue
                        row['area_sqm'] = float(row['area_sqm'])
                        row['runoff_coefficient'] = float(row['runoff_coefficient'])
                        if row['area_sqm'] <= 0:
                            row['_error'] = 'area_sqm must be > 0'
                            rejected_rows.append(row)
                            continue
                        if row['runoff_coefficient'] < 0 or row['runoff_coefficient'] > 1:
                            row['_error'] = 'runoff_coefficient must be 0-1'
                            rejected_rows.append(row)
                            continue
                    
                    elif table_name == 'tanks':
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
                        row['capacity_litres'] = int(row['capacity_litres'])
                        if row['capacity_litres'] <= 0:
                            row['_error'] = 'capacity_litres must be > 0'
                            rejected_rows.append(row)
                            continue
                    
                    elif table_name == 'rainfall':
                        row['rainfall_mm'] = float(row['rainfall_mm'])
                        if row['rainfall_mm'] < 0:
                            row['_error'] = 'rainfall_mm must be >= 0'
                            rejected_rows.append(row)
                            continue
                    
                    valid_rows.append(row)
                    
                except ValueError as e:
                    row['_error'] = f'Invalid data format: {str(e)}'
                    rejected_rows.append(row)
            
            if valid_rows:
                insert_data = []
                for row in valid_rows:
                    insert_data.append({k: row[k] for k in row if k in fields and k not in ['building_id', 'catchment_id', 'tank_id', 'rainfall_id', 'created_at']})
                
                placeholders = ', '.join(['%s'] * len(valid_rows[0]))
                field_names = [k for k in valid_rows[0].keys() if k not in ['_error']]
                query = f"INSERT INTO `{table_name}` ({', '.join([f'`{f}`' for f in field_names])}) VALUES ({placeholders})"
                
                from db import execute_many
                execute_many(query, [tuple(row[f] for f in field_names) for row in valid_rows])
                
                flash(f'Successfully imported {len(valid_rows)} rows', 'success')
            
            if rejected_rows:
                rejected_file = os.path.join(Config.EXPORT_FOLDER, f'rejected_{table_name}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv')
                with open(rejected_file, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.DictWriter(f, fieldnames=list(rejected_rows[0].keys()))
                    writer.writeheader()
                    writer.writerows(rejected_rows)
                
                flash(f'{len(rejected_rows)} rows rejected. See rejected_rows.csv for details.', 'warning')
            
            return redirect(url_for('import_export.index'))
            
        except Exception as e:
            flash(f'Error processing CSV: {str(e)}', 'error')
    
    return render_template('import_export/import.html', table=table_name, required=TABLE_CONFIGS[table_name]['required'])