// backend/routes/health.js (Optional - add this when you create your backend)
const express = require('express');
const router = express.Router();

// GET /api/health - Simple health check endpoint
router.get('/', (req, res) => {
  res.json({
    status: 'healthy',
    timestamp: new Date().toISOString(),
    uptime: process.uptime(),
    message: 'Backend server is running'
  });
});

module.exports = router;

// In your main backend server file (app.js or server.js), add:
// const healthRouter = require('./routes/health');
// app.use('/api/health', healthRouter);