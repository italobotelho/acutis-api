import subprocess
import sys

print("Running spider...")
subprocess.run([sys.executable, "scraper/popes_spider.py"], check=True)

print("Resetting DB...")
subprocess.run([sys.executable, "reset_db.py"], check=True)

print("Seeding Popes...")
subprocess.run([sys.executable, "seed_popes.py"], check=True)

print("Seeding Saints...")
subprocess.run([sys.executable, "seed_saints.py"], check=True)

print("Unifying Popes and Saints...")
subprocess.run([sys.executable, "link_popes_saints.py"], check=True)

print("ETL Completo!")
