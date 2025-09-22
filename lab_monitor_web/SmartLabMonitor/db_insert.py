import json
import mysql.connector

# Connect to MySQL
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Password1^2",  # 🔁 Replace with your actual password
    database="smart_lab_monitor"
)
cursor = db.cursor()

# ✅ Step 1: Clear existing data
cursor.execute("DELETE FROM software_status")
cursor.execute("DELETE FROM computers")
cursor.execute("DELETE FROM labs")
db.commit()

# ✅ Step 2: Insert labs and computers
with open("config/labs.json") as f:
    labs_data = json.load(f)

for lab_name, lab_info in labs_data.items():
    subject = lab_info["class"]
    pcs = lab_info["computers"]

    # Insert lab
    cursor.execute("INSERT INTO labs (name, subject) VALUES (%s, %s)", (lab_name, subject))
    lab_id = cursor.lastrowid

    # Insert each computer
    for pc in pcs:
        # ✅ Handle both dict and string
        if isinstance(pc, dict) and "hostname" in pc:
            hostname = pc["hostname"]
            pc_name = pc.get("name", hostname)  # fallback if name not given
        elif isinstance(pc, str):
            hostname = pc
            pc_name = pc
        else:
            print(f"⚠️ Skipping invalid PC in {lab_name}: {pc}")
            continue

        cursor.execute(
            "INSERT INTO computers (pc_name, hostname, lab_id) VALUES (%s, %s, %s)",
            (pc_name, hostname, lab_id)
        )

db.commit()

# ✅ Step 3: Insert software status from system_status.json
with open("data/system_status.json") as f:
    system_status = json.load(f)

# Map (lab_name, pc_name) → computer_id
cursor.execute("""
    SELECT computers.id, computers.pc_name, labs.name
    FROM computers
    JOIN labs ON computers.lab_id = labs.id
""")
computer_map = {(row[2], row[1]): row[0] for row in cursor.fetchall()}

# Insert software statuses
for lab_name, pcs in system_status.items():
    for pc_name, softwares in pcs.items():
        computer_id = computer_map.get((lab_name, pc_name))
        if computer_id:
            for sw in softwares:
                cursor.execute("""
                    INSERT INTO software_status (computer_id, software_name, is_installed)
                    VALUES (%s, %s, TRUE)
                """, (computer_id, sw))
        else:
            print(f"⚠️ No computer_id found for ({lab_name}, {pc_name})")

db.commit()
cursor.close()
db.close()

print("✅ All labs, PCs (with hostnames), and software statuses inserted into MySQL.")
