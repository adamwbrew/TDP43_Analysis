"""Extract validated exported PLA bounding boxes without changing alignment."""
from pathlib import Path
import argparse
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from comet_spatial.object_geometry import build_object_geometry

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir',type=Path,help='Optional folder of exact-hash canonical ChAT CSVs')
    args=parser.parse_args()
    print(build_object_geometry(ROOT,args.data_dir))
