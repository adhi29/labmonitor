import os
import time
import socket
import mysql.connector
from datetime import datetime

# ✅ Replace with your actual MySQL config
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Password1^2',
    'database': 'smart_lab_monitor'
}

# 🔍 Get hostname of the PC running the agent
hostname = socket.gethostname()
print(f"🔄 Agent running for: {hostname}")

# ✅ Optional: Check if winget is installed
if os.system("winget -v") != 0:
    print("❌ Winget is not available on this machine.")
    exit()

# 🔁 Loop forever
while True:
    try:
        db = mysql.connector.connect(**DB_CONFIG)
        cursor = db.cursor(dictionary=True)

        # 🎯 Get all pending software installations for this PC
        cursor.execute("""
            SELECT * FROM install_queue
            WHERE hostname = %s AND status = 'Pending'
        """, (hostname,))
        tasks = cursor.fetchall()

        for task in tasks:
            software = task['software_name']
            queue_id = task['id']

            print(f"\n🛠 Attempting to install: {software}")

            # Run winget command
            install_cmd = f'winget install --accept-package-agreements --accept-source-agreements -e --id "{software}"'
            result = os.system(install_cmd)

            if result == 0:
                print(f"✅ Successfully installed: {software}")
                cursor.execute("""
                    UPDATE install_queue
                    SET status = 'Installed', installed_at = %s
                    WHERE id = %s
                """, (datetime.now(), queue_id))
            else:
                print(f"❌ Failed to install: {software}")
                cursor.execute("""
                    UPDATE install_queue
                    SET status = 'Failed'
                    WHERE id = %s
                """, (queue_id,))

        db.commit()
        cursor.close()
        db.close()

    except Exception as e:
        print(f"⚠️ Error occurred: {e}")

    print("⏳ Waiting 20 seconds before next check...\n")
    time.sleep(20)
