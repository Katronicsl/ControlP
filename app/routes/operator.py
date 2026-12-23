
from datetime import date
from types import SimpleNamespace

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, g, current_app
)
from sqlalchemy import or_

from app.models import db, Task, TaskIssuance, Manager, AuditLog
from app.decorators import role_required


operator = Blueprint('operator', __name__, url_prefix='/operator')




@operator.route('/')
@role_required('оператор')
def dashboard():

    total_tasks = Task.query.count()
    total_assignments = TaskIssuance.query.count()

    waiting_tasks = TaskIssuance.query.filter_by(
        status='ожидается'
    ).count()

    in_progress_tasks = TaskIssuance.query.filter_by(
        status='в процессе'
    ).count()

    completed_tasks = TaskIssuance.query.filter_by(
        status='выполнено'
    ).count()

    cancelled_tasks = TaskIssuance.query.filter_by(
        status='отменено'
    ).count()

    overdue_tasks = (
        db.session.query(TaskIssuance)
        .join(Task, Task.id == TaskIssuance.task_id)
        .filter(
            Task.deadline < date.today(),
            TaskIssuance.status.notin_(['выполнено', 'отменено'])
        )
        .count()
    )

    today_tasks = (
        db.session.query(TaskIssuance)
        .join(Task, Task.id == TaskIssuance.task_id)
        .filter(
            Task.deadline == date.today(),
            TaskIssuance.status.notin_(['выполнено', 'отменено'])
        )
        .count()
    )

    return render_template(
        'operator/dashboard.html',
        total_tasks=total_tasks,
        total_assignments=total_assignments,
        waiting_tasks=waiting_tasks,
        in_progress_tasks=in_progress_tasks,
        completed_tasks=completed_tasks,
        cancelled_tasks=cancelled_tasks,
        overdue_tasks=overdue_tasks,
        today_tasks=today_tasks,
        now=date.today().strftime('%d.%m.%Y')
    )



@operator.route('/tasks')
@role_required('оператор')
def tasks():

    status = request.args.get('status', '').strip()
    search = request.args.get('search', '').strip()
    manager_id = request.args.get('manager_id', '').strip()

    managers = (
        Manager.query
        .join(Manager.employee)
        .order_by(Manager.id)
        .all()
    )

    query = Task.query

    if status:
        if status == 'не назначено':
            query = query.filter(
                ~Task.id.in_(
                    db.session.query(TaskIssuance.task_id)
                )
            )
        else:
            query = query.filter(
                Task.id.in_(
                    db.session.query(TaskIssuance.task_id)
                    .filter(TaskIssuance.status == status)
                )
            )

    if manager_id.isdigit():
        query = query.filter(Task.manager_id == int(manager_id))

    if search:
        query = query.filter(
            or_(
                Task.task_number.ilike(f'%{search}%'),
                Task.task_name.ilike(f'%{search}%')
            )
        )

    tasks_list = query.order_by(Task.deadline.asc()).all()


    rows = []

    for task in tasks_list:

        assignments = TaskIssuance.query.filter_by(
            task_id=task.id
        ).all()

        if not assignments:
            rows.append(
                SimpleNamespace(
                    task=task,
                    manager=task.manager,
                    performer=None,
                    assigned_at=None,
                    status='не назначено',
                    can_edit=True
                )
            )
        else:
            for assignment in assignments:
                rows.append(
                    SimpleNamespace(
                        task=task,
                        manager=assignment.manager,
                        performer=assignment.performer,
                        assigned_at=assignment.assigned_at,
                        status=assignment.status,
                        can_edit=False
                    )
                )

    return render_template(
        'operator/tasks.html',
        tasks=rows,
        managers=managers,
        selected_status=status,
        selected_manager=manager_id,
        search=search,
        today=date.today()
    )


