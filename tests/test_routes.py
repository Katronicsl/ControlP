from types import SimpleNamespace
from datetime import date, timedelta

import pytest

from app import create_app
from app.models import db, User, Role, Department, Position, Manager, Task
from werkzeug.security import generate_password_hash, check_password_hash

import app.routes.auth as auth_routes
import app.routes.admin as admin_routes
import app.routes.operator as operator_routes


class FakeQuery:
    def __init__(self, result=None):
        self.result = result

    def filter_by(self, **kwargs):
        return self

    def order_by(self, *args):
        return self

    def join(self, *args):
        return self

    def all(self):
        return self.result if isinstance(self.result, list) else []

    def first(self):
        return self.result if not isinstance(self.result, list) else None


@pytest.fixture
def app():
    app = create_app()
    app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False,
        SECRET_KEY='test-secret-key'
    )

    ctx = app.app_context()
    ctx.push()

    yield app

    ctx.pop()

@pytest.fixture
def client(app):
    return app.test_client()


def make_admin():
    return SimpleNamespace(
        id=1,
        is_active=True,
        role=SimpleNamespace(name='администратор')
    )


def make_operator():
    return SimpleNamespace(
        id=2,
        is_active=True,
        role=SimpleNamespace(name='оператор')
    )




def test_login_success(client, monkeypatch):
    user = SimpleNamespace(
        id=10,
        login='test.user',
        password=generate_password_hash('Password123!'),
        is_active=True,
        role=SimpleNamespace(name='оператор')
    )

    monkeypatch.setattr(
        auth_routes.User,
        'query',
        FakeQuery(user)
    )

    monkeypatch.setattr(
        auth_routes,
        'render_template',
        lambda *args, **kwargs: 'LOGIN PAGE'
    )

    response = client.post('/login', data={
        'login': 'test.user',
        'password': 'Password123!'
    })

    assert response.status_code == 302

    with client.session_transaction() as session:
        assert session['user_id'] == 10




def test_login_wrong_password(client, monkeypatch):
    user = SimpleNamespace(
        id=10,
        login='test.user',
        password=generate_password_hash('Password123!'),
        is_active=True,
        role=SimpleNamespace(name='оператор')
    )

    monkeypatch.setattr(
        auth_routes.User,
        'query',
        FakeQuery(user)
    )

    monkeypatch.setattr(
        auth_routes,
        'render_template',
        lambda *args, **kwargs: 'LOGIN PAGE'
    )

    response = client.post('/login', data={
        'login': 'test.user',
        'password': 'WrongPassword!'
    })

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert 'user_id' not in session



def test_admin_create_user_success(client, app, monkeypatch):
    admin = make_admin()

    role = SimpleNamespace(
        id=1,
        name='исполнитель'
    )

    added_objects = []

    monkeypatch.setattr(
        admin_routes.Role,
        'query',
        FakeQuery([role])
    )
    monkeypatch.setattr(
        admin_routes.Department,
        'query',
        FakeQuery([])
    )
    monkeypatch.setattr(
        admin_routes.Position,
        'query',
        FakeQuery([])
    )
    monkeypatch.setattr(
        admin_routes.User,
        'query',
        FakeQuery(None)
    )
    monkeypatch.setattr(
        admin_routes,
        'render_template',
        lambda *args, **kwargs: 'USER CREATED'
    )

    with app.app_context():
        monkeypatch.setattr(
            db.session,
            'get',
            lambda model, object_id: admin if model is User else role
        )
        monkeypatch.setattr(
            db.session,
            'add',
            lambda obj: added_objects.append(obj)
        )
        monkeypatch.setattr(db.session, 'flush', lambda: None)
        monkeypatch.setattr(db.session, 'commit', lambda: None)

        with client.session_transaction() as session:
            session['user_id'] = admin.id

        response = client.post('/admin/users/create', data={
            'surname': 'Иванов',
            'first_name': 'Иван',
            'patronymic': 'Иванович',
            'phone': '89990000000',
            'role_id': '1'
        })

    assert response.status_code == 200
    assert response.data == b'USER CREATED'
    assert len(added_objects) == 3


