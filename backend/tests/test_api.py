"""
Basic test suite for FoodTracker backend
Run with: pytest tests/
"""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta
from urllib.parse import urlsplit

import pytest

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(BACKEND)

# Never let a developer's real settings reach the tests.
for _name in ('DATABASE_URL', 'DATABASE_PATH', 'VERCEL', 'RAILWAY_ENVIRONMENT',
              'RAILWAY_ENVIRONMENT_NAME', 'RAILWAY_VOLUME_MOUNT_PATH'):
    os.environ.pop(_name, None)

# backend/ itself, not the repository root: the root has its own app.py (the
# Vercel entry), and importing that one by mistake broke every test.
sys.path.insert(0, BACKEND)

import app as backend
from app import app, init_db

TEST_DATABASE_URL = os.environ.get('TEST_DATABASE_URL', '')


def empty_postgres():
    """Drop all tables. Only ever on this machine, in a database named *test*."""
    import psycopg
    parts = urlsplit(TEST_DATABASE_URL)
    assert parts.hostname in ('localhost', '127.0.0.1'), 'TEST_DATABASE_URL must be local'
    assert 'test' in parts.path, 'the test database name must contain "test"'
    with psycopg.connect(TEST_DATABASE_URL) as conn:
        conn.execute('DROP TABLE IF EXISTS auth_attempts, tokens, friendships, food_entries, users')


@pytest.fixture(params=['sqlite', 'postgres'])
def client(request, tmp_path, monkeypatch):
    """Test client on an empty throwaway database, once per database type"""
    if request.param == 'postgres':
        if not TEST_DATABASE_URL:
            assert not os.environ.get('CI'), 'CI must run the Postgres tests'
            pytest.skip('set TEST_DATABASE_URL to a local Postgres to run this')
        empty_postgres()
        monkeypatch.setattr(backend, 'DATABASE_URL', TEST_DATABASE_URL)
    else:
        monkeypatch.setattr(backend, 'DATABASE_URL', '')
        monkeypatch.setattr(backend, 'DB_NAME', str(tmp_path / 'test.db'))
    monkeypatch.setattr(backend, '_db_ready', False)
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


@pytest.fixture(autouse=True)
def no_live_usda(monkeypatch):
    """Tests never call the real USDA API; a failing call uses the demo list"""
    def offline(*args, **kwargs):
        raise backend.requests.ConnectionError('offline in tests')
    monkeypatch.setattr(backend.requests, 'get', offline)


def sign_up(client, username):
    response = client.post('/api/register', json={'username': username, 'password': 'testpass123'})
    assert response.status_code == 201, response.get_json()
    data = response.get_json()
    return data['user_id'], {'Authorization': data['token']}


def run_sql(sql, params=()):
    conn = backend.connect()
    conn.cursor().execute(sql, params)
    conn.commit()
    conn.close()

def test_health_check(client):
    """Test basic health check"""
    response = client.get('/')
    assert response.status_code == 200

def test_register_user(client):
    """Test user registration"""
    response = client.post('/api/register', json={
        'username': 'testuser',
        'password': 'testpass123'
    })
    assert response.status_code == 201

def test_login_user(client):
    """Test user login"""
    # First register
    client.post('/api/register', json={
        'username': 'testuser2',
        'password': 'testpass123'
    })
    
    # Then login
    response = client.post('/api/login', json={
        'username': 'testuser2',
        'password': 'testpass123'
    })
    assert response.status_code == 200
    data = response.get_json()
    assert 'token' in data

def test_food_search_requires_auth(client):
    """Test that food search requires authentication"""
    response = client.get('/api/food/search?query=chicken')
    assert response.status_code == 401

def test_food_search_with_auth(client):
    """Test food search with valid token"""
    # Register and login
    client.post('/api/register', json={
        'username': 'testuser3',
        'password': 'testpass123'
    })
    
    login_response = client.post('/api/login', json={
        'username': 'testuser3',
        'password': 'testpass123'
    })
    token = login_response.get_json()['token']
    
    # Search for food
    response = client.get('/api/food/search?query=chicken', 
                         headers={'Authorization': token})
    assert response.status_code == 200
    data = response.get_json()
    assert 'results' in data

