#
# import mysql.connector as vp
#
# def mysql_connection():
#     conn_info = {
#         "host": "103.193.178.121",
#         "user": "trec.orangtua.db",
#         "password": "sD110NtVk)qprc@&",
#         "database": "trecxorangtua_intgr",
#         "connection_timeout": 5
#     }
#     try:
#         connection = vp.connect(**conn_info)
#         cursor = connection.cursor()
#         print("Connection established")
#         return connection, cursor
#
#     except vp.Error as e:
#         print(f"Connection failed: {e}")
#         return None, None
#


from sqlalchemy import create_engine
import urllib.parse

def mysql_connection():
    # 1. Database Credentials & Encoding
    USER = "trec.orangtua.db"
    raw_password = "sD110NtVk)qprc@&"
    # URL encode the password to safely handle characters like @ and )
    PASSWORD = urllib.parse.quote_plus(raw_password)

    HOST = "103.193.178.121"
    PORT = "3306"
    DB_NAME = "trecxorangtua_intgr"

    # Create the engine with the encoded password
    engine = create_engine(f"mysql+pymysql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB_NAME}")

    return engine