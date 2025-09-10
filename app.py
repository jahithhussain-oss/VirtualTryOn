import os
from flask import Flask, request, jsonify, render_template, url_for
from werkzeug.utils import secure_filename

# --- AI Model Imports ---
from oot_diffusion.oot_diffusion.pipe.pipeline_ootdiffusion import OOTDiffusionPipeline
import torch
# from diffusers import DiffusionPipeline # No longer needed
from PIL import Image
# --- End AI Model Imports ---

app = Flask(__name__, template_folder='templates', static_folder='static')

# --- Configuration ---
UPLOAD_FOLDER = os.path.join('static', 'uploads')
DESIGN_FOLDER = os.path.join('static', 'designs')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Create static subdirectories if they don't exist
if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

# --- AI Model Loading ---
# This is a heavy operation and should be done only once when the app starts.
print("Loading OOTDiffusion model. This may take a while...")
device = "cuda" if torch.cuda.is_available() else "cpu"
pipeline = OOTDiffusionPipeline.from_pretrained(
    "levihsu/OOTDiffusion",
    torch_dtype=torch.float16,
    cache_dir="./model_cache" # Optional: cache model to a local dir
).to(device)
print(f"Model loaded successfully on device: {device}")
# --- End AI Model Loading ---

def run_ootdiffusion_tryon(model_image_path, garment_image_path, output_dir):
    """Runs the OOTDiffusion pipeline and returns the path to the generated image."""
    model_image = Image.open(model_image_path)
    garment_image = Image.open(garment_image_path)

    # Run the AI pipeline
    with torch.no_grad():
        output_image = pipeline(
            model_image=model_image,
            cloth_image=garment_image,
            seed=42,
            guidance_scale=2.0,
            num_inference_steps=20
        ).images[0]

    # Generate a unique filename for the output
    base_name = os.path.splitext(os.path.basename(model_image_path))[0]
    garment_name = os.path.splitext(os.path.basename(garment_image_path))[0]
    output_filename = f"{base_name}_{garment_name}_result.png"
    output_path = os.path.join(output_dir, output_filename)

    output_image.save(output_path)
    return output_path

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- Routes ---

@app.route('/')
def index():
    """Serves the main HTML page."""
    return render_template('index.html')

@app.route('/tryon', methods=['POST'])
def tryon():
    """Handles the virtual try-on request."""
    if 'person_image' not in request.files or 'garment_image' not in request.form:
        return jsonify({'error': 'Missing person image or garment image'}), 400

    person_file = request.files['person_image']
    garment_filename = request.form['garment_image']

    if person_file.filename == '':
        return jsonify({'error': 'No selected file for person image'}), 400

    if person_file and allowed_file(person_file.filename):
        # Save the user's uploaded image
        # Standardize the filename to prevent case-sensitivity issues
        original_filename = secure_filename(person_file.filename)
        person_filename = original_filename.lower()
        person_path = os.path.join(app.config['UPLOAD_FOLDER'], person_filename)
        person_file.save(person_path)

        # Get the path to the selected garment
        garment_path = os.path.join(DESIGN_FOLDER, os.path.basename(garment_filename))

        # --- AI Model Placeholder ---
        # In a real application, you would call your AI model here.
        # For example: result_path = run_virtual_tryon_model(person_path, garment_path)
        print(f"AI STUB: Processing {person_path} with {garment_path}")
        result_path = run_ootdiffusion_tryon(person_path, garment_path, app.config['UPLOAD_FOLDER'])
        # --- End AI Model Placeholder ---

        # Create a URL path that is relative to the 'static' folder.
        # os.path.relpath will correctly create a path like 'uploads\filename.jpg'
        # which we can then format for the web.
        # Use url_for for robust URL generation, which correctly handles the '/static/' prefix.
        relative_path_for_url_for = os.path.join('uploads', person_filename).replace('\\', '/')
        final_url = url_for('static', filename=relative_path_for_url_for)
        result_filename = os.path.basename(result_path)
        return jsonify({'result_url': url_for('static', filename=f'uploads/{result_filename}')})

    return jsonify({'error': 'File type not allowed'}), 400


if __name__ == '__main__':
    # Note: `debug=True` is for development. In production, use a proper WSGI server.
    app.run(debug=True, port=5001)