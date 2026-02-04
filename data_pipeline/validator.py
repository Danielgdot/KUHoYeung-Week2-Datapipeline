"""
Data Validation Module

This module provides comprehensive data validation functions for ensuring
data quality and integrity.

Functions:
- validate_url: Validates URL format
- validate_required_fields: Checks for required fields
- validate_content_length: Checks content meets minimum length
- validate_record: Validates a complete record
- validate_records: Validates multiple records and generates report
- generate_quality_report: Creates a quality metrics report
"""

import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from collections import defaultdict


@dataclass
class ValidationResult:
    """Result of validating a single record."""
    is_valid: bool
    record_id: Any = None
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    def add_error(self, error: str) -> None:
        """Add an error to the validation result."""
        self.errors.append(error)
        self.is_valid = False
    
    def add_warning(self, warning: str) -> None:
        """Add a warning to the validation result."""
        self.warnings.append(warning)


@dataclass
class QualityMetrics:
    """Metrics for data quality reporting."""
    total_records: int = 0
    valid_records: int = 0
    invalid_records: int = 0
    field_completeness: Dict[str, float] = field(default_factory=dict)
    validation_failures: Dict[str, int] = field(default_factory=dict)
    records_by_field: Dict[str, int] = field(default_factory=dict)
    
    @property
    def validity_rate(self) -> float:
        """Calculate percentage of valid records."""
        if self.total_records == 0:
            return 0.0
        return (self.valid_records / self.total_records) * 100
    
    @property
    def completeness_rate(self) -> float:
        """Calculate overall completeness rate."""
        if not self.field_completeness:
            return 0.0
        return sum(self.field_completeness.values()) / len(self.field_completeness)


