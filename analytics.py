import pandas as pd

def summary(students,books,loans):
    return {"Active students":sum(s["active"] for s in students),
            "Available copies":sum(b["available"] for b in books if b["active"]),
            "On loan":sum(l["returned"] is None for l in loans),
            "Overdue":sum(l["status"]=="Overdue" for l in loans)}

def category_counts(loans):
    frame=pd.DataFrame(loans)
    if frame.empty:
        return pd.DataFrame(columns=["category","loans"])
    return frame.groupby("category").size().reset_index(name="loans").sort_values("loans",ascending=False)

def monthly_counts(loans):
    frame=pd.DataFrame(loans)
    if frame.empty:
        return pd.DataFrame(columns=["month","loans"])
    frame["month"]=pd.to_datetime(frame["checked_out"]).dt.to_period("M").astype(str)
    return frame.groupby("month").size().reset_index(name="loans")

def safe_cell(value):
    if isinstance(value,str) and (value[:1] in ("\t","\r","\n") or value.lstrip().startswith(("=","+","-","@"))):
        return "'"+value
    return value

def csv_bytes(rows):
    return pd.DataFrame(rows).map(safe_cell).to_csv(index=False).encode("utf-8-sig")

def reminder(loan):
    if loan["status"]!="Overdue":
        raise ValueError("Only overdue loans need reminders.")
    return (f"Subject: Classroom library book reminder\n\nDear Parent or Guardian,\n\n"
            f"Our records show that {loan['student']} has not yet returned "
            f"the library book '{loan['title']}', due on {loan['due']}. "
            "Please return the book when possible so your child can borrow another. "
            "If you have already returned it, thank you and please disregard this reminder.\n\n"
            "Thank you,\nSchool Library")
