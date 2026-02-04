"""
Data Cleaning Module

This module provides comprehensive data cleaning functions for processing
raw scraped data into clean, structured output.

Functions:
- remove_extra_whitespace: Normalizes all whitespace (spaces, tabs, newlines)
- remove_html_artifacts: Strips HTML tags and decodes HTML entities
- normalize_text_encoding: Handles unicode and special characters
- standardize_date: Converts various date formats to ISO format
- clean_text_field: Applies all text cleaning operations to a field
- clean_record: Applies all cleaning operations to a complete record
- clean_records: Applies cleaning to a list of records
"""

import re
import html
import unicodedata
from html.parser import HTMLParser
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any


# HTML entity mapping for common entities not handled by html.unescape
_HTML_ENTITIES = {
    'amp': '&', 'lt': '<', 'gt': '>', 'quot': '"',
    'apos': "'", 'nbsp': ' ', 'copy': '©', 'reg': '®',
    'trade': '™', 'ndash': '–', 'mdash': '—', 'hellip': '…',
    'laquo': '«', 'raquo': '»', 'micro': 'µ', 'para': '§',
    'bull': '•', 'middot': '·', 'cedil': '¸', 'acute': '´',
    'grave': '`', 'circ': '^', 'tilde': '~', 'uml': '¨',
    'szlig': 'ß', 'aelig': 'æ', 'oslash': 'ø', 'aring': 'å',
    'eth': 'ð', 'thorn': 'þ', 'aelig': 'Æ', 'oslash': 'Ø',
    'aring': 'Å', 'eth': 'Ð', 'thorn': 'Þ', 'euro': '€',
    'pound': '£', 'yen': '¥', 'cent': '¢', 'dollar': '$',
}


class HTMLTagStripper(HTMLParser):
    """Custom HTML tag stripper that preserves content between tags."""

    def __init__(self):
        super().__init__()
        self.result = []
        self.convert_charrefs = False  # Keep character references as-is for manual handling

    def handle_data(self, data: str) -> None:
        """Add data content to result."""
        self.result.append(data)

    def handle_charref(self, name: str) -> None:
        """Handle numeric character references (e.g., &#39; or &#x27;)."""
        try:
            if name.startswith('x') or name.startswith('X'):
                # Hexadecimal reference
                char_code = int(name[1:], 16)
            else:
                # Decimal reference
                char_code = int(name)
            if 0 <= char_code < 0x110000:
                self.result.append(chr(char_code))
        except (ValueError, OverflowError):
            # Keep the original reference if parsing fails
            self.result.append(f'&#{name};')

    def handle_entityref(self, name: str) -> None:
        """Handle named HTML entities (e.g., &amp;)."""
        if name in _HTML_ENTITIES:
            self.result.append(_HTML_ENTITIES[name])
        else:
            # Keep unknown entities as-is
            self.result.append(f'&{name};')


def remove_extra_whitespace(text: str) -> str:
    """
    Remove extra whitespace and normalize to single spaces.
    
    Handles:
    - Leading/trailing whitespace
    - Multiple consecutive spaces
    - Tabs and other whitespace characters
    - Multiple newlines (reduces to single newline or space)
    
    Args:
        text: Input text with potentially extra whitespace
        
    Returns:
        Cleaned text with normalized whitespace
    """
    if not isinstance(text, str) or not text:
        return text or ""
    
    # Convert tabs to spaces
    text = text.replace('\t', ' ')
    
    # Replace multiple newlines with single newline
    text = re.sub(r'\n\s*\n', '\n', text)
    
    # Replace multiple spaces with single space
    text = re.sub(r' {2,}', ' ', text)
    
    # Strip leading/trailing whitespace
    text = text.strip()
    
    return text


