import os
from urllib.parse import urlencode

from flask import Flask, flash, redirect, render_template, request, url_for
from flask_login import LoginManager, current_user, login_user, logout_user

from config import Config
from decorators import login_required_custom, role_required
from models import Book, Cover, Genre, Review, User, db
from seed import seed_database
from utils import (
    compute_md5,
    cover_file_in_use,
    delete_cover_file,
    render_markdown,
    sanitize_markdown,
    save_cover_file,
)

RATING_CHOICES = [
    (5, 'отлично'),
    (4, 'хорошо'),
    (3, 'удовлетворительно'),
    (2, 'неудовлетворительно'),
    (1, 'плохо'),
    (0, 'ужасно'),
]


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = 'login'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.context_processor
    def inject_globals():
        return {
            'render_markdown': render_markdown,
            'rating_choices': RATING_CHOICES,
        }

    with app.app_context():
        db.create_all()
        seed_database()

    register_routes(app)
    return app


def get_search_params():
    return {
        'title': request.args.get('title', '').strip(),
        'author': request.args.get('author', '').strip(),
        'genre': request.args.getlist('genre'),
        'year': request.args.getlist('year'),
        'volume_from': request.args.get('volume_from', '').strip(),
        'volume_to': request.args.get('volume_to', '').strip(),
    }


def apply_search_filters(query, params):
    if params['title']:
        query = query.filter(Book.title.ilike(f"%{params['title']}%"))
    if params['author']:
        query = query.filter(Book.author.ilike(f"%{params['author']}%"))
    if params['genre']:
        genre_ids = [int(g) for g in params['genre'] if g.isdigit()]
        if genre_ids:
            query = query.filter(Book.genres.any(Genre.id.in_(genre_ids)))
    if params['year']:
        years = [int(y) for y in params['year'] if y.isdigit()]
        if years:
            query = query.filter(Book.year.in_(years))
    if params['volume_from']:
        try:
            query = query.filter(Book.volume >= int(params['volume_from']))
        except ValueError:
            pass
    if params['volume_to']:
        try:
            query = query.filter(Book.volume <= int(params['volume_to']))
        except ValueError:
            pass
    return query


def build_query_string(params, page=None):
    items = []
    for key, value in params.items():
        if isinstance(value, list):
            for item in value:
                if item:
                    items.append((key, item))
        elif value:
            items.append((key, value))
    if page and page > 1:
        items.append(('page', page))
    return urlencode(items)


def parse_book_form():
    genre_ids = request.form.getlist('genres')
    return {
        'title': request.form.get('title', '').strip(),
        'short_description': request.form.get('short_description', '').strip(),
        'year': request.form.get('year', '').strip(),
        'publisher': request.form.get('publisher', '').strip(),
        'author': request.form.get('author', '').strip(),
        'volume': request.form.get('volume', '').strip(),
        'genre_ids': [int(g) for g in genre_ids if g.isdigit()],
    }


def validate_book_form(data, require_cover=False):
    errors = []
    if not data['title']:
        errors.append('title')
    if not data['short_description']:
        errors.append('description')
    if not data['year'] or not data['year'].isdigit():
        errors.append('year')
    if not data['publisher']:
        errors.append('publisher')
    if not data['author']:
        errors.append('author')
    if not data['volume'] or not data['volume'].isdigit():
        errors.append('volume')
    if not data['genre_ids']:
        errors.append('genres')
    if require_cover and 'cover' not in request.files:
        errors.append('cover')
    if require_cover:
        cover_file = request.files.get('cover')
        if not cover_file or not cover_file.filename:
            errors.append('cover')
    return errors


def save_book_with_cover(book, data, cover_file=None):
    book.title = data['title']
    book.short_description = sanitize_markdown(data['short_description'])
    book.year = int(data['year'])
    book.publisher = data['publisher']
    book.author = data['author']
    book.volume = int(data['volume'])
    book.genres = Genre.query.filter(Genre.id.in_(data['genre_ids'])).all()

    db.session.add(book)
    db.session.flush()

    if cover_file and cover_file.filename:
        md5_hash = compute_md5(cover_file)
        mime_type = cover_file.mimetype or 'application/octet-stream'

        existing = Cover.query.filter_by(md5_hash=md5_hash).first()

        cover = Cover(book_id=book.id, mime_type=mime_type, md5_hash=md5_hash, filename='')
        db.session.add(cover)
        db.session.flush()

        if existing:
            cover.filename = existing.filename
        else:
            cover.filename = save_cover_file(cover.id, cover_file, mime_type)

        db.session.flush()

    db.session.commit()


