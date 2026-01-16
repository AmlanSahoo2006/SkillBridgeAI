import os
from flask import Flask, request, jsonify, render_template
from werkzeug.utils import secure_filename
from google import genai
from google.genai import types
from PIL import Image
from io import BytesIO
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# --- Flask & File Configuration ---
app = Flask(__name__)
# IMPORTANT: Set a secret key for session management (required for flash messages/security)
app.config['SECRET_KEY'] = 'your_strong_secret_key_here' 
app.config['UPLOAD_FOLDER'] = 'uploaded_files'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # Max 16MB file size

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'html', 'css', 'py', 'js'}

# Create the upload directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# --- Gemini API Client Initialization ---
try:
    client = genai.Client()
except Exception as e:
    print(f"Error initializing Gemini Client: {e}")
    # Exit or handle error gracefully if key is missing
    # In a real app, use a more robust error handling mechanism
    client = None

# --- Helper Functions ---

def allowed_file(filename):
    """Check if the file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def generate_pitch(prompt: str):
    """Feature 3: Project Elevator Pitch Generator (Text Generation)"""
    model = "gemini-2.5-flash"
    
    # Use a strong system instruction to guide the model's tone and output format
    system_instruction = (
        "You are an expert startup pitch writer. The user will provide details about their project. "
        "Your goal is to transform this information into a compelling, clear, 3-sentence project pitch, "
        "formatted in Markdown. Do not include any text before or after the pitch."
    )
    
    try:
        response = client.models.generate_content(
            model=model,
            contents=[prompt],
            config=types.GenerateContentConfig(
                system_instruction=system_instruction
            )
        )
        return response.text
    except Exception as e:
        return f"Error generating pitch: {e}"

def analyze_multimodal(text_description: str, file_path: str):
    """
    Feature 2: Code/Wireframe Analysis (Multimodality - Vision/Text)
    Analyzes an image (wireframe/code screenshot) or code file + text description.
    """
    model = "gemini-2.5-flash"
    
    # Prepare contents list
    contents = [
        "You are the SkillBridge AI Analyst. Analyze the following project description and attached file (code or image). "
        "Suggest 3-5 specific, complementary technical or design skills that are clearly needed to advance this project. "
        "Format the output as a Markdown list of required skills and a brief justification for each.",
        f"Project Description: {text_description}"
    ]
    
    # 1. Handle Image File (Multimodal Vision)
    if file_path.endswith(('.png', 'jpg', 'jpeg')):
        # Open and append the image to the contents list
        img = Image.open(file_path)
        contents.append(img)
    
    # 2. Handle Code File (Multimodal Text)
    elif file_path.endswith(('.html', 'css', 'py', 'js')):
        with open(file_path, 'r', encoding='utf-8') as f:
            code_content = f.read()
        contents.append(f"\n---\nAttached Code:\n{code_content}\n---")
    
    try:
        response = client.models.generate_content(model=model, contents=contents)
        return response.text
    except Exception as e:
        return f"Error analyzing multimodal content: {e}"

def debug_code_with_gemini(image_file_bytes):
    """
    Feature 1: Code Debugger (Multimodal Vision)
    Sends the code error image to the Gemini model for analysis and correction.
    """
    if not client:
        return "Error: Gemini API client not initialized. Check your GEMINI_API_KEY."

    try:
        # Load the image from bytes using PIL
        img = Image.open(BytesIO(image_file_bytes))
        
        # Craft a precise, multi-modal prompt to get a structured fix
        prompt = (
            "Analyze the code and error message shown in the image below. "
            "1. Identify the programming language. "
            "2. Explain the root cause of the error clearly and concisely. "
            "3. Provide the complete, corrected code block using markdown for syntax highlighting. "
            "4. Only provide the corrected code if a clear fix is possible."
        )

        # Call the model
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=[img, prompt],
            config=types.GenerateContentConfig(
                tools=[types.Tool(code_execution=types.ToolCodeExecution)]
            )
        )
        return response.text
        
    except Exception as e:
        return f"An error occurred during Gemini processing: {e}"


# --- Flask Routes ---

@app.route('/')
def index():
    """Renders the main page."""
    return render_template('index.html')

@app.route('/api/analyze', methods=['POST'])
def handle_analysis():
    """Handles pitch generation, multimodal analysis, and code debugging."""
    if client is None:
        return jsonify({"error": "Gemini API Client failed to initialize. Check GEMINI_API_KEY."}), 500

    analysis_type = request.form.get('analysis_type')
    text_input = request.form.get('text_input', '')
    
    # --- Feature 3: Project Elevator Pitch Generator ---
    if analysis_type == 'pitch':
        if not text_input:
            return jsonify({"error": "Text input is required for pitch generation."}), 400
        
        result = generate_pitch(text_input)
        return jsonify({"success": True, "result": result})

    # --- Feature 2: Code/Wireframe Analysis (Multimodality) ---
    elif analysis_type == 'multimodal':
        # Check for file upload
        if 'file_upload' not in request.files:
            # Allow analysis with just text if no file is present
            if text_input:
                result = analyze_multimodal(text_input, file_path="")
                return jsonify({"success": True, "result": result})
            else:
                return jsonify({"error": "File or text description is required for multimodal analysis."}), 400

        file = request.files['file_upload']
        
        if file.filename == '' or not allowed_file(file.filename):
            return jsonify({"error": "Invalid or no file selected. Allowed types: Images, .py, .js, .html, .css"}), 400

        # Securely save the file
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)

        # Call the multimodal analysis function
        result = analyze_multimodal(text_input, file_path)
        
        # Clean up the file after analysis
        os.remove(file_path)

        return jsonify({"success": True, "result": result})
    
    # --- Feature 1: Code Debugger (Multimodal Vision) ---
    elif analysis_type == 'debug':
        if 'file_upload' not in request.files:
            return jsonify({"error": "Image file is required for code debugging."}), 400

        file = request.files['file_upload']
        
        if file.filename == '' or not file.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            return jsonify({"error": "Invalid or no image selected. Please upload a PNG, JPG, or JPEG image."}), 400

        # Read the file data into memory
        image_bytes = file.read()
        
        # Get the debugging solution from Gemini
        result = debug_code_with_gemini(image_bytes)
        
        return jsonify({"success": True, "result": result})
    
    return jsonify({"error": "Invalid analysis type specified."}), 400

# --- Run the App ---
if __name__ == '__main__':
    # Ensure the API key is set before running
    if not os.getenv('GEMINI_API_KEY'):
        print("FATAL ERROR: The GEMINI_API_KEY environment variable is not set.")
        print("Please set it before running the application.")
    else:
        # Debug=True is useful for development but should be False in production
        print("Flask app running. Navigate to http://127.0.0.1:5000/")
        app.run(debug=True)