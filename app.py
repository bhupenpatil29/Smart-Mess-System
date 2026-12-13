import streamlit as st
import sqlite3
from datetime import date, datetime, timedelta
from database import init_db

# Page Config
st.set_page_config(page_title="Smart Mess & Tiffin System", page_icon="🍽️", layout="wide")

# Run DB init only once per session
if 'db_initialized' not in st.session_state:
    init_db()
    st.session_state.db_initialized = True

# Clean Bordered Table & Card Styling
st.markdown("""
    <style>
    .block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
    div[data-testid="stMetric"] {
        background-color: #f8f9fa;
        border: 1px solid #dcdcdc;
        padding: 14px;
        border-radius: 10px;
    }
    .table-header {
        background-color: #f0f2f6;
        padding: 10px;
        border-radius: 6px;
        font-weight: bold;
        border-bottom: 2px solid #cccccc;
    }
    </style>
""", unsafe_allow_html=True)

def get_conn():
    return sqlite3.connect('mess_data.db', check_same_thread=False)

def get_due_date(join_date_str):
    try:
        jd = datetime.strptime(join_date_str, "%Y-%m-%d").date()
        return str(jd + timedelta(days=30))
    except Exception:
        return "N/A"

if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user = None

if 'confirm_del_id' not in st.session_state:
    st.session_state.confirm_del_id = None
    st.session_state.confirm_del_name = ""

conn = get_conn()
c = conn.cursor()

# Load Mess Settings & Status
c.execute("SELECT status, duration, note, mess_name, skip_rate FROM mess_status WHERE id=1")
mess_info = c.fetchone() or ("OPEN", "Regular Timing", "Mess is open.", "Annapurna Mess", 50)
mess_name = mess_info[3]
skip_rate = mess_info[4]

# ==========================================
# LOGIN SCREEN
# ==========================================
if not st.session_state.logged_in:
    st.markdown(f"<h1 style='text-align: center;'>🍽️ {mess_name} — Smart Mess Portal</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: gray;'>Digital Mess Attendance, Billing & Zero Food Waste Management System</p>", unsafe_allow_html=True)
    st.divider()
    
    _, col_mid, _ = st.columns([1, 1.2, 1])
    with col_mid:
        st.subheader("🔐 Portal Login")
        user_id = st.text_input("User ID", placeholder="e.g. STU-402 or admin")
        password = st.text_input("Password", type="password", placeholder="Enter password")
        
        if st.button("Login to Dashboard", use_container_width=True, type="primary"):
            c.execute("SELECT id, name, role, monthly_fee, join_date, phone, address FROM users WHERE id=? AND password=?", (user_id.strip(), password.strip()))
            user = c.fetchone()
            if user:
                st.session_state.logged_in = True
                st.session_state.user = {
                    "id": user[0],
                    "name": user[1],
                    "role": user[2],
                    "fee": user[3],
                    "join_date": user[4],
                    "phone": user[5] or "N/A",
                    "address": user[6] or "N/A"
                }
                st.rerun()
            else:
                st.error("Chukicha User ID kinva Password!")
        
        st.info("*Demo Accounts:\n- **Student:* STU-402 | Pass: 1234\n- *Admin (Owner):* admin | Pass: admin123")
    conn.close()
    st.stop()

# ==========================================
# SIDEBAR
# ==========================================
user = st.session_state.user
st.sidebar.title(f"🍽️ {mess_name}")
st.sidebar.success(f"*{user['name']}*\n\nRole: {user['role'].upper()} | ID: {user['id']}")
if user['role'] == 'student':
    due_dt = get_due_date(user['join_date'])
    st.sidebar.info(
        f"📞 *Contact:* {user['phone']}\n\n"
        f"🏠 *Address:* {user['address']}\n\n"
        f"📅 *Joined:* {user['join_date']}\n\n"
        f"📆 *Mahina Due Date:* {due_dt}\n\n"
        f"💰 *Plan:* ₹{user['fee']} / month"
    )

if st.sidebar.button("🚪 Logout", use_container_width=True):
    st.session_state.logged_in = False
    st.session_state.user = None
    st.session_state.confirm_del_id = None
    st.rerun()

tomorrow_str = str(date.today() + timedelta(days=1))

