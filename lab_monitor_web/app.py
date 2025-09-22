from flask import Flask, render_template, request, redirect, session, url_for, flash
import mysql.connector
from config import DB_CONFIG
import hashlib

app = Flask(__name__)
app.secret_key = '12345678'  # Use strong secret in production

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

# Subject-to-required software mapping
subject_requirements = {
    "Python Practical": ["Python.Python.3.12"],
    "MySQL": ["Oracle.MySQL", "Bitnami.XAMPP"],
    "DAV": ["Tableau.Desktop", "Microsoft.PowerBI"], 
    "MAD": ["Google.AndroidStudio"],
    "Cloud Computing": ["Amazon.AWSCLI"],
    "Deep Learning": ["Google.TensorFlow", "NVIDIA.CUDA"],
    "DWDM": ["Cisco.PacketTracer"],
    "MongoDB": ["MongoDB.MongoDBCompass"],
    "MySQL Internal": ["Oracle.MySQL", "ApacheFriends.Xampp.8.1"]
}


@app.route('/')
def home():
    if 'user_id' not in session:
        return redirect('/login')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM labs")
    labs = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('dashboard.html', labs=labs, role=session.get('role'))

@app.route('/lab/<int:lab_id>')
def view_lab_pcs(lab_id):
    if 'user_id' not in session or session.get('role') != 'staff':
        return redirect('/login')

    filter_mode = request.args.get("filter")
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM labs WHERE id = %s", (lab_id,))
    lab = cursor.fetchone()

    cursor.execute("SELECT * FROM computers WHERE lab_id = %s", (lab_id,))
    pcs = cursor.fetchall()

    subject = lab["subject"]
    required_software = subject_requirements.get(subject, [])
    pc_statuses = []

    for pc in pcs:
        pc_id = pc["id"]
        hostname = pc.get("hostname") or pc["pc_name"]

        cursor.execute("""
            SELECT software_name FROM software_status
            WHERE computer_id = %s AND is_installed = TRUE
        """, (pc_id,))
        installed = [row["software_name"] for row in cursor.fetchall()]
        missing = [sw for sw in required_software if sw not in installed]

        pc_info = {
            "name": hostname,
            "installed": installed,
            "missing": missing
        }

        if filter_mode == "not_ready" and not missing:
            continue

        pc_statuses.append(pc_info)

    cursor.close()
    conn.close()

    return render_template("lab_detail.html", lab=lab, pcs=pc_statuses, filter_mode=filter_mode)

@app.route('/mark_fixed', methods=['POST'])
def mark_fixed():
    if 'user_id' not in session or session.get('role') != 'staff':
        return redirect('/login')

    lab_id = request.form['lab_id']
    pc_name = request.form['pc_name']
    remark = request.form['remark']
    staff_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT id FROM computers
            WHERE (hostname = %s OR pc_name = %s) AND lab_id = %s
        """, (pc_name, pc_name, lab_id))
        computer = cursor.fetchone()

        # 🧹 Clean up unread result buffer if any
        while cursor.nextset():
            pass

        if computer:
            cursor.execute("""
                INSERT INTO staff_logs (staff_id, lab_id, computer_id, action)
                VALUES (%s, %s, %s, %s)
            """, (staff_id, lab_id, computer['id'], remark))
            conn.commit()

    finally:
        cursor.close()
        conn.close()

    flash("✅ Fix log submitted.", "success")
    return redirect(f"/lab/{lab_id}")


@app.route('/staff_mark_fixed', methods=['POST'])
def staff_mark_fixed():
    if 'user_id' not in session or session.get('role') != 'staff':
        return redirect('/login')

    issue_id = request.form['issue_id']
    remark = request.form['remark']

    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE issues
        SET status = %s,
            staff_fix_remark = %s
        WHERE id = %s
    """, ("Fixed by Staff", remark, issue_id))

    conn.commit()
    cursor.close()
    conn.close()

    flash("✅ Issue marked as fixed and sent to admin for approval.", "success")
    return redirect('/staff_issues')


