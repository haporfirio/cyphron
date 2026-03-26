"""Encrypt client credentials at rest (HARD-07).

Adds api_key_hash, api_key_encrypted, cloudflare_token_encrypted columns.
Migrates existing plaintext values. Drops old api_key and cloudflare_token columns.

Revision ID: 006
Revises: 005
Create Date: 2026-03-26
"""
import hashlib
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Step 1: Add new encrypted columns
    op.add_column("clients", sa.Column("api_key_hash", sa.String(64), nullable=True))
    op.add_column("clients", sa.Column("api_key_encrypted", sa.Text(), nullable=True))
    op.add_column("clients", sa.Column("cloudflare_token_encrypted", sa.Text(), nullable=True))

    # Step 2: Migrate existing plaintext data
    conn = op.get_bind()
    clients = conn.execute(
        sa.text(
            "SELECT id, api_key, cloudflare_token FROM clients "
            "WHERE api_key IS NOT NULL OR cloudflare_token IS NOT NULL"
        )
    ).fetchall()

    for client in clients:
        client_id, api_key, cf_token = client

        if api_key:
            key_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()
            try:
                from cryptography.fernet import Fernet
                import os
                enc_key = os.environ.get("ENCRYPTION_KEY", "")
                if enc_key:
                    f = Fernet(enc_key.encode())
                    encrypted = f.encrypt(api_key.encode("utf-8")).decode("utf-8")
                else:
                    # Dev mode: store hash but skip encryption
                    encrypted = None
            except Exception:
                encrypted = None

            conn.execute(
                sa.text(
                    "UPDATE clients SET api_key_hash = :hash, "
                    "api_key_encrypted = :enc WHERE id = :id"
                ),
                {"hash": key_hash, "enc": encrypted, "id": client_id},
            )

        if cf_token:
            try:
                from cryptography.fernet import Fernet
                import os
                enc_key = os.environ.get("ENCRYPTION_KEY", "")
                if enc_key:
                    f = Fernet(enc_key.encode())
                    encrypted_cf = f.encrypt(cf_token.encode("utf-8")).decode("utf-8")
                else:
                    encrypted_cf = None
            except Exception:
                encrypted_cf = None

            conn.execute(
                sa.text(
                    "UPDATE clients SET cloudflare_token_encrypted = :enc "
                    "WHERE id = :id"
                ),
                {"enc": encrypted_cf, "id": client_id},
            )

    # Step 3: Create index on api_key_hash
    op.create_index("ix_clients_api_key_hash", "clients", ["api_key_hash"], unique=True)

    # Step 4: Drop old columns
    op.drop_index("ix_clients_api_key", table_name="clients")
    op.drop_column("clients", "api_key")
    op.drop_column("clients", "cloudflare_token")


def downgrade() -> None:
    op.add_column("clients", sa.Column("api_key", sa.String(64), nullable=True))
    op.add_column("clients", sa.Column("cloudflare_token", sa.String(255), nullable=True))
    op.create_index("ix_clients_api_key", "clients", ["api_key"], unique=True)
    op.drop_index("ix_clients_api_key_hash", table_name="clients")
    op.drop_column("clients", "api_key_hash")
    op.drop_column("clients", "api_key_encrypted")
    op.drop_column("clients", "cloudflare_token_encrypted")