def test_log_food(client):
    """Test logging food entry"""
    # Register and login
    client.post('/api/register', json={
        'username': 'testuser4',
        'password': 'testpass123'
    })
    
    login_response = client.post('/api/login', json={
        'username': 'testuser4',
        'password': 'testpass123'
    })
    token = login_response.get_json()['token']
    
    # Log food
    response = client.post('/api/food', 
                          headers={'Authorization': token},
                          json={
                              'meal_name': 'Test Meal',
                              'calories': 300,
                              'protein': 25,
                              'carbs': 30,
                              'fats': 10
                          })
    assert response.status_code == 201

def test_get_diary(client):
    """Test retrieving food diary"""
    # Register and login
    client.post('/api/register', json={
        'username': 'testuser5',
        'password': 'testpass123'
    })
    
    login_response = client.post('/api/login', json={
        'username': 'testuser5',
        'password': 'testpass123'
    })
    token = login_response.get_json()['token']
    
    # Get diary
    response = client.get('/api/food', 
                         headers={'Authorization': token})
    assert response.status_code == 200
    data = response.get_json()
    assert isinstance(data, list)


def test_search_uses_demo_list_when_usda_is_down(client):
    _, auth = sign_up(client, 'alice')
    results = client.get('/api/food/search?query=banana', headers=auth).get_json()['results']
    assert results[0]['name'] == 'Banana, Medium'


# --- Storage ---------------------------------------------------------------

def run_root_entry(tmp_path, **env):
    """Load the root app.py the way Vercel does and make three requests."""
    code = (
        'import json, app\n'
        'c = app.app.test_client()\n'
        'r = c.post("/api/login", json={"username": "a", "password": "b"})\n'
        'print(json.dumps([r.status_code, r.get_json(), c.get("/").status_code]))\n'
    )
    clean = {k: v for k, v in os.environ.items() if k != 'TEST_DATABASE_URL'}
    result = subprocess.run([sys.executable, '-c', code], cwd=tmp_path, capture_output=True, text=True,
                            env={**clean, 'PYTHONPATH': ROOT, **env})
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout), result.stderr


def test_vercel_without_database_refuses_to_store_data(tmp_path):
    (status, body, page), log = run_root_entry(tmp_path, VERCEL='1', DATABASE_PATH=str(tmp_path / 'x.db'))
    assert status == 503
    assert 'cannot save data' in body['error']
    assert page == 200
    assert 'DATABASE_URL is not set' in log
    assert list(tmp_path.iterdir()) == []


def test_local_root_entry_uses_sqlite(tmp_path):
    (status, _, _), _ = run_root_entry(tmp_path, DATABASE_PATH=str(tmp_path / 'x.db'))
    assert status == 401
    assert (tmp_path / 'x.db').exists()


def test_railway_needs_a_volume_or_database(monkeypatch):
    monkeypatch.setattr(backend, 'DATABASE_URL', '')
    monkeypatch.setenv('RAILWAY_ENVIRONMENT_NAME', 'production')
    assert 'DATABASE_URL is not set' in backend.storage_problem()
    monkeypatch.setenv('RAILWAY_VOLUME_MOUNT_PATH', '/data')
    assert 'DATABASE_URL is not set' in backend.storage_problem()
    monkeypatch.setattr(backend, 'DB_NAME', '/data/foodtracker.db')
    assert backend.storage_problem() is None
    monkeypatch.delenv('RAILWAY_VOLUME_MOUNT_PATH')
    monkeypatch.setattr(backend, 'DATABASE_URL', 'postgresql://example')
    assert backend.storage_problem() is None


def test_unreachable_database_is_a_clean_error(client, monkeypatch):
    monkeypatch.setattr(backend, 'DATABASE_URL', 'postgresql://nobody@127.0.0.1:1/none')
    response = client.post('/api/login', json={'username': 'alice', 'password': 'x'})
    assert response.status_code == 503
    assert '127.0.0.1' not in response.get_data(as_text=True)


def test_data_survives_a_restart(client, monkeypatch):
    _, auth = sign_up(client, 'alice')
    client.post('/api/food', headers=auth, json={'meal_name': 'Soup', 'calories': 100})
    monkeypatch.setattr(backend, '_db_ready', False)
    assert [e['meal_name'] for e in client.get('/api/food', headers=auth).get_json()] == ['Soup']


