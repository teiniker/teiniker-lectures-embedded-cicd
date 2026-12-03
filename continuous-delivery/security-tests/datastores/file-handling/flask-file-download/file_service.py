from http import HTTPStatus
from flask import Flask, send_from_directory, jsonify
from werkzeug.exceptions import NotFound

app = Flask(__name__)

@app.route('/<path:filename>', methods=['GET'])
def download_file(filename):
    try:
        # The directory where the files are located
        directory = 'images'
        print(f"Serving file: {filename} from directory: {directory}")
        return send_from_directory(directory, filename, as_attachment=True)
    except NotFound:
        return jsonify({'error': 'File not found!'}), HTTPStatus.NOT_FOUND
    except PermissionError:
        return jsonify({'error': 'Permission denied!'}), HTTPStatus.FORBIDDEN

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
