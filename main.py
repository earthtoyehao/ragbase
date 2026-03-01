from flask import Flask, render_template, send_from_directory, request, jsonify
import os
from werkzeug.utils import secure_filename
from llm_config import get_groq_response
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__, static_folder='static', static_url_path='')
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    if path != "" and os.path.exists(app.static_folder + '/' + path):
        return send_from_directory(app.static_folder, path)
    else:
        return render_template('index.html')

@app.route('/api/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    if file:
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        return jsonify({"message": f"File {filename} uploaded successfully"}), 201

@app.route('/api/documents', methods=['GET'])
def list_documents():
    files = []
    for filename in os.listdir(app.config['UPLOAD_FOLDER']):
        path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if os.path.isfile(path):
            stats = os.stat(path)
            files.append({
                "id": filename,
                "name": filename,
                "type": filename.split('.')[-1].upper() if '.' in filename else 'TXT',
                "size": f"{stats.st_size / 1024:.1f} KB",
                "status": "indexed",
                "chunks": 17, # Fixed for now or calculated
                "addedAt": "Just now"
            })
    return jsonify(files)

@app.route('/api/documents/<filename>', methods=['DELETE'])
def delete_document(filename):
    filename = secure_filename(filename)
    path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(path):
        os.remove(path)
        return jsonify({"message": f"File {filename} deleted successfully"}), 200
    else:
        return jsonify({"error": "File not found"}), 404

@app.route('/api/stats', methods=['GET'])
def get_stats():
    files = os.listdir(app.config['UPLOAD_FOLDER'])
    doc_count = len([f for f in files if os.path.isfile(os.path.join(app.config['UPLOAD_FOLDER'], f))])
    total_chunks = doc_count * 17
    
    return jsonify({
        "documents": str(doc_count),
        "indexed": str(doc_count),
        "chunks": str(total_chunks),
        "avg_chunks": "17"
    })

@app.route('/api/query', methods=['POST'])
def query():
    data = request.json
    prompt = data.get('prompt')
    if not prompt:
        return jsonify({"error": "No prompt provided"}), 400
    
    response = get_groq_response(prompt)
    return jsonify({"response": response})

import os

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