@app.route('/trigger_install', methods=['POST'])
def trigger_install():
    if 'user_id' not in session or session.get('role') != 'staff':
        return redirect('/login')

    lab_id = request.form['lab_id']
    pc_name = request.form['pc_name']
    staff_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Step 1: Get hostname and computer_id
    cursor.execute("""
        SELECT id, hostname FROM computers
        WHERE (hostname = %s OR pc_name = %s) AND lab_id = %s
    """, (pc_name, pc_name, lab_id))
    computer = cursor.fetchone()

    if not computer:
        flash("❌ Computer not found.", "danger")
        return redirect(f"/lab/{lab_id}")

    computer_id = computer["id"]
    hostname = computer["hostname"]

    # Step 2: Get subject and required software
    cursor.execute("SELECT subject FROM labs WHERE id = %s", (lab_id,))
    subject_result = cursor.fetchone()
    subject = subject_result["subject"] if subject_result else None

    if not subject:
        flash("❌ Subject not found for lab.", "danger")
        return redirect(f"/lab/{lab_id}")

    required = subject_requirements.get(subject, [])

    # Step 3: Get software already installed
    cursor.execute("""
        SELECT software_name FROM software_status
        WHERE computer_id = %s AND is_installed = TRUE
    """, (computer_id,))
    installed_software = [row["software_name"] for row in cursor.fetchall()]

    # Step 4: Determine missing software
    missing = [sw for sw in required if sw not in installed_software]

    # Step 5: Insert into install_queue
    for sw in missing:
        # Avoid inserting duplicates
        cursor.execute("""
            SELECT COUNT(*) as count FROM install_queue
            WHERE hostname = %s AND software_name = %s AND status = 'Pending'
        """, (hostname, sw))
        already = cursor.fetchone()["count"]

        if already == 0:
            cursor.execute("""
                INSERT INTO install_queue (hostname, software_name, status)
                VALUES (%s, %s, 'Pending')
            """, (hostname, sw))

    # Step 6: Log it as staff activity
    cursor.execute("""
        INSERT INTO staff_logs (staff_id, lab_id, computer_id, action)
        VALUES (%s, %s, %s, %s)
    """, (staff_id, lab_id, computer_id, "Triggered software installation"))

    conn.commit()
    cursor.close()
    conn.close()

    flash(f"✅ Software install queued for {hostname}", "success")
    return redirect(f"/lab/{lab_id}")

@app.route('/trigger_install_lab', methods=['POST'])
def trigger_install_lab():
    if 'user_id' not in session or session.get('role') != 'staff':
        return redirect('/login')

    lab_id = request.form['lab_id']
    staff_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Get lab subject
    cursor.execute("SELECT subject FROM labs WHERE id = %s", (lab_id,))
    subject = cursor.fetchone()["subject"]
    required_software = subject_requirements.get(subject, [])

    # Get all computers in this lab
    cursor.execute("SELECT id, hostname, pc_name FROM computers WHERE lab_id = %s", (lab_id,))
    computers = cursor.fetchall()

    queued = 0

    for comp in computers:
        hostname = comp["hostname"] or comp["pc_name"]
        computer_id = comp["id"]

        # Get installed software
        cursor.execute("""
            SELECT software_name FROM software_status
            WHERE computer_id = %s AND is_installed = TRUE
        """, (computer_id,))
        installed = [row["software_name"] for row in cursor.fetchall()]

        # Determine missing software
        for sw in required_software:
            if sw not in installed:
                # Prevent duplicate install entries
                cursor.execute("""
                    SELECT COUNT(*) AS count FROM install_queue
                    WHERE hostname = %s AND software_name = %s AND status = 'Pending'
                """, (hostname, sw))
                if cursor.fetchone()["count"] == 0:
                    cursor.execute("""
                        INSERT INTO install_queue (hostname, software_name, status)
                        VALUES (%s, %s, 'Pending')
                    """, (hostname, sw))
                    queued += 1

    conn.commit()
    cursor.close()
    conn.close()

    flash(f"✅ {queued} software installs queued across lab PCs.", "success")
    return redirect(f"/lab/{lab_id}")




