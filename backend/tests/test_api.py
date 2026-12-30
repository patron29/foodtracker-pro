"""
Basic test suite for FoodTracker backend
Run with: pytest tests/
"""

import json
import os
import re
import sqlite3
import sys
from datetime import timedelta

# Import backend/app.py, not the Vercel entry app.py at the repository root.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import app as backend
from app import app, init_db

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Test client on an empty throwaway database"""
    monkeypatch.setattr(backend, 'DB_NAME', str(tmp_path / 'test.db'))
    app.config['TESTING'] = True
    init_db()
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
    conn = backend.get_db()
    rows = conn.execute(sql, params).fetchall()
    conn.commit()
    conn.close()
    return rows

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
    ('\u0430lice', 'testpass123'),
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
    kept = len(run_sql('SELECT * FROM auth_attempts'))
    blocked = client.post('/api/login', json=right)
    assert blocked.status_code == 429
    # A refused try is not kept, so it cannot make the wait longer.
    assert len(run_sql('SELECT * FROM auth_attempts')) == kept
    assert blocked.headers['Retry-After'] == '900'
    assert client.post('/api/login', json={'username': 'bob', 'password': 'testpass123'}).status_code == 200
    run_sql('UPDATE auth_attempts SET created_at = ?',
            (backend.utc_text(backend.utc_now() - timedelta(minutes=16)),))
    assert client.post('/api/login', json=right).status_code == 200


def test_one_address_cannot_try_many_accounts(client):
    codes = [client.post('/api/login', json={'username': f'user{n}', 'password': 'x'}).status_code
             for n in range(51)]
    assert codes == [401] * 50 + [429]


def test_many_addresses_cannot_guess_one_account(client, monkeypatch):
    sign_up(client, 'alice')
    tries = iter(range(1000))
    monkeypatch.setattr(backend, 'client_ip', lambda: f'203.0.113.{next(tries) // 5}')
    codes = [client.post('/api/login', json={'username': 'alice', 'password': 'x'}).status_code
             for _ in range(101)]
    assert codes == [401] * 100 + [429]


def test_a_try_counts_before_the_password_is_checked(client, monkeypatch):
    sign_up(client, 'alice')
    seen = []
    monkeypatch.setattr(backend, 'verify_password', lambda *_: seen.append(
        run_sql("SELECT COUNT(DISTINCT attempt_id) AS n FROM auth_attempts")[0]['n']))
    before = run_sql('SELECT COUNT(DISTINCT attempt_id) AS n FROM auth_attempts')[0]['n']
    client.post('/api/login', json={'username': 'alice', 'password': 'x'})
    assert seen == [before + 1]


def test_a_name_that_differs_only_in_capitals_is_taken(client):
    sign_up(client, 'alice')
    assert client.post('/api/register', json={'username': 'Alice', 'password': 'testpass123'}).status_code == 400
    assert len(run_sql('SELECT id FROM users')) == 1


def test_a_space_after_the_username_still_logs_in(client):
    sign_up(client, 'alice')
    assert client.post('/api/login', json={'username': 'alice ', 'password': 'testpass123'}).status_code == 200


def test_logging_out_ends_that_sign_in_only(client):
    _, first = sign_up(client, 'alice')
    second = {'Authorization': client.post(
        '/api/login', json={'username': 'alice', 'password': 'testpass123'}).get_json()['token']}
    assert client.post('/api/logout', headers=first).status_code == 200
    assert client.get('/api/food', headers=first).status_code == 401
    assert client.get('/api/food', headers=second).status_code == 200


def test_odd_json_is_400(client):
    _, auth = sign_up(client, 'alice')
    headers = {**auth, 'Content-Type': 'application/json'}
    for body in ('[' * 200000, '{"meal_name": "a", "calories": 1' + '0' * 400 + '}',
                 '{"meal_name": "a", "calories": Infinity}'):
        assert client.post('/api/food', headers=headers, data=body).status_code == 400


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
    ('GET', '/api/friends/1/food'), ('GET', '/api/feed'), ('DELETE', '/api/account'),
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
    conn.close()


# --- Deleting an account ---------------------------------------------------

def test_deleting_an_account_erases_everything_about_it(client, pair):
    (alice, alice_auth), (bob, bob_auth) = pair
    client.post('/api/friends', headers=alice_auth, json={'friend_id': bob})
    client.post(f'/api/friends/requests/{alice}/accept', headers=bob_auth)
    response = client.delete('/api/account', headers=alice_auth, json={'password': 'testpass123'})
    assert response.status_code == 200
    assert client.get('/api/food', headers=alice_auth).status_code == 401
    assert client.post('/api/login', json={'username': 'alice', 'password': 'testpass123'}).status_code == 401
    assert [row['id'] for row in run_sql('SELECT id FROM users')] == [bob]
    assert [row['user_id'] for row in run_sql('SELECT user_id FROM food_entries')] == [bob]
    assert run_sql('SELECT * FROM friendships') == []
    # The other person's account is untouched.
    assert len(client.get('/api/food', headers=bob_auth).get_json()) == 1
    assert not can_read(client, bob_auth, alice)


def test_deleting_an_account_erases_its_old_friend_rows(client):
    alice, auth = sign_up(client, 'alice')
    run_sql('CREATE TABLE friends_before_consent (user_id INTEGER, friend_id INTEGER)')
    run_sql('INSERT INTO friends_before_consent VALUES (?, 98), (99, ?), (98, 99)', (alice, alice))
    assert client.delete('/api/account', headers=auth, json={'password': 'testpass123'}).status_code == 200
    assert [tuple(row) for row in run_sql('SELECT * FROM friends_before_consent')] == [(98, 99)]


@pytest.mark.parametrize('body,status', [({'password': 'wrong'}, 403), ({}, 400), ({'password': 5}, 400)])
def test_an_account_is_only_deleted_with_its_password(client, body, status):
    _, auth = sign_up(client, 'alice')
    assert client.delete('/api/account', headers=auth, json=body).status_code == status
    assert client.get('/api/food', headers=auth).status_code == 200


def test_guessing_the_password_to_delete_an_account_is_limited(client):
    _, auth = sign_up(client, 'alice')
    codes = [client.delete('/api/account', headers=auth, json={'password': 'x'}).status_code for _ in range(11)]
    assert codes == [403] * 10 + [429]


# --- Pages -----------------------------------------------------------------

def test_public_matches_frontend():
    """Vercel serves public/, Flask serves frontend/: they must not drift apart"""
    names = sorted(os.listdir(os.path.join(ROOT, 'frontend')))
    assert names == sorted(os.listdir(os.path.join(ROOT, 'public')))
    for name in names:
        with open(os.path.join(ROOT, 'frontend', name), 'rb') as a, open(os.path.join(ROOT, 'public', name), 'rb') as b:
            assert a.read() == b.read(), name


def test_privacy_policy_is_served_and_linked(client):
    page = client.get('/privacy.html')
    assert page.status_code == 200 and b'Privacy policy' in page.data
    assert client.get('/').data.count(b'href="privacy.html"') == 2


def test_security_headers_cover_every_page():
    with open(os.path.join(ROOT, 'vercel.json')) as f:
        rule, = json.load(f)['headers']
    headers = {h['key']: h['value'] for h in rule['headers']}
    assert rule['source'] == '/(.*)'
    assert headers['X-Frame-Options'] == 'DENY'
    assert headers['X-Content-Type-Options'] == 'nosniff'
    csp = headers['Content-Security-Policy']
    assert "frame-ancestors 'none'" in csp
    # Everything the page loads from another site must be on the list.
    with open(os.path.join(ROOT, 'public', 'index.html')) as f:
        page = f.read()
    allowed = {part.split()[0]: part.split()[1:] for part in csp.split(';')}
    scripts = set(re.findall(r'<script[^>]*src="(https://[^/"]+)', page))
    styles = set(re.findall(r'<link[^>]*href="(https://[^/"]+)[^>]*rel="stylesheet"', page)
                 + re.findall(r'<link[^>]*rel="stylesheet"[^>]*href="(https://[^/"]+)', page))
    assert scripts and scripts <= set(allowed['script-src'])
    assert styles and styles <= set(allowed['style-src'])
    assert 'https://fonts.gstatic.com' in allowed['font-src']
