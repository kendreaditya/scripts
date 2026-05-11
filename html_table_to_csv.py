#!/usr/bin/env python3
"""
HTML Table to CSV Converter

This script extracts HTML tables and converts them to CSV format.
Supports multiple tables in a single HTML file and handles various table structures.

Usage:
    python html_table_to_csv.py input.html [output.csv]
    python html_table_to_csv.py --string "<table>...</table>" [output.csv]

Requirements:
    pip install beautifulsoup4 lxml
"""

import argparse
import csv
import sys
from pathlib import Path
from typing import List, Optional, Union
from bs4 import BeautifulSoup, Tag


class HTMLTableToCSV:
    def __init__(self):
        self.tables_found = 0

    def extract_table_data(self, table: Tag) -> List[List[str]]:
        """
        Extract data from an HTML table element.

        Args:
            table: BeautifulSoup table element

        Returns:
            List of rows, where each row is a list of cell values
        """
        rows = []

        # Handle thead, tbody, tfoot sections
        for section in table.find_all(['thead', 'tbody', 'tfoot']):
            rows.extend(self._extract_rows_from_section(section))

        # Handle direct tr elements in table (no thead/tbody/tfoot)
        direct_rows = table.find_all('tr', recursive=False)
        if direct_rows:
            rows.extend(self._extract_rows_from_rows(direct_rows))

        return rows

    def _extract_rows_from_section(self, section: Tag) -> List[List[str]]:
        """Extract rows from a table section (thead, tbody, tfoot)."""
        return self._extract_rows_from_rows(section.find_all('tr'))

    def _extract_rows_from_rows(self, tr_elements: List[Tag]) -> List[List[str]]:
        """Extract data from a list of tr elements."""
        rows = []

        for tr in tr_elements:
            row = []
            cells = tr.find_all(['td', 'th'])

            for cell in cells:
                # Get text content and clean it up
                cell_text = cell.get_text(strip=True)

                # Handle colspan - repeat the cell value
                colspan = int(cell.get('colspan', 1))
                for _ in range(colspan):
                    row.append(cell_text)

            if row:  # Only add non-empty rows
                rows.append(row)

        return rows

    def normalize_rows(self, rows: List[List[str]]) -> List[List[str]]:
        """
        Normalize rows to have the same number of columns.

        Args:
            rows: List of rows with potentially different column counts

        Returns:
            Normalized rows with consistent column count
        """
        if not rows:
            return rows

        # Find the maximum number of columns
        max_cols = max(len(row) for row in rows)

        # Pad shorter rows with empty strings
        normalized_rows = []
        for row in rows:
            padded_row = row + [''] * (max_cols - len(row))
            normalized_rows.append(padded_row)

        return normalized_rows

    def html_to_csv(self,
                   html_content: str,
                   output_file: Optional[Union[str, Path]] = None,
                   table_index: Optional[int] = None) -> Union[str, None]:
        """
        Convert HTML tables to CSV format.

        Args:
            html_content: HTML content as string
            output_file: Output CSV file path (if None, returns CSV as string)
            table_index: Index of specific table to extract (if None, extracts all tables)

        Returns:
            CSV content as string if output_file is None, otherwise None
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        tables = soup.find_all('table')

        if not tables:
            print("No tables found in the HTML content.", file=sys.stderr)
            return None

        self.tables_found = len(tables)
        print(f"Found {self.tables_found} table(s) in the HTML content.")

        # Determine which tables to process
        if table_index is not None:
            if 0 <= table_index < len(tables):
                tables_to_process = [tables[table_index]]
                print(f"Processing table {table_index + 1}")
            else:
                print(f"Table index {table_index} is out of range (0-{len(tables)-1})", file=sys.stderr)
                return None
        else:
            tables_to_process = tables
            print("Processing all tables")

        all_rows = []

        for i, table in enumerate(tables_to_process):
            if len(tables_to_process) > 1:
                # Add separator between tables
                if i > 0:
                    all_rows.append([''])  # Empty row separator
                all_rows.append([f'=== Table {i + 1} ==='])
                all_rows.append([''])

            # Extract table data
            table_rows = self.extract_table_data(table)
            normalized_rows = self.normalize_rows(table_rows)
            all_rows.extend(normalized_rows)

        if not all_rows:
            print("No data extracted from tables.", file=sys.stderr)
            return None

        # Output CSV
        if output_file:
            self._write_csv_file(all_rows, output_file)
            print(f"CSV data written to {output_file}")
            return None
        else:
            return self._rows_to_csv_string(all_rows)

    def _write_csv_file(self, rows: List[List[str]], output_file: Union[str, Path]):
        """Write rows to CSV file."""
        with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerows(rows)

    def _rows_to_csv_string(self, rows: List[List[str]]) -> str:
        """Convert rows to CSV string."""
        import io
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerows(rows)
        return output.getvalue()


def main():
    parser = argparse.ArgumentParser(
        description='Convert HTML tables to CSV format',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s input.html                    # Convert all tables to stdout
  %(prog)s input.html output.csv         # Convert all tables to file
  %(prog)s input.html -t 0 output.csv    # Convert first table only
  %(prog)s --string "<table>...</table>" # Convert HTML string to stdout
        """
    )

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('input_file', nargs='?', help='Input HTML file')
    input_group.add_argument('--string', '-s', help='HTML content as string')

    # Output options
    parser.add_argument('output_file', nargs='?', help='Output CSV file (default: stdout)')
    parser.add_argument('--table', '-t', type=int, metavar='INDEX',
                       help='Extract specific table by index (0-based)')
    parser.add_argument('--encoding', '-e', default='utf-8',
                       help='Input file encoding (default: utf-8)')

    args = parser.parse_args()

    # Get HTML content
    try:
        if args.string:
            html_content = args.string
        else:
            input_file = Path(args.input_file)
            if not input_file.exists():
                print(f"Error: File '{input_file}' not found.", file=sys.stderr)
                sys.exit(1)

            with open(input_file, 'r', encoding=args.encoding) as f:
                html_content = f.read()
    except Exception as e:
        print(f"Error reading input: {e}", file=sys.stderr)
        sys.exit(1)

    # Convert HTML to CSV
    converter = HTMLTableToCSV()
    try:
        result = converter.html_to_csv(
            html_content=html_content,
            output_file=args.output_file,
            table_index=args.table
        )

        # If no output file specified, print to stdout
        if result is not None:
            print(result, end='')

    except Exception as e:
        print(f"Error converting HTML to CSV: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
