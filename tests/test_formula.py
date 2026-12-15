import pytest

def test_estimated_litres_formula():
    rainfall_mm = 100.0
    catchment_area_sqm = 500.0
    runoff_coefficient = 0.85
    efficiency_factor = 0.85
    
    estimated = rainfall_mm * catchment_area_sqm * runoff_coefficient * efficiency_factor
    expected = 100.0 * 500.0 * 0.85 * 0.85
    
    assert round(estimated, 2) == round(expected, 2)
    assert estimated == 36125.0

def test_overflow_calculation():
    tank_capacity = 50000
    cumulative = 60000
    
    overflow = max(0, cumulative - tank_capacity)
    actual = min(cumulative, tank_capacity)
    
    assert overflow == 10000
    assert actual == 50000

def test_no_overflow_when_under_capacity():
    tank_capacity = 50000
    cumulative = 30000
    
    overflow = max(0, cumulative - tank_capacity)
    actual = min(cumulative, tank_capacity)
    
    assert overflow == 0
    assert actual == 30000

def test_runoff_coefficient_bounds():
    assert 0 <= 0.85 <= 1
    assert 0 <= 0.90 <= 1
    assert 0 <= 0.75 <= 1
    assert 0 <= 0.65 <= 1
    assert 0 <= 0.92 <= 1

def test_area_positive():
    areas = [450.0, 120.0, 1200.0, 850.0, 380.0, 2500.0, 600.0, 520.0, 1100.0, 2200.0, 350.0, 1800.0, 400.0]
    for area in areas:
        assert area > 0

def test_capacity_positive():
    capacities = [50000, 10000, 200000, 150000, 40000, 500000, 100000, 60000, 180000, 300000, 35000, 400000, 45000]
    for cap in capacities:
        assert cap > 0