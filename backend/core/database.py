import oracledb
from core.config import settings

class DBConnection:
    @staticmethod
    def get_connection():
        return oracledb.connect(
            user=settings.DB_USER,
            password=settings.DB_PASSWORD,
            dsn=settings.DB_DSN
        )
