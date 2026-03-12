from flask import Flask, jsonify
from Rfidclass import  reader_threads, tags_lock, shared_tags, init_readers
app = Flask(__name__)

@app.route('/scan', methods=['POST'])
def scan_once():
    if not reader_threads:
        try:
            init_readers()
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    with tags_lock:
        tags = list(shared_tags)
        shared_tags.clear()

    if tags:
        return jsonify({"tags": tags}), 200
    else:
        return jsonify({"error": "No tags"}), 404

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