# ==========================================
# 1. STUDENT DASHBOARD
# ==========================================
if user['role'] == 'student':
    due_dt = get_due_date(user['join_date'])
    st.title("Student Dashboard")
    st.caption(f"Welcome back, {user['name']}! | 📞 {user['phone']} | 🏠 {user['address']}")

    # LIVE MESS OPEN / CLOSED BANNER
    if mess_info[0] == "OPEN":
        st.success(f"🟢 *MESS STATUS: OPEN TODAY* — ({mess_info[1]}) | {mess_info[2]}")
    else:
        st.error(f"🔴 *MESS STATUS: CLOSED ({mess_info[1]})* — Reason: {mess_info[2]}")

    c.execute("SELECT date, meal_type FROM skips WHERE student_id=? ORDER BY date DESC", (user['id'],))
    skips_rows = c.fetchall()
    skip_count = len(skips_rows)
    saved_amount = skip_count * skip_rate
    final_bill = max(0, user['fee'] - saved_amount)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Joining Date", f"{user['join_date']}", f"Due: {due_dt}")
    m2.metric("Kiti cha Mahina (Plan)", f"₹{user['fee']}", "Monthly Rate")
    m3.metric("Meals Skipped", f"{skip_count} Meals", f"-₹{saved_amount} saved")
    m4.metric("Net Payable Bill", f"₹{final_bill}", f"Pay by {due_dt}")

    st.write("")
    tab1, tab2, tab3 = st.tabs(["🍽️ Menu & Skip Meal", "📅 Skip History", "💳 Pay Bill"])

    with tab1:
        col_menu, col_skip = st.columns(2)
        with col_menu:
            st.subheader(f"📋 Tomorrow's Menu ({tomorrow_str})")
            c.execute("SELECT lunch, dinner FROM menu WHERE date=?", (tomorrow_str,))
            menu_row = c.fetchone()
            if not menu_row:
                c.execute("SELECT lunch, dinner FROM menu ORDER BY id DESC LIMIT 1")
                menu_row = c.fetchone()
            
            if menu_row:
                st.info(f"*🌞 Lunch (12:30 PM - 2:30 PM):*\n\n{menu_row[0]}")
                st.warning(f"*🌙 Dinner (7:30 PM - 9:30 PM):*\n\n{menu_row[1]}")

        with col_skip:
            st.subheader("🚫 Meal Skip / RSVP Toggle")
            st.write(f"Udya (*{tomorrow_str}*) jevnar nasal tar toggle ON kara:")
            
            c.execute("SELECT meal_type FROM skips WHERE student_id=? AND date=?", (user['id'], tomorrow_str))
            existing_list = [row[0] for row in c.fetchall()]

            skip_lunch = st.toggle(f"Skip Tomorrow's Lunch (Save ₹{skip_rate})", value=('Lunch' in existing_list))
            skip_dinner = st.toggle(f"Skip Tomorrow's Dinner (Save ₹{skip_rate})", value=('Dinner' in existing_list))
            
            if st.button("Save Preference", type="primary"):
                if skip_lunch:
                    c.execute("INSERT OR IGNORE INTO skips (student_id, student_name, date, meal_type) VALUES (?,?,?,?)",
                              (user['id'], user['name'], tomorrow_str, 'Lunch'))
                else:
                    c.execute("DELETE FROM skips WHERE student_id=? AND date=? AND meal_type='Lunch'", (user['id'], tomorrow_str))
                
                if skip_dinner:
                    c.execute("INSERT OR IGNORE INTO skips (student_id, student_name, date, meal_type) VALUES (?,?,?,?)",
                              (user['id'], user['name'], tomorrow_str, 'Dinner'))
                else:
                    c.execute("DELETE FROM skips WHERE student_id=? AND date=? AND meal_type='Dinner'", (user['id'], tomorrow_str))
                
                conn.commit()
                st.success("Meal preference saved!")
                st.rerun()

    with tab2:
        st.subheader("📅 My Skipped Meals Record")
        if skips_rows:
            md_table = "| Date | Meal Type | Credit |\n| :--- | :--- | :--- |\n"
            for r in skips_rows:
                md_table += f"| {r[0]} | {r[1]} | ₹{skip_rate} Saved |\n"
            st.markdown(md_table)
        else:
            st.info("Ajun ekhi meal skip kelele nahi.")

    with tab3:
        st.subheader("💳 Monthly Fee Payment")
        st.write(f"*Joined On:* {user['join_date']} | *Next Billing Date:* {due_dt} | *Total Payable:* ₹{final_bill}")
        if st.button("Generate UPI Payment Details", type="primary"):
            st.success(f"UPI ID: annapurnamess@upi\n\nPayable Amount: *₹{final_bill}* (Due: {due_dt})\n\n(Show payment screenshot at Mess Counter)")

