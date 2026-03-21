import csv
import io
from flask import Blueprint, Response, jsonify, request
from app import db
from app.models import Asset, AuditLog, Client

assets_bp = Blueprint('assets', __name__, url_prefix='/api')

PER_PAGE = 10
VALID_ASSET_TYPES = {'workstation', 'server', 'network', 'peripheral'}
VALID_STATUSES = {'active', 'inactive', 'retired'}

def _sanitize_str(value, max_length=200):
    """Strip whitespace and truncate to max_length. Returns None for non-strings."""
    if not isinstance(value, str):
        return None
    return value.strip()[:max_length]

@assets_bp.route('/assets', methods=['GET'])
def list_assets():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    asset_type = request.args.get('type', '').strip()
    status = request.args.get('status', '').strip()

    query = Asset.query

    if search:
        query = query.filter(Asset.name.ilike(f'%{search}%'))

    if asset_type:
        query = query.filter(Asset.asset_type == asset_type)

    if status:
        query = query.filter(Asset.status == status)

    total = query.count()

    offset = (page - 1) * PER_PAGE
    assets = query.order_by(Asset.name).offset(offset).limit(PER_PAGE).all()

    return jsonify({
        'assets': [a.to_dict() for a in assets],
        'total': total,
        'page': page,
        'per_page': PER_PAGE,
        'pages': max(1, (total + PER_PAGE - 1) // PER_PAGE),
    })


@assets_bp.route('/assets/export', methods=['GET'])
def export_assets():
    search = request.args.get('search', '').strip()
    asset_type = request.args.get('type', '').strip()
    status = request.args.get('status', '').strip()

    query = Asset.query

    if search:
        query = query.filter(Asset.name.ilike(f'%{search}%'))
    if asset_type:
        query = query.filter(Asset.asset_type == asset_type)
    if status:
        query = query.filter(Asset.status == status)

    assets = query.order_by(Asset.name).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Name', 'Type', 'Serial Number', 'Status', 'Client', 'Assigned To', 'Last Seen', 'Notes', 'Created At'])
    for a in assets:
        writer.writerow([
            a.name, a.asset_type, a.serial_number or '', a.status,
            a.client.name if a.client else '', a.assigned_to or '',
            a.last_seen.isoformat() if a.last_seen else '', a.notes or '',
            a.created_at.isoformat(),
        ])

    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=assets.csv'},
    )


@assets_bp.route('/assets/<int:asset_id>', methods=['GET'])
def get_asset(asset_id):
    asset = Asset.query.get_or_404(asset_id)
    return jsonify(asset.to_dict())


@assets_bp.route('/assets', methods=['POST'])
def create_asset():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body must be JSON'}), 400

    name = _sanitize_str(data.get('name'))
    asset_type = _sanitize_str(data.get('asset_type'), 50)
    client_id = data.get('client_id')

    if not name or not asset_type or not client_id:
        return jsonify({'error': 'name, asset_type, and client_id are required'}), 400

    if asset_type not in VALID_ASSET_TYPES:
        return jsonify({'error': f'asset_type must be one of: {", ".join(sorted(VALID_ASSET_TYPES))}'}), 400

    if not isinstance(client_id, int):
        return jsonify({'error': 'client_id must be an integer'}), 400

    if not Client.query.get(client_id):
        return jsonify({'error': 'Client not found'}), 404

    status = _sanitize_str(data.get('status', 'active'), 50)
    if status not in VALID_STATUSES:
        return jsonify({'error': f'status must be one of: {", ".join(sorted(VALID_STATUSES))}'}), 400

    asset = Asset(
        name=name,
        asset_type=asset_type,
        client_id=client_id,
        serial_number=_sanitize_str(data.get('serial_number'), 100),
        assigned_to=_sanitize_str(data.get('assigned_to')),
        notes=_sanitize_str(data.get('notes'), 5000),
        status=status,
    )
    db.session.add(asset)
    db.session.commit()
    return jsonify(asset.to_dict()), 201


@assets_bp.route('/assets/<int:asset_id>', methods=['PUT'])
def update_asset(asset_id):
    asset = Asset.query.get_or_404(asset_id)
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body must be JSON'}), 400

    if 'name' in data:
        name = _sanitize_str(data['name'])
        if not name:
            return jsonify({'error': 'name cannot be empty'}), 400
        asset.name = name

    if 'asset_type' in data:
        asset_type = _sanitize_str(data['asset_type'], 50)
        if asset_type not in VALID_ASSET_TYPES:
            return jsonify({'error': f'asset_type must be one of: {", ".join(sorted(VALID_ASSET_TYPES))}'}), 400
        asset.asset_type = asset_type

    if 'serial_number' in data:
        asset.serial_number = _sanitize_str(data['serial_number'], 100)

    if 'assigned_to' in data:
        asset.assigned_to = _sanitize_str(data['assigned_to'])

    if 'notes' in data:
        asset.notes = _sanitize_str(data['notes'], 5000)

    if 'status' in data:
        status = _sanitize_str(data['status'], 50)
        if status not in VALID_STATUSES:
            return jsonify({'error': f'status must be one of: {", ".join(sorted(VALID_STATUSES))}'}), 400
        asset.status = status

    if 'client_id' in data:
        client_id = data['client_id']
        if not isinstance(client_id, int):
            return jsonify({'error': 'client_id must be an integer'}), 400
        if not Client.query.get(client_id):
            return jsonify({'error': 'Client not found'}), 404
        asset.client_id = client_id

    db.session.commit()
    return jsonify(asset.to_dict())


@assets_bp.route('/assets/<int:asset_id>', methods=['DELETE'])
def delete_asset(asset_id):
    asset = Asset.query.get_or_404(asset_id)
    db.session.delete(asset)
    db.session.commit()
    return jsonify({'message': 'Asset deleted'}), 200


@assets_bp.route('/assets/<int:asset_id>/toggle', methods=['POST'])
def toggle_asset_status(asset_id):
    asset = Asset.query.get_or_404(asset_id)
    if asset.status == 'retired':
        return jsonify({'error': 'Retired assets cannot be toggled'}), 409
    previous_status = asset.status
    asset.status = 'inactive' if asset.status == 'active' else 'active'

    db.session.add(AuditLog(
        asset_id=asset.id,
        previous_status=previous_status,
        new_status=asset.status,
        requester_ip=request.remote_addr,
    ))
    db.session.commit()
    return jsonify(asset.to_dict())


@assets_bp.route('/assets/<int:asset_id>/decommission', methods=['POST'])
def decommission_asset(asset_id):
    asset = Asset.query.get_or_404(asset_id)
    if asset.status == 'retired':
        return jsonify({'error': 'Asset is already retired'}), 400
    previous_status = asset.status
    asset.status = 'retired'

    db.session.add(AuditLog(
        asset_id=asset.id,
        previous_status=previous_status,
        new_status='retired',
        requester_ip=request.remote_addr,
    ))
    db.session.commit()
    return jsonify(asset.to_dict())


@assets_bp.route('/assets/<int:asset_id>/audit', methods=['GET'])
def get_asset_audit(asset_id):
    Asset.query.get_or_404(asset_id)
    logs = AuditLog.query.filter_by(asset_id=asset_id).order_by(AuditLog.timestamp.desc()).all()
    return jsonify({'audit_logs': [log.to_dict() for log in logs]})
