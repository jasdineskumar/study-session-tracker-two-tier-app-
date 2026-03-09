import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def app():
    with patch('flask_mysqldb.MySQL.__init__', return_value=None):
        with patch('flask_mysqldb.MySQL.connection', create=True):
            import app as application
            application.app.config['TESTING'] = True
            application.app.config['SECRET_KEY'] = 'test-secret'
            application._db_initialized = True  # skip before_request DB init
            yield application.app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def mock_cursor():
    cursor = MagicMock()
    cursor.__enter__ = MagicMock(return_value=cursor)
    cursor.__exit__ = MagicMock(return_value=False)
    cursor.rowcount = 1
    return cursor
