import json
import os
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(__file__))

import app as flask_module  # noqa: E402


class TestFlaskApp:

    def test_health_endpoint_healthy(self):
        """Health endpoint returns 200 when DB connection succeeds"""
        mock_conn = MagicMock()
        with patch.object(flask_module, "get_connection", return_value=mock_conn):
            with flask_module.app.test_client() as client:
                response = client.get("/health")
                assert response.status_code == 200
                assert response.content_type == "application/json"
                data = json.loads(response.data)
                assert data["status"] == "healthy"
                assert data["database"] == "connected"
                mock_conn.close.assert_called_once()

    def test_health_endpoint_unhealthy(self):
        """Health endpoint returns 500 when DB connection fails"""
        with patch.object(
            flask_module,
            "get_connection",
            side_effect=Exception("DB connection refused"),
        ):
            with flask_module.app.test_client() as client:
                response = client.get("/health")
                assert response.status_code == 500
                data = json.loads(response.data)
                assert data["status"] == "unhealthy"
                assert "DB connection refused" in data["error"]

    def test_home_route_first_visit(self):
        """Home route initializes visit count to 1 on first visit"""
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_cur.fetchone.return_value = None
        mock_conn.cursor.return_value = mock_cur

        with patch.object(flask_module, "get_connection", return_value=mock_conn):
            with flask_module.app.test_client() as client:
                response = client.get("/")
                assert response.status_code == 200
                assert b"Page visited 1 times!" in response.data
                mock_conn.commit.assert_called_once()

    def test_home_route_subsequent_visit(self):
        """Home route increments existing visit count"""
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_cur.fetchone.return_value = (4,)
        mock_conn.cursor.return_value = mock_cur

        with patch.object(flask_module, "get_connection", return_value=mock_conn):
            with flask_module.app.test_client() as client:
                response = client.get("/")
                assert response.status_code == 200
                assert b"Page visited 5 times!" in response.data
                mock_conn.commit.assert_called_once()


class TestContainerSetup:

    def test_requirements_file_exists(self):
        """requirements.txt exists"""
        assert os.path.exists("requirements.txt")

    def test_dockerfile_exists(self):
        """Dockerfile exists"""
        assert os.path.exists("Dockerfile")

    def test_requirements_has_core_packages(self):
        """requirements.txt includes flask, psycopg2, and gunicorn"""
        with open("requirements.txt") as f:
            content = f.read().lower()
        assert "flask" in content
        assert "psycopg2" in content
        assert "gunicorn" in content

    def test_dockerfile_uses_gunicorn(self):
        """Dockerfile runs app via Gunicorn WSGI server"""
        with open("Dockerfile") as f:
            content = f.read().lower()
        assert "gunicorn" in content
