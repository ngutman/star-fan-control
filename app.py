import hmac
import os
import re

from flask import Flask, jsonify, request
from control_fan import control_fan, control_fc980rs
from radio import RadioBusy, RadioError

app = Flask(__name__)


@app.before_request
def require_api_token():
    expected = os.environ.get('FAN_API_TOKEN', '')
    if not expected or not request.path.startswith('/control/'):
        return None
    auth = request.headers.get('Authorization', '')
    prefix = 'Bearer '
    if not auth.startswith(prefix) or not hmac.compare_digest(auth[len(prefix):], expected):
        return jsonify(error='Unauthorized'), 401
    return None


@app.route('/control/<fan_id>/<command>', methods=['GET', 'POST'])
def control(fan_id: str, command: str):
    if not re.fullmatch(r'[0-9]+', fan_id):
        return jsonify(error='Star 7 fan ID must be an integer from 0 to 31'), 400
    address = int(fan_id)
    control_fan(fan_id=address, command=command)
    return '<p>Done!</p>'


@app.route('/control/fc980rs/<prefix>/<command>', methods=['GET', 'POST'])
def control_new(prefix: str, command: str):
    control_fc980rs(prefix, command)
    return jsonify(status='transmitted', protocol='fc980rs', command=command)


@app.get('/health')
def health():
    # Liveness only: deliberately does not transmit or reset the shared radio.
    return jsonify(status='ok')


@app.errorhandler(ValueError)
def invalid_command(error):
    return jsonify(error=str(error)), 400


@app.errorhandler(RadioBusy)
def radio_busy(error):
    return jsonify(error=str(error)), 503, {'Retry-After': '2'}


@app.errorhandler(RadioError)
def radio_failed(error):
    app.logger.exception('Radio transmission failed')
    return jsonify(error=str(error)), 503
