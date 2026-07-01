import subprocess
import sys

print("Running spider...")
subprocess.run([sys.executable, "scraper/popes_spider.py"], check=True)

print("Resetting DB...")
subprocess.run([sys.executable, "reset_db.py"], check=True)

print("Seeding DB...")
subprocess.run([sys.executable, "seed_popes.py"], check=True)

print("Generating baptism names report...")
subprocess.run([sys.executable, "check_names.py"], check=True)

print("All done!")
