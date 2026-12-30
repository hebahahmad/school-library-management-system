import sqlite3
from datetime import date,timedelta
import pandas as pd
import plotly.express as px
import streamlit as st
from database import Library
from auth import authenticate,create_user,get_user
from analytics import summary,category_counts,monthly_counts,csv_bytes,reminder

st.set_page_config(page_title="School Library",page_icon="📚",layout="wide")
lib=Library()

def save(action,*args,**kwargs):
    try:
        action(*args,**kwargs)
        st.session_state["notice"]="Changes saved."
        st.rerun()
    except (ValueError,PermissionError):
        # Display validated business-rule errors, never raw database errors.
        st.error(str(__import__("sys").exc_info()[1]))
    except sqlite3.IntegrityError:
        st.error("This code or username already exists, or the record is invalid.")
    except sqlite3.OperationalError:
        st.error("Database temporarily unavailable. Please try again.")

def table(rows,filename,fields=None):
    df=pd.DataFrame(rows)
    if fields and not df.empty:
        df=df[fields]
    if df.empty:
        st.info("No matching records.")
    else:
        st.dataframe(df,hide_index=True,use_container_width=True)
        st.download_button("Export CSV",csv_bytes(df.to_dict("records")),filename+".csv","text/csv",key="csv_"+filename)

def login():
    st.title("📚 School Library")
    st.caption("Staff sign-in")
    if not lib.rows("SELECT 1 FROM users LIMIT 1"):
        st.info("An administrator must initialize an account using the setup command in the README.")
    with st.form("login",clear_on_submit=True):
        username=st.text_input("Username",max_chars=64)
        password=st.text_input("Password",type="password",max_chars=256)
        if st.form_submit_button("Sign in",type="primary"):
            user=authenticate(lib,username,password)
            if user:
                st.session_state["user"]=user["username"]
                st.rerun()
            else:
                st.error("Sign-in failed. Check your credentials or wait before trying again.")

def students_page():
    st.header("Students")
    search=st.text_input("Search by name, code or classroom")
    table(lib.students(search),"students",["code","name","classroom","active"])
    records=lib.students()
    with st.expander("Add or edit student",expanded=True):
        options={r["id"]:r for r in records}
        selected=st.selectbox("Student record",[None]+list(options),format_func=lambda k: "New student" if k is None else options[k]["code"]+" | "+options[k]["name"])
        r=options.get(selected,{})
        with st.form("student_"+str(selected)):
            code=st.text_input("Student code",r.get("code",""),max_chars=150)
            name=st.text_input("Display name",r.get("name",""),max_chars=150)
            classroom=st.text_input("Classroom or grade",r.get("classroom",""),max_chars=150)
            active=st.checkbox("Active",value=bool(r.get("active",1)))
            if st.form_submit_button("Save student",type="primary"):
                save(lib.save_student,code,name,classroom,active,selected)

def books_page():
    st.header("Book catalog")
    search=st.text_input("Search title, author, category or catalog code")
    table(lib.books(search),"books",["code","title","author","category","copies","available","active"])
    options={r["id"]:r for r in lib.books()}
    with st.expander("Add or edit book",expanded=True):
        selected=st.selectbox("Book record",[None]+list(options),format_func=lambda k: "New book" if k is None else options[k]["code"]+" | "+options[k]["title"])
        r=options.get(selected,{})
        with st.form("book_"+str(selected)):
            code=st.text_input("Catalog code",r.get("code",""),max_chars=150)
            title=st.text_input("Title",r.get("title",""),max_chars=150)
            author=st.text_input("Author",r.get("author",""),max_chars=150)
            category=st.text_input("Category",r.get("category",""),max_chars=150)
            copies=st.number_input("Total copies",min_value=1,value=int(r.get("copies",1)),step=1)
            active=st.checkbox("Active",value=bool(r.get("active",1)))
            if st.form_submit_button("Save book",type="primary"):
                save(lib.save_book,code,title,author,category,copies,active,selected)

