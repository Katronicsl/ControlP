
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Role(db.Model):
    __tablename__ = 'roles'
    __table_args__ = {'schema': 'coursework'}

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)


class Department(db.Model):
    __tablename__ = 'departments'
    __table_args__ = {'schema': 'coursework'}

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)


class Position(db.Model):
    __tablename__ = 'positions'
    __table_args__ = {'schema': 'coursework'}

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)


class Employee(db.Model):
    __tablename__ = 'employees'
    __table_args__ = {'schema': 'coursework'}

    id = db.Column(db.Integer, primary_key=True)
    surname = db.Column(db.String(50), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    patronymic = db.Column(db.String(50))
    phone = db.Column(db.String(20))
    position_id = db.Column(db.Integer, db.ForeignKey('coursework.positions.id'))
    department_id = db.Column(db.Integer, db.ForeignKey('coursework.departments.id'))

    position = db.relationship('Position', backref='employees')
    department = db.relationship('Department', backref='employees')


class User(db.Model):
    __tablename__ = 'users'
    __table_args__ = {'schema': 'coursework'}

    id = db.Column(db.Integer, primary_key=True)
    login = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey('coursework.roles.id'), nullable=False)
    employee_id = db.Column(db.Integer, db.ForeignKey('coursework.employees.id'), unique=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False)

    role = db.relationship('Role', backref='users')
    employee = db.relationship('Employee', backref='user')


class Manager(db.Model):
    __tablename__ = 'managers'
    __table_args__ = {'schema': 'coursework'}

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('coursework.employees.id'), unique=True, nullable=False)

    employee = db.relationship('Employee')


class Performer(db.Model):
    __tablename__ = 'performers'
    __table_args__ = {'schema': 'coursework'}

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('coursework.employees.id'), unique=True, nullable=False)

    employee = db.relationship('Employee')


class Task(db.Model):
    __tablename__ = 'tasks'
    __table_args__ = {'schema': 'coursework'}

    id = db.Column(db.Integer, primary_key=True)
    task_number = db.Column(db.String(30), unique=True, nullable=False)
    task_name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    issue_date = db.Column(db.Date, nullable=False)
    deadline = db.Column(db.Date, nullable=False)

    created_by = db.Column(
        db.Integer,
        db.ForeignKey('coursework.users.id'),
        nullable=False
    )

    manager_id = db.Column(
        db.Integer,
        db.ForeignKey('coursework.managers.id'),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.current_timestamp()
    )

    manager = db.relationship('Manager', backref='tasks')


class TaskIssuance(db.Model):
    __tablename__ = 'task_issuance'
    __table_args__ = (
        db.UniqueConstraint('task_id', 'performer_id', name='unique_task_performer'),
        {'schema': 'coursework'}
    )

    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('coursework.tasks.id'), nullable=False)
    manager_id = db.Column(db.Integer, db.ForeignKey('coursework.managers.id'), nullable=False)
    performer_id = db.Column(db.Integer, db.ForeignKey('coursework.performers.id'), nullable=False)
    assigned_at = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.Enum(
        'ожидается', 'в процессе', 'выполнено', 'отменено',
        name='task_status',
        schema='coursework'
    ), nullable=False)
    completion_date = db.Column(db.Date)

    task = db.relationship('Task')
    manager = db.relationship('Manager')
    performer = db.relationship('Performer')


class TaskControl(db.Model):
    __tablename__ = 'task_control'
    __table_args__ = {'schema': 'coursework'}

    id = db.Column(db.Integer, primary_key=True)
    task_issuance_id = db.Column(db.Integer, db.ForeignKey('coursework.task_issuance.id'), nullable=False)
    checked_by = db.Column(db.Integer, db.ForeignKey('coursework.users.id'), nullable=False)
    check_date = db.Column(db.DateTime, nullable=False)
    result = db.Column(db.Text, nullable=False)
    status_at_check = db.Column(db.Enum(
        'ожидается', 'в процессе', 'выполнено', 'отменено',
        name='task_status',
        schema='coursework',
        create_type=False
    ))


class Notification(db.Model):
    __tablename__ = 'notifications'
    __table_args__ = {'schema': 'coursework'}

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('coursework.users.id'), nullable=False)
    task_issuance_id = db.Column(db.Integer, db.ForeignKey('coursework.task_issuance.id'))
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False)

class AuditLog(db.Model):
    __tablename__ = 'audit_log'
    __table_args__ = {'schema': 'coursework'}

    id = db.Column(db.Integer, primary_key=True)

    event_time = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.current_timestamp()
    )

    user_login = db.Column(db.String(50), nullable=False)

    action = db.Column(db.String(20), nullable=False)

    entity_name = db.Column(db.String(50), nullable=False)

    entity_id = db.Column(db.Integer)

    details = db.Column(db.String(255))