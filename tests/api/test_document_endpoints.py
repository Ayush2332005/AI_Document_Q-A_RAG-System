"""tests/api/test_document_endpoints.py — Tests for /documents routes."""
import io
import pytest


async def _get_token(client, payload):
    resp = await client.post("/api/v1/auth/register", json=payload)
    return resp.json()["access_token"]


@pytest.mark.asyncio
async def test_upload_txt_document(client, sample_user_payload, monkeypatch):
    """Upload a plain-text document and verify the response."""
    # Monkeypatch the heavy processing so the test doesn't need real ML
    from app.api.v1.documents import router as doc_module
    from app.services import document as doc_service
    from app.models.document import Document
    import uuid

    async def mock_process(file_bytes, original_filename, owner_id, db):
        return await doc_service.DocumentRepository(db).create({
            "filename": original_filename,
            "original_filename": original_filename,
            "file_type": "txt",
            "file_size": len(file_bytes),
            "file_path": "/tmp/test.txt",
            "status": "ready",
            "owner_id": owner_id,
        })

    monkeypatch.setattr("app.api.v1.documents.router.process_and_index_document", mock_process)

    token = await _get_token(client, sample_user_payload)
    headers = {"Authorization": f"Bearer {token}"}
    file_content = b"This is a test document about machine learning."
    resp = await client.post(
        "/api/v1/documents/upload",
        files={"file": ("test.txt", io.BytesIO(file_content), "text/plain")},
        headers=headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["original_filename"] == "test.txt"
    assert data["file_type"] == "txt"


@pytest.mark.asyncio
async def test_list_documents_empty(client, sample_user_payload):
    token = await _get_token(client, {**sample_user_payload, "email": "list@example.com", "username": "listuser"})
    resp = await client.get("/api/v1/documents", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["total"] == 0


@pytest.mark.asyncio
async def test_get_document_not_found(client, sample_user_payload):
    token = await _get_token(client, {**sample_user_payload, "email": "nf@example.com", "username": "nfuser"})
    import uuid
    resp = await client.get(
        f"/api/v1/documents/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 404
