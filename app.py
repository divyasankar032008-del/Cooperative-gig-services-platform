
import os
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
import pymysql
from pymysql.cursors import DictCursor
from dotenv import load_dotenv

# Load .env from the same folder as app.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE_DIR, ".env")
load_dotenv(ENV_PATH, override=False)

app = Flask(__name__)
app.secret_key = os.getenv(
    "SECRET_KEY",
    "change-this-development-key"
)


# DATABASE CONNECTION

def get_db():
    """Create a verified TLS connection to the TiDB Cloud database."""
    db_host = os.getenv("DB_HOST", "").strip()
    db_name = os.getenv("DB_NAME", "sih26089_coop").strip()
    db_user = os.getenv("DB_USER", "root").strip()
    db_password = os.getenv("DB_PASSWORD", "")
    db_port = int(os.getenv("DB_PORT", "4000"))
    ca_path = "/etc/secrets/Isrgootx1.pem"

    if not db_host:
        raise RuntimeError(
            "DB_HOST is missing. Set DB_HOST to the TiDB Cloud Gateway Address in Render Environment."
