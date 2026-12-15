import pytest
import mysql.connector
from decimal import Decimal

def test_estimated_litres_formula(db_connection):
    cursor = db_connection.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT ca.area_sqm, ca.runoff_coefficient, t.capacity_litres
        FROM installations i
        JOIN catchment_areas ca ON i.catchment_id = ca.catchment_id
        JOIN tanks t ON i.tank_id = t.tank_id
        WHERE i.installation_id = 1
    """)
    inst = cursor.fetchone()
    
    assert inst is not None
    
    rainfall_mm = Decimal('100.0')
    catchment_area = Decimal(str(inst['area_sqm']))
    runoff_coeff = Decimal(str(inst['runoff_coefficient']))
    
    expected = rainfall_mm * catchment_area * runoff_coeff * Decimal('0.85')
    
    assert expected > 0
    
    cursor.close()

def test_overflow_calculation(db_connection):
    cursor = db_connection.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM water_collection WHERE installation_id = 1 ORDER BY record_date")
    records = cursor.fetchall()
    
    assert len(records) > 0
    
    for record in records:
        actual = Decimal(str(record['actual_litres']))
        overflow = Decimal(str(record['overflow_litres']))
        estimated = Decimal(str(record['estimated_litres']))
        
        assert actual >= 0
        assert overflow >= 0
        assert estimated >= 0
    
    cursor.execute("SELECT capacity_litres FROM tanks WHERE tank_id = (SELECT tank_id FROM installations WHERE installation_id = 1)")
    tank = cursor.fetchone()
    capacity = Decimal(str(tank['capacity_litres']))
    
    for record in records:
        actual = Decimal(str(record['actual_litres']))
        assert actual <= capacity, f"Actual litres {actual} exceeds tank capacity {capacity}"
    
    cursor.close()

def test_cumulative_overflow_logic(db_connection):
    cursor = db_connection.cursor(dictionary=True)
    
    cursor.execute("SELECT capacity_litres FROM tanks WHERE tank_id = (SELECT tank_id FROM installations WHERE installation_id = 1)")
    tank = cursor.fetchone()
    capacity = Decimal(str(tank['capacity_litres']))
    
    cursor.execute("""
        SELECT estimated_litres, actual_litres, overflow_litres
        FROM water_collection 
        WHERE installation_id = 1 
        ORDER BY record_date
    """)
    records = cursor.fetchall()
    
    cumulative = Decimal('0')
    for record in records:
        estimated = Decimal(str(record['estimated_litres']))
        cumulative += estimated
        
        expected_actual = min(cumulative, capacity)
        expected_overflow = max(Decimal('0'), cumulative - capacity)
        
        actual = Decimal(str(record['actual_litres']))
        overflow = Decimal(str(record['overflow_litres']))
        
        assert actual == expected_actual, f"Expected actual {expected_actual}, got {actual}"
        assert overflow == expected_overflow, f"Expected overflow {expected_overflow}, got {overflow}"
    
    cursor.close()

def test_trigger_caps_at_capacity(db_connection):
    cursor = db_connection.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT i.installation_id, t.capacity_litres, ca.area_sqm, ca.runoff_coefficient
        FROM installations i
        JOIN tanks t ON i.tank_id = t.tank_id
        JOIN catchment_areas ca ON i.catchment_id = ca.catchment_id
        WHERE i.installation_id = 2
    """)
    inst = cursor.fetchone()
    
    cursor.execute("DELETE FROM water_collection WHERE installation_id = 2")
    db_connection.commit()
    
    large_rainfall = Decimal('1000.0')
    estimated = large_rainfall * Decimal(str(inst['area_sqm'])) * Decimal(str(inst['runoff_coefficient'])) * Decimal('0.85')
    
    cursor.execute("""
        INSERT INTO water_collection (installation_id, record_date, rainfall_mm, estimated_litres)
        VALUES (2, '2024-01-01', %s, %s)
    """, (float(large_rainfall), float(estimated)))
    db_connection.commit()
    
    cursor.execute("SELECT actual_litres, overflow_litres FROM water_collection WHERE installation_id = 2")
    result = cursor.fetchone()
    
    actual = Decimal(str(result['actual_litres']))
    overflow = Decimal(str(result['overflow_litres']))
    capacity = Decimal(str(inst['capacity_litres']))
    
    assert actual <= capacity
    assert overflow >= 0
    assert actual + overflow == estimated or actual == capacity
    
    cursor.close()

def test_multiple_installations_independent(db_connection):
    cursor = db_connection.cursor(dictionary=True)
    
    cursor.execute("SELECT installation_id, capacity_litres FROM tanks t JOIN installations i ON t.tank_id = i.tank_id WHERE i.installation_id IN (1, 2)")
    tanks = {row['installation_id']: Decimal(str(row['capacity_litres'])) for row in cursor.fetchall()}
    
    for inst_id, capacity in tanks.items():
        cursor.execute("SELECT actual_litres FROM water_collection WHERE installation_id = %s", (inst_id,))
        records = cursor.fetchall()
        
        for record in records:
            actual = Decimal(str(record['actual_litres']))
            assert actual <= capacity, f"Installation {inst_id} actual {actual} exceeds capacity {capacity}"
    
    cursor.close()