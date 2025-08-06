// backend/routes/models.js (Express.js example)
const express = require('express');
const router = express.Router();

// Mock function to check OpenAI models (replace with actual OpenAI API call)
async function getOpenAIModels() {
  try {
    // In production, replace with actual OpenAI API call:
    // const response = await fetch('https://api.openai.com/v1/models', {
    //   headers: { 'Authorization': `Bearer ${process.env.OPENAI_API_KEY}` }
    // });
    // const data = await response.json();
    // return data.data.filter(model => model.id.includes('gpt'));

    // Mock response for demonstration
    return [
      { id: 'gpt-4o', available: true },
      { id: 'gpt-4o-mini', available: true },
      { id: 'gpt-4-turbo', available: true },
      { id: 'gpt-4', available: true },
      { id: 'gpt-3.5-turbo', available: true }
    ];
  } catch (error) {
    console.error('Error fetching OpenAI models:', error);
    return [];
  }
}

// Mock function to check Anthropic models
async function getAnthropicModels() {
  try {
    // In production, you would make an API call to check available models
    // For now, we'll return known Claude models and test their availability
    const knownModels = [
      'claude-sonnet-4-20250514',
      'claude-opus-4',
      'claude-3-5-sonnet-20241022',
      'claude-3-haiku-20240307'
    ];

    const modelsWithAvailability = await Promise.all(
      knownModels.map(async (modelId) => {
        const available = await testAnthropicModel(modelId);
        return { id: modelId, available };
      })
    );

    return modelsWithAvailability;
  } catch (error) {
    console.error('Error fetching Anthropic models:', error);
    return [
      { id: 'claude-sonnet-4-20250514', available: true },
      { id: 'claude-3-5-sonnet-20241022', available: true }
    ];
  }
}

// Test if an Anthropic model is available
async function testAnthropicModel(modelId) {
  try {
    // Make a minimal test request to see if the model exists
    const response = await fetch('https://api.anthropic.com/v1/messages', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'x-api-key': process.env.ANTHROPIC_API_KEY,
        'anthropic-version': '2023-06-01'
      },
      body: JSON.stringify({
        model: modelId,
        max_tokens: 1,
        messages: [{ role: 'user', content: 'Hi' }]
      })
    });

    // If we get a 404 or model not found, return false
    if (response.status === 404) return false;
    if (response.status === 400) {
      const error = await response.json();
      if (error.error && error.error.type === 'not_found_error') return false;
    }

    return true;
  } catch (error) {
    console.error(`Error testing model ${modelId}:`, error);
    return false;
  }
}

// Mock function to check Google models
async function getGoogleModels() {
  try {
    // In production, replace with actual Google AI API call
    return [
      { id: 'gemini-pro', available: true },
      { id: 'gemini-pro-vision', available: true },
      { id: 'gemini-1.5-pro', available: true },
      { id: 'gemini-1.5-flash', available: true }
    ];
  } catch (error) {
    console.error('Error fetching Google models:', error);
    return [];
  }
}

// GET /api/models/available
router.get('/available', async (req, res) => {
  try {
    console.log('Fetching available models...');

    // Fetch models from all providers in parallel
    const [openaiModels, anthropicModels, googleModels] = await Promise.all([
      getOpenAIModels(),
      getAnthropicModels(),
      getGoogleModels()
    ]);

    const response = {
      models: {
        openai: openaiModels,
        anthropic: anthropicModels,
        google: googleModels
      },
      lastUpdated: new Date().toISOString()
    };

    console.log('Models fetched successfully:', {
      openai: openaiModels.length,
      anthropic: anthropicModels.length,
      google: googleModels.length
    });

    res.json(response);
  } catch (error) {
    console.error('Error in /api/models/available:', error);
    res.status(500).json({
      error: 'Failed to fetch available models',
      message: error.message
    });
  }
});

// GET /api/models/test/:modelId
router.get('/test/:modelId', async (req, res) => {
  try {
    const { modelId } = req.params;

    // Determine provider and test accordingly
    let available = false;
    let provider = 'unknown';

    if (modelId.startsWith('gpt')) {
      provider = 'openai';
      // Test OpenAI model availability
      available = true; // Implement actual test
    } else if (modelId.startsWith('claude')) {
      provider = 'anthropic';
      available = await testAnthropicModel(modelId);
    } else if (modelId.startsWith('gemini')) {
      provider = 'google';
      available = true; // Implement actual test
    }

    res.json({
      modelId,
      provider,
      available,
      testedAt: new Date().toISOString()
    });
  } catch (error) {
    console.error(`Error testing model ${req.params.modelId}:`, error);
    res.status(500).json({
      error: 'Failed to test model',
      message: error.message
    });
  }
});

module.exports = router;

// Usage in main app.js:
// const modelsRouter = require('./routes/models');
// app.use('/api/models', modelsRouter);