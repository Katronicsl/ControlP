
from datetime import datetime, date, timedelta
from sqlalchemy import func

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from werkzeug.security import generate_password_hash

from app.models import (
    db, User, Role, Employee, Manager, Performer,
    Department, Position, Task, TaskIssuance, AuditLog
)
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

def generate_temporary_password():
    alphabet = string.ascii_letters + string.digits + '!@#$%&*'

    password = (
        secrets.choice(string.ascii_uppercase)
        + secrets.choice(string.ascii_lowercase)
        + secrets.choice(string.digits)
        + secrets.choice('!@#$%&*')
        + ''.join(secrets.choice(alphabet) for _ in range(12))
    )

    password_list = list(password)
    secrets.SystemRandom().shuffle(password_list)

    return ''.join(password_list)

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


                base_login = re.sub(
                    r'[^a-z0-9.]',
                    '',
                    base_login
                )[:40]


                generated_login = base_login

                while User.query.filter_by(
                    login=generated_login
                ).first():
                    generated_login = (
                        base_login[:40]
                        + str(secrets.randbelow(9000) + 1000)
                    )

                generated_password = generate_temporary_password()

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

@admin.route('/audit-log')
@role_required('администратор')
def audit_log():

    logs = AuditLog.query.order_by(
        AuditLog.event_time.desc()
    ).all()

    return render_template(
        'admin/audit_log.html',
        logs=logs
    )

@admin.route('/reports')
@role_required('администратор')
def reports():
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')

    query = db.session.query(
        TaskIssuance.status,
        func.count(TaskIssuance.id)
    )

    filters = []

    if date_from:
        try:
            start_date = datetime.strptime(date_from, '%Y-%m-%d').date()
            filters.append(TaskIssuance.assigned_at >= start_date)
        except ValueError:
            flash('Некорректная начальная дата', 'error')
            date_from = ''

    if date_to:
        try:
            end_date = datetime.strptime(date_to, '%Y-%m-%d').date()
            filters.append(
                TaskIssuance.assigned_at < end_date + timedelta(days=1)
            )
        except ValueError:
            flash('Некорректная конечная дата', 'error')
            date_to = ''

    if date_from and date_to and date_from > date_to:
        flash('Начальная дата не может быть позже конечной', 'error')
        filters = []

    query = query.filter(*filters)

    status_rows = query.group_by(TaskIssuance.status).all()

    statuses = {
        'ожидается': 0,
        'в процессе': 0,
        'выполнено': 0,
        'отменено': 0
    }

    for status, count in status_rows:
        statuses[status] = count

    total = sum(statuses.values())
    completed = statuses['выполнено']

    overdue_query = db.session.query(
        func.count(TaskIssuance.id)
    ).join(Task, Task.id == TaskIssuance.task_id).filter(
        Task.deadline < date.today(),
        TaskIssuance.status.notin_(['выполнено', 'отменено']),
        *filters
    )

    overdue = overdue_query.scalar() or 0

    return render_template(
        'admin/reports.html',
        statuses=statuses,
        total=total,
        completed=completed,
        overdue=overdue,
        date_from=date_from,
        date_to=date_to
    )