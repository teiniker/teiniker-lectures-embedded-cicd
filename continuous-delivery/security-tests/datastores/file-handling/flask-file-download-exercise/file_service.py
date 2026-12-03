import os
from http import HTTPStatus
from flask import Flask, send_file, jsonify

app = Flask(__name__)

@app.route('/<path:filename>', methods=['GET'])
def download_file(filename):
    try:
        # The directory where the files are located
        directory = os.path.join(os.path.dirname(os.path.abspath(__file__)),'images')
        file_path = os.path.join(directory, filename)
        print(f"Serving file: {file_path}")
        return send_file(file_path, as_attachment=True)
    except FileNotFoundError:
        return jsonify({'error': 'File not found!'}), HTTPStatus.NOT_FOUND
    except PermissionError:
        return jsonify({'error': 'Permission denied!'}), HTTPStatus.FORBIDDEN

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
