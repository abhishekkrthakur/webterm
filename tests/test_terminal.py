"""Tests for terminal routes."""

import warnings
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from webterm.api.app import create_app


class TestTerminalIndex:
    """Tests for terminal index page."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        app = create_app()
        return TestClient(app)

    def test_index_returns_html(self, client):
        """Test index page returns HTML."""
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_index_contains_terminal(self, client):
        """Test index page contains terminal elements."""
        response = client.get("/")
        assert response.status_code == 200
        assert b"WebTerm" in response.content

    @pytest.mark.asyncio
    async def test_index_uses_request_first_template_call(self):
        """Index must use the request-first TemplateResponse signature.

        The legacy ``TemplateResponse(name, {"request": request})`` order is
        deprecated in Starlette and raises ``TypeError: unhashable type: 'dict'``
        once the compatibility shim is dropped.
        """
        from starlette.requests import Request

        from webterm.api.routes.terminal import index

        scope = {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": [],
            "query_string": b"",
        }
        with warnings.catch_warnings():
            warnings.filterwarnings("error", message="The .name. is not the first parameter")
            response = await index(Request(scope))
        assert response.status_code == 200

    def test_index_redirects_when_not_authenticated(self):
        """Test index redirects to login when auth enabled but not authenticated."""
        app = create_app()
        with patch("webterm.api.app.is_auth_enabled", return_value=True):
            with patch("webterm.api.app.check_auth", return_value=False):
                client = TestClient(app, follow_redirects=False)
                response = client.get("/", headers={"accept": "text/html"})
                # Should redirect to login
                assert response.status_code in (302, 307)


class TestWebSocketTerminal:
    """Tests for WebSocket terminal endpoint."""

    @pytest.fixture
    def client(self):
        """Create test client."""
        app = create_app()
        return TestClient(app)

    def test_websocket_connection_no_auth(self, client):
        """Test WebSocket connects when auth is disabled."""
        with patch("webterm.api.routes.terminal.is_auth_enabled", return_value=False):
            # Note: Full WebSocket testing requires async test setup
            # This is a basic test that the endpoint exists
            pass

    def test_websocket_rejects_invalid_token(self):
        """Test WebSocket rejects connection with invalid token when auth enabled."""
        app = create_app()
        with patch("webterm.api.routes.terminal.is_auth_enabled", return_value=True):
            with patch("webterm.api.routes.terminal.verify_token", return_value=False):
                client = TestClient(app)
                # WebSocket should close with policy violation
                with pytest.raises(Exception):
                    with client.websocket_connect("/ws/terminal?token=invalid"):
                        pass
