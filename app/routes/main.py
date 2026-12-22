from flask import Blueprint, render_template, g, redirect, url_for

from app.decorators import login_required


main = Blueprint('main', __name__)


@main.route('/')
@login_required
def index():

    if g.current_user.role.name == 'администратор':
        return redirect(url_for('admin.dashboard'))

    if g.current_user.role.name == 'оператор':
        return redirect(url_for('operator.dashboard'))

    return render_template('main/index.html', user=g.current_user)