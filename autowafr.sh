#!/bin/bash
#
# autowafr Management Script
#
# Usage: ./autowafr.sh [command]
#
# Commands:
#   start     - Start autowafr
#   stop      - Stop autowafr
#   restart   - Restart autowafr
#   rebuild   - Rebuild and restart (after code changes)
#   logs      - Show live logs
#   status    - Show container status
#   shell     - Open shell in app container
#   db        - Open PostgreSQL shell
#   backup    - Backup database
#   update    - Pull latest code and rebuild
#

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

case "$1" in
    start)
        echo "Starting autowafr..."
        docker compose up -d
        echo "autowafr is running at http://localhost:8501"
        ;;
    stop)
        echo "Stopping autowafr..."
        docker compose down
        ;;
    restart)
        echo "Restarting autowafr..."
        docker compose restart
        ;;
    rebuild)
        echo "Rebuilding and restarting autowafr..."
        docker compose up --build -d
        ;;
    logs)
        docker compose logs -f
        ;;
    status)
        docker compose ps
        ;;
    shell)
        docker compose exec app /bin/bash
        ;;
    db)
        docker compose exec db psql -U autowafr -d autowafr
        ;;
    backup)
        BACKUP_FILE="backup_$(date +%Y%m%d_%H%M%S).sql"
        echo "Backing up database to $BACKUP_FILE..."
        docker compose exec -T db pg_dump -U autowafr autowafr > "$BACKUP_FILE"
        echo "Backup saved to $BACKUP_FILE"
        ;;
    update)
        echo "Pulling latest changes..."
        git pull
        echo "Rebuilding..."
        docker compose up --build -d
        echo "Update complete!"
        ;;
    *)
        echo "autowafr Management Script"
        echo ""
        echo "Usage: $0 [command]"
        echo ""
        echo "Commands:"
        echo "  start     Start autowafr"
        echo "  stop      Stop autowafr"
        echo "  restart   Restart autowafr"
        echo "  rebuild   Rebuild and restart (after code changes)"
        echo "  logs      Show live logs (Ctrl+C to exit)"
        echo "  status    Show container status"
        echo "  shell     Open shell in app container"
        echo "  db        Open PostgreSQL shell"
        echo "  backup    Backup database to SQL file"
        echo "  update    Pull latest code and rebuild"
        ;;
esac
