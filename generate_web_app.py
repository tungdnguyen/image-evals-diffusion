#!/usr/bin/env python3
"""
Generate a standalone HTML web app for comparing 4 model images side by side.
"""

import json

# Load metadata
with open('metadata.json', 'r') as f:
    metadata = json.load(f)

# Default base URL for models that don't specify one
DEFAULT_HF_BASE_URL = "https://huggingface.co/datasets/quangngcs/drdpo-qual/resolve/main"

# SD1.5 models base URL
SD15_HF_BASE_URL = "https://huggingface.co/datasets/quangngcs/drdpo-ai-judgement-sd15/resolve/main"

# Model configurations
# Each model can specify its own base_url, or it will use the default
MODELS = {
    0: {
        "label": "Ours + 25-75", 
        "folder": "ours_25_75",
        "base_url": DEFAULT_HF_BASE_URL
    },
    1: {
        "label": "SDXL Base", 
        "folder": "sdxl_base",
        "base_url": DEFAULT_HF_BASE_URL
    },
    2: {
        "label": "SDXL DPO + 25-75", 
        "folder": "sdxl_dpo_25_75",
        "base_url": DEFAULT_HF_BASE_URL
    },
    3: {
        "label": "SDXL DPO + fifa-5k", 
        "folder": "sdxl_dpo_fifa5k",
        "base_url": DEFAULT_HF_BASE_URL
    },
    4: {
        "label": "SD1.5 Ours + 25-75", 
        "folder": "ours_25_75",
        "base_url": SD15_HF_BASE_URL
    },
    5: {
        "label": "SD1.5 Base", 
        "folder": "sd15_base",
        "base_url": SD15_HF_BASE_URL
    },
    6: {
        "label": "SD1.5 DPO 25-75", 
        "folder": "sd15_dpo_25_75",
        "base_url": SD15_HF_BASE_URL
    },
    7: {
        "label": "SD1.5 DPO Fifa 5k", 
        "folder": "sd15_dpo_fifa5k",
        "base_url": SD15_HF_BASE_URL
    },
}

# Configuration: Choose which models to display
# Examples:
#   [0, 1, 2, 3] - Display SDXL models
#   [4, 5, 6, 7] - Display SD1.5 models
#   [0, 1, 4, 5] - Mix of SDXL and SD1.5 models
#   [0, 1, 2] - Display only 3 models
DISPLAY_MODELS = [0, 1, 2, 3]  # Change this list to choose which models to display

# Validate that all display model indices exist
for model_idx in DISPLAY_MODELS:
    if model_idx not in MODELS:
        raise ValueError(f"Model index {model_idx} not found in MODELS dictionary")

# Escape JSON for embedding in HTML
metadata_json = json.dumps(metadata).replace('</script>', '<\\/script>')
models_json = json.dumps({k: v['label'] for k, v in MODELS.items()})
model_folders_json = json.dumps({k: v['folder'] for k, v in MODELS.items()})
model_base_urls_json = json.dumps({k: v.get('base_url', DEFAULT_HF_BASE_URL) for k, v in MODELS.items()})
display_models_json = json.dumps(DISPLAY_MODELS)
num_models = len(DISPLAY_MODELS)

