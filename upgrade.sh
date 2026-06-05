#!/bin/bash
set -e

echo "=== autowafr upgrade ==="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if docker compose is available
if command -v docker-compose &> /dev/null; then
    COMPOSE="docker-compose"
elif docker compose version &> /dev/null; then
    COMPOSE="docker compose"
else
    echo "Error: docker compose not found"
    exit 1
fi

# Step 1: Rebuild and restart containers
echo -e "${YELLOW}[1/3]${NC} Rebuilding containers..."
$COMPOSE up -d --build

# Step 2: Wait for database to be healthy
echo -e "${YELLOW}[2/3]${NC} Waiting for database..."
sleep 5

# Check if db is ready
for i in {1..30}; do
    if $COMPOSE exec -T db pg_isready -U autowafr > /dev/null 2>&1; then
        break
    fi
    echo "  Waiting for database to be ready... ($i/30)"
    sleep 2
done

# Step 3: Run migrations
echo -e "${YELLOW}[3/3]${NC} Running migrations..."

# Create migrations tracking table if it doesn't exist
$COMPOSE exec -T db psql -U autowafr -d autowafr -c "
CREATE TABLE IF NOT EXISTS _migrations (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    applied_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
" > /dev/null

# Run each migration file if not already applied
MIGRATIONS_DIR="$(dirname "$0")/migrations"
if [ -d "$MIGRATIONS_DIR" ]; then
    for migration in "$MIGRATIONS_DIR"/*.sql; do
        if [ -f "$migration" ]; then
            migration_name=$(basename "$migration")

            # Check if migration has been applied
            applied=$($COMPOSE exec -T db psql -U autowafr -d autowafr -t -c "
                SELECT COUNT(*) FROM _migrations WHERE name = '$migration_name';
            " | tr -d ' ')

            if [ "$applied" = "0" ]; then
                echo "  Applying: $migration_name"
                $COMPOSE exec -T db psql -U autowafr -d autowafr -f "/migrations/$migration_name"
                $COMPOSE exec -T db psql -U autowafr -d autowafr -c "
                    INSERT INTO _migrations (name) VALUES ('$migration_name');
                " > /dev/null
            else
                echo "  Skipping: $migration_name (already applied)"
            fi
        fi
    done
else
    echo "  No migrations directory found"
fi

echo ""
echo -e "${GREEN}=== Upgrade complete ===${NC}"
echo ""
$COMPOSE ps
