from services.base import BaseService

class BuildingService(BaseService):
    def __init__(self):
        super().__init__('buildings', 'building_id', allowed_sort_fields=['name', 'city', 'building_type', 'created_at'])
        self.search_fields = ['name', 'address', 'city', 'owner_name', 'contact']
    
    def get_with_stats(self, building_id):
        query = """
            SELECT b.*, 
                   COUNT(DISTINCT ca.catchment_id) as catchment_count,
                   SUM(ca.area_sqm) as total_catchment_area,
                   COUNT(DISTINCT t.tank_id) as tank_count,
                   SUM(t.capacity_litres) as total_tank_capacity,
                   COUNT(DISTINCT i.installation_id) as installation_count
            FROM buildings b
            LEFT JOIN catchment_areas ca ON b.building_id = ca.building_id
            LEFT JOIN tanks t ON b.building_id = t.building_id
            LEFT JOIN installations i ON b.building_id = i.building_id
            WHERE b.building_id = %s
            GROUP BY b.building_id
        """
        from db import execute_query
        result = execute_query(query, (building_id,))
        return result[0] if result else None
    
    def get_city_list(self):
        query = "SELECT DISTINCT city FROM buildings ORDER BY city"
        from db import execute_query
        return execute_query(query)
    
    def get_type_list(self):
        query = "SELECT DISTINCT building_type FROM buildings ORDER BY building_type"
        from db import execute_query
        return execute_query(query)

building_service = BuildingService()