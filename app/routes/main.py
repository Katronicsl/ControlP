from flask import Blueprint, render_template, g
from app.decorators import login_required

main = Blueprint('main', __name__)


@main.route('/')
@login_required
def index():
    return render_template('main/index.html', user=g.current_user)