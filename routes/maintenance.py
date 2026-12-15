from flask import Blueprint, render_template, request, flash, redirect, url_for
from services.maintenance import maintenance_service
from services.installations import installation_service
from services.base import PaginationHelper

bp = Blueprint('maintenance', __name__)

@bp.route('/')
def list_maintenance():
    page, per_page = PaginationHelper.get_page_args(request)
    search = PaginationHelper.get_search_args(request)
    sort_by, sort_order = PaginationHelper.get_sort_args(request, 'maintenance_date', 'desc')
    filters = PaginationHelper.get_filter_args(request, ['installation_id', 'task_type'])
    
    result = maintenance_service.get_all_with_details(page, per_page, search, sort_by, sort_order, filters)
    
    installations = installation_service.get_for_estimator()
    task_types = maintenance_service.get_task_types()
    
    due_maintenance = maintenance_service.get_due_maintenance(7)
    overdue_maintenance = maintenance_service.get_overdue_maintenance()
    
    return render_template('maintenance/list.html',
                           maintenance=result['items'],
                           pagination=result,
                           search=search,
                           sort_by=sort_by,
                           sort_order=sort_order,
                           filters=filters,
                           installations=installations,
                           task_types=task_types,
                           due_maintenance=due_maintenance,
                           overdue_maintenance=overdue_maintenance)

@bp.route('/create', methods=['GET', 'POST'])
def create():
    installations = installation_service.get_for_estimator()
    task_types = maintenance_service.get_task_types()
    
    installation_id = request.args.get('installation_id', type=int)
    
    if request.method == 'POST':
        data = {
            'installation_id': request.form.get('installation_id', type=int),
            'maintenance_date': request.form.get('maintenance_date'),
            'task_type': request.form.get('task_type', '').strip(),
            'cost': request.form.get('cost', type=float) or 0,
            'technician': request.form.get('technician', '').strip(),
            'notes': request.form.get('notes', '').strip(),
            'next_due_date': request.form.get('next_due_date') or None
        }
        
        errors = validate_maintenance(data)
        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            try:
                attachment_path = None
                if 'attachment' in request.files:
                    file = request.files['attachment']
                    if file and file.filename:
                        attachment_path = maintenance_service.save_attachment(file, 0)
                        if attachment_path:
                            data['attachment_path'] = attachment_path
                
                maintenance = maintenance_service.create(data)
                flash('Maintenance record created successfully!', 'success')
                return redirect(url_for('maintenance.list_maintenance'))
            except ValueError as e:
                flash(str(e), 'error')
            except Exception as e:
                flash(f'Error creating maintenance record: {str(e)}', 'error')
    
    return render_template('maintenance/form.html', 
                           maintenance=None, 
                           installations=installations,
                           task_types=task_types,
                           selected_installation_id=installation_id)

@bp.route('/<int:id>')
def view(id):
    maintenance = maintenance_service.get_by_id(id)
    if not maintenance:
        flash('Maintenance record not found', 'error')
        return redirect(url_for('maintenance.list_maintenance'))
    
    installation = installation_service.get_by_id(maintenance['installation_id'])
    return render_template('maintenance/view.html', maintenance=maintenance, installation=installation)

@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    maintenance = maintenance_service.get_by_id(id)
    if not maintenance:
        flash('Maintenance record not found', 'error')
        return redirect(url_for('maintenance.list_maintenance'))
    
    installations = installation_service.get_for_estimator()
    task_types = maintenance_service.get_task_types()
    
    if request.method == 'POST':
        data = {
            'installation_id': request.form.get('installation_id', type=int),
            'maintenance_date': request.form.get('maintenance_date'),
            'task_type': request.form.get('task_type', '').strip(),
            'cost': request.form.get('cost', type=float) or 0,
            'technician': request.form.get('technician', '').strip(),
            'notes': request.form.get('notes', '').strip(),
            'next_due_date': request.form.get('next_due_date') or None
        }
        
        errors = validate_maintenance(data)
        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            try:
                if 'attachment' in request.files:
                    file = request.files['attachment']
                    if file and file.filename:
                        attachment_path = maintenance_service.save_attachment(file, id)
                        if attachment_path:
                            data['attachment_path'] = attachment_path
                
                maintenance_service.update(id, data)
                flash('Maintenance record updated successfully!', 'success')
                return redirect(url_for('maintenance.view', id=id))
            except ValueError as e:
                flash(str(e), 'error')
            except Exception as e:
                flash(f'Error updating maintenance record: {str(e)}', 'error')
    
    return render_template('maintenance/form.html',
                           maintenance=maintenance,
                           installations=installations,
                           task_types=task_types)

@bp.route('/<int:id>/delete', methods=['POST'])
def delete(id):
    maintenance = maintenance_service.get_by_id(id)
    if not maintenance:
        flash('Maintenance record not found', 'error')
        return redirect(url_for('maintenance.list_maintenance'))
    
    try:
        maintenance_service.delete(id)
        flash('Maintenance record deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting maintenance record: {str(e)}', 'error')
    
    return redirect(url_for('maintenance.list_maintenance'))

@bp.route('/<int:id>/mark-done', methods=['POST'])
def mark_done(id):
    maintenance = maintenance_service.get_by_id(id)
    if not maintenance:
        flash('Maintenance record not found', 'error')
        return redirect(url_for('maintenance.list_maintenance'))
    
    next_due_date = request.form.get('next_due_date')
    if not next_due_date:
        flash('Next due date is required', 'error')
        return redirect(url_for('maintenance.view', id=id))
    
    try:
        maintenance_service.mark_done(id, next_due_date)
        flash('Maintenance marked as done! Next due date set.', 'success')
    except Exception as e:
        flash(f'Error marking maintenance done: {str(e)}', 'error')
    
    return redirect(url_for('maintenance.view', id=id))

@bp.route('/installation/<int:installation_id>')
def by_installation(installation_id):
    page, per_page = PaginationHelper.get_page_args(request)
    
    result = maintenance_service.get_by_installation(installation_id, page, per_page)
    installation = installation_service.get_by_id(installation_id)
    
    return render_template('maintenance/by_installation.html',
                           maintenance=result['items'],
                           pagination=result,
                           installation=installation)

def validate_maintenance(data):
    errors = []
    if not data['installation_id']:
        errors.append('Installation is required')
    if not data['maintenance_date']:
        errors.append('Maintenance date is required')
    if data['task_type'] not in ['cleaning', 'repair', 'filter change', 'inspection']:
        errors.append('Invalid task type')
    return errors