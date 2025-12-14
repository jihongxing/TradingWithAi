"""
检查数据库表列 / Check database table columns
"""
import psycopg2

conn = psycopg2.connect(
    host='localhost',
    port=5500,
    user='quant',
    password='quant123',
    dbname='quant_platform'
)
cur = conn.cursor()

# 检查 data_versions 表是否存在
cur.execute("""
    SELECT table_name FROM information_schema.tables 
    WHERE table_schema = 'public' AND table_name = 'data_versions'
""")
table_exists = cur.fetchone()

if table_exists:
    print("data_versions 表存在，列信息:")
    cur.execute("""
        SELECT column_name, data_type 
        FROM information_schema.columns 
        WHERE table_name = 'data_versions'
        ORDER BY ordinal_position
    """)
    for row in cur.fetchall():
        print(f"  - {row[0]}: {row[1]}")
else:
    print("data_versions 表不存在")

conn.close()
