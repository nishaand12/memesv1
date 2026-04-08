from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import openai
import requests
import json
import os
import time
from datetime import datetime
import re
from urllib.parse import quote

app = Flask(__name__)
app.secret_key= "your-secret-key"

MEME_FILE = "selected_memes.json"

# OpenAI API key (replace with your actual key)
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
INSTAGRAM_ACCOUNT_ID = os.environ.get('INSTAGRAM_ACCOUNT_ID')
ACCESS_TOKEN = os.environ.get('ACCESS_TOKEN')

def get_meme_templates():
    """Fetch a list of meme templates from the Memegen API."""
    response = requests.get("https://api.memegen.link/templates/")
    if response.status_code == 200:
        templates = response.json()
        return {t['id']: t['name'] for t in templates}
    return {}

def generate_captions(topic):
    """Generate meme captions using OpenAI."""
    client = openai.Client(api_key=OPENAI_API_KEY)
    templates = get_meme_templates()
    valid_templates_list = [f"{tid} ({name})" for tid, name in templates.items()]
    valid_templates_str = ", ".join(valid_templates_list)

    prompt = (
        f"Generate 15 funny and sarcastic meme captions about {topic} as a JSON array. "
        "Each item in the array must be a JSON object with exactly three keys: 'template_id', 'top_text', and 'bottom_text'. "
        "Use available soccer-related templates. The 'template_id' must be one of the following valid template IDs: "
        f"[{valid_templates_str}]. "
        "Both 'top_text' and 'bottom_text' should be 50 characters or less and omit any punctuation. "
        "Output only the JSON array without any markdown formatting or additional text."
    )

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a sarcastic and witty comedian AI that creates funny soccer memes."},
            {"role": "user", "content": prompt}
        ]
    )

    raw_content = response.choices[0].message.content.strip()
    try:
        json_response = json.loads(raw_content)
    except json.JSONDecodeError:
        return []
    
    return json_response

def create_meme(template, top_text, bottom_text):
    """Generate a meme URL using the Memegen API."""
    return f"https://api.memegen.link/images/{template}/{top_text}/{bottom_text}.jpg".replace(' ', '_')

def save_selected_memes(selected_memes):
    # Save selected memes to a JSON file
    with open(MEME_FILE, "w") as f:
        json.dump(selected_memes, f, indent=4)

def get_selected_memes():
    #Retrieve selected memes from the JSON file
    if os.path.exists(MEME_FILE):
        with open(MEME_FILE, "r") as f:
            return json.load(f)
    return []

def archive_memes():
    try:
        # Read current selected memes
        try:
            with open('selected_memes.json', 'r') as f:
                selected_memes = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            selected_memes = []

        if not selected_memes:
            return False, "No memes to archive"

        # Read existing archive
        try:
            with open('meme_archive.json', 'r') as f:
                archived_memes = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            archived_memes = []

        # Add timestamp to current batch
        archive_entry = {
            "timestamp": datetime.now().isoformat(),
            "memes": selected_memes
        }
        
        archived_memes.append(archive_entry)

        # Save to archive
        with open('meme_archive.json', 'w') as f:
            json.dump(archived_memes, f, indent=4)

        # Clear selected memes
        with open('selected_memes.json', 'w') as f:
            json.dump([], f)

        return True, "Memes archived successfully"
    except Exception as e:
        return False, f"Error archiving memes: {str(e)}"

@app.route("/", methods=["GET", "POST"])
def index():
    memes = []
    selected_memes = get_selected_memes() #load previously selected memes

    if request.method == "POST":
        topic = request.form.get("topic")
        captions = generate_captions(topic)

        templates = get_meme_templates()
        for meme_obj in captions:
            template = meme_obj.get("template_id", "")
            top_text = meme_obj.get("top_text", "")
            bottom_text = meme_obj.get("bottom_text", "")
            if template in templates:
                memes.append(create_meme(template, top_text, bottom_text))

    return render_template("index.html", memes=memes, selected_memes=selected_memes)

@app.route("/save_selected", methods=["POST"])
def save_selected():
    """Save selected memes to a JSON file"""
    selected_memes = request.json.get("selected_memes", [])
    if not selected_memes:
        return jsonify({"message": "No memes selected."}), 400

    save_selected_memes(selected_memes)
    return jsonify({"message": "Selected memes saved successfully."}), 200

@app.route("/get_selected_memes", methods=["GET"])
def get_selected_memes_route():
    selected_memes = get_selected_memes()
    return jsonify(selected_memes), 200

@app.route("/reset")
def reset():
    """Reset the meme generator (clear the page)."""
    return redirect(url_for("index"))

