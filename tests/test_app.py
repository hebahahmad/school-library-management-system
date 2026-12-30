import secrets
from pathlib import Path
from streamlit.testing.v1 import AppTest
from database import Library
from auth import create_user
from demo import seed_demo

def test_login_navigation_logout(tmp_path,monkeypatch):
    db=tmp_path/"ui.sqlite3"
    monkeypatch.setenv("LIBRARY_DB_PATH",str(db))
    lib=Library(db)
    password=secrets.token_urlsafe(24)
    create_user(lib,"demo_admin",password,"admin")
    seed_demo(lib)
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=30).run()
    assert not app.exception
    assert not app.metric
    app.text_input[0].input("demo_admin")
    app.text_input[1].input(password)
    app.button[0].click().run()
    assert not app.exception
    assert len(app.metric)==4
    for page in ("Students","Books","Circulation","Overdue & reminders","Staff accounts"):
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception
    app.sidebar.button[0].click().run()
    assert not app.exception and not app.metric
