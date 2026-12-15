from flask import Blueprint, render_template, request, flash
from services.installations import installation_service
from services.water_collection import water_collection_service
from db import execute_query

bp = Blueprint('compare', __name__)

@bp.route('/', methods=['GET', 'POST'])
def index():
    installations = installation_service.get_for_estimator()
    
    if request.method == 'POST':
        selected_ids = request.form.getlist('installation_ids', type=int)
        
        if len(selected_ids) < 2 or len(selected_ids) > 4:
            flash('Please select 2 to 4 installations to compare', 'error')
            return render_template('compare/index.html', installations=installations)
        
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        
        if not start_date or not end_date:
            flash('Please select date range', 'error')
            return render_template('compare/index.html', installations=installations)
        
        comparison_data = []
        
        for inst_id in selected_ids:
            installation = installation_service.get_by_id(inst_id)
            if not installation:
                continue
            
            summary = water_collection_service.get_summary_by_installation(inst_id)
            
            city = installation['city']
            catchment_area = installation['area_sqm']
            runoff_coeff = installation['runoff_coefficient']
            tank_capacity = installation['capacity_litres']
            install_cost = installation['cost'] or 0
            
            rainfall_records = execute_query("""
                SELECT SUM(rainfall_mm) as total_rainfall
                FROM rainfall_records
                WHERE city = %s AND record_date BETWEEN %s AND %s
            """, (city, start_date, end_date))
            
            total_rainfall = rainfall_records[0]['total_rainfall'] or 0
            total_estimated = float(total_rainfall) * float(catchment_area) * float(runoff_coeff) * 0.85
            total_actual = float(summary.get('total_actual') or 0)
            total_overflow = float(summary.get('total_overflow') or 0)
            
            cost_per_litre = install_cost / total_actual if total_actual > 0 else 0
            tank_utilization = (total_actual / tank_capacity * 100) if tank_capacity > 0 else 0
            efficiency = (total_actual / total_estimated * 100) if total_estimated > 0 else 0
            
            monthly_data = execute_query("""
                SELECT DATE_FORMAT(record_date, '%%Y-%%m') as month, SUM(actual_litres) as total
                FROM water_collection
                WHERE installation_id = %s AND record_date BETWEEN %s AND %s
                GROUP BY DATE_FORMAT(record_date, '%%Y-%%m')
                ORDER BY month
            """, (inst_id, start_date, end_date))
            
            comparison_data.append({
                'installation': installation,
                'total_rainfall': total_rainfall,
                'total_estimated': round(total_estimated, 2),
                'total_actual': round(total_actual, 2),
                'total_overflow': round(total_overflow, 2),
                'cost_per_litre': round(cost_per_litre, 2),
                'tank_utilization': round(tank_utilization, 2),
                'efficiency': round(efficiency, 2),
                'monthly_labels': [m['month'] for m in monthly_data],
                'monthly_values': [float(m['total'] or 0) for m in monthly_data]
            })
        
        return render_template('compare/results.html',
                               comparison_data=comparison_data,
                               start_date=start_date,
                               end_date=end_date)
    
    return render_template('compare/index.html', installations=installations)