FROM python:3.11-slim

WORKDIR /app

# Install build dependencies
RUN pip install --no-cache-dir hatchling

# Copy local packages
COPY packages/contextcore /packages/contextcore
COPY packages/contextcore-rabbit /packages/contextcore-rabbit
COPY packages/contextcore-fox /packages/contextcore-fox

# Install packages in dependency order
RUN pip install --no-cache-dir /packages/contextcore && \
    pip install --no-cache-dir /packages/contextcore-rabbit && \
    pip install --no-cache-dir /packages/contextcore-fox

EXPOSE 8080

# Run the webhook server
CMD ["contextcore-fox", "serve"]
