#!/usr/bin/env python3
"""Convert service account JSON to single-line string for Render environment variable"""
import json
import sys
from pathlib import Path

def main():
    # Look for the service account JSON file
    backend_dir = Path(__file__).parent.parent
    json_file = backend_dir / "operating-rush-426706-a1-3b64a8cc3882.json"
    
    if not json_file.exists():
        # Try to find any JSON file
        json_files = list(backend_dir.glob("*.json"))
        if json_files:
            json_file = json_files[0]
            print(f"Using found JSON file: {json_file.name}")
        else:
            print(f"Error: Service account JSON file not found in {backend_dir}")
            print("Please ensure the JSON file is in the backend directory.")
            sys.exit(1)
    
    print(f"Reading: {json_file}")
    
    try:
        with open(json_file, 'r') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON format - {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error reading file: {e}")
        sys.exit(1)
    
    # Convert to compact single-line JSON string
    json_string = json.dumps(data, separators=(',', ':'))
    
    print("\n" + "="*80)
    print("STEP 1: Copy the JSON string below")
    print("="*80)
    print(json_string)
    print("="*80)
    
    print(f"\nLength: {len(json_string)} characters")
    
    if len(json_string) > 64000:
        print("\n⚠️  WARNING: JSON is quite large (>64KB).")
        print("   Render environment variables have limits.")
        print("   Consider using file path approach instead.")
    else:
        print("✓ Size looks good for Render environment variable")
    
    print("\n" + "="*80)
    print("STEP 2: In Render Dashboard")
    print("="*80)
    print("1. Go to your service → Environment tab")
    print("2. Add new environment variable:")
    print("   Key:   GOOGLE_SERVICE_ACCOUNT_JSON")
    print("   Value: (Paste the JSON string from above)")
    print("\n3. Also add:")
    print(f"   Key:   FIREBASE_PROJECT_ID")
    print(f"   Value: {data.get('project_id', 'operating-rush-426706-a1')}")
    print("="*80)
    
    print("\n" + "="*80)
    print("Alternative: Multi-line format (if Render supports it)")
    print("="*80)
    print(json.dumps(data, indent=2))
    print("="*80)
    
    print("\n✓ Done! Copy one of the formats above to Render.")

if __name__ == "__main__":
    main()

