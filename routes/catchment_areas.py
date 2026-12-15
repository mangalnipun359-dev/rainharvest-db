from flask import Blueprint, render_template, request, flash, redirect, url_for
from services.catchment_areas import catchment_service
from services.buildings import building_service
from services.base import PaginationHelper

bp = Blueprint('catchment_areas', __name__)

@bp.route('/')
def list_catchments():
    page, per_page = PaginationHelper.get_page_args(request)
    search = PaginationHelper.get_search_args(request)
    sort_by, sort_order = PaginationHelper.get_sort_args(request, 'created_at', 'desc')
    filters = PaginationHelper.get_filter_args(request, ['building_id', 'surface_type'])
    
    result = catchment_service.get_all(page, per_page, search, sort_by, sort_order, filters)
    
    buildings = building_service.get_all(page=1, per_page=1000)['items']
    surface_types = catchment_service.get_surface_types()
    
    return render_template('catchment_areas/list.html',
                           catchments=result['items'],
                           pagination=result,
                           search=search,
                           sort_by=sort_by,
                           sort_order=sort_order,
                           filters=filters,
                           buildings=buildings,
                           surface_types=surface_types)

@bp.route('/create', methods=['GET', 'POST'])
def create():
    buildings = building_service.get_all(page=1, per_page=1000)['items']
    surface_types = catchment_service.get_surface_types()
    
    if request.method == 'POST':
        data = {
            'building_id': request.form.get('building_id', type=int),
            'surface_type': request.form.get('surface_type', '').strip(),
            'area_sqm': request.form.get('area_sqm', type=float),
            'runoff_coefficient': request.form.get('runoff_coefficient', type=float),
            'notes': request.form.get('notes', '').strip()
        }
        
        errors = validate_catchment(data)
        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            try:
                catchment = catchment_service.create(data)
                flash('Catchment area created successfully!', 'success')
                return redirect(url_for('catchment_areas.list_catchments'))
            except Exception as e:
                flash(f'Error creating catchment area: {str(e)}', 'error')
    
    return render_template('catchment_areas/form.html', catchment=None, buildings=buildings, surface_types=surface_types)

@bp.route('/<int:id>')
def view(id):
    catchment = catchment_service.get_by_id(id)
    if not catchment:
        flash('Catchment area not found', 'error')
        return redirect(url_for('catchment_areas.list_catchments'))
    
    building = building_service.get_by_id(catchment['building_id'])
    return render_template('catchment_areas/view.html', catchment=catchment, building=building)

@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    catchment = catchment_service.get_by_id(id)
    if not catchment:
        flash('Catchment area not found', 'error')
        return redirect(url_for('catchment_areas.list_catchments'))
    
    buildings = building_service.get_all(page=1, per_page=1000)['items']
    surface_types = catchment_service.get_surface_types()
    
    if request.method == 'POST':
        data = {
            'building_id': request.form.get('building_id', type=int),
            'surface_type': request.form.get('surface_type', '').strip(),
            'area_sqm': request.form.get('area_sqm', type=float),
            'runoff_coefficient': request.form.get('runoff_coefficient', type=float),
            'notes': request.form.get('notes', '').strip()
        }
        
        errors = validate_catchment(data)
        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            try:
                catchment_service.update(id, data)
                flash('Catchment area updated successfully!', 'success')
                return redirect(url_for('catchment_areas.view', id=id))
            except Exception as e:
                flash(f'Error updating catchment area: {str(e)}', 'error')
    
    return render_template('catchment_areas/form.html', catchment=catchment, buildings=buildings, surface_types=surface_types)

@bp.route('/<int:id>/delete', methods=['POST'])
def delete(id):
    catchment = catchment_service.get_by_id(id)
    if not catchment:
        flash('Catchment area not found', 'error')
        return redirect(url_for('catchment_areas.list_catchments'))
    
    try:
        catchment_service.delete(id)
        flash('Catchment area deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting catchment area: {str(e)}', 'error')
    
    return redirect(url_for('catchment_areas.list_catchments'))

def validate_catchment(data):
    errors = []
    if not data['building_id']:
        errors.append('Building is required')
    if data['surface_type'] not in ['roof', 'terrace', 'paved']:
        errors.append('Invalid surface type')
    if not data['area_sqm'] or data['area_sqm'] <= 0:
        errors.append('Area must be greater than 0')
    if data['runoff_coefficient'] is None or data['runoff_coefficient'] < 0 or data['runoff_coefficient'] > 1:
        errors.append('Runoff coefficient must be between 0 and 1')
    return errors