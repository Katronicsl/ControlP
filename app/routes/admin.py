
from datetime import datetime, date

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash

from app.models import db, User, Role, Employee, Manager, Performer, Department, Position, Task, TaskIssuance
from app.decorators import role_required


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

    if request.method == 'POST':
        login = request.form.get('login', '').strip()
        password = request.form.get('password', '')
        surname = request.form.get('surname', '').strip()
        first_name = request.form.get('first_name', '').strip()
        patronymic = request.form.get('patronymic', '').strip()
        phone = request.form.get('phone', '').strip()
        role_id = request.form.get('role_id')
        department_id = request.form.get('department_id') or None
        position_id = request.form.get('position_id') or None

        if not all([login, password, surname, first_name, role_id]):
            flash('Заполните все обязательные поля.', 'warning')
            return redirect(url_for('admin.create_user'))

        if len(login) > 50 or len(password) < 8:
            flash('Логин должен быть не длиннее 50 символов, пароль — не менее 8 символов.', 'warning')
            return redirect(url_for('admin.create_user'))

        if User.query.filter_by(login=login).first():
            flash('Такой логин уже существует.', 'warning')
            return redirect(url_for('admin.create_user'))

        role = db.session.get(Role, role_id)

        if role is None:
            flash('Выбрана неизвестная роль.', 'danger')
            return redirect(url_for('admin.create_user'))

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
                login=login,
                password=generate_password_hash(password),
                role_id=role.id,
                employee_id=employee.id,
                is_active=True,
                created_at=datetime.now()
            )

            db.session.add(user)
            db.session.flush()

            if role.name == 'руководитель':
                db.session.add(Manager(employee_id=employee.id))

            elif role.name == 'исполнитель':
                db.session.add(Performer(employee_id=employee.id))

            db.session.commit()

            flash('Сотрудник и учётная запись успешно созданы.', 'success')
            return redirect(url_for('admin.users'))

        except Exception:
            db.session.rollback()
            flash('Не удалось создать пользователя. Проверьте данные.', 'danger')
            return redirect(url_for('admin.create_user'))

    return render_template(
        'admin/create_user.html',
        roles=roles,
        departments=departments,
        positions=positions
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
