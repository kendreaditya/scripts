#!/usr/bin/env python3
"""
CSV to Excel Converter for MP QRT Data
Converts complex string-based CSV data into clean numerical Excel files for easy sorting and analysis.
"""

import pandas as pd
import re
import numpy as np
from pathlib import Path
import argparse
from typing import Dict, List, Tuple, Any


class CSVToExcelConverter:
    def __init__(self, csv_path: str):
        """Initialize the converter with CSV file path."""
        self.csv_path = Path(csv_path)
        self.raw_data = None
        self.sections = {}
        
    def load_csv(self) -> pd.DataFrame:
        """Load and return the CSV file."""
        try:
            self.raw_data = pd.read_csv(self.csv_path)
            print(f"✅ Successfully loaded CSV with {len(self.raw_data)} rows")
            return self.raw_data
        except Exception as e:
            print(f"❌ Error loading CSV: {e}")
            return None
    
    def parse_metric_value(self, raw_value: str) -> Dict[str, float]:
        """
        Parse complex metric strings into separate numerical components.
        
        Input format examples:
        - "83.43%[64.82%, 102.25%]143.4240↓ -200.4071"
        - "100%[100%, 100%]343.8311"
        - "N/A"
        - "No data"
        
        Returns dict with:
        - percentage: The main percentage value
        - confidence_low: Lower confidence interval
        - confidence_high: Upper confidence interval  
        - impression_weight: The numerical weight/volume
        - change_value: The change amount (positive/negative)
        - change_direction: 'up', 'down', or 'none'
        """
        result = {
            'percentage': np.nan,
            'confidence_low': np.nan,
            'confidence_high': np.nan,
            'impression_weight': np.nan,
            'change_value': np.nan,
            'change_direction': 'none'
        }
        
        if pd.isna(raw_value) or str(raw_value).strip() in ["N/A", "No data", "", "nan"]:
            return result
            
        raw_str = str(raw_value).strip()
        
        # Extract main percentage (first number with %)
        percentage_match = re.search(r'(\d+\.?\d*)%', raw_str)
        if percentage_match:
            result['percentage'] = float(percentage_match.group(1))
        
        # Extract confidence interval [low%, high%]
        confidence_match = re.search(r'\[(\d+\.?\d*)%,\s*(\d+\.?\d*)%\]', raw_str)
        if confidence_match:
            result['confidence_low'] = float(confidence_match.group(1))
            result['confidence_high'] = float(confidence_match.group(2))
        
        # Extract impression weight (number after confidence interval)
        weight_match = re.search(r'\](\d+\.?\d+)', raw_str)
        if weight_match:
            result['impression_weight'] = float(weight_match.group(1))
        elif not confidence_match:
            # Try to find any large number if no confidence interval
            large_num_match = re.search(r'(\d{1,})\.?\d*', raw_str)
            if large_num_match and len(large_num_match.group(1)) >= 2:
                result['impression_weight'] = float(large_num_match.group(0))
        
        # Extract change direction and value
        if '↑' in raw_str:
            result['change_direction'] = 'up'
            change_match = re.search(r'↑\s*([\d\.-]+)', raw_str)
            if change_match:
                result['change_value'] = float(change_match.group(1))
        elif '↓' in raw_str:
            result['change_direction'] = 'down'
            change_match = re.search(r'↓\s*([\d\.-]+)', raw_str)
            if change_match:
                result['change_value'] = float(change_match.group(1))
        
        return result
    
    def identify_sections(self) -> Dict[str, Tuple[int, int]]:
        """Identify different metric sections in the CSV."""
        if self.raw_data is None:
            return {}
        
        sections = {}
        current_section = None
        section_start = None
        
        for idx, row in self.raw_data.iterrows():
            cell_value = str(row.iloc[0]) if pd.notna(row.iloc[0]) else ""
            
            # Check if this is a section header (ends with "Breakdown")
            if "Breakdown" in cell_value and cell_value.strip().endswith("Breakdown"):
                # Save previous section if it exists
                if current_section and section_start is not None:
                    sections[current_section] = (section_start, idx)
                
                # Start new section
                current_section = cell_value.replace("Breakdown", "").strip()
                section_start = idx + 1
        
        # Save the last section
        if current_section and section_start is not None:
            sections[current_section] = (section_start, len(self.raw_data))
        
        self.sections = sections
        print(f"✅ Identified {len(sections)} sections: {list(sections.keys())}")
        return sections
    
    def convert_section_to_dataframe(self, section_name: str, start_idx: int, end_idx: int) -> pd.DataFrame:
        """Convert a section of the CSV into a clean numerical DataFrame."""
        print(f"🔄 Processing section: {section_name} (rows {start_idx}-{end_idx})")
        
        rows_data = []
        
        for idx in range(start_idx, min(end_idx, len(self.raw_data))):
            row = self.raw_data.iloc[idx]
            
            # Skip empty rows or section headers
            if pd.isna(row.iloc[0]) or str(row.iloc[0]).strip() == "" or "Breakdown" in str(row.iloc[0]):
                continue
            
            surface_name = str(row.iloc[0]).strip()
            
            # Skip 'Unspecified' entries
            if "Unspecified" in surface_name or surface_name == "":
                continue
            
            row_data = {'Surface': surface_name}
            
            # Process each column (14, 15Action, 16Action, 17Action)
            column_names = ['14', '15Action', '16Action', '17Action']
            
            for i, col_name in enumerate(column_names, start=1):
                if i < len(row):
                    parsed = self.parse_metric_value(row.iloc[i])
                    
                    # Add parsed values with column prefix
                    row_data[f'{col_name}_Percentage'] = parsed['percentage']
                    row_data[f'{col_name}_Confidence_Low'] = parsed['confidence_low']
                    row_data[f'{col_name}_Confidence_High'] = parsed['confidence_high']
                    row_data[f'{col_name}_Impression_Weight'] = parsed['impression_weight']
                    row_data[f'{col_name}_Change_Value'] = parsed['change_value']
                    row_data[f'{col_name}_Change_Direction'] = parsed['change_direction']
                else:
                    # Fill missing columns with NaN
                    row_data[f'{col_name}_Percentage'] = np.nan
                    row_data[f'{col_name}_Confidence_Low'] = np.nan
                    row_data[f'{col_name}_Confidence_High'] = np.nan
                    row_data[f'{col_name}_Impression_Weight'] = np.nan
                    row_data[f'{col_name}_Change_Value'] = np.nan
                    row_data[f'{col_name}_Change_Direction'] = 'none'
            
            rows_data.append(row_data)
        
        df = pd.DataFrame(rows_data)
        print(f"✅ Processed {len(df)} surfaces in {section_name}")
        return df
    
    def create_summary_sheet(self, all_sections: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Create a summary sheet with key metrics from all sections."""
        summary_rows = []
        
        # Focus on the main metrics that have impression weights
        priority_sections = [
            "Proxy Consolidated Cap3 Rollup Ads Score with fixed subsidy (A&A) w/o variance",
            "Proxy Consolidated Cap3 Rollup Ads Score",
            "CTR",
            "Impressions"
        ]
        
        for section_name in priority_sections:
            if section_name in all_sections:
                df = all_sections[section_name]
                
                for _, row in df.iterrows():
                    summary_row = {
                        'Section': section_name,
                        'Surface': row['Surface'],
                        '17Action_Percentage': row.get('17Action_Percentage', np.nan),
                        '17Action_Impression_Weight': row.get('17Action_Impression_Weight', np.nan),
                        '16Action_Percentage': row.get('16Action_Percentage', np.nan),
                        '15Action_Percentage': row.get('15Action_Percentage', np.nan),
                        '14_Percentage': row.get('14_Percentage', np.nan),
                    }
                    
                    # Calculate performance score for sorting
                    if not pd.isna(summary_row['17Action_Percentage']) and not pd.isna(summary_row['17Action_Impression_Weight']):
                        summary_row['Performance_Impact'] = (
                            summary_row['17Action_Impression_Weight'] * 
                            (summary_row['17Action_Percentage'] / 100.0)
                        )
                    else:
                        summary_row['Performance_Impact'] = np.nan
                    
                    summary_rows.append(summary_row)
        
        summary_df = pd.DataFrame(summary_rows)
        return summary_df
    
    def convert_to_excel(self, output_path: str = None) -> str:
        """Convert the entire CSV to a multi-sheet Excel file."""
        if self.raw_data is None:
            print("❌ No data loaded. Call load_csv() first.")
            return ""
        
        if output_path is None:
            output_path = str(self.csv_path.with_suffix('.xlsx'))
        
        # Identify sections
        self.identify_sections()
        
        if not self.sections:
            print("❌ No sections found in CSV")
            return ""
        
        # Convert each section to DataFrame
        all_sections = {}
        for section_name, (start_idx, end_idx) in self.sections.items():
            try:
                df = self.convert_section_to_dataframe(section_name, start_idx, end_idx)
                if not df.empty:
                    all_sections[section_name] = df
            except Exception as e:
                print(f"⚠️ Error processing section '{section_name}': {e}")
                continue
        
        if not all_sections:
            print("❌ No sections could be processed")
            return ""
        
        # Create summary sheet
        summary_df = self.create_summary_sheet(all_sections)
        
        # Write to Excel with multiple sheets
        print(f"🔄 Writing to Excel: {output_path}")
        
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # Write summary sheet first
            if not summary_df.empty:
                summary_df.to_excel(writer, sheet_name='Summary', index=False)
                print(f"✅ Added Summary sheet with {len(summary_df)} rows")
            
            # Write each section as a separate sheet
            for section_name, df in all_sections.items():
                # Excel sheet names have limitations
                sheet_name = section_name[:31]  # Excel limit is 31 characters
                sheet_name = re.sub(r'[\\/*?[\]:]', '_', sheet_name)  # Remove invalid characters
                
                df.to_excel(writer, sheet_name=sheet_name, index=False)
                print(f"✅ Added sheet '{sheet_name}' with {len(df)} rows")
        
        print(f"🎉 Successfully created Excel file: {output_path}")
        print(f"📊 Total sheets: {len(all_sections) + 1} (including Summary)")
        
        return output_path
    
    def create_sortable_csv(self, output_path: str = None) -> str:
        """Create a single CSV file with all numerical data for easy sorting."""
        if output_path is None:
            output_path = str(self.csv_path.with_suffix('_numerical.csv'))
        
        # Get all sections
        if not hasattr(self, 'sections') or not self.sections:
            self.identify_sections()
        
        all_rows = []
        
        for section_name, (start_idx, end_idx) in self.sections.items():
            try:
                df = self.convert_section_to_dataframe(section_name, start_idx, end_idx)
                if not df.empty:
                    # Add section name as a column
                    df['Section'] = section_name
                    all_rows.append(df)
            except Exception as e:
                print(f"⚠️ Error processing section '{section_name}': {e}")
                continue
        
        if not all_rows:
            print("❌ No data to export")
            return ""
        
        # Combine all sections
        combined_df = pd.concat(all_rows, ignore_index=True, sort=False)
        
        # Reorder columns to put Section and Surface first
        cols = ['Section', 'Surface'] + [col for col in combined_df.columns if col not in ['Section', 'Surface']]
        combined_df = combined_df[cols]
        
        # Save to CSV
        combined_df.to_csv(output_path, index=False)
        print(f"✅ Created numerical CSV: {output_path} with {len(combined_df)} rows")
        
        return output_path


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(description='Convert MP QRT CSV to numerical Excel/CSV files')
    parser.add_argument('csv_path', help='Path to the input CSV file')
    parser.add_argument('-o', '--output', help='Output Excel file path')
    parser.add_argument('--csv-only', action='store_true', help='Create only CSV output, not Excel')
    parser.add_argument('--excel-only', action='store_true', help='Create only Excel output, not CSV')
    
    args = parser.parse_args()
    
    # Initialize converter
    converter = CSVToExcelConverter(args.csv_path)
    
    # Load CSV
    print("🔄 Loading CSV data...")
    if converter.load_csv() is None:
        return
    
    outputs_created = []
    
    # Create Excel file (default)
    if not args.csv_only:
        print("🔄 Converting to Excel...")
        excel_path = converter.convert_to_excel(args.output)
        if excel_path:
            outputs_created.append(excel_path)
    
    # Create numerical CSV
    if not args.excel_only:
        print("🔄 Creating numerical CSV...")
        csv_path = converter.create_sortable_csv()
        if csv_path:
            outputs_created.append(csv_path)
    
    print("\n" + "="*60)
    print("✅ CONVERSION COMPLETE!")
    print("="*60)
    
    for output_path in outputs_created:
        print(f"📄 Created: {output_path}")
    
    print("\n💡 Tips for using the Excel file:")
    print("• Use the 'Summary' sheet for quick analysis")
    print("• Sort by '17Action_Impression_Weight' for high-volume surfaces")
    print("• Sort by '17Action_Percentage' for performance analysis")
    print("• Filter by 'Performance_Impact' for prioritization")
    print("• Each original section has its own sheet for detailed analysis")


if __name__ == "__main__":
    main()