import re

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import check_password_hash

from app.models import db, User, AuditLog


auth = Blueprint('auth', __name__)


@auth.route('/login', methods=['GET', 'POST'])
def login():

    if session.get('user_id'):
        user = db.session.get(User, session['user_id'])

        if user and user.is_active and user.role:
            return redirect(url_for('main.index'))

        session.clear()

    if request.method == 'POST':

        login_value = request.form.get('login', '').strip()
        password = request.form.get('password', '')

        if not login_value or not password:
            flash('Заполните логин и пароль.', 'warning')
            return render_template('auth/login.html')

        if len(login_value) > 50 or not re.fullmatch(r'[A-Za-z0-9_.@-]+', login_value):
            flash('Логин содержит недопустимые символы.', 'warning')
            return render_template('auth/login.html')

        if len(password) > 128:
            flash('Некорректный пароль.', 'warning')
            return render_template('auth/login.html')

        try:
            user = User.query.filter_by(login=login_value).first()

            if user is None:
                flash('Неверный логин или пароль.', 'danger')
                return render_template('auth/login.html')

            if not user.is_active:
                flash('Учётная запись заблокирована. Обратитесь к администратору.', 'danger')
                return render_template('auth/login.html')

            if user.role is None:
                flash('Для учётной записи не назначена роль. Обратитесь к администратору.', 'danger')
                return render_template('auth/login.html')

            try:
                password_valid = check_password_hash(user.password, password)
            except (ValueError, TypeError):
                password_valid = False

            if not password_valid:
                flash('Неверный логин или пароль.', 'danger')
                return render_template('auth/login.html')


            log = AuditLog(
                user_login=user.login,
                action='login',
                entity_name='users',
                entity_id=user.id,
                details='Успешная авторизация'
            )

            db.session.add(log)
            db.session.commit()

            # создаём пользовательскую сессию
            session.clear()
            session.permanent = True
            session['user_id'] = user.id

            flash('Вход выполнен успешно.', 'success')

            return redirect(url_for('main.index'))

        except Exception:
            db.session.rollback()
            flash('Не удалось выполнить вход. Попробуйте позже.', 'danger')
            return render_template('auth/login.html')

    return render_template('auth/login.html')


@auth.route('/logout', methods=['POST'])
def logout():

    session.clear()

    flash('Вы вышли из системы.', 'info')

    return redirect(url_for('auth.login'))