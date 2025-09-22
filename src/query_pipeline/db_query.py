import logging
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
import json

class DbQuery:
    def __init__(self, db_connection):
        """
        Initialize database query component
        
        Args:
            db_connection: Database connection object
        """
        self.db_connection = db_connection
        self.query_count = 0
        self.query_history = []

    def execute_query(self, query: str, params: Optional[tuple] = None) -> Optional[List[Dict]]:
        """
        Execute a SQL query safely with optional parameters
        
        Args:
            query: SQL query string
            params: Optional query parameters for parameterized queries
            
        Returns:
            Query results as list of dictionaries or None if error
        """
        cursor = self.db_connection.cursor()
        try:
            self.query_count += 1
            start_time = datetime.now()
            
            # Execute query with or without parameters
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            # Fetch results
            results = cursor.fetchall()
            
            # Convert to list of dictionaries if cursor has description
            if cursor.description:
                columns = [desc[0] for desc in cursor.description]
                results = [dict(zip(columns, row)) for row in results]
            
            # Log query execution
            execution_time = (datetime.now() - start_time).total_seconds()
            self._log_query(query, params, len(results) if results else 0, execution_time)
            
            logging.info(f"Query executed successfully, returned {len(results) if results else 0} rows")
            return results
            
        except Exception as e:
            logging.error(f"Error executing query: {e}")
            logging.error(f"Query: {query}")
            if params:
                logging.error(f"Parameters: {params}")
            return None
        finally:
            cursor.close()

    def get_record_by_id(self, table_name: str, record_id: Union[str, int], 
                        id_column: str = "id") -> Optional[Dict]:
        """
        Get a specific record by ID from a table
        
        Args:
            table_name: Name of the table
            record_id: ID of the record to fetch
            id_column: Name of the ID column (default: "id")
            
        Returns:
            Record as dictionary or None if not found
        """
        # Sanitize table name (basic protection)
        if not table_name.replace('_', '').isalnum():
            logging.error(f"Invalid table name: {table_name}")
            return None
            
        query = f"SELECT * FROM {table_name} WHERE {id_column} = %s"
        results = self.execute_query(query, (record_id,))
        
        if results and len(results) > 0:
            return results[0]
        return None

    def search_documents(self, search_term: str, table_name: str = "documents", 
                        search_columns: List[str] = None, limit: int = 10) -> List[Dict]:
        """
        Search for documents containing specific terms
        
        Args:
            search_term: Term to search for
            table_name: Table to search in
            search_columns: Columns to search in (default: ["title", "content"])
            limit: Maximum number of results
            
        Returns:
            List of matching documents
        """
        if search_columns is None:
            search_columns = ["title", "content"]
        
        # Build search conditions
        conditions = []
        params = []
        
        for column in search_columns:
            conditions.append(f"{column} ILIKE %s")
            params.append(f"%{search_term}%")
        
        where_clause = " OR ".join(conditions)
        query = f"""
            SELECT * FROM {table_name} 
            WHERE {where_clause}
            ORDER BY created_at DESC
            LIMIT %s
        """
        params.append(limit)
        
        return self.execute_query(query, tuple(params)) or []

    def get_documents_by_metadata(self, metadata_filters: Dict[str, Any], 
                                 table_name: str = "documents") -> List[Dict]:
        """
        Get documents based on metadata filters
        
        Args:
            metadata_filters: Dictionary of metadata key-value pairs
            table_name: Table to query
            
        Returns:
            List of matching documents
        """
        conditions = []
        params = []
        
        for key, value in metadata_filters.items():
            if isinstance(value, str):
                conditions.append(f"metadata->>'$1' = %s")
                params.extend([key, value])
            else:
                conditions.append(f"metadata->>'$1' = %s")
                params.extend([key, str(value)])
        
        where_clause = " AND ".join(conditions)
        query = f"SELECT * FROM {table_name} WHERE {where_clause}"
        
        return self.execute_query(query, tuple(params)) or []

    def insert_document(self, document_data: Dict[str, Any], 
                       table_name: str = "documents") -> Optional[int]:
        """
        Insert a new document into the database
        
        Args:
            document_data: Document data dictionary
            table_name: Table to insert into
            
        Returns:
            ID of inserted document or None if failed
        """
        try:
            # Prepare insert query
            columns = list(document_data.keys())
            placeholders = ["%s"] * len(columns)
            values = list(document_data.values())
            
            # Add timestamp if not present
            if 'created_at' not in columns:
                columns.append('created_at')
                placeholders.append("%s")
                values.append(datetime.now())
            
            query = f"""
                INSERT INTO {table_name} ({', '.join(columns)})
                VALUES ({', '.join(placeholders)})
                RETURNING id
            """
            
            result = self.execute_query(query, tuple(values))
            if result and len(result) > 0:
                return result[0].get('id')
            return None
            
        except Exception as e:
            logging.error(f"Error inserting document: {e}")
            return None

    def update_document(self, document_id: Union[str, int], 
                       update_data: Dict[str, Any],
                       table_name: str = "documents") -> bool:
        """
        Update an existing document
        
        Args:
            document_id: ID of document to update
            update_data: Data to update
            table_name: Table to update
            
        Returns:
            Success status
        """
        try:
            set_clauses = []
            params = []
            
            for key, value in update_data.items():
                set_clauses.append(f"{key} = %s")
                params.append(value)
            
            # Add updated_at timestamp
            set_clauses.append("updated_at = %s")
            params.append(datetime.now())
            params.append(document_id)
            
            query = f"""
                UPDATE {table_name} 
                SET {', '.join(set_clauses)}
                WHERE id = %s
            """
            
            result = self.execute_query(query, tuple(params))
            return result is not None
            
        except Exception as e:
            logging.error(f"Error updating document: {e}")
            return False

    def delete_document(self, document_id: Union[str, int], 
                       table_name: str = "documents") -> bool:
        """
        Delete a document from the database
        
        Args:
            document_id: ID of document to delete
            table_name: Table to delete from
            
        Returns:
            Success status
        """
        query = f"DELETE FROM {table_name} WHERE id = %s"
        result = self.execute_query(query, (document_id,))
        return result is not None

    def get_document_stats(self, table_name: str = "documents") -> Dict[str, Any]:
        """
        Get statistics about documents in the database
        
        Args:
            table_name: Table to analyze
            
        Returns:
            Statistics dictionary
        """
        stats_queries = {
            'total_documents': f"SELECT COUNT(*) as count FROM {table_name}",
            'recent_documents': f"""
                SELECT COUNT(*) as count FROM {table_name} 
                WHERE created_at >= NOW() - INTERVAL '7 days'
            """,
            'avg_content_length': f"""
                SELECT AVG(LENGTH(content)) as avg_length FROM {table_name}
                WHERE content IS NOT NULL
            """
        }
        
        stats = {}
        for stat_name, query in stats_queries.items():
            result = self.execute_query(query)
            if result and len(result) > 0:
                stats[stat_name] = result[0].get('count') or result[0].get('avg_length')
            else:
                stats[stat_name] = 0
        
        return stats

    def _log_query(self, query: str, params: Optional[tuple], 
                  result_count: int, execution_time: float):
        """
        Log query execution details
        
        Args:
            query: Executed query
            params: Query parameters
            result_count: Number of results returned
            execution_time: Execution time in seconds
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'query': query[:200] + "..." if len(query) > 200 else query,
            'params_count': len(params) if params else 0,
            'result_count': result_count,
            'execution_time': execution_time
        }
        
        self.query_history.append(log_entry)
        
        # Keep only last 100 queries
        if len(self.query_history) > 100:
            self.query_history = self.query_history[-100:]

    def get_query_statistics(self) -> Dict[str, Any]:
        """
        Get query execution statistics
        
        Returns:
            Statistics about query performance
        """
        if not self.query_history:
            return {'total_queries': 0}
        
        execution_times = [entry['execution_time'] for entry in self.query_history]
        result_counts = [entry['result_count'] for entry in self.query_history]
        
        return {
            'total_queries': self.query_count,
            'avg_execution_time': sum(execution_times) / len(execution_times),
            'max_execution_time': max(execution_times),
            'min_execution_time': min(execution_times),
            'avg_result_count': sum(result_counts) / len(result_counts),
            'recent_queries': len(self.query_history)
        }

    def close_connection(self):
        """Close the database connection"""
        if self.db_connection:
            try:
                self.db_connection.close()
                logging.info("Database connection closed")
            except Exception as e:
                logging.error(f"Error closing database connection: {e}")

    def __del__(self):
        """Destructor to ensure connection is closed"""
        self.close_connection()