import uuid
from datetime import datetime

from pydantic import BaseModel

from projvault.models.client import ClientType, OrgType, ProjectRole


class ClientCreate(BaseModel):
    name: str
    client_type: ClientType = ClientType.other
    contact_name: str | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    website: str | None = None
    notes: str | None = None
    directory_path: str | None = None


class ClientUpdate(BaseModel):
    name: str | None = None
    client_type: ClientType | None = None
    contact_name: str | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    website: str | None = None
    notes: str | None = None


class ClientResponse(BaseModel):
    id: uuid.UUID
    name: str
    client_type: ClientType
    contact_name: str | None
    email: str | None
    phone: str | None
    address: str | None
    website: str | None
    notes: str | None
    directory_path: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ClientListResponse(BaseModel):
    items: list[ClientResponse]
    total: int
    limit: int
    offset: int


class OrganizationCreate(BaseModel):
    name: str
    org_type: OrgType = OrgType.other
    contact_name: str | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    notes: str | None = None
    directory_path: str | None = None


class OrganizationUpdate(BaseModel):
    name: str | None = None
    org_type: OrgType | None = None
    contact_name: str | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    notes: str | None = None


class OrganizationResponse(BaseModel):
    id: uuid.UUID
    name: str
    org_type: OrgType
    contact_name: str | None
    email: str | None
    phone: str | None
    address: str | None
    notes: str | None
    directory_path: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrganizationListResponse(BaseModel):
    items: list[OrganizationResponse]
    total: int
    limit: int
    offset: int


class ProjectClientCreate(BaseModel):
    client_id: uuid.UUID
    organization_id: uuid.UUID | None = None
    role: ProjectRole = ProjectRole.prime_consultant