# ==========================================
# 2. ADMIN (MESS OWNER) DASHBOARD
# ==========================================
elif user['role'] == 'admin':
    st.title("Mess Owner / Admin Dashboard")
    st.caption("Complete Control Panel — Manage Students, Mess Open/Close, Menu & Settings")

    c.execute("SELECT COUNT(*) FROM users WHERE role='student'")
    total_students = c.fetchone()[0]

    c.execute("SELECT student_id, student_name, meal_type FROM skips WHERE date=?", (tomorrow_str,))
    all_skips = c.fetchall()
    
    lunch_skips = sum(1 for r in all_skips if r[2] == 'Lunch')
    dinner_skips = sum(1 for r in all_skips if r[2] == 'Dinner')

    lunch_plates = max(0, total_students - lunch_skips)
    dinner_plates = max(0, total_students - dinner_skips)
    food_saved_kg = round((lunch_skips + dinner_skips) * 0.45, 1)

    a1, a2, a3, a4 = st.columns(4)
    a1.metric("Mess Status", f"{mess_info[0]}", f"{mess_info[1]}")
    a2.metric("Tomorrow's Lunch Plates", f"{lunch_plates} / {total_students}", f"-{lunch_skips} Skipped")
    a3.metric("Tomorrow's Dinner Plates", f"{dinner_plates} / {total_students}", f"-{dinner_skips} Skipped")
    a4.metric("Active Students", f"{total_students} Students", f"{food_saved_kg} kg food saved")

    st.write("")
    t1, t2, t3, t4, t5 = st.tabs([
        "👥 Manage Students (Add / Edit / Remove)",
        "🚦 Mess Open / Close",
        "📊 Kitchen & Menu",
        "🚫 Skip Requests",
        "⚙️ App Settings"
    ])

    # TAB 1: MANAGE STUDENTS
    with t1:
        col_form, col_table = st.columns([1, 2.3])
        
        with col_form:
            form_mode = st.radio("Select Action:", ["➕ Add New Student", "✏️ Update / Renew Student"], horizontal=True)
            
            if form_mode == "➕ Add New Student":
                new_id = st.text_input("Student ID", placeholder="e.g. STU-501")
                new_name = st.text_input("Full Name", placeholder="e.g. Omkar Jadhav")
                new_phone = st.text_input("Contact Number", placeholder="e.g. 9876543210")
                new_address = st.text_input("Address / Room No.", placeholder="e.g. Room 10, Boys Hostel")
                new_join = st.date_input("Joining Date", value=date.today())
                st.caption(f"📆 Mahina Due Date: *{new_join + timedelta(days=30)}*")
                new_fee = st.number_input("Kiti cha Mahina (Monthly Plan ₹)", min_value=500, max_value=10000, value=2500, step=100)
                new_pass = st.text_input("Set Password", value="1234")
                
                if st.button("Add Student", type="primary", use_container_width=True):
                    if new_id and new_name:
                        try:
                            c.execute("INSERT INTO users (id, name, password, role, monthly_fee, join_date, phone, address) VALUES (?,?,?,?,?,?,?,?)",
                                      (new_id.strip(), new_name.strip(), new_pass.strip(), 'student', int(new_fee), str(new_join), new_phone.strip(), new_address.strip()))
                            conn.commit()
                            st.success(f"✅ {new_name} ({new_id}) added!")
                            st.rerun()
                        except sqlite3.IntegrityError:
                            st.error("Ha Student ID adhiपासून exist karto!")
                    else:
                        st.warning("Student ID ani Nav bharne garajeche aahe.")
            else:
                c.execute("SELECT id, name, join_date, monthly_fee, password, phone, address FROM users WHERE role='student'")
                stu_edit_list = c.fetchall()
                if stu_edit_list:
                    sel_stu = st.selectbox("Select Student to Update", [f"{s[0]} - {s[1]}" for s in stu_edit_list])
                    sel_id = sel_stu.split(" - ")[0]
                    cur_s = [s for s in stu_edit_list if s[0] == sel_id][0]
                    
                    upd_name = st.text_input("Full Name", value=cur_s[1])
                    upd_phone = st.text_input("Contact Number", value=cur_s[5] or "")
                    upd_address = st.text_input("Address / Room No.", value=cur_s[6] or "")
                    try:
                        default_jd = datetime.strptime(cur_s[2], "%Y-%m-%d").date()
                    except Exception:
                        default_jd = date.today()
                    upd_join = st.date_input("New Joining / Renewal Date", value=default_jd)
                    st.caption(f"📆 New Due Date: *{upd_join + timedelta(days=30)}*")
                    upd_fee = st.number_input("Monthly Plan (₹)", min_value=500, max_value=10000, value=int(cur_s[3]), step=100)
                    upd_pass = st.text_input("Password", value=cur_s[4])
                    
                    if st.button("Save Changes", type="primary", use_container_width=True):
                        c.execute("UPDATE users SET name=?, phone=?, address=?, join_date=?, monthly_fee=?, password=? WHERE id=?",
                                  (upd_name.strip(), upd_phone.strip(), upd_address.strip(), str(upd_join), int(upd_fee), upd_pass.strip(), sel_id))
                        conn.commit()
                        st.success(f"✅ {upd_name} chi mahiti update zali!")
                        st.rerun()

        with col_table:
            st.subheader("📋 Registered Students Table")
            c.execute("SELECT id, name, phone, address, join_date, monthly_fee FROM users WHERE role='student' ORDER BY join_date DESC")
            students = c.fetchall()

            # Confirmation Box
            if st.session_state.confirm_del_id:
                st.error(f"⚠️ *Confirmation:* Kharech *{st.session_state.confirm_del_name} ({st.session_state.confirm_del_id})* la mess madhun permanently remove karayche ka?")
                b_yes, b_no, _ = st.columns([1.2, 1, 2])
                if b_yes.button("✅ Ho, Remove Kara", type="primary", use_container_width=True):
                    del_target = st.session_state.confirm_del_id
                    c.execute("DELETE FROM users WHERE id=? AND role='student'", (del_target,))
                    c.execute("DELETE FROM skips WHERE student_id=?", (del_target,))
                    conn.commit()
                    st.session_state.confirm_del_id = None
                    st.session_state.confirm_del_name = ""
                    st.success(f"Student {del_target} removed!")
                    st.rerun()
                if b_no.button("❌ Cancel", use_container_width=True):
                    st.session_state.confirm_del_id = None
                    st.session_state.confirm_del_name = ""
                    st.rerun()
                st.write("")

            if students:
                st.markdown("""
                <div class="table-header">
                    <table style="width:100%; border-collapse:collapse; text-align:left;">
                        <tr>
                            <th style="width:12%;">ID</th>
                            <th style="width:18%;">Name</th>
                            <th style="width:15%;">Contact</th>
                            <th style="width:20%;">Address</th>
                            <th style="width:13%;">Join / Due</th>
                            <th style="width:9%;">Plan</th>
                            <th style="width:13%;">Action</th>
                        </tr>
                    </table>
                </div>
                """, unsafe_allow_html=True)

                for s in students:
                    due_dt = get_due_date(s[4])
                    with st.container():
                        c1, c2, c3, c4, c5, c6, c7 = st.columns([1, 1.4, 1.2, 1.6, 1.2, 0.8, 1.1])
                        c1.markdown(f"*{s[0]}*")
                        c2.write(s[1])
                        c3.write(s[2] or "-")
                        c4.write(s[3] or "-")
                        c5.caption(f"In: {s[4]}\nDue: {due_dt}")
                        c6.write(f"₹{s[5]}")
                        if c7.button("🗑️ Remove", key=f"rem_btn_{s[0]}", use_container_width=True):
                            st.session_state.confirm_del_id = s[0]
                            st.session_state.confirm_del_name = s[1]
                            st.rerun()
                        st.markdown("<hr style='margin: 4px 0; border-top: 1px solid #eeeeee;'>", unsafe_allow_html=True)
            else:
                st.info("Ajun ekhi student registered nahi. Davya bajuchya form madhun student add kara.")

    # TAB 2: MESS OPEN / CLOSED
    with t2:
        st.subheader("🚦 Update Mess Open / Closed Status")
        col_st1, col_st2 = st.columns([1.2, 1])
        with col_st1:
            status_choice = st.radio("Aaj Mess Open aahe ki Closed?", ["OPEN", "CLOSED"], index=0 if mess_info[0] == "OPEN" else 1, horizontal=True)
            
            if status_choice == "CLOSED":
                duration_choice = st.selectbox(
                    "Kiti vel Mess Closed rahil?",
                    ["1 Time (Only Lunch)", "1 Time (Only Dinner)", "1 Day (Full Day)", "2 Days", "3 Days (Holiday)"]
                )
                reason_note = st.text_input("Reason / Notice", value="Weekly Holiday")
            else:
                duration_choice = "Regular Timing"
                reason_note = st.text_input("Notice for Students", value="Lunch: 12:30 PM | Dinner: 7:30 PM")
            
            if st.button("Update Mess Status", type="primary"):
                c.execute("UPDATE mess_status SET status=?, duration=?, note=? WHERE id=1", (status_choice, duration_choice, reason_note))
                conn.commit()
                st.success(f"Mess Status updated to *{status_choice} ({duration_choice})*!")
                st.rerun()

        with col_st2:
            st.write("*Students chya screen var ase disel:*")
            if mess_info[0] == "OPEN":
                st.success(f"🟢 *MESS STATUS: OPEN TODAY*\n\nTiming: {mess_info[1]}\n\n{mess_info[2]}")
            else:
                st.error(f"🔴 *MESS STATUS: CLOSED ({mess_info[1]})*\n\nReason: {mess_info[2]}")

    # TAB 3: KITCHEN & MENU
    with t3:
        c_calc, c_menu = st.columns(2)
        with c_calc:
            st.subheader("🍲 Preparation Calculator")
            st.write(f"*{lunch_plates} Lunch Plates* sathi andaje lagnaare sahitya:")
            r1, r2 = st.columns(2)
            r1.info(f"🍚 *Rice:* {round(lunch_plates * 0.13, 2)} kg")
            r1.info(f"🥔 *Vegetables:* {round(lunch_plates * 0.16, 2)} kg")
            r2.info(f"🫓 *Atta (Flour):* {round(lunch_plates * 0.10, 2)} kg")
            r2.info(f"🥣 *Dal:* {round(lunch_plates * 0.07, 2)} kg")

        with c_menu:
            st.subheader(f"📝 Update Menu ({tomorrow_str})")
            new_lunch = st.text_input("Lunch Menu", "Veg Kurma, Chapati (3), Dal Tadka, Steamed Rice, Papad")
            new_dinner = st.text_input("Dinner Menu", "Paneer Bhurji, Chapati (3), Moong Dal, Jeera Rice, Boondi Raita")
            if st.button("Update Menu", type="primary"):
                c.execute("INSERT OR REPLACE INTO menu (date, lunch, dinner) VALUES (?,?,?)",
                          (tomorrow_str, new_lunch, new_dinner))
                conn.commit()
                st.success("Menu successfully updated!")

    # TAB 4: SKIP REQUESTS
    with t4:
        st.subheader(f"🚫 Student Skip Requests ({tomorrow_str})")
        if all_skips:
            skip_md = "| Student ID | Name | Skipped Meal |\n| :--- | :--- | :--- |\n"
            for r in all_skips:
                skip_md += f"| {r[0]} | {r[1]} | {r[2]} |\n"
            st.markdown(skip_md)
        else:
            st.info("Udya sathi ajun konihi meal skip kelele nahi.")

    # TAB 5: APP SETTINGS
    with t5:
        st.subheader("⚙️ Mess Settings (Direct App Madhun Change Kara)")
        set_mess_name = st.text_input("Mess Name", value=mess_name)
        set_skip_rate = st.number_input("Per Meal Skip Discount (₹)", min_value=10, max_value=200, value=int(skip_rate), step=5)
        new_admin_pass = st.text_input("Change Admin Password (Leave blank to keep same)", type="password")
        
        if st.button("Save Settings", type="primary"):
            c.execute("UPDATE mess_status SET mess_name=?, skip_rate=? WHERE id=1", (set_mess_name.strip(), int(set_skip_rate)))
            if new_admin_pass.strip():
                c.execute("UPDATE users SET password=? WHERE id='admin'", (new_admin_pass.strip(),))
            conn.commit()
            st.success("✅ Settings saved! Code edit karaychi garaj nahi.")
            st.rerun()

conn.close()