from flask import Blueprint, render_template
from services.buildings import building_service
from services.installations import installation_service
from services.water_collection import water_collection_service
from services.maintenance import maintenance_service
from db import execute_query

bp = Blueprint('dashboard', __name__)

@bp.route('/')
def index():
    total_buildings = execute_query("SELECT COUNT(*) as c FROM buildings")[0]['c']
    
    total_catchment = execute_query("SELECT COALESCE(SUM(area_sqm), 0) as c FROM catchment_areas")[0]['c']
    
    total_tank_capacity = execute_query("SELECT COALESCE(SUM(capacity_litres), 0) as c FROM tanks")[0]['c']
    
    total_collected = execute_query("SELECT COALESCE(SUM(actual_litres), 0) as c FROM water_collection")[0]['c']
    
    monthly_data = execute_query("""
        SELECT DATE_FORMAT(record_date, '%%Y-%%m') as month,
               SUM(actual_litres) as total_litres
        FROM water_collection
        GROUP BY DATE_FORMAT(record_date, '%%Y-%%m')
        ORDER BY month
        LIMIT 12
    """)
    
    top_installations = execute_query("""
        SELECT i.installation_id, b.name as building_name, b.city,
               SUM(wc.actual_litres) as total_collected
        FROM water_collection wc
        JOIN installations i ON wc.installation_id = i.installation_id
        JOIN buildings b ON i.building_id = b.building_id
        GROUP BY i.installation_id, b.name, b.city
        ORDER BY total_collected DESC
        LIMIT 5
    """)
    
    due_maintenance = maintenance_service.get_due_maintenance(7)
    overdue_maintenance = maintenance_service.get_overdue_maintenance()
    
    monthly_labels = [row['month'] for row in monthly_data]
    monthly_values = [float(row['total_litres'] or 0) for row in monthly_data]
    
    top_labels = [f"{row['building_name']} ({row['city']})" for row in top_installations]
    top_values = [float(row['total_collected'] or 0) for row in top_installations]
    
    return render_template('dashboard.html',
                           total_buildings=total_buildings,
                           total_catchment=total_catchment,
                           total_tank_capacity=total_tank_capacity,
                           total_collected=total_collected,
                           monthly_labels=monthly_labels,
                           monthly_values=monthly_values,
                           top_labels=top_labels,
                           top_values=top_values,
                           due_maintenance=due_maintenance,
                           overdue_maintenance=overdue_maintenance)