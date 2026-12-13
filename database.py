import sqlite3
from datetime import date, timedelta

def init_db():
    conn = sqlite3.connect('mess_data.db')
    c = conn.cursor()
    
    # 1. Users Table (With Contact Number & Address)
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    name TEXT,
                    password TEXT,
                    role TEXT,
                    monthly_fee INTEGER DEFAULT 2500,
                    join_date TEXT,
                    phone TEXT,
                    address TEXT
                )''')
    
    # 2. Daily Menu Table
    c.execute('''CREATE TABLE IF NOT EXISTS menu (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT UNIQUE,
                    lunch TEXT,
                    dinner TEXT
                )''')
    
    # 3. Meal Skip Table
    c.execute('''CREATE TABLE IF NOT EXISTS skips (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT,
                    student_name TEXT,
                    date TEXT,
                    meal_type TEXT,
                    UNIQUE(student_id, date, meal_type)
                )''')

    # 4. Mess Open / Closed Status & App Settings Table
    c.execute('''CREATE TABLE IF NOT EXISTS mess_status (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    status TEXT,
                    duration TEXT,
                    note TEXT,
                    mess_name TEXT DEFAULT 'Annapurna Mess',
                    skip_rate INTEGER DEFAULT 50
                )''')
    
    today_str = str(date.today())
    tomorrow_str = str(date.today() + timedelta(days=1))

    c.execute("INSERT OR IGNORE INTO mess_status (id, status, duration, note, mess_name, skip_rate) VALUES (1, 'OPEN', 'Regular Timing', 'Mess is open as usual.', 'Annapurna Mess', 50)")

    # Insert Demo Data ONLY if database is empty
    c.execute("SELECT COUNT(*) FROM users")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO users VALUES ('admin', 'Sachin Rao (Owner)', 'admin123', 'admin', 0, ?, '9823000000', 'Mess Counter')", (today_str,))
        c.execute("INSERT INTO users VALUES ('STU-402', 'Rohan Patil', '1234', 'student', 2500, '2026-12-01', '9876543210', 'Room 12, Boys Hostel, Jalgaon Road')")
        c.execute("INSERT INTO users VALUES ('STU-112', 'Amit Shinde', '1234', 'student', 2200, '2026-12-05', '9823456789', 'Flat 4, Gajanan Colony')")
        c.execute("INSERT INTO users VALUES ('STU-205', 'Sneha Kulkarni', '1234', 'student', 2500, '2026-12-10', '9765432109', 'Rama Girls Hostel, CIDCO')")
        c.execute("INSERT INTO users VALUES ('STU-308', 'Priya Deshmukh', '1234', 'student', 2000, '2026-12-12', '9123456780', 'Plot 8, Samarth Nagar')")
    
    c.execute("INSERT OR IGNORE INTO menu (date, lunch, dinner) VALUES (?, ?, ?)",
              (tomorrow_str, 'Paneer Masala, Butter Roti (3), Dal Fry, Jeera Rice, Salad', 
               'Mix Veg, Chapati (3), Tadka Dal, Steamed Rice, Gulab Jamun'))
    
    conn.commit()
    conn.close()

if __name__ == '_main_':
    init_db()
    print("Database Ready!")