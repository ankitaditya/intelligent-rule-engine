"""
CSV Processing Utility

Handles CSV parsing, validation, and conversion to dataset records.

Author: Ankit Aditya
Date:   2026-02-13
"""

import csv
import io
import logging
from typing import List, Dict, Any, Tuple, Optional
from uuid import uuid4

logger = logging.getLogger(__name__)


class CSVProcessor:
    """Handles CSV file processing and validation"""

    # Standard column name mappings
    TEXT_COLUMN_NAMES = ["text", "body", "email_body", "content", "message", "input", "email", "description"]
    CATEGORY_COLUMN_NAMES = ["category", "label", "class", "ground_truth", "expected_category", "type", "issue_type"]

    @staticmethod
    def detect_columns(header: List[str]) -> Tuple[Optional[str], Optional[str]]:
        """
        Auto-detect text and category columns from header.
        Returns: (text_column, category_column)
        """
        header_lower = [h.lower().strip() for h in header]
        
        text_col = None
        for col_name in CSVProcessor.TEXT_COLUMN_NAMES:
            if col_name in header_lower:
                text_col = header[header_lower.index(col_name)]
                break
        
        category_col = None
        for col_name in CSVProcessor.CATEGORY_COLUMN_NAMES:
            if col_name in header_lower:
                category_col = header[header_lower.index(col_name)]
                break
        
        return text_col, category_col

    @staticmethod
    def parse_csv(
        file_content: str,
        text_column: Optional[str] = None,
        category_column: Optional[str] = None
    ) -> Tuple[List[Dict[str, Any]], bool, str]:
        """
        Parse CSV content and convert to dataset records.
        
        Returns:
            - records: List of parsed records
            - has_ground_truth: Whether category column exists
            - message: Status message
        """
        try:
            # Parse CSV
            reader = csv.DictReader(io.StringIO(file_content))
            if not reader.fieldnames:
                return [], False, "CSV is empty or invalid"
            
            # Auto-detect columns if not provided
            if not text_column or not category_column:
                detected_text, detected_category = CSVProcessor.detect_columns(list(reader.fieldnames))
                text_column = text_column or detected_text
                category_column = category_column or detected_category
            
            if not text_column:
                return [], False, "Could not find text/body column. Please specify manually."
            
            logger.info(f"Using text_column={text_column}, category_column={category_column}")
            
            records = []
            row_count = 0
            skip_count = 0
            
            for row_idx, row in enumerate(reader, start=2):  # Start from 2 (row 1 is header)
                try:
                    text = row.get(text_column, "").strip() if text_column in row else ""
                    
                    if not text:
                        logger.warning(f"Row {row_idx}: Empty text field, skipping")
                        skip_count += 1
                        continue
                    
                    category = row.get(category_column, "").strip() if category_column and category_column in row else None
                    
                    record = {
                        "id": f"rec-{str(uuid4())[:8]}",
                        "text": text,
                        "category": category if category else None,
                        "metadata": {
                            "source": "csv_import",
                            "row_number": row_idx,
                            "original_fields": {k: v for k, v in row.items() if k not in [text_column, category_column]}
                        }
                    }
                    
                    records.append(record)
                    row_count += 1
                
                except Exception as e:
                    logger.error(f"Row {row_idx}: {str(e)}")
                    skip_count += 1
                    continue
            
            has_ground_truth = category_column is not None and skip_count < row_count
            message = f"Parsed {row_count} records ({skip_count} skipped)"
            
            logger.info(message)
            return records, has_ground_truth, message
        
        except Exception as e:
            logger.error(f"CSV parsing error: {str(e)}")
            return [], False, f"CSV parsing failed: {str(e)}"

    @staticmethod
    def validate_csv_data(records: List[Dict[str, Any]]) -> Tuple[bool, List[str]]:
        """
        Validate parsed records for quality issues.
        
        Returns:
            - is_valid: Overall validity
            - warnings: List of warning messages
        """
        warnings = []
        
        if not records:
            warnings.append("No valid records found")
            return False, warnings
        
        if len(records) < 1:
            warnings.append("Dataset has less than 1 record")
            return False, warnings
        
        # Check for duplicate texts
        texts = [r.get("text", "").lower() for r in records]
        duplicates = len(texts) - len(set(texts))
        if duplicates > 0:
            warnings.append(f"Found {duplicates} duplicate text entries")
        
        # Check text lengths
        short_texts = sum(1 for r in records if len(r.get("text", "")) < 10)
        if short_texts > len(records) * 0.1:  # > 10% short
            warnings.append(f"Found {short_texts} records with very short text (<10 chars)")
        
        # Check for unbalanced categories (if ground truth available)
        categories = [r.get("category") for r in records if r.get("category")]
        if categories and len(set(categories)) < 2:
            warnings.append("Only 1 category found - dataset may not be diverse")
        
        is_valid = len(warnings) == 0 or len(warnings) <= 1  # Allow up to 1 warning
        return is_valid, warnings


def convert_to_json_records(json_str: str) -> Tuple[List[Dict[str, Any]], str]:
    """
    Parse JSON array string to records.
    
    Expected format:
    [
        {"text": "...", "category": "..."},
        ...
    ]
    """
    try:
        data = __import__("json").loads(json_str)
        
        if not isinstance(data, list):
            return [], "JSON must be an array"
        
        records = []
        for item in data:
            if isinstance(item, dict) and "text" in item:
                record = {
                    "id": f"rec-{str(uuid4())[:8]}",
                    "text": item.get("text", "").strip(),
                    "category": item.get("category"),
                    "metadata": {k: v for k, v in item.items() if k not in ["text", "category"]}
                }
                records.append(record)
        
        if not records:
            return [], "No valid records found in JSON"
        
        return records, f"Parsed {len(records)} records from JSON"
    except Exception as e:
        logger.error(f"JSON parsing error: {str(e)}")
        return [], f"JSON parsing failed: {str(e)}"
