# Data Cleaning and Validation Pipeline

A robust Python pipeline for cleaning raw scraped data and validating data quality.

## Overview

This pipeline processes raw data through three stages:
1. **Cleaning** - Normalizes text, removes HTML artifacts, standardizes dates
2. **Validation** - Checks required fields, URL formats, content length
3. **Reporting** - Generates quality metrics and validation reports

## Files

| File | Description |
|------|-------------|
| `cleaner.py` | Data cleaning functions (whitespace, HTML, encoding, dates) |
| `validator.py` | Validation rules and quality metrics |
| `pipeline.py` | Main orchestration script |
| `sample_data.json` | Sample input data with various issues (35 test records) |
| `cleaned_output.json` | Cleaned and validated output |
| `quality_report.txt` | Generated quality report |

## Installation

```bash
pip install -r requirements.txt  # No external dependencies required
```

## Usage

### Basic Usage
```bash
python pipeline.py
```

### Custom Options
```bash
python pipeline.py \
    --input raw_data.json \
    --output cleaned.json \
    --report quality_report.txt \
    --content-min-length 100
```

### Programmatic Usage
```python
from pipeline import run_pipeline

results = run_pipeline(
    input_file='data.json',
    output_file='cleaned.json',
    report_file='report.txt'
)
```

## Cleaning Functions (`cleaner.py`)

| Function | Description |
|----------|-------------|
| `remove_extra_whitespace()` | Normalizes spaces, tabs, newlines |
| `remove_html_artifacts()` | Strips HTML tags, decodes entities |
| `normalize_text_encoding()` | Handles Unicode, smart quotes, special chars |
| `standardize_date()` | Converts 20+ date formats to ISO (YYYY-MM-DD) |
| `handle_special_characters()` | Removes XSS vectors, script tags |

### Supported Date Formats

The `standardize_date()` function supports over 20 date formats including:
- ISO: `YYYY-MM-DD`, `YYYY-MM-DDTHH:MM:SS`
- US: `MM/DD/YYYY`, `MM-DD-YYYY`
- EU: `DD/MM/YYYY`, `DD.MM.YYYY`, `DD-Mon-YYYY`
- Names: `March 25, 2024`, `25 March 2024`, `Mar 25, 2024`
- Ordinals: `25th March 2024`, `1st January 2024`
- Keywords: `today`, `yesterday`

## Validation Rules (`validator.py`)

| Rule | Description |
|------|-------------|
| Required Fields | title, content, url (default, configurable) |
| URL Format | Validates HTTP/HTTPS, IPv4/IPv6, ports |
| Content Length | Minimum 50 characters (configurable) |
| Date Format | ISO 8601 (YYYY-MM-DD) |
| Title Length | 5-500 characters |
| Duplicate URLs | Detects duplicate URLs across records |

### URL Validation Features

- Protocol validation (http/https)
- Domain structure validation
- IPv4 address support (with port validation)
- IPv6 address support
- Custom port validation (1-65535)
- Query parameters and fragments
- **Duplicate URL detection**

## Quality Report

The generated report includes:
- **Summary**: Total, valid, invalid counts
- **Field Completeness**: Percentage per field with visual bars
- **Validation Failures**: Count by failure type
- **Invalid Records Detail**: Specific errors per record

Example report:
```
============================================================
DATA QUALITY REPORT
============================================================

SUMMARY
----------------------------------------
Total Records Processed: 35
Valid Records:           26
Invalid Records:         9
Validity Rate:           74.3%

FIELD COMPLETENESS
----------------------------------------
content              [████████████████████] 100.0% (35)
title                [████████████████████] 100.0% (35)
url                  [████████████████████] 100.0% (35)
...

COMMON VALIDATION FAILURES
----------------------------------------
invalid_url                       5 ( 14.3%)
duplicate_url                     2 (  5.7%)
content_too_short                 2 (  5.7%)
...
```

## Output Format

The `cleaned_output.json` is a flat array of cleaned records. Each record includes:
- Original fields (cleaned)
- `is_valid` (boolean): Indicates if the record passes all validation
- `validation_errors` (array): List of errors for invalid records only

Example:
```json
[
  {
    "id": 1,
    "title": "Cleaned Title",
    "content": "Cleaned content...",
    "url": "https://example.com/article",
    "is_valid": true
  },
  {
    "id": 2,
    "title": "",
    "is_valid": false,
    "validation_errors": ["Required field 'title' is empty"]
  }
]
```

## Configuration

Modify these parameters in `pipeline.py` or via command line:

```python
config = {
    'required_fields': ['title', 'content', 'url'],
    'content_min_length': 50,
    'date_field': 'publish_date'
}
```

## Test Data

The `sample_data.json` includes 35 test records with various intentional issues:

| Issue Type | Records |
|------------|---------|
| Extra whitespace | 1, 15 |
| HTML tags | 1, 29, 30 |
| HTML entities | 10, 11 |
| Invalid URLs | 4, 18, 22, 23, 34 |
| Short content | 3, 12 |
| Missing fields | 3, 5, 7, 9 |
| Duplicate URLs | 25, 26 |
| Date formats | 2, 19, 20, 21 |
| Unicode/special chars | 14, 28 |
| XSS attempts | 10, 30 |

## License

MIT License
