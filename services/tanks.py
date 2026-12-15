from services.base import BaseService

class TankService(BaseService):
    def __init__(self):
        super().__init__('tanks', 'tank_id', allowed_sort_fields=['tank_type', 'capacity_litres', 'material', 'status', 'created_at'])
        self.search_fields = ['material']
    
    def get_by_building(self, building_id):
        query = "SELECT * FROM tanks WHERE building_id = %s ORDER BY tank_type"
        from db import execute_query
        return execute_query(query, (building_id,))
    
    def get_tank_types(self):
        return ['underground', 'overhead', 'surface', 'modular']
    
    def get_materials(self):
        return ['concrete', 'plastic', 'steel', 'fiberglass', 'masonry']
    
    def get_statuses(self):
        return ['active', 'inactive', 'maintenance', 'decommissioned']

tank_service = TankService()