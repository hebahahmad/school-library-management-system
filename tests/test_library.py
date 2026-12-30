from concurrent.futures import ThreadPoolExecutor
from datetime import date
import sqlite3
import pytest
from database import Library
from demo import seed_demo
from analytics import summary, category_counts, monthly_counts, csv_bytes, reminder

@pytest.fixture
def sample(tmp_path):
    lib=Library(tmp_path/"test.sqlite3")
    s=lib.save_student("S1","Demo Reader","Grade 2")
    b=lib.save_book("B1","Demo Book","Demo Author","Science",1)
    return lib,s,b

def test_checkout_and_return(sample):
    lib,s,b=sample
    loan=lib.checkout(s,b,"2026-01-01","2026-01-15")
    assert lib.books()[0]["available"]==0
    assert lib.loans(today="2026-01-15")[0]["status"]=="Open"
    assert lib.loans(today="2026-01-16")[0]["status"]=="Overdue"
    with pytest.raises(ValueError): lib.checkout(s,b,"2026-01-02","2026-01-16")
    lib.checkin(loan,"2026-01-17")
    assert lib.books()[0]["available"]==1
    assert lib.loans(today="2026-01-17")[0]["status"]=="Returned"
    with pytest.raises(ValueError): lib.checkin(loan,"2026-01-18")

def test_invalid_dates_and_missing_records(sample):
    lib,s,b=sample
    with pytest.raises(ValueError): lib.checkout(s,b,"2026-01-05","2026-01-01")
    with pytest.raises(ValueError): lib.checkout(999,b,"2026-01-01","2026-01-05")
    with pytest.raises(ValueError): lib.checkout(s,b,"bad","2026-01-05")
    loan=lib.checkout(s,b,"2026-01-01","2026-01-05")
    with pytest.raises(ValueError): lib.checkin(loan,"2025-01-01")

def test_archive_and_edit(sample):
    lib,s,b=sample
    loan=lib.checkout(s,b,"2026-01-01","2026-01-05")
    with pytest.raises(ValueError): lib.save_student("S1","Demo Reader","Grade 2",False,s)
    with pytest.raises(ValueError): lib.save_book("B1","Demo Book","Demo Author","Science",1,False,b)
    lib.checkin(loan,"2026-01-05")
    lib.save_student("S1","Updated Reader","Grade 3",False,s)
    assert lib.students("updated")[0]["active"]==0
    with pytest.raises(ValueError): lib.checkout(s,b,"2026-01-06","2026-01-10")
    lib.save_book("B1","New title","Demo Author","Science",2,False,b)
    assert lib.books("new")[0]["copies"]==2

def test_duplicate_and_injection(sample):
    lib,s,b=sample
    with pytest.raises(sqlite3.IntegrityError): lib.save_student("s1","Demo","Grade 1")
    payload="x'); DROP TABLE students; --"
    lib.save_student("S2",payload,"Grade 1")
    assert lib.students(payload)[0]["name"]==payload
    assert len(lib.students())==2

def test_concurrent_checkout(sample):
    lib,s,b=sample
    def attempt(_):
        try:
            lib.checkout(s,b,"2026-01-01","2026-01-05")
            return True
        except ValueError:
            return False
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(pool.map(attempt,range(2)))==1

def test_demo_and_analytics(tmp_path):
    lib=Library(tmp_path/"demo.sqlite3")
    today=date(2026,1,29)
    assert seed_demo(lib,today)
    assert not seed_demo(lib,today)
    loans=lib.loans(today=today)
    assert summary(lib.students(),lib.books(),loans)=={"Active students":8,"Available copies":11,"On loan":5,"Overdue":3}
    assert category_counts(loans)["loans"].sum()==8
    assert monthly_counts(loans)["loans"].sum()==8
    overdue=lib.loans("Overdue",today=today)
    assert len(overdue)==3
    assert overdue[0]["title"] in reminder(overdue[0])
    with pytest.raises(ValueError): reminder(lib.loans("Returned",today=today)[0])

def test_csv_protection():
    exported=csv_bytes([{"name":"=SUM(1,2)","other":"  +3","ordinary":"Demo"}]).decode("utf-8-sig")
    assert "'=SUM" in exported and "'  +3" in exported and "Demo" in exported

def test_empty_analytics():
    assert category_counts([]).empty and monthly_counts([]).empty
