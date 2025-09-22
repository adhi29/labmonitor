import mysql.connector
from config import DB_CONFIG

mad_softwares = [
    "Python.Python.3.12", "Google.AndroidStudio", "Cisco.PacketTracer", 
    "Oracle.MySQL", "Bitnami.XAMPP", "Tableau.Desktop", "Microsoft.PowerBI"
]

try:
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor(dictionary=True)

    # Get lab ID of MAD Lab
    cursor.execute("SELECT id FROM labs WHERE subject = 'MAD'")
    lab = cursor.fetchone()
    if not lab:
        print("❌ MAD Lab not found")
        exit()
    lab_id = lab["id"]

    # Get PCs in MAD lab
    cursor.execute("SELECT id, hostname FROM computers WHERE lab_id = %s", (lab_id,))
    computers = cursor.fetchall()

    for pc in computers:
        pc_id = pc["id"]
        hostname = pc["hostname"]

        # Assign 3–5 random software items to each MAD PC
        import random
        assigned = random.sample(mad_softwares, random.randint(3, 5))

        for sw in assigned:
            # Check if already exists
            cursor.execute("""
                SELECT COUNT(*) AS count FROM software_status
                WHERE computer_id = %s AND software_name = %s
            """, (pc_id, sw))
            already = cursor.fetchone()["count"]  # ✅ fetchone BEFORE next query

            if already == 0:
                cursor.execute("""
                    INSERT INTO software_status (computer_id, software_name, is_installed)
                    VALUES (%s, %s, TRUE)
                """, (pc_id, sw))

    conn.commit()
    print("✅ Software updated for MAD Lab PCs.")

except Exception as e:
    print("⚠️ Error:", e)

finally:
    cursor.close()
    conn.close()
