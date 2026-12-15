from flask import Blueprint, render_template, request, flash, redirect, url_for
from services.installations import installation_service
from services.buildings import building_service
from services.catchment_areas import catchment_service
from services.tanks import tank_service
from services.base import PaginationHelper

bp = Blueprint('installations', __name__)

@bp.route('/')
def list_installations():
    page, per_page = PaginationHelper.get_page_args(request)
    search = PaginationHelper.get_search_args(request)
    sort_by, sort_order = PaginationHelper.get_sort_args(request, 'install_date', 'desc')
    filters = PaginationHelper.get_filter_args(request, ['building_id', 'status', 'filter_type'])
    
    result = installation_service.get_all_with_details(page, per_page, search, sort_by, sort_order, filters)
    
    buildings = building_service.get_all(page=1, per_page=1000)['items']
    filter_types = installation_service.get_filter_types()
    statuses = installation_service.get_statuses()
    
    return render_template('installations/list.html',
                           installations=result['items'],
                           pagination=result,
                           search=search,
                           sort_by=sort_by,
                           sort_order=sort_order,
                           filters=filters,
                           buildings=buildings,
                           filter_types=filter_types,
                           statuses=statuses)

@bp.route('/create', methods=['GET', 'POST'])
def create():
    buildings = building_service.get_all(page=1, per_page=1000)['items']
    filter_types = installation_service.get_filter_types()
    statuses = installation_service.get_statuses()
    
    building_id = request.args.get('building_id', type=int)
    catchments = []
    tanks = []
    
    if building_id:
        catchments = catchment_service.get_by_building(building_id)
        tanks = tank_service.get_by_building(building_id)
    
    if request.method == 'POST':
        data = {
            'building_id': request.form.get('building_id', type=int),
            'catchment_id': request.form.get('catchment_id', type=int),
            'tank_id': request.form.get('tank_id', type=int),
            'install_date': request.form.get('install_date'),
            'cost': request.form.get('cost', type=float) or 0,
            'filter_type': request.form.get('filter_type', 'none'),
            'status': request.form.get('status', 'active')
        }
        
        errors = validate_installation(data)
        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            try:
                installation = installation_service.create(data)
                flash('Installation created successfully!', 'success')
                return redirect(url_for('installations.list_installations'))
            except Exception as e:
                flash(f'Error creating installation: {str(e)}', 'error')
    
    return render_template('installations/form.html', 
                           installation=None, 
                           buildings=buildings,
                           catchments=catchments,
                           tanks=tanks,
                           filter_types=filter_types,
                           statuses=statuses,
                           selected_building_id=building_id)

@bp.route('/<int:id>')
def view(id):
    installation = installation_service.get_by_id(id)
    if not installation:
        flash('Installation not found', 'error')
        return redirect(url_for('installations.list_installations'))
    
    building = building_service.get_by_id(installation['building_id'])
    catchment = catchment_service.get_by_id(installation['catchment_id'])
    tank = tank_service.get_by_id(installation['tank_id'])
    
    return render_template('installations/view.html', 
                           installation=installation,
                           building=building,
                           catchment=catchment,
                           tank=tank)

@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    installation = installation_service.get_by_id(id)
    if not installation:
        flash('Installation not found', 'error')
        return redirect(url_for('installations.list_installations'))
    
    buildings = building_service.get_all(page=1, per_page=1000)['items']
    catchments = catchment_service.get_by_building(installation['building_id'])
    tanks = tank_service.get_by_building(installation['building_id'])
    filter_types = installation_service.get_filter_types()
    statuses = installation_service.get_statuses()
    
    if request.method == 'POST':
        data = {
            'building_id': request.form.get('building_id', type=int),
            'catchment_id': request.form.get('catchment_id', type=int),
            'tank_id': request.form.get('tank_id', type=int),
            'install_date': request.form.get('install_date'),
            'cost': request.form.get('cost', type=float) or 0,
            'filter_type': request.form.get('filter_type', 'none'),
            'status': request.form.get('status', 'active')
        }
        
        errors = validate_installation(data)
        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            try:
                installation_service.update(id, data)
                flash('Installation updated successfully!', 'success')
                return redirect(url_for('installations.view', id=id))
            except Exception as e:
                flash(f'Error updating installation: {str(e)}', 'error')
    
    return render_template('installations/form.html',
                           installation=installation,
                           buildings=buildings,
                           catchments=catchments,
                           tanks=tanks,
                           filter_types=filter_types,
                           statuses=statuses,
                           selected_building_id=installation['building_id'])

@bp.route('/<int:id>/delete', methods=['POST'])
def delete(id):
    installation = installation_service.get_by_id(id)
    if not installation:
        flash('Installation not found', 'error')
        return redirect(url_for('installations.list_installations'))
    
    try:
        installation_service.delete(id)
        flash('Installation deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting installation: {str(e)}', 'error')
    
    return redirect(url_for('installations.list_installations'))

@bp.route('/api/catchments/<int:building_id>')
def get_catchments(building_id):
    catchments = catchment_service.get_by_building(building_id)
    return {'catchments': catchments}

@bp.route('/api/tanks/<int:building_id>')
def get_tanks(building_id):
    tanks = tank_service.get_by_building(building_id)
    return {'tanks': tanks}

def validate_installation(data):
    errors = []
    if not data['building_id']:
        errors.append('Building is required')
    if not data['catchment_id']:
        errors.append('Catchment area is required')
    if not data['tank_id']:
        errors.append('Tank is required')
    if not data['install_date']:
        errors.append('Install date is required')
    if data['filter_type'] not in ['mesh', 'sand', 'charcoal', 'first_flush', 'multi_stage', 'none']:
        errors.append('Invalid filter type')
    if data['status'] not in ['active', 'inactive', 'under_maintenance', 'decommissioned']:
        errors.append('Invalid status')
    return errors