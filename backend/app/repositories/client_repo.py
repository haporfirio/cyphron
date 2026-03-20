from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.client import Client, Domain, Endpoint
from app.schemas.client import ClientCreate, ClientUpdate


class ClientRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: ClientCreate) -> Client:
        client = Client(
            name=data.name,
            contact_email=data.contact_email,
        )
        self.session.add(client)
        await self.session.flush()

        for d in data.domains:
            domain = Domain(client_id=client.id, domain=d.domain)
            self.session.add(domain)

        for e in data.endpoints:
            endpoint = Endpoint(client_id=client.id, url=str(e.url))
            self.session.add(endpoint)

        await self.session.commit()

        # Reload with relationships
        result = await self.session.execute(
            select(Client)
            .options(selectinload(Client.domains), selectinload(Client.endpoints))
            .where(Client.id == client.id)
        )
        return result.scalar_one()

    async def find_all(self) -> list[Client]:
        result = await self.session.execute(
            select(Client)
            .options(selectinload(Client.domains), selectinload(Client.endpoints))
            .order_by(Client.name)
        )
        return list(result.scalars().all())

    async def find_by_id(self, client_id: int) -> Client | None:
        result = await self.session.execute(
            select(Client)
            .options(
                selectinload(Client.domains),
                selectinload(Client.endpoints),
                selectinload(Client.alerts),
            )
            .where(Client.id == client_id)
        )
        return result.scalar_one_or_none()

    async def find_by_name(self, name: str) -> Client | None:
        result = await self.session.execute(
            select(Client).where(Client.name == name)
        )
        return result.scalar_one_or_none()

    async def update(self, client_id: int, data: ClientUpdate) -> Client:
        result = await self.session.execute(
            select(Client)
            .options(selectinload(Client.domains), selectinload(Client.endpoints))
            .where(Client.id == client_id)
        )
        client = result.scalar_one()

        if data.name is not None:
            client.name = data.name
        if data.contact_email is not None:
            client.contact_email = data.contact_email

        # Replace domains if provided
        if data.domains is not None:
            # Delete old domains
            await self.session.execute(
                delete(Domain).where(Domain.client_id == client_id)
            )
            for d in data.domains:
                domain = Domain(client_id=client_id, domain=d.domain)
                self.session.add(domain)

        # Replace endpoints if provided
        if data.endpoints is not None:
            await self.session.execute(
                delete(Endpoint).where(Endpoint.client_id == client_id)
            )
            for e in data.endpoints:
                endpoint = Endpoint(client_id=client_id, url=str(e.url))
                self.session.add(endpoint)

        await self.session.commit()

        # Reload with fresh relationships
        result = await self.session.execute(
            select(Client)
            .options(selectinload(Client.domains), selectinload(Client.endpoints))
            .where(Client.id == client_id)
        )
        return result.scalar_one()

    async def delete(self, client_id: int) -> bool:
        result = await self.session.execute(
            select(Client).where(Client.id == client_id)
        )
        client = result.scalar_one_or_none()
        if client is None:
            return False
        await self.session.delete(client)
        await self.session.commit()
        return True
