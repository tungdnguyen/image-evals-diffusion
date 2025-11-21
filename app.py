#!/usr/bin/env python3
"""
Flask web app for comparing 4 model images side by side.
Allows selecting image sets to export to PDF.
"""

from flask import Flask, render_template, jsonify, send_file
import json
from io import BytesIO
import requests
from PIL import Image as PILImage
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from datetime import datetime
import zipfile
import re
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

app = Flask(__name__)

# Base URLs for different datasets
SD15_HF_BASE_URL = "https://huggingface.co/datasets/quangngcs/drdpo-ai-judgement-sd15/resolve/main"
DEFAULT_HF_BASE_URL = "https://huggingface.co/datasets/quangngcs/drdpo-qual/resolve/main"
SDXL_JUDGEMENT_BASE_URL = "https://huggingface.co/datasets/quangngcs/drdpo-ai-judgement-sdxl/resolve/main"
HPSV2_BASE_URL = "https://huggingface.co/datasets/quangngcs/sdxl_hpsv2_qualitatives/resolve/main"

# Model sets - each set contains 4 models
# Ordering: Ours models first, then Fifa models, then others
# Set 1: SD1.5 models (SD15_HF_BASE_URL)
MODEL_SET_1 = {
    0: {"label": "SD1.5 Ours + 25-75", "folder": "our_25_75", "base_url": SD15_HF_BASE_URL},
    1: {"label": "SD1.5 DPO Fifa 5k", "folder": "sd15_dpo_fifa5k", "base_url": SD15_HF_BASE_URL},
    2: {"label": "SD1.5 Base", "folder": "sd15_base", "base_url": SD15_HF_BASE_URL},
    3: {"label": "SD1.5 DPO 25-75", "folder": "sd15_dpo_25_75", "base_url": SD15_HF_BASE_URL},
}

# Set 2: SDXL models from drdpo-qual (DEFAULT_HF_BASE_URL)
MODEL_SET_2 = {
    0: {"label": "Ours + 25-75", "folder": "ours_25_75", "base_url": DEFAULT_HF_BASE_URL},
    1: {"label": "SDXL DPO + fifa-5k", "folder": "sdxl_dpo_fifa5k", "base_url": DEFAULT_HF_BASE_URL},
    2: {"label": "SDXL Base", "folder": "sdxl_base", "base_url": DEFAULT_HF_BASE_URL},
    3: {"label": "SDXL DPO + 25-75", "folder": "sdxl_dpo_25_75", "base_url": DEFAULT_HF_BASE_URL},
}

# Set 3: SDXL models from drdpo-ai-judgement-sdxl
MODEL_SET_3 = {
    0: {"label": "SDXL Ours 25-75", "folder": "sdxl_our_25_75", "base_url": SDXL_JUDGEMENT_BASE_URL},
    1: {"label": "SDXL DPO Fifa 5k", "folder": "sdxl_base_v2", "base_url": SDXL_JUDGEMENT_BASE_URL},
    # 2: {"label": "SDXL DPO Fifa 25-75", "folder": "sdxl_dpo_pseudo", "base_url": SDXL_JUDGEMENT_BASE_URL},
    2: {"label": "SDXL DPO Fifa 25-75", "folder": "sdxl_dpo_25_75", "base_url": SDXL_JUDGEMENT_BASE_URL},
    3: {"label": "SDXL Base", "folder": "sdxl_base", "base_url": SDXL_JUDGEMENT_BASE_URL},
}

# Set 4: SDXL HPSV2 models with nested subfolder structure
# Each model has subfolders: hpsv2_anime, hpsv2_concept_art, hpsv2_paintings, hpsv2_photo
MODEL_SET_4 = {
    0: {"label": "SDXL Ours 25-75", "folder": "sdxl_our_25_75", "base_url": HPSV2_BASE_URL, "has_subfolders": True},
    1: {"label": "SDXL DPO Fifa 5k", "folder": "sdxl_dpo_fifa5k", "base_url": HPSV2_BASE_URL, "has_subfolders": True},
    2: {"label": "SDXL DPO Pseudo", "folder": "sdxl_dpo_pseudo", "base_url": HPSV2_BASE_URL, "has_subfolders": True},
    3: {"label": "SDXL Base", "folder": "sdxl_base", "base_url": HPSV2_BASE_URL, "has_subfolders": True},
}