# --- Sign-in ---------------------------------------------------------------

@pytest.mark.parametrize('path', ['/api/register', '/api/login'])
@pytest.mark.parametrize('body', [
    {}, [], 'text', {'username': 'alice'}, {'password': 'testpass123'},
    {'username': 5, 'password': 'testpass123'}, {'username': 'alice', 'password': ['x']},
    {'username': 'al\x00ce', 'password': 'testpass123'}, {'username': 'alice', 'password': '\ud800aaaaaaaa'},
])
def test_bad_credentials_body_is_400(client, path, body):
    response = client.post(path, json=body)
    assert response.status_code == 400
    assert response.get_json()['error']


def test_body_that_is_not_json_is_400(client):
    assert client.post('/api/login', data='hello').status_code == 400


@pytest.mark.parametrize('username,password', [
    ('alice', 'short'), ('al', 'testpass123'), ('a' * 31, 'testpass123'), ('<b>bob</b>', 'testpass123'),
])
def test_register_rules(client, username, password):
    response = client.post('/api/register', json={'username': username, 'password': password})
    assert response.status_code == 400


def test_username_is_unique(client):
    sign_up(client, 'alice')
    response = client.post('/api/register', json={'username': 'alice', 'password': 'testpass123'})
    assert (response.status_code, response.get_json()['error']) == (400, 'Username already exists')


def test_old_account_with_short_password_can_still_log_in(client):
    sign_up(client, 'someone')
    run_sql('INSERT INTO users (username, password) VALUES (?, ?)',
            ('x', backend.hashlib.sha256(b'abc').hexdigest()))
    for _ in range(2):  # the second login uses the upgraded hash
        assert client.post('/api/login', json={'username': 'x', 'password': 'abc'}).status_code == 200


def test_account_and_session_from_before_flask_3_still_work(client):
    # Written by the app on Flask 2.3.0 and Werkzeug 2.3.7 for a made-up password.
    stored = ('pbkdf2:sha256:200000$4af1a36b25065095c26136cc867feaf4$'
              '9d4659769943cd3f64ed4bb352f94eef3cec807ef39f4786eed9a75f57c75f69')
    sign_up(client, 'someone')
    run_sql('UPDATE users SET password = ?', (stored,))
    run_sql('UPDATE tokens SET token = ?', ('ab' * 32,))
    assert client.get('/api/food', headers={'Authorization': 'ab' * 32}).status_code == 200
    for password, status in (('oldpass34', 200), ('oldpass35', 401)):
        assert client.post('/api/login', json={'username': 'someone', 'password': password}).status_code == status


def test_expired_token_is_rejected(client):
    _, auth = sign_up(client, 'alice')
    assert client.get('/api/food', headers=auth).status_code == 200
    run_sql('UPDATE tokens SET created_at = ?',
            (backend.utc_text(backend.utc_now() - timedelta(days=31)),))
    assert client.get('/api/food', headers=auth).status_code == 401


def test_login_is_limited_after_repeated_failures(client):
    sign_up(client, 'alice')
    sign_up(client, 'bob')
    guess = {'username': 'alice', 'password': 'wrong'}
    right = {'username': 'alice', 'password': 'testpass123'}
    for _ in range(9):
        assert client.post('/api/login', json=guess).status_code == 401
    for _ in range(5):  # successful logins do not count
        assert client.post('/api/login', json=right).status_code == 200
    assert client.post('/api/login', json=guess).status_code == 401
    blocked = client.post('/api/login', json=right)
    assert blocked.status_code == 429
    assert blocked.headers['Retry-After'] == '900'
    assert client.post('/api/login', json={'username': 'bob', 'password': 'testpass123'}).status_code == 200
    run_sql('UPDATE auth_attempts SET created_at = ?',
            (backend.utc_text(backend.utc_now() - timedelta(minutes=16)),))
    assert client.post('/api/login', json=right).status_code == 200


def test_one_address_cannot_try_many_accounts(client):
    codes = [client.post('/api/login', json={'username': f'user{n}', 'password': 'x'}).status_code
             for n in range(51)]
    assert codes == [401] * 50 + [429]


