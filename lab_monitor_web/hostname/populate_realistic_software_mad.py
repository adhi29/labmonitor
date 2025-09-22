import mysql.connector
from config import DB_CONFIG

conn = mysql.connector.connect(**DB_CONFIG)
cursor = conn.cursor(dictionary=True)

# Realistic software for each MAD lab PC
mad_pc_software_map = {
    "mad-pc-01": ["Google.AndroidStudio", "Python.Python.3.12", "Oracle.MySQL"],
    "mad-pc-03": ["Google.AndroidStudio", "MongoDB.MongoDBCompass"],
    "mad-pc-06": ["Google.AndroidStudio", "Cisco.PacketTracer", "Bitnami.XAMPP"],
    "mad-pc-08": ["Google.AndroidStudio", "Amazon.AWSCLI", "Microsoft.PowerBI"],
    "Sameera-1920": ["Google.AndroidStudio", "Oracle.MySQL", "MongoDB.MongoDBCompass", "Cisco.PacketTracer"]
}

for hostname, software_list in mad_pc_software_map.items():
    cursor.execute("SELECT id FROM computers WHERE hostname = %s", (hostname,))
    result = cursor.fetchone()
    if result:
        computer_id = result["id"]
        for sw in software_list:
            # Prevent duplicates
            cursor.execute("""
                SELECT COUNT(*) AS count FROM software_status
                WHERE computer_id = %s AND software_name = %s
            """, (computer_id, sw))
            if cursor.fetchone()["count"] == 0:
                cursor.execute("""
                    INSERT INTO software_status (computer_id, software_name, is_installed)
                    VALUES (%s, %s, TRUE)
                """, (computer_id, sw))
        print(f"✅ Inserted software for {hostname}")
    else:
        print(f"❌ Hostname not found in computers table: {hostname}")

conn.commit()
cursor.close()
conn.close()
print("✅ Done inserting software for MAD lab PCs.")
