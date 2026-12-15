from flask import Blueprint, render_template, request, flash, redirect, url_for
from services.installations import installation_service
from services.rainfall import rainfall_service
from services.water_collection import water_collection_service

bp = Blueprint('estimator', __name__)

@bp.route('/', methods=['GET', 'POST'])
def index():
    installations = installation_service.get_for_estimator()
    
    if request.method == 'POST':
        installation_id = request.form.get('installation_id', type=int)
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        
        if not installation_id or not start_date or not end_date:
            flash('Please fill all fields', 'error')
            return render_template('estimator/index.html', installations=installations)
        
        if start_date > end_date:
            flash('Start date must be before end date', 'error')
            return render_template('estimator/index.html', installations=installations)
        
        installation = installation_service.get_by_id(installation_id)
        if not installation:
            flash('Installation not found', 'error')
            return render_template('estimator/index.html', installations=installations)
        
        city = installation['city']
        catchment_area = installation['area_sqm']
        runoff_coeff = installation['runoff_coefficient']
        tank_capacity = installation['capacity_litres']
        
        rainfall_records = rainfall_service.get_by_city_and_date_range(city, start_date, end_date)
        
        results = []
        cumulative = 0
        
        for record in rainfall_records:
            rainfall_mm = float(record['rainfall_mm'])
            estimated = rainfall_mm * float(catchment_area) * float(runoff_coeff) * 0.85
            cumulative += estimated
            
            if cumulative > tank_capacity:
                overflow = cumulative - tank_capacity
                actual = tank_capacity
                cumulative = tank_capacity
            else:
                overflow = 0
                actual = cumulative
            
            results.append({
                'date': record['record_date'],
                'rainfall_mm': rainfall_mm,
                'estimated_litres': round(estimated, 2),
                'overflow_litres': round(overflow, 2),
                'actual_litres': round(actual, 2)
            })
        
        total_estimated = sum(r['estimated_litres'] for r in results)
        total_overflow = sum(r['overflow_litres'] for r in results)
        total_actual = results[-1]['actual_litres'] if results else 0
        
        if request.form.get('save_results'):
            try:
                water_collection_service.calculate_estimates(installation_id, start_date, end_date)
                flash('Results saved to water collection records!', 'success')
            except Exception as e:
                flash(f'Error saving results: {str(e)}', 'error')
        
        return render_template('estimator/results.html',
                               installation=installation,
                               results=results,
                               start_date=start_date,
                               end_date=end_date,
                               total_estimated=round(total_estimated, 2),
                               total_overflow=round(total_overflow, 2),
                               total_actual=round(total_actual, 2),
                               tank_capacity=tank_capacity)
    
    return render_template('estimator/index.html', installations=installations)