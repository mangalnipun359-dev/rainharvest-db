from services.base import BaseService

class WaterCollectionService(BaseService):
    def __init__(self):
        super().__init__('water_collection', 'collection_id', allowed_sort_fields=['record_date', 'rainfall_mm', 'estimated_litres', 'actual_litres', 'overflow_litres'])
        self.search_fields = []
    
    def get_by_installation(self, installation_id, page=1, per_page=20, sort_by='record_date', sort_order='desc'):
        offset = (page - 1) * per_page
        allowed_sort = ['record_date', 'rainfall_mm', 'estimated_litres', 'actual_litres', 'overflow_litres']
        if sort_by not in allowed_sort:
            sort_by = 'record_date'
        order_dir = 'DESC' if sort_order.lower() == 'desc' else 'ASC'
        
        query = """
            SELECT wc.*, i.installation_id, b.name as building_name, b.city
            FROM water_collection wc
            JOIN installations i ON wc.installation_id = i.installation_id
            JOIN buildings b ON i.building_id = b.building_id
            WHERE wc.installation_id = %s
            ORDER BY wc.`{}` {}
            LIMIT %s OFFSET %s
        """.format(sort_by, order_dir)
        
        from db import execute_query
        items = execute_query(query, (installation_id, per_page, offset))
        
        count_query = "SELECT COUNT(*) as total FROM water_collection WHERE installation_id = %s"
        total_result = execute_query(count_query, (installation_id,))
        total = total_result[0]['total'] if total_result else 0
        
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
    
    def get_all_with_details(self, page=1, per_page=20, search=None, sort_by=None, sort_order='asc', filters=None):
        offset = (page - 1) * per_page
        
        where_clauses = []
        params = []
        
        base_query = """
            SELECT wc.*, i.installation_id, b.name as building_name, b.city
            FROM water_collection wc
            JOIN installations i ON wc.installation_id = i.installation_id
            JOIN buildings b ON i.building_id = b.building_id
        """
        
        if search:
            where_clauses.append("(b.name LIKE %s OR b.city LIKE %s)")
            params.extend([f'%{search}%'] * 2)
        
        if filters:
            for key, value in filters.items():
                if value:
                    where_clauses.append(f"wc.`{key}` = %s")
                    params.append(value)
        
        where_sql = ''
        if where_clauses:
            where_sql = 'WHERE ' + ' AND '.join(where_clauses)
        
        order_sql = ''
        allowed_sort = ['record_date', 'rainfall_mm', 'estimated_litres', 'actual_litres', 'overflow_litres']
        if sort_by and sort_by in allowed_sort:
            order_dir = 'DESC' if sort_order.lower() == 'desc' else 'ASC'
            order_sql = f'ORDER BY wc.`{sort_by}` {order_dir}'
        else:
            order_sql = 'ORDER BY wc.record_date DESC'
        
        count_query = f'SELECT COUNT(*) as total FROM water_collection wc JOIN installations i ON wc.installation_id = i.installation_id JOIN buildings b ON i.building_id = b.building_id {where_sql}'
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
    
    def calculate_estimates(self, installation_id, start_date, end_date):
        from db import execute_query
        
        query = """
            CALL calculate_collection(%s, %s, %s)
        """
        execute_query(query, (installation_id, start_date, end_date), fetch=False, commit=True)
        
        return self.get_by_installation(installation_id, page=1, per_page=1000)
    
    def get_summary_by_installation(self, installation_id):
        query = """
            SELECT 
                SUM(estimated_litres) as total_estimated,
                SUM(actual_litres) as total_actual,
                SUM(overflow_litres) as total_overflow,
                COUNT(*) as record_count,
                MIN(record_date) as first_record,
                MAX(record_date) as last_record
            FROM water_collection
            WHERE installation_id = %s
        """
        from db import execute_query
        result = execute_query(query, (installation_id,))
        return result[0] if result else {}

water_collection_service = WaterCollectionService()