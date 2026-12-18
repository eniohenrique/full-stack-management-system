"""API e interface de gestão de chamados fictícios."""
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import hashlib
import hmac
import os
from pathlib import Path
import secrets
import sqlite3
import time
from typing import Literal
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, salt TEXT, digest TEXT, role TEXT);
CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, username TEXT, expires INTEGER);
CREATE TABLE IF NOT EXISTS tickets (id INTEGER PRIMARY KEY, title TEXT NOT NULL, priority TEXT NOT NULL,
 status TEXT NOT NULL, created TEXT NOT NULL);
"""


def digest(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 310_000).hex()


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


@contextmanager
def database(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.row_factory = sqlite3.Row
        yield db


def init_db(path):
    with database(path) as db:
        db.executescript(SCHEMA)


def add_user(path, username, password, role):
    if role not in ('admin', 'viewer') or len(password) < 12:
        raise ValueError('Perfil inválido ou senha com menos de 12 caracteres.')
    salt = secrets.token_hex(16)
    with database(path) as db:
        db.execute('INSERT OR IGNORE INTO users VALUES (?,?,?,?)',
                   (username, salt, digest(password, salt), role))


class Login(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class Ticket(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    priority: Literal['low', 'medium', 'high']
    status: Literal['open', 'in_progress', 'closed'] = 'open'


class Status(BaseModel):
    status: Literal['open', 'in_progress', 'closed']


def make_app(path):
    init_db(path)
    api = FastAPI(title='Service Desk Lab', version='1.0.0')

    def authenticated(authorization: str = Header(default='')):
        if not authorization.startswith('Bearer '):
            raise HTTPException(401, 'Sessão necessária')
        token = hash_token(authorization[7:])
        with database(path) as db:
            row = db.execute('SELECT u.username,u.role FROM sessions s JOIN users u USING(username) WHERE token_hash=? AND expires>?',
                             (token, int(time.time()))).fetchone()
        if row is None:
            raise HTTPException(401, 'Sessão inválida ou expirada')
        return dict(row)

    def admin(user=Depends(authenticated)):
        if user['role'] != 'admin':
            raise HTTPException(403, 'Apenas administradores')
        return user

    @api.post('/api/login')
    def login(body: Login):
        with database(path) as db:
            row = db.execute('SELECT * FROM users WHERE username=?', (body.username,)).fetchone()
            salt = row['salt'] if row else '00' * 16
            candidate = digest(body.password, salt)
            if not row or not hmac.compare_digest(candidate, row['digest']):
                raise HTTPException(401, 'Credenciais inválidas')
            token = secrets.token_urlsafe(32)
            now = int(time.time())
            db.execute('DELETE FROM sessions WHERE expires<=?', (now,))
            db.execute('INSERT INTO sessions VALUES (?,?,?)', (hash_token(token), row['username'], now + 3600))
        return {'token': token, 'username': row['username'], 'role': row['role']}

    @api.post('/api/logout')
    def logout(authorization: str = Header(default=''), user=Depends(authenticated)):
        with database(path) as db:
            db.execute('DELETE FROM sessions WHERE token_hash=?', (hash_token(authorization[7:]),))
        return {'ok': True}

    @api.get('/api/me')
    def me(user=Depends(authenticated)):
        return user

    @api.get('/api/tickets')
    def tickets(user=Depends(authenticated)):
        with database(path) as db:
            return [dict(r) for r in db.execute('SELECT * FROM tickets ORDER BY id DESC')]

    @api.post('/api/tickets', status_code=201)
    def create(body: Ticket, user=Depends(admin)):
        title = body.title.strip()
        if len(title) < 3:
            raise HTTPException(422, 'Título inválido')
        with database(path) as db:
            cursor = db.execute('INSERT INTO tickets(title,priority,status,created) VALUES (?,?,?,?)',
                                (title, body.priority, body.status, datetime.now(timezone.utc).isoformat()))
            return dict(db.execute('SELECT * FROM tickets WHERE id=?', (cursor.lastrowid,)).fetchone())

    @api.patch('/api/tickets/{ticket_id}')
    def change(ticket_id: int, body: Status, user=Depends(admin)):
        with database(path) as db:
            if not db.execute('UPDATE tickets SET status=? WHERE id=?', (body.status, ticket_id)).rowcount:
                raise HTTPException(404, 'Chamado não encontrado')
            return dict(db.execute('SELECT * FROM tickets WHERE id=?', (ticket_id,)).fetchone())

    @api.delete('/api/tickets/{ticket_id}')
    def delete(ticket_id: int, user=Depends(admin)):
        with database(path) as db:
            if not db.execute('DELETE FROM tickets WHERE id=?', (ticket_id,)).rowcount:
                raise HTTPException(404, 'Chamado não encontrado')
        return {'ok': True}

    @api.get('/healthz')
    def health():
        return {'status': 'ok'}

    api.mount('/', StaticFiles(directory=Path(__file__).parent / 'static', html=True), name='dashboard')
    return api


def create_app():
    path = os.environ.get('DATABASE_PATH', 'tickets.db')
    api = make_app(path)
    for username, env, role in [('admin', 'ADMIN_PASSWORD', 'admin'), ('viewer', 'VIEWER_PASSWORD', 'viewer')]:
        if os.environ.get(env):
            add_user(path, username, os.environ[env], role)
    return api