# HPSV2 subfolders
HPSV2_SUBFOLDERS = ["hpsv2_anime", "hpsv2_concept_art", "hpsv2_paintings", "hpsv2_photo"]

# All model sets
MODEL_SETS = {
    1: {"name": "SD1.5 Models", "models": MODEL_SET_1},
    2: {"name": "SDXL Models (drdpo-qual)", "models": MODEL_SET_2},
    3: {"name": "SDXL Models (drdpo-ai-judgement-sdxl)", "models": MODEL_SET_3},
    4: {"name": "SDXL HPSV2 Models", "models": MODEL_SET_4},
}

# Default set to display
CURRENT_SET = 1

# Load metadata
def load_metadata():
    with open('metadata.json', 'r') as f:
        return json.load(f)

metadata = load_metadata()

# Load HPSV2 subfolder metadata
def load_hpsv2_metadata(subfolder):
    """Load metadata for a specific HPSV2 subfolder"""
    # Filename format: {subfolder}_metadata.json (e.g., hpsv2_anime_metadata.json)
    filename = f"{subfolder}_metadata.json"
    try:
        with open(filename, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return []

# Cache for HPSV2 metadata
_hpsv2_metadata_cache = {}
_hpsv2_combined_metadata_cache = None

def get_hpsv2_metadata(subfolder):
    """Get cached HPSV2 metadata for a subfolder"""
    if subfolder not in _hpsv2_metadata_cache:
        _hpsv2_metadata_cache[subfolder] = load_hpsv2_metadata(subfolder)
    return _hpsv2_metadata_cache[subfolder]

def get_hpsv2_combined_metadata():
    """Get combined metadata from all HPSV2 subfolders"""
    global _hpsv2_combined_metadata_cache
    if _hpsv2_combined_metadata_cache is None:
        combined = []
        for subfolder in HPSV2_SUBFOLDERS:
            subfolder_meta = get_hpsv2_metadata(subfolder)
            # Add subfolder field to each item
            for item in subfolder_meta:
                item_with_subfolder = item.copy()
                item_with_subfolder['subfolder'] = subfolder
                combined.append(item_with_subfolder)
        _hpsv2_combined_metadata_cache = combined
    return _hpsv2_combined_metadata_cache

def get_current_models():
    """Get the current model set"""
    return MODEL_SETS[CURRENT_SET]["models"]

def get_image_url(model_index, image_name, model_set=None, subfolder=None):
    """Get the HuggingFace URL for an image"""
    if model_set is None:
        model_set = CURRENT_SET
    models = MODEL_SETS[model_set]["models"]
    model = models[model_index]
    folder = model['folder']
    base_url = model['base_url']
    
    # Handle nested subfolder structure for HPSV2 (set 4)
    if model.get('has_subfolders') and subfolder:
        return f"{base_url}/{folder}/{subfolder}/{image_name}"
    else:
        return f"{base_url}/{folder}/{image_name}"

def check_image_exists(url, timeout=2):
    """Check if an image exists at the given URL"""
    try:
        response = requests.head(url, timeout=timeout, allow_redirects=True)
        return response.status_code == 200
    except requests.RequestException:
        return False

@app.route('/')
def index():
    """Main page"""
    current_models = get_current_models()
    # Get total images count - use combined HPSV2 metadata if set 4 is selected
    total_images = len(metadata)
    if CURRENT_SET == 4:
        total_images = len(get_hpsv2_combined_metadata())
    return render_template('index.html', 
                         total_images=total_images,
                         current_set=CURRENT_SET,
                         model_sets=MODEL_SETS,
                         current_models=current_models,
                         hpsv2_subfolders=HPSV2_SUBFOLDERS)

@app.route('/api/set/<int:set_id>', methods=['POST'])
def set_current_set(set_id):
    """Set the current model set"""
    global CURRENT_SET
    if set_id not in MODEL_SETS:
        return jsonify({"error": "Invalid set ID"}), 400
    CURRENT_SET = set_id
    response = {
        "success": True, 
        "current_set": CURRENT_SET, 
        "set_name": MODEL_SETS[CURRENT_SET]["name"]
    }
    # Include subfolders if this is HPSV2 set
    if set_id == 4:
        response["subfolders"] = HPSV2_SUBFOLDERS
    return jsonify(response)

@app.route('/api/hpsv2/subfolders')
def get_hpsv2_subfolders():
    """Get available HPSV2 subfolders"""
    return jsonify({"subfolders": HPSV2_SUBFOLDERS})

@app.route('/api/total-images')
def get_total_images():
    """Get total image count for a specific set"""
    from flask import request
    set_id = request.args.get('set', CURRENT_SET, type=int)
    if set_id not in MODEL_SETS:
        set_id = CURRENT_SET
    
    if set_id == 4:
        # For HPSV2, return combined count from all subfolders
        total = len(get_hpsv2_combined_metadata())
    else:
        total = len(metadata)
    
    return jsonify({"total_images": total, "set_id": set_id})

@app.route('/api/images/<int:index>')
def get_image_set(index):
    """Get image set data for a specific index from metadata"""
    from flask import request
    
    # Get set_id and subfolder from query parameters
    set_id = request.args.get('set', CURRENT_SET, type=int)
    if set_id not in MODEL_SETS:
        set_id = CURRENT_SET
    
    # For HPSV2 (set 4), use combined metadata from all subfolders
    if set_id == 4:
        hpsv2_meta = get_hpsv2_combined_metadata()
        if index < 0 or index >= len(hpsv2_meta):
            return jsonify({"error": "Index out of range"}), 404
        item = hpsv2_meta[index]
        prompt = item.get('prompt')
        subfolder = item.get('subfolder')  # Get subfolder from metadata item
    else:
        if index < 0 or index >= len(metadata):
            return jsonify({"error": "Index out of range"}), 404
        item = metadata[index]
        prompt = item.get('prompt')
        subfolder = None
    
    models = MODEL_SETS[set_id]["models"]
    image_set = {
        "index": index,
        "image_name": item['image_name'],
        "prompt": prompt,  # Include prompt if available
        "set_id": set_id,
        "set_name": MODEL_SETS[set_id]["name"],
        "subfolder": subfolder,  # Include subfolder for HPSV2
        "images": []
    }
    
    # Check all images concurrently for faster loading
    def check_and_add_image(model_idx):
        url = get_image_url(model_idx, item['image_name'], model_set=set_id, subfolder=subfolder)
        if check_image_exists(url):
            return {
                "model_index": model_idx,
                "model_label": models[model_idx]['label'],
                "url": url
            }
        return None
    
    # Use ThreadPoolExecutor to check images in parallel
    model_indices = list(models.keys())
    with ThreadPoolExecutor(max_workers=len(model_indices)) as executor:
        futures = {executor.submit(check_and_add_image, model_idx): model_idx 
                   for model_idx in model_indices}
        
        for future in as_completed(futures):
            result = future.result()
            if result:
                image_set["images"].append(result)
    
    # Sort by model_index to maintain consistent order
    image_set["images"].sort(key=lambda x: x["model_index"])
    
    return jsonify(image_set)

@app.route('/api/images/by-name/<path:image_name>')
def get_image_set_by_name(image_name):
    """Get image set data by image name (works for any image in HF, not just metadata).
    For HPSV2 sets, searches across all subfolders if image is not found in metadata."""
    from flask import request
    
    # Get set_id and subfolder from query parameters
    set_id = request.args.get('set', CURRENT_SET, type=int)
    if set_id not in MODEL_SETS:
        set_id = CURRENT_SET
    
    # Try to find prompt in metadata if image name matches
    prompt = None
    subfolder = None
    if set_id == 4:
        # For HPSV2, search in combined metadata from all subfolders
        hpsv2_meta = get_hpsv2_combined_metadata()
        for item in hpsv2_meta:
            if item.get('image_name') == image_name:
                prompt = item.get('prompt')
                subfolder = item.get('subfolder')  # Get subfolder from metadata
                break
    else:
        # For other sets, search in main metadata
        for item in metadata:
            if item.get('image_name') == image_name:
                prompt = item.get('prompt')
                break
    
    models = MODEL_SETS[set_id]["models"]
    image_set = {
        "index": -1,  # Not from metadata
        "image_name": image_name,
        "prompt": prompt,  # Include prompt if found in metadata
        "set_id": set_id,
        "set_name": MODEL_SETS[set_id]["name"],
        "subfolder": subfolder,  # Include subfolder for HPSV2
        "images": []
    }
    
    # For HPSV2 sets, if subfolder is not found in metadata, try all subfolders
    subfolders_to_try = []
    if set_id == 4:
        if subfolder:
            # If we found it in metadata, use that specific subfolder
            subfolders_to_try = [subfolder]
        else:
            # If not in metadata, try all subfolders
            subfolders_to_try = HPSV2_SUBFOLDERS
    else:
        # For non-HPSV2 sets, subfolder is always None
        subfolders_to_try = [None]
    
    # Check all images concurrently for faster loading
    def check_and_add_image(model_idx, subfolder_to_check=None):
        """Check if image exists for a specific model and subfolder"""
        url = get_image_url(model_idx, image_name, model_set=set_id, subfolder=subfolder_to_check)
        if check_image_exists(url):
            result = {
                "model_index": model_idx,
                "model_label": models[model_idx]['label'],
                "url": url
            }
            # If we found the image and subfolder was None, update it
            if set_id == 4 and subfolder_to_check:
                result["subfolder"] = subfolder_to_check
            return result
        return None
    
    # Use ThreadPoolExecutor to check images in parallel
    # For HPSV2, we need to check all subfolders for each model
    model_indices = list(models.keys())
    futures = []
    
    with ThreadPoolExecutor(max_workers=len(model_indices) * len(subfolders_to_try)) as executor:
        for model_idx in model_indices:
            for subfolder_to_check in subfolders_to_try:
                future = executor.submit(check_and_add_image, model_idx, subfolder_to_check)
                futures.append((future, model_idx, subfolder_to_check))
        
        for future, model_idx, subfolder_to_check in futures:
            result = future.result()
            if result:
                # Only add if we haven't already found this model
                # (for HPSV2, we might find the same image in multiple subfolders)
                existing = next((img for img in image_set["images"] 
                                if img["model_index"] == model_idx), None)
                if not existing:
                    image_set["images"].append(result)
                    # Update the subfolder in image_set if we found it
                    if set_id == 4 and subfolder_to_check and not image_set["subfolder"]:
                        image_set["subfolder"] = subfolder_to_check
    
    # Sort by model_index to maintain consistent order
    image_set["images"].sort(key=lambda x: x["model_index"])
    
    return jsonify(image_set)

@app.route('/api/export-csv', methods=['POST'])
def export_csv():
    """Export selected image names to CSV with timestamp"""
    from flask import request
    
    try:
        selected_images = request.json.get('selected_images', [])
    except Exception as e:
        print(f"Error parsing request JSON: {e}")
        return jsonify({"error": f"Invalid request: {str(e)}"}), 400
    
    if not selected_images:
        return jsonify({"error": "No images selected"}), 400
    
    # Extract unique image names
    image_names = set()
    for img_info in selected_images:
        image_name = img_info.get('imageName')
        if image_name:
            image_names.add(image_name)
    
    if not image_names:
        return jsonify({"error": "No valid image names to export"}), 400
    
    # Create CSV in memory
    buffer = BytesIO()
    writer = csv.writer(buffer)
    writer.writerow(['Image Name'])  # Header
    
    for image_name in sorted(image_names):
        writer.writerow([image_name])
    
    buffer.seek(0)
    
    # Generate filename with timestamp (hour:minute)
    timestamp = datetime.now().strftime('%H-%M')
    filename = f'selected_images_{timestamp}.csv'
    
    return send_file(
        buffer,
        mimetype='text/csv',
        as_attachment=True,
        download_name=filename
    )

def extract_image_number(image_name):
    """Extract number from image name (e.g., 'image_0001.jpg' -> '0001')"""
    # Try to find numbers in the image name
    numbers = re.findall(r'\d+', image_name)
    if numbers:
        # Return the longest number sequence (likely the image number)
        return max(numbers, key=len)
    return "0000"  # Default if no number found

@app.route('/api/download-images', methods=['POST'])
def download_images():
    """Download selected images as high quality PDF files (preserves original resolution) to a zip.
    Uses PNG format (lossless) and preserves maximum quality without unnecessary resizing."""
    from flask import request
    
    try:
        selected_images = request.json.get('selected_images', [])
    except Exception as e:
        print(f"Error parsing request JSON: {e}")
        return jsonify({"error": f"Invalid request: {str(e)}"}), 400
    
    if not selected_images:
        return jsonify({"error": "No images selected"}), 400
    
    print(f"Received {len(selected_images)} selected images for download")
    
    # Create zip file in memory
    zip_buffer = BytesIO()
    
    # High quality DPI setting (300 DPI for print quality)
    DPI = 300
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        session = requests.Session()
        
        for img_info in selected_images:
            set_id = img_info.get('setId')
            image_name = img_info.get('imageName')
            model_index = img_info.get('modelIndex')
            model_label = img_info.get('modelLabel')
            subfolder = img_info.get('subfolder')  # Get subfolder for HPSV2
            
            if not set_id or not image_name or model_index is None or not model_label:
                print(f"Skipping invalid image info: {img_info}")
                continue
            
            # Get model configuration
            models = MODEL_SETS[set_id]["models"]
            model = models.get(model_index)
            if not model:
                print(f"Skipping invalid model index {model_index} for set {set_id}")
                continue
            
            # Check if model has nested subfolders (e.g., HPSV2 sets)
            has_subfolders = model.get('has_subfolders', False)
            response = None
            url = None
            
            if has_subfolders:
                # For models with nested subfolders, we need to find the correct subfolder
                if subfolder:
                    # Subfolder is provided, use it directly
                    url = get_image_url(model_index, image_name, model_set=set_id, subfolder=subfolder)
                    response = session.get(url, timeout=15)
                    
                    # If the provided subfolder doesn't work, try to find it
                    if response.status_code != 200:
                        print(f"Warning: Image not found in provided subfolder '{subfolder}' for {image_name}. "
                              f"Searching all subfolders...")
                        subfolder = None  # Reset to search all subfolders
                
                if not subfolder or (response and response.status_code != 200):
                    # Try all subfolders to find the image
                    print(f"Searching for image {image_name} (model {model_label}) in all subfolders...")
                    found = False
                    for subfolder_to_try in HPSV2_SUBFOLDERS:
                        test_url = get_image_url(model_index, image_name, model_set=set_id, subfolder=subfolder_to_try)
                        test_response = session.get(test_url, timeout=15)
                        if test_response.status_code == 200:
                            subfolder = subfolder_to_try
                            url = test_url
                            response = test_response
                            found = True
                            print(f"Found image in subfolder: {subfolder}")
                            break
                    
                    if not found:
                        print(f"Failed to find image {image_name} in any subfolder for model {model_label}")
                        continue
            else:
                # For models without subfolders, use standard URL
                url = get_image_url(model_index, image_name, model_set=set_id, subfolder=None)
                response = session.get(url, timeout=15)
            
            try:
                if response and response.status_code == 200:
                    # Open image and preserve maximum quality
                    img_data = BytesIO(response.content)
                    img = PILImage.open(img_data)
                    
                    # Convert to RGB if needed (preserve quality)
                    if img.mode != 'RGB':
                        img = img.convert('RGB')
                    
                    # Get original dimensions
                    width, height = img.size
                    
                    # Preserve original resolution - don't upscale, only downscale if too large
                    # Maximum dimension for PDF (to avoid huge files) - 4000px at 300 DPI = ~13 inches
                    max_dimension = 4000
                    original_max_dim = max(width, height)
                    
                    # Only resize if image is larger than max_dimension
                    if original_max_dim > max_dimension:
                        # Downscale proportionally to fit within max_dimension
                        scale_factor = max_dimension / original_max_dim
                        new_width = int(width * scale_factor)
                        new_height = int(height * scale_factor)
                        # Use LANCZOS for highest quality downscaling
                        img = img.resize((new_width, new_height), PILImage.Resampling.LANCZOS)
                        width, height = img.size
                    
                    # Crop to square (center crop) if needed
                    if width != height:
                        if width > height:
                            # Landscape: crop width
                            left = (width - height) // 2
                            right = left + height
                            img = img.crop((left, 0, right, height))
                            width = height
                        else:
                            # Portrait: crop height
                            top = (height - width) // 2
                            bottom = top + width
                            img = img.crop((0, top, width, bottom))
                            height = width
                    
                    # Extract image number from image name
                    image_number = extract_image_number(image_name)
                    
                    # Create filename: ImageNumber_ModelName.pdf
                    # Sanitize model label for filename (remove special chars)
                    safe_model_label = re.sub(r'[^\w\s-]', '', model_label).strip()
                    safe_model_label = re.sub(r'[-\s]+', '_', safe_model_label)
                    filename = f"{image_number}_{safe_model_label}.pdf"
                    
                    # Create PDF with the image using maximum quality settings
                    pdf_bytes = BytesIO()
                    
                    # Save image as PNG for lossless quality (no compression artifacts)
                    img_temp = BytesIO()
                    # PNG is lossless by default, optimize=False ensures fastest save
                    img.save(img_temp, format='PNG', optimize=False)
                    img_temp.seek(0)
                    
                    # Convert pixels to points for ReportLab
                    # ReportLab uses points (1 point = 1/72 inch)
                    # For 300 DPI: 1 pixel = 72/300 points
                    points_per_pixel = 72.0 / DPI
                    page_width_points = width * points_per_pixel
                    page_height_points = height * points_per_pixel
                    page_size_points = (page_width_points, page_height_points)
                    
                    # Create PDF canvas with proper page size
                    pdf_canvas = canvas.Canvas(
                        pdf_bytes, 
                        pagesize=page_size_points
                    )
                    
                    # Draw image at full resolution
                    # ReportLab will embed the image at its native resolution
                    img_reader = ImageReader(img_temp)
                    pdf_canvas.drawImage(
                        img_reader, 
                        0, 0, 
                        width=page_width_points, 
                        height=page_height_points,
                        preserveAspectRatio=False,  # We already cropped to square
                        mask='auto'
                    )
                    pdf_canvas.save()
                    pdf_bytes.seek(0)
                    
                    # Add to zip in "selected" folder
                    zip_path = f"selected/{filename}"
                    zip_file.writestr(zip_path, pdf_bytes.read())
                    
                    print(f"Added {zip_path} to zip (size: {width}x{height}px at {DPI} DPI)")
                else:
                    print(f"Failed to download {url} (status: {response.status_code})")
            except Exception as e:
                print(f"Error processing image {image_name} with model {model_label}: {e}")
                import traceback
                traceback.print_exc()
                continue
    
    zip_buffer.seek(0)
    
    # Generate filename with timestamp
    timestamp = datetime.now().strftime('%H-%M')
    zip_filename = f'selected_images_{timestamp}.zip'
    
    return send_file(
        zip_buffer,
        mimetype='application/zip',
        as_attachment=True,
        download_name=zip_filename
    )

if __name__ == '__main__':
    port = 5001  # Changed to 5001 to avoid port conflicts
    print(f"🚀 Starting Flask app...")
    print(f"📊 Total images: {len(metadata)}")
    print(f"🎯 Model Sets:")
    for set_id, set_info in MODEL_SETS.items():
        print(f"   Set {set_id}: {set_info['name']} ({len(set_info['models'])} models)")
    print(f"🌐 Open http://127.0.0.1:{port} in your browser")
    app.run(debug=True, port=port)

