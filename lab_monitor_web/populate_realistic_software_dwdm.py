import mysql.connector
from config import DB_CONFIG
import random

dwdm_softwares = [
    "Cisco.PacketTracer", "Python.Python.3.12",
    "Microsoft.PowerBI", "Google.AndroidStudio", "MongoDB.MongoDBCompass"
]

try:
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor(dictionary=True)

    # Get lab ID of DWDM Lab
    cursor.execute("SELECT id FROM labs WHERE subject = 'DWDM'")
    lab = cursor.fetchone()
    if not lab:
        print("❌ DWDM Lab not found")
        exit()
    lab_id = lab["id"]

    # Get all computers in DWDM lab
    cursor.execute("SELECT id, hostname FROM computers WHERE lab_id = %s", (lab_id,))
    computers = cursor.fetchall()

    for pc in computers:
        pc_id = pc["id"]
        hostname = pc["hostname"]

        # Assign 2–4 software randomly
        assigned = random.sample(dwdm_softwares, random.randint(2, 4))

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
    print("✅ DWDM Lab software populated successfully.")

except Exception as e:
    print("⚠️ Error:", e)

finally:
    cursor.close()
    conn.close()
