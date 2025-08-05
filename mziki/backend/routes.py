from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    jwt_required, create_access_token, get_jwt_identity
)
from models import db, User, MusicUpload
from werkzeug.utils import secure_filename
from flask import send_from_directory, abort

import os

routes_bp = Blueprint('routes', __name__)
ALLOWED_EXTENSIONS = {'pdf', 'mp3', 'wav'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# auth route
@routes_bp.route('/auth/signup', methods=['POST'])
def signup():
    data = request.json
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'User already exists'}), 400
    user = User(email=data['email'], role=data['role'])
    user.set_password(data['password'])
    db.session.add(user)
    db.session.commit()
    return jsonify({'message': 'User created, pending admin approval'}), 201
00
@routes_bp.route('/auth/login', methods=['POST'])
def login():
    data = request.json
    user = User.query.filter_by(email=data['email']).first()
    if not user or not user.check_password(data['password']):
        return jsonify({'error': 'Invalid credentials'}), 401
    if user.role != 'admin' and not user.is_approved:
        return jsonify({'error': 'Account not approved yet'}), 403
    token = create_access_token(identity={'id': user.id, 'role': user.role})
    return jsonify({'token': token, 'role': user.role}), 200


# composer route
@routes_bp.route('/composer/upload', methods=['POST'])
@jwt_required()
def upload_music():
    identity = get_jwt_identity()
    user = User.query.get(identity['id'])
    if user.role != 'composer':
        return jsonify({'error': 'Only composers can upload'}), 403

    title = request.form.get('title')
    pdf_file = request.files.get('pdf')
    audio_file = request.files.get('audio')

    if not title or not pdf_file or not audio_file:
        return jsonify({'error': 'All fields required'}), 400

    if not allowed_file(pdf_file.filename) or not allowed_file(audio_file.filename):
        return jsonify({'error': 'Invalid file type'}), 400

    pdf_filename = secure_filename(pdf_file.filename)
    audio_filename = secure_filename(audio_file.filename)

    pdf_path = os.path.join(current_app.config['UPLOAD_FOLDER'], pdf_filename)
    audio_path = os.path.join(current_app.config['UPLOAD_FOLDER'], audio_filename)

    os.makedirs(current_app.config['UPLOAD_FOLDER'], exist_ok=True)
    pdf_file.save(pdf_path)
    audio_file.save(audio_path)

    upload = MusicUpload(
        title=title,
        composer_id=user.id,
        pdf_file=pdf_path,
        audio_file=audio_path
    )
    db.session.add(upload)
    db.session.commit()
    return jsonify({'message': 'Upload pending approval'}), 201


# admin route
def is_admin():
    identity = get_jwt_identity()
    return identity['role'] == 'admin'

@routes_bp.route('/admin/pending/composers')
@jwt_required()
def get_pending_composers():
    if not is_admin():
        return jsonify({'error': 'Unauthorized'}), 403
    users = User.query.filter_by(role='composer', is_approved=False).all()
    return jsonify([{'id': u.id, 'email': u.email} for u in users]), 200

@routes_bp.route('/admin/approve/composer/<int:user_id>', methods=['PATCH'])
@jwt_required()
def approve_composer(user_id):
    if not is_admin():
        return jsonify({'error': 'Unauthorized'}), 403
    user = User.query.get(user_id)
    if user:
        user.is_approved = True
        db.session.commit()
        return jsonify({'message': 'Composer approved'}), 200
    return jsonify({'error': 'User not found'}), 404

@routes_bp.route('/admin/pending/uploads')
@jwt_required()
def get_pending_uploads():
    if not is_admin():
        return jsonify({'error': 'Unauthorized'}), 403
    uploads = MusicUpload.query.filter_by(is_approved=False).all()
    return jsonify([{
        'id': u.id,
        'title': u.title,
        'composer_id': u.composer_id
    } for u in uploads]), 200

@routes_bp.route('/admin/approve/upload/<int:upload_id>', methods=['PATCH'])
@jwt_required()
def approve_upload(upload_id):
    if not is_admin():
        return jsonify({'error': 'Unauthorized'}), 403
    upload = MusicUpload.query.get(upload_id)
    if upload:
        upload.is_approved = True
        db.session.commit()
        return jsonify({'message': 'Upload approved'}), 200
    return jsonify({'error': 'Upload not found'}), 404

@routes_bp.route('/download/<filename>', methods=['GET'])
@jwt_required(optional=True)  
def download_file(filename):
    
    upload = MusicUpload.query.filter(
        (MusicUpload.pdf_file.like(f"%{filename}")) |
        (MusicUpload.audio_file.like(f"%{filename}"))
    ).first()

    if not upload or not upload.is_approved:
        return jsonify({'error': 'File not found or not approved'}), 403

    uploads_dir = current_app.config['UPLOAD_FOLDER']
    try:
        return send_from_directory(uploads_dir, filename, as_attachment=True)
    except FileNotFoundError:
        abort(404, description="File not found")
