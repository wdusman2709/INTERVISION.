from database.seed import seed
from config.settings import DATABASE_PATH
seed(); print("OK - database initialized:",DATABASE_PATH)
