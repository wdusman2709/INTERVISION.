from pathlib import Path
import shutil
from config.settings import DATABASE_PATH

def backup():
    if not DATABASE_PATH.exists(): raise SystemExit("Database does not exist yet.")
    target=DATABASE_PATH.with_name(DATABASE_PATH.stem+"_backup"+DATABASE_PATH.suffix)
    shutil.copy2(DATABASE_PATH,target); print(target)
if __name__=="__main__": backup()
