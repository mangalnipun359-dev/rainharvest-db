from services.base import BaseService

class InstallationService(BaseService):
    def __init__(self):
        super().__init__('installations', 'installation_id')
        self.search_fields = ['filter_type']
    
    def get_by_building(self, building_id):
        query = """
            SELECT i.*, b.name as building_name, ca.surface_type, ca.area_sqm, ca.runoff_coefficient,
                   t.capacity_litres, t.tank_type, t.material as tank_material
            FROM installations i
            JOIN buildings b ON i.building_id = b.building_id
            JOIN catchment_areas ca ON i.catchment_id = ca.catchment_id
            JOIN tanks t ON i.tank_id = t.tank_id
            WHERE i.building_id = %s
            ORDER BY i.install_date
        """
        from db import execute_query
        return execute_query(query, (building_id,))
    
    def get_all_with_details(self, page=1, per_page=20, search=None, sort_by=None, sort_order='asc', filters=None):
        offset = (page - 1) * per_page
        
        where_clauses = []
        params = []
        
        base_query = """
            SELECT i.*, b.name as building_name, b.city, ca.surface_type, ca.area_sqm, ca.runoff_coefficient,
                   t.capacity_litres, t.tank_type, t.material as tank_material
            FROM installations i
            JOIN buildings b ON i.building_id = b.building_id
            JOIN catchment_areas ca ON i.catchment_id = ca.catchment_id
            JOIN tanks t ON i.tank_id = t.tank_id
        """
        
        if search:
            where_clauses.append("(b.name LIKE %s OR b.city LIKE %s OR i.filter_type LIKE %s)")
            params.extend([f'%{search}%'] * 3)
        
        if filters:
            for key, value in filters.items():
                if value:
                    where_clauses.append(f"`{key}` = %s")
                    params.append(value)
        
        where_sql = ''
        if where_clauses:
            where_sql = 'WHERE ' + ' AND '.join(where_clauses)
        
        order_sql = ''
        allowed_sort = ['install_date', 'cost', 'status', 'filter_type', 'building_name', 'city']
        if sort_by and sort_by in allowed_sort:
            order_dir = 'DESC' if sort_order.lower() == 'desc' else 'ASC'
            order_sql = f'ORDER BY `{sort_by}` {order_dir}'
        else:
            order_sql = 'ORDER BY i.installation_id'
        
        count_query = f'SELECT COUNT(*) as total FROM installations i JOIN buildings b ON i.building_id = b.building_id JOIN catchment_areas ca ON i.catchment_id = ca.catchment_id JOIN tanks t ON i.tank_id = t.tank_id {where_sql}'
        from db import execute_query
        total_result = execute_query(count_query, params)
        total = total_result[0]['total'] if total_result else 0
        
        query = f'{base_query} {where_sql} {order_sql} LIMIT %s OFFSET %s'
        params.extend([per_page, offset])
        items = execute_query(query, params)
        
        total_pages = (total + per_page - 1) // per_page
        
        return {
            'items': items,
            'total': total,
            'page': page,
            'per_page': per_page,
            'total_pages': total_pages,
            'has_prev': page > 1,
            'has_next': page < total_pages
        }
    
    def get_filter_types(self):
        return ['mesh', 'sand', 'charcoal', 'first_flush', 'multi_stage', 'none']
    
    def get_statuses(self):
        return ['active', 'inactive', 'under_maintenance', 'decommissioned']
    
    def get_for_estimator(self):
        query = """
            SELECT i.installation_id, b.name as building_name, b.city,
                   ca.area_sqm, ca.runoff_coefficient,
                   t.capacity_litres
            FROM installations i
            JOIN buildings b ON i.building_id = b.building_id
            JOIN catchment_areas ca ON i.catchment_id = ca.catchment_id
            JOIN tanks t ON i.tank_id = t.tank_id
            WHERE i.status = 'active'
            ORDER BY b.name
        """
        from db import execute_query
        return execute_query(query)

installation_service = InstallationService()