def test_registration_is_limited(client):
    for n in range(20):
        sign_up(client, f'user{n}')
    response = client.post('/api/register', json={'username': 'onemore', 'password': 'testpass123'})
    assert response.status_code == 429


def test_forwarded_address_is_only_trusted_on_known_hosts(monkeypatch):
    with app.test_request_context('/', headers={'X-Real-Ip': '203.0.113.9'},
                                  environ_base={'REMOTE_ADDR': '10.0.0.1'}):
        assert backend.client_ip() == '10.0.0.1'
        monkeypatch.setenv('VERCEL', '1')
        assert backend.client_ip() == '203.0.113.9'


def test_other_sites_get_no_cors_access(client):
    response = client.get('/api/food', headers={'Origin': 'https://example.com'})
    assert 'Access-Control-Allow-Origin' not in response.headers


# --- Food entries ----------------------------------------------------------

@pytest.mark.parametrize('change', [
    {'meal_name': None}, {'meal_name': '  '}, {'meal_name': 'x' * 201}, {'meal_name': 7},
    {'meal_name': 'a\x00b'}, {'calories': None}, {'calories': '300'}, {'calories': -1},
    {'calories': 10**12}, {'calories': True}, {'calories': float('nan')}, {'protein': 'lots'},
    {'protein': None}, {'fats': -5}, {'notes': 3}, {'notes': 'x' * 2001},
])
def test_bad_food_entry_is_400_and_not_saved(client, change):
    _, auth = sign_up(client, 'alice')
    response = client.post('/api/food', headers=auth, json={'meal_name': 'Soup', 'calories': 100, **change})
    assert response.status_code == 400
    assert client.get('/api/food', headers=auth).get_json() == []


def test_food_entry_needs_name_and_calories(client):
    _, auth = sign_up(client, 'alice')
    assert client.post('/api/food', headers=auth, json={}).status_code == 400


def test_food_entry_round_trip(client):
    user_id, auth = sign_up(client, 'alice')
    created = client.post('/api/food', headers=auth, json={
        'meal_name': 'Soup 100% ?', 'calories': 300, 'protein': 22.6, 'notes': 'é 🍜'})
    entry, = client.get('/api/food', headers=auth).get_json()
    logged_at = entry.pop('logged_at')
    assert entry == {'id': created.get_json()['id'], 'user_id': user_id, 'meal_name': 'Soup 100% ?',
                     'calories': 300, 'protein': 23, 'carbs': 0, 'fats': 0, 'notes': 'é 🍜'}
    logged = datetime.strptime(logged_at, '%Y-%m-%dT%H:%M:%SZ')  # marked as UTC
    assert abs(backend.utc_now() - logged) < timedelta(minutes=1)


def test_today_is_the_users_day(client):
    _, auth = sign_up(client, 'alice')
    # 8 pm on 17 December in New York is already 18 December in UTC.
    for name, logged_at in [('lunch', '2026-12-17 17:00:00'), ('dinner', '2026-12-18 01:00:00'),
                            ('next breakfast', '2026-12-18 13:00:00')]:
        client.post('/api/food', headers=auth, json={'meal_name': name, 'calories': 100})
        run_sql('UPDATE food_entries SET logged_at = ? WHERE meal_name = ?', (logged_at, name))

    def day(query):
        names = [e['meal_name'] for e in client.get(f'/api/food?{query}', headers=auth).get_json()]
        total = client.get(f'/api/food/stats?{query}', headers=auth).get_json()['total_calories']
        assert total == (100 * len(names) or None)
        return names

    assert day('date=2026-12-17&tz_offset=300') == ['dinner', 'lunch']
    assert day('date=2026-12-18&tz_offset=300') == ['next breakfast']
    assert day('date=2026-12-18') == ['next breakfast', 'dinner']
    assert day('date=2026-12-19&tz_offset=-540') == []


@pytest.mark.parametrize('query', ['date=today', 'date=2026-13-01', 'date=2026-12-17&tz_offset=x',
                                   'date=2026-12-17&tz_offset=99999', 'date=0001-01-01&tz_offset=-60'])
def test_bad_date_is_400(client, query):
    _, auth = sign_up(client, 'alice')
    assert client.get(f'/api/food?{query}', headers=auth).status_code == 400
    assert client.get(f'/api/food/stats?{query}', headers=auth).status_code == 400


