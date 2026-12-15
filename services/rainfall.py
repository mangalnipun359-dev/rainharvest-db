from services.base import BaseService

class RainfallService(BaseService):
    def __init__(self):
        super().__init__('rainfall_records', 'rainfall_id', allowed_sort_fields=['city', 'record_date', 'rainfall_mm'])
        self.search_fields = ['city']
    
    def get_cities(self):
        query = "SELECT DISTINCT city FROM rainfall_records ORDER BY city"
        from db import execute_query
        return execute_query(query)
    
    def get_by_city_and_date_range(self, city, start_date, end_date):
        query = """
            SELECT * FROM rainfall_records
            WHERE city = %s AND record_date BETWEEN %s AND %s
            ORDER BY record_date
        """
        from db import execute_query
        return execute_query(query, (city, start_date, end_date))
    
    def get_monthly_summary(self, city, year):
        query = """
            SELECT MONTH(record_date) as month, SUM(rainfall_mm) as total_rainfall
            FROM rainfall_records
            WHERE city = %s AND YEAR(record_date) = %s
            GROUP BY MONTH(record_date)
            ORDER BY month
        """
        from db import execute_query
        return execute_query(query, (city, year))

rainfall_service = RainfallService()