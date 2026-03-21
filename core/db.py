"""
Database connection and initialization module
Handles MySQL connection and schema setup
"""
import mysql.connector
from mysql.connector import Error
from .config import Config

def get_db_connection():
    """
    Create and return a MySQL database connection
    Returns: MySQL connection object or None if connection fails
    """
    try:
        connection = mysql.connector.connect(**Config.DB_CONFIG)
        return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

def init_db():
    """
    Initialize the database by executing schema.sql
    Creates tables and inserts default data
    """
    try:
        # Connect without specifying database first
        temp_config = Config.DB_CONFIG.copy()
        db_name = temp_config.pop('database')
        
        connection = mysql.connector.connect(**temp_config)
        cursor = connection.cursor()
        
        import os
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        schema_path = os.path.join(base_dir, 'schema.sql')
        
        # Read and execute schema.sql
        with open(schema_path, 'r', encoding='utf-8') as f:
            sql_script = f.read()
        
        # Execute each statement separately
        for statement in sql_script.split(';'):
            statement = statement.strip()
            if statement:
                cursor.execute(statement)
        
        connection.commit()
        cursor.close()
        connection.close()
        
        print("Database initialized successfully!")
        print(f"Default admin: admin@examsecure.edu / admin123")
        print(f"Default invigilator: john.smith@examsecure.edu / invigi123")
        
    except Error as e:
        print(f"Error initializing database: {e}")
    except FileNotFoundError:
        print("Error: schema.sql file not found!")

def execute_query(query, params=None, fetch=False):
    """
    Execute a SQL query with optional parameters
    
    Args:
        query: SQL query string
        params: Tuple of parameters for parameterized queries
        fetch: If True, return results; if False, commit changes
    
    Returns:
        Query results if fetch=True, otherwise None
    """
    connection = get_db_connection()
    if not connection:
        return None
    
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, params or ())
        
        if fetch:
            result = cursor.fetchall()
            cursor.close()
            connection.close()
            return result
        else:
            connection.commit()
            last_id = cursor.lastrowid
            cursor.close()
            connection.close()
            return last_id
            
    except Error as e:
        print(f"Database error: {e}")
        return None

if __name__ == "__main__":
    # Run this file directly to initialize the database
    init_db()
