from services.base import BaseService

class CatchmentAreaService(BaseService):
    def __init__(self):
        super().__init__('catchment_areas', 'catchment_id', allowed_sort_fields=['surface_type', 'area_sqm', 'created_at'])
        self.search_fields = ['notes']
    
    def get_by_building(self, building_id):
        query = "SELECT * FROM catchment_areas WHERE building_id = %s ORDER BY surface_type"
        from db import execute_query
        return execute_query(query, (building_id,))
    
    def get_surface_types(self):
        return ['roof', 'terrace', 'paved']

catchment_service = CatchmentAreaService()