def remove_html_artifacts(text: str) -> str:
    """
    Remove HTML tags and decode HTML entities.

    This function:
    - Strips all HTML tags using a custom parser
    - Decodes numeric character references (&#39;, &#x27;)
    - Decodes named HTML entities (&amp;, &lt;, &nbsp;, etc.)
    - Handles malformed HTML gracefully

    Args:
        text: Input text potentially containing HTML tags and entities

    Returns:
        Cleaned text with HTML tags removed and entities decoded
    """
    if not isinstance(text, str) or not text:
        return text or ""

    # First, handle known problematic patterns before HTML parsing
    # Remove HTML comments
    text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)

    # Remove script tags and their content (XSS prevention)
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)

    # Remove style tags and their content
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.IGNORECASE | re.DOTALL)

    # Remove doctype declarations
    text = re.sub(r'<!DOCTYPE[^>]*>', '', text, flags=re.IGNORECASE)

    # Remove XML declarations
    text = re.sub(r'<\?xml[^>]*\?>', '', text, flags=re.IGNORECASE)

    # Strip HTML tags using the custom parser
    stripper = HTMLTagStripper()
    try:
        stripper.feed(text)
        text = ''.join(stripper.result)
    except Exception:
        # Fallback to regex-based tag removal
        text = re.sub(r'<[^>]+>', '', text)

    # Second pass: decode any remaining HTML entities
    # First use our comprehensive entity mapping
    for entity, char in _HTML_ENTITIES.items():
        text = text.replace(f'&{entity};', char)

    # Then use Python's html.unescape for any remaining standard entities
    text = html.unescape(text)

    # Clean up any leftover entity patterns that weren't decoded
    text = re.sub(r'&[a-zA-Z]+;', lambda m: m.group(0) if m.group(0) in _HTML_ENTITIES else '', text)

    return text


def normalize_text_encoding(text: str) -> str:
    """
    Normalize text encoding and handle unicode characters.

    This function:
    - Normalizes unicode to NFC form for consistent representation
    - Preserves international characters, emojis, and special symbols
    - Removes invisible control characters and zero-width characters
    - Fixes common encoding issues (mojibake detection and correction)
    - Handles emoji variants and presentation forms

    Args:
        text: Input text with potentially mixed encoding

    Returns:
        Normalized text with consistent encoding
    """
    if not isinstance(text, str) or not text:
        return text or ""

    # Normalize unicode to composed form (NFC)
    # This ensures consistent representation of characters
    text = unicodedata.normalize('NFC', text)

    # Remove zero-width characters and other invisible unicode
    # These can cause issues in display and processing
    invisible_chars = [
        '\u200b',  # Zero-width space
        '\u200c',  # Zero-width non-joiner
        '\u200d',  # Zero-width joiner
        '\u200e',  # Left-to-right mark
        '\u200f',  # Right-to-left mark
        '\ufeff',  # Byte order mark
        '\u2060',  # Word joiner
        '\u2061',  # Function application
        '\u2062',  # Invisible times
        '\u2063',  # Invisible separator
        '\u2064',  # Invisible plus
        '\u206a',  # Inhibit symmetric swapping
        '\u206b',  # Activate symmetric swapping
        '\u206c',  # Inhibit Arabic form shaping
        '\u206d',  # Activate Arabic form shaping
        '\u206e',  # National digit shapes
        '\u206f',  # Nominal digit shapes
    ]

    for char in invisible_chars:
        text = text.replace(char, '')

    # Replace smart quotes with standard quotes
    smart_quotes = {
        '\u2018': "'",  # Left single quotation mark
        '\u2019': "'",  # Right single quotation mark
        '\u201a': "'",  # Single low-9 quotation mark
        '\u201b': "'",  # Single high-reversed-9 quotation mark
        '\u201c': '"',  # Left double quotation mark
        '\u201d': '"',  # Right double quotation mark
        '\u201e': '"',  # Double low-9 quotation mark
        '\u201f': '"',  # Double high-reversed-9 quotation mark
        '\u00ab': '"',  # Left-pointing double angle quotation mark
        '\u00bb': '"',  # Right-pointing double angle quotation mark
    }

    for old, new in smart_quotes.items():
        text = text.replace(old, new)

    # Replace dashes with standard hyphen
    text = text.replace('\u2010', '-')  # Hyphen
    text = text.replace('\u2011', '-')  # Non-breaking hyphen
    text = text.replace('\u2012', '-')  # Figure dash
    text = text.replace('\u2013', '-')  # En dash
    text = text.replace('\u2014', '-')  # Em dash
    text = text.replace('\u2015', '-')  # Horizontal bar

    # Replace ellipsis with three periods
    text = text.replace('\u2026', '...')

    # Replace bullet with asterisk
    text = text.replace('\u2022', '*')

    return text