@app.route('/report', methods=['GET', 'POST'])
def report_issue():
    if 'user_id' not in session or session.get('role') != 'student':
        return redirect('/login')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        lab_id = request.form['lab_id']
        computer_id = request.form['computer_id']
        issue_type = request.form['issue_type']
        description = request.form['description']

        cursor.execute("""
            INSERT INTO issues (lab_id, computer_id, issue_type, description, timestamp, status)
            VALUES (%s, %s, %s, %s, NOW(), 'Pending')
        """, (lab_id, computer_id, issue_type, description))

        conn.commit()
        cursor.close()
        conn.close()
        return redirect('/report?success=1')

    cursor.execute("SELECT * FROM labs")
    labs = cursor.fetchall()

    cursor.execute("""
        SELECT computers.id, computers.hostname, labs.name AS lab_name, computers.lab_id
        FROM computers
        JOIN labs ON computers.lab_id = labs.id
    """)
    pcs = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("report.html", labs=labs, pcs=pcs, success=request.args.get("success"))


@app.route('/lab_recommender', methods=['GET', 'POST'])
def lab_recommender():
    if 'user_id' not in session or session.get('role') != 'staff':
        return redirect('/login')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch all unique subjects from labs
    cursor.execute("SELECT DISTINCT subject FROM labs")
    subjects = [row["subject"] for row in cursor.fetchall()]

    # Gather all software from subject_requirements
    all_softwares = sorted({sw for reqs in subject_requirements.values() for sw in reqs})

    # Initialize all variables safely
    selected_subject = None
    selected_software = None
    best_lab = None
    not_ready_pcs = []
    all_ready_pcs_by_lab = {}
    action = None

    if request.method == 'POST':
        selected_subject = request.form.get("subject")
        selected_software = request.form.get("software")
        action = request.form.get("action")

        if selected_subject:
            cursor.execute("SELECT * FROM labs WHERE subject = %s", (selected_subject,))
            labs = cursor.fetchall()

            if action == "recommend":
                max_ready = -1
                for lab in labs:
                    cursor.execute("SELECT * FROM computers WHERE lab_id = %s", (lab["id"],))
                    pcs = cursor.fetchall()

                    required = subject_requirements.get(selected_subject, [])
                    ready_count = 0
                    pcs_missing = []

                    for pc in pcs:
                        cursor.execute("""
                            SELECT software_name FROM software_status
                            WHERE computer_id = %s AND is_installed = TRUE
                        """, (pc["id"],))
                        installed = [row["software_name"] for row in cursor.fetchall()]
                        missing = [sw for sw in required if sw not in installed]

                        if not missing:
                            ready_count += 1
                        else:
                            pcs_missing.append({"hostname": pc["hostname"], "missing": missing})

                    if ready_count > max_ready:
                        max_ready = ready_count
                        best_lab = lab
                        not_ready_pcs = pcs_missing

            elif action == "view_all":
                required = subject_requirements.get(selected_subject, [])

                for lab in labs:
                    cursor.execute("SELECT * FROM computers WHERE lab_id = %s", (lab["id"],))
                    pcs = cursor.fetchall()

                    ready_pcs = []
                    for pc in pcs:
                        cursor.execute("""
                            SELECT software_name FROM software_status
                            WHERE computer_id = %s AND is_installed = TRUE
                        """, (pc["id"],))
                        installed = [row["software_name"] for row in cursor.fetchall()]
                        missing = [sw for sw in required if sw not in installed]

                        if not missing:
                            ready_pcs.append(pc["hostname"])

                    if ready_pcs:
                        all_ready_pcs_by_lab[lab["name"]] = ready_pcs

    cursor.close()
    conn.close()

    return render_template("lab_recommender.html",
                           subjects=subjects,
                           subject=selected_subject,
                           best_lab=best_lab,
                           not_ready_pcs=not_ready_pcs,
                           all_ready_pcs_by_lab=all_ready_pcs_by_lab if action == "view_all" else None,
                           all_softwares=all_softwares,
                           selected_software=selected_software)



