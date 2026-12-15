from flask import Blueprint, jsonify, render_template
from db import check_db_health

bp = Blueprint('health', __name__)

@bp.route('/health')
def health():
    health_data = check_db_health()
    if health_data['connected']:
        return jsonify(health_data), 200
    else:
        return jsonify(health_data), 503

@bp.route('/health/ui')
def health_ui():
    health_data = check_db_health()
    return render_template('health.html', health=health_data)