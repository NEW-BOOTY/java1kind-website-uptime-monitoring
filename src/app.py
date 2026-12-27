# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""JAVA1KIND™ Website Uptime Monitoring Platform | J1K-MS-WUM-002 | v1.0.0"""
import os, secrets, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

DATA_DIR = Path(os.environ.get('DATA_DIR', Path.home() / '.java1kind' / 'J1K-MS-WUM-002'))
DATA_DIR.mkdir(parents=True, exist_ok=True)
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', secrets.token_hex(32))
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', f'sqlite:///{DATA_DIR}/app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['BRAND_NAME'] = os.environ.get('BRAND_NAME', 'Uptime Monitor')
db = SQLAlchemy(app); login_manager = LoginManager(app); login_manager.login_view = 'login'

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    def set_password(self, p): self.password_hash = generate_password_hash(p)
    def check_password(self, p): return check_password_hash(self.password_hash, p)

class MonitoredSite(db.Model):
    __tablename__ = 'monitored_sites'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    url = db.Column(db.String(500), unique=True, nullable=False)
    check_interval_minutes = db.Column(db.Integer, default=5)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Check(db.Model):
    __tablename__ = 'checks'
    id = db.Column(db.Integer, primary_key=True)
    site_id = db.Column(db.Integer, db.ForeignKey('monitored_sites.id'))
    checked_at = db.Column(db.DateTime, default=datetime.utcnow)
    status_code = db.Column(db.Integer)
    response_time_ms = db.Column(db.Integer)
    is_up = db.Column(db.Boolean, default=True)
    error_message = db.Column(db.Text)

class Incident(db.Model):
    __tablename__ = 'incidents'
    id = db.Column(db.Integer, primary_key=True)
    site_id = db.Column(db.Integer, db.ForeignKey('monitored_sites.id'))
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_at = db.Column(db.DateTime)
    description = db.Column(db.Text)
    is_resolved = db.Column(db.Boolean, default=False)

class Alert(db.Model):
    __tablename__ = 'alerts'
    id = db.Column(db.Integer, primary_key=True)
    site_id = db.Column(db.Integer, db.ForeignKey('monitored_sites.id'))
    alert_type = db.Column(db.String(50), default='email')
    is_enabled = db.Column(db.Boolean, default=True)

@login_manager.user_loader
def load_user(uid): return db.session.get(User, int(uid))
def first_run(): return User.query.count() == 0

@app.before_request
def check_setup():
    if request.endpoint in ('setup','static'): return
    if first_run(): return redirect(url_for('setup'))

@app.route('/setup', methods=['GET','POST'])
def setup():
    if not first_run(): return redirect(url_for('dashboard'))
    if request.method == 'POST':
        u,e,p = request.form.get('username','').strip(), request.form.get('email','').strip(), request.form.get('password','')
        if not (u and e and p): flash('All fields required.','error'); return render_template('setup.html', brand=app.config['BRAND_NAME'])
        user=User(username=u,email=e); user.set_password(p); db.session.add(user); db.session.commit()
        flash('Admin created.','success'); return redirect(url_for('login'))
    return render_template('setup.html', brand=app.config['BRAND_NAME'])

@app.route('/login', methods=['GET','POST'])
def login():
    if current_user.is_authenticated: return redirect(url_for('dashboard'))
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form.get('username','').strip()).first()
        if user and user.check_password(request.form.get('password','')): login_user(user); return redirect(url_for('dashboard'))
        flash('Invalid credentials.','error')
    return render_template('login.html', brand=app.config['BRAND_NAME'])

@app.route('/logout')
@login_required
def logout(): logout_user(); return redirect(url_for('login'))

@app.route('/')
@login_required
def dashboard():
    total = MonitoredSite.query.count()
    total_checks = Check.query.count()
    up_checks = Check.query.filter_by(is_up=True).count()
    uptime = round((up_checks/total_checks*100) if total_checks else 100.0, 1)
    stats = dict(total_sites=total, active=MonitoredSite.query.filter_by(is_active=True).count(),
                 open_incidents=Incident.query.filter_by(is_resolved=False).count(),
                 total_checks=total_checks, uptime_pct=uptime)
    return render_template('dashboard.html', brand=app.config['BRAND_NAME'], stats=stats,
                           recent=Check.query.order_by(Check.checked_at.desc()).limit(10).all())

@app.route('/sites', methods=['GET','POST'])
@login_required
def sites():
    if request.method == 'POST':
        n,u = request.form.get('name','').strip(), request.form.get('url','').strip()
        if n and u:
            db.session.add(MonitoredSite(name=n, url=u, check_interval_minutes=int(request.form.get('interval',5)))); db.session.commit()
            flash('Site added.','success')
    return render_template('sites.html', brand=app.config['BRAND_NAME'], sites=MonitoredSite.query.order_by(MonitoredSite.created_at.desc()).all())

@app.route('/sites/<int:sid>/check', methods=['POST'])
@login_required
def run_check(sid):
    site = db.session.get(MonitoredSite, sid)
    if not site: flash('Not found.','error'); return redirect(url_for('sites'))
    if urllib.parse.urlparse(site.url).scheme not in ('http', 'https'):
        flash('Site URL must start with http:// or https://', 'error'); return redirect(url_for('sites'))
    started = time.monotonic(); status_code = None; error = None
    try:
        req = urllib.request.Request(site.url, headers={'User-Agent': 'JAVA1KIND-UptimeMonitor/1.0'})
        with urllib.request.urlopen(req, timeout=10) as resp:
            status_code = resp.status; resp.read(1024)
    except urllib.error.HTTPError as exc:
        status_code = exc.code; error = f'HTTP {exc.code}'
    except Exception as exc:  # DNS, TLS, timeout, connection errors are real DOWN results
        error = str(exc)[:500]
    elapsed_ms = int((time.monotonic() - started) * 1000)
    is_up = status_code is not None and status_code < 400
    chk = Check(site_id=sid, is_up=is_up, status_code=status_code,
                response_time_ms=elapsed_ms, error_message=None if is_up else error)
    db.session.add(chk)
    if not is_up: db.session.add(Incident(site_id=sid, description=f'Check failed: {error or status_code}'))
    db.session.commit()
    flash(f'Check: {"UP" if is_up else "DOWN"}', 'success' if is_up else 'error')
    return redirect(url_for('sites'))

@app.route('/incidents')
@login_required
def incidents():
    return render_template('incidents.html', brand=app.config['BRAND_NAME'], incidents=Incident.query.order_by(Incident.started_at.desc()).all())

@app.route('/incidents/<int:iid>/resolve', methods=['POST'])
@login_required
def resolve_incident(iid):
    inc = db.session.get(Incident, iid)
    if inc: inc.is_resolved=True; inc.resolved_at=datetime.utcnow(); db.session.commit(); flash('Resolved.','success')
    return redirect(url_for('incidents'))

def create_app(testing=False):
    if testing: app.config.update(TESTING=True, SQLALCHEMY_DATABASE_URI='sqlite:///:memory:', WTF_CSRF_ENABLED=False)
    with app.app_context(): db.create_all()
    return app

if __name__ == '__main__':
    with app.app_context(): db.create_all()
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT',5102)), debug=False)
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
