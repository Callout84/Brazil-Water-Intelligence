"""One command runs the cached source-to-dashboard pipeline; no public writes."""
from pathlib import Path
import argparse, subprocess, sys, shutil
ROOT = Path(__file__).resolve().parents[1]

def run(*parts):
    cmd = [sys.executable, *parts]
    print('+', ' '.join(cmd), flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fetch', action='store_true', help='Explicitly retrieve source anew; default cached snapshot')
    p.add_argument('--skip-train', action='store_true', help='Preserve previously validated ML snapshot')
    args = p.parse_args()
    if args.fetch: run('-m','src.water_data','fetch')
    run('-m','src.water_data','build')
    run('-m','src.water_excel')
    if not args.skip_train: run('-m','src.mlops','train')
    run('dashboard/build.py')
    shutil.copy2(ROOT/'dashboard/index.html',ROOT/'index.html')
    print('Dashboard GitHub Pages:',ROOT/'index.html')

if __name__ == '__main__': main()
