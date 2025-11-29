#!/usr/bin/env python3
"""
Load forecasters from YAML config into database
"""

import sys
from pathlib import Path
import yaml

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from database import WMWDDatabase

def load_forecasters():
    """Load all forecasters from config/forecasters.yaml"""
    db = WMWDDatabase()

    # Load YAML config
    with open('config/forecasters.yaml', 'r') as f:
        config = yaml.safe_load(f)

    loaded = []

    # Load trust tree forecasters
    for forecaster in config.get('trust_tree', []):
        try:
            forecaster_id = db.add_forecaster(
                name=forecaster['name'],
                handle=forecaster['handle'],
                tier='trust_tree'
            )
            loaded.append(f"✓ {forecaster['name']} (trust_tree)")
        except Exception as e:
            if 'UNIQUE constraint failed' in str(e):
                print(f"  Skipping {forecaster['name']} - already exists")
            else:
                print(f"  Error adding {forecaster['name']}: {e}")

    # Load watch list forecasters
    for forecaster in config.get('watch_list', []):
        try:
            forecaster_id = db.add_forecaster(
                name=forecaster['name'],
                handle=forecaster['handle'],
                tier='watch_list'
            )
            loaded.append(f"✓ {forecaster['name']} (watch_list)")
        except Exception as e:
            if 'UNIQUE constraint failed' in str(e):
                print(f"  Skipping {forecaster['name']} - already exists")
            else:
                print(f"  Error adding {forecaster['name']}: {e}")

    # Load fire tier forecasters
    for forecaster in config.get('fire', []):
        try:
            forecaster_id = db.add_forecaster(
                name=forecaster['name'],
                handle=forecaster['handle'] if forecaster['handle'] else '',
                tier='fire'
            )
            loaded.append(f"✓ {forecaster['name']} (fire)")
        except Exception as e:
            if 'UNIQUE constraint failed' in str(e):
                print(f"  Skipping {forecaster['name']} - already exists")
            else:
                print(f"  Error adding {forecaster['name']}: {e}")

    db.close()

    print("\nLoaded forecasters:")
    for item in loaded:
        print(f"  {item}")

    print(f"\nTotal: {len(loaded)} forecasters loaded into database")

if __name__ == '__main__':
    load_forecasters()
