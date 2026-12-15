from flask import Blueprint, render_template, request, flash, redirect, url_for
from services.rainfall import rainfall_service
from services.base import PaginationHelper

bp = Blueprint('rainfall', __name__)

@bp.route('/')
def list_rainfall():
    page, per_page = PaginationHelper.get_page_args(request)
    search = PaginationHelper.get_search_args(request)
    sort_by, sort_order = PaginationHelper.get_sort_args(request, 'record_date', 'desc')
    filters = PaginationHelper.get_filter_args(request, ['city'])
    
    result = rainfall_service.get_all(page, per_page, search, sort_by, sort_order, filters)
    
    cities = rainfall_service.get_cities()
    
    return render_template('rainfall/list.html',
                           records=result['items'],
                           pagination=result,
                           search=search,
                           sort_by=sort_by,
                           sort_order=sort_order,
                           filters=filters,
                           cities=cities)

@bp.route('/create', methods=['GET', 'POST'])
def create():
    cities = rainfall_service.get_cities()
    
    if request.method == 'POST':
        data = {
            'city': request.form.get('city', '').strip(),
            'record_date': request.form.get('record_date'),
            'rainfall_mm': request.form.get('rainfall_mm', type=float)
        }
        
        errors = validate_rainfall(data)
        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            try:
                rainfall_service.create(data)
                flash('Rainfall record created successfully!', 'success')
                return redirect(url_for('rainfall.list_rainfall'))
            except Exception as e:
                flash(f'Error creating rainfall record: {str(e)}', 'error')
    
    return render_template('rainfall/form.html', record=None, cities=cities)

@bp.route('/<int:id>')
def view(id):
    record = rainfall_service.get_by_id(id)
    if not record:
        flash('Rainfall record not found', 'error')
        return redirect(url_for('rainfall.list_rainfall'))
    return render_template('rainfall/view.html', record=record)

@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    record = rainfall_service.get_by_id(id)
    if not record:
        flash('Rainfall record not found', 'error')
        return redirect(url_for('rainfall.list_rainfall'))
    
    cities = rainfall_service.get_cities()
    
    if request.method == 'POST':
        data = {
            'city': request.form.get('city', '').strip(),
            'record_date': request.form.get('record_date'),
            'rainfall_mm': request.form.get('rainfall_mm', type=float)
        }
        
        errors = validate_rainfall(data)
        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            try:
                rainfall_service.update(id, data)
                flash('Rainfall record updated successfully!', 'success')
                return redirect(url_for('rainfall.view', id=id))
            except Exception as e:
                flash(f'Error updating rainfall record: {str(e)}', 'error')
    
    return render_template('rainfall/form.html', record=record, cities=cities)

@bp.route('/<int:id>/delete', methods=['POST'])
def delete(id):
    record = rainfall_service.get_by_id(id)
    if not record:
        flash('Rainfall record not found', 'error')
        return redirect(url_for('rainfall.list_rainfall'))
    
    try:
        rainfall_service.delete(id)
        flash('Rainfall record deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting rainfall record: {str(e)}', 'error')
    
    return redirect(url_for('rainfall.list_rainfall'))

def validate_rainfall(data):
    errors = []
    if not data['city']:
        errors.append('City is required')
    if not data['record_date']:
        errors.append('Record date is required')
    if data['rainfall_mm'] is None or data['rainfall_mm'] < 0:
        errors.append('Rainfall must be >= 0')
    return errors