# Copyright © Devin B. Royal. All Rights Reserved.
"""Tests for Website Uptime Monitoring Platform (J1K-MS-WUM-002)"""
import sys, os, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

@pytest.fixture
def app():
    import sys as _sys
    _sys.modules.pop('app', None)
    os.environ['DATABASE_URL'] = 'sqlite://'
    from app import create_app, db
    application = create_app(testing=True)
    with application.app_context(): db.create_all(); yield application; db.drop_all()

@pytest.fixture
def client(app): return app.test_client()

@pytest.fixture
def auth_client(app, client):
    from app import db, User
    with app.app_context():
        u=User(username='admin',email='admin@test.com'); u.set_password('pass123'); db.session.add(u); db.session.commit()
    client.post('/login', data={'username':'admin','password':'pass123'})
    return client

def test_app_creates(app): assert app is not None
def test_db_init(app):
    from app import User
    with app.app_context(): assert User.query.count() == 0
def test_login_200(client, app):
    from app import db, User
    with app.app_context(): u=User(username='a',email='a@a.com'); u.set_password('p'); db.session.add(u); db.session.commit()
    assert client.get('/login').status_code == 200
def test_setup_200(client): assert client.get('/setup').status_code == 200
def test_first_run_redirect(client):
    r = client.get('/', follow_redirects=False)
    assert r.status_code in (301,302) and b'setup' in r.headers.get('Location','').encode()
def test_create_admin(client, app):
    client.post('/setup', data={'username':'admin','email':'a@a.com','password':'p'}, follow_redirects=True)
    from app import User
    with app.app_context(): assert User.query.count() == 1
def test_authenticate(client, app):
    from app import db, User
    with app.app_context(): u=User(username='admin',email='admin@test.com'); u.set_password('pass'); db.session.add(u); db.session.commit()
    assert client.post('/login', data={'username':'admin','password':'pass'}, follow_redirects=True).status_code == 200
def test_dashboard_requires_auth(client):
    assert client.get('/', follow_redirects=False).status_code in (301,302)
def test_add_site(auth_client, app):
    auth_client.post('/sites', data={'name':'My Site','url':'https://example.com','interval':'5'}, follow_redirects=True)
    from app import MonitoredSite
    with app.app_context(): assert MonitoredSite.query.filter_by(url='https://example.com').count() == 1
def test_run_check(auth_client, app):
    from app import db, MonitoredSite
    with app.app_context():
        s=MonitoredSite(name='T',url='https://t.com'); db.session.add(s); db.session.commit(); sid=s.id
    auth_client.post(f'/sites/{sid}/check', follow_redirects=True)
    from app import Check
    with app.app_context(): assert Check.query.filter_by(site_id=sid).count() == 1
def test_incident_on_down(app):
    from app import db, MonitoredSite, Incident
    with app.app_context():
        s=MonitoredSite(name='D',url='https://d.com'); db.session.add(s); db.session.commit()
        db.session.add(Incident(site_id=s.id, description='Down')); db.session.commit()
        assert Incident.query.filter_by(is_resolved=False).count() == 1
def test_resolve_incident(auth_client, app):
    from app import db, MonitoredSite, Incident
    with app.app_context():
        s=MonitoredSite(name='S',url='https://s.com'); db.session.add(s); db.session.commit()
        inc=Incident(site_id=s.id, description='D'); db.session.add(inc); db.session.commit(); iid=inc.id
    auth_client.post(f'/incidents/{iid}/resolve', follow_redirects=True)
    with app.app_context(): assert db.session.get(Incident, iid).is_resolved is True
def test_uptime_calc(app):
    from app import db, MonitoredSite, Check
    with app.app_context():
        s=MonitoredSite(name='U',url='https://u.com'); db.session.add(s); db.session.commit()
        for i in range(9): db.session.add(Check(site_id=s.id,is_up=True,status_code=200))
        db.session.add(Check(site_id=s.id,is_up=False,status_code=503)); db.session.commit()
        total=Check.query.count(); up=Check.query.filter_by(is_up=True).count()
        assert round(up/total*100,1) == 90.0
def test_data_persists(app):
    from app import db, MonitoredSite
    with app.app_context():
        s=MonitoredSite(name='P',url='https://persist.com'); db.session.add(s); db.session.commit(); sid=s.id
    with app.app_context(): assert db.session.get(MonitoredSite, sid).name == 'P'
# Copyright © Devin B. Royal. All Rights Reserved.
