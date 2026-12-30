from datetime import date,timedelta

def seed_demo(library,today=None):
    """Only fictional records; skip a nonempty database."""
    today=today or date.today()
    if library.students() or library.books():
        return False
    students=[library.save_student(f"DEMO-{i:02}",f"Demo Student {i:02}",f"Grade {1+i%4}") for i in range(1,9)]
    catalog=[("The Moon Garden","Fiction"),("Cloud Detectives","Mystery"),("A Robot's First Day","Science"),("Tiny Ocean Explorers","Science"),("The Paper Castle","Fiction"),("Counting Stars","Math"),("A Map of Tomorrow","Adventure"),("The Kindness Tree","Fiction")]
    books=[library.save_book(f"DEMO-B{i:02}",title,"Demo Author",category,2) for i,(title,category) in enumerate(catalog,1)]
    for i in range(8):
        start=today-timedelta(days=28-i*3)
        loan=library.checkout(students[i],books[i],start,start+timedelta(days=14))
        if i in (0,3,5):
            library.checkin(loan,start+timedelta(days=7))
    return True