# --- Friends ---------------------------------------------------------------

def can_read(client, auth, owner_id):
    """True if the diary is readable; the feed must always agree."""
    status = client.get(f'/api/friends/{owner_id}/food', headers=auth).status_code
    feed = client.get('/api/feed', headers=auth).get_json()
    listed = client.get('/api/friends', headers=auth).get_json()
    readable = status == 200
    assert status in (200, 403)
    assert (owner_id in [e['user_id'] for e in feed]) == readable
    assert (owner_id in [f['id'] for f in listed]) == readable
    return readable


@pytest.fixture
def pair(client):
    alice, bob = sign_up(client, 'alice'), sign_up(client, 'bob')
    for _, auth in (alice, bob):
        client.post('/api/food', headers=auth, json={'meal_name': 'Soup', 'calories': 100})
    return alice, bob


def test_diary_is_private_until_the_other_person_accepts(client, pair):
    (alice, alice_auth), (bob, bob_auth) = pair
    response = client.post('/api/friends', headers=alice_auth, json={'friend_id': bob})
    assert response.get_json()['status'] == 'pending'
    assert not can_read(client, alice_auth, bob)
    assert not can_read(client, bob_auth, alice)
    # The person who asked cannot accept on the other's behalf.
    assert client.post(f'/api/friends/requests/{bob}/accept', headers=alice_auth).status_code == 404
    assert client.post('/api/friends', headers=alice_auth, json={'friend_id': bob}).status_code == 400
    assert not can_read(client, alice_auth, bob)

    assert client.get('/api/friends/requests', headers=alice_auth).get_json() == []
    assert client.get('/api/friends/requests', headers=bob_auth).get_json() == [{'id': alice, 'username': 'alice'}]
    assert client.post(f'/api/friends/requests/{alice}/accept', headers=bob_auth).status_code == 200
    assert can_read(client, alice_auth, bob)
    assert can_read(client, bob_auth, alice)
    assert client.get('/api/friends/requests', headers=bob_auth).get_json() == []
    assert client.post('/api/friends', headers=bob_auth, json={'friend_id': alice}).status_code == 400


def test_declined_request_shares_nothing(client, pair):
    (alice, alice_auth), (bob, bob_auth) = pair
    client.post('/api/friends', headers=alice_auth, json={'friend_id': bob})
    assert client.delete(f'/api/friends/{alice}', headers=bob_auth).status_code == 200
    assert client.post(f'/api/friends/requests/{alice}/accept', headers=bob_auth).status_code == 404
    assert not can_read(client, alice_auth, bob)


def test_adding_someone_who_asked_accepts(client, pair):
    (alice, alice_auth), (bob, bob_auth) = pair
    client.post('/api/friends', headers=alice_auth, json={'friend_id': bob})
    response = client.post('/api/friends', headers=bob_auth, json={'friend_id': alice})
    assert response.get_json()['status'] == 'accepted'
    assert can_read(client, alice_auth, bob)


@pytest.mark.parametrize('remover', [0, 1])
def test_either_friend_can_end_it(client, pair, remover):
    (alice, alice_auth), (bob, bob_auth) = pair
    client.post('/api/friends', headers=alice_auth, json={'friend_id': bob})
    client.post(f'/api/friends/requests/{alice}/accept', headers=bob_auth)
    other = pair[1 - remover][0]
    assert client.delete(f'/api/friends/{other}', headers=pair[remover][1]).status_code == 200
    assert not can_read(client, alice_auth, bob)
    assert not can_read(client, bob_auth, alice)


def test_friend_id_is_checked(client):
    alice, auth = sign_up(client, 'alice')
    for friend_id, status in [(None, 400), ('2', 400), (True, 400), (10**30, 400), (alice, 400), (999, 404)]:
        assert client.post('/api/friends', headers=auth, json={'friend_id': friend_id}).status_code == status


