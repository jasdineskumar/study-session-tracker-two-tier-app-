import json
import pytest
from unittest.mock import MagicMock, patch


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _mock_mysql(cursor_mock, app_module):
    """Patch mysql.connection.cursor() on the imported app module."""
    conn = MagicMock()
    conn.cursor.return_value = cursor_mock
    return patch.object(app_module.mysql, 'connection', conn)


# ---------------------------------------------------------------------------
# /health
# ---------------------------------------------------------------------------

class TestHealth:
    def test_returns_200_when_db_ok(self, client):
        import app as application
        cur = MagicMock()
        cur.fetchone.return_value = (1,)
        with _mock_mysql(cur, application):
            resp = client.get('/health')
        assert resp.status_code == 200
        assert resp.get_json()['status'] == 'ok'

    def test_returns_503_when_db_down(self, client):
        import app as application
        cur = MagicMock()
        cur.execute.side_effect = Exception('connection refused')
        with _mock_mysql(cur, application):
            resp = client.get('/health')
        assert resp.status_code == 503
        assert resp.get_json()['status'] == 'error'


# ---------------------------------------------------------------------------
# GET /
# ---------------------------------------------------------------------------

class TestIndex:
    def test_empty_session_list(self, client):
        import app as application
        cur = MagicMock()
        cur.fetchall.return_value = []
        with _mock_mysql(cur, application):
            resp = client.get('/')
        assert resp.status_code == 200
        assert b'Log a Study Session' in resp.data

    def test_sessions_rendered_in_table(self, client):
        import app as application
        cur = MagicMock()
        cur.fetchall.return_value = [
            (1, 'Math', 'Calculus', 60, 'integrals', '2026-03-08')
        ]
        with _mock_mysql(cur, application):
            resp = client.get('/')
        assert b'Calculus' in resp.data
        assert b'Math' in resp.data


# ---------------------------------------------------------------------------
# POST /sessions
# ---------------------------------------------------------------------------

class TestCreateSession:
    VALID = {
        'subject': 'Math',
        'topic': 'Calculus',
        'duration_mins': '60',
        'session_date': '2026-03-08',
        'notes': '',
    }

    def test_valid_submission_redirects(self, client):
        import app as application
        cur = MagicMock()
        with _mock_mysql(cur, application):
            resp = client.post('/sessions', data=self.VALID)
        assert resp.status_code == 302

    def test_missing_subject_redirects_with_flash(self, client):
        import app as application
        data = {**self.VALID, 'subject': ''}
        cur = MagicMock()
        with _mock_mysql(cur, application):
            resp = client.post('/sessions', data=data, follow_redirects=True)
        assert resp.status_code == 200
        assert b'Subject is required' in resp.data

    def test_missing_topic_redirects_with_flash(self, client):
        import app as application
        data = {**self.VALID, 'topic': ''}
        cur = MagicMock()
        with _mock_mysql(cur, application):
            resp = client.post('/sessions', data=data, follow_redirects=True)
        assert b'Topic is required' in resp.data

    def test_negative_duration_rejected(self, client):
        import app as application
        data = {**self.VALID, 'duration_mins': '-1'}
        cur = MagicMock()
        with _mock_mysql(cur, application):
            resp = client.post('/sessions', data=data, follow_redirects=True)
        assert b'Duration must be' in resp.data

    def test_duration_zero_rejected(self, client):
        import app as application
        data = {**self.VALID, 'duration_mins': '0'}
        cur = MagicMock()
        with _mock_mysql(cur, application):
            resp = client.post('/sessions', data=data, follow_redirects=True)
        assert b'Duration must be' in resp.data

    def test_duration_over_max_rejected(self, client):
        import app as application
        data = {**self.VALID, 'duration_mins': '481'}
        cur = MagicMock()
        with _mock_mysql(cur, application):
            resp = client.post('/sessions', data=data, follow_redirects=True)
        assert b'Duration must be' in resp.data

    def test_invalid_date_rejected(self, client):
        import app as application
        data = {**self.VALID, 'session_date': 'not-a-date'}
        cur = MagicMock()
        with _mock_mysql(cur, application):
            resp = client.post('/sessions', data=data, follow_redirects=True)
        assert b'Date is required' in resp.data

    def test_notes_over_limit_rejected(self, client):
        import app as application
        data = {**self.VALID, 'notes': 'x' * 1001}
        cur = MagicMock()
        with _mock_mysql(cur, application):
            resp = client.post('/sessions', data=data, follow_redirects=True)
        assert b'Notes must be' in resp.data


# ---------------------------------------------------------------------------
# DELETE /sessions/<id>
# ---------------------------------------------------------------------------

class TestDeleteSession:
    def test_delete_existing_session(self, client):
        import app as application
        cur = MagicMock()
        cur.rowcount = 1
        with _mock_mysql(cur, application):
            resp = client.delete('/sessions/1')
        assert resp.status_code == 200
        assert resp.get_json()['deleted'] is True
        assert resp.get_json()['id'] == 1

    def test_delete_nonexistent_returns_404(self, client):
        import app as application
        cur = MagicMock()
        cur.rowcount = 0
        with _mock_mysql(cur, application):
            resp = client.delete('/sessions/9999')
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# GET /stats
# ---------------------------------------------------------------------------

class TestStats:
    def test_returns_json_with_expected_keys(self, client):
        import app as application
        cur = MagicMock()
        cur.fetchone.return_value = (5, 300)
        cur.fetchall.return_value = [('Math', 3), ('Physics', 2)]
        with _mock_mysql(cur, application):
            resp = client.get('/stats')
        assert resp.status_code == 200
        data = resp.get_json()
        assert 'total_sessions' in data
        assert 'total_hours' in data
        assert 'top_subjects' in data
