# Image Comparison Web App

A Flask web application for comparing 4 model images side by side and exporting selected sets to PDF.

## Features

- 🖼️ Display 4 images side by side (one from each model)
- ⌨️ Navigate with arrow keys (← → or ↑ ↓)
- ☑️ Select/deselect image sets for PDF export
- 📄 Export selected image sets to PDF with model names
- 🎯 Select All / Deselect All buttons

## Setup

1. **Create and activate virtual environment** (if not already done):
```bash
python3 -m venv venv
source venv/bin/activate  # On macOS/Linux
# OR
.\venv\Scripts\activate  # On Windows
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Make sure `metadata.json` is in the same directory**

4. **Run the Flask app**:
```bash
python app.py
```

**Note**: You can also use the convenience script:
```bash
source activate.sh  # Activates venv and shows instructions
python app.py
```

5. **Open your browser and go to**:
```
http://127.0.0.1:5001
```

## Usage

1. **Navigate**: Use arrow keys (← → or ↑ ↓) or click Previous/Next buttons
2. **Select**: Check the checkbox below each image set to mark it for export
3. **Select All/Deselect All**: Use the buttons at the top to quickly select/deselect all sets
4. **Export**: Click "Export Selected to PDF" to generate and download a PDF with all selected image sets

## Models

The app compares images from 4 models:
- Ours + 25-75
- SDXL Base
- SDXL DPO + 25-75
- SDXL DPO + fifa-5k

Images are loaded from HuggingFace: https://huggingface.co/datasets/quangngcs/drdpo-qual

