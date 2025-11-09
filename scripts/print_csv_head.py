"""Print first N rows of a CSV file (UTF-8-sig) for quick inspection.

Usage:
  python ./scripts/print_csv_head.py data/processed_web_security.csv 6
"""
import csv
import sys

def main():
    if len(sys.argv) < 2:
        print("Usage: print_csv_head.py <csv_path> [n]")
        return
    path = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f)
        for i, row in enumerate(reader):
            print(i, row)
            if i >= n-1:
                break

if __name__ == '__main__':
    main()
