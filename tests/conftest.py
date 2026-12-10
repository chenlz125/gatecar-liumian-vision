"""Test against a separately checked out, unmodified GateCar host."""
import os
from pathlib import Path
import sys

if 'LIUMIAN_HOST_ROOT' not in os.environ:
    raise RuntimeError('Set LIUMIAN_HOST_ROOT to a GateCar simulator checkout before running tests.')
host=Path(os.environ['LIUMIAN_HOST_ROOT']).resolve()
sys.path[:0]=[str(host),str(host/'threewheel')]
