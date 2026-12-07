# PocketAdmin SaaS (Practical Works 5-6)

A multi-tenant SaaS application for small hotels and guest houses. The service allows two independent organizations (Hotel A and Hotel B) to share a single running application instance while keeping their data strictly isolated using API tokens.

## Technology Stack
* **Language:** Python 3.10
* **Framework:** FastAPI, Uvicorn
* **Database:** SQLite (via SQLAlchemy ORM)
* **Containerization:** Docker

## Prerequisites
* Docker installed and running on your local machine.

## Build and Run Instructions
1. Clone this repository or download the source code.
2. Navigate to the project root directory (where the `Dockerfile` is located).
3. Build the Docker image from source:
   ```bash
   docker build -t pocketadmin .
4. Start the application container:

   ```bash
   docker run -d -p 8000:8000 --name pocketadmin_app pocketadmin
5. Access the interactive API documentation (Swagger UI) at:
   ```bash
   http://localhost:8000/docs

# Test Data Initialization
The database is automatically initialized when the container starts for the first time. There is no need to run manual scripts. The application creates an SQLite database (pocketadmin.db) and pre-populates it with two test tenants:
* Hotel A
* Hotel B

(Note: If you stop and remove the container using docker rm -f pocketadmin_app and run it again, the database will reset to its initial state with fresh test data).

## Test Credentials
The server derives the tenant identity strictly from the verified API token provided in the request header. Use the following credentials for testing:

| Organization | Plan | API Token | Reminder Quota |
| :--- | :--- | :--- | :--- |
| **Hotel A** | Basic | `token_a` | 50 |
| **Hotel B** | Pro | `token_b` | 2000 |

## How to Make Requests as Each Tenant

### Option 1: Using Swagger UI (Recommended)
Open http://localhost:8000/docs in your browser.

Click the Authorize 🔓 button in the top right corner.

Enter the API token (token_a for Hotel A, or token_b for Hotel B) in the Value field and click Authorize.

You can now execute any endpoint (POST /room-types, POST /bookings, etc.) as that specific tenant.

### Option 2: Using cURL (Terminal)
To make requests from the command line, pass the token in the Authorization header.

Example: Create a Room Type as Hotel A

      curl -X POST http://localhost:8000/room-types \
           -H "Authorization: Bearer token_a" \
           -H "Content-Type: application/json" \
           -d '{"name": "Standard", "price": 100}'
           
Example: Send a Reminder as Hotel B

      curl -X POST http://localhost:8000/bookings/2/send-reminder \
            -H "Authorization: Bearer token_b"

## Project Structure

app/main.py – Core application logic, database models, and API endpoints.

Dockerfile – Instructions for building the Docker image.

requirements.txt – Python dependencies.

README.md – This file.

# Practical Works 7-8 (Data Backup and Recovery)

This section describes how to run the application with persistent storage and perform backup/recovery operations.

## 1. Run with Persistent Storage

To ensure the SQLite database survives container deletion, use a Docker Volume mapped to the /app/data directory.

   ```bash
   docker build -t pocketadmin .
   docker volume create pocketadmin_data
   docker run -d -p 8000:8000 -v pocketadmin_data:/app/data --name pocketadmin_app pocketadmin
   ```

## 2. Backup Instructions

A reproducible backup script is located in the scripts/backup.sh file. You can also run the command manually to copy the database to a secure folder on the host machine:

   ```bash
   mkdir -p ~/pocketadmin/backups
   docker cp pocketadmin_app:/app/data/pocketadmin.db ~/pocketadmin/backups/backup_$(date +%Y%m%d_%H%M%S).db
   ```

## 3. Simulate Failure (Data Loss)

To simulate a catastrophic failure, delete the container and the working volume:

   ```bash
   docker rm -f pocketadmin_app
   docker volume rm pocketadmin_data
   ```

## 4. Recovery Instructions

Create a new, empty volume and start the application:

   ```bash
   docker volume create pocketadmin_data_new
   docker run -d -p 8000:8000 -v pocketadmin_data_new:/app/data --name pocketadmin_app pocketadmin
   ```

Restore the database by copying the backup file into the new container and restarting it:

   ```bash
   docker cp ~/pocketadmin/backups/backup_1.db pocketadmin_app:/app/data/pocketadmin.db
   docker restart pocketadmin_app
   ```

Verify via API that the original records are restored and the application accepts new data.
