from flask import Blueprint, render_template, request, flash, redirect, url_for
from services.buildings import building_service
from services.base import PaginationHelper

bp = Blueprint('buildings', __name__)

@bp.route('/')
def list_buildings():
    page, per_page = PaginationHelper.get_page_args(request)
    search = PaginationHelper.get_search_args(request)
    sort_by, sort_order = PaginationHelper.get_sort_args(request, 'created_at', 'desc')
    filters = PaginationHelper.get_filter_args(request, ['city', 'building_type'])
    
    result = building_service.get_all(page, per_page, search, sort_by, sort_order, filters)
    
    cities = building_service.get_city_list()
    types = building_service.get_type_list()
    
    return render_template('buildings/list.html',
                           buildings=result['items'],
                           pagination=result,
                           search=search,
                           sort_by=sort_by,
                           sort_order=sort_order,
                           filters=filters,
                           cities=cities,
                           types=types)

@bp.route('/create', methods=['GET', 'POST'])
def create():
    if request.method == 'POST':
        data = {
            'name': request.form.get('name', '').strip(),
            'address': request.form.get('address', '').strip(),
            'city': request.form.get('city', '').strip(),
            'building_type': request.form.get('building_type', '').strip(),
            'owner_name': request.form.get('owner_name', '').strip(),
            'contact': request.form.get('contact', '').strip()
        }
        
        errors = validate_building(data)
        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            try:
                building = building_service.create(data)
                flash(f'Building "{building["name"]}" created successfully!', 'success')
                return redirect(url_for('buildings.list_buildings'))
            except Exception as e:
                flash(f'Error creating building: {str(e)}', 'error')
    
    types = ['residential', 'commercial', 'industrial', 'institutional']
    return render_template('buildings/form.html', building=None, types=types)

@bp.route('/<int:id>')
def view(id):
    building = building_service.get_with_stats(id)
    if not building:
        flash('Building not found', 'error')
        return redirect(url_for('buildings.list_buildings'))
    return render_template('buildings/view.html', building=building)

@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    building = building_service.get_by_id(id)
    if not building:
        flash('Building not found', 'error')
        return redirect(url_for('buildings.list_buildings'))
    
    if request.method == 'POST':
        data = {
            'name': request.form.get('name', '').strip(),
            'address': request.form.get('address', '').strip(),
            'city': request.form.get('city', '').strip(),
            'building_type': request.form.get('building_type', '').strip(),
            'owner_name': request.form.get('owner_name', '').strip(),
            'contact': request.form.get('contact', '').strip()
        }
        
        errors = validate_building(data)
        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            try:
                building_service.update(id, data)
                flash('Building updated successfully!', 'success')
                return redirect(url_for('buildings.view', id=id))
            except Exception as e:
                flash(f'Error updating building: {str(e)}', 'error')
    
    types = ['residential', 'commercial', 'industrial', 'institutional']
    return render_template('buildings/form.html', building=building, types=types)

@bp.route('/<int:id>/delete', methods=['POST'])
def delete(id):
    building = building_service.get_by_id(id)
    if not building:
        flash('Building not found', 'error')
        return redirect(url_for('buildings.list_buildings'))
    
    try:
        building_service.delete(id)
        flash('Building deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting building: {str(e)}', 'error')
    
    return redirect(url_for('buildings.list_buildings'))

def validate_building(data):
    errors = []
    if not data['name']:
        errors.append('Name is required')
    if not data['address']:
        errors.append('Address is required')
    if not data['city']:
        errors.append('City is required')
    if data['building_type'] not in ['residential', 'commercial', 'industrial', 'institutional']:
        errors.append('Invalid building type')
    return errors