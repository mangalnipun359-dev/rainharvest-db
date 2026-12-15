from flask import Blueprint, render_template, request, flash, redirect, url_for
from services.water_collection import water_collection_service
from services.installations import installation_service
from services.base import PaginationHelper

bp = Blueprint('water_collection', __name__)

@bp.route('/')
def list_collections():
    page, per_page = PaginationHelper.get_page_args(request)
    search = PaginationHelper.get_search_args(request)
    sort_by, sort_order = PaginationHelper.get_sort_args(request, 'record_date', 'desc')
    filters = PaginationHelper.get_filter_args(request, ['installation_id'])
    
    result = water_collection_service.get_all_with_details(page, per_page, search, sort_by, sort_order, filters)
    
    installations = installation_service.get_for_estimator()
    
    return render_template('water_collection/list.html',
                           collections=result['items'],
                           pagination=result,
                           search=search,
                           sort_by=sort_by,
                           sort_order=sort_order,
                           filters=filters,
                           installations=installations)

@bp.route('/installation/<int:installation_id>')
def view_by_installation(installation_id):
    page, per_page = PaginationHelper.get_page_args(request)
    sort_by, sort_order = PaginationHelper.get_sort_args(request, 'record_date', 'desc')
    
    result = water_collection_service.get_by_installation(installation_id, page, per_page, sort_by, sort_order)
    installation = installation_service.get_by_id(installation_id)
    summary = water_collection_service.get_summary_by_installation(installation_id)
    
    return render_template('water_collection/by_installation.html',
                           collections=result['items'],
                           pagination=result,
                           installation=installation,
                           summary=summary,
                           sort_by=sort_by,
                           sort_order=sort_order)

def validate_collection(data):
    errors = []
    if not data.get('installation_id'):
        errors.append('Installation is required')
    if not data.get('record_date'):
        errors.append('Record date is required')
    if data.get('rainfall_mm') is None or data['rainfall_mm'] < 0:
        errors.append('Rainfall must be >= 0')
    return errors