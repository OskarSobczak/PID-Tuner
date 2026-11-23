import sys
import io

# Force UTF-8 output
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from analyze_log import analyze_log

if __name__ == '__main__':
    analyze_log('0.6.bbl.csv')
