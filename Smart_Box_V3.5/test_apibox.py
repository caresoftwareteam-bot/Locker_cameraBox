from flask import Flask, request, jsonify
from rtugui1 import apibox
import minimalmodbus
import serial

app = Flask(__name__)
rtu = apibox()

@app.route('/api/v1/lockers/connect', methods=['POST'])
def get_connect():
    try:
        data = request.get_json(force=True)

        # ตรวจสอบว่า JSON มี key 'port' หรือไม่
        port = data.get('port')
        if not port:
            return jsonify({'error': 'Missing "port" in request JSON'}), 400

        print(f"Received port: {port}")
        rtu.connectbox(port)

        response = {
            "status": rtu.dataconnect
        }
        return jsonify(response)

    except Exception as e:
        app.logger.error(f"Error in /lockers/connect: {e}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True)