def register_routes(app):

    @app.route('/')
    def index():
        params = get_search_params()
        page = request.args.get('page', 1, type=int)

        query = Book.query
        query = apply_search_filters(query, params)
        query = query.order_by(Book.year.desc(), Book.id.desc())

        pagination = query.paginate(page=page, per_page=app.config['BOOKS_PER_PAGE'], error_out=False)
        genres = Genre.query.order_by(Genre.name).all()
        years = [
            row[0] for row in
            db.session.query(Book.year).distinct().order_by(Book.year.asc()).all()
        ]

        return render_template(
            'index.html',
            books=pagination.items,
            pagination=pagination,
            genres=genres,
            years=years,
            search=params,
            query_string=build_query_string(params),
        )

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for('index'))

        error = None
        if request.method == 'POST':
            login_val = request.form.get('login', '').strip()
            password = request.form.get('password', '')
            remember = request.form.get('remember') == 'on'

            user = User.query.filter_by(login=login_val).first()
            if user and user.check_password(password):
                login_user(user, remember=remember)
                next_page = request.args.get('next')
                return redirect(next_page or url_for('index'))
            error = 'Неверный логин или пароль'

        return render_template('login.html', error=error)

    @app.route('/logout')
    def logout():
        logout_user()
        return redirect(url_for('login'))

    @app.route('/books/<int:book_id>')
    def book_view(book_id):
        book = db.session.get(Book, book_id)
        if not book:
            flash('Книга не найдена.', 'danger')
            return redirect(url_for('index'))

        reviews = Review.query.filter_by(book_id=book.id).order_by(Review.created_at.desc()).all()
        user_review = None
        can_write_review = False

        if current_user.is_authenticated and current_user.can_review():
            user_review = Review.query.filter_by(book_id=book.id, user_id=current_user.id).first()
            can_write_review = user_review is None

        return render_template(
            'book_view.html',
            book=book,
            reviews=reviews,
            user_review=user_review,
            can_write_review=can_write_review,
        )

    @app.route('/books/add', methods=['GET', 'POST'])
    @role_required('administrator')
    def book_add():
        genres = Genre.query.order_by(Genre.name).all()
        form_data = {}
        error = None

        if request.method == 'POST':
            form_data = parse_book_form()
            if validate_book_form(form_data, require_cover=True):
                error = 'При сохранении данных возникла ошибка. Проверьте корректность введённых данных.'
            else:
                try:
                    book = Book(
                        title='',
                        short_description='',
                        year=0,
                        publisher='',
                        author='',
                        volume=0,
                    )
                    save_book_with_cover(book, form_data, request.files.get('cover'))
                    flash('Книга успешно добавлена.', 'success')
                    return redirect(url_for('book_view', book_id=book.id))
                except Exception:
                    db.session.rollback()
                    error = 'При сохранении данных возникла ошибка. Проверьте корректность введённых данных.'

        return render_template('book_form.html', book=None, genres=genres, form_data=form_data, error=error, is_edit=False)

    @app.route('/books/<int:book_id>/edit', methods=['GET', 'POST'])
    @role_required('administrator', 'moderator')
    def book_edit(book_id):
        book = db.session.get(Book, book_id)
        if not book:
            flash('Книга не найдена.', 'danger')
            return redirect(url_for('index'))

        genres = Genre.query.order_by(Genre.name).all()
        form_data = {}
        error = None

        if request.method == 'POST':
            form_data = parse_book_form()
            if validate_book_form(form_data):
                error = 'При сохранении данных возникла ошибка. Проверьте корректность введённых данных.'
            else:
                try:
                    cover_file = request.files.get('cover') if current_user.is_admin() else None
                    save_book_with_cover(book, form_data, cover_file)
                    flash('Данные о книге успешно обновлены.', 'success')
                    return redirect(url_for('book_view', book_id=book.id))
                except Exception:
                    db.session.rollback()
                    error = 'При сохранении данных возникла ошибка. Проверьте корректность введённых данных.'
        else:
            form_data = {
                'title': book.title,
                'short_description': book.short_description,
                'year': str(book.year),
                'publisher': book.publisher,
                'author': book.author,
                'volume': str(book.volume),
                'genre_ids': [g.id for g in book.genres],
            }

        return render_template('book_form.html', book=book, genres=genres, form_data=form_data, error=error, is_edit=True)

    @app.route('/books/<int:book_id>/delete', methods=['POST'])
    @role_required('administrator')
    def book_delete(book_id):
        book = db.session.get(Book, book_id)
        if not book:
            flash('Книга не найдена.', 'danger')
            return redirect(url_for('index'))

        cover_filename = book.cover.filename if book.cover else None
        should_delete_file = False
        if cover_filename:
            other_covers = Cover.query.filter(
                Cover.filename == cover_filename,
                Cover.book_id != book.id,
            ).count()
            should_delete_file = other_covers == 0

        try:
            title = book.title
            db.session.delete(book)
            db.session.commit()

            if should_delete_file:
                delete_cover_file(cover_filename)

            flash(f'Книга «{title}» успешно удалена.', 'success')
        except Exception:
            db.session.rollback()
            flash('При удалении книги возникла ошибка.', 'danger')

        return redirect(url_for('index'))

    @app.route('/books/<int:book_id>/review', methods=['GET', 'POST'])
    @login_required_custom
    def review_add(book_id):
        if not current_user.can_review():
            flash('У вас недостаточно прав для выполнения данного действия.', 'danger')
            return redirect(url_for('index'))

        book = db.session.get(Book, book_id)
        if not book:
            flash('Книга не найдена.', 'danger')
            return redirect(url_for('index'))

        existing = Review.query.filter_by(book_id=book.id, user_id=current_user.id).first()
        if existing:
            return redirect(url_for('book_view', book_id=book.id))

        error = None
        form_data = {'rating': '5', 'text': ''}

        if request.method == 'POST':
            form_data = {
                'rating': request.form.get('rating', '5'),
                'text': request.form.get('text', '').strip(),
            }
            try:
                rating = int(form_data['rating'])
                if rating not in [r[0] for r in RATING_CHOICES]:
                    raise ValueError
                if not form_data['text']:
                    raise ValueError

                review = Review(
                    book_id=book.id,
                    user_id=current_user.id,
                    rating=rating,
                    text=sanitize_markdown(form_data['text']),
                )
                db.session.add(review)
                db.session.commit()
                flash('Рецензия успешно добавлена.', 'success')
                return redirect(url_for('book_view', book_id=book.id))
            except Exception:
                db.session.rollback()
                error = 'При сохранении рецензии возникла ошибка. Проверьте введённые данные.'

        return render_template('review_form.html', book=book, form_data=form_data, error=error)


app = create_app()


if __name__ == '__main__':
    app.run(debug=True)
