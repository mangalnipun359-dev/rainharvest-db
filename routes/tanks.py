from flask import Blueprint, render_template, request, flash, redirect, url_for
from services.tanks import tank_service
from services.buildings import building_service
from services.base import PaginationHelper

bp = Blueprint('tanks', __name__)

@bp.route('/')
def list_tanks():
    page, per_page = PaginationHelper.get_page_args(request)
    search = PaginationHelper.get_search_args(request)
    sort_by, sort_order = PaginationHelper.get_sort_args(request, 'created_at', 'desc')
    filters = PaginationHelper.get_filter_args(request, ['building_id', 'tank_type', 'status'])
    
    result = tank_service.get_all(page, per_page, search, sort_by, sort_order, filters)
    
    buildings = building_service.get_all(page=1, per_page=1000)['items']
    tank_types = tank_service.get_tank_types()
    materials = tank_service.get_materials()
    statuses = tank_service.get_statuses()
    
    return render_template('tanks/list.html',
                           tanks=result['items'],
                           pagination=result,
                           search=search,
                           sort_by=sort_by,
                           sort_order=sort_order,
                           filters=filters,
                           buildings=buildings,
                           tank_types=tank_types,
                           materials=materials,
                           statuses=statuses)

@bp.route('/create', methods=['GET', 'POST'])
def create():
    buildings = building_service.get_all(page=1, per_page=1000)['items']
    tank_types = tank_service.get_tank_types()
    materials = tank_service.get_materials()
    statuses = tank_service.get_statuses()
    
    if request.method == 'POST':
        data = {
            'building_id': request.form.get('building_id', type=int),
            'tank_type': request.form.get('tank_type', '').strip(),
            'capacity_litres': request.form.get('capacity_litres', type=int),
            'material': request.form.get('material', '').strip(),
            'installed_date': request.form.get('installed_date') or None,
            'status': request.form.get('status', 'active')
        }
        
        errors = validate_tank(data)
        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            try:
                tank = tank_service.create(data)
                flash('Tank created successfully!', 'success')
                return redirect(url_for('tanks.list_tanks'))
            except Exception as e:
                flash(f'Error creating tank: {str(e)}', 'error')
    
    return render_template('tanks/form.html', tank=None, buildings=buildings, 
                           tank_types=tank_types, materials=materials, statuses=statuses)

@bp.route('/<int:id>')
def view(id):
    tank = tank_service.get_by_id(id)
    if not tank:
        flash('Tank not found', 'error')
        return redirect(url_for('tanks.list_tanks'))
    
    building = building_service.get_by_id(tank['building_id'])
    return render_template('tanks/view.html', tank=tank, building=building)

@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    tank = tank_service.get_by_id(id)
    if not tank:
        flash('Tank not found', 'error')
        return redirect(url_for('tanks.list_tanks'))
    
    buildings = building_service.get_all(page=1, per_page=1000)['items']
    tank_types = tank_service.get_tank_types()
    materials = tank_service.get_materials()
    statuses = tank_service.get_statuses()
    
    if request.method == 'POST':
        data = {
            'building_id': request.form.get('building_id', type=int),
            'tank_type': request.form.get('tank_type', '').strip(),
            'capacity_litres': request.form.get('capacity_litres', type=int),
            'material': request.form.get('material', '').strip(),
            'installed_date': request.form.get('installed_date') or None,
            'status': request.form.get('status', 'active')
        }
        
        errors = validate_tank(data)
        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            try:
                tank_service.update(id, data)
                flash('Tank updated successfully!', 'success')
                return redirect(url_for('tanks.view', id=id))
            except Exception as e:
                flash(f'Error updating tank: {str(e)}', 'error')
    
    return render_template('tanks/form.html', tank=tank, buildings=buildings,
                           tank_types=tank_types, materials=materials, statuses=statuses)

@bp.route('/<int:id>/delete', methods=['POST'])
def delete(id):
    tank = tank_service.get_by_id(id)
    if not tank:
        flash('Tank not found', 'error')
        return redirect(url_for('tanks.list_tanks'))
    
    try:
        tank_service.delete(id)
        flash('Tank deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting tank: {str(e)}', 'error')
    
    return redirect(url_for('tanks.list_tanks'))

def validate_tank(data):
    errors = []
    if not data['building_id']:
        errors.append('Building is required')
    if data['tank_type'] not in ['underground', 'overhead', 'surface', 'modular']:
        errors.append('Invalid tank type')
    if not data['capacity_litres'] or data['capacity_litres'] <= 0:
        errors.append('Capacity must be greater than 0')
    if data['material'] not in ['concrete', 'plastic', 'steel', 'fiberglass', 'masonry']:
        errors.append('Invalid material')
    if data['status'] not in ['active', 'inactive', 'maintenance', 'decommissioned']:
        errors.append('Invalid status')
    return errors