@app.route("/upload_multiple", methods=["POST"])
def upload_multiple():
    """ Uploaded multiple selected memes to Instagram via the Graph API. """
    selected_memes = get_selected_memes()
    if not selected_memes:
        response_data = {"error": "No memes selected."}
        print("DEBUG: No memes selected.")
        return jsonify(response_data), 400
    
    child_container_ids = []
    caption = "Generated Memes for your pleasure"

    # Step 1: Create a media container for each selected image
    for meme_url in selected_memes:
        create_media_url = f'https://graph.facebook.com/v22.0/{INSTAGRAM_ACCOUNT_ID}/media'
        media_payload = {
            "image_url": meme_url, # must be publicly accessible url
            "is_carousel_item": "true", # This flag is required for carousel items
            "access_token": ACCESS_TOKEN
        }
        media_response = requests.post(create_media_url, data=media_payload)
        media_result = media_response.json()
        print(f"Media Upload Response for {meme_url}: {media_result}")  # Debugging statement

        if "id" not in media_result:
            response_data = {"error": "Failed to create media object", "details": media_result}
            print("DEBUG: Error creating media object.")
            return jsonify(response_data), 400

        child_container_ids.append(media_result['id'])

    if not child_container_ids:
        print("DEBUG: No child containers created.")
        return jsonify({"error": "No child containers created."}), 400
    
    # Step 2: Create a carousel container with the Children
    create_carousel_url = f"https://graph.facebook.com/v22.0/{INSTAGRAM_ACCOUNT_ID}/media"
    carousel_payload = {
        "media_type": "CAROUSEL", # Include so that the API knows this is a carousel container
        "children": ",".join(child_container_ids), #comma-separated list of container IDs
        "caption": caption,
        "access_token": ACCESS_TOKEN
    }
    print("DEBUG: Carousel Payload: ", carousel_payload)
    carousel_response = requests.post(create_carousel_url, data=carousel_payload)
    carousel_result = carousel_response.json()
    print(f"DEBUG: Carousel creation response: {carousel_result}")
    if "id" not in carousel_result:
        return jsonify({"error": "Failed to create carousel container", "details": carousel_result}), 400
    
    carousel_media_id = carousel_result["id"]

    # Step 3: Wait for media objects to be processed, then publish the carousel
    time.sleep(30) # Adjust this delay as needed

    # Step 2: Publish the media object
    publish_url = f'https://graph.facebook.com/v22.0/{INSTAGRAM_ACCOUNT_ID}/media_publish'
    publish_payload = {
        'creation_id': carousel_media_id,
        'access_token': ACCESS_TOKEN
    }

    publish_response = requests.post(publish_url, data=publish_payload)
    publish_result = publish_response.json()
    print(f"Carousel publish response: {publish_result}")  # Debugging statement

    if "id" in publish_result:
        response_data = {"message": "Meme posted successfully!", "post_id": publish_result["id"]}
        print("DEBUG: Image successfully uploaded and published.")
        return jsonify(response_data), 200
    else:
        response_data = {"error": "Failed to publish image", "details": publish_result}
        print("DEBUG: Failed to publish image.")
        return jsonify(response_data), 400

@app.route('/archive-memes', methods=['POST'])
def handle_archive():
    success, message = archive_memes()
    return jsonify({
        'success': success,
        'message': message
    })

def ensure_json_files():
    files = ['selected_memes.json', 'meme_archive.json']
    for file in files:
        try:
            with open(file, 'r') as f:
                json.load(f)
        except FileNotFoundError:
            with open(file, 'w') as f:
                json.dump([], f)
        except json.JSONDecodeError:
            with open(file, 'w') as f:
                json.dump([], f)

# Call this when your app starts
ensure_json_files()

def clean_meme_url(url: str) -> str:
    """
    Clean and properly encode meme URLs to handle special characters.
    """
    # First decode any existing URL encoding to prevent double-encoding
    decoded_url = url.replace('\\u2019', "'")  # Handle special apostrophe case
    
    # Split the URL into parts (before and after /images/)
    base_parts = decoded_url.split('/images/')
    if len(base_parts) != 2:
        return url  # Return original if not in expected format
        
    base_url = base_parts[0] + '/images/'
    path_parts = base_parts[1].split('/')
    
    # Clean and encode each path component
    cleaned_parts = []
    for part in path_parts:
        # Remove or replace problematic characters
        cleaned = part.replace("'", "")  # Remove apostrophes
        cleaned = cleaned.replace('"', '')  # Remove quotes
        cleaned = cleaned.replace('?', '')  # Remove question marks
        cleaned = re.sub(r'[^\w\-\.]', '_', cleaned)  # Replace other special chars with underscore
        cleaned_parts.append(cleaned)
    
    # Reconstruct the URL
    return base_url + '/'.join(cleaned_parts)

@app.route('/save-memes', methods=['POST'])
def save_memes():
    try:
        data = request.get_json()
        meme_urls = data.get('memes', [])
        
        # Clean URLs before saving
        cleaned_urls = [clean_meme_url(url) for url in meme_urls]
        
        with open('selected_memes.json', 'w') as f:
            json.dump(cleaned_urls, f, indent=4)
        
        return jsonify({'success': True, 'message': 'Memes saved successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/clean-urls', methods=['POST'])
def clean_existing_urls():
    """
    Clean all URLs in the selected_memes.json file.
    """
    try:
        # Read existing memes
        with open('selected_memes.json', 'r') as f:
            meme_urls = json.load(f)
        
        # Clean all URLs
        cleaned_urls = [clean_meme_url(url) for url in meme_urls]
        
        # Save cleaned URLs back to file
        with open('selected_memes.json', 'w') as f:
            json.dump(cleaned_urls, f, indent=4)
            
        return jsonify({
            'success': True,
            'message': 'URLs cleaned successfully',
            'cleaned_urls': cleaned_urls
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == "__main__":
    app.run(debug=True)
