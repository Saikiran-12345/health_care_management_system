import os
import csv
import json
import pandas as pd
import logging

logger = logging.getLogger(__name__)

class Ingestor:
    """Ingestor class responsible for reading data from CSV, JSON, and DB records."""
    
    @staticmethod
    def ingest_csv(file_path):
        """Reads CSV file and returns list of dictionaries, checking for format validity."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Source file not found: {file_path}")
            
        records = []
        try:
            # Use Pandas to parse CSV to guarantee uniform string and index representation
            df = pd.read_csv(file_path, keep_default_na=False)
            records = df.to_dict(orient="records")
            logger.info(f"Ingested {len(records)} rows from CSV: {file_path}")
            return records
        except Exception as e:
            logger.error(f"Error parsing CSV file {file_path}: {e}")
            # Fallback to standard csv reader if pandas fail
            try:
                with open(file_path, mode="r", encoding="utf-8-sig") as f:
                    reader = csv.DictReader(f)
                    records = [row for row in reader]
                return records
            except Exception as ex:
                raise ValueError(f"CSV Ingestion Failed: {str(ex)}") from e

    @staticmethod
    def ingest_json(file_path):
        """Reads a JSON file containing a list of records."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Source file not found: {file_path}")
            
        try:
            with open(file_path, mode="r", encoding="utf-8") as f:
                data = json.load(f)
                
            if isinstance(data, dict):
                # If JSON is a single object, wrap it or look for records key
                if "records" in data:
                    data = data["records"]
                else:
                    data = [data]
                    
            if not isinstance(data, list):
                raise ValueError("JSON file root must be a list of records or contain a 'records' array.")
                
            logger.info(f"Ingested {len(data)} records from JSON: {file_path}")
            return data
        except Exception as e:
            logger.error(f"Error parsing JSON file {file_path}: {e}")
            raise ValueError(f"JSON Ingestion Failed: {str(e)}") from e

    @staticmethod
    def ingest_raw_string(content, content_type="csv"):
        """Ingests data directly from string payloads (e.g. upload text areas)."""
        if not content:
            return []
            
        try:
            if content_type.lower() == "json":
                data = json.loads(content)
                if isinstance(data, dict) and "records" in data:
                    data = data["records"]
                elif isinstance(data, dict):
                    data = [data]
                return data
            else:
                # Treat as CSV string
                from io import StringIO
                f = StringIO(content.strip())
                reader = csv.DictReader(f)
                return [row for row in reader]
        except Exception as e:
            logger.error(f"Error parsing raw string content of type {content_type}: {e}")
            raise ValueError(f"Raw string ingestion failed: {e}")
