import hashlib
import hmac
import secrets
import time

ROUNDS=600_000

def hash_password(password):
    if not 12<=len(password)<=256:
        raise ValueError("Use 12 to 256 characters.")
    salt=secrets.token_bytes(16)
    digest=hashlib.pbkdf2_hmac("sha256",password.encode(),salt,ROUNDS)
    return "$".join(("pbkdf2_sha256",str(ROUNDS),salt.hex(),digest.hex()))

def verify_password(password,encoded):
    if len(password)>256:
        return False
    try:
        method,rounds,salt,digest=encoded.split("$")
        if method!="pbkdf2_sha256" or int(rounds)!=ROUNDS:
            return False
        result=hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),int(rounds))
        return hmac.compare_digest(result.hex(),digest)
    except (ValueError,AttributeError):
        return False

def create_user(library,username,password,role,actor=None):
    key=username.strip().casefold()
    if not key or len(key)>64 or not all(c.isalnum() or c in "._-" for c in key):
        raise ValueError("Use letters, numbers, dots, underscores or hyphens.")
    if role not in ("admin","teacher"):
        raise ValueError("Invalid role.")
    hashed=hash_password(password)
    with library.connect(True) as db:
        if actor is None:
            if role!="admin" or db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
                raise PermissionError("Initial administrator already exists.")
        elif not db.execute("SELECT 1 FROM users WHERE username=? AND role='admin'",(actor,)).fetchone():
            raise PermissionError("Administrator required.")
        db.execute("INSERT INTO users VALUES(?,?,?)",(key,hashed,role))

def get_user(library,username):
    rows=library.rows("SELECT username,role FROM users WHERE username=?",(username,))
    return rows[0] if rows else None

def authenticate(library,username,password,now=None):
    key=username.strip().casefold()
    if not key or len(key)>64:
        return None
    now=time.time() if now is None else now
    with library.connect(True) as db:
        attempt=db.execute("SELECT * FROM attempts WHERE username=?",(key,)).fetchone()
        if attempt and attempt["blocked"]>now:
            return None
        user=db.execute("SELECT * FROM users WHERE username=?",(key,)).fetchone()
        dummy="$".join(("pbkdf2_sha256",str(ROUNDS),"00"*16,"00"*32))
        valid=verify_password(password,user["password_hash"] if user else dummy)
        if user and valid:
            db.execute("DELETE FROM attempts WHERE username=?",(key,))
            return {"username":user["username"],"role":user["role"]}
        if user:
            count=(attempt["failures"] if attempt and not attempt["blocked"] else 0)+1
            db.execute("INSERT OR REPLACE INTO attempts VALUES(?,?,?)",(key,count,now+300 if count>=5 else 0))
        return None
