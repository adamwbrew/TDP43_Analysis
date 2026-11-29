"""Build the verified multi-marker intake without changing historical results."""
from pathlib import Path
import argparse
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from comet_spatial.multimarker_data import build_multimarker

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir',type=Path,default=Path('/Users/adambrewer/Desktop/Coding/TDP43_Analysis/data/drive_import_2026-11-29/Data'))
    args=parser.parse_args()
    print(build_multimarker(ROOT,args.data_dir))
