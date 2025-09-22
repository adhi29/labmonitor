import mysql.connector
from tabulate import tabulate

# Connect to MySQL
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Password1^2",  # replace your password
    database="smart_lab_monitor"
)
cursor = db.cursor(dictionary=True)

# Fetch all pending issues
cursor.execute("""
    SELECT issues.id, labs.name AS lab_name, computers.pc_name, issues.issue_type,
           issues.description, issues.timestamp, issues.status
    FROM issues
    JOIN labs ON issues.lab_id = labs.id
    JOIN computers ON issues.computer_id = computers.id
    ORDER BY issues.timestamp DESC
""")

issues = cursor.fetchall()

if not issues:
    print("\n✅ No issues reported.")
else:
    print("\n🔧 Reported Issues:")
    print(tabulate(issues, headers="keys", tablefmt="grid"))

    # Ask admin if they want to resolve any issue
    resolve = input("\nDo you want to mark any issue as 'Resolved'? (yes/no): ").strip().lower()
    if resolve == "yes":
        issue_id = input("Enter Issue ID to mark as resolved: ").strip()
        cursor.execute("UPDATE issues SET status = 'Resolved' WHERE id = %s", (issue_id,))
        db.commit()
        print(f"✅ Issue ID {issue_id} marked as Resolved.")

cursor.close()
db.close()
