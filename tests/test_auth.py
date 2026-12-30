import secrets
import pytest
from database import Library
from auth import authenticate,create_user,hash_password,verify_password,get_user

def test_hashing():
    pw=secrets.token_urlsafe(24)
    a,b=hash_password(pw),hash_password(pw)
    assert a!=b and pw not in a
    assert verify_password(pw,a)
    assert not verify_password(pw+"wrong",a)
    assert not verify_password(pw,"malformed")
    with pytest.raises(ValueError): hash_password("short")

def test_roles_and_rate_limit(tmp_path):
    lib=Library(tmp_path/"auth.sqlite3")
    pw=secrets.token_urlsafe(24)
    assert not authenticate(lib,"missing",pw)
    create_user(lib,"Admin",pw,"admin")
    assert authenticate(lib," ADMIN ",pw)["role"]=="admin"
    assert "password_hash" not in get_user(lib,"admin")
    with pytest.raises(PermissionError): create_user(lib,"second",pw,"admin")
    create_user(lib,"teacher",pw,"teacher",actor="admin")
    with pytest.raises(PermissionError): create_user(lib,"other",pw,"teacher",actor="teacher")
    for _ in range(5):
        assert authenticate(lib,"teacher",pw+"wrong",now=1000) is None
    assert authenticate(lib,"teacher",pw,now=1001) is None
    assert authenticate(lib,"teacher",pw,now=1301)["role"]=="teacher"
