#!/usr/bin/env python3
"""
Simple runner script to convert MP QRT CSV to Excel with numerical data
"""

from csv_to_excel_converter import CSVToExcelConverter
import sys

def main():
    # Your CSV file path
    csv_path = "/Users/kendreaditya/workspace/scripts/mp-qrt-table-output.csv"
    excel_output = "/Users/kendreaditya/Desktop/mp_qrt_data_numerical.xlsx"
    csv_output = "/Users/kendreaditya/Desktop/mp_qrt_data_numerical.csv"
    
    print("🚀 Converting MP QRT CSV to Numerical Excel & CSV Files")
    print(f"📂 Input: {csv_path}")
    print(f"📊 Excel Output: {excel_output}")  
    print(f"📄 CSV Output: {csv_output}")
    print("-" * 70)
    
    try:
        # Initialize converter
        converter = CSVToExcelConverter(csv_path)
        
        # Load CSV
        print("🔄 Loading CSV data...")
        if converter.load_csv() is None:
            print("❌ Failed to load CSV file")
            return
        
        # Convert to Excel
        print("🔄 Converting to Excel with multiple sheets...")
        excel_result = converter.convert_to_excel(excel_output)
        
        # Create numerical CSV
        print("🔄 Creating numerical CSV...")
        csv_result = converter.create_sortable_csv(csv_output)
        
        print("\n" + "="*70)
        print("🎉 CONVERSION COMPLETE!")
        print("="*70)
        
        if excel_result:
            print(f"✅ Excel file created: {excel_result}")
            print("   📋 Multiple sheets with all metrics broken down numerically")
            print("   📊 Summary sheet for quick analysis")
        
        if csv_result:
            print(f"✅ Numerical CSV created: {csv_result}")
            print("   📊 Single file with all data in sortable format")
        
        print("\n💡 USAGE TIPS:")
        print("📊 Excel File:")
        print("   • Open 'Summary' sheet for overview")
        print("   • Sort by '17Action_Impression_Weight' (high to low) for volume")
        print("   • Sort by '17Action_Percentage' (low to high) for worst performers")
        print("   • Sort by 'Performance_Impact' (high to low) for prioritization")
        print("   • Filter data ranges: 17Action_Percentage < 80 for critical issues")
        
        print("\n📄 CSV File:")
        print("   • Import into any spreadsheet application")
        print("   • All string data converted to separate numerical columns")
        print("   • Filter by 'Section' column to focus on specific metrics")
        
        print("\n🔍 Key Columns to Sort/Filter:")
        print("   • 17Action_Percentage: Main performance metric")
        print("   • 17Action_Impression_Weight: Volume/traffic")
        print("   • 17Action_Change_Value: Performance change")
        print("   • Performance_Impact: Combined impact score")
        
    except Exception as e:
        print(f"❌ Error during conversion: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()