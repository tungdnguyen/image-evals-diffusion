#!/usr/bin/env python3
"""
Helper script to discover image names from Hugging Face datasets.
This script attempts to find images by checking if they exist at the Hugging Face URLs.
"""

import requests
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

# Configuration
DEFAULT_HF_BASE_URL = "https://huggingface.co/datasets/quangngcs/drdpo-qual/resolve/main"
SD15_HF_BASE_URL = "https://huggingface.co/datasets/quangngcs/drdpo-ai-judgement-sd15/resolve/main"

# Model folders to check
FOLDERS_TO_CHECK = [
    ("ours_25_75", DEFAULT_HF_BASE_URL),
    ("sdxl_base", DEFAULT_HF_BASE_URL),
    ("sdxl_dpo_25_75", DEFAULT_HF_BASE_URL),
    ("sdxl_dpo_fifa5k", DEFAULT_HF_BASE_URL),
    ("sd15_base", SD15_HF_BASE_URL),
    ("sd15_dpo_25_75", SD15_HF_BASE_URL),
    ("sd15_dpo_fifa5k", SD15_HF_BASE_URL),
]

def check_image_exists(image_name, folder, base_url, timeout=5):
    """Check if an image exists at the given URL"""
    url = f"{base_url}/{folder}/{image_name}"
    try:
        response = requests.head(url, timeout=timeout, allow_redirects=True)
        return response.status_code == 200
    except:
        return False

def discover_images_in_range(start, end, folder, base_url, max_workers=10):
    """Discover images in a numeric range (e.g., image_1.jpg to image_1000.jpg)"""
    found_images = []
    
    def check_image(i):
        image_name = f"image_{i}.jpg"
        if check_image_exists(image_name, folder, base_url):
            return image_name
        return None
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(check_image, i): i for i in range(start, end + 1)}
        
        completed = 0
        for future in as_completed(futures):
            completed += 1
            if completed % 100 == 0:
                print(f"  Progress: {completed}/{len(futures)} checked...", end='\r')
            result = future.result()
            if result:
                found_images.append(result)
        print()  # New line after progress
    
    return sorted(found_images)

def load_existing_image_names():
    """Load image names from metadata.json"""
    try:
        with open('metadata.json', 'r') as f:
            metadata = json.load(f)
        return {item.get('image_name') for item in metadata if 'image_name' in item}
    except:
        return set()

def main():
    print("🔍 Discovering images from Hugging Face datasets...")
    print("This may take a while as we check for image existence...\n")
    
    # Load existing images
    existing_images = load_existing_image_names()
    print(f"📊 Found {len(existing_images)} images in metadata.json\n")
    
    # Discover images from the first folder (as a sample)
    # You can modify the range based on what you expect
    folder, base_url = FOLDERS_TO_CHECK[0]
    print(f"🔎 Checking folder: {folder}")
    print("💡 Tip: Adjust the range in the script based on your needs\n")
    
    # Check a range - modify these values based on what you need
    START = 1
    END = 2000  # Adjust this based on expected number of images
    
    found_images = discover_images_in_range(START, END, folder, base_url)
    
    # Filter out images that are already in metadata
    new_images = [img for img in found_images if img not in existing_images]
    
    print(f"\n✅ Discovery complete!")
    print(f"📊 Found {len(found_images)} total images in {folder}")
    print(f"🆕 Found {len(new_images)} new images not in metadata.json")
    
    if new_images:
        print(f"\n📝 Add these to ADDITIONAL_IMAGES in generate_web_app.py:")
        print(f"ADDITIONAL_IMAGES = {json.dumps(new_images, indent=2)}")
        
        # Also save to a file
        with open('discovered_images.json', 'w') as f:
            json.dump(new_images, f, indent=2)
        print(f"\n💾 Also saved to discovered_images.json")
    else:
        print("\n✨ All discovered images are already in metadata.json")

if __name__ == "__main__":
    main()

