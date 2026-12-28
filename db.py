import mysql.connector
from mysql.connector import pooling, Error
import logging
import time
import os
from config import Config

logger = logging.getLogger(__name__)

_pool = None
_db_initialized = False

def get_connection_config(include_db=True):
    config = {
        'host': Config.DB_HOST,
        'port': Config.DB_PORT,
        'user': Config.DB_USER,
        'password': Config.DB_PASSWORD,
        'connection_timeout': Config.CONNECTION_TIMEOUT,
        'autocommit': True
    }
    if include_db:
        config['database'] = Config.DB_NAME
    return config

def create_pool():
    global _pool
    if _pool is not None:
        return _pool
    
    for attempt in range(1, Config.MAX_RETRIES + 1):
        try:
            _pool = pooling.MySQLConnectionPool(
                pool_name="rainharvest_pool",
                pool_size=Config.POOL_SIZE,
                pool_reset_session=Config.POOL_RESET_SESSION,
                **get_connection_config()
            )
            logger.info(f"Database connection pool created successfully (attempt {attempt})")
            return _pool
        except Error as e:
            logger.warning(f"Connection attempt {attempt}/{Config.MAX_RETRIES} failed: {e}")
            if attempt < Config.MAX_RETRIES:
                time.sleep(Config.RETRY_DELAY)
            else:
                logger.error(f"Failed to create connection pool after {Config.MAX_RETRIES} attempts")
                raise

def get_connection():
    global _pool
    if _pool is None:
        create_pool()
    try:
        return _pool.get_connection()
    except Error as e:
        logger.error(f"Failed to get connection from pool: {e}")
        _pool = None
        create_pool()
        return _pool.get_connection()

def test_connection(config):
    try:
        conn = mysql.connector.connect(**config)
        conn.close()
        return True, None
    except Error as e:
        return False, str(e)

def ensure_database_exists():
    config = get_connection_config(include_db=False)
    for attempt in range(1, Config.MAX_RETRIES + 1):
        success, error = test_connection(config)
        if success:
            try:
                conn = mysql.connector.connect(**config)
                cursor = conn.cursor()
                cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{Config.DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
                cursor.close()
                conn.close()
                logger.info(f"Database '{Config.DB_NAME}' ensured exists")
                return True
            except Error as e:
                logger.error(f"Failed to create database: {e}")
                return False
        else:
            logger.warning(f"Database server connection attempt {attempt}/{Config.MAX_RETRIES} failed: {error}")
            if attempt < Config.MAX_RETRIES:
                time.sleep(Config.RETRY_DELAY)
    return False

def run_sql_file(cursor, filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        sql_content = f.read()
    
    statements = parse_sql_statements(sql_content)
    for i, statement in enumerate(statements):
        if statement:
            try:
                cursor.execute(statement)
            except Error as e:
                upper_stmt = statement.upper()
                if ('TRIGGER' in upper_stmt or 'PROCEDURE' in upper_stmt) and e.errno in (1419, 1064, 8108):
                    logger.warning(f"Skipping unsupported statement {i+1} from {filepath} (error {e.errno}: {e.msg})")
                    continue
                logger.error(f"Failed to execute statement {i+1} from {filepath}: {e}")
                logger.error(f"Statement: {statement[:200]}...")
                raise


def parse_sql_statements(sql_content):
    lines = sql_content.split('\n')
    statements = []
    current_stmt = []
    delimiter = ';'
    in_delimiter_block = False
    
    for line in lines:
        stripped = line.strip()
        
        if not stripped or stripped.startswith('--'):
            continue
            
        if stripped.upper().startswith('DELIMITER '):
            parts = stripped.split(None, 1)
            if len(parts) > 1:
                new_delimiter = parts[1]
                if new_delimiter == ';':
                    in_delimiter_block = False
                else:
                    in_delimiter_block = True
                delimiter = new_delimiter
            continue
        
        current_stmt.append(line)
        
        if in_delimiter_block:
            if stripped.endswith(delimiter):
                stmt = '\n'.join(current_stmt).strip()
                if stmt.endswith(delimiter):
                    stmt = stmt[:-len(delimiter)].strip()
                if stmt:
                    statements.append(stmt)
                current_stmt = []
        else:
            if stripped.endswith(';'):
                stmt = '\n'.join(current_stmt).strip()
                if stmt.endswith(';'):
                    stmt = stmt[:-1].strip()
                if stmt:
                    statements.append(stmt)
                current_stmt = []
    
    if current_stmt:
        stmt = '\n'.join(current_stmt).strip()
        if stmt:
            statements.append(stmt)
    
    return statements

def initialize_database():
    global _db_initialized
    if _db_initialized:
        return True
    
    if not ensure_database_exists():
        return False
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        schema_path = os.path.join(Config.SQL_FOLDER, 'schema.sql')
        if os.path.exists(schema_path):
            run_sql_file(cursor, schema_path)
            logger.info("Schema applied successfully")
        
        cursor.execute("SELECT COUNT(*) FROM buildings")
        building_count = cursor.fetchone()[0]
        
        if building_count == 0:
            seed_path = os.path.join(Config.SQL_FOLDER, 'seed_data.sql')
            if os.path.exists(seed_path):
                run_sql_file(cursor, seed_path)
                conn.commit()
                logger.info("Seed data loaded successfully")
        
        cursor.close()
        conn.close()
        _db_initialized = True
        logger.info("Database initialization complete")
        return True
    except Error as e:
        logger.error(f"Database initialization failed: {e}")
        return False

def check_db_health():
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM buildings")
        buildings = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM catchment_areas")
        catchments = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM tanks")
        tanks = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM installations")
        installations = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM rainfall_records")
        rainfall = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM water_collection")
        collections = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM maintenance")
        maintenance = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        return {
            'connected': True,
            'tables': {
                'buildings': buildings,
                'catchment_areas': catchments,
                'tanks': tanks,
                'installations': installations,
                'rainfall_records': rainfall,
                'water_collection': collections,
                'maintenance': maintenance
            },
            'version': Config.APP_VERSION
        }
    except Error as e:
        logger.error(f"Health check failed: {e}")
        return {
            'connected': False,
            'error': str(e),
            'version': Config.APP_VERSION
        }

def execute_query(query, params=None, fetch=True, commit=False):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(query, params or ())
        if commit:
            conn.commit()
        if fetch:
            result = cursor.fetchall()
        else:
            result = cursor.rowcount
        return result
    except Error as e:
        logger.error(f"Query execution failed: {e}")
        raise
    finally:
        cursor.close()
        conn.close()

def execute_many(query, params_list):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.executemany(query, params_list)
        conn.commit()
        return cursor.rowcount
    except Error as e:
        logger.error(f"Batch execution failed: {e}")
        raise
    finally:
        cursor.close()
        conn.close()