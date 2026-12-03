# Multi-stage Dockerfile for autowafr
# Stage 1: Node.js for docx report generation
# Stage 2: Python for Streamlit app

FROM node:20-slim AS node-base

WORKDIR /app

# Copy package files and install Node dependencies
COPY package.json package-lock.json ./
RUN npm install --production

# =============================================================================
# Final stage: Python with Node.js runtime
FROM python:3.11-slim

# Install Node.js runtime (needed for report generation)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y nodejs \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy Node modules from node-base stage
COPY --from=node-base /app/node_modules ./node_modules

# Copy Python requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the app and its question bank
COPY src/ ./src/
COPY web/ ./web/
COPY data/waf_question_bank.json ./data/

# Create outputs directory
RUN mkdir -p outputs

# Expose Streamlit port
EXPOSE 8501

# Environment variables for Streamlit
ENV STREAMLIT_SERVER_PORT=8501
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

# Run Streamlit app
CMD ["streamlit", "run", "web/app.py"]
