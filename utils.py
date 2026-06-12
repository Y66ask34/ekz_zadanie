import hashlib
import os

import bleach
import markdown as md_lib
from flask import current_app

ALLOWED_TAGS = [
    'p', 'br', 'strong', 'em', 'u', 's', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'ul', 'ol', 'li', 'blockquote', 'code', 'pre', 'a', 'img', 'hr',
    'table', 'thead', 'tbody', 'tr', 'th', 'td',
]
ALLOWED_ATTRIBUTES = {
    'a': ['href', 'title', 'rel'],
    'img': ['src', 'alt', 'title'],
}


def sanitize_markdown(text):
    if not text:
        return ''
    return bleach.clean(text, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRIBUTES, strip=True)


def render_markdown(text):
    if not text:
        return ''
    html = md_lib.markdown(text, extensions=['extra', 'nl2br'])
    return bleach.clean(html, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRIBUTES, strip=True)


def compute_md5(file_stream):
    hasher = hashlib.md5()
    file_stream.seek(0)
    for chunk in iter(lambda: file_stream.read(8192), b''):
        hasher.update(chunk)
    file_stream.seek(0)
    return hasher.hexdigest()


def save_cover_file(cover_id, file_stream, mime_type):
    upload_folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(upload_folder, exist_ok=True)

    ext_map = {
        'image/jpeg': '.jpg',
        'image/jpg': '.jpg',
        'image/png': '.png',
        'image/gif': '.gif',
        'image/webp': '.webp',
    }
    ext = ext_map.get(mime_type)
    if not ext and getattr(file_stream, 'filename', None):
        orig_ext = os.path.splitext(file_stream.filename.lower())[1]
        if orig_ext in ('.jpg', '.jpeg'):
            ext = '.jpg'
        elif orig_ext in ext_map.values():
            ext = orig_ext
    if not ext:
        ext = '.jpg'
    filename = f'{cover_id}{ext}'
    filepath = os.path.join(upload_folder, filename)
    file_stream.save(filepath)
    return filename


def delete_cover_file(filename):
    if not filename:
        return
    filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(filepath):
        os.remove(filepath)


def cover_file_in_use(filename, exclude_cover_id=None):
    from models import Cover

    query = Cover.query.filter_by(filename=filename)
    if exclude_cover_id:
        query = query.filter(Cover.id != exclude_cover_id)
    return query.count() > 0
