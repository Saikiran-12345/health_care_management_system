import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)

class DataQualityAuditor:
    """DataQualityAuditor class analyzing dataset structural completeness and quality scores."""
    
    @staticmethod
    def audit_records(raw_records, validation_reports, duplicate_count, total_columns_expected):
        """Audits batch records and computes a clean percentage-based data quality score."""
        if not raw_records:
            return {
                "quality_score": 100.0,
                "total_records": 0,
                "empty_cells": 0,
                "validation_errors": 0,
                "duplicate_count": 0,
                "completeness_ratio": 100.0,
                "validity_ratio": 100.0
            }
            
        try:
            df = pd.DataFrame(raw_records)
            
            # Count empty cells or Null values using Pandas/NumPy
            empty_count = int(df.isna().sum().sum()) + int((df == "").sum().sum())
            total_cells = len(df) * total_columns_expected
            
            # Validity checks
            total_validation_errors = sum(len(report) for report in validation_reports)
            
            # Compute Ratios
            completeness = 1.0 - (empty_count / total_cells) if total_cells > 0 else 1.0
            validity = 1.0 - (total_validation_errors / len(raw_records)) if len(raw_records) > 0 else 1.0
            duplicity = duplicate_count / len(raw_records) if len(raw_records) > 0 else 0.0
            
            # Quality Score Formula
            # 50% Weight to Validity, 30% Weight to Completeness, 20% Weight to Uniqueness
            quality_score = (validity * 50.0) + (completeness * 30.0) + ((1.0 - duplicity) * 20.0)
            quality_score = max(0.0, min(100.0, quality_score)) # Clamp between 0 and 100
            
            return {
                "quality_score": round(quality_score, 1),
                "total_records": len(raw_records),
                "empty_cells": empty_count,
                "validation_errors": total_validation_errors,
                "duplicate_count": duplicate_count,
                "completeness_ratio": round(completeness * 100, 1),
                "validity_ratio": round(validity * 100, 1)
            }
        except Exception as e:
            logger.error(f"Error executing data quality audit: {e}")
            return {
                "quality_score": 50.0,
                "error": str(e)
            }
