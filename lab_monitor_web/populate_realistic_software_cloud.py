import mysql.connector
from config import DB_CONFIG
import random

cloud_softwares = [
    "Amazon.AWSCLI", "Python.Python.3.12", "MongoDB.MongoDBCompass", 
    "Microsoft.PowerBI", "Oracle.MySQL"
]

try:
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor(dictionary=True)

    # Get lab ID of Cloud Lab
    cursor.execute("SELECT id FROM labs WHERE subject = 'Cloud Computing'")
    lab = cursor.fetchone()
    if not lab:
        print("❌ Cloud Lab not found")
        exit()
    lab_id = lab["id"]

    # Get PCs in Cloud lab
    cursor.execute("SELECT id, hostname FROM computers WHERE lab_id = %s", (lab_id,))
    computers = cursor.fetchall()

    for pc in computers:
        pc_id = pc["id"]
        hostname = pc["hostname"]

        # Randomly assign 2–4 software
        assigned = random.sample(cloud_softwares, random.randint(2, 4))

        for sw in assigned:
            cursor.execute("""
                SELECT COUNT(*) AS count FROM software_status
                WHERE computer_id = %s AND software_name = %s
            """, (pc_id, sw))
            if cursor.fetchone()["count"] == 0:
                cursor.execute("""
                    INSERT INTO software_status (computer_id, software_name, is_installed)
                    VALUES (%s, %s, TRUE)
                """, (pc_id, sw))

    conn.commit()
    print("✅ Cloud Lab software populated successfully.")

except Exception as e:
    print("⚠️ Error:", e)

finally:
    cursor.close()
    conn.close()
