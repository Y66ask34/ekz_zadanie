from functools import wraps

from flask import flash, redirect, url_for
from flask_login import current_user


def login_required_custom(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Для выполнения данного действия необходимо пройти процедуру аутентификации.', 'warning')
            return redirect(url_for('login', next=url_for(view.__name__, **kwargs)))
        return view(*args, **kwargs)

    return wrapped


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Для выполнения данного действия необходимо пройти процедуру аутентификации.', 'warning')
                return redirect(url_for('login'))
            if not current_user.has_role(*roles):
                flash('У вас недостаточно прав для выполнения данного действия.', 'danger')
                return redirect(url_for('index'))
            return view(*args, **kwargs)

        return wrapped

    return decorator
