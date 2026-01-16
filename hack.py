import os
from flask import Flask, render_template, request
from PIL import Image
from io import BytesIO
from google import genai
from google.genai import types
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# --- Configuration ---
app = Flask(__name__)

# Initialize the Gemini client. It automatically uses the GEMINI_API_KEY 
# loaded from the .env file into the environment by load_dotenv().
try:
    client = genai.Client()
    print("Gemini client initialized successfully.")
except Exception as e:
    print(f"Error initializing Gemini client: {e}")
    client = None

# --- Gemini Interaction Function ---
def debug_code_with_gemini(image_file_bytes):
    """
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
            # Use the tool for reliable code execution and analysis
            config=types.GenerateContentConfig(
                 tools=[types.Tool(code_execution=types.ToolCodeExecution)]
            )
        )
        return response.text
        
    except Exception as e:
        return f"An error occurred during Gemini processing: {e}"

# --- FLASK ROUTES ---

@app.route('/', methods=['GET', 'POST'])
def upload_file():
    solution = None
    if request.method == 'POST':
        # Basic file validation
        if 'file' not in request.files or request.files['file'].filename == '':
            return render_template('index.html', solution="No file selected.")
        
        file = request.files['file']
        
        if file:
            # Read the file data into memory
            image_bytes = file.read()
            
            # Get the debugging solution from Gemini
            solution = debug_code_with_gemini(image_bytes)
            
    return render_template('index.html', solution=solution)

if __name__ == '__main__':
    # Ensure you are running this in a development environment for safety
    app.run(debug=True)