def validate_url(url: str, check_duplicates: bool = False,
                 seen_urls: set = None) -> Tuple[bool, Optional[str]]:
    """
    Validate URL format.

    Supports:
    - Standard URLs with http/https protocol
    - URLs with IP addresses (IPv4 and IPv6)
    - Localhost URLs
    - URLs with custom ports
    - URLs with paths, query strings, and fragments

    Args:
        url: URL string to validate
        check_duplicates: Whether to check for duplicate URLs
        seen_urls: Set of previously seen URLs for duplicate detection

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not url:
        return False, "URL is empty"

    if not isinstance(url, str):
        return False, f"URL must be a string, got {type(url).__name__}"

    # Check for common issues first
    if ' ' in url:
        return False, "URL contains spaces"

    # Normalize URL by stripping whitespace
    url = url.strip()

    # Check protocol - require http:// or https://
    if not (url.startswith('http://') or url.startswith('https://')):
        # Allow for localhost and file URLs as special cases
        if url.startswith('localhost') or url.startswith('file://'):
            pass  # Accept these formats
        else:
            return False, "URL must start with http:// or https://"

    # Parse URL components using a more robust approach
    # Extract the host portion
    url_pattern = re.compile(
        r'^https?://'  # Protocol
        r'([a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?'  # Subdomain
        r'(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)*'  # Additional domains
        r'|'  # OR
        r'(\d{1,3}\.){3}\d{1,3}'  # IPv4
        r'|'  # OR
        r'\[?[a-fA-F0-9:]+\]?'  # IPv6
        r')'
        r'(:\d+)?'  # Optional port
        r'(/[^ \s]*)?$'  # Optional path
    )

    if not re.match(url_pattern, url):
        # Additional check for valid structure
        simple_pattern = re.compile(
            r'^https?://'
            r'[a-zA-Z0-9]([a-zA-Z0-9\-]*[a-zA-Z0-9])?'
            r'(\.[a-zA-Z0-9]([a-zA-Z0-9\-]*[a-zA-Z0-9])?)+'
            r'(:\d+)?'
            r'(/.*)?$'
        )

        if not re.match(simple_pattern, url):
            return False, f"Invalid URL format: {url[:50]}{'...' if len(url) > 50 else ''}"

    # Validate IPv4 address format (if present)
    ipv4_pattern = re.compile(r'^(\d{1,3}\.){3}\d{1,3}$')
    ipv4_match = ipv4_pattern.search(url)
    if ipv4_match:
        ipv4 = ipv4_match.group(0)
        octets = ipv4.split('.')
        if any(int(octet) > 255 for octet in octets):
            return False, f"Invalid IPv4 address in URL: {ipv4}"

    # Validate port number (if present)
    port_pattern = re.compile(r':(\d+)(/|$)')
    port_match = port_pattern.search(url)
    if port_match:
        port = int(port_match.group(1))
        if port < 1 or port > 65535:
            return False, f"Invalid port number in URL: {port}"

    # Check for duplicate URLs
    if check_duplicates and seen_urls is not None:
        if url in seen_urls:
            return False, f"Duplicate URL: already seen in another record"
        seen_urls.add(url)

    return True, None


def validate_required_fields(record: Dict, required_fields: List[str]) -> List[str]:
    """
    Check that all required fields are present and not empty.
    
    Args:
        record: Record dictionary to validate
        required_fields: List of field names that are required
        
    Returns:
        List of error messages for missing/invalid fields
    """
    errors = []
    
    for field_name in required_fields:
        value = record.get(field_name)
        
        if value is None:
            errors.append(f"Required field '{field_name}' is missing")
        elif isinstance(value, str) and not value.strip():
            errors.append(f"Required field '{field_name}' is empty")
        elif isinstance(value, list) and len(value) == 0:
            errors.append(f"Required field '{field_name}' has empty list")
        elif isinstance(value, dict) and len(value) == 0:
            errors.append(f"Required field '{field_name}' has empty dict")
    
    return errors


def validate_content_length(record: Dict, 
                            content_field: str = 'content',
                            min_length: int = 50) -> List[str]:
    """
    Check that content meets minimum length requirement.
    
    Args:
        record: Record dictionary to validate
        content_field: Name of the content field
        min_length: Minimum number of characters required
        
    Returns:
        List of error messages
    """
    errors = []
    
    content = record.get(content_field)
    
    if content is None:
        errors.append(f"Content field '{content_field}' is missing")
    elif not isinstance(content, str):
        errors.append(f"Content field '{content_field}' is not a string")
    elif len(content.strip()) < min_length:
        errors.append(
            f"Content length ({len(content.strip())} chars) is below "
            f"minimum ({min_length} chars)"
        )
    
    return errors


def validate_title_length(record: Dict, 
                          title_field: str = 'title',
                          min_length: int = 5,
                          max_length: int = 500) -> List[str]:
    """
    Check that title meets length requirements.
    
    Args:
        record: Record dictionary to validate
        title_field: Name of the title field
        min_length: Minimum number of characters required
        max_length: Maximum number of characters allowed
        
    Returns:
        List of error/warning messages
    """
    messages = []
    
    title = record.get(title_field)
    
    if title is None:
        messages.append(f"Title field '{title_field}' is missing")
    elif not isinstance(title, str):
        messages.append(f"Title field '{title_field}' is not a string")
    elif len(title.strip()) == 0:
        messages.append(f"Title field '{title_field}' is empty")
    elif len(title.strip()) < min_length:
        messages.append(
            f"Title length ({len(title.strip())} chars) is below "
            f"minimum ({min_length} chars)"
        )
    elif len(title.strip()) > max_length:
        messages.append(
            f"Title length ({len(title.strip())} chars) exceeds "
            f"maximum ({max_length} chars)"
        )
    
    return messages


def validate_date_format(record: Dict, 
                         date_field: str = 'publish_date') -> List[str]:
    """
    Check that date field is in valid ISO format.
    
    Args:
        record: Record dictionary to validate
        date_field: Name of the date field
        
    Returns:
        List of error messages
    """
    errors = []
    
    date_value = record.get(date_field)
    
    if date_value is None:
        errors.append(f"Date field '{date_field}' is missing")
    elif isinstance(date_value, str):
        if not date_value.strip():
            errors.append(f"Date field '{date_field}' is empty string")
        else:
            # Check ISO format YYYY-MM-DD
            iso_pattern = re.compile(r'^\d{4}-\d{2}-\d{2}$')
            if not iso_pattern.match(date_value):
                errors.append(
                    f"Date field '{date_field}' is not in ISO format "
                    f"(expected YYYY-MM-DD, got '{date_value}')"
                )
    
    return errors


def validate_record(record: Dict,
                    required_fields: List[str] = None,
                    content_field: str = 'content',
                    content_min_length: int = 50,
                    title_min_length: int = 5,
                    title_max_length: int = 500,
                    check_duplicates: bool = True,
                    seen_urls: set = None) -> ValidationResult:
    """
    Validate a complete record against all rules.

    Args:
        record: Record dictionary to validate
        required_fields: List of required field names
        content_field: Name of the content field
        content_min_length: Minimum content length
        title_min_length: Minimum title length
        title_max_length: Maximum title length
        check_duplicates: Whether to check for duplicate URLs
        seen_urls: Set of previously seen URLs for duplicate detection

    Returns:
        ValidationResult with validation status and any errors
    """
    if required_fields is None:
        required_fields = ['title', 'content', 'url']

    result = ValidationResult(is_valid=True)
    result.record_id = record.get('id', 'unknown')

    # Check required fields
    for field_name in required_fields:
        value = record.get(field_name)
        if value is None:
            result.add_error(f"Required field '{field_name}' is missing")
        elif isinstance(value, str) and not value.strip():
            result.add_error(f"Required field '{field_name}' is empty")

    # Validate URL
    url = record.get('url')
    if url is not None:
        is_valid, error = validate_url(
            url,
            check_duplicates=check_duplicates,
            seen_urls=seen_urls
        )
        if not is_valid:
            result.add_error(error)

    # Validate content length
    content = record.get(content_field)
    if content is not None:
        if isinstance(content, str):
            if len(content.strip()) < content_min_length:
                result.add_error(
                    f"Content length ({len(content.strip())} chars) is below "
                    f"minimum ({content_min_length} chars)"
                )
        elif content is not None:
            result.add_error(
                f"Content field '{content_field}' must be a string"
            )

    # Validate title length
    title = record.get('title')
    if title is not None and isinstance(title, str):
        title_len = len(title.strip())
        if title_len > 0:
            if title_len < title_min_length:
                result.add_error(
                    f"Title length ({title_len} chars) is below "
                    f"minimum ({title_min_length} chars)"
                )
            elif title_len > title_max_length:
                result.add_error(
                    f"Title length ({title_len} chars) exceeds "
                    f"maximum ({title_max_length} chars)"
                )

    # Validate date format
    date = record.get('publish_date')
    if date is not None and isinstance(date, str):
        if date.strip():
            iso_pattern = re.compile(r'^\d{4}-\d{2}-\d{2}$')
            if not iso_pattern.match(date):
                result.add_error(
                    f"Date '{date}' is not in ISO format (expected YYYY-MM-DD)"
                )

    return result


def validate_records(records: List[Dict],
                     required_fields: List[str] = None,
                     content_field: str = 'content',
                     content_min_length: int = 50,
                     check_duplicates: bool = True) -> Tuple[List[ValidationResult], QualityMetrics]:
    """
    Validate multiple records and collect quality metrics.

    Args:
        records: List of record dictionaries to validate
        required_fields: List of required field names
        content_field: Name of the content field
        content_min_length: Minimum content length
        check_duplicates: Whether to check for duplicate URLs

    Returns:
        Tuple of (list of ValidationResults, QualityMetrics)
    """
    if required_fields is None:
        required_fields = ['title', 'content', 'url']

    results = []
    metrics = QualityMetrics()
    metrics.total_records = len(records)

    # Track all fields present across records
    all_fields = set()
    for record in records:
        all_fields.update(record.keys())

    # Initialize field tracking
    for field_name in required_fields:
        metrics.records_by_field[field_name] = 0

    # Track seen URLs for duplicate detection
    seen_urls = set() if check_duplicates else None

    # Process each record
    for idx, record in enumerate(records):
        result = validate_record(
            record,
            required_fields,
            content_field,
            content_min_length,
            check_duplicates=check_duplicates,
            seen_urls=seen_urls
        )
        results.append(result)

        if result.is_valid:
            metrics.valid_records += 1
        else:
            metrics.invalid_records += 1

        # Count validation failures by type
        for error in result.errors:
            # Extract error type
            if "required field" in error.lower():
                error_type = "missing_required_field"
            elif "url" in error.lower():
                if "duplicate" in error.lower():
                    error_type = "duplicate_url"
                else:
                    error_type = "invalid_url"
            elif "content length" in error.lower():
                error_type = "content_too_short"
            elif "title length" in error.lower():
                error_type = "title_length_issue"
            elif "date" in error.lower():
                error_type = "invalid_date"
            else:
                error_type = "other"

            metrics.validation_failures[error_type] = (
                metrics.validation_failures.get(error_type, 0) + 1
            )

    # Calculate field completeness
    for field_name in all_fields:
        count = sum(1 for r in records if r.get(field_name) is not None)
        if count > 0:
            completeness = (count / len(records)) * 100
            metrics.field_completeness[field_name] = completeness
            metrics.records_by_field[field_name] = count

    return results, metrics


def generate_quality_report(metrics: QualityMetrics,
                            results: List[ValidationResult] = None,
                            output_path: str = None) -> str:
    """
    Generate a formatted quality report.
    
    Args:
        metrics: QualityMetrics object with all metrics
        results: Optional list of ValidationResults for detailed output
        output_path: Optional path to write report to file
        
    Returns:
        Formatted report as string
    """
    lines = []
    lines.append("=" * 60)
    lines.append("DATA QUALITY REPORT")
    lines.append("=" * 60)
    lines.append("")
    
    # Summary section
    lines.append("SUMMARY")
    lines.append("-" * 40)
    lines.append(f"Total Records Processed: {metrics.total_records}")
    lines.append(f"Valid Records:           {metrics.valid_records}")
    lines.append(f"Invalid Records:         {metrics.invalid_records}")
    lines.append(f"Validity Rate:           {metrics.validity_rate:.1f}%")
    lines.append("")
    
    # Field completeness
    lines.append("FIELD COMPLETENESS")
    lines.append("-" * 40)
    
    sorted_fields = sorted(
        metrics.field_completeness.items(),
        key=lambda x: x[1],
        reverse=True
    )
    
    for field_name, completeness in sorted_fields:
        count = metrics.records_by_field.get(field_name, 0)
        bar_length = int(completeness / 5)
        bar = "█" * bar_length + "░" * (20 - bar_length)
        lines.append(f"{field_name:20} [{bar}] {completeness:5.1f}% ({count})")
    
    lines.append("")
    
    # Validation failures
    lines.append("COMMON VALIDATION FAILURES")
    lines.append("-" * 40)
    
    if metrics.validation_failures:
        sorted_failures = sorted(
            metrics.validation_failures.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        for failure_type, count in sorted_failures:
            percentage = (count / metrics.total_records) * 100
            lines.append(f"{failure_type:30} {count:4} ({percentage:5.1f}%)")
    else:
        lines.append("No validation failures recorded.")
    
    lines.append("")
    
    # Invalid records details
    if results:
        invalid_results = [r for r in results if not r.is_valid]
        
        if invalid_results:
            lines.append("INVALID RECORDS DETAIL")
            lines.append("-" * 40)
            lines.append(f"Total Invalid: {len(invalid_results)}")
            lines.append("")
            
            for result in invalid_results[:20]:  # Limit to first 20
                lines.append(f"Record ID: {result.record_id}")
                for error in result.errors:
                    lines.append(f"  - {error}")
                lines.append("")
            
            if len(invalid_results) > 20:
                lines.append(f"... and {len(invalid_results) - 20} more invalid records")
                lines.append("")
    
    lines.append("=" * 60)
    lines.append("END OF REPORT")
    lines.append("=" * 60)
    
    report = "\n".join(lines)
    
    # Write to file if path provided
    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report)
    
    return report


if __name__ == "__main__":
    # Demo of validation functions
    test_records = [
        {
            "id": 1,
            "title": "Valid Article",
            "content": "This is a valid article with sufficient content length for validation.",
            "url": "https://example.com/article/1",
            "publish_date": "2024-03-15"
        },
        {
            "id": 2,
            "title": "",
            "content": "Short",
            "url": "invalid-url",
        },
        {
            "id": 3,
            "title": "Missing Content",
            "url": "https://example.com/article/3"
        }
    ]
    
    print("Data Validation Module - Demo")
    print("=" * 50)
    print()
    
    results, metrics = validate_records(test_records)
    
    for result in results:
        print(f"Record {result.record_id}: {'VALID' if result.is_valid else 'INVALID'}")
        for error in result.errors:
            print(f"  Error: {error}")
        print()
    
    print("Quality Report:")
    print("-" * 30)
    print(generate_quality_report(metrics))
