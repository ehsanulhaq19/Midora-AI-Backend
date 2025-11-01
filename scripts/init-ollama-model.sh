#!/bin/bash
set -e

echo "=== Ollama Model Initialization ==="
echo "Waiting for Ollama API..."
for i in 1 2 3 4 5 6 7 8 9 10; do
  if docker exec ollama ollama list > /dev/null 2>&1; then
    echo "✓ Ollama is ready"
    break
  fi
  echo "  Attempt $i/10: Waiting..."
  sleep 3
done

echo "Checking for existing model..."
if docker exec ollama ollama list | grep -q "gemma-3-survival-270m-f32"; then
  echo "✓ Model gemma-3-survival-270m-f32 already exists"
  echo ""
  echo "Available models:"
  docker exec ollama ollama list
  exit 0
fi

echo "Model not found. Creating model..."
echo ""

# Verify model file exists in Ollama container
if ! docker exec ollama ls -lh /models/gemma-3-survival-270m-f32.gguf > /dev/null 2>&1; then
  echo "✗ ERROR: Model file not found at /models/gemma-3-survival-270m-f32.gguf in Ollama container"
  echo "Available files:"
  docker exec ollama ls -lh /models/ 2>&1 || echo "Cannot list /models directory"
  exit 1
fi

echo "✓ Model file found in Ollama container"
echo ""
echo "Creating Modelfile..."

# Create a Modelfile for the model
docker exec ollama sh -c 'echo "FROM /models/gemma-3-survival-270m-f32.gguf" > /tmp/Modelfile'

echo "Creating model (this may take 10-30 seconds)..."

# Create model using ollama CLI with Modelfile
if docker exec ollama ollama create gemma-3-survival-270m-f32 -f /tmp/Modelfile; then
  echo "✓ Model created successfully!"
else
  echo "✗ ERROR: Failed to create model"
  echo ""
  echo "Ollama logs:"
  docker logs ollama --tail 30
  exit 1
fi

echo ""
echo "Verifying model creation..."
sleep 2
echo "Available models:"
docker exec ollama ollama list
echo ""
echo "=== Initialization Complete ==="
echo ""
echo "Note: Model warmup will be handled by ollama-warmup service"
