#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR=$(mktemp -d)

echo "=== Building contextcore-fox for kind cluster ==="
echo "Build directory: $BUILD_DIR"

# Create packages directory structure
mkdir -p "$BUILD_DIR/packages"

# Copy packages
echo "Copying contextcore..."
cp -r ~/Documents/dev/wayfinder "$BUILD_DIR/packages/contextcore"

echo "Copying contextcore-rabbit..."
cp -r ~/Documents/dev/contextcore-rabbit "$BUILD_DIR/packages/contextcore-rabbit"

echo "Copying contextcore-fox..."
cp -r "$SCRIPT_DIR" "$BUILD_DIR/packages/contextcore-fox"

# Copy Dockerfile to build root
cp "$SCRIPT_DIR/Dockerfile" "$BUILD_DIR/"

# Build the image
echo "Building Docker image..."
cd "$BUILD_DIR"
docker build -t contextcore-fox:latest .

# Load into kind
echo "Loading image into kind cluster..."
kind load docker-image contextcore-fox:latest --name o11y-dev

# Apply k8s manifests
echo "Applying k8s manifests..."
kubectl apply -f "$SCRIPT_DIR/k8s/deployment.yaml"

# Cleanup
echo "Cleaning up build directory..."
rm -rf "$BUILD_DIR"

echo "=== Deployment complete ==="
echo "Check status with: kubectl get pods -n observability -l app=contextcore-fox"
