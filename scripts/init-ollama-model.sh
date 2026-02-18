#!/bin/bash
set -e

# Allow container name to be overridden via environment variable, default to "ollama"
OLLAMA_CONTAINER="${OLLAMA_CONTAINER:-ollama}"

echo "=== Ollama Model Initialization ==="
echo "Using container: $OLLAMA_CONTAINER"
echo "Waiting for Ollama API..."
for i in 1 2 3 4 5 6 7 8 9 10; do
  if docker exec "$OLLAMA_CONTAINER" ollama list > /dev/null 2>&1; then
    echo "✓ Ollama is ready"
    break
  fi
  echo "  Attempt $i/10: Waiting..."
  sleep 3
done

echo "Checking for existing model..."
if docker exec "$OLLAMA_CONTAINER" ollama list | grep -q "gemma-3-survival-270m-f32"; then
  echo "✓ Model gemma-3-survival-270m-f32 already exists"
  echo ""
  echo "Available models:"
  docker exec "$OLLAMA_CONTAINER" ollama list
  exit 0
fi

echo "Model not found. Creating model..."
echo ""

# Verify model file exists in Ollama container
if ! docker exec "$OLLAMA_CONTAINER" ls -lh /models/gemma-3-survival-270m-f32.gguf > /dev/null 2>&1; then
  echo "✗ ERROR: Model file not found at /models/gemma-3-survival-270m-f32.gguf in Ollama container"
  echo "Available files:"
  docker exec "$OLLAMA_CONTAINER" ls -lh /models/ 2>&1 || echo "Cannot list /models directory"
  exit 1
fi

echo "✓ Model file found in Ollama container"
echo ""
echo "Creating Modelfile..."

# Create a Modelfile for the model
docker exec "$OLLAMA_CONTAINER" sh -c 'echo "FROM /models/gemma-3-survival-270m-f32.gguf" > /tmp/Modelfile'

echo "Creating model (this may take 10-30 seconds)..."

# Create model using ollama CLI with Modelfile
if docker exec "$OLLAMA_CONTAINER" ollama create gemma-3-survival-270m-f32 -f /tmp/Modelfile; then
  echo "✓ Model created successfully!"
else
  echo "✗ ERROR: Failed to create model"
  echo ""
  echo "Ollama logs:"
  docker logs "$OLLAMA_CONTAINER" --tail 30
  exit 1
fi

echo ""
echo "Verifying model creation..."
sleep 2
echo "Available models:"
docker exec "$OLLAMA_CONTAINER" ollama list
echo ""
echo "=== Initialization Complete ==="
echo ""
echo "Note: Model warmup will be handled by ollama-warmup service"