@app.route("/issues")
def view_issues():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect('/login')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT issues.id, labs.name AS lab_name, computers.hostname AS hostname,
               issue_type, description, timestamp, status, staff_fix_remark
        FROM issues
        JOIN labs ON issues.lab_id = labs.id
        JOIN computers ON issues.computer_id = computers.id
        ORDER BY timestamp DESC
    """)
    issues = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("view_issues.html", issues=issues)


@app.route("/update_status/<int:issue_id>", methods=["POST"])
def update_status(issue_id):
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect('/login')

    new_status = request.form['status']

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("UPDATE issues SET status = %s WHERE id = %s", (new_status, issue_id))
    conn.commit()
    cursor.close()
    conn.close()

    flash(f"✅ Issue status updated to '{new_status}'.", "success")
    return redirect("/issues")


@app.route('/staff_logs')
def staff_logs():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect('/login')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT staff_logs.id, users.name AS staff_name, labs.name AS lab_name,
               computers.hostname AS pc_name, staff_logs.action, staff_logs.timestamp
        FROM staff_logs
        JOIN users ON staff_logs.staff_id = users.id
        JOIN labs ON staff_logs.lab_id = labs.id
        JOIN computers ON staff_logs.computer_id = computers.id
        ORDER BY staff_logs.timestamp DESC
    """)
    logs = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("staff_logs.html", logs=logs)

@app.route("/staff_issues")
def staff_issues():
    if 'user_id' not in session or session.get('role') != 'staff':
        return redirect('/login')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch all issues with lab and computer details
    cursor.execute("""
        SELECT issues.id, labs.name AS lab_name, computers.hostname AS hostname,
               issue_type, description, timestamp, status, staff_fix_remark
        FROM issues
        JOIN labs ON issues.lab_id = labs.id
        JOIN computers ON issues.computer_id = computers.id
        ORDER BY timestamp DESC
    """)
    issues = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("staff_issues.html", issues=issues)


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']

        hashed_pw = hashlib.sha256(password.encode()).hexdigest()

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO users (name, email, password, role)
                VALUES (%s, %s, %s, %s)
            """, (name, email, hashed_pw, role))
            conn.commit()
            flash("Signup successful! Please login.", "success")
            return redirect('/login')
        except mysql.connector.errors.IntegrityError:
            flash("Email already exists.", "danger")
        finally:
            cursor.close()
            conn.close()

    return render_template("signup.html")

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        hashed_pw = hashlib.sha256(password.encode()).hexdigest()

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s AND password = %s", (email, hashed_pw))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user:
            session['user_id'] = user['id']
            session['name'] = user['name']
            session['role'] = user['role']
            flash("Login successful!", "success")
            return redirect('/')
        else:
            flash("Invalid email or password.", "danger")

    return render_template("login.html")

@app.route('/recommender/mark_occupied', methods=['POST'])
def mark_lab_occupied():
    if 'user_id' not in session or session.get('role') != 'staff':
        return redirect('/login')

    subject = request.form.get('subject')
    occupied_lab_id = int(request.form.get('lab_id'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Get all labs for this subject
    cursor.execute("SELECT * FROM labs WHERE subject = %s", (subject,))
    labs = cursor.fetchall()

    # Exclude the current occupied lab
    available_labs = [lab for lab in labs if lab['id'] != occupied_lab_id]

    best_lab = None
    most_ready_count = -1
    not_ready_pcs = []

    for lab in available_labs:
        cursor.execute("SELECT * FROM computers WHERE lab_id = %s", (lab['id'],))
        pcs = cursor.fetchall()

        required = subject_requirements.get(lab["subject"], [])
        ready_count = 0
        current_lab_not_ready = []

        for pc in pcs:
            pc_id = pc["id"]
            hostname = pc.get("hostname") or pc.get("pc_name")

            cursor.execute("""
                SELECT software_name FROM software_status
                WHERE computer_id = %s AND is_installed = TRUE
            """, (pc_id,))
            installed = [row["software_name"] for row in cursor.fetchall()]
            missing = [s for s in required if s not in installed]

            if not missing:
                ready_count += 1
            else:
                current_lab_not_ready.append({
                    "hostname": hostname,
                    "missing": missing
                })

        if ready_count > most_ready_count:
            best_lab = lab
            most_ready_count = ready_count
            not_ready_pcs = current_lab_not_ready

    cursor.close()
    conn.close()

    if best_lab:
        return render_template("lab_recommender.html",
                               best_lab=best_lab,
                               subject=subject,
                               not_ready_pcs=not_ready_pcs,
                               subjects=subject_requirements.keys())
    else:
        flash("❌ No alternate labs available for that subject.", "danger")
        return redirect("/recommender")


@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect('/login')

if __name__ == '__main__':
    app.run(debug=True)
