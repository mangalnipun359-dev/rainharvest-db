import pytest
import mysql.connector
from mysql.connector import Error

def test_database_connection(test_db):
    config = test_db
    
    try:
        conn = mysql.connector.connect(**config)
        assert conn.is_connected()
        conn.close()
    except Error as e:
        pytest.fail(f"Database connection failed: {e}")

def test_tables_exist(test_db):
    config = test_db
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    
    tables = [
        'buildings', 'catchment_areas', 'tanks', 'installations',
        'rainfall_records', 'water_collection', 'maintenance'
    ]
    
    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
        count = cursor.fetchone()[0]
        assert count >= 0, f"Table {table} should exist"
    
    cursor.close()
    conn.close()

def test_views_exist(test_db):
    config = test_db
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    
    views = ['v_installation_summary', 'v_monthly_collection', 'v_maintenance_due']
    
    for view in views:
        cursor.execute(f"SELECT COUNT(*) FROM `{view}`")
        count = cursor.fetchone()[0]
        assert count >= 0, f"View {view} should exist"
    
    cursor.close()
    conn.close()

def test_stored_procedures_exist(test_db):
    config = test_db
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT ROUTINE_NAME FROM INFORMATION_SCHEMA.ROUTINES
        WHERE ROUTINE_SCHEMA = DATABASE() AND ROUTINE_TYPE = 'PROCEDURE'
    """)
    procedures = [row[0] for row in cursor.fetchall()]
    
    assert 'calculate_collection' in procedures
    assert 'mark_maintenance_done' in procedures
    
    cursor.close()
    conn.close()

def test_trigger_exists(test_db):
    config = test_db
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT TRIGGER_NAME FROM INFORMATION_SCHEMA.TRIGGERS
        WHERE TRIGGER_SCHEMA = DATABASE()
    """)
    triggers = [row[0] for row in cursor.fetchall()]
    
    assert 'trg_cap_collected_water' in triggers
    
    cursor.close()
    conn.close()

def test_foreign_key_constraints(test_db):
    config = test_db
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT TABLE_NAME, COLUMN_NAME, CONSTRAINT_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
        FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
        WHERE TABLE_SCHEMA = DATABASE() AND REFERENCED_TABLE_NAME IS NOT NULL
    """)
    fks = cursor.fetchall()
    
    assert len(fks) > 0, "Should have foreign key constraints"
    
    fk_tables = set(fk[0] for fk in fks)
    expected_tables = {'catchment_areas', 'tanks', 'installations', 'water_collection', 'maintenance'}
    
    for table in expected_tables:
        assert any(table in fk[0] for fk in fks), f"Table {table} should have FK constraints"
    
    cursor.close()
    conn.close()

def test_check_constraints(test_db):
    config = test_db
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT CONSTRAINT_NAME, TABLE_NAME, CHECK_CLAUSE
        FROM INFORMATION_SCHEMA.CHECK_CONSTRAINTS
        WHERE CONSTRAINT_SCHEMA = DATABASE()
    """)
    checks = cursor.fetchall()
    
    assert len(checks) > 0, "Should have CHECK constraints"
    
    cursor.close()
    conn.close()

def test_indexes_exist(test_db):
    config = test_db
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT TABLE_NAME, INDEX_NAME, COLUMN_NAME
        FROM INFORMATION_SCHEMA.STATISTICS
        WHERE TABLE_SCHEMA = DATABASE() AND NON_UNIQUE = 1
    """)
    indexes = cursor.fetchall()
    
    index_columns = set((idx[0], idx[2]) for idx in indexes)
    
    expected_indexes = [
        ('buildings', 'city'),
        ('catchment_areas', 'building_id'),
        ('tanks', 'building_id'),
        ('installations', 'building_id'),
        ('rainfall_records', 'city'),
        ('water_collection', 'installation_id'),
        ('maintenance', 'installation_id'),
    ]
    
    for table, column in expected_indexes:
        assert any(table == t and column == c for t, c in index_columns), f"Index on {table}.{column} should exist"
    
    cursor.close()
    conn.close()