#!/bin/bash
# Backup script for PocketAdmin SQLite database (Practical Works 7-8)

echo "Starting backup process..."

# Create backups directory if it doesn't exist
mkdir -p ~/pocketadmin/backups

# Copy the database file from the Docker container to the host machine
# The file will be named with the current date and time
sudo docker cp pocketadmin_app:/app/data/pocketadmin.db ~/pocketadmin/backups/backup_$(date +%Y%m%d_%H%M%S).db

echo "Backup completed successfully. File saved in ~/pocketadmin/backups/"