html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Image Comparison Tool - {num_models} Models</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            min-height: 100vh;
        }}
        
        .container {{
            max-width: 1600px;
            margin: 0 auto;
            background: white;
            border-radius: 15px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
            padding: 30px;
        }}
        
        .header {{
            text-align: center;
            margin-bottom: 30px;
            padding-bottom: 20px;
            border-bottom: 3px solid #667eea;
        }}
        
        .header h1 {{
            color: #333;
            font-size: 32px;
            margin-bottom: 10px;
        }}
        
        .header p {{
            color: #666;
            font-size: 16px;
        }}
        
        .prompt-section {{
            background: #f8f9fa;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 25px;
            border-left: 5px solid #667eea;
        }}
        
        .prompt-section strong {{
            color: #667eea;
            font-size: 14px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        
        .prompt-text {{
            font-size: 18px;
            color: #333;
            margin-top: 10px;
            line-height: 1.6;
        }}
        
        .images-container {{
            display: grid;
            grid-template-columns: repeat({num_models}, 1fr);
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .image-card {{
            background: #fff;
            border-radius: 10px;
            padding: 15px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            transition: transform 0.2s, box-shadow 0.2s;
            border: 2px solid #e0e0e0;
        }}
        
        .image-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 8px 15px rgba(0,0,0,0.2);
        }}
        
        .model-label {{
            text-align: center;
            font-weight: bold;
            color: #667eea;
            margin-bottom: 10px;
            font-size: 14px;
            padding: 8px;
            background: #f0f4ff;
            border-radius: 5px;
        }}
        
        .image-wrapper {{
            width: 100%;
            height: 350px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: #f8f9fa;
            border-radius: 8px;
            overflow: hidden;
            margin-bottom: 10px;
        }}
        
        .image-wrapper img {{
            max-width: 100%;
            max-height: 100%;
            object-fit: contain;
            border-radius: 5px;
        }}
        
        .image-name {{
            text-align: center;
            font-size: 12px;
            color: #666;
            margin-top: 8px;
            word-break: break-all;
        }}
        
        .controls {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-top: 30px;
            padding-top: 20px;
            border-top: 2px solid #e0e0e0;
        }}
        
        .nav-info {{
            font-size: 16px;
            color: #666;
            font-weight: 500;
        }}
        
        .nav-info strong {{
            color: #667eea;
        }}
        
        .button-group {{
            display: flex;
            gap: 10px;
        }}
        
        button {{
            padding: 12px 24px;
            font-size: 16px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-weight: 600;
            transition: all 0.3s;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }}
        
        .btn-nav {{
            background: #667eea;
            color: white;
        }}
        
        .btn-nav:hover {{
            background: #5568d3;
            transform: translateY(-2px);
            box-shadow: 0 6px 12px rgba(0,0,0,0.15);
        }}
        
        .btn-nav:disabled {{
            background: #ccc;
            cursor: not-allowed;
            transform: none;
        }}
        
        .btn-print {{
            background: #28a745;
            color: white;
        }}
        
        .btn-print:hover {{
            background: #218838;
            transform: translateY(-2px);
            box-shadow: 0 6px 12px rgba(0,0,0,0.15);
        }}
        
        .loading {{
            text-align: center;
            padding: 20px;
            color: #667eea;
            font-size: 16px;
        }}
        
        .error {{
            text-align: center;
            padding: 20px;
            color: #dc3545;
            background: #f8d7da;
            border-radius: 5px;
            margin: 10px 0;
        }}
        
        .keyboard-hint {{
            text-align: center;
            margin-top: 15px;
            color: #666;
            font-size: 14px;
        }}
        
        @media print {{
            body {{
                background: white;
                padding: 0;
            }}
            
            .container {{
                box-shadow: none;
                padding: 20px;
            }}
            
            .controls {{
                display: none;
            }}
            
            .header {{
                page-break-after: avoid;
            }}
            
            .images-container {{
                page-break-inside: avoid;
            }}
            
            .keyboard-hint {{
                display: none;
            }}
        }}
        
        @media (max-width: 1200px) {{
            .images-container {{
                grid-template-columns: repeat(2, 1fr);
            }}
        }}
        
        @media (max-width: 768px) {{
            .images-container {{
                grid-template-columns: 1fr;
            }}
            
            .controls {{
                flex-direction: column;
                gap: 15px;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🖼️ Image Comparison Tool</h1>
            <p>Compare {num_models} models side by side</p>
        </div>
        
        <div id="content">
            <div class="loading">Loading images...</div>
        </div>
        
        <div class="controls">
            <div class="nav-info">
                Image <strong id="current-index">1</strong> of <strong id="total-count">{len(metadata)}</strong>
            </div>
            <div class="button-group">
                <button class="btn-nav" id="btn-prev" onclick="previousImage()">← Previous</button>
                <button class="btn-print" onclick="printToPDF()">📄 Print to PDF</button>
                <button class="btn-nav" id="btn-next" onclick="nextImage()">Next →</button>
            </div>
        </div>
        <div class="keyboard-hint">
            💡 Use <strong>Arrow Keys</strong> to navigate (← → or ↑ ↓)
        </div>
    </div>
    
    <script>
        const imageData = {metadata_json};
        const models = {models_json};
        const modelBaseUrls = {model_base_urls_json};
        const modelFolders = {model_folders_json};
        const displayModels = {display_models_json};
        
        let currentIndex = 0;
        
        function getImageUrl(modelIndex, imageName) {{
            const folder = modelFolders[modelIndex];
            const baseUrl = modelBaseUrls[modelIndex];
            return baseUrl + '/' + folder + '/' + imageName;
        }}
        
        function loadImage(imgElement, url) {{
            return new Promise((resolve, reject) => {{
                imgElement.onload = () => resolve();
                imgElement.onerror = () => {{
                    imgElement.src = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjIwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMjAwIiBoZWlnaHQ9IjIwMCIgZmlsbD0iI2RkZCIvPjx0ZXh0IHg9IjUwJSIgeT0iNTAlIiBmb250LWZhbWlseT0iQXJpYWwiIGZvbnQtc2l6ZT0iMTQiIGZpbGw9IiM5OTkiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGR5PSIuM2VtIj5FcnJvciBMb2FkaW5nPC90ZXh0Pjwvc3ZnPg==';
                    reject(new Error('Failed to load image'));
                }};
                imgElement.src = url;
            }});
        }}
        
        function updateButtons() {{
            document.getElementById('btn-prev').disabled = currentIndex === 0;
            document.getElementById('btn-next').disabled = currentIndex === imageData.length - 1;
        }}
        
        function renderImageSet(index) {{
            if (index < 0 || index >= imageData.length) return;
            
            currentIndex = index;
            const item = imageData[index];
            const contentDiv = document.getElementById('content');
            
            // Update navigation info
            document.getElementById('current-index').textContent = index + 1;
            document.getElementById('total-count').textContent = imageData.length;
            updateButtons();
            
            // Create prompt section (only if prompt exists)
            let html = '';
            if (item.prompt) {{
                html = '<div class="prompt-section">' +
                    '<strong>Prompt:</strong>' +
                    '<div class="prompt-text">' + escapeHtml(item.prompt) + '</div>' +
                    '</div>';
            }}
            html += '<div class="images-container">';
            
            // Create image cards for each model
            displayModels.forEach((modelIndex, displayIndex) => {{
                const modelLabel = models[modelIndex];
                const imageUrl = getImageUrl(modelIndex, item.image_name);
                
                html += '<div class="image-card">' +
                    '<div class="model-label">' + escapeHtml(modelLabel) + '</div>' +
                    '<div class="image-wrapper">' +
                    '<img id="img-' + displayIndex + '" alt="' + escapeHtml(item.image_name) + '" loading="lazy" />' +
                    '</div>' +
                    '<div class="image-name">' + escapeHtml(item.image_name) + '</div>' +
                    '</div>';
            }});
            
            html += '</div>';
            contentDiv.innerHTML = html;
            
            // Load all images
            const loadPromises = [];
            displayModels.forEach((modelIndex, displayIndex) => {{
                const imgElement = document.getElementById('img-' + displayIndex);
                const imageUrl = getImageUrl(modelIndex, item.image_name);
                loadPromises.push(loadImage(imgElement, imageUrl).catch(err => {{
                    console.error('Failed to load image for model ' + modelIndex + ':', err);
                }}));
            }});
            
            Promise.all(loadPromises).then(() => {{
                console.log('All images loaded for index', index);
            }});
        }}
        
        function escapeHtml(text) {{
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }}
        
        function nextImage() {{
            if (currentIndex < imageData.length - 1) {{
                renderImageSet(currentIndex + 1);
            }}
        }}
        
        function previousImage() {{
            if (currentIndex > 0) {{
                renderImageSet(currentIndex - 1);
            }}
        }}
        
        function printToPDF() {{
            window.print();
        }}
        
        // Keyboard navigation
        document.addEventListener('keydown', (e) => {{
            if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {{
                e.preventDefault();
                nextImage();
            }} else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {{
                e.preventDefault();
                previousImage();
            }}
        }});
        
        // Initialize with first image
        renderImageSet(0);
    </script>
</body>
</html>
"""

# Write the HTML file
with open('image_comparison_tool.html', 'w', encoding='utf-8') as f:
    f.write(html_content)

print(f"✅ Web app generated successfully!")
print(f"📁 File: image_comparison_tool.html")
print(f"📊 Total images: {len(metadata)}")
print(f"🎯 Displaying {num_models} models: {', '.join([MODELS[i]['label'] for i in DISPLAY_MODELS])}")
print(f"\n💡 Open 'image_comparison_tool.html' in your browser to use the tool!")
print(f"💡 To change which models are displayed, edit DISPLAY_MODELS in generate_web_app.py")

