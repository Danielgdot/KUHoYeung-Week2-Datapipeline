"""
Data Pipeline - Main Entry Point

This module orchestrates the complete data cleaning and validation pipeline:
1. Load raw data from input file
2. Clean the data using cleaner module
3. Validate the cleaned data
4. Generate quality report
5. Write cleaned output and report to files

Usage:
    python pipeline.py [--input INPUT_FILE] [--output OUTPUT_FILE] [--report REPORT_FILE]
    
Example:
    python pipeline.py --input sample_data.json --output cleaned_output.json --report quality_report.txt
"""

import json
import argparse
import sys
from datetime import datetime
from typing import List, Dict, Any

from cleaner import clean_records, clean_record
from validator import validate_records, generate_quality_report, ValidationResult, QualityMetrics


def load_json(file_path: str) -> List[Dict]:
    """Load JSON data from a file."""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_json(data: Any, file_path: str) -> None:
    """Save data to a JSON file."""
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def run_pipeline(input_file: str = None,
                 output_file: str = None,
                 report_file: str = None,
                 config: Dict = None) -> Dict:
    """
    Run the complete data cleaning and validation pipeline.
    
    Args:
        input_file: Path to input JSON file
        output_file: Path to output JSON file  
        report_file: Path to report text file
        config: Optional configuration dictionary
        
    Returns:
        Dictionary containing pipeline results and metrics
    """
    if config is None:
        config = {}
    
    # Default paths
    if input_file is None:
        input_file = config.get('input_file', 'sample_data.json')
    if output_file is None:
        output_file = config.get('output_file', 'cleaned_output.json')
    if report_file is None:
        report_file = config.get('report_file', 'quality_report.txt')
    
    # Configuration defaults
    required_fields = config.get('required_fields', ['title', 'content', 'url'])
    content_min_length = config.get('content_min_length', 50)
    date_field = config.get('date_field', 'publish_date')
    
    print("=" * 60)
    print("DATA PIPELINE - Processing Started")
    print("=" * 60)
    print()
    
    # Step 1: Load raw data
    print(f"[1/4] Loading data from: {input_file}")
    try:
        raw_records = load_json(input_file)
        print(f"      Loaded {len(raw_records)} records")
    except FileNotFoundError:
        print(f"ERROR: Input file not found: {input_file}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON in input file: {e}")
        sys.exit(1)
    print()
    
    # Step 2: Clean data
    print(f"[2/4] Cleaning data...")
    cleaned_records = clean_records(
        raw_records,
        required_fields=required_fields,
        date_field=date_field
    )
    print(f"      Cleaned {len(cleaned_records)} records")
    print()
    
    # Step 3: Validate data
    print(f"[3/4] Validating data...")
    validation_results, metrics = validate_records(
        cleaned_records,
        required_fields=required_fields,
        content_min_length=content_min_length
    )
    print(f"      Valid:   {metrics.valid_records}")
    print(f"      Invalid: {metrics.invalid_records}")
    print(f"      Validity Rate: {metrics.validity_rate:.1f}%")
    print()
    
    # Step 4: Generate outputs
    print(f"[4/4] Generating outputs...")
    
    # Add validation status to each cleaned record
    output_records = []
    for record, result in zip(cleaned_records, validation_results):
        output_record = record.copy()
        output_record['is_valid'] = result.is_valid
        if not result.is_valid:
            output_record['validation_errors'] = result.errors
        output_records.append(output_record)
    
    # Save cleaned output (just the cleaned records array)
    save_json(output_records, output_file)
    print(f"      Saved cleaned data to: {output_file}")
    
    # Generate and save quality report
    report = generate_quality_report(metrics, validation_results)
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    print(f"      Saved quality report to: {report_file}")
    print()
    
    # Print summary
    print("=" * 60)
    print("PIPELINE COMPLETED SUCCESSFULLY")
    print("=" * 60)
    print()
    print("Summary:")
    print(f"  - Total records processed: {metrics.total_records}")
    print(f"  - Valid records:           {metrics.valid_records}")
    print(f"  - Invalid records:         {metrics.invalid_records}")
    print(f"  - Validity rate:           {metrics.validity_rate:.1f}%")
    print()
    print("Output files:")
    print(f"  - Cleaned data: {output_file}")
    print(f"  - Quality report: {report_file}")
    print()
    
    return {
        'metrics': metrics,
        'validation_results': validation_results,
        'cleaned_records': cleaned_records,
        'output_records': output_records
    }


def main():
    """Main entry point for command line usage."""
    parser = argparse.ArgumentParser(
        description='Data Cleaning and Validation Pipeline',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python pipeline.py
  python pipeline.py --input data.json --output cleaned.json --report report.txt
  python pipeline.py --input raw.json --content-min-length 100
        """
    )
    
    parser.add_argument(
        '--input', '-i',
        default='sample_data.json',
        help='Input JSON file (default: sample_data.json)'
    )
    parser.add_argument(
        '--output', '-o',
        default='cleaned_output.json',
        help='Output JSON file (default: cleaned_output.json)'
    )
    parser.add_argument(
        '--report', '-r',
        default='quality_report.txt',
        help='Quality report output file (default: quality_report.txt)'
    )
    parser.add_argument(
        '--content-min-length',
        type=int,
        default=50,
        help='Minimum content length requirement (default: 50)'
    )
    
    args = parser.parse_args()
    
    config = {
        'content_min_length': args.content_min_length
    }
    
    run_pipeline(
        input_file=args.input,
        output_file=args.output,
        report_file=args.report,
        config=config
    )


if __name__ == "__main__":
    main()