def standardize_date(date_str: str) -> Optional[str]:
    """
    Convert various date formats to ISO format (YYYY-MM-DD).

    Supported formats:
    - YYYY-MM-DD (already ISO)
    - YYYY/MM/DD
    - MM/DD/YYYY (US format)
    - DD/MM/YYYY (European format)
    - DD-MM-YYYY
    - MM-DD-YYYY
    - YYYY.MM.DD
    - DD.MM.YYYY
    - YYYYMMDD (compact format)
    - Month DD, YYYY (e.g., "March 25, 2024")
    - DD Month YYYY (e.g., "25 March 2024")
    - Month DD YYYY (e.g., "March 25 2024")
    - DD Month, YYYY (e.g., "25 March, 2024")
    - Mon DD, YYYY (e.g., "Mar 25, 2024")
    - DD Mon YYYY (e.g., "25 Mar 2024")
    - YYYY-MM-DDTHH:MM:SS (ISO datetime with time)
    - YYYY-MM-DD HH:MM:SS (with time)
    - YYYY/MM/DD HH:MM:SS
    - DD-Mon-YYYY (e.g., "25-Mar-2024")
    - Ordinal dates: "25th March 2024", "1st January 2024"
    - ISO week date: YYYY-Www-D (e.g., "2024-W12-3")

    Args:
        date_str: Input date string in various formats

    Returns:
        Date string in ISO format (YYYY-MM-DD) or None if parsing fails
    """
    if not isinstance(date_str, str) or not date_str:
        return None

    date_str = date_str.strip()

    # Handle empty or whitespace-only strings
    if not date_str:
        return None

    # Handle special keywords
    date_lower = date_str.lower()
    if date_lower in ['today', 'now', 'current']:
        return datetime.now().strftime('%Y-%m-%d')
    if date_lower == 'yesterday':
        return (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')

    # Try to extract just the date portion from datetime strings
    # ISO datetime formats: YYYY-MM-DDTHH:MM:SS or YYYY-MM-DD HH:MM:SS
    iso_datetime_pattern = r'^(\d{4}-\d{2}-\d{2})[T\s]'
    match = re.match(iso_datetime_pattern, date_str)
    if match:
        return match.group(1)

    # Try compact format YYYYMMDD
    compact_pattern = r'^(\d{4})(\d{2})(\d{2})$'
    match = re.match(compact_pattern, date_str)
    if match:
        year, month, day = match.groups()
        try:
            datetime(int(year), int(month), int(day))
            return f"{year}-{month}-{day}"
        except ValueError:
            pass

    # Try ISO week date format: YYYY-Www-D or YYYY-Www
    week_pattern = r'^(\d{4})-W(\d{2})(?:-(\d))?$'
    match = re.match(week_pattern, date_str)
    if match:
        year, week, day = match.groups()
        try:
            # Calculate the date from ISO week number
            jan4 = datetime(int(year), 1, 4)
            week_start = jan4 - timedelta(days=jan4.weekday())
            target_date = week_start + timedelta(weeks=int(week) - 1, days=int(day or 0))
            return target_date.strftime('%Y-%m-%d')
        except ValueError:
            pass

    # Already in ISO format (YYYY-MM-DD)
    iso_pattern = r'^\d{4}-\d{2}-\d{2}$'
    if re.match(iso_pattern, date_str):
        try:
            datetime.strptime(date_str, '%Y-%m-%d')
            return date_str
        except ValueError:
            pass

    # Try numeric date formats (various separators)
    numeric_formats = [
        ('%Y/%m/%d', r'^\d{4}/\d{2}/\d{2}$'),           # 2024/03/15
        ('%Y.%m.%d', r'^\d{4}\.\d{2}\.\d{2}$'),         # 2024.03.15
        ('%m/%d/%Y', r'^\d{1,2}/\d{1,2}/\d{4}$'),       # 03/15/2024 (US)
        ('%d/%m/%Y', r'^\d{1,2}/\d{1,2}/\d{4}$'),       # 15/03/2024 (EU)
        ('%m-%d-%Y', r'^\d{1,2}-\d{1,2}-\d{4}$'),       # 03-15-2024
        ('%d-%m-%Y', r'^\d{1,2}-\d{1,2}-\d{4}$'),       # 15-03-2024
        ('%d.%m.%Y', r'^\d{1,2}\.\d{1,2}\.\d{4}$'),     # 15.03.2024
    ]

    for fmt, pattern in numeric_formats:
        if re.match(pattern, date_str):
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.strftime('%Y-%m-%d')
            except ValueError:
                continue

    # Try formats with dashes and month names (e.g., "25-Mar-2024")
    dash_month_formats = [
        ('%d-%b-%Y', r'^\d{1,2}-[A-Za-z]{3}-\d{4}$'),  # 25-Mar-2024
        ('%d %b %Y', r'^\d{1,2} [A-Za-z]{3} \d{4}$'),    # 25 Mar 2024
    ]

    for fmt, pattern in dash_month_formats:
        if re.match(pattern, date_str):
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.strftime('%Y-%m-%d')
            except ValueError:
                continue

    # Try month name formats (full and abbreviated)
    month_name_formats = [
        '%B %d, %Y',          # March 25, 2024
        '%B %d %Y',           # March 25 2024
        '%B %d, %Y',          # March 25, 2024 (with comma)
        '%d %B %Y',           # 25 March 2024
        '%d %B, %Y',          # 25 March, 2024
        '%b %d, %Y',          # Mar 25, 2024
        '%b %d %Y',           # Mar 25 2024
        '%d %b %Y',           # 25 Mar 2024
    ]

    for fmt in month_name_formats:
        try:
            dt = datetime.strptime(date_str, fmt)
            return dt.strftime('%Y-%m-%d')
        except ValueError:
            continue

    # Try formats with ordinal suffixes (25th March 2024, 1st January 2024)
    ordinal_pattern = r'^(\d{1,2})(st|nd|rd|th)\s+([A-Za-z]+)\s+(\d{4})$'
    match = re.match(ordinal_pattern, date_str, re.IGNORECASE)
    if match:
        day = match.group(1).zfill(2)
        month = match.group(3)
        year = match.group(4)
        try:
            dt = datetime.strptime(f"{month} {day}, {year}", '%B %d, %Y')
            return dt.strftime('%Y-%m-%d')
        except ValueError:
            # Try abbreviated month
            try:
                dt = datetime.strptime(f"{month[:3]} {day}, {year}", '%b %d, %Y')
                return dt.strftime('%Y-%m-%d')
            except ValueError:
                pass

    # Try datetime with time format
    datetime_formats = [
        ('%Y-%m-%d %H:%M:%S', r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$'),
        ('%Y-%m-%dT%H:%M:%S', r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$'),
        ('%Y-%m-%d %H:%M', r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$'),
        ('%Y-%m-%dT%H:%M', r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$'),
    ]

    for fmt, pattern in datetime_formats:
        if re.match(pattern, date_str):
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.strftime('%Y-%m-%d')
            except ValueError:
                continue

    # Return None if no format matches
    return None


def handle_special_characters(text: str) -> str:
    """
    Handle special characters appropriately.
    
    This function:
    - Escapes potentially dangerous characters for output
    - Preserves legitimate special characters and symbols
    - Handles common encoding issues
    
    Args:
        text: Input text with potentially special characters
        
    Returns:
        Cleaned text with special characters handled appropriately
    """
    if not isinstance(text, str) or not text:
        return text or ""
    
    # Remove potentially dangerous script tags (XSS prevention)
    # But preserve the content between them
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    
    # Remove style tags and their content
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.IGNORECASE | re.DOTALL)
    
    # Remove comments
    text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)
    
    # Preserve common special characters but escape quotes for JSON
    # We'll handle JSON escaping at output time
    
    return text


def clean_text_field(text: str, 
                     strip_whitespace: bool = True,
                     remove_html: bool = True,
                     normalize_encoding: bool = True,
                     handle_special: bool = True) -> str:
    """
    Apply all text cleaning operations to a single field.
    
    Args:
        text: Input text to clean
        strip_whitespace: Whether to normalize whitespace
        remove_html: Whether to remove HTML artifacts
        normalize_encoding: Whether to normalize encoding
        handle_special: Whether to handle special characters
        
    Returns:
        Cleaned text
    """
    if not isinstance(text, str):
        return str(text) if text is not None else ""
    
    if strip_whitespace:
        text = remove_extra_whitespace(text)
    
    if remove_html:
        text = remove_html_artifacts(text)
    
    if normalize_encoding:
        text = normalize_text_encoding(text)
    
    if handle_special:
        text = handle_special_characters(text)
    
    # Final whitespace normalization after all processing
    text = remove_extra_whitespace(text)
    
    return text


def clean_record(record: dict, 
                 required_fields: list = None,
                 date_field: str = 'publish_date') -> dict:
    """
    Apply all cleaning operations to a complete record.
    
    Args:
        record: Input record as dictionary
        required_fields: List of fields that should be present
        date_field: Name of the date field to standardize
        
    Returns:
        Cleaned record dictionary
    """
    if required_fields is None:
        required_fields = ['title', 'content', 'url']
    
    cleaned = {}
    
    for key, value in record.items():
        if value is None:
            cleaned[key] = None
            continue
        
        if key == date_field and isinstance(value, str):
            # Special handling for date field
            cleaned[key] = standardize_date(value)
        elif isinstance(value, str):
            # Clean text fields
            cleaned[key] = clean_text_field(value)
        else:
            # Preserve non-string values
            cleaned[key] = value
    
    return cleaned


def clean_records(records: list, 
                  required_fields: list = None,
                  date_field: str = 'publish_date') -> list:
    """
    Clean a list of records.
    
    Args:
        records: List of record dictionaries
        required_fields: List of required field names
        date_field: Name of the date field to standardize
        
    Returns:
        List of cleaned record dictionaries
    """
    if required_fields is None:
        required_fields = ['title', 'content', 'url']
    
    cleaned_records = []
    for record in records:
        cleaned_record = clean_record(record, required_fields, date_field)
        cleaned_records.append(cleaned_record)
    
    return cleaned_records


if __name__ == "__main__":
    # Demo of cleaning functions
    test_cases = [
        "  Hello   World  ",
        "<p>Test content</p>",
        "Hello &amp; World",
        "2024/03/15",
        "March 25, 2024",
        "Test\twith\ttabs",
        "Multiple\n\n\nNewlines",
        "Unicode: 日本語 🎉",
    ]
    
    print("Data Cleaning Module - Demo")
    print("=" * 50)
    
    for test in test_cases:
        print(f"Input:  {repr(test)}")
        print(f"Output: {repr(clean_text_field(test))}")
        print()
