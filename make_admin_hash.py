import sys
from werkzeug.security import generate_password_hash

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Usage: python make_admin_hash.py <password>')
        sys.exit(1)
    pwd = sys.argv[1]
    print(generate_password_hash(pwd))
