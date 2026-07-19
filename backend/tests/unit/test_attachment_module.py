"""Attachment module unit tests."""

from collections.abc import AsyncIterator, Iterator
from io import BytesIO
from pathlib import Path
from shutil import rmtree
from typing import Annotated, Any, cast
from uuid import uuid4

import pytest
import pytest_asyncio
from fastapi import Depends, UploadFile
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker
from starlette.datastructures import Headers

from app.attachments.dependencies import get_attachment_service
from app.attachments.repository import AttachmentRepository
from app.attachments.service import (
    AttachmentNotFoundError,
    AttachmentService,
    AttachmentValidationError,
    DuplicateAttachmentError,
)
from app.db.database import dispose_database
from app.db.session import get_session
from app.domain.models import (
    Customer,
    SupportTicket,
    TicketCategory,
    TicketPriority,
    TicketStatus,
)
from app.main import create_app
from tests.unit.support import create_initialized_sqlite_engine, make_sqlite_settings


@pytest_asyncio.fixture()
async def attachment_engine() -> AsyncIterator[AsyncEngine]:
    """Create an isolated database for attachment tests."""
    engine = await create_initialized_sqlite_engine()

    try:
        yield engine
    finally:
        await dispose_database(engine)


@pytest_asyncio.fixture()
async def attachment_session(attachment_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Create an isolated session for attachment tests."""
    session_factory = async_sessionmaker(attachment_engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session


@pytest.fixture()
def storage_root() -> Iterator[Path]:
    """Create a writable local storage root inside the backend workspace."""
    path = Path.cwd() / "pytest-cache-files-attachments" / uuid4().hex
    path.mkdir(parents=True, exist_ok=True)
    try:
        yield path
    finally:
        rmtree(path, ignore_errors=True)


@pytest_asyncio.fixture()
async def client(
    attachment_engine: AsyncEngine,
    storage_root: Path,
) -> AsyncIterator[TestClient]:
    """Create a test client with isolated database and storage dependencies."""
    session_factory = async_sessionmaker(attachment_engine, expire_on_commit=False)

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    def override_get_attachment_service(
        session: Annotated[AsyncSession, Depends(get_session)],
    ) -> AttachmentService:
        return AttachmentService(session, storage_root=storage_root)

    app = create_app(make_sqlite_settings())
    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[get_attachment_service] = override_get_attachment_service

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


async def seed_ticket(session: AsyncSession) -> SupportTicket:
    """Create a ticket owner for attachment relationship tests."""
    customer = Customer(
        customer_number="CUS-2026-000001",
        first_name="Attach",
        last_name="Customer",
        email="attach@example.com",
    )
    session.add(customer)
    await session.flush()
    ticket = SupportTicket(
        ticket_number="TCK-ATTACH-001",
        title="Attachment ticket",
        description="Ticket for attachment tests.",
        priority=TicketPriority.MEDIUM,
        status=TicketStatus.OPEN,
        category=TicketCategory.GENERAL,
        customer_id=customer.id,
    )
    session.add(ticket)
    await session.commit()
    await session.refresh(ticket)
    return ticket


def upload_text_file(
    client: TestClient,
    *,
    name: str = "note.txt",
    content: bytes = b"hello",
    mime_type: str = "text/plain",
    data: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Upload a text attachment through the API."""
    response = client.post(
        "/api/v1/attachments/upload",
        data=data or {"uploaded_by": "tester"},
        files={"file": (name, content, mime_type)},
    )
    assert response.status_code == 201
    return cast(dict[str, Any], response.json())


@pytest.mark.asyncio()
async def test_repository_create_and_get_attachment(
    attachment_session: AsyncSession,
) -> None:
    """Repository should persist and retrieve attachment metadata."""
    repository = AttachmentRepository(attachment_session)

    attachment = await repository.create_attachment(
        file_name="generated.txt",
        original_name="note.txt",
        mime_type="text/plain",
        file_size=5,
        storage_path="storage/attachments/generated.txt",
        uploaded_by="tester",
        ticket_id=None,
        conversation_id=None,
        knowledge_article_id=None,
    )
    await attachment_session.commit()

    found = await repository.get_attachment(attachment.id)

    assert found is not None
    assert found.original_name == "note.txt"
    assert found.mime_type == "text/plain"


@pytest.mark.asyncio()
async def test_service_uploads_file_and_prevents_duplicates(
    attachment_session: AsyncSession,
    storage_root: Path,
) -> None:
    """Service should store files locally and reject duplicate uploads."""
    service = AttachmentService(attachment_session, storage_root=storage_root)

    upload = UploadFile(
        file=BytesIO(b"hello"),
        filename="note.txt",
        headers=Headers({"content-type": "text/plain"}),
    )
    attachment = await service.upload_file(file=upload, uploaded_by="tester")

    duplicate = UploadFile(
        file=BytesIO(b"hello"),
        filename="note.txt",
        headers=Headers({"content-type": "text/plain"}),
    )

    assert Path(attachment.storage_path).is_file()
    with pytest.raises(DuplicateAttachmentError):
        await service.upload_file(file=duplicate, uploaded_by="tester")


@pytest.mark.asyncio()
async def test_service_validates_parent_references(
    attachment_session: AsyncSession,
    storage_root: Path,
) -> None:
    """Service should reject attachments for missing parent records."""
    service = AttachmentService(attachment_session, storage_root=storage_root)
    upload = UploadFile(
        file=BytesIO(b"hello"),
        filename="note.txt",
        headers=Headers({"content-type": "text/plain"}),
    )

    with pytest.raises(AttachmentValidationError):
        await service.upload_file(file=upload, ticket_id=uuid4())


@pytest.mark.asyncio()
async def test_service_deletes_file_and_metadata(
    attachment_session: AsyncSession,
    storage_root: Path,
) -> None:
    """Service should delete both metadata and local storage objects."""
    service = AttachmentService(attachment_session, storage_root=storage_root)
    upload = UploadFile(
        file=BytesIO(b"delete me"),
        filename="delete.txt",
        headers=Headers({"content-type": "text/plain"}),
    )
    attachment = await service.upload_file(file=upload)
    storage_path = Path(attachment.storage_path)

    await service.delete_file(attachment.id)

    assert not storage_path.exists()
    with pytest.raises(AttachmentNotFoundError):
        await service.get_metadata(attachment.id)


def test_upload_metadata_download_and_delete(client: TestClient) -> None:
    """Attachment API should upload, return metadata, download, and delete."""
    attachment = upload_text_file(client)
    attachment_id = attachment["id"]

    metadata_response = client.get(f"/api/v1/attachments/{attachment_id}")
    download_response = client.get(f"/api/v1/attachments/download/{attachment_id}")
    delete_response = client.delete(f"/api/v1/attachments/{attachment_id}")
    missing_response = client.get(f"/api/v1/attachments/{attachment_id}")

    assert metadata_response.status_code == 200
    assert metadata_response.json()["original_name"] == "note.txt"
    assert download_response.status_code == 200
    assert download_response.content == b"hello"
    assert delete_response.status_code == 204
    assert missing_response.status_code == 404


def test_upload_rejects_disallowed_mime_type(client: TestClient) -> None:
    """Attachment API should reject unsafe file types."""
    response = client.post(
        "/api/v1/attachments/upload",
        files={"file": ("script.exe", b"binary", "application/x-msdownload")},
    )

    assert response.status_code == 400


def test_upload_rejects_duplicate_file(client: TestClient) -> None:
    """Attachment API should reject duplicate uploads in the same owner scope."""
    upload_text_file(client)

    response = client.post(
        "/api/v1/attachments/upload",
        data={"uploaded_by": "tester"},
        files={"file": ("note.txt", b"hello", "text/plain")},
    )

    assert response.status_code == 409


@pytest.mark.asyncio()
async def test_upload_can_reference_ticket_owner(
    attachment_session: AsyncSession,
    storage_root: Path,
) -> None:
    """Attachment uploads should persist optional ticket relationships."""
    ticket = await seed_ticket(attachment_session)
    service = AttachmentService(attachment_session, storage_root=storage_root)
    upload = UploadFile(
        file=BytesIO(b"ticket evidence"),
        filename="evidence.txt",
        headers=Headers({"content-type": "text/plain"}),
    )

    attachment = await service.upload_file(file=upload, ticket_id=ticket.id)

    assert attachment.ticket_id == ticket.id
