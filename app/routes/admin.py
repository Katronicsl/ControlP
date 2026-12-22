
from datetime import datetime, date

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from werkzeug.security import generate_password_hash

from app.models import db, User, Role, Employee, Manager, Performer, Department, Position, Task, TaskIssuance
from app.decorators import role_required

import secrets
import string
import re
import unicodedata


admin = Blueprint('admin', __name__, url_prefix='/admin')

@admin.route('/')
@role_required('администратор')
def dashboard():

    total_users = User.query.count()
    active_users = User.query.filter_by(is_active=True).count()
    blocked_users = User.query.filter_by(is_active=False).count()

    total_tasks = TaskIssuance.query.count()
    completed_tasks = TaskIssuance.query.filter_by(status='выполнено').count()
    waiting_tasks = TaskIssuance.query.filter_by(status='ожидается').count()
    in_progress_tasks = TaskIssuance.query.filter_by(status='в процессе').count()
    cancelled_tasks = TaskIssuance.query.filter_by(status='отменено').count()

    overdue_tasks = (
        db.session.query(TaskIssuance)
        .join(Task, Task.id == TaskIssuance.task_id)
        .filter(
            Task.deadline < date.today(),
            TaskIssuance.status.notin_(['выполнено', 'отменено'])
        )
        .count()
    )

    return render_template(
        'admin/dashboard.html',
        total_users=total_users,
        active_users=active_users,
        blocked_users=blocked_users,
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        waiting_tasks=waiting_tasks,
        in_progress_tasks=in_progress_tasks,
        cancelled_tasks=cancelled_tasks,
        overdue_tasks=overdue_tasks,
        now=date.today().strftime('%d.%m.%Y')
    )


@admin.route('/users')
@role_required('администратор')
def users():
    users_list = User.query.order_by(User.id).all()
    return render_template('admin/users.html', users=users_list)



@admin.route('/users/create', methods=['GET', 'POST'])
@role_required('администратор')
def create_user():

    roles = Role.query.order_by(Role.id).all()
    departments = Department.query.order_by(Department.name).all()
    positions = Position.query.order_by(Position.name).all()

    generated_login = None
    generated_password = None

    if request.method == 'POST':

        surname = request.form.get('surname', '').strip()
        first_name = request.form.get('first_name', '').strip()
        patronymic = request.form.get('patronymic', '').strip()
        phone = request.form.get('phone', '').strip()
        role_id = request.form.get('role_id')
        department_id = request.form.get('department_id') or None
        position_id = request.form.get('position_id') or None

        if not all([surname, first_name, role_id]):
            flash('Заполните все обязательные поля.', 'warning')

        else:
            role = db.session.get(Role, role_id)

            if role is None:
                flash('Выбрана неизвестная роль.', 'danger')

            else:
                # Транслитерация имени и фамилии
                translit = str.maketrans({
                    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g',
                    'д': 'd', 'е': 'e', 'ё': 'e', 'ж': 'zh',
                    'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k',
                    'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o',
                    'п': 'p', 'р': 'r', 'с': 's', 'т': 't',
                    'у': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'ts',
                    'ч': 'ch', 'ш': 'sh', 'щ': 'shch',
                    'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e',
                    'ю': 'yu', 'я': 'ya'
                })

                base_login = (
                    surname.lower().translate(translit)
                    + '.'
                    + first_name.lower().translate(translit)
                )

                # Убираем недопустимые символы
                base_login = re.sub(
                    r'[^a-z0-9.]',
                    '',
                    base_login
                )[:40]

                # Проверяем уникальность логина
                generated_login = base_login

                while User.query.filter_by(
                    login=generated_login
                ).first():
                    generated_login = (
                        base_login[:40]
                        + str(secrets.randbelow(9000) + 1000)
                    )

                # Генерируем временный пароль
                alphabet = string.ascii_letters + string.digits + '!@#$%&*'

                generated_password = (
                    secrets.choice(string.ascii_uppercase)
                    + secrets.choice(string.ascii_lowercase)
                    + secrets.choice(string.digits)
                    + secrets.choice('!@#$%&*')
                    + ''.join(
                        secrets.choice(alphabet)
                        for _ in range(12)
                    )
                )

                # Перемешиваем символы пароля
                password_list = list(generated_password)
                secrets.SystemRandom().shuffle(password_list)
                generated_password = ''.join(password_list)

                try:
                    employee = Employee(
                        surname=surname,
                        first_name=first_name,
                        patronymic=patronymic or None,
                        phone=phone or None,
                        department_id=department_id,
                        position_id=position_id
                    )

                    db.session.add(employee)
                    db.session.flush()

                    user = User(
                        login=generated_login,
                        password=generate_password_hash(
                            generated_password
                        ),
                        role_id=role.id,
                        employee_id=employee.id,
                        is_active=True,
                        created_at=datetime.now()
                    )

                    db.session.add(user)
                    db.session.flush()

                    if role.name == 'руководитель':
                        db.session.add(
                            Manager(employee_id=employee.id)
                        )

                    elif role.name == 'исполнитель':
                        db.session.add(
                            Performer(employee_id=employee.id)
                        )

                    db.session.commit()

                    # Показываем данные администратору один раз
                    return render_template(
                        'admin/create_user.html',
                        roles=roles,
                        departments=departments,
                        positions=positions,
                        generated_login=generated_login,
                        generated_password=generated_password,
                        created=True
                    )

                except Exception:
                    db.session.rollback()
                    current_app.logger.exception(
                        'Ошибка при создании пользователя'
                    )
                    flash(
                        'Не удалось создать пользователя. Проверьте данные.',
                        'danger'
                    )

    return render_template(
        'admin/create_user.html',
        roles=roles,
        departments=departments,
        positions=positions,
        generated_login=generated_login,
        generated_password=generated_password,
        created=False
    )


@admin.route('/users/<int:user_id>/toggle', methods=['POST'])
@role_required('администратор')
def toggle_user(user_id):

    user = db.session.get(User, user_id)

    if user is None:
        flash('Пользователь не найден.', 'danger')
        return redirect(url_for('admin.users'))

    if user.id == session.get('user_id'):
        flash('Нельзя заблокировать собственную учётную запись.', 'warning')
        return redirect(url_for('admin.users'))

    user.is_active = not user.is_active

    try:
        db.session.commit()
        flash('Статус учётной записи изменён.', 'success')
    except Exception:
        db.session.rollback()
        flash('Не удалось изменить статус учётной записи.', 'danger')

    return redirect(url_for('admin.users'))
