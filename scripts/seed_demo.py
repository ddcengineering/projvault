#!/usr/bin/env python3
"""Create demo project folders, client files, and dummy drawings for testing."""

import asyncio
import json
import os
import sys

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DEMO_PROJECTS_DIR = os.environ.get("PROJECT_DIR", "./demo_projects")
DEMO_CLIENTS_DIR = os.environ.get("CLIENT_DIR", "./demo_clients")

PROJECTS = [
    {
        "number": "2023-001",
        "name": "TownshipSchoolBoard-HVAC-Renovation",
        "type": "hvac",
        "status": "complete",
        "drawings": ["HVAC-Plan-Floor1.dwg", "HVAC-Plan-Floor2.dwg", "HVAC-Sections.dwg", "HVAC-Details.dxf"],
    },
    {
        "number": "2023-005",
        "name": "RegionalHospital-Piping-Upgrade",
        "type": "piping",
        "status": "complete",
        "drawings": ["Piping-Plan-Basement.dwg", "Piping-Plan-Floor1.dwg", "Piping-Riser.dwg"],
    },
    {
        "number": "2024-001",
        "name": "SmithPartners-Office-Mechanical",
        "type": "mechanical",
        "status": "in_progress",
        "drawings": ["Mech-Plan-Floor1.dwg", "Mech-Plan-Floor2.dwg", "Mech-Schedules.dwg", "Plumbing-Plan.dwg", "Fire-Protection.dwg"],
    },
    {
        "number": "2024-008",
        "name": "CountyLibrary-FireProtection",
        "type": "fire_protection",
        "status": "review",
        "drawings": ["FP-Plan-Floor1.dwg", "FP-Plan-Floor2.dwg", "FP-Riser.dwg"],
    },
    {
        "number": "2025-001",
        "name": "NewHighSchool-MultiDiscipline",
        "type": "multi_discipline",
        "status": "planning",
        "drawings": ["HVAC-Schematic.dxf"],
    },
    {
        "number": "2025-003",
        "name": "IndustrialPark-Plumbing",
        "type": "plumbing",
        "status": "in_progress",
        "drawings": ["Plumbing-Plan-Floor1.dwg", "Plumbing-Plan-Floor2.dwg", "Plumbing-Riser.dwg", "Plumbing-Details.dxf"],
    },
]

CLIENTS = [
    {
        "slug": "smith-and-partners",
        "data": {
            "name": "Smith & Partners Architects",
            "client_type": "architect",
            "contact_name": "John Smith",
            "email": "john@smithpartners.com",
            "phone": "555-0101",
            "address": "123 Design Ave, Cityville",
            "website": "https://smithpartners.com",
        },
    },
    {
        "slug": "modern-design-group",
        "data": {
            "name": "Modern Design Group",
            "client_type": "architect",
            "contact_name": "Sarah Chen",
            "email": "sarah@moderndesign.com",
            "phone": "555-0102",
            "address": "456 Creative Blvd, Metro City",
        },
    },
    {
        "slug": "apex-engineering",
        "data": {
            "name": "Apex Engineering Consultants",
            "client_type": "engineer",
            "contact_name": "Mike Johnson",
            "email": "mike@apexeng.com",
            "phone": "555-0103",
        },
    },
]

ORGANIZATIONS = [
    {
        "slug": "township-school-board",
        "data": {
            "name": "Township School Board",
            "org_type": "education",
            "contact_name": "Dr. Patricia Williams",
            "email": "pwilliams@townshipschools.edu",
            "phone": "555-0201",
        },
    },
    {
        "slug": "regional-hospital",
        "data": {
            "name": "Regional Hospital Authority",
            "org_type": "healthcare",
            "contact_name": "Robert Lee",
            "email": "rlee@regionalhospital.org",
            "phone": "555-0202",
        },
    },
    {
        "slug": "county-government",
        "data": {
            "name": "County Government Services",
            "org_type": "government",
            "contact_name": "Jennifer Garcia",
            "email": "jgarcia@county.gov",
            "phone": "555-0203",
        },
    },
]


def create_demo_files():
    """Create demo directory structure with files."""
    # Create project folders
    for proj in PROJECTS:
        year = proj["number"][:4]
        dirname = f"{proj['number']}_{proj['name']}"
        base = os.path.join(DEMO_PROJECTS_DIR, year, dirname)

        for subdir in ["drawings", "images", "specs", "submittals", "correspondence"]:
            os.makedirs(os.path.join(base, subdir), exist_ok=True)

        # Create dummy drawings
        for dwg in proj["drawings"]:
            path = os.path.join(base, "drawings", dwg)
            if not os.path.exists(path):
                # Write a fake DWG header for .dwg files
                with open(path, "wb") as f:
                    if dwg.endswith(".dwg"):
                        f.write(b"AC1032" + b"\x00" * 100)  # Fake AutoCAD 2018+ header
                    else:
                        f.write(b"DXF file placeholder\n" * 5)

        # Create project.json
        meta = {
            "project_number": proj["number"],
            "name": proj["name"].replace("-", " "),
            "type": proj["type"],
            "status": proj["status"],
        }
        with open(os.path.join(base, "project.json"), "w") as f:
            json.dump(meta, f, indent=2)

        # Create a dummy spec file
        with open(os.path.join(base, "specs", "project-spec.pdf"), "wb") as f:
            f.write(b"%PDF-1.4 placeholder\n")

        print(f"  Created project: {dirname}")

    # Create client folders
    for client in CLIENTS:
        path = os.path.join(DEMO_CLIENTS_DIR, "architects", client["slug"])
        os.makedirs(path, exist_ok=True)
        with open(os.path.join(path, "client.json"), "w") as f:
            json.dump(client["data"], f, indent=2)
        print(f"  Created client: {client['data']['name']}")

    for org in ORGANIZATIONS:
        path = os.path.join(DEMO_CLIENTS_DIR, "organizations", org["slug"])
        os.makedirs(path, exist_ok=True)
        with open(os.path.join(path, "client.json"), "w") as f:
            json.dump(org["data"], f, indent=2)
        print(f"  Created org: {org['data']['name']}")


async def seed_database():
    """Run the indexer to populate DB from the demo files."""
    try:
        from projvault.worker.indexer import full_scan
        print("\nRunning indexer to populate database...")
        stats = await full_scan(DEMO_PROJECTS_DIR)
        print(f"Indexed: {stats}")
    except Exception as e:
        print(f"Note: Could not run indexer (DB may not be available): {e}")
        print("Run 'python -m projvault.worker.cli scan' after starting the database.")


def main():
    print("Creating demo files...")
    create_demo_files()
    print("\nDemo files created successfully!")
    print(f"  Projects: {DEMO_PROJECTS_DIR}")
    print(f"  Clients:  {DEMO_CLIENTS_DIR}")

    if "--no-db" not in sys.argv:
        asyncio.run(seed_database())


if __name__ == "__main__":
    main()
