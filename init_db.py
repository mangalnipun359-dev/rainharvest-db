#!/usr/bin/env python3
import os
import sys
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv, set_key

ENV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
EXAMPLE_ENV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env.example')

def load_env():
    if os.path.exists(ENV_PATH):
        load_dotenv(ENV_PATH)
        return True
    return False

def prompt_credentials():
    print("\n" + "="*60)
    print("RainHarvest DB - First Time Setup")
    print("="*60)
    print("No .env file found. Please provide MySQL connection details.")
    print()
    
    host = input("MySQL Host [localhost]: ").strip() or "localhost"
    port = input("MySQL Port [3306]: ").strip() or "3306"
    user = input("MySQL User [root]: ").strip() or "root"
    password = input("MySQL Password: ").strip()
    db_name = input("Database Name [rainharvest]: ").strip() or "rainharvest"
    
    return host, int(port), user, password, db_name

def test_connection(host, port, user, password, database=None):
    config = {
        'host': host,
        'port': port,
        'user': user,
        'password': password,
        'connection_timeout': 10
    }
    if database:
        config['database'] = database
    
    try:
        conn = mysql.connector.connect(**config)
        conn.close()
        return True, None
    except Error as e:
        return False, str(e)

def write_env(host, port, user, password, db_name):
    if not os.path.exists(EXAMPLE_ENV_PATH):
        print("ERROR: .env.example not found!")
        return False
    
    with open(EXAMPLE_ENV_PATH, 'r') as f:
        content = f.read()
    
    content = content.replace('DB_HOST=localhost', f'DB_HOST={host}')
    content = content.replace('DB_PORT=3306', f'DB_PORT={port}')
    content = content.replace('DB_USER=root', f'DB_USER={user}')
    content = content.replace('DB_PASSWORD=your_password_here', f'DB_PASSWORD={password}')
    content = content.replace('DB_NAME=rainharvest', f'DB_NAME={db_name}')
    
    with open(ENV_PATH, 'w') as f:
        f.write(content)
    
    print(f"\n.env file created at {ENV_PATH}")
    return True

def parse_sql_statements(sql_content):
    lines = sql_content.split('\n')
    statements = []
    current_stmt = []
    delimiter = ';'
    in_delimiter_block = False
    
    for line in lines:
        stripped = line.strip()
        
        if not stripped or stripped.startswith('--'):
            continue
            
        if stripped.upper().startswith('DELIMITER '):
            parts = stripped.split(None, 1)
            if len(parts) > 1:
                new_delimiter = parts[1]
                if new_delimiter == ';':
                    in_delimiter_block = False
                else:
                    in_delimiter_block = True
                delimiter = new_delimiter
            continue
        
        current_stmt.append(line)
        
        if in_delimiter_block:
            if stripped.endswith(delimiter):
                stmt = '\n'.join(current_stmt).strip()
                if stmt.endswith(delimiter):
                    stmt = stmt[:-len(delimiter)].strip()
                if stmt:
                    statements.append(stmt)
                current_stmt = []
        else:
            if stripped.endswith(';'):
                stmt = '\n'.join(current_stmt).strip()
                if stmt.endswith(';'):
                    stmt = stmt[:-1].strip()
                if stmt:
                    statements.append(stmt)
                current_stmt = []
    
    if current_stmt:
        stmt = '\n'.join(current_stmt).strip()
        if stmt:
            statements.append(stmt)
    
    return statements

def run_sql_file(cursor, filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        sql_content = f.read()
    
    statements = parse_sql_statements(sql_content)
    for i, statement in enumerate(statements):
        if statement:
            try:
                cursor.execute(statement)
            except Error as e:
                print(f"  Failed at statement {i+1}: {e}")
                print(f"  Statement preview: {statement[:200]}...")
                raise

def initialize_database():
    sql_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sql')
    schema_path = os.path.join(sql_folder, 'schema.sql')
    seed_path = os.path.join(sql_folder, 'seed_data.sql')
    
    load_dotenv(ENV_PATH)
    
    config = {
        'host': os.getenv('DB_HOST', 'localhost'),
        'port': int(os.getenv('DB_PORT', 3306)),
        'user': os.getenv('DB_USER', 'root'),
        'password': os.getenv('DB_PASSWORD', ''),
        'connection_timeout': 10
    }
    
    print(f"\nConnecting to MySQL at {config['host']}:{config['port']}...")
    
    try:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        
        db_name = os.getenv('DB_NAME', 'rainharvest')
        print(f"Creating database '{db_name}' if not exists...")
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        
        cursor.execute(f"USE `{db_name}`")
        
        if os.path.exists(schema_path):
            print("Applying schema...")
            run_sql_file(cursor, schema_path)
            print("Schema applied successfully.")
        
        cursor.execute("SELECT COUNT(*) FROM buildings")
        count = cursor.fetchone()[0]
        
        if count == 0 and os.path.exists(seed_path):
            print("Loading seed data...")
            run_sql_file(cursor, seed_path)
            print("Seed data loaded successfully.")
        elif count > 0:
            print(f"Database already has {count} buildings. Skipping seed data.")
        
        cursor.close()
        conn.close()
        print("\nDatabase initialization complete!")
        return True
        
    except Error as e:
        print(f"\nERROR: Database initialization failed: {e}")
        return False

def main():
    print("RainHarvest DB - Database Initializer")
    print("-" * 40)
    
    if not load_env():
        print(".env file not found.")
        host, port, user, password, db_name = prompt_credentials()
        
        print("\nTesting connection...")
        success, error = test_connection(host, port, user, password)
        if not success:
            print(f"Connection failed: {error}")
            print("Please check your credentials and ensure MySQL is running.")
            sys.exit(1)
        
        print("Connection successful!")
        write_env(host, port, user, password, db_name)
    else:
        print(".env file found. Using existing configuration.")
        load_dotenv(ENV_PATH)
        host = os.getenv('DB_HOST')
        port = int(os.getenv('DB_PORT'))
        user = os.getenv('DB_USER')
        password = os.getenv('DB_PASSWORD')
        
        print("Testing existing connection...")
        success, error = test_connection(host, port, user, password)
        if not success:
            print(f"Connection failed: {error}")
            print("Re-prompting for credentials...")
            host, port, user, password, db_name = prompt_credentials()
            success, error = test_connection(host, port, user, password)
            if not success:
                print(f"Connection failed: {error}")
                sys.exit(1)
            write_env(host, port, user, password, db_name)
        else:
            print("Existing connection works!")
    
    if not initialize_database():
        sys.exit(1)

if __name__ == '__main__':
    main()