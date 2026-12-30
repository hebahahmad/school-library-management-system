import argparse
from getpass import getpass
from database import Library
from auth import create_user
from demo import seed_demo

def main():
    parser=argparse.ArgumentParser(description="School library administration")
    parser.add_argument("command",choices=["init","create-admin","seed-demo"])
    args=parser.parse_args()
    lib=Library()
    if args.command=="create-admin":
        username=input("Administrator username: ")
        password=getpass("Administrator password (12+ characters): ")
        if password!=getpass("Repeat password: "):
            parser.error("Passwords do not match.")
        try:
            create_user(lib,username,password,"admin")
        except (ValueError,PermissionError) as exc:
            parser.error(str(exc))
        print("Administrator created.")
    elif args.command=="seed-demo":
        print("Fictional data created." if seed_demo(lib) else "Database is not empty; skipped.")
    else:
        print("Database initialized.")

if __name__=="__main__":
    main()
