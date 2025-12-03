# scripts/gen_admin_hash.py
import os, getpass, bcrypt
pw = getpass.getpass("Enter admin password: ").encode()
salt = bcrypt.gensalt()
h = bcrypt.hashpw(pw, salt)
print("BCRYPT HASH:")
print(h.decode())
