from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.repositories.client_repo import ClientRepository
from app.services.client_service import ClientService
from app.schemas.client import (
    ClientCreate,
    ClientUpdate,
    ClientResponse,
    ClientListResponse,
)
from app.schemas.auth import MessageResponse

router = APIRouter(prefix="/api/clients", tags=["clients"])


@router.post("/", response_model=ClientResponse, status_code=201)
async def create_client(
    data: ClientCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new client with domains and endpoints."""
    service = ClientService(ClientRepository(session))
    return await service.create_client(data)


@router.get("/", response_model=list[ClientListResponse])
async def list_clients(
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all clients with domain/endpoint counts."""
    service = ClientService(ClientRepository(session))
    clients = await service.list_clients()
    return [
        ClientListResponse(
            id=c.id,
            name=c.name,
            contact_email=c.contact_email,
            domain_count=len(c.domains),
            endpoint_count=len(c.endpoints),
            created_at=c.created_at,
        )
        for c in clients
    ]


@router.get("/{client_id}", response_model=ClientResponse)
async def get_client(
    client_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get client detail with domains and endpoints."""
    service = ClientService(ClientRepository(session))
    return await service.get_client(client_id)


@router.put("/{client_id}", response_model=ClientResponse)
async def update_client(
    client_id: int,
    data: ClientUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update an existing client."""
    service = ClientService(ClientRepository(session))
    return await service.update_client(client_id, data)


@router.delete("/{client_id}", response_model=MessageResponse)
async def delete_client(
    client_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a client and all associated data."""
    service = ClientService(ClientRepository(session))
    await service.delete_client(client_id)
    return MessageResponse(message="Client deleted")
