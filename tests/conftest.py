import pytest
import os
import sys
import mysql.connector
from mysql.connector import Error

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from db import get_connection_config, ensure_database_exists, run_sql_file

TEST_DB_NAME = 'rainharvest_test'

@pytest.fixture(scope='session')
def test_db_config():
    return {
        'host': Config.DB_HOST,
        'port': Config.DB_PORT,
        'user': Config.DB_USER,
        'password': Config.DB_PASSWORD,
        'connection_timeout': 10
    }

@pytest.fixture(scope='session')
def test_db(test_db_config):
    config = test_db_config.copy()
    
    try:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        cursor.execute(f"DROP DATABASE IF EXISTS `{TEST_DB_NAME}`")
        cursor.execute(f"CREATE DATABASE `{TEST_DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.close()
        conn.close()
    except Error as e:
        pytest.skip(f"Could not create test database: {e}")
    
    config['database'] = TEST_DB_NAME
    
    try:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        
        sql_folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sql')
        schema_path = os.path.join(sql_folder, 'schema.sql')
        if os.path.exists(schema_path):
            run_sql_file(cursor, schema_path)
        
        seed_path = os.path.join(sql_folder, 'seed_data.sql')
        if os.path.exists(seed_path):
            run_sql_file(cursor, seed_path)
        
        cursor.close()
        conn.close()
    except Error as e:
        pytest.skip(f"Could not initialize test database: {e}")
    
    yield config
    
    try:
        conn = mysql.connector.connect(**test_db_config)
        cursor = conn.cursor()
        cursor.execute(f"DROP DATABASE IF EXISTS `{TEST_DB_NAME}`")
        cursor.close()
        conn.close()
    except Error:
        pass

@pytest.fixture
def db_connection(test_db):
    conn = mysql.connector.connect(**test_db)
    yield conn
    conn.close()