@operator.route('/tasks/create', methods=['GET', 'POST'])
@role_required('оператор')
def create_task():

    managers = (
        Manager.query
        .join(Manager.employee)
        .order_by(Manager.id)
        .all()
    )

    if request.method == 'POST':

        task_number = request.form.get('task_number', '').strip()
        task_name = request.form.get('task_name', '').strip()
        description = request.form.get('description', '').strip()
        deadline = request.form.get('deadline', '').strip()
        manager_id = request.form.get('manager_id', '').strip()

        if not all([task_number, task_name, deadline, manager_id]):
            flash('Заполните все обязательные поля.', 'danger')

        else:
            try:
                deadline_date = date.fromisoformat(deadline)
                manager_id = int(manager_id)

                if deadline_date < date.today():
                    raise ValueError

            except ValueError:
                flash('Проверьте дату и выбранного руководителя.', 'danger')

            else:
                manager = db.session.get(Manager, manager_id)

                if manager is None:
                    flash('Выбранный руководитель не найден.', 'danger')

                elif Task.query.filter_by(
                    task_number=task_number
                ).first():
                    flash(
                        'Поручение с таким номером уже существует.',
                        'danger'
                    )

                else:
                    task = Task(
                        task_number=task_number,
                        task_name=task_name,
                        description=description,
                        issue_date=date.today(),
                        deadline=deadline_date,
                        created_by=g.current_user.id,
                        manager_id=manager_id,
                        created_at=db.func.current_timestamp()
                    )

                    try:
                        db.session.add(task)
                        db.session.flush()

                        log = AuditLog(
                            user_login=g.current_user.login,
                            action='insert',
                            entity_name='tasks',
                            entity_id=task.id,
                            details=f'Создано поручение №{task.task_number}'
                        )

                        db.session.add(log)
                        db.session.commit()

                        flash('Поручение успешно создано.', 'success')
                        return redirect(url_for('operator.tasks'))

                    except Exception:
                        db.session.rollback()
                        current_app.logger.exception('Ошибка при создании поручения')
                        flash('Не удалось создать поручение. Проверьте консоль сервера.', 'danger')

    return render_template(
        'operator/create_task.html',
        managers=managers,
        today=date.today().isoformat()
    )




@operator.route('/tasks/<int:task_id>/edit', methods=['GET', 'POST'])
@role_required('оператор')
def edit_task(task_id):

    task = Task.query.get_or_404(task_id)

    assignment = TaskIssuance.query.filter_by(
        task_id=task.id
    ).first()

    if assignment:
        flash(
            'Нельзя редактировать поручение после назначения исполнителя.',
            'danger'
        )
        return redirect(url_for('operator.tasks'))

    managers = (
        Manager.query
        .join(Manager.employee)
        .order_by(Manager.id)
        .all()
    )

    if request.method == 'POST':

        task_number = request.form.get('task_number', '').strip()
        task_name = request.form.get('task_name', '').strip()
        description = request.form.get('description', '').strip()
        deadline = request.form.get('deadline', '').strip()
        manager_id = request.form.get('manager_id', '').strip()

        if not all([task_number, task_name, deadline, manager_id]):
            flash('Заполните все обязательные поля.', 'danger')

        else:
            try:
                deadline_date = date.fromisoformat(deadline)
                manager_id = int(manager_id)

                if deadline_date < task.issue_date:
                    raise ValueError

            except ValueError:
                flash('Проверьте дату и выбранного руководителя.', 'danger')

            else:
                manager = db.session.get(Manager, manager_id)

                duplicate = Task.query.filter(
                    Task.task_number == task_number,
                    Task.id != task.id
                ).first()

                if manager is None:
                    flash('Выбранный руководитель не найден.', 'danger')

                elif duplicate:
                    flash(
                        'Поручение с таким номером уже существует.',
                        'danger'
                    )

                else:
                    task.task_number = task_number
                    task.task_name = task_name
                    task.description = description
                    task.deadline = deadline_date
                    task.manager_id = manager_id

                    try:
                        log = AuditLog(
                            user_login=g.current_user.login,
                            action='update',
                            entity_name='tasks',
                            entity_id=task.id,
                            details=f'Изменено поручение №{task.task_number}'
                        )

                        db.session.add(log)
                        db.session.commit()

                        flash('Поручение успешно изменено.', 'success')
                        return redirect(url_for('operator.tasks'))

                    except Exception:
                        db.session.rollback()
                        flash('Не удалось сохранить изменения.', 'danger')

    return render_template(
        'operator/edit_task.html',
        task=task,
        managers=managers,
        today=date.today().isoformat()
    )


@operator.route('/tasks/<int:task_id>/delete', methods=['POST'])
@role_required('оператор')
def delete_task(task_id):

    task = Task.query.get_or_404(task_id)

    assignment = TaskIssuance.query.filter_by(
        task_id=task.id
    ).first()

    if assignment:
        flash(
            'Нельзя удалить поручение после назначения исполнителя.',
            'danger'
        )
        return redirect(url_for('operator.tasks'))

    try:
        log = AuditLog(
            user_login=g.current_user.login,
            action='delete',
            entity_name='tasks',
            entity_id=task.id,
            details=f'Удалено поручение №{task.task_number}'
        )

        db.session.add(log)
        db.session.delete(task)
        db.session.commit()

        flash('Поручение успешно удалено.', 'success')

    except Exception:
        db.session.rollback()
        flash('Не удалось удалить поручение.', 'danger')

    return redirect(url_for('operator.tasks'))
