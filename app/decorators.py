
from functools import wraps

from flask import session, redirect, url_for, flash, g
from app.models import db, User


def login_required(function):
    @wraps(function)
    def decorated_function(*args, **kwargs):

        user_id = session.get('user_id')

        if not user_id:
            flash('Для доступа к странице необходимо войти в систему.', 'warning')
            return redirect(url_for('auth.login'))

        user = db.session.get(User, user_id)

        if user is None or not user.is_active or user.role is None:
            session.clear()
            flash('Ваша учётная запись недоступна. Войдите снова.', 'danger')
            return redirect(url_for('auth.login'))

        g.current_user = user

        return function(*args, **kwargs)

    return decorated_function


def role_required(*roles):
    def decorator(function):
        @wraps(function)
        @login_required
        def decorated_function(*args, **kwargs):

            if g.current_user.role.name not in roles:
                flash('У вас недостаточно прав для доступа к этой странице.', 'danger')
                return redirect(url_for('main.index'))

            return function(*args, **kwargs)

        return decorated_function

    return decorator
