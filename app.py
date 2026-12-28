import os
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask, render_template, request, flash, redirect, url_for, jsonify
from config import Config
from db import initialize_database, check_db_health

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.secret_key = Config.SECRET_KEY
    
    setup_logging(app)
    register_blueprints(app)
    register_error_handlers(app)
    register_template_globals(app)
    
    with app.app_context():
        if not initialize_database():
            app.logger.error("Failed to initialize database on startup")
    
    return app

def setup_logging(app):
    if not os.environ.get('VERCEL'):
        try:
            log_folder = Config.LOG_FOLDER
            os.makedirs(log_folder, exist_ok=True)
            log_file = os.path.join(log_folder, 'app.log')
            handler = RotatingFileHandler(
                log_file, maxBytes=10*1024*1024, backupCount=5, encoding='utf-8'
            )
            handler.setFormatter(logging.Formatter(
                '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
            ))
            handler.setLevel(logging.INFO)
            app.logger.addHandler(handler)
        except OSError:
            pass
    
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)s: %(message)s'
    ))
    console_handler.setLevel(logging.INFO)
    
    app.logger.addHandler(console_handler)
    app.logger.setLevel(logging.INFO)
    
    app.logger.info('RainHarvest DB startup')

def register_blueprints(app):
    from routes.buildings import bp as buildings_bp
    from routes.catchment_areas import bp as catchment_bp
    from routes.tanks import bp as tanks_bp
    from routes.installations import bp as installations_bp
    from routes.rainfall import bp as rainfall_bp
    from routes.water_collection import bp as water_collection_bp
    from routes.maintenance import bp as maintenance_bp
    from routes.dashboard import bp as dashboard_bp
    from routes.estimator import bp as estimator_bp
    from routes.compare import bp as compare_bp
    from routes.import_export import bp as import_export_bp
    from routes.health import bp as health_bp
    
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(buildings_bp, url_prefix='/buildings')
    app.register_blueprint(catchment_bp, url_prefix='/catchment-areas')
    app.register_blueprint(tanks_bp, url_prefix='/tanks')
    app.register_blueprint(installations_bp, url_prefix='/installations')
    app.register_blueprint(rainfall_bp, url_prefix='/rainfall')
    app.register_blueprint(water_collection_bp, url_prefix='/water-collection')
    app.register_blueprint(maintenance_bp, url_prefix='/maintenance')
    app.register_blueprint(estimator_bp, url_prefix='/estimator')
    app.register_blueprint(compare_bp, url_prefix='/compare')
    app.register_blueprint(import_export_bp, url_prefix='/import-export')
    app.register_blueprint(health_bp)

def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found_error(error):
        app.logger.warning(f'404 error: {request.url}')
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        app.logger.error(f'500 error: {error}')
        return render_template('errors/500.html'), 500
    
    @app.errorhandler(Exception)
    def handle_exception(error):
        app.logger.exception(f'Unhandled exception: {error}')
        return render_template('errors/500.html'), 500

def register_template_globals(app):
    @app.context_processor
    def inject_globals():
        health = {'connected': True, 'version': Config.APP_VERSION}
        try:
            health = check_db_health()
        except Exception:
            health = {'connected': False, 'error': 'Health check failed', 'version': Config.APP_VERSION}
        return {
            'app_version': Config.APP_VERSION,
            'app_name': 'RainHarvest DB',
            'health': health,
            'max': max,
            'min': min
        }

app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=Config.FLASK_DEBUG)