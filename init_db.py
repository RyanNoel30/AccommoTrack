
from database import initialize_database, fetch_all, DB_PATH


def main():
    initialize_database()

    tables = fetch_all("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """)

    print("=" * 50)
    print("ACCOMMOTRACK DATABASE INITIALIZATION")
    print("=" * 50)

    print("\nDatabase created successfully!")
    print(f"Database location: {DB_PATH}")

    print("\nDatabase tables:")

    for table in tables:
        print(f"  [OK] {table['name']}")

    print(f"\nTotal tables created: {len(tables)}")
    print("Database initialization complete.")


if __name__ == "__main__":
    main()
