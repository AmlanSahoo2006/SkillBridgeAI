import google.generativeai as genai
import os
from dotenv import load_dotenv
from PIL import Image

# ----------------------------------------
# CONFIGURE GEMINI API
# ----------------------------------------
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

# Debug: Check if API key is loaded
if not api_key:
    print("ERROR: GEMINI_API_KEY not found in .env file!")
    print("Create a .env file with: GEMINI_API_KEY=your_key_here")
    exit(1)

print(f"✓ API Key loaded: {api_key[:10]}...")
genai.configure(api_key=api_key)

model = genai.GenerativeModel("gemini-2.5-flash")

# ----------------------------------------
# FUNCTION TO SOLVE MATH FROM IMAGE
# ----------------------------------------
def solve_math_from_image(image_path):
    try:
        if not os.path.exists(image_path):
            print(f"Error: File not found: {image_path}")
            return
        
        print(f"✓ Image found: {image_path}")
        img = Image.open(image_path)
        print(f"✓ Image loaded: {img.size}")

        prompt = """
        You are a mathematics expert. 
        Read the problem in the image and provide a clear, step-by-step solution.
        Show all formulas and reasoning.
        """

        print("⏳ Sending to Gemini API...")
        response = model.generate_content([prompt, img])

        print("\n--- SOLUTION ---\n")
        print(response.text)
    except Exception as e:
        print(f"Error: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()


# ----------------------------------------
# TEST THE FUNCTION
# ----------------------------------------
image_path = "question1.jpeg"
print(f"Checking image path: {image_path}")
if not os.path.exists(image_path):
    print(f"❌ Image not found at {image_path}")
    print("Please provide a valid image path or check if the file exists.")
else:
    solve_math_from_image(image_path)
