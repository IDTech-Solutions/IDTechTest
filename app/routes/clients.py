import re
from flask import Blueprint, jsonify, request
from app import db
from app.models import Client, Asset

clients_bp = Blueprint('clients', __name__, url_prefix='/api')

EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def _sanitize_str(value, max_length=200):
    if not isinstance(value, str):
        return None
    return value.strip()[:max_length]


@clients_bp.route('/clients', methods=['GET'])
def list_clients():
    clients = Client.query.order_by(Client.name).all()
    return jsonify({'clients': [c.to_dict() for c in clients]})


@clients_bp.route('/clients/<int:client_id>', methods=['GET'])
def get_client(client_id):
    client = Client.query.get_or_404(client_id)
    return jsonify(client.to_dict(include_assets=True))


@clients_bp.route('/clients', methods=['POST'])
def create_client():
    data = request.get_json()
    if not data or not data.get('name', '').strip():
        return jsonify({'error': 'Client name is required'}), 400

    email = _sanitize_str(data.get('contact_email'))
    if email and not EMAIL_RE.match(email):
        return jsonify({'error': 'Invalid email format'}), 400

    phone = _sanitize_str(data.get('phone'), 50)

    client = Client(
        name=data['name'].strip()[:200],
        contact_email=email,
        phone=phone,
    )
    db.session.add(client)
    db.session.commit()
    return jsonify(client.to_dict()), 201


@clients_bp.route('/clients/<int:client_id>', methods=['PUT'])
def update_client(client_id):
    client = Client.query.get_or_404(client_id)
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body must be JSON'}), 400

    if 'name' in data:
        name = _sanitize_str(data['name'])
        if not name:
            return jsonify({'error': 'name cannot be empty'}), 400
        client.name = name
    if 'contact_email' in data:
        email = _sanitize_str(data['contact_email'])
        if email and not EMAIL_RE.match(email):
            return jsonify({'error': 'Invalid email format'}), 400
        client.contact_email = email
    if 'phone' in data:
        client.phone = _sanitize_str(data['phone'], 50)

    db.session.commit()
    return jsonify(client.to_dict())


@clients_bp.route('/clients/<int:client_id>', methods=['DELETE'])
def delete_client(client_id):
    client = Client.query.get_or_404(client_id)

    if Asset.query.filter_by(client_id=client_id).first():
        return jsonify({'error': 'Cannot delete client with associated assets'}), 409

    db.session.delete(client)
    db.session.commit()
    return jsonify({'message': 'Client deleted'}), 200
