
import os
import time

import psycopg
from flask import Flask, jsonify, request

app = Flask(__name__)

DB_HOST = os.getenv("DB_HOST", "day2-postgres")
DB_NAME = os.getenv("DB_NAME", "day2db")
DB_USER = os.getenv("DB_USER", "day2user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "day2-lab-password")
DB_PORT = int(os.getenv("DB_PORT", "5432"))


def get_db_connection():
    return psycopg.connect(
        host=DB_HOST,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        port=DB_PORT,
        connect_timeout=3
    )


def initialize_database():
    for attempt in range(10):
        try:
            with get_db_connection() as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS products (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(100) NOT NULL,
                        price NUMERIC(10, 2) NOT NULL
                    )
                """)
            print("Database initialized successfully")
            return
        except psycopg.OperationalError as error:
            print(f"Database connection attempt {attempt + 1}/10 failed: {error}")
            time.sleep(3)

    raise RuntimeError("Could not connect to PostgreSQL")


@app.route("/", methods=["GET"])
def home():
    return jsonify({"message": "Day 2 DevOps REST API is running"})


@app.route("/health", methods=["GET"])
def health():
    try:
        with get_db_connection() as conn:
            conn.execute("SELECT 1")
        return jsonify({"status": "UP", "database": "connected"}), 200
    except psycopg.Error:
        return jsonify({"status": "DOWN", "database": "disconnected"}), 503


@app.route("/products", methods=["GET"])
def get_products():
    with get_db_connection() as conn:
        rows = conn.execute(
            "SELECT id, name, price FROM products ORDER BY id"
        ).fetchall()

    products = [
        {"id": row[0], "name": row[1], "price": float(row[2])}
        for row in rows
    ]

    return jsonify(products), 200


@app.route("/products", methods=["POST"])
def add_product():
    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data.get("name") or "price" not in data:
        return jsonify({"error": "name and price are required"}), 400

    try:
        price = float(data["price"])
        if not price >= 0 or not __import__("math").isfinite(price):
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "price must be a non-negative number"}), 400

    with get_db_connection() as conn:
        row = conn.execute(
            "INSERT INTO products (name, price) VALUES (%s, %s) RETURNING id, name, price",
            (data["name"], price)
        ).fetchone()

    return jsonify({
        "id": row[0],
        "name": row[1],
        "price": float(row[2])
    }), 201


if __name__ == "__main__":
    initialize_database()
    app.run(host="0.0.0.0", port=5000)

