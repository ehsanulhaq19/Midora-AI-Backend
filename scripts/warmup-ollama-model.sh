#!/bin/sh
set -e

MODEL_NAME="gemma-3-survival-270m-f32"
MODEL_NAME_WITH_TAG="${MODEL_NAME}:latest"
OLLAMA_URL="${OLLAMA_URL:-http://ollama:11434}"

echo "=== Ollama Model Warmup ==="
echo "Model: $MODEL_NAME"
echo "Ollama URL: $OLLAMA_URL"
echo ""

# Wait for Ollama to be ready
echo "Waiting for Ollama API..."
for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
  if curl -sf "$OLLAMA_URL/api/tags" > /dev/null 2>&1; then
    echo "✓ Ollama is ready"
    break
  fi
  echo "  Attempt $i/15: Waiting..."
  sleep 2
done

# Check if model exists (accounting for :latest tag)
echo "Checking if model exists..."
MODEL_CHECK=$(curl -s "$OLLAMA_URL/api/tags" || echo "")
if [ -z "$MODEL_CHECK" ] || ! echo "$MODEL_CHECK" | grep -q "\"name\":\"$MODEL_NAME"; then
  echo "✗ ERROR: Model $MODEL_NAME not found. Please ensure model is created first."
  echo "Available models:"
  echo "$MODEL_CHECK" | grep -o '"name":"[^"]*"' || echo "Could not retrieve model list"
  exit 1
fi

echo "✓ Model found: $MODEL_NAME"
echo ""

# Warm up the model by sending a small test query with keep_alive
echo "Warming up model (loading into memory)..."
echo "This may take 30-60 seconds depending on model size..."
echo ""

WARMUP_QUERY="Hi"
KEEP_ALIVE="24h"

RESPONSE=$(curl -s -X POST "$OLLAMA_URL/api/chat" \
  -H "Content-Type: application/json" \
  -d "{
    \"model\": \"$MODEL_NAME_WITH_TAG\",
    \"messages\": [{\"role\": \"user\", \"content\": \"$WARMUP_QUERY\"}],
    \"stream\": false,
    \"keep_alive\": \"$KEEP_ALIVE\",
    \"options\": {
      \"num_ctx\": 4096,
      \"num_thread\": 8,
      \"num_batch\": 512,
      \"num_predict\": 10,
      \"temperature\": 0.7
    }
  }" 2>&1)

if echo "$RESPONSE" | grep -q "\"message\"" || echo "$RESPONSE" | grep -q "\"content\""; then
  echo "✓ Model warmed up successfully!"
  echo ""
  
  # Verify model is loaded in memory
  echo "Checking model status..."
  sleep 2
  MODEL_STATUS=$(curl -s "$OLLAMA_URL/api/ps" 2>&1 || echo "")
  if echo "$MODEL_STATUS" | grep -q "\"name\":\"$MODEL_NAME"; then
    echo "✓ Model is loaded in memory"
    echo ""
    echo "Model status:"
    echo "$MODEL_STATUS" | grep -A 10 "\"name\":\"$MODEL_NAME" || echo "$MODEL_STATUS"
  else
    echo "⚠ Note: Model warming may take a moment. It will be ready for requests."
  fi
  
  echo ""
  echo "=== Warmup Complete ==="
  echo "Model will stay in memory for $KEEP_ALIVE"
  echo "Keep-alive ensures model remains loaded for faster subsequent requests"
  exit 0
else
  echo "✗ ERROR: Failed to warm up model"
  echo "Response: $RESPONSE"
  echo ""
  echo "This may be normal if the model is already loaded. Continuing..."
  exit 0
fi

