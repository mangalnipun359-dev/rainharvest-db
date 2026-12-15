import logging
from db import execute_query, execute_many
from config import Config

logger = logging.getLogger(__name__)

class BaseService:
    def __init__(self, table_name, primary_key, allowed_sort_fields=None):
        self.table_name = table_name
        self.primary_key = primary_key
        self.allowed_sort_fields = allowed_sort_fields or []
    
    def get_all(self, page=1, per_page=20, search=None, sort_by=None, sort_order='asc', filters=None):
        offset = (page - 1) * per_page
        
        where_clauses = []
        params = []
        
        if search:
            where_clauses.append(self._build_search_clause(search))
            params.extend([f'%{search}%'] * self._search_field_count())
        
        if filters:
            for key, value in filters.items():
                if value:
                    where_clauses.append(f"`{key}` = %s")
                    params.append(value)
        
        where_sql = ''
        if where_clauses:
            where_sql = 'WHERE ' + ' AND '.join(where_clauses)
        
        order_sql = ''
        if sort_by and self.allowed_sort_fields and sort_by in self.allowed_sort_fields:
            order_dir = 'DESC' if sort_order.lower() == 'desc' else 'ASC'
            order_sql = f'ORDER BY `{sort_by}` {order_dir}'
        
        count_query = f'SELECT COUNT(*) as total FROM `{self.table_name}` {where_sql}'
        total_result = execute_query(count_query, params)
        total = total_result[0]['total'] if total_result else 0
        
        query = f'SELECT * FROM `{self.table_name}` {where_sql} {order_sql} LIMIT %s OFFSET %s'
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
    
    def _build_search_clause(self, search):
        return ' OR '.join([f'`{field}` LIKE %s' for field in self.search_fields])
    
    def _search_field_count(self):
        return len(self.search_fields)
    
    def get_by_id(self, id):
        query = f'SELECT * FROM `{self.table_name}` WHERE `{self.primary_key}` = %s'
        result = execute_query(query, (id,))
        return result[0] if result else None
    
    def create(self, data):
        fields = ', '.join([f'`{k}`' for k in data.keys()])
        placeholders = ', '.join(['%s'] * len(data))
        query = f'INSERT INTO `{self.table_name}` ({fields}) VALUES ({placeholders})'
        execute_query(query, tuple(data.values()), fetch=False, commit=True)
        return self.get_by_id(execute_query('SELECT LAST_INSERT_ID() as id')[0]['id'])
    
    def update(self, id, data):
        if not data:
            return False
        set_clause = ', '.join([f'`{k}` = %s' for k in data.keys()])
        query = f'UPDATE `{self.table_name}` SET {set_clause} WHERE `{self.primary_key}` = %s'
        params = tuple(data.values()) + (id,)
        result = execute_query(query, params, fetch=False, commit=True)
        return result > 0
    
    def delete(self, id):
        query = f'DELETE FROM `{self.table_name}` WHERE `{self.primary_key}` = %s'
        result = execute_query(query, (id,), fetch=False, commit=True)
        return result > 0
    
    def export_csv(self, filters=None):
        where_clauses = []
        params = []
        
        if filters:
            for key, value in filters.items():
                if value:
                    where_clauses.append(f"`{key}` = %s")
                    params.append(value)
        
        where_sql = ''
        if where_clauses:
            where_sql = 'WHERE ' + ' AND '.join(where_clauses)
        
        query = f'SELECT * FROM `{self.table_name}` {where_sql}'
        return execute_query(query, params)

class PaginationHelper:
    @staticmethod
    def get_page_args(request, default_page=1, default_per_page=20):
        page = request.args.get('page', default_page, type=int)
        per_page = request.args.get('per_page', default_per_page, type=int)
        per_page = min(max(per_page, 10), 100)
        return page, per_page
    
    @staticmethod
    def get_sort_args(request, default_sort=None, default_order='asc'):
        sort_by = request.args.get('sort', default_sort)
        sort_order = request.args.get('order', default_order)
        return sort_by, sort_order
    
    @staticmethod
    def get_search_args(request):
        return request.args.get('search', '').strip()
    
    @staticmethod
    def get_filter_args(request, filter_fields):
        filters = {}
        for field in filter_fields:
            value = request.args.get(field)
            if value:
                filters[field] = value
        return filters