# tvwidget Environment Setup Guide

## Overview
This guide covers the complete setup process for the tvwidget project, including system dependencies, conda environment, and AI model installation.

## Prerequisites

### System Requirements
- Ubuntu 20.04+ or macOS 11+
- 8GB+ RAM recommended
- 2GB+ disk space for AI models
- Conda or Miniconda installed

### Required System Services
1. **PostgreSQL 15+** with pgvector extension
2. **Redis 7+** (Caching & Rate Limiting)
3. **RabbitMQ** (Message Broker - optional, can use Redis)
4. **SQLCipher** (System library for encrypted SQLite)
5. **Node.js 18+** (For Next.js Dashboard)

## Step-by-Step Setup

### 1. Install System Dependencies (Ubuntu/Debian)

```bash
# Update package list
sudo apt-get update

# Install PostgreSQL and development headers
sudo apt-get install -y postgresql-15 postgresql-server-dev-15 postgresql-contrib-15

# Install Redis
sudo apt-get install -y redis-server

# Install SQLCipher development libraries
sudo apt-get install -y libsqlcipher-dev build-essential

# Install RabbitMQ (optional)
sudo apt-get install -y rabbitmq-server

# Start services
sudo systemctl start postgresql
sudo systemctl start redis-server
sudo systemctl enable postgresql
sudo systemctl enable redis-server
```

### 2. Configure PostgreSQL with pgvector

```bash
# Install pgvector extension
sudo apt-get install -y postgresql-15-pgvector

# Connect to PostgreSQL
sudo -u postgres psql

# In PostgreSQL shell:
CREATE DATABASE leapable_registry;
CREATE USER admin WITH PASSWORD 'password';
GRANT ALL PRIVILEGES ON DATABASE leapable_registry TO admin;
\c leapable_registry
CREATE EXTENSION vector;
\q
```

### 3. Create Conda Environment

```bash
# Create environment from environment.yml
conda env create -f environment.yml

# Activate environment
conda activate tvwidget
```

### 4. Install SQLCipher Python Wrapper

```bash
# Ensure environment is activated
conda activate tvwidget

# Set SQLCipher library path
export SQLCIPHER_PATH=/usr/lib/x86_64-linux-gnu

# Try binary installation first
pip install sqlcipher3-binary

# If binary fails, compile from source:
# pip install sqlcipher3 --no-binary :all:
```

### 5. Download AI Model

```bash
# Create models directory
mkdir -p models

# Download ONNX quantized embedding model (~500MB)
wget https://huggingface.co/nomic-ai/nomic-embed-text-v1.5/resolve/main/onnx/model_quantized.onnx \
  -O models/nomic-embed-text-v1.5-quantized.onnx

# Verify download
ls -lh models/nomic-embed-text-v1.5-quantized.onnx
```

### 6. Create Data Directories

```bash
# Create tenant data directory
mkdir -p data/tenants

# Create logs directory
mkdir -p logs
```

### 7. Configure Environment Variables

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your actual configuration
nano .env  # or use your preferred editor
```

**Important**: Update these values in `.env`:
- `DATABASE_ADMIN_URL` - Your PostgreSQL connection string
- `JWT_SECRET_KEY` - Generate with: `python -c "import secrets; print(secrets.token_urlsafe(32))"`
- `ENCRYPTION_MASTER_KEY` - Generate with: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`

### 8. Verify Installation

```bash
# Activate environment
conda activate tvwidget

# Check Python version
python --version  # Should be 3.11.x

# Verify key packages
python -c "import fastapi; print('FastAPI:', fastapi.__version__)"
python -c "import sqlalchemy; print('SQLAlchemy:', sqlalchemy.__version__)"
python -c "import onnxruntime; print('ONNX Runtime:', onnxruntime.__version__)"

# Test database connection
python -c "
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
async def test():
    engine = create_async_engine('postgresql+asyncpg://admin:password@localhost:5432/leapable_registry')
    async with engine.connect() as conn:
        print('Database connection: OK')
asyncio.run(test())
"
```

## Frontend Setup (Next.js Dashboard)

If you need the Visioneering Studio dashboard:

```bash
# Install Node.js 18+ (if not already installed)
# Using nvm (recommended):
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.0/install.sh | bash
nvm install 18
nvm use 18

# Create frontend directory (if needed)
mkdir -p frontend
cd frontend

# Initialize Next.js project
npx create-next-app@latest . --typescript --tailwind --app

# Install additional dependencies
npm install d3 socket.io-client swr

cd ..
```

## Troubleshooting

### SQLCipher Installation Issues
If `pip install sqlcipher3-binary` fails:
```bash
# Install compilation dependencies
sudo apt-get install -y libssl-dev

# Set compiler flags
export CFLAGS="-DSQLITE_HAS_CODEC"
export LDFLAGS="-lsqlcipher"

# Compile from source
pip install sqlcipher3 --no-binary :all:
```

### PostgreSQL Connection Errors
```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Check if pgvector extension is installed
sudo -u postgres psql -d leapable_registry -c "SELECT * FROM pg_extension WHERE extname='vector';"
```

### Redis Connection Issues
```bash
# Check Redis is running
redis-cli ping  # Should return "PONG"

# Check Redis configuration
redis-cli config get bind
```

## Next Steps

1. Run database migrations: `alembic upgrade head`
2. Start the API server: `uvicorn main:app --reload`
3. Access API docs: `http://localhost:8000/docs`
4. Start frontend (if applicable): `cd frontend && npm run dev`

## Environment Management

```bash
# Activate environment
conda activate tvwidget

# Deactivate environment
conda deactivate

# Update dependencies
conda env update -f environment.yml --prune

# Export current environment
conda env export > environment-lock.yml

# Remove environment (if needed)
conda env remove -n tvwidget
```

## Security Notes

- **Never commit `.env` files** to version control
- Rotate `JWT_SECRET_KEY` and `ENCRYPTION_MASTER_KEY` in production
- Use AWS Secrets Manager or similar for production secrets
- Enable SSL/TLS for database connections in production
- Configure firewall rules for PostgreSQL and Redis

## Performance Tuning

### PostgreSQL
```sql
-- Optimize for vector operations
ALTER SYSTEM SET shared_buffers = '2GB';
ALTER SYSTEM SET effective_cache_size = '6GB';
ALTER SYSTEM SET maintenance_work_mem = '512MB';
SELECT pg_reload_conf();
```

### Redis
```bash
# Edit /etc/redis/redis.conf
maxmemory 1gb
maxmemory-policy allkeys-lru
```

## Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy Async Documentation](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [pgvector Documentation](https://github.com/pgvector/pgvector)
- [ONNX Runtime Documentation](https://onnxruntime.ai/docs/)

## Support

For issues or questions:
- Check the project README.md
- Review logs in `./logs/`
- Check system service status: `systemctl status postgresql redis-server`
