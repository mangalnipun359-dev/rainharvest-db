import os
from datetime import date, timedelta
from services.base import BaseService
from config import Config

class MaintenanceService(BaseService):
    def __init__(self):
        super().__init__('maintenance', 'maintenance_id', allowed_sort_fields=['maintenance_date', 'task_type', 'cost', 'next_due_date', 'technician'])
        self.search_fields = ['technician', 'notes']
    
    def get_by_installation(self, installation_id, page=1, per_page=20):
        offset = (page - 1) * per_page
        
        query = """
            SELECT m.*, i.installation_id, b.name as building_name
            FROM maintenance m
            JOIN installations i ON m.installation_id = i.installation_id
            JOIN buildings b ON i.building_id = b.building_id
            WHERE m.installation_id = %s
            ORDER BY m.maintenance_date DESC
            LIMIT %s OFFSET %s
        """
        from db import execute_query
        items = execute_query(query, (installation_id, per_page, offset))
        
        count_query = "SELECT COUNT(*) as total FROM maintenance WHERE installation_id = %s"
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
            SELECT m.*, i.installation_id, b.name as building_name, b.city
            FROM maintenance m
            JOIN installations i ON m.installation_id = i.installation_id
            JOIN buildings b ON i.building_id = b.building_id
        """
        
        if search:
            where_clauses.append("(b.name LIKE %s OR m.technician LIKE %s OR m.notes LIKE %s)")
            params.extend([f'%{search}%'] * 3)
        
        if filters:
            for key, value in filters.items():
                if value:
                    where_clauses.append(f"m.`{key}` = %s")
                    params.append(value)
        
        where_sql = ''
        if where_clauses:
            where_sql = 'WHERE ' + ' AND '.join(where_clauses)
        
        order_sql = ''
        allowed_sort = ['maintenance_date', 'task_type', 'cost', 'next_due_date', 'technician']
        if sort_by and sort_by in allowed_sort:
            order_dir = 'DESC' if sort_order.lower() == 'desc' else 'ASC'
            order_sql = f'ORDER BY m.`{sort_by}` {order_dir}'
        else:
            order_sql = 'ORDER BY m.maintenance_date DESC'
        
        count_query = f'SELECT COUNT(*) as total FROM maintenance m JOIN installations i ON m.installation_id = i.installation_id JOIN buildings b ON i.building_id = b.building_id {where_sql}'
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
    
    def get_due_maintenance(self, days_ahead=7):
        query = """
            SELECT m.*, i.installation_id, b.name as building_name, b.city,
                   DATEDIFF(m.next_due_date, CURDATE()) as days_until_due,
                   CASE 
                       WHEN m.next_due_date < CURDATE() THEN 'overdue'
                       WHEN m.next_due_date <= DATE_ADD(CURDATE(), INTERVAL %s DAY) THEN 'upcoming'
                       ELSE 'scheduled'
                   END as due_status
            FROM maintenance m
            JOIN installations i ON m.installation_id = i.installation_id
            JOIN buildings b ON i.building_id = b.building_id
            WHERE m.next_due_date IS NOT NULL
            AND m.next_due_date <= DATE_ADD(CURDATE(), INTERVAL %s DAY)
            ORDER BY m.next_due_date
        """
        from db import execute_query
        return execute_query(query, (days_ahead, days_ahead))
    
    def get_overdue_maintenance(self):
        query = """
            SELECT m.*, i.installation_id, b.name as building_name, b.city,
                   DATEDIFF(CURDATE(), m.next_due_date) as days_overdue
            FROM maintenance m
            JOIN installations i ON m.installation_id = i.installation_id
            JOIN buildings b ON i.building_id = b.building_id
            WHERE m.next_due_date IS NOT NULL
            AND m.next_due_date < CURDATE()
            ORDER BY m.next_due_date
        """
        from db import execute_query
        return execute_query(query)
    
    def get_task_types(self):
        return ['cleaning', 'repair', 'filter change', 'inspection']
    
    def save_attachment(self, file, maintenance_id):
        if not file or file.filename == '':
            return None
        
        filename = file.filename
        ext = os.path.splitext(filename)[1].lower()
        allowed_ext = {'.pdf', '.png', '.jpg', '.jpeg'}
        
        if ext not in allowed_ext:
            raise ValueError('Invalid file type. Allowed: PDF, PNG, JPG, JPEG')
        
        if file.content_length and file.content_length > Config.MAX_CONTENT_LENGTH:
            raise ValueError('File too large. Max 16MB')
        
        safe_filename = f"maintenance_{maintenance_id}_{date.today().isoformat()}{ext}"
        filepath = os.path.join(Config.UPLOAD_FOLDER, safe_filename)
        
        file.save(filepath)
        return safe_filename
    
    def mark_done(self, maintenance_id, next_due_date):
        query = "CALL mark_maintenance_done(%s, %s)"
        from db import execute_query
        execute_query(query, (maintenance_id, next_due_date), fetch=False, commit=True)

maintenance_service = MaintenanceService()