from fastapi import HTTPException

from app.models.client import Client
from app.repositories.client_repo import ClientRepository
from app.schemas.client import ClientCreate, ClientUpdate


class ClientService:
    def __init__(self, repo: ClientRepository):
        self.repo = repo

    async def create_client(self, data: ClientCreate) -> Client:
        """Create a new client. Raises 409 if name already exists."""
        existing = await self.repo.find_by_name(data.name)
        if existing:
            raise HTTPException(status_code=409, detail="Client with this name already exists")
        client = await self.repo.create(data)
        # Phase 8: Set wizard fields from ClientCreate data
        if data.email_alerts_enabled:
            client.email_alerts_enabled = True
        if data.email_report_enabled:
            client.email_report_enabled = True
        if data.cloudflare_token:
            from app.services.encryption_service import encrypt_value
            client.cloudflare_token_encrypted = encrypt_value(data.cloudflare_token)
        if data.email_alerts_enabled or data.email_report_enabled or data.cloudflare_token:
            await self.repo.session.commit()
            await self.repo.session.refresh(client)
        return client

    async def list_clients(self) -> list[Client]:
        return await self.repo.find_all()

    async def get_client(self, client_id: int) -> Client:
        """Get client by ID. Raises 404 if not found."""
        client = await self.repo.find_by_id(client_id)
        if client is None:
            raise HTTPException(status_code=404, detail="Client not found")
        return client

    async def update_client(self, client_id: int, data: ClientUpdate) -> Client:
        """Update client. Raises 404 if not found, 409 if name conflicts."""
        client = await self.repo.find_by_id(client_id)
        if client is None:
            raise HTTPException(status_code=404, detail="Client not found")

        # Check name uniqueness if name is being changed
        if data.name is not None and data.name != client.name:
            existing = await self.repo.find_by_name(data.name)
            if existing:
                raise HTTPException(status_code=409, detail="Client with this name already exists")

        return await self.repo.update(client_id, data)

    async def delete_client(self, client_id: int) -> None:
        """Delete client. Raises 404 if not found."""
        client = await self.repo.find_by_id(client_id)
        if client is None:
            raise HTTPException(status_code=404, detail="Client not found")
        await self.repo.delete(client_id)
