import argparse
import json
import bcrypt
import os
from datetime import datetime, timedelta
import sys

USERS_FILE = 'users.json'

def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    try:
        with open(USERS_FILE, 'r') as f:
            return json.load(f)
    except:
        return {}

def save_users(users):
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=4)

def add_user(email, password, days=30):
    users = load_users()
    
    # Hash password
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    
    # Calculate expiration
    expiration = (datetime.now() + timedelta(days=days)).strftime('%Y-%m-%d')
    
    users[email] = {
        'password_hash': hashed.decode('utf-8'),
        'expiration': expiration,
        'active': True,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    
    save_users(users)
    print(f"User {email} added/updated successfully.")
    print(f"Expires: {expiration}")

def remove_user(email):
    users = load_users()
    if email in users:
        del users[email]
        save_users(users)
        print(f"User {email} removed.")
    else:
        print("User not found.")

def list_users():
    users = load_users()
    if not users:
        print("No users found.")
        return
        
    print(f"{'EMAIL':<30} {'EXPIRES':<15} {'STATUS':<10}")
    print("-" * 60)
    for email, data in users.items():
        status = "Active" if data.get('active') else "Disabled"
        
        # Check if expired
        if data.get('expiration'):
            exp_date = datetime.strptime(data['expiration'], '%Y-%m-%d')
            if datetime.now() > exp_date:
                status = "Expired"
                
        print(f"{email:<30} {data.get('expiration', 'N/A'):<15} {status:<10}")

def main():
    parser = argparse.ArgumentParser(description='Manage AlphaNatt Terminal Users')
    subparsers = parser.add_subparsers(dest='command', help='Command to run')
    
    # Add command
    add_parser = subparsers.add_parser('add', help='Add or update a user')
    add_parser.add_argument('email', help='User email')
    add_parser.add_argument('password', help='User password')
    add_parser.add_argument('--days', type=int, default=30, help='Days until expiration (default: 30)')
    
    # Remove command
    remove_parser = subparsers.add_parser('remove', help='Remove a user')
    remove_parser.add_argument('email', help='User email')
    
    # List command
    subparsers.add_parser('list', help='List all users')
    
    args = parser.parse_args()
    
    if args.command == 'add':
        add_user(args.email, args.password, args.days)
    elif args.command == 'remove':
        remove_user(args.email)
    elif args.command == 'list':
        list_users()
    else:
        parser.print_help()

if __name__ == '__main__':
    main()


#Add user
#python manage_users.py add user@example.com password123 --days 30

#remove user
#python manage_users.py remove user@example.com

#list all users
#python manage_users.py list
