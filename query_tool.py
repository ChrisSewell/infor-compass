#!/usr/bin/env python3
"""
infor-compass query tool

A command-line tool for executing SQL queries against Infor Data Lake
and exporting results to CSV files.
"""

import argparse
import sys
import os
import csv
import re
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Tuple

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from datafabric.jdbc_connector import InforDataFabricJDBC
from utils.logger import get_logger


class QueryTool:
    """Main query tool for executing SQL against Infor Data Lake."""
    
    def __init__(self):
        """Initialize the query tool."""
        self.logger = get_logger(__name__)
        self.connector = None
        
    def connect(self) -> bool:
        """Establish connection to Data Lake."""
        try:
            self.connector = InforDataFabricJDBC()
            if self.connector.connect():
                self.logger.info("Successfully connected to Infor Data Lake")
                return True
            else:
                self.logger.error("Failed to connect to Infor Data Lake")
                return False
        except Exception as e:
            self.logger.error(f"Connection error: {e}")
            return False
    
    def disconnect(self):
        """Close connection to Data Lake."""
        if self.connector:
            self.connector.close()
            self.logger.info("Disconnected from Infor Data Lake")
    
    def test_connection(self) -> bool:
        """Test the connection and configuration."""
        print("\n" + "="*60)
        print("Testing Infor Data Lake Connection")
        print("="*60)
        
        # Test Java
        print("\n1. Checking Java installation...")
        try:
            import subprocess
            result = subprocess.run(['java', '-version'], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                print("   ✅ Java is installed")
            else:
                print("   ❌ Java not found - please install Java 11+")
                return False
        except Exception as e:
            print(f"   ❌ Java check failed: {e}")
            return False
        
        # Test connection
        print("\n2. Testing Data Lake connection...")
        if self.connect():
            print("   ✅ Connection successful")
            
            # Test query
            print("\n3. Running test query...")
            if self.connector.test_connection():
                print("   ✅ Test query successful")
                
                # List some tables
                print("\n4. Sample tables available:")
                tables = self.connector.list_tables(limit=5)
                for table in tables:
                    print(f"   - {table['SCHEMA_NAME']}.{table['TABLE_NAME']}")
                
                print("\n✅ All tests passed! Setup is complete.")
                return True
            else:
                print("   ❌ Test query failed")
                return False
        else:
            print("   ❌ Connection failed")
            return False
    
    def read_sql_file(self, filepath: str) -> str:
        """Read SQL from file."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                sql = f.read().strip()
            self.logger.info(f"Read SQL from {filepath}")
            return sql
        except Exception as e:
            self.logger.error(f"Failed to read SQL file: {e}")
            raise
    
    def apply_limit(self, sql: str, limit: int) -> str:
        """Apply LIMIT clause to SQL if not already present."""
        # Check if LIMIT already exists (case-insensitive)
        if re.search(r'\bLIMIT\s+\d+', sql, re.IGNORECASE):
            self.logger.info("Query already contains LIMIT clause, not modifying")
            return sql
        
        # Remove any trailing semicolon and whitespace
        sql_trimmed = sql.rstrip().rstrip(';').rstrip()
        
        # Add LIMIT clause
        sql_with_limit = f"{sql_trimmed} LIMIT {limit}"
        self.logger.info(f"Added LIMIT {limit} to query")
        
        return sql_with_limit
    
    def execute_query(self, sql: str) -> Tuple[List[str], List[Tuple]]:
        """Execute SQL query and return results."""
        if not self.connector or not self.connector.is_connected():
            raise RuntimeError("Not connected to database")
        
        self.logger.info("Executing query...")
        return self.connector.execute_query(sql)
    
    def export_to_csv(self, columns: List[str], rows: List[Tuple], 
                     output_file: Optional[str] = None) -> str:
        """Export query results to CSV file."""
        if output_file is None:
            # Generate filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"query_results_{timestamp}.csv"
        
        output_path = Path("exports") / output_file
        output_path.parent.mkdir(exist_ok=True)
        
        try:
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                # Write header
                writer.writerow(columns)
                # Write data
                writer.writerows(rows)
            
            self.logger.info(f"Exported {len(rows)} rows to {output_path}")
            return str(output_path)
            
        except Exception as e:
            self.logger.error(f"Failed to export CSV: {e}")
            raise
    
    def run(self, sql_file: str, output_file: Optional[str] = None, 
            show_results: bool = False, limit: Optional[int] = None) -> bool:
        """
        Main execution flow.
        
        Args:
            sql_file: Path to SQL file
            output_file: Optional output CSV filename
            show_results: Whether to print results to console
            limit: Optional row limit to apply to query
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Connect
            if not self.connect():
                return False
            
            # Read SQL
            sql = self.read_sql_file(sql_file)
            
            # Apply limit if specified
            limit_applied = False
            if limit is not None:
                original_sql = sql
                sql = self.apply_limit(sql, limit)
                limit_applied = (sql != original_sql)
            
            # Execute query
            print(f"\nExecuting query from {sql_file}...")
            if limit is not None and limit_applied:
                print(f"With LIMIT {limit} applied")
            elif limit is not None and not limit_applied:
                print(f"Query already has LIMIT clause, using original")
            columns, rows = self.execute_query(sql)
            
            print(f"Query returned {len(rows)} rows with {len(columns)} columns")
            
            # Show sample results if requested
            if show_results and rows:
                print("\nSample results (first 10 rows):")
                print("-" * 80)
                # Print header
                print(" | ".join(columns))
                print("-" * 80)
                # Print rows
                for row in rows[:10]:
                    print(" | ".join(str(val) for val in row))
                if len(rows) > 10:
                    print(f"... and {len(rows) - 10} more rows")
                print("-" * 80)
            
            # Export to CSV
            if rows:
                csv_path = self.export_to_csv(columns, rows, output_file)
                print(f"\n✅ Results exported to: {csv_path}")
            else:
                print("\n⚠️  Query returned no results")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Query execution failed: {e}")
            print(f"\n❌ Error: {e}")
            return False
        
        finally:
            self.disconnect()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Execute SQL queries against Infor Data Lake",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Test connection
  python query_tool.py --test
  
  # Execute a SQL file
  python query_tool.py my_query.sql
  
  # Custom output path
  python query_tool.py my_query.sql -o results.csv
  
  # Show results in console
  python query_tool.py my_query.sql --show
  
  # Limit rows
  python query_tool.py my_query.sql --limit 10
        """
    )
    
    parser.add_argument('sql_file', nargs='?', 
                       help='SQL file to execute')
    parser.add_argument('-o', '--output', 
                       help='Output CSV filename (default: auto-generated)')
    parser.add_argument('--show', action='store_true',
                       help='Show sample results in console')
    parser.add_argument('--limit', type=int, metavar='N',
                       help='Limit results to N rows (adds LIMIT clause if not present)')
    parser.add_argument('--test', action='store_true',
                       help='Test connection and configuration')
    
    args = parser.parse_args()
    
    # Create tool instance
    tool = QueryTool()
    
    # Handle test mode
    if args.test:
        success = tool.test_connection()
        sys.exit(0 if success else 1)
    
    # Require SQL file for query mode
    if not args.sql_file:
        parser.error("SQL file is required (or use --test)")
    
    # Check if SQL file exists
    if not os.path.exists(args.sql_file):
        print(f"❌ Error: SQL file not found: {args.sql_file}")
        sys.exit(1)
    
    # Execute query
    success = tool.run(args.sql_file, args.output, args.show, args.limit)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main() 