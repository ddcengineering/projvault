import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from projvault.database import get_db
from projvault.models.client import Client, Organization, ProjectClient
from projvault.models.project import Project
from projvault.schemas.client import (
    ClientCreate, ClientListResponse, ClientResponse, ClientUpdate,
    OrganizationCreate, OrganizationListResponse, OrganizationResponse, OrganizationUpdate,
)
from projvault.schemas.project import ProjectListResponse, ProjectResponse

router = APIRouter(tags=["clients"])


# --- Clients ---

@router.get("/clients", response_model=ClientListResponse)
async def list_clients(
    db: AsyncSession = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    search: str | None = None,
    sort_by: str = "name",
    sort_dir: str = "asc",
):
    q = select(Client)
    count_q = select(func.count(Client.id))
    if search:
        filt = Client.name.ilike(f"%{search}%")
        q = q.where(filt)
        count_q = count_q.where(filt)
    sort_col = getattr(Client, sort_by, Client.name)
    q = q.order_by(sort_col.desc() if sort_dir == "desc" else sort_col.asc()).offset(offset).limit(limit)
    total = (await db.execute(count_q)).scalar_one()
    clients = (await db.execute(q)).scalars().all()
    return ClientListResponse(
        items=[ClientResponse.model_validate(c) for c in clients],
        total=total, limit=limit, offset=offset,
    )


@router.post("/clients", response_model=ClientResponse, status_code=201)
async def create_client(data: ClientCreate, db: AsyncSession = Depends(get_db)):
    client = Client(**data.model_dump())
    db.add(client)
    await db.commit()
    await db.refresh(client)
    return ClientResponse.model_validate(client)


@router.get("/clients/{client_id}", response_model=ClientResponse)
async def get_client(client_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(404, "Client not found")
    return ClientResponse.model_validate(client)


@router.put("/clients/{client_id}", response_model=ClientResponse)
async def update_client(client_id: uuid.UUID, data: ClientUpdate, db: AsyncSession = Depends(get_db)):
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(404, "Client not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(client, k, v)
    await db.commit()
    await db.refresh(client)
    return ClientResponse.model_validate(client)


@router.delete("/clients/{client_id}", status_code=204)
async def delete_client(client_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(404, "Client not found")
    await db.delete(client)
    await db.commit()


@router.get("/clients/{client_id}/projects", response_model=ProjectListResponse)
async def get_client_projects(
    client_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    limit: int = Query(50), offset: int = Query(0),
):
    q = select(Project).join(ProjectClient).where(ProjectClient.client_id == client_id)
    count_q = select(func.count(Project.id)).join(ProjectClient).where(ProjectClient.client_id == client_id)
    total = (await db.execute(count_q)).scalar_one()
    projects = (await db.execute(q.offset(offset).limit(limit))).scalars().unique().all()
    return ProjectListResponse(
        items=[ProjectResponse.model_validate(p) for p in projects],
        total=total, limit=limit, offset=offset,
    )


# --- Organizations ---

@router.get("/organizations", response_model=OrganizationListResponse)
async def list_organizations(
    db: AsyncSession = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    search: str | None = None,
    sort_by: str = "name",
    sort_dir: str = "asc",
):
    q = select(Organization)
    count_q = select(func.count(Organization.id))
    if search:
        filt = Organization.name.ilike(f"%{search}%")
        q = q.where(filt)
        count_q = count_q.where(filt)
    sort_col = getattr(Organization, sort_by, Organization.name)
    q = q.order_by(sort_col.desc() if sort_dir == "desc" else sort_col.asc()).offset(offset).limit(limit)
    total = (await db.execute(count_q)).scalar_one()
    orgs = (await db.execute(q)).scalars().all()
    return OrganizationListResponse(
        items=[OrganizationResponse.model_validate(o) for o in orgs],
        total=total, limit=limit, offset=offset,
    )


@router.post("/organizations", response_model=OrganizationResponse, status_code=201)
async def create_organization(data: OrganizationCreate, db: AsyncSession = Depends(get_db)):
    org = Organization(**data.model_dump())
    db.add(org)
    await db.commit()
    await db.refresh(org)
    return OrganizationResponse.model_validate(org)


@router.get("/organizations/{org_id}", response_model=OrganizationResponse)
async def get_organization(org_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    org = await db.get(Organization, org_id)
    if not org:
        raise HTTPException(404, "Organization not found")
    return OrganizationResponse.model_validate(org)


@router.put("/organizations/{org_id}", response_model=OrganizationResponse)
async def update_organization(org_id: uuid.UUID, data: OrganizationUpdate, db: AsyncSession = Depends(get_db)):
    org = await db.get(Organization, org_id)
    if not org:
        raise HTTPException(404, "Organization not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(org, k, v)
    await db.commit()
    await db.refresh(org)
    return OrganizationResponse.model_validate(org)


@router.delete("/organizations/{org_id}", status_code=204)
async def delete_organization(org_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    org = await db.get(Organization, org_id)
    if not org:
        raise HTTPException(404, "Organization not found")
    await db.delete(org)
    await db.commit()


@router.get("/organizations/{org_id}/projects", response_model=ProjectListResponse)
async def get_org_projects(
    org_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    limit: int = Query(50), offset: int = Query(0),
):
    q = select(Project).join(ProjectClient).where(ProjectClient.organization_id == org_id)
    count_q = select(func.count(Project.id)).join(ProjectClient).where(ProjectClient.organization_id == org_id)
    total = (await db.execute(count_q)).scalar_one()
    projects = (await db.execute(q.offset(offset).limit(limit))).scalars().unique().all()
    return ProjectListResponse(
        items=[ProjectResponse.model_validate(p) for p in projects],
        total=total, limit=limit, offset=offset,
    )