@pytest.mark.parametrize('method,path', [
    ('GET', '/api/food'), ('POST', '/api/food'), ('GET', '/api/food/stats'), ('GET', '/api/users/search?q=al'),
    ('GET', '/api/friends'), ('POST', '/api/friends'), ('GET', '/api/friends/requests'),
    ('POST', '/api/friends/requests/1/accept'), ('DELETE', '/api/friends/1'),
    ('GET', '/api/friends/1/food'), ('GET', '/api/feed'),
])
def test_signed_in_routes_need_a_token(client, method, path):
    assert client.open(path, method=method).status_code == 401
    assert client.open(path, method=method, headers={'Authorization': 'wrong'}).status_code == 401


def test_user_search(client):
    _, auth = sign_up(client, 'alice')
    sign_up(client, 'Bob_by')
    sign_up(client, 'bobxby')

    def search(text):
        rows = client.get('/api/users/search', query_string={'q': text}, headers=auth).get_json()
        return sorted(row['username'] for row in rows)

    assert search('bob') == ['Bob_by', 'bobxby']
    assert search('o_x') == search('%%') == search('') == search('b') == search('alice') == []
    assert search('b_by') == ['Bob_by']


def test_old_friendships_become_requests(tmp_path, monkeypatch):
    path = str(tmp_path / 'old.db')
    monkeypatch.setattr(backend, 'DATABASE_URL', '')
    monkeypatch.setattr(backend, 'DB_NAME', path)
    conn = sqlite3.connect(path)
    conn.execute('CREATE TABLE friends (user_id INTEGER, friend_id INTEGER, PRIMARY KEY (user_id, friend_id))')
    conn.executemany('INSERT INTO friends VALUES (?, ?)', [(2, 1), (1, 2), (1, 3), (3, 1)])
    conn.commit()
    init_db()
    conn.execute('DELETE FROM friendships WHERE requester_id = 1')  # declined
    conn.commit()
    init_db()  # a restart must not bring it back
    rows = conn.execute('SELECT requester_id, addressee_id, accepted_at FROM friendships').fetchall()
    assert rows == [(2, 1, None)]
    assert conn.execute('SELECT COUNT(*) FROM friends_before_consent').fetchone() == (4,)
    conn.close()


# --- Frontend files --------------------------------------------------------

def test_public_matches_frontend():
    """Vercel serves public/, Flask serves frontend/: they must not drift apart"""
    for name in os.listdir(os.path.join(ROOT, 'frontend')):
        with open(os.path.join(ROOT, 'frontend', name), 'rb') as a, open(os.path.join(ROOT, 'public', name), 'rb') as b:
            assert a.read() == b.read(), name


@pytest.mark.skipif(not shutil.which('node') and not os.environ.get('CI'), reason='needs Node.js')
def test_service_worker_prefers_the_network():
    script = '''
      const handlers = {}, store = new Map([['/', 'old page']]);
      const cache = { addAll: async () => {}, put: async (k, v) => store.set(k, v.body) };
      let online = true, claimed = false;
      globalThis.self = { location: { origin: 'https://app.test' }, skipWaiting() {},
        clients: { claim: async () => { claimed = true; } },
        addEventListener: (name, fn) => { handlers[name] = fn; } };
      globalThis.caches = { open: async () => cache, keys: async () => [], delete: async () => {},
        match: async (k) => store.has(k) ? { body: store.get(k) } : undefined };
      globalThis.Response = { error: () => ({ body: 'error' }) };
      globalThis.fetch = async () => { if (!online) throw new Error('offline');
        return { ok: true, body: 'new page', clone() { return this; } }; };
      require(process.argv[1]);
      const get = async (url) => { let answer = null; const waits = [];
        handlers.fetch({ request: { method: 'GET', url }, respondWith: (r) => { answer = r; },
          waitUntil: (p) => waits.push(p) });
        const r = await answer; await Promise.all(waits); return r && r.body; };
      (async () => {
        const out = [await get('https://app.test/'), await get('https://app.test/api/food')];
        online = false;
        out.push(await get('https://app.test/'), await get('https://app.test/nope'));
        await new Promise((done) => handlers.activate({ waitUntil: (p) => p.then(done) }));
        console.log(JSON.stringify([...out, claimed]));
      })();
    '''
    worker = os.path.join(ROOT, 'frontend', 'service-worker.js')
    result = subprocess.run(['node', '-e', script, worker], capture_output=True, text=True, check=True)
    assert json.loads(result.stdout) == ['new page', None, 'new page', 'error', True]
