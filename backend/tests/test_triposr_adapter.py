import os
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.mark.asyncio
async def test_triposr_adapter_returns_glb_path():
    """Adapter posts image to sidecar and returns a .glb temp file path."""
    from backend.adapters.triposr import TripoSRAdapter

    fake_glb = b"glTF" + b"\x00" * 100

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.content = fake_glb
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client

        adapter = TripoSRAdapter()
        path = await adapter.image_to_mesh(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)

    assert path.endswith(".glb")
    assert os.path.exists(path)
    os.unlink(path)


@pytest.mark.asyncio
async def test_triposr_adapter_raises_on_server_error():
    """Adapter raises RuntimeError when sidecar returns 500."""
    from backend.adapters.triposr import TripoSRAdapter
    import httpx

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock(
            side_effect=httpx.HTTPStatusError("500", request=MagicMock(), response=MagicMock())
        )
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client

        adapter = TripoSRAdapter()
        with pytest.raises(httpx.HTTPStatusError):
            await adapter.image_to_mesh(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)