def test_admin_create_user_without_surname(client, app, monkeypatch):
    admin = make_admin()
    added_objects = []

    monkeypatch.setattr(
        admin_routes.Role,
        'query',
        FakeQuery([])
    )
    monkeypatch.setattr(
        admin_routes.Department,
        'query',
        FakeQuery([])
    )
    monkeypatch.setattr(
        admin_routes.Position,
        'query',
        FakeQuery([])
    )
    monkeypatch.setattr(
        admin_routes,
        'render_template',
        lambda *args, **kwargs: 'USER FORM'
    )

    with app.app_context():
        monkeypatch.setattr(
            db.session,
            'get',
            lambda model, object_id: admin
        )
        monkeypatch.setattr(
            db.session,
            'add',
            lambda obj: added_objects.append(obj)
        )

        with client.session_transaction() as session:
            session['user_id'] = admin.id

        response = client.post('/admin/users/create', data={
            'surname': '',
            'first_name': 'Иван',
            'role_id': '1'
        })

    assert response.status_code == 200
    assert response.data == b'USER FORM'
    assert len(added_objects) == 0


def test_operator_create_task_success(client, app, monkeypatch):
    operator = make_operator()

    manager = SimpleNamespace(
        id=5,
        employee=SimpleNamespace(id=20)
    )

    added_objects = []

    monkeypatch.setattr(
        operator_routes.Manager,
        'query',
        FakeQuery([manager])
    )
    monkeypatch.setattr(
        operator_routes.Task,
        'query',
        FakeQuery(None)
    )

    with app.app_context():
        def fake_get(model, object_id):
            if model is User:
                return operator
            if model is Manager:
                return manager
            return None

        monkeypatch.setattr(db.session, 'get', fake_get)
        monkeypatch.setattr(
            db.session,
            'add',
            lambda obj: added_objects.append(obj)
        )
        monkeypatch.setattr(db.session, 'commit', lambda: None)

        with client.session_transaction() as session:
            session['user_id'] = operator.id

        response = client.post('/operator/tasks/create', data={
            'task_number': 'Т-001',
            'task_name': 'Проверка документов',
            'description': 'Проверить документы',
            'deadline': (date.today() + timedelta(days=5)).isoformat(),
            'manager_id': '5'
        })

    assert response.status_code == 302
    assert len(added_objects) == 1
    assert added_objects[0].task_number == 'Т-001'




def test_operator_create_task_without_number(client, app, monkeypatch):
    operator = make_operator()

    manager = SimpleNamespace(
        id=5,
        employee=SimpleNamespace(id=20)
    )

    added_objects = []

    monkeypatch.setattr(
        operator_routes.Manager,
        'query',
        FakeQuery([manager])
    )

    with app.app_context():
        monkeypatch.setattr(
            db.session,
            'get',
            lambda model, object_id: operator
        )
        monkeypatch.setattr(
            db.session,
            'add',
            lambda obj: added_objects.append(obj)
        )

        monkeypatch.setattr(
            operator_routes,
            'render_template',
            lambda *args, **kwargs: 'TASK FORM'
        )

        with client.session_transaction() as session:
            session['user_id'] = operator.id

        response = client.post('/operator/tasks/create', data={
            'task_number': '',
            'task_name': 'Проверка документов',
            'description': 'Проверить документы',
            'deadline': (date.today() + timedelta(days=5)).isoformat(),
            'manager_id': '5'
        })

    assert response.status_code == 200
    assert response.data == b'TASK FORM'
    assert len(added_objects) == 0




def test_generate_temporary_password():
    password = admin_routes.generate_temporary_password()

    assert len(password) == 16
    assert any(char.isupper() for char in password)
    assert any(char.islower() for char in password)
    assert any(char.isdigit() for char in password)
    assert any(char in '!@#$%&*' for char in password)