def circulation():
    st.header("Circulation")
    left,right=st.columns(2)
    with left:
        st.subheader("Check out")
        students={r["id"]:r for r in lib.students() if r["active"]}
        books={r["id"]:r for r in lib.books() if r["active"] and r["available"]>0}
        if students and books:
            with st.form("checkout"):
                student=st.selectbox("Student",list(students),format_func=lambda k: students[k]["code"]+" | "+students[k]["name"])
                book=st.selectbox("Book",list(books),format_func=lambda k: books[k]["title"]+f" ({books[k]['available']} available)")
                start=st.date_input("Checkout date",date.today(),max_value=date.today())
                due=st.date_input("Due date",date.today()+timedelta(days=14))
                if st.form_submit_button("Check out",type="primary"):
                    save(lib.checkout,student,book,start,due)
        else:
            st.info("Add active students and available books first.")
    with right:
        st.subheader("Check in")
        opened={r["id"]:r for r in lib.loans() if r["returned"] is None}
        if opened:
            with st.form("checkin"):
                loan=st.selectbox("Open loan",list(opened),format_func=lambda k: f"{opened[k]['student']} | {opened[k]['title']} | #{k}")
                returned=st.date_input("Return date",date.today(),max_value=date.today())
                if st.form_submit_button("Check in",type="primary"):
                    save(lib.checkin,loan,returned)
        else:
            st.info("No books are currently checked out.")
    st.subheader("Loan history")
    status=st.selectbox("Status",["All","Open","Overdue","Returned"])
    query=st.text_input("Search loans")
    table(lib.loans(status,query),"loans",["id","student_code","student","title","book_code","checked_out","due","returned","status"])

def overdue():
    st.header("Overdue books")
    rows=lib.loans("Overdue",st.text_input("Search overdue loans"))
    table(rows,"overdue",["student_code","student","classroom","title","due","status"])
    if rows:
        options={r["id"]:r for r in rows}
        key=st.selectbox("Choose a loan for a parent reminder",list(options),format_func=lambda k: options[k]["student"]+" | "+options[k]["title"]+f" | #{k}")
        draft=reminder(options[key])
        st.text_area("Review and copy draft",draft,height=240,key="draft_"+str(key))
        st.caption("Draft only. No message is sent. Review it and use your school's approved communication system.")

def dashboard():
    st.header("Library dashboard")
    students,books,loans=lib.students(),lib.books(),lib.loans()
    for col,(label,value) in zip(st.columns(4),summary(students,books,loans).items()):
        col.metric(label,value)
    c1,c2=st.columns(2)
    with c1:
        st.subheader("Loans by category")
        counts=category_counts(loans)
        if counts.empty:
            st.info("No borrowing history yet.")
        else:
            st.plotly_chart(px.bar(counts,x="category",y="loans",color_discrete_sequence=["#247C83"]),use_container_width=True)
    with c2:
        st.subheader("Monthly borrowing")
        months=monthly_counts(loans)
        if not months.empty:
            st.plotly_chart(px.line(months,x="month",y="loans",markers=True,color_discrete_sequence=["#247C83"]),use_container_width=True)
        else:
            st.info("No borrowing history yet.")
    st.subheader("Category report")
    table(category_counts(loans).to_dict("records"),"category_report")

def accounts(user):
    if user["role"]!="admin":
        st.error("Administrator access required.")
        return
    st.header("Staff accounts")
    st.dataframe(pd.DataFrame(lib.rows("SELECT username,role FROM users ORDER BY username")),hide_index=True)
    with st.form("account",clear_on_submit=True):
        username=st.text_input("New username",max_chars=64)
        password=st.text_input("New password (12+ characters)",type="password",max_chars=256)
        role=st.selectbox("Role",["teacher","admin"])
        if st.form_submit_button("Create staff account"):
            save(create_user,lib,username,password,role,user["username"])

user=get_user(lib,st.session_state.get("user",""))
if not user:
    login()
    st.stop()
st.sidebar.title("📚 School Library")
st.sidebar.caption(f"Signed in as {user['username']} ({user['role']})")
if st.sidebar.button("Sign out"):
    st.session_state.clear()
    st.rerun()
pages={"Dashboard":dashboard,"Students":students_page,"Books":books_page,"Circulation":circulation,"Overdue & reminders":overdue}
if user["role"]=="admin":
    pages["Staff accounts"]=lambda: accounts(user)
page=st.sidebar.radio("Navigation",list(pages))
if "notice" in st.session_state:
    st.success(st.session_state.pop("notice"))
pages[page]()
